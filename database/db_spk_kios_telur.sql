-- =====================================================================
--  db_spk_kios_telur.sql
--  Sistem Informasi Kios Telur Kartini + Modul SPK (SAW & Naive Bayes)
--  Database : db_kios_telur_kartini   |   Engine : InnoDB   |   utf8mb4
--  Target   : XAMPP (MariaDB 10.4+ / MySQL 8+), diimpor lewat phpMyAdmin
-- ---------------------------------------------------------------------
--  ISI FILE
--   Bagian A : 10 tabel inti (pengguna, jenis_telur, pemasok, stok_masuk,
--              penjualan, detail_jual, pelanggan, telur_rusak,
--              pengeluaran, stok_opname)
--   Bagian B : 3 tabel SPK (kriteria_saw, nilai_pemasok,
--              dataset_naive_bayes)
--   Bagian C : Data master riil (Manado, Tondano, Bitung) + contoh transaksi
--   Bagian D : Data SAW (5 kriteria, 5 alternatif, 25 nilai)
--   Bagian E : 30 data latih Naive Bayes (15 Ramai / 15 Sunyi)
--   Bagian F : View pendukung (stok terkini, matriks SAW, cek bobot)
-- ---------------------------------------------------------------------
--  PERHATIAN: file ini MEMBUAT ULANG ke-13 tabel (DROP TABLE IF EXISTS).
--  Lakukan Export / backup database lama sebelum mengimpor.
-- ---------------------------------------------------------------------
--  Akun login awal (password disimpan dengan password_hash() PHP):
--    Pemilik : bayu  / pemilik123
--    Kasir   : kasir / kasir123
--  Satuan dasar stok: telur ayam & bebek = BUTIR (1 baki = 30 butir),
--                     telur puyuh       = MIKA.
-- =====================================================================

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
SET time_zone = "+08:00";
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS `db_kios_telur_kartini`
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE `db_kios_telur_kartini`;

DROP VIEW  IF EXISTS `v_stok_terkini`, `v_matriks_saw`, `v_total_bobot_saw`;
DROP TABLE IF EXISTS `dataset_naive_bayes`, `nilai_pemasok`, `kriteria_saw`,
                     `stok_opname`, `pengeluaran`, `telur_rusak`, `detail_jual`,
                     `penjualan`, `stok_masuk`, `pelanggan`, `jenis_telur`,
                     `pemasok`, `pengguna`;

-- =====================================================================
--  BAGIAN A : 10 TABEL INTI
-- =====================================================================

-- 1. pengguna ---------------------------------------------------------
CREATE TABLE `pengguna` (
  `id_pengguna`   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `nama_lengkap`  VARCHAR(100) NOT NULL,
  `username`      VARCHAR(50)  NOT NULL,
  `password`      VARCHAR(255) NOT NULL COMMENT 'hash password_hash()',
  `peran`         ENUM('pemilik','kasir') NOT NULL DEFAULT 'kasir',
  `status_aktif`  TINYINT(1)   NOT NULL DEFAULT 1,
  `created_at`    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_pengguna`),
  UNIQUE KEY `uk_pengguna_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 2. pemasok ----------------------------------------------------------
--    kode_alternatif diisi A1..A5 untuk pemasok yang dinilai pada SAW.
CREATE TABLE `pemasok` (
  `id_pemasok`       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `kode_pemasok`     VARCHAR(10)  NOT NULL,
  `kode_alternatif`  VARCHAR(5)   DEFAULT NULL COMMENT 'A1..An untuk SAW',
  `nama_pemasok`     VARCHAR(100) NOT NULL,
  `asal_daerah`      VARCHAR(50)  NOT NULL,
  `alamat`           VARCHAR(255) DEFAULT NULL,
  `no_hp`            VARCHAR(20)  DEFAULT NULL,
  `jenis_pasokan`    ENUM('ayam','bebek','puyuh') NOT NULL,
  `status_aktif`     TINYINT(1)   NOT NULL DEFAULT 1,
  `created_at`       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_pemasok`),
  UNIQUE KEY `uk_pemasok_kode` (`kode_pemasok`),
  UNIQUE KEY `uk_pemasok_alternatif` (`kode_alternatif`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 3. jenis_telur ------------------------------------------------------
--    Harga beli disimpan per kemasan (baki / mika); harga jual eceran per
--    satuan dasar (butir / mika). stok_saat_ini & kapasitas dalam satuan dasar.
CREATE TABLE `jenis_telur` (
  `id_jenis`              INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `kode_jenis`            VARCHAR(10)  NOT NULL,
  `nama_jenis`            VARCHAR(60)  NOT NULL,
  `kategori`              ENUM('ayam','bebek','puyuh') NOT NULL,
  `ukuran`                VARCHAR(20)  NOT NULL,
  `satuan_dasar`          ENUM('butir','mika') NOT NULL DEFAULT 'butir',
  `satuan_kemasan`        ENUM('baki','mika')  NOT NULL DEFAULT 'baki',
  `isi_per_kemasan`       SMALLINT UNSIGNED NOT NULL DEFAULT 30 COMMENT '1 baki = 30 butir; 1 mika = 1',
  `butir_per_kg`          TINYINT UNSIGNED DEFAULT NULL COMMENT 'estimasi konversi jual per kg',
  `harga_beli_kemasan`    DECIMAL(12,2) NOT NULL,
  `harga_jual_eceran_min` DECIMAL(12,2) NOT NULL COMMENT 'per satuan dasar',
  `harga_jual_eceran_max` DECIMAL(12,2) NOT NULL COMMENT 'per satuan dasar',
  `harga_jual_kemasan`    DECIMAL(12,2) NOT NULL,
  `kapasitas_standar`     INT UNSIGNED  NOT NULL COMMENT 'dalam satuan dasar',
  `stok_saat_ini`         INT           NOT NULL DEFAULT 0 COMMENT 'dalam satuan dasar',
  `restok_kondisi_normal` VARCHAR(40)   NOT NULL,
  `restok_kondisi_ramai`  VARCHAR(40)   NOT NULL,
  `id_pemasok_utama`      INT UNSIGNED  DEFAULT NULL,
  PRIMARY KEY (`id_jenis`),
  UNIQUE KEY `uk_jenis_kode` (`kode_jenis`),
  KEY `idx_jenis_pemasok` (`id_pemasok_utama`),
  CONSTRAINT `fk_jenis_pemasok` FOREIGN KEY (`id_pemasok_utama`)
    REFERENCES `pemasok` (`id_pemasok`) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 4. pelanggan --------------------------------------------------------
CREATE TABLE `pelanggan` (
  `id_pelanggan`    INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `nama_pelanggan`  VARCHAR(100) NOT NULL,
  `tipe_pelanggan`  ENUM('eceran','grosir','langganan') NOT NULL DEFAULT 'eceran',
  `no_hp`           VARCHAR(20)  DEFAULT NULL,
  `alamat`          VARCHAR(255) DEFAULT NULL,
  `created_at`      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_pelanggan`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 5. stok_masuk -------------------------------------------------------
CREATE TABLE `stok_masuk` (
  `id_masuk`             INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `no_faktur`            VARCHAR(30)  NOT NULL,
  `tanggal_masuk`        DATETIME     NOT NULL,
  `id_pemasok`           INT UNSIGNED NOT NULL,
  `id_jenis`             INT UNSIGNED NOT NULL,
  `jumlah_kemasan`       INT UNSIGNED NOT NULL COMMENT 'baki / mika',
  `jumlah_satuan_dasar`  INT UNSIGNED NOT NULL COMMENT 'butir / mika',
  `harga_beli_kemasan`   DECIMAL(12,2) NOT NULL,
  `total_harga`          DECIMAL(14,2) NOT NULL,
  `rusak_saat_terima`    INT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'butir pecah/retak saat bongkar',
  `keterangan`           VARCHAR(255) DEFAULT NULL,
  `id_pengguna`          INT UNSIGNED DEFAULT NULL,
  PRIMARY KEY (`id_masuk`),
  UNIQUE KEY `uk_masuk_faktur_jenis` (`no_faktur`,`id_jenis`),
  KEY `idx_masuk_tanggal` (`tanggal_masuk`),
  CONSTRAINT `fk_masuk_pemasok`  FOREIGN KEY (`id_pemasok`)  REFERENCES `pemasok` (`id_pemasok`)   ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_masuk_jenis`    FOREIGN KEY (`id_jenis`)    REFERENCES `jenis_telur` (`id_jenis`) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_masuk_pengguna` FOREIGN KEY (`id_pengguna`) REFERENCES `pengguna` (`id_pengguna`) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 6. penjualan --------------------------------------------------------
CREATE TABLE `penjualan` (
  `id_penjualan`   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `no_nota`        VARCHAR(30)  NOT NULL,
  `tanggal_jual`   DATETIME     NOT NULL,
  `id_pelanggan`   INT UNSIGNED DEFAULT NULL,
  `id_pengguna`    INT UNSIGNED DEFAULT NULL,
  `total_harga`    DECIMAL(14,2) NOT NULL DEFAULT 0,
  `bayar`          DECIMAL(14,2) NOT NULL DEFAULT 0,
  `kembalian`      DECIMAL(14,2) NOT NULL DEFAULT 0,
  `metode_bayar`   ENUM('tunai','transfer','qris') NOT NULL DEFAULT 'tunai',
  PRIMARY KEY (`id_penjualan`),
  UNIQUE KEY `uk_penjualan_nota` (`no_nota`),
  KEY `idx_penjualan_tanggal` (`tanggal_jual`),
  CONSTRAINT `fk_jual_pelanggan` FOREIGN KEY (`id_pelanggan`) REFERENCES `pelanggan` (`id_pelanggan`) ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT `fk_jual_pengguna`  FOREIGN KEY (`id_pengguna`)  REFERENCES `pengguna` (`id_pengguna`)   ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 7. detail_jual ------------------------------------------------------
--    satuan_jual beragam (butir, baki, mika, kg); jumlah_satuan_dasar
--    adalah hasil konversi yang mengurangi stok.
CREATE TABLE `detail_jual` (
  `id_detail`            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `id_penjualan`         INT UNSIGNED NOT NULL,
  `id_jenis`             INT UNSIGNED NOT NULL,
  `satuan_jual`          ENUM('butir','baki','mika','kg') NOT NULL,
  `qty`                  DECIMAL(10,2) NOT NULL,
  `jumlah_satuan_dasar`  INT UNSIGNED  NOT NULL,
  `harga_satuan`         DECIMAL(12,2) NOT NULL,
  `subtotal`             DECIMAL(14,2) NOT NULL,
  PRIMARY KEY (`id_detail`),
  KEY `idx_detail_penjualan` (`id_penjualan`),
  CONSTRAINT `fk_detail_penjualan` FOREIGN KEY (`id_penjualan`) REFERENCES `penjualan` (`id_penjualan`) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT `fk_detail_jenis`     FOREIGN KEY (`id_jenis`)     REFERENCES `jenis_telur` (`id_jenis`)   ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 8. telur_rusak ------------------------------------------------------
--    Mencatat pecah/retak/busuk sebagai kerugian agar stok sistem = fisik.
CREATE TABLE `telur_rusak` (
  `id_rusak`         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `tanggal`          DATETIME     NOT NULL,
  `id_jenis`         INT UNSIGNED NOT NULL,
  `id_pemasok`       INT UNSIGNED DEFAULT NULL COMMENT 'diisi bila rusak dari kiriman',
  `jumlah`           INT UNSIGNED NOT NULL COMMENT 'dalam satuan dasar',
  `jenis_kerusakan`  ENUM('pecah','retak','busuk') NOT NULL,
  `penyebab`         ENUM('bongkar_muat','pengiriman','penyimpanan','lainnya') NOT NULL,
  `nilai_kerugian`   DECIMAL(12,2) NOT NULL DEFAULT 0,
  `keterangan`       VARCHAR(255) DEFAULT NULL,
  `id_pengguna`      INT UNSIGNED DEFAULT NULL,
  PRIMARY KEY (`id_rusak`),
  KEY `idx_rusak_tanggal` (`tanggal`),
  CONSTRAINT `fk_rusak_jenis`    FOREIGN KEY (`id_jenis`)    REFERENCES `jenis_telur` (`id_jenis`) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_rusak_pemasok`  FOREIGN KEY (`id_pemasok`)  REFERENCES `pemasok` (`id_pemasok`)   ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT `fk_rusak_pengguna` FOREIGN KEY (`id_pengguna`) REFERENCES `pengguna` (`id_pengguna`) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 9. pengeluaran ------------------------------------------------------
CREATE TABLE `pengeluaran` (
  `id_pengeluaran`  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `tanggal`         DATE         NOT NULL,
  `kategori`        ENUM('transportasi','kemasan','operasional','gaji','lainnya') NOT NULL,
  `keterangan`      VARCHAR(255) NOT NULL,
  `jumlah`          DECIMAL(12,2) NOT NULL,
  `id_pengguna`     INT UNSIGNED DEFAULT NULL,
  PRIMARY KEY (`id_pengeluaran`),
  KEY `idx_pengeluaran_tanggal` (`tanggal`),
  CONSTRAINT `fk_pengeluaran_pengguna` FOREIGN KEY (`id_pengguna`) REFERENCES `pengguna` (`id_pengguna`) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 10. stok_opname -----------------------------------------------------
CREATE TABLE `stok_opname` (
  `id_opname`    INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `tanggal`      DATETIME     NOT NULL,
  `id_jenis`     INT UNSIGNED NOT NULL,
  `stok_sistem`  INT          NOT NULL,
  `stok_fisik`   INT          NOT NULL,
  `selisih`      INT          GENERATED ALWAYS AS (`stok_fisik` - `stok_sistem`) STORED,
  `keterangan`   VARCHAR(255) DEFAULT NULL,
  `id_pengguna`  INT UNSIGNED DEFAULT NULL,
  PRIMARY KEY (`id_opname`),
  CONSTRAINT `fk_opname_jenis`    FOREIGN KEY (`id_jenis`)    REFERENCES `jenis_telur` (`id_jenis`) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT `fk_opname_pengguna` FOREIGN KEY (`id_pengguna`) REFERENCES `pengguna` (`id_pengguna`) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- =====================================================================
--  BAGIAN B : 3 TABEL SPK
-- =====================================================================

-- 11. kriteria_saw ----------------------------------------------------
--     Validasi total bobot = 1 dilakukan di PHP (lihat v_total_bobot_saw).
CREATE TABLE `kriteria_saw` (
  `id_kriteria`    INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `kode_kriteria`  VARCHAR(5)   NOT NULL,
  `nama_kriteria`  VARCHAR(100) NOT NULL,
  `sifat`          ENUM('benefit','cost') NOT NULL,
  `bobot`          DECIMAL(4,2) NOT NULL,
  `satuan`         VARCHAR(20)  DEFAULT NULL,
  `keterangan`     VARCHAR(255) DEFAULT NULL,
  `urutan`         TINYINT UNSIGNED NOT NULL DEFAULT 1,
  PRIMARY KEY (`id_kriteria`),
  UNIQUE KEY `uk_kriteria_kode` (`kode_kriteria`),
  CONSTRAINT `chk_bobot_rentang` CHECK (`bobot` >= 0 AND `bobot` <= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 12. nilai_pemasok ---------------------------------------------------
--     Matriks keputusan SAW: satu baris = nilai 1 alternatif pada 1 kriteria.
CREATE TABLE `nilai_pemasok` (
  `id_nilai`     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `id_pemasok`   INT UNSIGNED NOT NULL,
  `id_kriteria`  INT UNSIGNED NOT NULL,
  `nilai`        DECIMAL(12,2) NOT NULL,
  `updated_at`   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_nilai`),
  UNIQUE KEY `uk_nilai_pemasok_kriteria` (`id_pemasok`,`id_kriteria`),
  KEY `idx_nilai_kriteria` (`id_kriteria`),
  CONSTRAINT `fk_nilai_pemasok`  FOREIGN KEY (`id_pemasok`)  REFERENCES `pemasok` (`id_pemasok`)       ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT `fk_nilai_kriteria` FOREIGN KEY (`id_kriteria`) REFERENCES `kriteria_saw` (`id_kriteria`) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT `chk_nilai_positif` CHECK (`nilai` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- 13. dataset_naive_bayes ---------------------------------------------
--     X1 momentum_waktu (k=3), X2 tren_harga (k=3), X3 sisa_stok (k=3),
--     X4 pesanan_langganan (k=2), kelas_restok (C1 / C2).
CREATE TABLE `dataset_naive_bayes` (
  `id_data`            INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `tanggal_periode`    DATE NOT NULL,
  `momentum_waktu`     ENUM('Hari Biasa','Akhir Pekan','Menjelang Hari Raya') NOT NULL,
  `tren_harga`         ENUM('Turun','Stabil','Naik') NOT NULL,
  `sisa_stok`          ENUM('Sedikit','Sedang','Banyak') NOT NULL COMMENT '<35% | 35-65% | >65% kapasitas',
  `pesanan_langganan`  ENUM('Rendah','Tinggi') NOT NULL,
  `kelas_restok`       ENUM('Restok Cepat (Ramai)','Restok Normal (Sunyi)') NOT NULL,
  `sumber_data`        ENUM('dummy','input_manual') NOT NULL DEFAULT 'input_manual',
  `keterangan`         VARCHAR(255) DEFAULT NULL,
  `id_pengguna`        INT UNSIGNED DEFAULT NULL,
  `created_at`         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_data`),
  KEY `idx_nb_kelas` (`kelas_restok`),
  CONSTRAINT `fk_nb_pengguna` FOREIGN KEY (`id_pengguna`) REFERENCES `pengguna` (`id_pengguna`) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- =====================================================================
--  BAGIAN C : DATA MASTER RIIL & CONTOH TRANSAKSI
-- =====================================================================

INSERT INTO `pengguna` (`id_pengguna`,`nama_lengkap`,`username`,`password`,`peran`,`status_aktif`) VALUES
(1, 'Bayu (Pemilik)', 'bayu',  '$2y$10$lGHu7gTMTfblsCq9YfBubOOYaSaCOsW5IMz3bkYakMgvvj5fuzi7i', 'pemilik', 1),
(2, 'Kasir Kios',     'kasir', '$2y$10$4zj84eLzYCzrlDt2eJYtMeyNBnSidKFCp53LFMbXYDFzbEhEOO7mO', 'kasir',   1);

-- Pemasok: 5 agen telur ayam Manado (alternatif SAW A1-A5),
-- 1 pemasok telur bebek Tondano, 1 pemasok telur puyuh Bitung.
INSERT INTO `pemasok` (`id_pemasok`,`kode_pemasok`,`kode_alternatif`,`nama_pemasok`,`asal_daerah`,`alamat`,`no_hp`,`jenis_pasokan`) VALUES
(1, 'PMS-001', 'A1',  'Agen Telur Malalayang',       'Manado',  'Kec. Malalayang, Manado',  '081200000001', 'ayam'),
(2, 'PMS-002', 'A2',  'Peternakan Mapanget Jaya',    'Manado',  'Kec. Mapanget, Manado',    '081200000002', 'ayam'),
(3, 'PMS-003', 'A3',  'CV Sumber Ternak Kairagi',    'Manado',  'Kairagi, Kec. Mapanget, Manado', '081200000003', 'ayam'),
(4, 'PMS-004', 'A4',  'Distributor Telur Paal Dua',  'Manado',  'Kec. Paal Dua, Manado',    '081200000004', 'ayam'),
(5, 'PMS-005', 'A5',  'Mitra Tani Wenang',           'Manado',  'Kec. Wenang, Manado',      '081200000005', 'ayam'),
(6, 'PMS-006', NULL,  'Peternak Itik Tondano',       'Tondano', 'Tondano, Kab. Minahasa',   '081200000006', 'bebek'),
(7, 'PMS-007', NULL,  'Peternakan Puyuh Bitung',     'Bitung',  'Kota Bitung',              '081200000007', 'puyuh');

-- Jenis telur sesuai data lapangan Kios Telur Kartini.
-- Kapasitas & stok dalam satuan dasar (ayam/bebek: butir, puyuh: mika).
-- butir_per_kg adalah estimasi untuk penjualan per kg.
INSERT INTO `jenis_telur`
(`id_jenis`,`kode_jenis`,`nama_jenis`,`kategori`,`ukuran`,`satuan_dasar`,`satuan_kemasan`,`isi_per_kemasan`,`butir_per_kg`,
 `harga_beli_kemasan`,`harga_jual_eceran_min`,`harga_jual_eceran_max`,`harga_jual_kemasan`,`kapasitas_standar`,`stok_saat_ini`,
 `restok_kondisi_normal`,`restok_kondisi_ramai`,`id_pemasok_utama`) VALUES
(1, 'AYM-BSR', 'Telur Ayam Besar',       'ayam',  'Besar',       'butir', 'baki', 30, 15, 61000, 2200, 2300,  69000, 6000, 2400, '2 hari sekali',   '1 hari sekali',     1),
(2, 'AYM-PS',  'Telur Ayam PS',          'ayam',  'PS',          'butir', 'baki', 30, 16, 55000, 2000, 2100,  63000, 6000, 4176, '2 hari sekali',   '1 hari sekali',     1),
(3, 'AYM-PKB', 'Telur Ayam PKB',         'ayam',  'PKB',         'butir', 'baki', 30, 17, 49000, 1800, 1900,  57000, 6000, 3288, '2 hari sekali',   '1 hari sekali',     1),
(4, 'AYM-KS',  'Telur Ayam KS',          'ayam',  'KS',          'butir', 'baki', 30, 18, 45000, 1700, 1800,  54000, 3000,  900, '2 hari sekali',   '1 hari sekali',     1),
(5, 'BBK-BK',  'Telur Bebek Besar/Kecil','bebek', 'Besar/Kecil', 'butir', 'baki', 30, 14, 70000, 3500, 3500, 100000,  600,  350, '1 minggu sekali', '1 minggu sekali',   6),
(6, 'PYH-MK',  'Telur Puyuh (Mika)',     'puyuh', 'Mika',        'mika',  'mika',  1, NULL, 12000, 14000, 14000, 14000,   50,   20, '1 minggu sekali', '2 kali seminggu',   7);

INSERT INTO `pelanggan` (`id_pelanggan`,`nama_pelanggan`,`tipe_pelanggan`,`no_hp`,`alamat`) VALUES
(1, 'Pelanggan Umum',             'eceran',    NULL,           NULL),
(2, 'RM Dabu-Dabu Sario',         'langganan', '081300000001', 'Sario, Manado'),
(3, 'Toko Kue Mawar Tikala',      'grosir',    '081300000002', 'Tikala, Manado'),
(4, 'Warung Nasi Kuning Bahu',    'langganan', '081300000003', 'Bahu, Manado');

INSERT INTO `stok_masuk`
(`id_masuk`,`no_faktur`,`tanggal_masuk`,`id_pemasok`,`id_jenis`,`jumlah_kemasan`,`jumlah_satuan_dasar`,`harga_beli_kemasan`,`total_harga`,`rusak_saat_terima`,`keterangan`,`id_pengguna`) VALUES
(1, 'FM-20261128-01', '2026-11-28 07:30:00', 6, 5,  20,  600, 70000,  1400000,  6, 'Kiriman mingguan telur bebek Tondano', 1),
(2, 'FM-20261130-01', '2026-11-30 08:00:00', 7, 6,  50,   50, 12000,   600000,  0, 'Kiriman telur puyuh Bitung',           1),
(3, 'FM-20261201-01', '2026-12-01 06:45:00', 1, 1, 150, 4500, 61000,  9150000, 30, 'Restok telur ayam Besar',              1),
(4, 'FM-20261201-01', '2026-12-01 06:45:00', 1, 2, 200, 6000, 55000, 11000000, 45, 'Restok telur ayam PS',                 1);

INSERT INTO `penjualan` (`id_penjualan`,`no_nota`,`tanggal_jual`,`id_pelanggan`,`id_pengguna`,`total_harga`,`bayar`,`kembalian`,`metode_bayar`) VALUES
(1, 'NJ-20261202-001', '2026-12-02 08:15:00', 1, 2,  59500,  60000,  500, 'tunai'),
(2, 'NJ-20261202-002', '2026-12-02 09:40:00', 3, 1, 975000, 975000,    0, 'transfer'),
(3, 'NJ-20261202-003', '2026-12-02 10:05:00', 2, 2, 104000, 105000, 1000, 'tunai');

-- Contoh multi-satuan: butir, mika, baki, kg (1 kg telur Besar ~ 15 butir).
INSERT INTO `detail_jual` (`id_detail`,`id_penjualan`,`id_jenis`,`satuan_jual`,`qty`,`jumlah_satuan_dasar`,`harga_satuan`,`subtotal`) VALUES
(1, 1, 2, 'butir', 15,  15,  2100,  31500),
(2, 1, 6, 'mika',   2,   2, 14000,  28000),
(3, 2, 2, 'baki',  10, 300, 63000, 630000),
(4, 2, 1, 'baki',   5, 150, 69000, 345000),
(5, 3, 1, 'kg',     2,  30, 34500,  69000),
(6, 3, 5, 'butir', 10,  10,  3500,  35000);

-- nilai_kerugian = jumlah butir x (harga beli per baki / 30)
INSERT INTO `telur_rusak` (`id_rusak`,`tanggal`,`id_jenis`,`id_pemasok`,`jumlah`,`jenis_kerusakan`,`penyebab`,`nilai_kerugian`,`keterangan`,`id_pengguna`) VALUES
(1, '2026-12-01 07:10:00', 2, 1,    45, 'pecah', 'bongkar_muat', 82500, 'Pecah saat bongkar muat kiriman PS',     1),
(2, '2026-12-01 07:15:00', 1, 1,    30, 'retak', 'pengiriman',   61000, 'Retak dari perjalanan Manado',          1),
(3, '2026-12-02 17:00:00', 3, NULL, 12, 'busuk', 'penyimpanan',  19600, 'Stok lama di rak bawah, kurang rotasi', 2);

INSERT INTO `pengeluaran` (`id_pengeluaran`,`tanggal`,`kategori`,`keterangan`,`jumlah`,`id_pengguna`) VALUES
(1, '2026-12-01', 'transportasi', 'Ongkos bongkar muat kiriman Manado', 150000, 1),
(2, '2026-12-01', 'kemasan',      'Pembelian baki kertas & kantong plastik', 85000, 1),
(3, '2026-12-02', 'operasional',  'Token listrik kios', 120000, 1);

-- Contoh selisih: retak yang belum dicatat sebagai telur rusak
INSERT INTO `stok_opname` (`id_opname`,`tanggal`,`id_jenis`,`stok_sistem`,`stok_fisik`,`keterangan`,`id_pengguna`) VALUES
(1, '2026-12-02 20:00:00', 2, 4200, 4176, 'Selisih 24 butir: retak di rak belum dicatat', 1),
(2, '2026-12-02 20:05:00', 1, 2400, 2400, 'Sesuai', 1);

-- =====================================================================
--  BAGIAN D : DATA SAW — PEMILIHAN PEMASOK TELUR AYAM
--  Total bobot = 0,30 + 0,25 + 0,20 + 0,15 + 0,10 = 1,00
-- =====================================================================

INSERT INTO `kriteria_saw` (`id_kriteria`,`kode_kriteria`,`nama_kriteria`,`sifat`,`bobot`,`satuan`,`keterangan`,`urutan`) VALUES
(1, 'C1', 'Harga Beli Telur PS per Baki',                     'cost',    0.30, 'Rp/baki', 'Semakin murah semakin baik', 1),
(2, 'C2', 'Persentase Telur Pecah/Retak',                     'cost',    0.25, '%',       'Rata-rata per kiriman',      2),
(3, 'C3', 'Ketepatan Waktu Pengiriman',                       'benefit', 0.20, 'skor',    'Skor 1-100',                 3),
(4, 'C4', 'Konsistensi Grading Ukuran & Kebersihan Cangkang', 'benefit', 0.15, 'skor',    'Skor 1-100',                 4),
(5, 'C5', 'Kapasitas Stok Siap Kirim',                        'benefit', 0.10, 'baki',    'Baki siap kirim per order',  5);

-- Matriks keputusan (Tabel Awal)
--        C1     C2   C3  C4  C5
--  A1  55000   2.5   85  80  300
--  A2  53500   3.8   75  70  500
--  A3  56000   1.6   92  90  400
--  A4  54000   2.9   80  78  600
--  A5  57000   2.0   88  85  250
INSERT INTO `nilai_pemasok` (`id_pemasok`,`id_kriteria`,`nilai`) VALUES
(1,1,55000),(1,2,2.5),(1,3,85),(1,4,80),(1,5,300),
(2,1,53500),(2,2,3.8),(2,3,75),(2,4,70),(2,5,500),
(3,1,56000),(3,2,1.6),(3,3,92),(3,4,90),(3,5,400),
(4,1,54000),(4,2,2.9),(4,3,80),(4,4,78),(4,5,600),
(5,1,57000),(5,2,2.0),(5,3,88),(5,4,85),(5,5,250);

-- =====================================================================
--  BAGIAN E : 30 DATA LATIH NAIVE BAYES (15 Ramai / 15 Sunyi)
-- =====================================================================

INSERT INTO `dataset_naive_bayes`
(`id_data`,`tanggal_periode`,`momentum_waktu`,`tren_harga`,`sisa_stok`,`pesanan_langganan`,`kelas_restok`,`sumber_data`,`keterangan`,`id_pengguna`) VALUES
(1, '2026-05-23', 'Menjelang Hari Raya', 'Naik', 'Sedikit', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Menjelang Idul Adha, permintaan kue & lauk naik', 1),
(2, '2026-05-26', 'Menjelang Hari Raya', 'Naik', 'Sedang', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'H-1 Idul Adha', 1),
(3, '2026-06-02', 'Hari Biasa', 'Stabil', 'Banyak', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Awal bulan, pembeli normal', 1),
(4, '2026-06-06', 'Akhir Pekan', 'Stabil', 'Sedikit', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Pesanan warung makan untuk akhir pekan', 1),
(5, '2026-06-10', 'Hari Biasa', 'Turun', 'Banyak', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Harga turun, stok menumpuk', 1),
(6, '2026-06-17', 'Hari Biasa', 'Stabil', 'Sedang', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Pertengahan bulan sepi', 1),
(7, '2026-06-21', 'Akhir Pekan', 'Naik', 'Sedang', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Banyak hajatan keluarga', 1),
(8, '2026-06-24', 'Hari Biasa', 'Turun', 'Sedang', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Akhir bulan, daya beli turun', 1),
(9, '2026-07-01', 'Hari Biasa', 'Naik', 'Sedikit', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Gajian, toko kue borong telur', 1),
(10, '2026-07-05', 'Akhir Pekan', 'Stabil', 'Banyak', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Akhir pekan tapi stok masih banyak', 1),
(11, '2026-07-08', 'Hari Biasa', 'Stabil', 'Banyak', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Penjualan eceran biasa', 1),
(12, '2026-07-11', 'Akhir Pekan', 'Naik', 'Sedikit', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Persiapan HUT Kota Manado', 1),
(13, '2026-07-15', 'Hari Biasa', 'Turun', 'Banyak', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Pasokan Manado melimpah', 1),
(14, '2026-07-22', 'Hari Biasa', 'Naik', 'Sedang', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Pesanan langganan rumah makan melonjak', 1),
(15, '2026-07-30', 'Menjelang Hari Raya', 'Naik', 'Sedikit', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Menjelang Pengucapan Syukur Minahasa', 1),
(16, '2026-08-04', 'Hari Biasa', 'Turun', 'Sedang', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Setelah musim pengucapan, pasar sepi', 1),
(17, '2026-08-08', 'Akhir Pekan', 'Stabil', 'Sedang', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Pesanan rumah makan meningkat', 1),
(18, '2026-08-12', 'Hari Biasa', 'Stabil', 'Banyak', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Penjualan stabil', 1),
(19, '2026-08-15', 'Akhir Pekan', 'Naik', 'Sedang', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Menjelang HUT RI, lomba & syukuran', 1),
(20, '2026-08-26', 'Hari Biasa', 'Turun', 'Banyak', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Harga di peternak turun', 1),
(21, '2026-09-02', 'Hari Biasa', 'Naik', 'Sedikit', 'Rendah', 'Restok Cepat (Ramai)', 'dummy', 'Stok menipis karena kiriman terlambat', 1),
(22, '2026-09-09', 'Hari Biasa', 'Stabil', 'Sedang', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Hari biasa, permintaan normal', 1),
(23, '2026-09-13', 'Akhir Pekan', 'Turun', 'Banyak', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Akhir pekan hujan, pembeli sedikit', 1),
(24, '2026-09-19', 'Akhir Pekan', 'Stabil', 'Sedikit', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Banyak acara pernikahan', 1),
(25, '2026-10-07', 'Hari Biasa', 'Turun', 'Sedang', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Harga turun, pembeli menunggu', 1),
(26, '2026-10-14', 'Hari Biasa', 'Stabil', 'Banyak', 'Tinggi', 'Restok Normal (Sunyi)', 'dummy', 'Langganan tinggi, stok masih banyak', 1),
(27, '2026-10-24', 'Akhir Pekan', 'Naik', 'Sedikit', 'Rendah', 'Restok Cepat (Ramai)', 'dummy', 'Akhir pekan ramai pembeli eceran', 1),
(28, '2026-11-07', 'Akhir Pekan', 'Stabil', 'Sedang', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Banyak pesanan syukuran & kue ulang tahun', 1),
(29, '2026-11-18', 'Hari Biasa', 'Turun', 'Sedang', 'Rendah', 'Restok Normal (Sunyi)', 'dummy', 'Pertengahan bulan, pasar lesu', 1),
(30, '2026-11-28', 'Menjelang Hari Raya', 'Naik', 'Sedang', 'Tinggi', 'Restok Cepat (Ramai)', 'dummy', 'Awal Adven, toko kue mulai produksi kue Natal', 1);

-- =====================================================================
--  BAGIAN F : VIEW PENDUKUNG
-- =====================================================================

-- Stok terkini + kategori sisa stok (menjadi masukan X3 Naive Bayes)
CREATE OR REPLACE VIEW `v_stok_terkini` AS
SELECT
  j.`id_jenis`,
  j.`kode_jenis`,
  j.`nama_jenis`,
  j.`kategori`,
  j.`satuan_dasar`,
  j.`stok_saat_ini`,
  FLOOR(j.`stok_saat_ini` / j.`isi_per_kemasan`) AS `stok_kemasan`,
  MOD(j.`stok_saat_ini`, j.`isi_per_kemasan`)    AS `sisa_satuan`,
  j.`kapasitas_standar`,
  ROUND(j.`stok_saat_ini` / j.`kapasitas_standar` * 100, 2) AS `persen_kapasitas`,
  CASE
    WHEN j.`stok_saat_ini` / j.`kapasitas_standar` < 0.35  THEN 'Sedikit'
    WHEN j.`stok_saat_ini` / j.`kapasitas_standar` <= 0.65 THEN 'Sedang'
    ELSE 'Banyak'
  END AS `kategori_sisa_stok`
FROM `jenis_telur` j;

-- Matriks keputusan SAW dalam bentuk tabel (baris = alternatif)
CREATE OR REPLACE VIEW `v_matriks_saw` AS
SELECT
  p.`id_pemasok`,
  p.`kode_alternatif`,
  p.`nama_pemasok`,
  MAX(CASE WHEN k.`kode_kriteria` = 'C1' THEN n.`nilai` END) AS `C1`,
  MAX(CASE WHEN k.`kode_kriteria` = 'C2' THEN n.`nilai` END) AS `C2`,
  MAX(CASE WHEN k.`kode_kriteria` = 'C3' THEN n.`nilai` END) AS `C3`,
  MAX(CASE WHEN k.`kode_kriteria` = 'C4' THEN n.`nilai` END) AS `C4`,
  MAX(CASE WHEN k.`kode_kriteria` = 'C5' THEN n.`nilai` END) AS `C5`
FROM `pemasok` p
JOIN `nilai_pemasok` n ON n.`id_pemasok` = p.`id_pemasok`
JOIN `kriteria_saw`  k ON k.`id_kriteria` = n.`id_kriteria`
WHERE p.`kode_alternatif` IS NOT NULL
GROUP BY p.`id_pemasok`, p.`kode_alternatif`, p.`nama_pemasok`;

-- Cek validasi total bobot SAW harus = 1
CREATE OR REPLACE VIEW `v_total_bobot_saw` AS
SELECT
  SUM(`bobot`) AS `total_bobot`,
  CASE WHEN ROUND(SUM(`bobot`), 2) = 1.00 THEN 'VALID' ELSE 'TIDAK VALID' END AS `status_bobot`
FROM `kriteria_saw`;

-- =====================================================================
--  Reset AUTO_INCREMENT agar data baru melanjutkan nomor terakhir
-- =====================================================================
ALTER TABLE `pengguna`            AUTO_INCREMENT = 3;
ALTER TABLE `pemasok`             AUTO_INCREMENT = 8;
ALTER TABLE `jenis_telur`         AUTO_INCREMENT = 7;
ALTER TABLE `pelanggan`           AUTO_INCREMENT = 5;
ALTER TABLE `stok_masuk`          AUTO_INCREMENT = 5;
ALTER TABLE `penjualan`           AUTO_INCREMENT = 4;
ALTER TABLE `detail_jual`         AUTO_INCREMENT = 7;
ALTER TABLE `telur_rusak`         AUTO_INCREMENT = 4;
ALTER TABLE `pengeluaran`         AUTO_INCREMENT = 4;
ALTER TABLE `stok_opname`         AUTO_INCREMENT = 3;
ALTER TABLE `kriteria_saw`        AUTO_INCREMENT = 6;
ALTER TABLE `nilai_pemasok`       AUTO_INCREMENT = 26;
ALTER TABLE `dataset_naive_bayes` AUTO_INCREMENT = 31;

SET FOREIGN_KEY_CHECKS = 1;

-- =====================================================================
--  HASIL YANG DIHARAPKAN (untuk cek setelah Tahap 2 jalan)
--  SAW   : A3 0,9533 > A5 0,8562 > A4 0,8391 > A1 0,8199 > A2 0,7683
--          -> Pemasok terbaik: CV Sumber Ternak Kairagi (A3)
--  NB    : Akhir Pekan + Naik + Sedikit + Tinggi -> Restok Cepat (Ramai) 99,96%
--          Hari Biasa + Stabil + Banyak + Rendah -> Restok Normal (Sunyi) 99,64%
-- =====================================================================
