<?php
/**
 * Categorical Naive Bayes Classifier dengan Laplace Smoothing (alpha = 1)
 *
 *   Prior       : P(Cj) = N(Cj) / N_total
 *   Likelihood  : P(Xi = xi | Cj) = (count(Xi = xi dan Cj) + 1) / (N(Cj) + ki)
 *   Posterior   : V_NB(Cj) = P(Cj) x Π P(Xi = xi | Cj)
 *   Keputusan   : kelas dengan V_NB terbesar
 *   Keyakinan   : V_NB(Cj) / Σ V_NB
 */
declare(strict_types=1);

const NB_ALPHA = 1;

/** Atribut prediktor: kode, label, dan nilai kategori (ki = jumlah nilai). */
const NB_ATRIBUT = [
    'momentum_waktu' => [
        'kode'  => 'X1',
        'label' => 'Momentum Waktu',
        'nilai' => ['Hari Biasa', 'Akhir Pekan', 'Menjelang Hari Raya'],
    ],
    'tren_harga' => [
        'kode'  => 'X2',
        'label' => 'Tren Harga',
        'nilai' => ['Turun', 'Stabil', 'Naik'],
    ],
    'sisa_stok' => [
        'kode'  => 'X3',
        'label' => 'Sisa Stok',
        'nilai' => ['Sedikit', 'Sedang', 'Banyak'],
    ],
    'pesanan_langganan' => [
        'kode'  => 'X4',
        'label' => 'Pesanan Langganan',
        'nilai' => ['Rendah', 'Tinggi'],
    ],
];

const NB_KELAS = [
    'Restok Cepat (Ramai)'  => 'C1',
    'Restok Normal (Sunyi)' => 'C2',
];

const NB_REKOMENDASI = [
    'Restok Cepat (Ramai)' => [
        'ayam'  => 'Telur ayam restok 1 hari sekali (700 baki per kirim: Besar 200, PS 200, PKB 200, KS 100)',
        'puyuh' => 'Telur puyuh restok 2 kali seminggu (50 mika per kirim)',
        'bebek' => 'Telur bebek tetap rutin 1 minggu sekali (20 baki)',
    ],
    'Restok Normal (Sunyi)' => [
        'ayam'  => 'Telur ayam restok 2 hari sekali (700 baki per kirim: Besar 200, PS 200, PKB 200, KS 100)',
        'puyuh' => 'Telur puyuh restok 1 kali seminggu (50 mika per kirim)',
        'bebek' => 'Telur bebek tetap rutin 1 minggu sekali (20 baki)',
    ],
];

/** Kategori sisa stok dari persentase kapasitas (0..1). */
function nb_kategori_stok(float $rasio): string
{
    if ($rasio < 0.35) {
        return 'Sedikit';
    }
    return $rasio <= 0.65 ? 'Sedang' : 'Banyak';
}

/**
 * Hitung seluruh tabel probabilitas dan prediksi untuk satu input.
 *
 * @param array $dataset baris data latih (kolom atribut + kelas_restok)
 * @param array $input   ['momentum_waktu' => 'Akhir Pekan', ...]
 */
function nb_prediksi(array $dataset, array $input): array
{
    $hasil = [
        'error'      => [],
        'n_total'    => count($dataset),
        'prior'      => [],
        'tabel'      => [],   // [atribut][nilai][kelas] = ['count','n','k','p']
        'likelihood' => [],   // [atribut][kelas] untuk nilai yang dipilih
        'posterior'  => [],
        'keyakinan'  => [],
        'keputusan'  => null,
    ];

    if ($hasil['n_total'] === 0) {
        $hasil['error'][] = 'Data latih masih kosong.';
        return $hasil;
    }
    foreach (NB_ATRIBUT as $kolom => $atr) {
        if (!in_array($input[$kolom] ?? null, $atr['nilai'], true)) {
            $hasil['error'][] = "Nilai {$atr['label']} belum dipilih atau tidak valid.";
        }
    }
    if ($hasil['error']) {
        return $hasil;
    }

    // Hitung frekuensi
    $nKelas = array_fill_keys(array_keys(NB_KELAS), 0);
    $frek = [];
    foreach (NB_ATRIBUT as $kolom => $atr) {
        foreach ($atr['nilai'] as $v) {
            $frek[$kolom][$v] = array_fill_keys(array_keys(NB_KELAS), 0);
        }
    }
    foreach ($dataset as $baris) {
        $kelas = $baris['kelas_restok'];
        if (!isset($nKelas[$kelas])) {
            continue;
        }
        $nKelas[$kelas]++;
        foreach (NB_ATRIBUT as $kolom => $atr) {
            if (isset($frek[$kolom][$baris[$kolom]])) {
                $frek[$kolom][$baris[$kolom]][$kelas]++;
            }
        }
    }

    // Prior
    foreach ($nKelas as $kelas => $n) {
        $hasil['prior'][$kelas] = ['n' => $n, 'p' => $n / $hasil['n_total']];
    }

    // Tabel likelihood lengkap (Laplace smoothing)
    foreach (NB_ATRIBUT as $kolom => $atr) {
        $k = count($atr['nilai']);
        foreach ($atr['nilai'] as $v) {
            foreach ($nKelas as $kelas => $n) {
                $c = $frek[$kolom][$v][$kelas];
                $hasil['tabel'][$kolom][$v][$kelas] = [
                    'count' => $c,
                    'n'     => $n,
                    'k'     => $k,
                    'p'     => ($c + NB_ALPHA) / ($n + NB_ALPHA * $k),
                ];
            }
        }
        $hasil['likelihood'][$kolom] = $hasil['tabel'][$kolom][$input[$kolom]];
    }

    // Posterior
    foreach ($nKelas as $kelas => $n) {
        $v = $hasil['prior'][$kelas]['p'];
        foreach (NB_ATRIBUT as $kolom => $atr) {
            $v *= $hasil['likelihood'][$kolom][$kelas]['p'];
        }
        $hasil['posterior'][$kelas] = $v;
    }

    $jumlah = array_sum($hasil['posterior']);
    foreach ($hasil['posterior'] as $kelas => $v) {
        $hasil['keyakinan'][$kelas] = $jumlah > 0 ? $v / $jumlah : 0;
    }
    $urut = $hasil['posterior'];
    arsort($urut);
    $hasil['keputusan'] = array_key_first($urut);

    return $hasil;
}

/** Format angka probabilitas kecil agar tetap terbaca (pakai notasi ilmiah bila < 0,0001). */
function nb_angka(float $p, int $desimal = 6): string
{
    if ($p !== 0.0 && $p < 0.0001) {
        return str_replace('.', ',', sprintf('%.4e', $p));
    }
    return number_format($p, $desimal, ',', '.');
}
