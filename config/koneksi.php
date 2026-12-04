<?php
/**
 * Koneksi database (PDO) — Kios Telur Kartini
 * Sesuaikan DB_USER / DB_PASS bila MySQL XAMPP kalian memakai password.
 */
declare(strict_types=1);

const DB_HOST = 'localhost';
const DB_NAME = 'db_kios_telur_kartini';
const DB_USER = 'root';
const DB_PASS = '';

date_default_timezone_set('Asia/Makassar'); // WITA (Sulawesi Utara)

function db(): PDO
{
    static $pdo = null;
    if ($pdo === null) {
        try {
            $pdo = new PDO(
                'mysql:host=' . DB_HOST . ';dbname=' . DB_NAME . ';charset=utf8mb4',
                DB_USER,
                DB_PASS,
                [
                    PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
                    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
                    PDO::ATTR_EMULATE_PREPARES   => false,
                ]
            );
        } catch (PDOException $e) {
            http_response_code(500);
            exit('<h3 style="font-family:sans-serif">Koneksi database gagal.</h3>'
               . '<p style="font-family:sans-serif">Pastikan MySQL di XAMPP sudah Start dan file '
               . '<b>db_spk_kios_telur.sql</b> sudah diimpor.<br>Pesan: '
               . htmlspecialchars($e->getMessage()) . '</p>');
        }
    }
    return $pdo;
}
