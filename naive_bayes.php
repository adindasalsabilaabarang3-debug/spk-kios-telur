<?php
/**
 * Halaman Prediksi Jadwal Restok — Categorical Naive Bayes + Laplace Smoothing
 */
declare(strict_types=1);
require_once __DIR__ . '/includes/auth.php';
require_once __DIR__ . '/includes/fungsi_naive_bayes.php';
wajib_login();

$db = db();

// ------------------------------------------------------------------
// Tambah / hapus data latih
// ------------------------------------------------------------------
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    csrf_cek();
    $aksi = $_POST['aksi'] ?? '';

    if ($aksi === 'tambah_data') {
        $baris = [];
        foreach (NB_ATRIBUT as $kolom => $atr) {
            $v = (string) ($_POST[$kolom] ?? '');
            if (!in_array($v, $atr['nilai'], true)) {
                flash('gagal', "Nilai {$atr['label']} tidak valid.");
                header('Location: naive_bayes.php#data-latih');
                exit;
            }
            $baris[$kolom] = $v;
        }
        $kelas = (string) ($_POST['kelas_restok'] ?? '');
        $tanggal = (string) ($_POST['tanggal_periode'] ?? '');
        if (!isset(NB_KELAS[$kelas]) || !preg_match('/^\d{4}-\d{2}-\d{2}$/', $tanggal)) {
            flash('gagal', 'Kelas keputusan dan tanggal periode wajib diisi dengan benar.');
            header('Location: naive_bayes.php#data-latih');
            exit;
        }
        $stmt = $db->prepare(
            'INSERT INTO dataset_naive_bayes
               (tanggal_periode, momentum_waktu, tren_harga, sisa_stok, pesanan_langganan,
                kelas_restok, sumber_data, keterangan, id_pengguna)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)'
        );
        $stmt->execute([
            $tanggal,
            $baris['momentum_waktu'], $baris['tren_harga'], $baris['sisa_stok'], $baris['pesanan_langganan'],
            $kelas, 'input_manual',
            mb_substr(trim((string) ($_POST['keterangan'] ?? '')), 0, 255) ?: null,
            pengguna()['id_pengguna'],
        ]);
        flash('sukses', 'Data latih baru berhasil ditambahkan. Model langsung memakai data ini.');
        header('Location: naive_bayes.php#data-latih');
        exit;
    }

    if ($aksi === 'hapus_data') {
        if (!is_pemilik()) {
            flash('gagal', 'Hanya pemilik yang dapat menghapus data latih.');
        } else {
            $db->prepare('DELETE FROM dataset_naive_bayes WHERE id_data = ?')->execute([(int) ($_POST['id_data'] ?? 0)]);
            flash('sukses', 'Data latih berhasil dihapus.');
        }
        header('Location: naive_bayes.php#data-latih');
        exit;
    }
}

// ------------------------------------------------------------------
// Data latih & kondisi stok telur ayam saat ini
// ------------------------------------------------------------------
$dataset = $db->query(
    'SELECT id_data, tanggal_periode, momentum_waktu, tren_harga, sisa_stok, pesanan_langganan,
            kelas_restok, sumber_data, keterangan
       FROM dataset_naive_bayes ORDER BY tanggal_periode DESC, id_data DESC'
)->fetchAll();

$stokAyam = $db->query(
    "SELECT COALESCE(SUM(stok_saat_ini), 0) AS stok, COALESCE(SUM(kapasitas_standar), 0) AS kapasitas
       FROM jenis_telur WHERE kategori = 'ayam'"
)->fetch();
$rasioStok = $stokAyam['kapasitas'] > 0 ? $stokAyam['stok'] / $stokAyam['kapasitas'] : 0;
$saranStok = nb_kategori_stok((float) $rasioStok);

// Saran momentum dari hari ini
$saranMomentum = in_array((int) date('N'), [6, 7], true) ? 'Akhir Pekan' : 'Hari Biasa';

// ------------------------------------------------------------------
// Prediksi (form memakai GET agar hasil mudah dibuka ulang)
// ------------------------------------------------------------------
$input = [];
foreach (NB_ATRIBUT as $kolom => $atr) {
    $input[$kolom] = (string) ($_GET[$kolom] ?? '');
}
$sudahPrediksi = isset($_GET['prediksi']);
$nb = $sudahPrediksi ? nb_prediksi($dataset, $input) : null;

$nilaiForm = $input;
if (!$sudahPrediksi) {
    $nilaiForm['momentum_waktu'] = $saranMomentum;
    $nilaiForm['sisa_stok'] = $saranStok;
}

$jumlahKelas = array_fill_keys(array_keys(NB_KELAS), 0);
foreach ($dataset as $d) {
    if (isset($jumlahKelas[$d['kelas_restok']])) {
        $jumlahKelas[$d['kelas_restok']]++;
    }
}

function badge_kelas(string $kelas): string
{
    $cls = str_contains($kelas, 'Cepat') ? 'badge--ramai' : 'badge--sunyi';
    return '<span class="badge ' . $cls . '">' . e($kelas) . '</span>';
}

$judulHalaman = 'Prediksi Restok (Naive Bayes)';
$menuAktif = 'nb';
require __DIR__ . '/includes/header.php';
?>
<h1>Prediksi Jadwal Restok — Naive Bayes</h1>
<p class="sub">Categorical Naive Bayes dengan Laplace Smoothing (α = 1) dari <?= count($dataset) ?> data latih
   (<?= $jumlahKelas['Restok Cepat (Ramai)'] ?> Ramai, <?= $jumlahKelas['Restok Normal (Sunyi)'] ?> Sunyi).</p>

<!-- ============ FORM SIMULASI ============ -->
<section class="kartu" id="form-prediksi">
  <span class="langkah">INPUT</span>
  <h2>Kondisi Pasar Periode Berikutnya</h2>
  <form method="get" action="naive_bayes.php#hasil">
    <input type="hidden" name="prediksi" value="1">
    <div class="form-baris">
      <?php foreach (NB_ATRIBUT as $kolom => $atr): ?>
        <div>
          <label for="<?= e($kolom) ?>"><?= e($atr['kode']) ?> · <?= e($atr['label']) ?></label>
          <select id="<?= e($kolom) ?>" name="<?= e($kolom) ?>" required>
            <option value="">— pilih —</option>
            <?php foreach ($atr['nilai'] as $v): ?>
              <option value="<?= e($v) ?>" <?= $nilaiForm[$kolom] === $v ? 'selected' : '' ?>><?= e($v) ?></option>
            <?php endforeach; ?>
          </select>
          <?php if ($kolom === 'sisa_stok'): ?>
            <div class="petunjuk">Stok telur ayam saat ini <?= number_format((int) $stokAyam['stok'] / 30, 0, ',', '.') ?> baki
              dari <?= number_format((int) $stokAyam['kapasitas'] / 30, 0, ',', '.') ?> baki
              (<?= persen((float) $rasioStok, 1) ?>) → <b><?= e($saranStok) ?></b></div>
          <?php elseif ($kolom === 'momentum_waktu'): ?>
            <div class="petunjuk">Hari ini: <?= e($saranMomentum) ?>. Pilih "Menjelang Hari Raya" bila mendekati hari raya.</div>
          <?php endif; ?>
        </div>
      <?php endforeach; ?>
    </div>
    <div class="aksi">
      <button class="tombol tombol--cokelat" type="submit">Hitung prediksi</button>
      <a class="tombol tombol--garis" href="naive_bayes.php">Reset</a>
    </div>
  </form>
</section>

<?php if ($nb): ?>
  <?php foreach ($nb['error'] as $pesan): ?>
    <div class="alert alert--gagal"><?= e($pesan) ?></div>
  <?php endforeach; ?>

  <?php if ($nb['keputusan']):
      $kelasList = array_keys(NB_KELAS);
      $menang = $nb['keputusan']; ?>
  <!-- ============ HASIL ============ -->
  <section class="hasil kartu" id="hasil">
    <div class="hasil__label">Keputusan jadwal restok</div>
    <div class="hasil__nilai"><?= e($menang) ?></div>
    Tingkat keyakinan relatif <b><?= persen($nb['keyakinan'][$menang]) ?></b>
    (V<sub>NB</sub> <?= e($menang) ?> = <?= nb_angka($nb['posterior'][$menang]) ?>).
    <ul>
      <?php foreach (NB_REKOMENDASI[$menang] as $saran): ?><li><?= e($saran) ?></li><?php endforeach; ?>
    </ul>
  </section>

  <!-- ============ LANGKAH 1: PRIOR ============ -->
  <section class="kartu">
    <span class="langkah">LANGKAH 1</span>
    <h2>Prior Probability</h2>
    <div class="rumus">P(C<sub>j</sub>) = <span class="frac"><span>N(C<sub>j</sub>)</span><span>N<sub>total</sub></span></span></div>
    <div class="tabel-gulir">
      <table>
        <thead><tr><th>Kelas</th><th class="kiri">Keterangan</th><th>N(C<sub>j</sub>)</th><th>N<sub>total</sub></th><th>P(C<sub>j</sub>)</th></tr></thead>
        <tbody>
          <?php foreach ($nb['prior'] as $kelas => $pr): ?>
          <tr>
            <td><?= e(NB_KELAS[$kelas]) ?></td>
            <td class="kiri"><?= badge_kelas($kelas) ?></td>
            <td><?= $pr['n'] ?></td>
            <td><?= $nb['n_total'] ?></td>
            <td><?= $pr['n'] ?>/<?= $nb['n_total'] ?> = <b><?= nb_angka($pr['p'], 4) ?></b></td>
          </tr>
          <?php endforeach; ?>
        </tbody>
      </table>
    </div>
  </section>

  <!-- ============ LANGKAH 2: LIKELIHOOD ============ -->
  <section class="kartu">
    <span class="langkah">LANGKAH 2</span>
    <h2>Conditional Probability (Likelihood + Laplace Smoothing)</h2>
    <div class="rumus">P(X<sub>i</sub> = x<sub>i</sub> | C<sub>j</sub>) =
      <span class="frac"><span>count(X<sub>i</sub> = x<sub>i</sub> dan C<sub>j</sub>) + 1</span><span>N(C<sub>j</sub>) + k<sub>i</sub></span></span>
    </div>
    <p class="catatan">k<sub>i</sub> = jumlah nilai unik atribut ke-i. Penambahan +1 mencegah probabilitas nol (zero-frequency).</p>

    <h3>Likelihood untuk input yang dipilih</h3>
    <div class="tabel-gulir">
      <table>
        <thead>
          <tr>
            <th>Atribut</th><th class="kiri">Nilai input</th><th>k<sub>i</sub></th>
            <?php foreach ($kelasList as $kelas): ?><th><?= e(NB_KELAS[$kelas]) ?> · <?= e($kelas) ?></th><?php endforeach; ?>
          </tr>
        </thead>
        <tbody>
          <?php foreach (NB_ATRIBUT as $kolom => $atr): ?>
          <tr>
            <td><?= e($atr['kode']) ?></td>
            <td class="kiri"><?= e($atr['label']) ?> = <b><?= e($input[$kolom]) ?></b></td>
            <td><?= count($atr['nilai']) ?></td>
            <?php foreach ($kelasList as $kelas): $l = $nb['likelihood'][$kolom][$kelas]; ?>
              <td>(<?= $l['count'] ?> + 1) / (<?= $l['n'] ?> + <?= $l['k'] ?>) = <b><?= nb_angka($l['p'], 4) ?></b></td>
            <?php endforeach; ?>
          </tr>
          <?php endforeach; ?>
        </tbody>
      </table>
    </div>

    <details class="lipat">
      <summary>Tampilkan tabel probabilitas lengkap semua nilai atribut</summary>
      <?php foreach (NB_ATRIBUT as $kolom => $atr): ?>
        <h3><?= e($atr['kode']) ?> · <?= e($atr['label']) ?> (k = <?= count($atr['nilai']) ?>)</h3>
        <div class="tabel-gulir">
          <table>
            <thead>
              <tr>
                <th class="kiri">Nilai</th>
                <?php foreach ($kelasList as $kelas): ?>
                  <th>count | <?= e(NB_KELAS[$kelas]) ?></th><th>P(x | <?= e(NB_KELAS[$kelas]) ?>)</th>
                <?php endforeach; ?>
              </tr>
            </thead>
            <tbody>
              <?php foreach ($atr['nilai'] as $v): ?>
              <tr class="<?= $input[$kolom] === $v ? 'terpilih' : '' ?>">
                <td class="kiri"><?= e($v) ?></td>
                <?php foreach ($kelasList as $kelas): $sel = $nb['tabel'][$kolom][$v][$kelas]; ?>
                  <td><?= $sel['count'] ?></td>
                  <td>(<?= $sel['count'] ?>+1)/(<?= $sel['n'] ?>+<?= $sel['k'] ?>) = <?= nb_angka($sel['p'], 4) ?></td>
                <?php endforeach; ?>
              </tr>
              <?php endforeach; ?>
            </tbody>
          </table>
        </div>
      <?php endforeach; ?>
    </details>
  </section>

  <!-- ============ LANGKAH 3: POSTERIOR ============ -->
  <section class="kartu">
    <span class="langkah">LANGKAH 3</span>
    <h2>Posterior Probability</h2>
    <div class="rumus">V<sub>NB</sub>(C<sub>j</sub>) = P(C<sub>j</sub>) × ∏<sub>i=1</sub><sup>4</sup> P(X<sub>i</sub> = x<sub>i</sub> | C<sub>j</sub>)</div>
    <div class="tabel-gulir">
      <table>
        <thead><tr><th>Kelas</th><th class="kiri">Perhitungan</th><th>V<sub>NB</sub></th></tr></thead>
        <tbody>
          <?php foreach ($kelasList as $kelas):
              $faktor = [nb_angka($nb['prior'][$kelas]['p'], 4)];
              foreach (NB_ATRIBUT as $kolom => $atr) {
                  $faktor[] = nb_angka($nb['likelihood'][$kolom][$kelas]['p'], 4);
              } ?>
          <tr class="<?= $kelas === $menang ? 'terbaik' : '' ?>">
            <td><?= badge_kelas($kelas) ?></td>
            <td class="kiri"><?= implode(' × ', $faktor) ?></td>
            <td><b><?= nb_angka($nb['posterior'][$kelas], 6) ?></b></td>
          </tr>
          <?php endforeach; ?>
        </tbody>
      </table>
    </div>
  </section>

  <!-- ============ LANGKAH 4: KEPUTUSAN ============ -->
  <section class="kartu">
    <span class="langkah">LANGKAH 4</span>
    <h2>Keputusan Akhir</h2>
    <div class="rumus">Keyakinan(C<sub>j</sub>) = <span class="frac"><span>V<sub>NB</sub>(C<sub>j</sub>)</span><span>Σ V<sub>NB</sub></span></span> × 100%</div>
    <div class="grid grid--2">
      <?php foreach ($kelasList as $kelas): ?>
        <div class="statistik">
          <div class="statistik__label"><?= e(NB_KELAS[$kelas]) ?> · <?= e($kelas) ?></div>
          <div class="statistik__nilai"><?= persen($nb['keyakinan'][$kelas]) ?></div>
          <div class="bar"><span style="width:<?= round($nb['keyakinan'][$kelas] * 100, 2) ?>%"></span></div>
        </div>
      <?php endforeach; ?>
    </div>
    <p class="catatan">Karena V<sub>NB</sub>(<?= e($menang) ?>) lebih besar, sistem memilih kelas
      <b><?= e($menang) ?></b>.</p>
  </section>
  <?php endif; ?>
<?php endif; ?>

<!-- ============ DATA LATIH ============ -->
<section class="kartu" id="data-latih">
  <span class="langkah">DATA LATIH</span>
  <h2>Tambah Data Latih Baru</h2>
  <p class="catatan">Isi kondisi yang benar-benar terjadi beserta keputusan restok yang tepat. Model langsung belajar dari data baru.</p>
  <form method="post">
    <?= csrf_field() ?>
    <input type="hidden" name="aksi" value="tambah_data">
    <div class="form-baris">
      <div>
        <label for="tanggal_periode">Tanggal periode</label>
        <input type="date" id="tanggal_periode" name="tanggal_periode" value="<?= e(date('Y-m-d')) ?>" required>
      </div>
      <?php foreach (NB_ATRIBUT as $kolom => $atr): ?>
        <div>
          <label for="t_<?= e($kolom) ?>"><?= e($atr['label']) ?></label>
          <select id="t_<?= e($kolom) ?>" name="<?= e($kolom) ?>" required>
            <?php foreach ($atr['nilai'] as $v): ?>
              <option value="<?= e($v) ?>" <?= ($input[$kolom] ?: $nilaiForm[$kolom]) === $v ? 'selected' : '' ?>><?= e($v) ?></option>
            <?php endforeach; ?>
          </select>
        </div>
      <?php endforeach; ?>
      <div>
        <label for="kelas_restok">Keputusan (kelas)</label>
        <select id="kelas_restok" name="kelas_restok" required>
          <?php foreach (NB_KELAS as $kelas => $kode): ?>
            <option value="<?= e($kelas) ?>" <?= ($nb['keputusan'] ?? '') === $kelas ? 'selected' : '' ?>><?= e($kode) ?> · <?= e($kelas) ?></option>
          <?php endforeach; ?>
        </select>
      </div>
      <div>
        <label for="keterangan">Keterangan</label>
        <input type="text" id="keterangan" name="keterangan" maxlength="255" placeholder="contoh: banyak pesanan kue">
      </div>
    </div>
    <div class="aksi"><button class="tombol tombol--cokelat" type="submit">Simpan data latih</button></div>
  </form>

  <details class="lipat" style="margin-top:16px">
    <summary>Lihat seluruh data latih (<?= count($dataset) ?> baris)</summary>
    <div class="tabel-gulir">
      <table>
        <thead>
          <tr>
            <th>No</th><th>Tanggal</th><th>X1 Momentum</th><th>X2 Tren Harga</th><th>X3 Sisa Stok</th>
            <th>X4 Pesanan</th><th>Kelas</th><th>Sumber</th><th class="kiri">Keterangan</th>
            <?php if (is_pemilik()): ?><th>Aksi</th><?php endif; ?>
          </tr>
        </thead>
        <tbody>
          <?php foreach ($dataset as $i => $d): ?>
          <tr>
            <td><?= $i + 1 ?></td>
            <td><?= e(date('d-m-Y', strtotime($d['tanggal_periode']))) ?></td>
            <td><?= e($d['momentum_waktu']) ?></td>
            <td><?= e($d['tren_harga']) ?></td>
            <td><?= e($d['sisa_stok']) ?></td>
            <td><?= e($d['pesanan_langganan']) ?></td>
            <td><?= badge_kelas($d['kelas_restok']) ?></td>
            <td><?= e($d['sumber_data']) ?></td>
            <td class="kiri"><?= e($d['keterangan'] ?? '') ?></td>
            <?php if (is_pemilik()): ?>
            <td>
              <form method="post" onsubmit="return confirm('Hapus data latih ini?')">
                <?= csrf_field() ?>
                <input type="hidden" name="aksi" value="hapus_data">
                <input type="hidden" name="id_data" value="<?= (int) $d['id_data'] ?>">
                <button class="tombol tombol--hapus tombol--kecil" type="submit">Hapus</button>
              </form>
            </td>
            <?php endif; ?>
          </tr>
          <?php endforeach; ?>
        </tbody>
      </table>
    </div>
  </details>
</section>
<?php require __DIR__ . '/includes/footer.php'; ?>
