# Modul SPK Kios Telur Kartini (SAW & Naive Bayes)

Ada dua versi dengan perhitungan yang sama:

- **Versi online (Streamlit)** — `streamlit_app.py` + folder `spk/`, database SQLite
  yang dibuat otomatis. Bisa di-hosting gratis di Streamlit Community Cloud dan
  dibuka dari HP siapa saja lewat link.
- **Versi XAMPP (PHP)** — file `.php` + MySQL, hanya untuk jaringan lokal.

## Versi Streamlit (bisa dibuka di HP lewat internet)

### Deploy ke Streamlit Community Cloud

1. Buat repository baru di GitHub (misal `spk-kios-telur`), lalu upload isi folder
   ini (atau `git push`, lihat di bawah).
2. Buka <https://share.streamlit.io>, login dengan akun GitHub.
3. Klik **Create app** → **Deploy a public app from GitHub**.
4. Isi: Repository = `username/spk-kios-telur`, Branch = `main`,
   Main file path = `streamlit_app.py`. (Opsional: atur App URL, misal
   `kios-telur-kartini` → `https://kios-telur-kartini.streamlit.app`.)
5. Klik **Deploy** dan tunggu ±2 menit. Bagikan link `.streamlit.app` itu ke HP
   pemilik/kasir. Login sama: `bayu` / `pemilik123`, `kasir` / `kasir123`.

Push dari laptop:

```
git remote add origin https://github.com/USERNAME/spk-kios-telur.git
git push -u origin main
```

### Catatan penting

- Data (bobot, nilai pemasok, data latih baru) disimpan di SQLite di server
  Streamlit. Data ini **kembali ke data bawaan** bila aplikasi di-reboot,
  di-deploy ulang, atau tidur karena lama tidak dipakai (±12 jam tanpa
  pengunjung). Untuk demo/skripsi ini aman; untuk pemakaian harian sungguhan
  perlu database online (misal Supabase/PostgreSQL).
- Bila aplikasi sedang tidur, buka link lalu klik **Yes, get this app back up**.
- Akun bawaan ditulis di halaman login (sama seperti versi PHP), jadi siapa pun
  yang memegang link bisa masuk. Hapus baris "Akun awal" di `halaman_login()`
  bila tidak ingin begitu.

### Jalankan di laptop

```
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Versi XAMPP (PHP)

PHP 8 native (PDO) + MySQL/MariaDB, dijalankan dengan XAMPP.

## Struktur folder

```
spk_kios_telur/
├── index.php              Dashboard SPK (stok, pemasok terbaik, kerugian rusak)
├── saw.php                Pemilihan pemasok telur ayam — Tabel Awal + Langkah 1–5
├── naive_bayes.php        Prediksi jadwal restok — Prior, Likelihood, Posterior, Keputusan
├── login.php / logout.php Login memakai tabel pengguna
├── config/koneksi.php     Pengaturan koneksi database
├── includes/
│   ├── auth.php               Sesi, CSRF, helper format angka
│   ├── fungsi_saw.php         Algoritma SAW
│   ├── fungsi_naive_bayes.php Algoritma Naive Bayes + Laplace smoothing
│   ├── header.php / footer.php
├── assets/css/style.css   Tema kuning telur #F2A900 & cokelat #A4511A
└── database/db_spk_kios_telur.sql
```

## Cara menjalankan

1. Salin folder `spk_kios_telur` ke `C:\xampp\htdocs\`.
2. Buka XAMPP Control Panel, klik **Start** pada Apache dan MySQL.
3. Buka `http://localhost/phpmyadmin` → tab **Import** → pilih
   `database/db_spk_kios_telur.sql` → **Import** (Go).
   File ini membuat ulang 13 tabel, jadi backup database lama dulu.
4. Buka `http://localhost/spk_kios_telur/`.
5. Login: `bayu` / `pemilik123` (pemilik) atau `kasir` / `kasir123` (kasir).

Akses dari HP kasir di Wi-Fi yang sama: cari IP laptop (`ipconfig` → IPv4,
misalnya 192.168.1.10), lalu buka `http://192.168.1.10/spk_kios_telur/` di HP.
Jika tidak bisa, izinkan Apache di Windows Firewall (Private network).

Bila MySQL memakai password, ubah `DB_PASS` di `config/koneksi.php`.

## Hak akses

| Fitur | Pemilik | Kasir |
|---|---|---|
| Lihat perhitungan SAW & Naive Bayes | ✓ | ✓ |
| Ubah bobot & nilai pemasok | ✓ | – |
| Tambah data latih | ✓ | ✓ |
| Hapus data latih | ✓ | – |

## Hasil yang diharapkan dengan data bawaan

- SAW: A3 (0,9533) > A5 (0,8562) > A4 (0,8391) > A1 (0,8199) > A2 (0,7683)
- Naive Bayes, input Akhir Pekan + Naik + Sedikit + Tinggi → Restok Cepat (Ramai), 99,96%
- Naive Bayes, input Hari Biasa + Stabil + Banyak + Rendah → Restok Normal (Sunyi), 99,64%

## Integrasi ke sistem lama

Jika sistem lama sudah punya login/menu sendiri, cukup salin `saw.php`,
`naive_bayes.php`, `includes/fungsi_saw.php`, dan `includes/fungsi_naive_bayes.php`,
lalu ganti `require` header/footer/auth dengan milik sistem lama.
