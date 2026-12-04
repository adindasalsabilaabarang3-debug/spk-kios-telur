<?php
/** @var string $judulHalaman  @var string $menuAktif */
$judulHalaman = $judulHalaman ?? 'SPK Kios Telur Kartini';
$menuAktif    = $menuAktif ?? '';
$user         = pengguna();
$menu = [
    'dashboard' => ['index.php', 'Dashboard SPK'],
    'saw'       => ['saw.php', 'Pemilihan Pemasok (SAW)'],
    'nb'        => ['naive_bayes.php', 'Prediksi Restok (Naive Bayes)'],
];
?>
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title><?= e($judulHalaman) ?> · Kios Telur Kartini</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/css/style.css">
</head>
<body>
<header class="topbar">
  <div class="topbar__inner">
    <a class="brand" href="index.php">
      <span class="brand__logo" aria-hidden="true">🥚</span>
      <span>
        <strong>Kios Telur Kartini</strong>
        <small>Sistem Pendukung Keputusan</small>
      </span>
    </a>
    <?php if ($user): ?>
    <button class="nav-toggle" type="button" aria-label="Buka menu"
            onclick="document.body.classList.toggle('nav-open')">☰</button>
    <nav class="nav">
      <?php foreach ($menu as $kunci => [$url, $label]): ?>
        <a href="<?= e($url) ?>" class="<?= $menuAktif === $kunci ? 'aktif' : '' ?>"><?= e($label) ?></a>
      <?php endforeach; ?>
      <span class="nav__user"><?= e($user['nama_lengkap']) ?> · <?= e(ucfirst($user['peran'])) ?></span>
      <a href="logout.php" class="nav__keluar">Keluar</a>
    </nav>
    <?php endif; ?>
  </div>
</header>
<main class="wadah">
<?php foreach (ambil_flash() as $f): ?>
  <div class="alert alert--<?= e($f['jenis']) ?>"><?= e($f['pesan']) ?></div>
<?php endforeach; ?>
