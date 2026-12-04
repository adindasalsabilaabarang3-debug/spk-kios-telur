<?php
/**
 * Halaman Pemilihan Pemasok Telur Ayam — metode SAW
 * Tabel Awal -> Langkah 1 (Bobot) -> Langkah 2 (Benefit/Cost) -> Langkah 3 (Normalisasi)
 * -> Langkah 4 (Perangkingan Tabel 1) -> Langkah 5 (Perangkingan Tabel 2)
 */
declare(strict_types=1);
require_once __DIR__ . '/includes/auth.php';
require_once __DIR__ . '/includes/fungsi_saw.php';
wajib_login();

$db = db();

/** Ubah input "0,30" / "0.30" / "55.000" menjadi float. */
function ke_angka(string $teks): ?float
{
    $teks = trim(str_replace(' ', '', $teks));
    if ($teks === '') {
        return null;
    }
    if (str_contains($teks, ',')) {           // format Indonesia: 55.000,50
        $teks = str_replace(['.', ','], ['', '.'], $teks);
    }
    return is_numeric($teks) ? (float) $teks : null;
}

// ------------------------------------------------------------------
// Proses simpan (khusus pemilik)
// ------------------------------------------------------------------
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    csrf_cek();
    if (!is_pemilik()) {
        flash('gagal', 'Hanya pemilik yang dapat mengubah bobot dan nilai pemasok.');
        header('Location: saw.php');
        exit;
    }

    $aksi = $_POST['aksi'] ?? '';

    if ($aksi === 'simpan_bobot') {
        $bobotBaru = [];
        $total = 0.0;
        foreach ((array) ($_POST['bobot'] ?? []) as $idKriteria => $teks) {
            $w = ke_angka((string) $teks);
            if ($w === null || $w < 0 || $w > 1) {
                flash('gagal', 'Setiap bobot harus berupa angka desimal antara 0 dan 1 (contoh: 0,30).');
                header('Location: saw.php#langkah1');
                exit;
            }
            $bobotBaru[(int) $idKriteria] = $w;
            $total += $w;
        }
        if (abs($total - 1) >= SAW_TOLERANSI_BOBOT) {
            flash('gagal', 'Bobot tidak disimpan: total bobot = ' . angka($total, 2)
                . '. Total seluruh bobot wajib = 1 (100%).');
            header('Location: saw.php#langkah1');
            exit;
        }
        $stmt = $db->prepare('UPDATE kriteria_saw SET bobot = ? WHERE id_kriteria = ?');
        $db->beginTransaction();
        foreach ($bobotBaru as $id => $w) {
            $stmt->execute([$w, $id]);
        }
        $db->commit();
        flash('sukses', 'Bobot kriteria berhasil disimpan. Total bobot = 1.');
        header('Location: saw.php#langkah1');
        exit;
    }

    if ($aksi === 'simpan_nilai') {
        $cek   = $db->prepare('SELECT id_nilai FROM nilai_pemasok WHERE id_pemasok = ? AND id_kriteria = ?');
        $ubah  = $db->prepare('UPDATE nilai_pemasok SET nilai = ? WHERE id_nilai = ?');
        $tambah = $db->prepare('INSERT INTO nilai_pemasok (id_pemasok, id_kriteria, nilai) VALUES (?, ?, ?)');

        $semua = [];
        foreach ((array) ($_POST['nilai'] ?? []) as $idPemasok => $baris) {
            foreach ((array) $baris as $idKriteria => $teks) {
                $x = ke_angka((string) $teks);
                if ($x === null || $x <= 0) {
                    flash('gagal', 'Semua nilai pemasok wajib diisi angka lebih dari 0.');
                    header('Location: saw.php#tabel-awal');
                    exit;
                }
                $semua[] = [(int) $idPemasok, (int) $idKriteria, $x];
            }
        }
        $db->beginTransaction();
        foreach ($semua as [$idP, $idK, $x]) {
            $cek->execute([$idP, $idK]);
            $idNilai = $cek->fetchColumn();
            $idNilai ? $ubah->execute([$x, $idNilai]) : $tambah->execute([$idP, $idK, $x]);
        }
        $db->commit();
        flash('sukses', 'Nilai pemasok berhasil diperbarui dan perhitungan SAW sudah dihitung ulang.');
        header('Location: saw.php#tabel-awal');
        exit;
    }
}

// ------------------------------------------------------------------
// Ambil data & hitung
// ------------------------------------------------------------------
[$kriteria, $alternatif, $nilai] = saw_ambil_data($db);
$saw = saw_hitung($kriteria, $alternatif, $nilai);

$terbaik = null;
if ($saw['peringkat']) {
    $idTerbaik = array_search(1, $saw['peringkat'], true);
    foreach ($alternatif as $a) {
        if ($a['id_pemasok'] == $idTerbaik) {
            $terbaik = $a;
        }
    }
}
$alternatifUrut = $alternatif;
if ($saw['peringkat']) {
    usort($alternatifUrut, fn($x, $y) => $saw['peringkat'][$x['id_pemasok']] <=> $saw['peringkat'][$y['id_pemasok']]);
}
$modeUbah = is_pemilik() && isset($_GET['ubah']);

$judulHalaman = 'Pemilihan Pemasok (SAW)';
$menuAktif = 'saw';
require __DIR__ . '/includes/header.php';
?>
<h1>Pemilihan Pemasok Telur Ayam — Metode SAW</h1>
<p class="sub">Simple Additive Weighting untuk memeringkat <?= count($alternatif) ?> agen telur ayam di Manado
   berdasarkan <?= count($kriteria) ?> kriteria.</p>

<?php foreach ($saw['error'] as $pesan): ?>
  <div class="alert alert--gagal"><?= e($pesan) ?></div>
<?php endforeach; ?>

<?php if ($terbaik): ?>
<div class="hasil kartu">
  <div class="hasil__label">Rekomendasi pemasok terbaik</div>
  <div class="hasil__nilai"><?= e($terbaik['kode_alternatif']) ?> — <?= e($terbaik['nama_pemasok']) ?></div>
  Nilai preferensi (V) = <b><?= angka($saw['skor'][$terbaik['id_pemasok']]) ?></b>, peringkat 1 dari <?= count($alternatif) ?> pemasok.
</div>
<?php endif; ?>

<!-- ============ TABEL AWAL ============ -->
<section class="kartu" id="tabel-awal">
  <div class="kartu__kepala">
    <div>
      <span class="langkah">TABEL AWAL</span>
      <h2>Matriks Keputusan (X)</h2>
      <p class="catatan">Nilai mentah setiap alternatif (A) terhadap setiap kriteria (C).</p>
    </div>
    <?php if (is_pemilik()): ?>
      <a class="tombol tombol--garis tombol--kecil" href="<?= $modeUbah ? 'saw.php#tabel-awal' : 'saw.php?ubah=1#tabel-awal' ?>">
        <?= $modeUbah ? 'Batal ubah' : 'Ubah nilai pemasok' ?>
      </a>
    <?php endif; ?>
  </div>

  <?php if ($modeUbah): ?><form method="post"><?= csrf_field() ?><input type="hidden" name="aksi" value="simpan_nilai"><?php endif; ?>
  <div class="tabel-gulir">
    <table>
      <thead>
        <tr>
          <th>Alternatif</th>
          <th class="kiri">Nama Pemasok</th>
          <?php foreach ($kriteria as $k): ?>
            <th title="<?= e($k['nama_kriteria']) ?>"><?= e($k['kode_kriteria']) ?></th>
          <?php endforeach; ?>
        </tr>
      </thead>
      <tbody>
        <?php foreach ($alternatif as $a): ?>
        <tr>
          <td><b><?= e($a['kode_alternatif']) ?></b></td>
          <td class="kiri"><?= e($a['nama_pemasok']) ?></td>
          <?php foreach ($kriteria as $k):
              $x = $nilai[$a['id_pemasok']][$k['id_kriteria']] ?? null; ?>
            <td>
              <?php if ($modeUbah): ?>
                <input type="number" step="any" min="0.01" required
                       name="nilai[<?= (int) $a['id_pemasok'] ?>][<?= (int) $k['id_kriteria'] ?>]"
                       value="<?= $x === null ? '' : e($x) ?>">
              <?php else: ?>
                <?= $x === null ? '<span class="badge badge--salah">kosong</span>' : angka_ringkas($x) ?>
              <?php endif; ?>
            </td>
          <?php endforeach; ?>
        </tr>
        <?php endforeach; ?>
      </tbody>
    </table>
  </div>
  <?php if ($modeUbah): ?>
    <div class="aksi"><button class="tombol tombol--cokelat" type="submit">Simpan nilai &amp; hitung ulang</button></div>
    </form>
  <?php endif; ?>

  <h3>Keterangan Kriteria</h3>
  <div class="tabel-gulir">
    <table>
      <thead><tr><th>Kode</th><th class="kiri">Kriteria</th><th>Satuan</th><th>Sifat</th></tr></thead>
      <tbody>
      <?php foreach ($kriteria as $k): ?>
        <tr>
          <td><b><?= e($k['kode_kriteria']) ?></b></td>
          <td class="kiri"><?= e($k['nama_kriteria']) ?></td>
          <td><?= e($k['satuan'] ?? '-') ?></td>
          <td><span class="sifat sifat--<?= e($k['sifat']) ?>"><?= e(ucfirst($k['sifat'])) ?></span></td>
        </tr>
      <?php endforeach; ?>
      </tbody>
    </table>
  </div>
</section>

<!-- ============ LANGKAH 1 ============ -->
<section class="kartu" id="langkah1">
  <span class="langkah">LANGKAH 1</span>
  <h2>Tentukan Bobot (W)</h2>
  <p class="catatan">Bobot ditulis dalam desimal. Syarat: W1 + W2 + … + Wn = 1 (100%).</p>
  <form method="post">
    <?= csrf_field() ?>
    <input type="hidden" name="aksi" value="simpan_bobot">
    <div class="tabel-gulir">
      <table>
        <thead>
          <tr>
            <th>Bobot</th>
            <?php foreach ($kriteria as $k): ?><th><?= e($k['kode_kriteria']) ?></th><?php endforeach; ?>
            <th>Total</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><b>W</b></td>
            <?php foreach ($kriteria as $k): ?>
              <td>
                <?php if (is_pemilik()): ?>
                  <input type="number" step="0.01" min="0" max="1" class="input-bobot"
                         name="bobot[<?= (int) $k['id_kriteria'] ?>]" value="<?= e(number_format((float) $k['bobot'], 2, '.', '')) ?>">
                <?php else: ?>
                  <?= angka((float) $k['bobot'], 2) ?>
                <?php endif; ?>
              </td>
            <?php endforeach; ?>
            <td>
              <b id="total-bobot"><?= angka($saw['total_bobot'], 2) ?></b><br>
              <span id="status-bobot" class="badge <?= $saw['bobot_valid'] ? 'badge--ok' : 'badge--salah' ?>">
                <?= $saw['bobot_valid'] ? 'Valid = 1' : 'Belum = 1' ?>
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <?php if (is_pemilik()): ?>
      <div class="aksi"><button class="tombol tombol--cokelat" type="submit">Simpan bobot</button></div>
    <?php endif; ?>
  </form>
</section>

<?php if ($saw['pembagi']): ?>
<!-- ============ LANGKAH 2 ============ -->
<section class="kartu" id="langkah2">
  <span class="langkah">LANGKAH 2</span>
  <h2>Tentukan Benefit dan Cost</h2>
  <p class="catatan">Benefit memakai nilai terbesar (MAX) pada kolomnya, Cost memakai nilai terkecil (MIN).</p>
  <div class="tabel-gulir">
    <table>
      <thead>
        <tr>
          <th>Alternatif</th>
          <?php foreach ($kriteria as $k): ?>
            <th><?= e($k['kode_kriteria']) ?><span class="sifat sifat--<?= e($k['sifat']) ?>"><?= e($k['sifat']) ?></span></th>
          <?php endforeach; ?>
        </tr>
      </thead>
      <tbody>
        <?php foreach ($alternatif as $a): ?>
        <tr>
          <td><b><?= e($a['kode_alternatif']) ?></b></td>
          <?php foreach ($kriteria as $k):
              $x = $nilai[$a['id_pemasok']][$k['id_kriteria']];
              $isPembagi = $x == $saw['pembagi'][$k['id_kriteria']]; ?>
            <td class="<?= $isPembagi ? 'terpilih' : '' ?>"><?= angka_ringkas($x) ?></td>
          <?php endforeach; ?>
        </tr>
        <?php endforeach; ?>
        <tr class="baris-pembagi">
          <td>Pembagi</td>
          <?php foreach ($kriteria as $k): ?>
            <td><?= $k['sifat'] === 'benefit' ? 'MAX' : 'MIN' ?> = <?= angka_ringkas($saw['pembagi'][$k['id_kriteria']]) ?></td>
          <?php endforeach; ?>
        </tr>
      </tbody>
    </table>
  </div>
</section>

<!-- ============ LANGKAH 3 ============ -->
<section class="kartu" id="langkah3">
  <span class="langkah">LANGKAH 3</span>
  <h2>Normalisasi (R)</h2>
  <div class="grid grid--2">
    <div class="rumus">Benefit: R<sub>ij</sub> =
      <span class="frac"><span>Nilai A<sub>i</sub>C<sub>j</sub></span><span>MAX (Benefit)</span></span></div>
    <div class="rumus">Cost: R<sub>ij</sub> =
      <span class="frac"><span>MIN (Cost)</span><span>Nilai A<sub>i</sub>C<sub>j</sub></span></span></div>
  </div>
  <div class="tabel-gulir">
    <table>
      <thead>
        <tr>
          <th>Alternatif</th>
          <?php foreach ($kriteria as $k): ?><th><?= e($k['kode_kriteria']) ?></th><?php endforeach; ?>
        </tr>
      </thead>
      <tbody>
        <?php foreach ($alternatif as $a): ?>
        <tr>
          <td><b><?= e($a['kode_alternatif']) ?></b></td>
          <?php foreach ($kriteria as $k):
              $x = $nilai[$a['id_pemasok']][$k['id_kriteria']];
              $p = $saw['pembagi'][$k['id_kriteria']];
              $pecahan = $k['sifat'] === 'benefit'
                  ? angka_ringkas($x) . ' / ' . angka_ringkas($p)
                  : angka_ringkas($p) . ' / ' . angka_ringkas($x); ?>
            <td title="<?= e($pecahan) ?>">
              <?= angka($saw['normal'][$a['id_pemasok']][$k['id_kriteria']]) ?>
              <small style="display:block;color:#8a7d70;font-size:11px"><?= e($pecahan) ?></small>
            </td>
          <?php endforeach; ?>
        </tr>
        <?php endforeach; ?>
      </tbody>
    </table>
  </div>
</section>
<?php endif; ?>

<?php if ($saw['skor']): ?>
<!-- ============ LANGKAH 4 ============ -->
<section class="kartu" id="langkah4">
  <span class="langkah">LANGKAH 4</span>
  <h2>Perangkingan Table (1)</h2>
  <p class="catatan">Setiap nilai normalisasi dikalikan bobot kriterianya: R<sub>ij</sub> × W<sub>j</sub>.</p>
  <div class="tabel-gulir">
    <table>
      <thead>
        <tr>
          <th>Alternatif</th>
          <?php foreach ($kriteria as $k): ?>
            <th><?= e($k['kode_kriteria']) ?><span class="sifat" style="color:#6e6258">× <?= angka((float) $k['bobot'], 2) ?></span></th>
          <?php endforeach; ?>
        </tr>
      </thead>
      <tbody>
        <?php foreach ($alternatif as $a): ?>
        <tr>
          <td><b><?= e($a['kode_alternatif']) ?></b></td>
          <?php foreach ($kriteria as $k): ?>
            <td><?= angka($saw['terbobot'][$a['id_pemasok']][$k['id_kriteria']]) ?></td>
          <?php endforeach; ?>
        </tr>
        <?php endforeach; ?>
      </tbody>
    </table>
  </div>
</section>

<!-- ============ LANGKAH 5 ============ -->
<section class="kartu" id="langkah5">
  <span class="langkah">LANGKAH 5</span>
  <h2>Perangkingan Table (2)</h2>
  <div class="rumus">A<sub>i</sub> = C<sub>1</sub> + C<sub>2</sub> + … + C<sub>n</sub>
     &nbsp;(jumlah nilai terbobot pada satu baris)</div>
  <div class="tabel-gulir">
    <table>
      <thead>
        <tr>
          <th>Alternatif</th>
          <?php foreach ($kriteria as $k): ?><th><?= e($k['kode_kriteria']) ?></th><?php endforeach; ?>
          <th>Hasil</th>
        </tr>
      </thead>
      <tbody>
        <?php foreach ($alternatif as $a): ?>
        <tr>
          <td><b><?= e($a['kode_alternatif']) ?></b></td>
          <?php foreach ($kriteria as $k): ?>
            <td><?= angka($saw['terbobot'][$a['id_pemasok']][$k['id_kriteria']]) ?></td>
          <?php endforeach; ?>
          <td><b><?= angka($saw['skor'][$a['id_pemasok']]) ?></b></td>
        </tr>
        <?php endforeach; ?>
      </tbody>
    </table>
  </div>

  <h3>Peringkat Pemasok Terbaik</h3>
  <div class="tabel-gulir">
    <table>
      <thead><tr><th>Peringkat</th><th>Alternatif</th><th class="kiri">Nama Pemasok</th><th>Hasil (V)</th><th class="kiri">Grafik</th></tr></thead>
      <tbody>
        <?php foreach ($alternatifUrut as $a):
            $v = $saw['skor'][$a['id_pemasok']];
            $r = $saw['peringkat'][$a['id_pemasok']]; ?>
        <tr class="<?= $r === 1 ? 'terbaik' : '' ?>">
          <td><?= $r ?></td>
          <td><?= e($a['kode_alternatif']) ?></td>
          <td class="kiri"><?= e($a['nama_pemasok']) ?></td>
          <td><?= angka($v) ?></td>
          <td class="kiri" style="min-width:160px"><div class="bar"><span style="width:<?= round($v * 100, 1) ?>%"></span></div></td>
        </tr>
        <?php endforeach; ?>
      </tbody>
    </table>
  </div>
</section>
<?php endif; ?>

<?php if (is_pemilik()): ?>
<script>
// Hitung total bobot langsung saat diketik
(function () {
  const input = document.querySelectorAll('.input-bobot');
  const total = document.getElementById('total-bobot');
  const status = document.getElementById('status-bobot');
  function hitung() {
    let t = 0;
    input.forEach(i => t += parseFloat((i.value || '0').replace(',', '.')) || 0);
    total.textContent = t.toFixed(2).replace('.', ',');
    const ok = Math.abs(t - 1) < 0.0001;
    status.textContent = ok ? 'Valid = 1' : 'Belum = 1';
    status.className = 'badge ' + (ok ? 'badge--ok' : 'badge--salah');
  }
  input.forEach(i => i.addEventListener('input', hitung));
})();
</script>
<?php endif; ?>
<?php require __DIR__ . '/includes/footer.php'; ?>
