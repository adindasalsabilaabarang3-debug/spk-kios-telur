"""Helper format angka gaya Indonesia (setara fungsi di includes/auth.php)."""
from __future__ import annotations

import math


def _id(teks: str) -> str:
    return teks.replace(",", "#").replace(".", ",").replace("#", ".")


def angka(nilai: float, desimal: int = 4) -> str:
    """0,9533 / 55.000"""
    return _id(f"{nilai:,.{desimal}f}")


def angka_ringkas(nilai: float) -> str:
    """2,50 -> 2,5 ; 55000,00 -> 55.000"""
    if math.floor(nilai) == nilai:
        return angka(nilai, 0)
    return angka(nilai, 2).rstrip("0").rstrip(",")


def rupiah(nilai: float) -> str:
    return "Rp " + angka(nilai, 0)


def persen(nilai: float, desimal: int = 2) -> str:
    return angka(nilai * 100, desimal) + "%"


def nb_angka(p: float, desimal: int = 6) -> str:
    """Probabilitas kecil memakai notasi ilmiah bila < 0,0001."""
    if p != 0 and p < 0.0001:
        return f"{p:.4e}".replace(".", ",")
    return angka(p, desimal)


def ke_angka(teks) -> float | None:
    """Ubah input "0,30" / "0.30" / "55.000,5" menjadi float."""
    if teks is None:
        return None
    if isinstance(teks, (int, float)):
        return float(teks)
    teks = str(teks).strip().replace(" ", "")
    if not teks:
        return None
    if "," in teks:
        teks = teks.replace(".", "").replace(",", ".")
    try:
        return float(teks)
    except ValueError:
        return None
