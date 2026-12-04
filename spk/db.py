"""
Database SQLite untuk versi Streamlit.

File database dibuat otomatis (data/kios_telur.db) dan diisi data bawaan yang
sama dengan database/db_spk_kios_telur.sql, jadi tidak perlu MySQL/XAMPP.
Hanya tabel yang dipakai modul SPK yang disalin.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.environ.get("SPK_DB_PATH", Path(__file__).resolve().parent.parent / "data" / "kios_telur.db"))

SKEMA = """
CREATE TABLE IF NOT EXISTS pengguna (
  id_pengguna   INTEGER PRIMARY KEY AUTOINCREMENT,
  nama_lengkap  TEXT NOT NULL,
  username      TEXT NOT NULL UNIQUE,
  password      TEXT NOT NULL,
  peran         TEXT NOT NULL CHECK (peran IN ('pemilik','kasir')),
  status_aktif  INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS pemasok (
  id_pemasok       INTEGER PRIMARY KEY AUTOINCREMENT,
  kode_pemasok     TEXT NOT NULL UNIQUE,
  kode_alternatif  TEXT UNIQUE,
  nama_pemasok     TEXT NOT NULL,
  asal_daerah      TEXT NOT NULL,
  jenis_pasokan    TEXT NOT NULL,
  status_aktif     INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS jenis_telur (
  id_jenis           INTEGER PRIMARY KEY AUTOINCREMENT,
  nama_jenis         TEXT NOT NULL,
  kategori           TEXT NOT NULL,
  satuan_dasar       TEXT NOT NULL,
  satuan_kemasan     TEXT NOT NULL,
  isi_per_kemasan    INTEGER NOT NULL,
  kapasitas_standar  INTEGER NOT NULL,
  stok_saat_ini      INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS telur_rusak (
  id_rusak        INTEGER PRIMARY KEY AUTOINCREMENT,
  tanggal         TEXT NOT NULL,
  id_jenis        INTEGER NOT NULL,
  jumlah          INTEGER NOT NULL,
  jenis_kerusakan TEXT NOT NULL,
  nilai_kerugian  REAL NOT NULL DEFAULT 0,
  keterangan      TEXT
);
CREATE TABLE IF NOT EXISTS kriteria_saw (
  id_kriteria    INTEGER PRIMARY KEY AUTOINCREMENT,
  kode_kriteria  TEXT NOT NULL UNIQUE,
  nama_kriteria  TEXT NOT NULL,
  sifat          TEXT NOT NULL CHECK (sifat IN ('benefit','cost')),
  bobot          REAL NOT NULL CHECK (bobot >= 0 AND bobot <= 1),
  satuan         TEXT,
  urutan         INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS nilai_pemasok (
  id_nilai     INTEGER PRIMARY KEY AUTOINCREMENT,
  id_pemasok   INTEGER NOT NULL,
  id_kriteria  INTEGER NOT NULL,
  nilai        REAL NOT NULL CHECK (nilai > 0),
  UNIQUE (id_pemasok, id_kriteria)
);
CREATE TABLE IF NOT EXISTS dataset_naive_bayes (
  id_data            INTEGER PRIMARY KEY AUTOINCREMENT,
  tanggal_periode    TEXT NOT NULL,
  momentum_waktu     TEXT NOT NULL,
  tren_harga         TEXT NOT NULL,
  sisa_stok          TEXT NOT NULL,
  pesanan_langganan  TEXT NOT NULL,
  kelas_restok       TEXT NOT NULL,
  sumber_data        TEXT NOT NULL DEFAULT 'input_manual',
  keterangan         TEXT,
  id_pengguna        INTEGER
);
"""

# Hash bcrypt sama dengan file SQL (bayu / pemilik123, kasir / kasir123)
PENGGUNA = [
    (1, "Bayu (Pemilik)", "bayu", "$2y$10$lGHu7gTMTfblsCq9YfBubOOYaSaCOsW5IMz3bkYakMgvvj5fuzi7i", "pemilik"),
    (2, "Kasir Kios", "kasir", "$2y$10$4zj84eLzYCzrlDt2eJYtMeyNBnSidKFCp53LFMbXYDFzbEhEOO7mO", "kasir"),
]

PEMASOK = [
    (1, "PMS-001", "A1", "Agen Telur Malalayang", "Manado", "ayam"),
    (2, "PMS-002", "A2", "Peternakan Mapanget Jaya", "Manado", "ayam"),
    (3, "PMS-003", "A3", "CV Sumber Ternak Kairagi", "Manado", "ayam"),
    (4, "PMS-004", "A4", "Distributor Telur Paal Dua", "Manado", "ayam"),
    (5, "PMS-005", "A5", "Mitra Tani Wenang", "Manado", "ayam"),
    (6, "PMS-006", None, "Peternak Itik Tondano", "Tondano", "bebek"),
    (7, "PMS-007", None, "Peternakan Puyuh Bitung", "Bitung", "puyuh"),
]

JENIS_TELUR = [
    (1, "Telur Ayam Besar", "ayam", "butir", "baki", 30, 6000, 2400),
    (2, "Telur Ayam PS", "ayam", "butir", "baki", 30, 6000, 4176),
    (3, "Telur Ayam PKB", "ayam", "butir", "baki", 30, 6000, 3288),
    (4, "Telur Ayam KS", "ayam", "butir", "baki", 30, 3000, 900),
    (5, "Telur Bebek Besar/Kecil", "bebek", "butir", "baki", 30, 600, 350),
    (6, "Telur Puyuh (Mika)", "puyuh", "mika", "mika", 1, 50, 20),
]

TELUR_RUSAK = [
    (1, "2026-12-01 07:10:00", 2, 45, "pecah", 82500, "Pecah saat bongkar muat kiriman PS"),
    (2, "2026-12-01 07:15:00", 1, 30, "retak", 61000, "Retak dari perjalanan Manado"),
    (3, "2026-12-02 17:00:00", 3, 12, "busuk", 19600, "Stok lama di rak bawah, kurang rotasi"),
]

KRITERIA = [
    (1, "C1", "Harga Beli Telur PS per Baki", "cost", 0.30, "Rp/baki", 1),
    (2, "C2", "Persentase Telur Pecah/Retak", "cost", 0.25, "%", 2),
    (3, "C3", "Ketepatan Waktu Pengiriman", "benefit", 0.20, "skor", 3),
    (4, "C4", "Konsistensi Grading Ukuran & Kebersihan Cangkang", "benefit", 0.15, "skor", 4),
    (5, "C5", "Kapasitas Stok Siap Kirim", "benefit", 0.10, "baki", 5),
]

MATRIKS = {
    1: [55000, 2.5, 85, 80, 300],
    2: [53500, 3.8, 75, 70, 500],
    3: [56000, 1.6, 92, 90, 400],
    4: [54000, 2.9, 80, 78, 600],
    5: [57000, 2.0, 88, 85, 250],
}

R, S = "Restok Cepat (Ramai)", "Restok Normal (Sunyi)"
DATASET = [
    ("2026-05-23", "Menjelang Hari Raya", "Naik", "Sedikit", "Tinggi", R, "Menjelang Idul Adha, permintaan kue & lauk naik"),
    ("2026-05-26", "Menjelang Hari Raya", "Naik", "Sedang", "Tinggi", R, "H-1 Idul Adha"),
    ("2026-06-02", "Hari Biasa", "Stabil", "Banyak", "Rendah", S, "Awal bulan, pembeli normal"),
    ("2026-06-06", "Akhir Pekan", "Stabil", "Sedikit", "Tinggi", R, "Pesanan warung makan untuk akhir pekan"),
    ("2026-06-10", "Hari Biasa", "Turun", "Banyak", "Rendah", S, "Harga turun, stok menumpuk"),
    ("2026-06-17", "Hari Biasa", "Stabil", "Sedang", "Rendah", S, "Pertengahan bulan sepi"),
    ("2026-06-21", "Akhir Pekan", "Naik", "Sedang", "Tinggi", R, "Banyak hajatan keluarga"),
    ("2026-06-24", "Hari Biasa", "Turun", "Sedang", "Rendah", S, "Akhir bulan, daya beli turun"),
    ("2026-07-01", "Hari Biasa", "Naik", "Sedikit", "Tinggi", R, "Gajian, toko kue borong telur"),
    ("2026-07-05", "Akhir Pekan", "Stabil", "Banyak", "Rendah", S, "Akhir pekan tapi stok masih banyak"),
    ("2026-07-08", "Hari Biasa", "Stabil", "Banyak", "Rendah", S, "Penjualan eceran biasa"),
    ("2026-07-11", "Akhir Pekan", "Naik", "Sedikit", "Tinggi", R, "Persiapan HUT Kota Manado"),
    ("2026-07-15", "Hari Biasa", "Turun", "Banyak", "Rendah", S, "Pasokan Manado melimpah"),
    ("2026-07-22", "Hari Biasa", "Naik", "Sedang", "Tinggi", R, "Pesanan langganan rumah makan melonjak"),
    ("2026-07-30", "Menjelang Hari Raya", "Naik", "Sedikit", "Tinggi", R, "Menjelang Pengucapan Syukur Minahasa"),
    ("2026-08-04", "Hari Biasa", "Turun", "Sedang", "Rendah", S, "Setelah musim pengucapan, pasar sepi"),
    ("2026-08-08", "Akhir Pekan", "Stabil", "Sedang", "Tinggi", R, "Pesanan rumah makan meningkat"),
    ("2026-08-12", "Hari Biasa", "Stabil", "Banyak", "Rendah", S, "Penjualan stabil"),
    ("2026-08-15", "Akhir Pekan", "Naik", "Sedang", "Tinggi", R, "Menjelang HUT RI, lomba & syukuran"),
    ("2026-08-26", "Hari Biasa", "Turun", "Banyak", "Rendah", S, "Harga di peternak turun"),
    ("2026-09-02", "Hari Biasa", "Naik", "Sedikit", "Rendah", R, "Stok menipis karena kiriman terlambat"),
    ("2026-09-09", "Hari Biasa", "Stabil", "Sedang", "Rendah", S, "Hari biasa, permintaan normal"),
    ("2026-09-13", "Akhir Pekan", "Turun", "Banyak", "Rendah", S, "Akhir pekan hujan, pembeli sedikit"),
    ("2026-09-19", "Akhir Pekan", "Stabil", "Sedikit", "Tinggi", R, "Banyak acara pernikahan"),
    ("2026-10-07", "Hari Biasa", "Turun", "Sedang", "Rendah", S, "Harga turun, pembeli menunggu"),
    ("2026-10-14", "Hari Biasa", "Stabil", "Banyak", "Tinggi", S, "Langganan tinggi, stok masih banyak"),
    ("2026-10-24", "Akhir Pekan", "Naik", "Sedikit", "Rendah", R, "Akhir pekan ramai pembeli eceran"),
    ("2026-11-07", "Akhir Pekan", "Stabil", "Sedang", "Tinggi", R, "Banyak pesanan syukuran & kue ulang tahun"),
    ("2026-11-18", "Hari Biasa", "Turun", "Sedang", "Rendah", S, "Pertengahan bulan, pasar lesu"),
    ("2026-11-28", "Menjelang Hari Raya", "Naik", "Sedang", "Tinggi", R, "Awal Adven, toko kue mulai produksi kue Natal"),
]


def koneksi() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def siapkan() -> None:
    """Buat tabel & isi data bawaan bila database masih kosong."""
    with koneksi() as c:
        c.executescript(SKEMA)
        if c.execute("SELECT COUNT(*) FROM pengguna").fetchone()[0]:
            return
        c.executemany(
            "INSERT INTO pengguna (id_pengguna,nama_lengkap,username,password,peran) VALUES (?,?,?,?,?)",
            PENGGUNA,
        )
        c.executemany(
            "INSERT INTO pemasok (id_pemasok,kode_pemasok,kode_alternatif,nama_pemasok,asal_daerah,jenis_pasokan)"
            " VALUES (?,?,?,?,?,?)",
            PEMASOK,
        )
        c.executemany(
            "INSERT INTO jenis_telur (id_jenis,nama_jenis,kategori,satuan_dasar,satuan_kemasan,"
            "isi_per_kemasan,kapasitas_standar,stok_saat_ini) VALUES (?,?,?,?,?,?,?,?)",
            JENIS_TELUR,
        )
        c.executemany(
            "INSERT INTO telur_rusak (id_rusak,tanggal,id_jenis,jumlah,jenis_kerusakan,nilai_kerugian,keterangan)"
            " VALUES (?,?,?,?,?,?,?)",
            TELUR_RUSAK,
        )
        c.executemany(
            "INSERT INTO kriteria_saw (id_kriteria,kode_kriteria,nama_kriteria,sifat,bobot,satuan,urutan)"
            " VALUES (?,?,?,?,?,?,?)",
            KRITERIA,
        )
        c.executemany(
            "INSERT INTO nilai_pemasok (id_pemasok,id_kriteria,nilai) VALUES (?,?,?)",
            [(p, k + 1, v) for p, baris in MATRIKS.items() for k, v in enumerate(baris)],
        )
        c.executemany(
            "INSERT INTO dataset_naive_bayes (tanggal_periode,momentum_waktu,tren_harga,sisa_stok,"
            "pesanan_langganan,kelas_restok,sumber_data,keterangan,id_pengguna) VALUES (?,?,?,?,?,?,'dummy',?,1)",
            DATASET,
        )


def semua(sql: str, params: tuple = ()) -> list[dict]:
    with koneksi() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


def satu(sql: str, params: tuple = ()):
    with koneksi() as c:
        return c.execute(sql, params).fetchone()


def ubah(sql: str, params: tuple = ()) -> None:
    with koneksi() as c:
        c.execute(sql, params)


def ubah_banyak(sql: str, daftar: list[tuple]) -> None:
    with koneksi() as c:
        c.executemany(sql, daftar)


def saw_ambil_data():
    kriteria = semua(
        "SELECT id_kriteria, kode_kriteria, nama_kriteria, sifat, bobot, satuan"
        " FROM kriteria_saw ORDER BY urutan, kode_kriteria"
    )
    alternatif = semua(
        "SELECT id_pemasok, kode_alternatif, nama_pemasok, asal_daerah FROM pemasok"
        " WHERE kode_alternatif IS NOT NULL AND status_aktif = 1 AND jenis_pasokan = 'ayam'"
        " ORDER BY LENGTH(kode_alternatif), kode_alternatif"
    )
    nilai: dict = {}
    for b in semua("SELECT id_pemasok, id_kriteria, nilai FROM nilai_pemasok"):
        nilai.setdefault(b["id_pemasok"], {})[b["id_kriteria"]] = float(b["nilai"])
    return kriteria, alternatif, nilai
