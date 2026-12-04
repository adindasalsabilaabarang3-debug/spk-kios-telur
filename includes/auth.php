<?php
/**
 * Sesi login, proteksi CSRF, flash message, dan helper format angka.
 */
declare(strict_types=1);

require_once __DIR__ . '/../config/koneksi.php';

if (session_status() !== PHP_SESSION_ACTIVE) {
    session_start();
}

function e(mixed $teks): string
{
    return htmlspecialchars((string) $teks, ENT_QUOTES, 'UTF-8');
}

function pengguna(): ?array
{
    return $_SESSION['pengguna'] ?? null;
}

function wajib_login(): void
{
    if (!pengguna()) {
        header('Location: login.php');
        exit;
    }
}

function is_pemilik(): bool
{
    return (pengguna()['peran'] ?? '') === 'pemilik';
}

function csrf_token(): string
{
    if (empty($_SESSION['csrf'])) {
        $_SESSION['csrf'] = bin2hex(random_bytes(16));
    }
    return $_SESSION['csrf'];
}

function csrf_field(): string
{
    return '<input type="hidden" name="csrf" value="' . e(csrf_token()) . '">';
}

function csrf_cek(): void
{
    if (!hash_equals($_SESSION['csrf'] ?? '', (string) ($_POST['csrf'] ?? ''))) {
        http_response_code(400);
        exit('Token formulir tidak valid. Muat ulang halaman lalu coba lagi.');
    }
}

function flash(string $jenis, string $pesan): void
{
    $_SESSION['flash'][] = ['jenis' => $jenis, 'pesan' => $pesan];
}

function ambil_flash(): array
{
    $isi = $_SESSION['flash'] ?? [];
    unset($_SESSION['flash']);
    return $isi;
}

/** Format angka gaya Indonesia: 0,9533 / 55.000 */
function angka(float $nilai, int $desimal = 4): string
{
    return number_format($nilai, $desimal, ',', '.');
}

/** Tampilkan angka tanpa nol berlebih: 2,50 -> 2,5 ; 55000,00 -> 55.000 */
function angka_ringkas(float $nilai): string
{
    $desimal = (floor($nilai) == $nilai) ? 0 : 2;
    $hasil = number_format($nilai, $desimal, ',', '.');
    return $desimal ? rtrim(rtrim($hasil, '0'), ',') : $hasil;
}

function rupiah(float $nilai): string
{
    return 'Rp ' . number_format($nilai, 0, ',', '.');
}

function persen(float $nilai, int $desimal = 2): string
{
    return number_format($nilai * 100, $desimal, ',', '.') . '%';
}
