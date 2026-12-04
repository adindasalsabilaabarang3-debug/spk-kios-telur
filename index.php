<?php
/**
 * Dashboard ringkas modul SPK
 */
declare(strict_types=1);
require_once __DIR__ . '/includes/auth.php';
require_once __DIR__ . '/includes/fungsi_saw.php';
require_once __DIR__ . '/includes/fungsi_naive_bayes.php';
wajib_login();

$db = db();

// Ringkasan stok
$stok = $db->query(
    'SELECT nama_jenis, kategori, satuan_dasar, satuan_kemasan, isi_per_kemasan, stok_saat_ini, kapasitas_standar
       FROM jenis_telur ORDER BY id_jenis'
)->fetchAll();

// SAW: pemasok terbaik
[$kriteria, $alternatif, $nilai] = saw_ambil_data($db);
$saw = saw_hitung($kriteria, $alternatif, $nilai);
$terbaik = null;
if ($saw['peringkat']) {
    $idTerbaik = array_search(1, $saw['peringkat'], true);
    foreach ($alternatif as $a) {
        if ($a['id_pemasok'] == $idTerbaik) {
            $terbaik = $a + ['skor' => $saw['skor'][$idTerbaik]];
        }
    }
}

$jumlahData = (int) $db->query('SELECT COUNT(*) FROM dataset_naive_bayes')->fetchColumn();
$kerugian = (float) $db->query(
    "SELECT COALESCE(SUM(nilai_kerugian), 0) FROM telur_rusak
      WHERE tanggal >= DATE_FORMAT(CURRENT_DATE, '%Y-%m-01')"
)->fetchColumn();

$judulHalaman = 'Dashboard SPK';
$menuAktif = 'dashboard';
require __DIR__ . '/includes/header.php';
?>
<h1>Selamat datang, <?= e(pengguna()['nama_lengkap']) ?></h1>
<p class="sub">Ringkasan stok dan hasil Sistem Pendukung Keputusan Kios Telur Kartini.</p>

<div class="grid grid--3" style="margin-bottom:20px">
  <div class="statistik">
    <div class="statistik__label">Pemasok telur ayam terbaik (SAW)</div>
    <div class="statistik__nilai"><?= $terbaik ? e($terbaik['kode_alternatif']) : '-' ?></div>
    <div><?= $terbaik ? e($terbaik['nama_pemasok']) . ' · V = ' . angka($terbaik['skor']) : 'Periksa bobot & nilai pemasok' ?></div>
  </div>
  <div class="statistik">
    <div class="statistik__label">Data latih Naive Bayes</div>
    <div class="statistik__nilai"><?= $jumlahData ?> baris</div>
    <div><a href="naive_bayes.php">Buat prediksi jadwal restok →</a></div>
  </div>
  <div class="statistik">
    <div class="statistik__label">Kerugian telur rusak bulan ini</div>
    <div class="statistik__nilai"><?= rupiah($kerugian) ?></div>
    <div>Pecah, retak, dan busuk yang tercatat</div>
  </div>
</div>

<section class="kartu">
  <h2>Stok Saat Ini</h2>
  <div class="tabel-gulir">
    <table>
      <thead>
        <tr><th class="kiri">Jenis Telur</th><th>Stok</th><th>Kapasitas</th><th>Persentase</th><th>Kategori X3</th></tr>
      </thead>
      <tbody>
        <?php foreach ($stok as $s):
            $rasio = $s['kapasitas_standar'] > 0 ? $s['stok_saat_ini'] / $s['kapasitas_standar'] : 0;
            $isi = (int) $s['isi_per_kemasan'];
            $kemasan = intdiv((int) $s['stok_saat_ini'], $isi);
            $sisa = (int) $s['stok_saat_ini'] % $isi; ?>
        <tr>
          <td class="kiri"><?= e($s['nama_jenis']) ?></td>
          <td><?= $kemasan ?> <?= e($s['satuan_kemasan']) ?><?= $sisa ? ' + ' . $sisa . ' ' . e($s['satuan_dasar']) : '' ?></td>
          <td><?= (int) $s['kapasitas_standar'] / $isi ?> <?= e($s['satuan_kemasan']) ?></td>
          <td style="min-width:140px"><?= persen($rasio, 1) ?><div class="bar"><span style="width:<?= min(100, round($rasio * 100, 1)) ?>%"></span></div></td>
          <td><?= e(nb_kategori_stok($rasio)) ?></td>
        </tr>
        <?php endforeach; ?>
      </tbody>
    </table>
  </div>
</section>

<div class="grid grid--2">
  <a class="kartu" href="saw.php" style="text-decoration:none;color:inherit">
    <span class="langkah">SAW</span>
    <h2>Pemilihan Pemasok Telur Ayam</h2>
    <p class="catatan">Tabel awal, 5 langkah perhitungan, dan peringkat pemasok.</p>
  </a>
  <a class="kartu" href="naive_bayes.php" style="text-decoration:none;color:inherit">
    <span class="langkah">NAIVE BAYES</span>
    <h2>Prediksi Jadwal Restok</h2>
    <p class="catatan">Prior, likelihood dengan Laplace smoothing, posterior, dan rekomendasi restok.</p>
  </a>
</div>
<?php require __DIR__ . '/includes/footer.php'; ?>
