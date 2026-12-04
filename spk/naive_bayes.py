"""
Categorical Naive Bayes + Laplace Smoothing (alpha = 1) — port dari
includes/fungsi_naive_bayes.php

  Prior      : P(Cj) = N(Cj) / N_total
  Likelihood : P(Xi = xi | Cj) = (count + 1) / (N(Cj) + ki)
  Posterior  : V_NB(Cj) = P(Cj) x Π P(Xi = xi | Cj)
  Keyakinan  : V_NB(Cj) / Σ V_NB
"""
from __future__ import annotations

NB_ALPHA = 1

NB_ATRIBUT = {
    "momentum_waktu": {
        "kode": "X1",
        "label": "Momentum Waktu",
        "nilai": ["Hari Biasa", "Akhir Pekan", "Menjelang Hari Raya"],
    },
    "tren_harga": {"kode": "X2", "label": "Tren Harga", "nilai": ["Turun", "Stabil", "Naik"]},
    "sisa_stok": {"kode": "X3", "label": "Sisa Stok", "nilai": ["Sedikit", "Sedang", "Banyak"]},
    "pesanan_langganan": {"kode": "X4", "label": "Pesanan Langganan", "nilai": ["Rendah", "Tinggi"]},
}

NB_KELAS = {
    "Restok Cepat (Ramai)": "C1",
    "Restok Normal (Sunyi)": "C2",
}

NB_REKOMENDASI = {
    "Restok Cepat (Ramai)": [
        "Telur ayam restok 1 hari sekali (700 baki per kirim: Besar 200, PS 200, PKB 200, KS 100)",
        "Telur puyuh restok 2 kali seminggu (50 mika per kirim)",
        "Telur bebek tetap rutin 1 minggu sekali (20 baki)",
    ],
    "Restok Normal (Sunyi)": [
        "Telur ayam restok 2 hari sekali (700 baki per kirim: Besar 200, PS 200, PKB 200, KS 100)",
        "Telur puyuh restok 1 kali seminggu (50 mika per kirim)",
        "Telur bebek tetap rutin 1 minggu sekali (20 baki)",
    ],
}


def nb_kategori_stok(rasio: float) -> str:
    if rasio < 0.35:
        return "Sedikit"
    return "Sedang" if rasio <= 0.65 else "Banyak"


def nb_prediksi(dataset: list[dict], masukan: dict) -> dict:
    hasil = {
        "error": [],
        "n_total": len(dataset),
        "prior": {},
        "tabel": {},
        "likelihood": {},
        "posterior": {},
        "keyakinan": {},
        "keputusan": None,
    }
    if hasil["n_total"] == 0:
        hasil["error"].append("Data latih masih kosong.")
        return hasil
    for kolom, atr in NB_ATRIBUT.items():
        if masukan.get(kolom) not in atr["nilai"]:
            hasil["error"].append(f"Nilai {atr['label']} belum dipilih atau tidak valid.")
    if hasil["error"]:
        return hasil

    n_kelas = {k: 0 for k in NB_KELAS}
    frek = {
        kolom: {v: {k: 0 for k in NB_KELAS} for v in atr["nilai"]}
        for kolom, atr in NB_ATRIBUT.items()
    }
    for baris in dataset:
        kelas = baris["kelas_restok"]
        if kelas not in n_kelas:
            continue
        n_kelas[kelas] += 1
        for kolom in NB_ATRIBUT:
            if baris[kolom] in frek[kolom]:
                frek[kolom][baris[kolom]][kelas] += 1

    for kelas, n in n_kelas.items():
        hasil["prior"][kelas] = {"n": n, "p": n / hasil["n_total"]}

    for kolom, atr in NB_ATRIBUT.items():
        k = len(atr["nilai"])
        hasil["tabel"][kolom] = {}
        for v in atr["nilai"]:
            hasil["tabel"][kolom][v] = {}
            for kelas, n in n_kelas.items():
                c = frek[kolom][v][kelas]
                hasil["tabel"][kolom][v][kelas] = {
                    "count": c,
                    "n": n,
                    "k": k,
                    "p": (c + NB_ALPHA) / (n + NB_ALPHA * k),
                }
        hasil["likelihood"][kolom] = hasil["tabel"][kolom][masukan[kolom]]

    for kelas in n_kelas:
        v = hasil["prior"][kelas]["p"]
        for kolom in NB_ATRIBUT:
            v *= hasil["likelihood"][kolom][kelas]["p"]
        hasil["posterior"][kelas] = v

    jumlah = sum(hasil["posterior"].values())
    for kelas, v in hasil["posterior"].items():
        hasil["keyakinan"][kelas] = v / jumlah if jumlah > 0 else 0
    hasil["keputusan"] = max(hasil["posterior"], key=hasil["posterior"].get)
    return hasil
