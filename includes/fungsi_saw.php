<?php
/**
 * Algoritma SAW (Simple Additive Weighting)
 * Mengikuti 5 langkah materi dosen:
 *   Tabel Awal  : matriks keputusan X
 *   Langkah 1   : bobot W (total harus = 1)
 *   Langkah 2   : pembagi -> MAX untuk benefit, MIN untuk cost
 *   Langkah 3   : normalisasi R
 *                 benefit : R_ij = X_ij / MAX_j
 *                 cost    : R_ij = MIN_j / X_ij
 *   Langkah 4   : perangkingan tabel (1) -> R_ij x W_j
 *   Langkah 5   : perangkingan tabel (2) -> V_i = sum(R_ij x W_j), urut terbesar
 */
declare(strict_types=1);

const SAW_TOLERANSI_BOBOT = 0.0001;

/**
 * @param array $kriteria   [['id_kriteria','kode_kriteria','nama_kriteria','sifat','bobot'], ...]
 * @param array $alternatif [['id_pemasok','kode_alternatif','nama_pemasok'], ...]
 * @param array $nilai      $nilai[id_pemasok][id_kriteria] = angka
 */
function saw_hitung(array $kriteria, array $alternatif, array $nilai): array
{
    $hasil = [
        'error'       => [],
        'total_bobot' => 0.0,
        'bobot_valid' => false,
        'pembagi'     => [],
        'normal'      => [],
        'terbobot'    => [],
        'skor'        => [],
        'peringkat'   => [],
    ];

    if (!$kriteria || !$alternatif) {
        $hasil['error'][] = 'Data kriteria atau alternatif masih kosong.';
        return $hasil;
    }

    // Langkah 1 — validasi bobot
    foreach ($kriteria as $k) {
        $hasil['total_bobot'] += (float) $k['bobot'];
    }
    $hasil['bobot_valid'] = abs($hasil['total_bobot'] - 1) < SAW_TOLERANSI_BOBOT;
    if (!$hasil['bobot_valid']) {
        $hasil['error'][] = 'Total bobot = ' . round($hasil['total_bobot'], 4)
            . '. Total seluruh bobot harus tepat 1 (100%).';
    }

    // Pastikan semua sel matriks terisi dan bernilai positif
    $nilaiLengkap = true;
    foreach ($alternatif as $a) {
        foreach ($kriteria as $k) {
            $x = $nilai[$a['id_pemasok']][$k['id_kriteria']] ?? null;
            if ($x === null || (float) $x <= 0) {
                $nilaiLengkap = false;
                $hasil['error'][] = "Nilai {$a['kode_alternatif']} pada {$k['kode_kriteria']} kosong atau tidak lebih dari 0.";
            }
        }
    }
    if (!$nilaiLengkap) {
        return $hasil;
    }

    // Langkah 2 — nilai pembagi per kriteria
    foreach ($kriteria as $k) {
        $kolom = [];
        foreach ($alternatif as $a) {
            $kolom[] = (float) $nilai[$a['id_pemasok']][$k['id_kriteria']];
        }
        $hasil['pembagi'][$k['id_kriteria']] = $k['sifat'] === 'benefit' ? max($kolom) : min($kolom);
    }

    // Langkah 3 — normalisasi
    foreach ($alternatif as $a) {
        foreach ($kriteria as $k) {
            $x = (float) $nilai[$a['id_pemasok']][$k['id_kriteria']];
            $p = $hasil['pembagi'][$k['id_kriteria']];
            $hasil['normal'][$a['id_pemasok']][$k['id_kriteria']] =
                $k['sifat'] === 'benefit' ? $x / $p : $p / $x;
        }
    }

    if (!$hasil['bobot_valid']) {
        return $hasil; // langkah 4-5 tidak sah bila bobot belum = 1
    }

    // Langkah 4 & 5 — perkalian bobot dan penjumlahan
    foreach ($alternatif as $a) {
        $total = 0.0;
        foreach ($kriteria as $k) {
            $v = $hasil['normal'][$a['id_pemasok']][$k['id_kriteria']] * (float) $k['bobot'];
            $hasil['terbobot'][$a['id_pemasok']][$k['id_kriteria']] = $v;
            $total += $v;
        }
        $hasil['skor'][$a['id_pemasok']] = $total;
    }

    $urut = $hasil['skor'];
    arsort($urut);
    $rank = 0;
    foreach (array_keys($urut) as $idPemasok) {
        $hasil['peringkat'][$idPemasok] = ++$rank;
    }

    return $hasil;
}

/** Ambil kriteria, alternatif, dan matriks nilai dari database. */
function saw_ambil_data(PDO $db): array
{
    $kriteria = $db->query(
        'SELECT id_kriteria, kode_kriteria, nama_kriteria, sifat, bobot, satuan
           FROM kriteria_saw ORDER BY urutan, kode_kriteria'
    )->fetchAll();

    $alternatif = $db->query(
        "SELECT id_pemasok, kode_alternatif, nama_pemasok, asal_daerah
           FROM pemasok
          WHERE kode_alternatif IS NOT NULL AND status_aktif = 1 AND jenis_pasokan = 'ayam'
          ORDER BY LENGTH(kode_alternatif), kode_alternatif"
    )->fetchAll();

    $nilai = [];
    foreach ($db->query('SELECT id_pemasok, id_kriteria, nilai FROM nilai_pemasok') as $baris) {
        $nilai[$baris['id_pemasok']][$baris['id_kriteria']] = (float) $baris['nilai'];
    }

    return [$kriteria, $alternatif, $nilai];
}
