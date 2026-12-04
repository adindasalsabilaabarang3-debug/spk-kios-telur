"""
SPK Kios Telur Kartini — versi Streamlit (SAW & Naive Bayes)
Jalankan lokal : streamlit run streamlit_app.py
Hosting        : Streamlit Community Cloud (lihat README.md)
"""
from __future__ import annotations

import functools
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

import bcrypt
import pandas as pd
import streamlit as st

from spk import db
from spk.format import angka, angka_ringkas, ke_angka, nb_angka, persen, rupiah
from spk.naive_bayes import NB_ATRIBUT, NB_KELAS, NB_REKOMENDASI, nb_kategori_stok, nb_prediksi
from spk.saw import SAW_TOLERANSI_BOBOT, saw_hitung

WITA = ZoneInfo("Asia/Makassar")

st.set_page_config(page_title="SPK Kios Telur Kartini", page_icon="🥚", layout="wide")

st.markdown(
    """
<style>
  header[data-testid="stHeader"] { display:none; }
  .block-container { padding-top: 1rem; padding-bottom: 3rem; max-width: 1100px; }
  h1, h2, h3 { color: #7A3A10; }
  h1 { font-size: 1.9rem !important; line-height: 1.2 !important; }
  h3 { font-size: 1.25rem !important; padding: .2rem 0 .3rem !important; }

  /* Label langkah & kotak hasil */
  .langkah { display:inline-block; background:#F2A900; color:#2B2118; font-weight:700;
             font-size:11px; letter-spacing:.06em; padding:3px 10px; border-radius:999px; }
  .hasil { background:linear-gradient(135deg,#A4511A,#7A3A10); color:#fff; border-radius:12px;
           padding:16px 18px; margin:6px 0 14px; border-bottom:4px solid #F2A900; font-size:14px; }
  .hasil .lbl { font-size:12px; opacity:.85; }
  .hasil .nil { font-size:20px; font-weight:700; margin:2px 0 6px; line-height:1.25; }
  .hasil ul { margin:8px 0 0 18px; padding:0; }

  /* Kartu statistik ringkas */
  .stat-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:10px; margin:4px 0 16px; }
  .stat { background:#fff; border:1px solid #EADFCB; border-radius:10px; padding:12px 14px; }
  .stat .lbl { font-size:12px; color:#6E6258; }
  .stat .nil { font-size:22px; font-weight:700; color:#7A3A10; line-height:1.3; }
  .stat .ket { font-size:12px; color:#6E6258; }

  /* Tabel ringkas yang bisa digeser */
  .tbl { overflow-x:auto; -webkit-overflow-scrolling:touch; border:1px solid #EADFCB;
         border-radius:8px; margin:6px 0 12px; background:#fff; }
  .tbl table { border-collapse:collapse; width:100%; font-size:13px; margin:0; border:none; }
  .tbl th, .tbl td { padding:7px 10px; border:none; border-bottom:1px solid #F1E8D8;
                     white-space:nowrap; text-align:right; vertical-align:top; }
  .tbl th { background:#FFF4D6; color:#7A3A10; font-weight:600; font-size:12px; text-align:center; }
  .tbl td.kiri, .tbl th.kiri { text-align:left; }
  .tbl td.bungkus { white-space:normal; min-width:160px; }
  .tbl tr:last-child td { border-bottom:none; }
  .tbl th:first-child, .tbl td:first-child { position:sticky; left:0; background:#FFFBF0;
                                              text-align:left; font-weight:600; z-index:1; }
  .tbl th:first-child { background:#FFF4D6; }
  .tbl td.sorot { background:#FFF4D6; font-weight:700; }
  .tbl tr.pembagi td { background:#F2A900 !important; font-weight:700; color:#2B2118; }
  .tbl tr.terbaik td { background:#E8F5E9 !important; font-weight:700; }
  .tbl small { display:block; color:#8a7d70; font-size:11px; }
  .bar { height:7px; background:#F1E8D8; border-radius:99px; min-width:70px; margin-top:4px; }
  .bar span { display:block; height:100%; background:#F2A900; border-radius:99px; }
  .badge { display:inline-block; padding:1px 8px; border-radius:99px; font-size:11px; font-weight:600; }
  .badge.ramai { background:#FDECEA; color:#C62828; }
  .badge.sunyi { background:#E3F2FD; color:#1565C0; }
  .badge.ok { background:#E8F5E9; color:#2E7D32; }
  .badge.salah { background:#FDECEA; color:#C62828; }

  /* Menu atas */
  .st-key-nav { position:sticky; top:0; z-index:20; background:#FFFBF0;
                padding:4px 0 6px; border-bottom:2px solid #F2A900; margin-bottom:6px; }
  .st-key-nav [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; gap:4px !important; }
  .st-key-nav [data-testid="stColumn"] { min-width:0 !important; width:auto !important; flex:1 1 0 !important; }
  .st-key-nav [data-testid="stPageLink"] a, .st-key-nav button {
      justify-content:center; padding:4px 2px !important; min-height:2.2rem; width:100%;
      border:1px solid #EADFCB; background:#fff; border-radius:8px; }
  .st-key-nav [data-testid="stElementContainer"], .st-key-nav [data-testid="stPageLink"],
  .st-key-nav [data-testid="stPageLink"] > div, .st-key-nav [data-testid="stPageLink-NavLink"] {
      width:100% !important; max-width:none !important; }
  .st-key-nav [data-testid="stPageLink-NavLink"] { display:flex; justify-content:center; }
  .st-key-nav [class*="_on"] [data-testid="stPageLink"] a { background:#F2A900; border-color:#F2A900; }
  .st-key-nav [class*="_on"] [data-testid="stPageLink"] p { font-weight:700; color:#2B2118; }
  .st-key-nav [data-testid="stPageLink"] p, .st-key-nav button p { font-size:13px !important; white-space:nowrap; }
  .nav-user { font-size:12px; color:#6E6258; margin:0 0 2px; }

  /* Input bobot tetap berjejer di HP */
  .st-key-bobot [data-testid="stHorizontalBlock"] { flex-wrap:wrap !important; gap:8px !important; }
  .st-key-bobot [data-testid="stColumn"] { min-width:calc(33% - 8px) !important; flex:1 1 calc(33% - 8px) !important; }

  .katex-display { overflow-x:auto; overflow-y:hidden; padding:2px 0; }

  @media (max-width: 640px) {
    .block-container { padding-left:.7rem; padding-right:.7rem; padding-top:.6rem; }
    h1 { font-size:1.35rem !important; }
    h3 { font-size:1.05rem !important; }
    .stat-grid { grid-template-columns:1fr 1fr; gap:8px; }
    .stat { padding:10px 11px; }
    .stat .nil { font-size:17px; }
    .stat.lebar { grid-column:1 / -1; }
    .tbl table { font-size:12px; }
    .tbl th, .tbl td { padding:6px 8px; }
    .hasil .nil { font-size:17px; }
    .katex { font-size:1em !important; }
    [data-testid="stVerticalBlockBorderWrapper"] > div { padding:12px !important; }
    .st-key-nav [data-testid="stPageLink"] p, .st-key-nav button p { font-size:12px !important; }
  }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_resource
def _init_db() -> bool:
    db.siapkan()
    return True


_init_db()


# ----------------------------------------------------------------------
# Sesi & helper
# ----------------------------------------------------------------------
def pengguna() -> dict | None:
    return st.session_state.get("pengguna")


def is_pemilik() -> bool:
    return (pengguna() or {}).get("peran") == "pemilik"


def flash(jenis: str, pesan: str) -> None:
    st.session_state.setdefault("flash", []).append((jenis, pesan))


def tampil_flash() -> None:
    for jenis, pesan in st.session_state.pop("flash", []):
        (st.success if jenis == "sukses" else st.error)(pesan)


def html(teks: str) -> None:
    st.markdown(teks, unsafe_allow_html=True)


def label_langkah(teks: str) -> None:
    html(f'<span class="langkah">{escape(teks)}</span>')


class H(str):
    """Isi sel yang sudah berupa HTML (tidak di-escape)."""


def _sel(v) -> str:
    return v if isinstance(v, H) else escape("" if v is None else str(v))


def tabel(kolom: list, baris: list[list], kiri: set[int] | None = None, sorot: set | None = None,
          kelas_baris: dict | None = None, bungkus: set[int] | None = None) -> None:
    """Tabel HTML ringkas: bisa digeser ke samping, kolom pertama tetap terlihat."""
    kiri, sorot, kelas_baris, bungkus = kiri or set(), sorot or set(), kelas_baris or {}, bungkus or set()

    def kls(i, j=None):
        c = []
        if i in kiri:
            c.append("kiri")
        if i in bungkus:
            c.append("bungkus")
        if j is not None and (j, i) in sorot:
            c.append("sorot")
        return f' class="{" ".join(c)}"' if c else ""

    kepala = "".join(f"<th{kls(i)}>{_sel(k)}</th>" for i, k in enumerate(kolom))
    isi = "".join(
        f'<tr class="{kelas_baris.get(j, "")}">' + "".join(f"<td{kls(i, j)}>{_sel(v)}</td>" for i, v in enumerate(b)) + "</tr>"
        for j, b in enumerate(baris)
    )
    html(f'<div class="tbl"><table><thead><tr>{kepala}</tr></thead><tbody>{isi}</tbody></table></div>')


def bar(rasio: float, teks: str = "") -> H:
    lebar = max(0.0, min(100.0, rasio * 100))
    return H(f'{escape(teks)}<div class="bar"><span style="width:{lebar:.1f}%"></span></div>')


def badge(kelas: str) -> H:
    return H(f'<span class="badge {"ramai" if "Cepat" in kelas else "sunyi"}">{escape(kelas)}</span>')


def stat(label: str, nilai: str, ket: str = "", lebar: bool = False) -> str:
    return (f'<div class="stat{" lebar" if lebar else ""}"><div class="lbl">{escape(label)}</div>'
            f'<div class="nil">{escape(nilai)}</div><div class="ket">{escape(ket)}</div></div>')


# ----------------------------------------------------------------------
# Halaman: Login
# ----------------------------------------------------------------------
def halaman_login() -> None:
    _, tengah, _ = st.columns([1, 2, 1])
    with tengah:
        st.title("🥚 Kios Telur Kartini")
        st.caption("Sistem Pendukung Keputusan · SAW & Naive Bayes")
        with st.form("login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            masuk = st.form_submit_button("Masuk", type="primary", use_container_width=True)
        if masuk:
            akun = db.satu(
                "SELECT id_pengguna, nama_lengkap, username, password, peran FROM pengguna"
                " WHERE username = ? AND status_aktif = 1 LIMIT 1",
                (username.strip(),),
            )
            if akun and bcrypt.checkpw(password.encode(), akun["password"].encode()):
                data = dict(akun)
                data.pop("password")
                st.session_state["pengguna"] = data
                st.rerun()
            st.error("Username atau password salah.")
        st.caption("Akun awal: **bayu** / pemilik123 (pemilik) · **kasir** / kasir123 (kasir)")


# ----------------------------------------------------------------------
# Halaman: Dashboard
# ----------------------------------------------------------------------
def halaman_dashboard() -> None:
    st.title(f"Selamat datang, {pengguna()['nama_lengkap']}")
    st.caption("Ringkasan stok dan hasil Sistem Pendukung Keputusan Kios Telur Kartini.")

    kriteria, alternatif, nilai = db.saw_ambil_data()
    saw = saw_hitung(kriteria, alternatif, nilai)
    terbaik = None
    if saw["peringkat"]:
        id_terbaik = next(i for i, r in saw["peringkat"].items() if r == 1)
        terbaik = next(a for a in alternatif if a["id_pemasok"] == id_terbaik)

    jumlah_data = db.satu("SELECT COUNT(*) FROM dataset_naive_bayes")[0]
    awal_bulan = datetime.now(WITA).strftime("%Y-%m-01")
    kerugian = db.satu(
        "SELECT COALESCE(SUM(nilai_kerugian), 0) FROM telur_rusak WHERE tanggal >= ?", (awal_bulan,)
    )[0]

    html(
        '<div class="stat-grid">'
        + stat(
            "Pemasok terbaik (SAW)",
            terbaik["kode_alternatif"] if terbaik else "-",
            f"{terbaik['nama_pemasok']} · V = {angka(saw['skor'][terbaik['id_pemasok']])}"
            if terbaik else "Periksa bobot & nilai pemasok",
            lebar=True,
        )
        + stat("Data latih Naive Bayes", f"{jumlah_data} baris", "Dasar prediksi restok")
        + stat("Kerugian rusak bulan ini", rupiah(kerugian), "Pecah, retak, busuk")
        + "</div>"
    )

    st.subheader("Stok Saat Ini")
    baris = []
    for s in db.semua("SELECT * FROM jenis_telur ORDER BY id_jenis"):
        rasio = s["stok_saat_ini"] / s["kapasitas_standar"] if s["kapasitas_standar"] else 0
        isi = s["isi_per_kemasan"]
        kemasan, sisa = divmod(s["stok_saat_ini"], isi)
        stok = f"{kemasan} {s['satuan_kemasan']}" + (f" + {sisa} {s['satuan_dasar']}" if sisa else "")
        baris.append([
            s["nama_jenis"].replace("Telur ", ""),
            H(f"{escape(stok)}<small>dari {s['kapasitas_standar'] // isi} {escape(s['satuan_kemasan'])}</small>"),
            H(f"{persen(rasio, 1)} · <b>{nb_kategori_stok(rasio)}</b>"
              f'<div class="bar"><span style="width:{min(100.0, rasio * 100):.1f}%"></span></div>'),
        ])
    tabel(["Jenis Telur", "Stok", "Isi · Kategori X3"], baris)

    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        label_langkah("SAW")
        st.markdown("**Pemilihan Pemasok Telur Ayam**")
        st.caption("Tabel awal, 5 langkah perhitungan, dan peringkat pemasok.")
        st.page_link(HAL_SAW, label="Buka SAW →")
    with c2, st.container(border=True):
        label_langkah("NAIVE BAYES")
        st.markdown("**Prediksi Jadwal Restok**")
        st.caption("Prior, likelihood dengan Laplace smoothing, posterior, dan rekomendasi restok.")
        st.page_link(HAL_NB, label="Buka Naive Bayes →")


# ----------------------------------------------------------------------
# Halaman: SAW
# ----------------------------------------------------------------------
def halaman_saw() -> None:
    tampil_flash()
    kriteria, alternatif, nilai = db.saw_ambil_data()
    saw = saw_hitung(kriteria, alternatif, nilai)
    kode = [k["kode_kriteria"] for k in kriteria]

    st.title("Pemilihan Pemasok — SAW")
    st.caption(
        f"Simple Additive Weighting untuk memeringkat {len(alternatif)} agen telur ayam di Manado "
        f"berdasarkan {len(kriteria)} kriteria."
    )
    for pesan in saw["error"]:
        st.error(pesan)

    if saw["peringkat"]:
        id_terbaik = next(i for i, r in saw["peringkat"].items() if r == 1)
        t = next(a for a in alternatif if a["id_pemasok"] == id_terbaik)
        html(
            f'<div class="hasil"><div class="lbl">Rekomendasi pemasok terbaik</div>'
            f'<div class="nil">{escape(t["kode_alternatif"])} — {escape(t["nama_pemasok"])}</div>'
            f'Nilai preferensi (V) = <b>{angka(saw["skor"][id_terbaik])}</b>, '
            f'peringkat 1 dari {len(alternatif)} pemasok.</div>'
        )

    # ---------- TABEL AWAL ----------
    with st.container(border=True):
        label_langkah("TABEL AWAL")
        st.subheader("Matriks Keputusan (X)")
        st.caption("Nilai mentah setiap alternatif (A) terhadap setiap kriteria (C). Geser tabel ke samping bila perlu.")

        mode_ubah = is_pemilik() and st.toggle("Ubah nilai pemasok", key="saw_ubah")
        if mode_ubah:
            df = pd.DataFrame(
                [
                    {"Alt": a["kode_alternatif"],
                     **{k["kode_kriteria"]: nilai.get(a["id_pemasok"], {}).get(k["id_kriteria"]) for k in kriteria}}
                    for a in alternatif
                ]
            )
            hasil_edit = st.data_editor(
                df,
                hide_index=True,
                use_container_width=True,
                disabled=["Alt"],
                column_config={c: st.column_config.NumberColumn(c, min_value=0.01, format="%g") for c in kode},
                key="editor_nilai",
            )
            if st.button("Simpan nilai & hitung ulang", type="primary", use_container_width=True):
                daftar = []
                for i, a in enumerate(alternatif):
                    for k in kriteria:
                        x = ke_angka(hasil_edit.iloc[i][k["kode_kriteria"]])
                        if x is None or pd.isna(x) or x <= 0:
                            st.error("Semua nilai pemasok wajib diisi angka lebih dari 0.")
                            return
                        daftar.append((a["id_pemasok"], k["id_kriteria"], x))
                db.ubah_banyak(
                    "INSERT INTO nilai_pemasok (id_pemasok, id_kriteria, nilai) VALUES (?, ?, ?)"
                    " ON CONFLICT(id_pemasok, id_kriteria) DO UPDATE SET nilai = excluded.nilai",
                    daftar,
                )
                flash("sukses", "Nilai pemasok berhasil diperbarui dan perhitungan SAW sudah dihitung ulang.")
                st.session_state["saw_ubah"] = False
                st.rerun()
        else:
            tabel(
                ["Alt"] + kode,
                [
                    [a["kode_alternatif"]]
                    + [angka_ringkas(x) if (x := nilai.get(a["id_pemasok"], {}).get(k["id_kriteria"])) is not None
                       else H('<span class="badge salah">kosong</span>') for k in kriteria]
                    for a in alternatif
                ],
            )

        st.markdown("**Nama Pemasok**")
        tabel(["Alt", "Nama Pemasok"], [[a["kode_alternatif"], a["nama_pemasok"]] for a in alternatif], kiri={1})

        st.markdown("**Keterangan Kriteria**")
        tabel(
            ["Kode", "Kriteria", "Sifat"],
            [[k["kode_kriteria"],
              H(f"{escape(k['nama_kriteria'])}<small>Satuan: {escape(k['satuan'] or '-')}</small>"),
              H(f'<span class="badge {"ok" if k["sifat"] == "benefit" else "salah"}">{k["sifat"].capitalize()}</span>')]
             for k in kriteria],
            kiri={1}, bungkus={1},
        )

    # ---------- LANGKAH 1 ----------
    with st.container(border=True):
        label_langkah("LANGKAH 1")
        st.subheader("Tentukan Bobot (W)")
        st.caption("Bobot ditulis dalam desimal. Syarat: W1 + W2 + … + Wn = 1 (100%).")
        if is_pemilik():
            bobot_baru = {}
            with st.container(key="bobot"):
                kolom = st.columns(len(kriteria))
                for kol, k in zip(kolom, kriteria):
                    bobot_baru[k["id_kriteria"]] = kol.number_input(
                        k["kode_kriteria"], min_value=0.0, max_value=1.0, step=0.05,
                        value=float(k["bobot"]), format="%.2f", key=f"bobot_{k['id_kriteria']}",
                    )
            total = sum(bobot_baru.values())
            ok = abs(total - 1) < SAW_TOLERANSI_BOBOT
            html(f'Total = <b>{angka(total, 2)}</b> &nbsp;<span class="badge {"ok" if ok else "salah"}">'
                 f'{"Valid = 1" if ok else "Belum = 1"}</span>')
            if st.button("Simpan bobot", type="primary", use_container_width=True):
                if not ok:
                    st.error(f"Bobot tidak disimpan: total bobot = {angka(total, 2)}. Total seluruh bobot wajib = 1 (100%).")
                else:
                    db.ubah_banyak(
                        "UPDATE kriteria_saw SET bobot = ? WHERE id_kriteria = ?",
                        [(round(w, 2), i) for i, w in bobot_baru.items()],
                    )
                    flash("sukses", "Bobot kriteria berhasil disimpan. Total bobot = 1.")
                    st.rerun()
        else:
            tabel(["Bobot"] + kode + ["Total"],
                  [["W"] + [angka(k["bobot"], 2) for k in kriteria] + [angka(saw["total_bobot"], 2)]])
            html(f'<span class="badge {"ok" if saw["bobot_valid"] else "salah"}">'
                 f'{"Valid = 1" if saw["bobot_valid"] else "Belum = 1"}</span>')

    if saw["pembagi"]:
        # ---------- LANGKAH 2 ----------
        with st.container(border=True):
            label_langkah("LANGKAH 2")
            st.subheader("Tentukan Benefit dan Cost")
            st.caption("Benefit memakai nilai terbesar (MAX) pada kolomnya, Cost memakai nilai terkecil (MIN).")
            kepala = ["Alt"] + [H(f"{escape(k['kode_kriteria'])}<small>{k['sifat']}</small>") for k in kriteria]
            baris, sorot = [], set()
            for j, a in enumerate(alternatif):
                r = [a["kode_alternatif"]]
                for i, k in enumerate(kriteria, start=1):
                    x = nilai[a["id_pemasok"]][k["id_kriteria"]]
                    if x == saw["pembagi"][k["id_kriteria"]]:
                        sorot.add((j, i))
                    r.append(angka_ringkas(x))
                baris.append(r)
            baris.append(["Pembagi"] + [
                H(f"<small>{'MAX' if k['sifat'] == 'benefit' else 'MIN'}</small>{angka_ringkas(saw['pembagi'][k['id_kriteria']])}")
                for k in kriteria])
            tabel(kepala, baris, sorot=sorot, kelas_baris={len(baris) - 1: "pembagi"})

        # ---------- LANGKAH 3 ----------
        with st.container(border=True):
            label_langkah("LANGKAH 3")
            st.subheader("Normalisasi (R)")
            st.latex(r"\text{Benefit: } R_{ij} = \frac{X_{ij}}{\max_i X_{ij}}")
            st.latex(r"\text{Cost: } R_{ij} = \frac{\min_i X_{ij}}{X_{ij}}")
            baris = []
            for a in alternatif:
                r = [a["kode_alternatif"]]
                for k in kriteria:
                    x = nilai[a["id_pemasok"]][k["id_kriteria"]]
                    p = saw["pembagi"][k["id_kriteria"]]
                    pecahan = (f"{angka_ringkas(x)}/{angka_ringkas(p)}" if k["sifat"] == "benefit"
                               else f"{angka_ringkas(p)}/{angka_ringkas(x)}")
                    r.append(H(f"{angka(saw['normal'][a['id_pemasok']][k['id_kriteria']])}<small>{escape(pecahan)}</small>"))
                baris.append(r)
            tabel(["Alt"] + kode, baris)

    if saw["skor"]:
        # ---------- LANGKAH 4 ----------
        with st.container(border=True):
            label_langkah("LANGKAH 4")
            st.subheader("Perangkingan Tabel (1)")
            st.caption("Setiap nilai normalisasi dikalikan bobot kriterianya: Rij × Wj.")
            tabel(
                ["Alt"] + [H(f"{escape(k['kode_kriteria'])}<small>× {angka(k['bobot'], 2)}</small>") for k in kriteria],
                [[a["kode_alternatif"]] + [angka(saw["terbobot"][a["id_pemasok"]][k["id_kriteria"]]) for k in kriteria]
                 for a in alternatif],
            )

        # ---------- LANGKAH 5 ----------
        with st.container(border=True):
            label_langkah("LANGKAH 5")
            st.subheader("Perangkingan Tabel (2)")
            st.latex(r"V_i = \sum_{j=1}^{n} R_{ij} \times W_j")
            tabel(
                ["Alt"] + kode + ["Hasil"],
                [[a["kode_alternatif"]]
                 + [angka(saw["terbobot"][a["id_pemasok"]][k["id_kriteria"]]) for k in kriteria]
                 + [H(f"<b>{angka(saw['skor'][a['id_pemasok']])}</b>")]
                 for a in alternatif],
            )

            st.markdown("**Peringkat Pemasok Terbaik**")
            urut = sorted(alternatif, key=lambda a: saw["peringkat"][a["id_pemasok"]])
            tabel(
                ["#", "Pemasok", "Hasil (V)"],
                [[saw["peringkat"][a["id_pemasok"]],
                  H(f"<b>{escape(a['kode_alternatif'])}</b> · {escape(a['nama_pemasok'])}"),
                  bar(saw["skor"][a["id_pemasok"]], angka(saw["skor"][a["id_pemasok"]]))]
                 for a in urut],
                kiri={1}, bungkus={1},
                kelas_baris={0: "terbaik"},
            )


# ----------------------------------------------------------------------
# Halaman: Naive Bayes
# ----------------------------------------------------------------------
def halaman_nb() -> None:
    tampil_flash()
    dataset = db.semua(
        "SELECT id_data, tanggal_periode, momentum_waktu, tren_harga, sisa_stok, pesanan_langganan,"
        " kelas_restok, sumber_data, keterangan FROM dataset_naive_bayes"
        " ORDER BY tanggal_periode DESC, id_data DESC"
    )
    stok_ayam = db.satu(
        "SELECT COALESCE(SUM(stok_saat_ini),0), COALESCE(SUM(kapasitas_standar),0) FROM jenis_telur WHERE kategori='ayam'"
    )
    rasio_stok = stok_ayam[0] / stok_ayam[1] if stok_ayam[1] else 0
    saran_stok = nb_kategori_stok(rasio_stok)
    sekarang = datetime.now(WITA)
    saran_momentum = "Akhir Pekan" if sekarang.isoweekday() in (6, 7) else "Hari Biasa"
    saran = {"momentum_waktu": saran_momentum, "sisa_stok": saran_stok}

    jumlah_kelas = {k: sum(1 for d in dataset if d["kelas_restok"] == k) for k in NB_KELAS}
    st.title("Prediksi Restok — Naive Bayes")
    st.caption(
        f"Categorical Naive Bayes dengan Laplace Smoothing (α = 1) dari {len(dataset)} data latih "
        f"({jumlah_kelas['Restok Cepat (Ramai)']} Ramai, {jumlah_kelas['Restok Normal (Sunyi)']} Sunyi)."
    )

    # ---------- INPUT ----------
    with st.container(border=True):
        label_langkah("INPUT")
        st.subheader("Kondisi Pasar Periode Berikutnya")
        with st.form("form_prediksi"):
            masukan = {}
            for i, (nama, atr) in enumerate(NB_ATRIBUT.items()):
                if i % 2 == 0:
                    kolom = st.columns(2)
                with kolom[i % 2]:
                    bawaan = saran.get(nama)
                    masukan[nama] = st.selectbox(
                        f"{atr['kode']} · {atr['label']}", atr["nilai"],
                        index=atr["nilai"].index(bawaan) if bawaan else None,
                        placeholder="— pilih —", key=f"in_{nama}",
                    )
                    if nama == "sisa_stok":
                        st.caption(
                            f"Stok ayam {angka(stok_ayam[0] // 30, 0)} dari "
                            f"{angka(stok_ayam[1] // 30, 0)} baki ({persen(rasio_stok, 1)}) → **{saran_stok}**"
                        )
                    elif nama == "momentum_waktu":
                        st.caption(f"Hari ini: {saran_momentum}. Pilih \"Menjelang Hari Raya\" bila mendekati hari raya.")
            hitung = st.form_submit_button("Hitung prediksi", type="primary", use_container_width=True)
        if hitung:
            st.session_state["nb_input"] = dict(masukan)
        if st.session_state.get("nb_input") and st.button("Reset", use_container_width=True):
            st.session_state.pop("nb_input", None)
            for nama in NB_ATRIBUT:
                st.session_state.pop(f"in_{nama}", None)
            st.rerun()

    masukan = st.session_state.get("nb_input")
    nb = nb_prediksi(dataset, masukan) if masukan else None
    if nb:
        for pesan in nb["error"]:
            st.error(pesan)
    if nb and nb["keputusan"]:
        tampil_hasil_nb(nb, masukan)

    nilai_form = {**saran, **{k: v for k, v in (masukan or {}).items() if v}}
    tampil_data_latih(dataset, nilai_form, nb["keputusan"] if nb else None)


def tampil_hasil_nb(nb: dict, masukan: dict) -> None:
    menang = nb["keputusan"]
    kelas_list = list(NB_KELAS)
    saran_html = "".join(f"<li>{escape(s)}</li>" for s in NB_REKOMENDASI[menang])
    html(
        f'<div class="hasil"><div class="lbl">Keputusan jadwal restok</div>'
        f'<div class="nil">{escape(menang)}</div>'
        f'Tingkat keyakinan relatif <b>{persen(nb["keyakinan"][menang])}</b> '
        f'(V<sub>NB</sub> = {nb_angka(nb["posterior"][menang])}).<ul>{saran_html}</ul></div>'
    )

    with st.container(border=True):
        label_langkah("LANGKAH 1")
        st.subheader("Prior Probability")
        st.latex(r"P(C_j) = \frac{N(C_j)}{N_{total}}")
        tabel(
            ["Kelas", "Keterangan", "P(Cj)"],
            [[NB_KELAS[k], badge(k), H(f"<b>{nb_angka(pr['p'], 4)}</b><small>{pr['n']}/{nb['n_total']}</small>")]
             for k, pr in nb["prior"].items()],
            kiri={1},
        )

    with st.container(border=True):
        label_langkah("LANGKAH 2")
        st.subheader("Likelihood + Laplace Smoothing")
        st.latex(r"P(x_i \mid C_j) = \frac{\text{count}(x_i \wedge C_j) + 1}{N(C_j) + k_i}")
        st.caption("ki = jumlah nilai unik atribut ke-i. Penambahan +1 mencegah probabilitas nol (zero-frequency).")
        st.markdown("**Likelihood untuk input yang dipilih**")
        baris = []
        for nama, atr in NB_ATRIBUT.items():
            r = [atr["kode"], H(f"{escape(masukan[nama])}<small>{escape(atr['label'])} · k={len(atr['nilai'])}</small>")]
            for k in kelas_list:
                l = nb["likelihood"][nama][k]
                r.append(H(f"<b>{nb_angka(l['p'], 4)}</b><small>({l['count']}+1)/({l['n']}+{l['k']})</small>"))
            baris.append(r)
        tabel(["Atr", "Nilai input"] + [f"P(x|{NB_KELAS[k]})" for k in kelas_list], baris, kiri={1})
        st.caption("C1 = Restok Cepat (Ramai) · C2 = Restok Normal (Sunyi)")

        with st.expander("Tabel probabilitas lengkap semua nilai atribut"):
            for nama, atr in NB_ATRIBUT.items():
                st.markdown(f"**{atr['kode']} · {atr['label']} (k = {len(atr['nilai'])})**")
                baris, terpilih = [], {}
                for j, v in enumerate(atr["nilai"]):
                    if masukan[nama] == v:
                        terpilih[j] = "terbaik"
                    r = [v]
                    for k in kelas_list:
                        sel = nb["tabel"][nama][v][k]
                        r.append(H(f"{nb_angka(sel['p'], 4)}<small>({sel['count']}+1)/({sel['n']}+{sel['k']})</small>"))
                    baris.append(r)
                tabel(["Nilai"] + [f"P(x|{NB_KELAS[k]})" for k in kelas_list], baris, kelas_baris=terpilih)

    with st.container(border=True):
        label_langkah("LANGKAH 3")
        st.subheader("Posterior Probability")
        st.latex(r"V_{NB}(C_j) = P(C_j) \times \prod_{i=1}^{4} P(x_i \mid C_j)")
        baris = []
        for k in kelas_list:
            faktor = [nb_angka(nb["prior"][k]["p"], 4)] + [nb_angka(nb["likelihood"][n][k]["p"], 4) for n in NB_ATRIBUT]
            baris.append([NB_KELAS[k], H(f"<b>{nb_angka(nb['posterior'][k], 6)}</b><small>{' × '.join(faktor)}</small>")])
        tabel(["Kelas", "V_NB = P(Cj) × Π P(xi|Cj)"], baris, kiri={1}, bungkus={1},
              kelas_baris={kelas_list.index(menang): "terbaik"})

    with st.container(border=True):
        label_langkah("LANGKAH 4")
        st.subheader("Keputusan Akhir")
        st.latex(r"\text{Keyakinan}(C_j) = \frac{V_{NB}(C_j)}{\sum V_{NB}} \times 100\%")
        html('<div class="stat-grid">' + "".join(
            stat(f"{NB_KELAS[k]} · {k}", persen(nb["keyakinan"][k])) for k in kelas_list) + "</div>")
        st.caption(f"Karena V_NB({menang}) lebih besar, sistem memilih kelas **{menang}**.")


def tampil_data_latih(dataset: list[dict], nilai_form: dict, keputusan: str | None) -> None:
    with st.container(border=True):
        label_langkah("DATA LATIH")
        st.subheader("Tambah Data Latih Baru")
        st.caption("Isi kondisi yang benar-benar terjadi beserta keputusan restok yang tepat. Model langsung belajar dari data baru.")
        with st.form("tambah_data", clear_on_submit=True):
            kol = st.columns(2)
            tanggal = kol[0].date_input("Tanggal periode", value=datetime.now(WITA).date(), format="DD/MM/YYYY")
            baris = {}
            for i, (nama, atr) in enumerate(NB_ATRIBUT.items(), start=1):
                if i % 2 == 0:
                    kol = st.columns(2)
                v = nilai_form.get(nama)
                baris[nama] = kol[i % 2].selectbox(
                    atr["label"], atr["nilai"], index=atr["nilai"].index(v) if v in atr["nilai"] else 0, key=f"t_{nama}"
                )
            kelas_opsi = list(NB_KELAS)
            kelas = st.selectbox(
                "Keputusan (kelas)", kelas_opsi,
                index=kelas_opsi.index(keputusan) if keputusan in kelas_opsi else 0,
                format_func=lambda k: f"{NB_KELAS[k]} · {k}",
            )
            keterangan = st.text_input("Keterangan", max_chars=255, placeholder="contoh: banyak pesanan kue")
            simpan = st.form_submit_button("Simpan data latih", type="primary", use_container_width=True)
        if simpan:
            db.ubah(
                "INSERT INTO dataset_naive_bayes (tanggal_periode, momentum_waktu, tren_harga, sisa_stok,"
                " pesanan_langganan, kelas_restok, sumber_data, keterangan, id_pengguna)"
                " VALUES (?, ?, ?, ?, ?, ?, 'input_manual', ?, ?)",
                (tanggal.isoformat(), baris["momentum_waktu"], baris["tren_harga"], baris["sisa_stok"],
                 baris["pesanan_langganan"], kelas, keterangan.strip()[:255] or None, pengguna()["id_pengguna"]),
            )
            flash("sukses", "Data latih baru berhasil ditambahkan. Model langsung memakai data ini.")
            st.rerun()

        with st.expander(f"Lihat seluruh data latih ({len(dataset)} baris)"):
            tabel(
                ["No", "Tanggal", "X1", "X2", "X3", "X4", "Kelas", "Keterangan"],
                [[i + 1,
                  datetime.strptime(d["tanggal_periode"], "%Y-%m-%d").strftime("%d-%m-%Y"),
                  d["momentum_waktu"], d["tren_harga"], d["sisa_stok"], d["pesanan_langganan"],
                  badge(d["kelas_restok"]),
                  H(f"{escape(d['keterangan'] or '')}<small>ID {d['id_data']} · {escape(d['sumber_data'])}</small>")]
                 for i, d in enumerate(dataset)],
                kiri={2, 3, 4, 5, 7}, bungkus={7},
            )
            st.caption("X1 Momentum · X2 Tren Harga · X3 Sisa Stok · X4 Pesanan Langganan")
            if is_pemilik() and dataset:
                st.markdown("**Hapus data latih** (khusus pemilik)")
                pilihan = {
                    d["id_data"]: f"ID {d['id_data']} · {d['tanggal_periode']} · {d['momentum_waktu']} · {d['kelas_restok']}"
                    for d in dataset
                }
                id_hapus = st.selectbox("Pilih data", list(pilihan), format_func=pilihan.get, key="pilih_hapus")
                yakin = st.checkbox("Saya yakin ingin menghapus data ini", key="yakin_hapus")
                if st.button("Hapus", disabled=not yakin, use_container_width=True):
                    db.ubah("DELETE FROM dataset_naive_bayes WHERE id_data = ?", (int(id_hapus),))
                    flash("sukses", "Data latih berhasil dihapus.")
                    st.session_state.pop("yakin_hapus", None)
                    st.rerun()


# ----------------------------------------------------------------------
# Navigasi
# ----------------------------------------------------------------------
def wajib_login(fungsi, kunci: str):
    """Tampilkan form login bila belum masuk; setelah login tetap di halaman yang diminta."""
    @functools.wraps(fungsi)
    def bungkus():
        if pengguna():
            menu_atas(kunci)
            fungsi()
            st.caption(f"© {datetime.now(WITA).year} Kios Telur Kartini · Modul SPK SAW & Naive Bayes")
        else:
            halaman_login()
    return bungkus


def menu_atas(aktif: str) -> None:
    """Menu yang selalu terlihat di atas (tidak tersembunyi di sidebar saat dibuka di HP)."""
    with st.container(key="nav"):
        html(f'<p class="nav-user">🥚 <b>Kios Telur Kartini</b> · {escape(pengguna()["nama_lengkap"])}</p>')
        kolom = st.columns([1.15, 0.6, 1.2, 0.85])
        for kol, (kunci, hal, label) in zip(kolom, [("dash", HAL_DASH, "Dashboard"), ("saw", HAL_SAW, "SAW"),
                                                  ("nb", HAL_NB, "Naive Bayes")]):
            with kol.container(key=f"nav_{kunci}_{'on' if kunci == aktif else 'off'}"):
                st.page_link(hal, label=label)
        if kolom[3].button("Keluar", key="keluar", use_container_width=True):
            st.session_state.clear()
            st.rerun()


HAL_DASH = st.Page(wajib_login(halaman_dashboard, "dash"), title="Dashboard SPK", url_path="dashboard", default=True)
HAL_SAW = st.Page(wajib_login(halaman_saw, "saw"), title="Pemilihan Pemasok (SAW)", url_path="saw")
HAL_NB = st.Page(wajib_login(halaman_nb, "nb"), title="Prediksi Restok (Naive Bayes)", url_path="naive_bayes")

st.navigation([HAL_DASH, HAL_SAW, HAL_NB], position="hidden").run()
