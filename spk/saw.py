"""
Algoritma SAW (Simple Additive Weighting) — port dari includes/fungsi_saw.php
  Tabel Awal : matriks keputusan X
  Langkah 1  : bobot W (total harus = 1)
  Langkah 2  : pembagi -> MAX untuk benefit, MIN untuk cost
  Langkah 3  : normalisasi R (benefit: X/MAX, cost: MIN/X)
  Langkah 4  : R_ij x W_j
  Langkah 5  : V_i = sum(R_ij x W_j), urut terbesar
"""
from __future__ import annotations

SAW_TOLERANSI_BOBOT = 0.0001


def saw_hitung(kriteria: list[dict], alternatif: list[dict], nilai: dict) -> dict:
    hasil = {
        "error": [],
        "total_bobot": 0.0,
        "bobot_valid": False,
        "pembagi": {},
        "normal": {},
        "terbobot": {},
        "skor": {},
        "peringkat": {},
    }
    if not kriteria or not alternatif:
        hasil["error"].append("Data kriteria atau alternatif masih kosong.")
        return hasil

    # Langkah 1 — validasi bobot
    hasil["total_bobot"] = sum(float(k["bobot"]) for k in kriteria)
    hasil["bobot_valid"] = abs(hasil["total_bobot"] - 1) < SAW_TOLERANSI_BOBOT
    if not hasil["bobot_valid"]:
        hasil["error"].append(
            f"Total bobot = {round(hasil['total_bobot'], 4)}. "
            "Total seluruh bobot harus tepat 1 (100%)."
        )

    lengkap = True
    for a in alternatif:
        for k in kriteria:
            x = nilai.get(a["id_pemasok"], {}).get(k["id_kriteria"])
            if x is None or float(x) <= 0:
                lengkap = False
                hasil["error"].append(
                    f"Nilai {a['kode_alternatif']} pada {k['kode_kriteria']} "
                    "kosong atau tidak lebih dari 0."
                )
    if not lengkap:
        return hasil

    # Langkah 2 — pembagi
    for k in kriteria:
        kolom = [float(nilai[a["id_pemasok"]][k["id_kriteria"]]) for a in alternatif]
        hasil["pembagi"][k["id_kriteria"]] = max(kolom) if k["sifat"] == "benefit" else min(kolom)

    # Langkah 3 — normalisasi
    for a in alternatif:
        hasil["normal"][a["id_pemasok"]] = {}
        for k in kriteria:
            x = float(nilai[a["id_pemasok"]][k["id_kriteria"]])
            p = hasil["pembagi"][k["id_kriteria"]]
            hasil["normal"][a["id_pemasok"]][k["id_kriteria"]] = (
                x / p if k["sifat"] == "benefit" else p / x
            )

    if not hasil["bobot_valid"]:
        return hasil

    # Langkah 4 & 5
    for a in alternatif:
        hasil["terbobot"][a["id_pemasok"]] = {}
        total = 0.0
        for k in kriteria:
            v = hasil["normal"][a["id_pemasok"]][k["id_kriteria"]] * float(k["bobot"])
            hasil["terbobot"][a["id_pemasok"]][k["id_kriteria"]] = v
            total += v
        hasil["skor"][a["id_pemasok"]] = total

    urut = sorted(hasil["skor"], key=lambda i: hasil["skor"][i], reverse=True)
    for rank, id_p in enumerate(urut, start=1):
        hasil["peringkat"][id_p] = rank
    return hasil
