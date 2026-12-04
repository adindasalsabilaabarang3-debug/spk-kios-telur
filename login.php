<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/auth.php';

if (pengguna()) {
    header('Location: index.php');
    exit;
}

$galat = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    csrf_cek();
    $username = trim((string) ($_POST['username'] ?? ''));
    $password = (string) ($_POST['password'] ?? '');

    $stmt = db()->prepare(
        'SELECT id_pengguna, nama_lengkap, username, password, peran
           FROM pengguna WHERE username = ? AND status_aktif = 1 LIMIT 1'
    );
    $stmt->execute([$username]);
    $akun = $stmt->fetch();

    if ($akun && password_verify($password, $akun['password'])) {
        session_regenerate_id(true);
        unset($akun['password']);
        $_SESSION['pengguna'] = $akun;
        header('Location: index.php');
        exit;
    }
    $galat = 'Username atau password salah.';
}

$judulHalaman = 'Masuk';
require __DIR__ . '/includes/header.php';
?>
<div class="kartu login">
  <h1>Masuk</h1>
  <p class="sub">Modul SPK Kios Telur Kartini</p>
  <?php if ($galat): ?><div class="alert alert--gagal"><?= e($galat) ?></div><?php endif; ?>
  <form method="post" autocomplete="off">
    <?= csrf_field() ?>
    <div style="margin-bottom:12px">
      <label for="username">Username</label>
      <input type="text" id="username" name="username" required autofocus
             value="<?= e($_POST['username'] ?? '') ?>">
    </div>
    <div style="margin-bottom:16px">
      <label for="password">Password</label>
      <input type="password" id="password" name="password" required>
    </div>
    <button class="tombol tombol--cokelat" type="submit" style="width:100%">Masuk</button>
  </form>
  <p class="catatan">Akun awal: <b>bayu</b> / pemilik123 (pemilik) · <b>kasir</b> / kasir123 (kasir)</p>
</div>
<?php require __DIR__ . '/includes/footer.php'; ?>
