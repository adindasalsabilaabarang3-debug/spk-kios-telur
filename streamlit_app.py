"""
SPK Kios Telur Kartini — versi Streamlit (SAW & Naive Bayes)
Jalankan lokal : streamlit run streamlit_app.py
Hosting        : Streamlit Community Cloud (lihat README.md)
"""
from __future__ import annotations

import functools
from datetime import datetime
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
  .block-container { padding-top: 2rem; max-width: 1200px; }
  h1, h2, h3 { color: #7A3A10; }
  .langkah { display:inline-block; background:#F2A900; color:#2B2118; font-weight:700;
             font-size:11px; letter-spacing:.06em; padding:3px 10px; border-radius:999px; }
  .hasil { background:linear-gradient(135deg,#A4511A,#7A3A10); color:#fff; border-radius:12px;
           padding:18px 20px; margin:8px 0 16px; border-bottom:4px solid #F2A900; }
  .hasil .lbl { font-size:13px; opacity:.85; }
  .hasil .nil { font-size:22px; font-weight:700; margin:2px 0 6px; }
  .hasil ul { margin:8px 0 0 18px; padding:0; }
  @media (max-width: 640px) {
    .block-container { padding-left: .8rem; padding-right: .8rem; }
    h1 { font-size: 1.5rem !important; }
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


def label_langkah(teks: str) -> None:
    st.markdown(f'<span class="langkah">{teks}</span>', unsafe_allow_html=True)


def tabel(df: pd.DataFrame, **kw) -> None:
    st.dataframe(df, hide_index=True, use_container_width=True, **kw)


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

    k1, k2, k3 = st.columns(3)
    with k1:
        st.metric("Pemasok telur ayam terbaik (SAW)", terbaik["kode_alternatif"] if terbaik else "-")
        st.caption(
            f"{terbaik['nama_pemasok']} · V = {angka(saw['skor'][terbaik['id_pemasok']])}"
            if terbaik else "Periksa bobot & nilai pemasok"
        )
    with k2:
        st.metric("Data latih Naive Bayes", f"{jumlah_data} baris")
        st.page_link(HAL_NB, label="Buat prediksi jadwal restok →")
    with k3:
        st.metric("Kerugian telur rusak bulan ini", rupiah(kerugian))
        st.caption("Pecah, retak, dan busuk yang tercatat")

    st.subheader("Stok Saat Ini")
    baris = []
    for s in db.semua("SELECT * FROM jenis_telur ORDER BY id_jenis"):
        rasio = s["stok_saat_ini"] / s["kapasitas_standar"] if s["kapasitas_standar"] else 0
        isi = s["isi_per_kemasan"]
        kemasan, sisa = divmod(s["stok_saat_ini"], isi)
        stok = f"{kemasan} {s['satuan_kemasan']}" + (f" + {sisa} {s['satuan_dasar']}" if sisa else "")
        baris.append({
            "Jenis Telur": s["nama_jenis"],
            "Stok": stok,
            "Kapasitas": f"{s['kapasitas_standar'] // isi} {s['satuan_kemasan']}",
            "Persentase": min(100.0, round(rasio * 100, 1)),
            "Kategori X3": nb_kategori_stok(rasio),
        })
    tabel(
        pd.DataFrame(baris),
        column_config={
            "Persentase": st.column_config.ProgressColumn("Persentase", format="%.1f%%", min_value=0, max_value=100)
        },
    )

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

    st.title("Pemilihan Pemasok Telur Ayam — Metode SAW")
    st.caption(
        f"Simple Additive Weighting untuk memeringkat {len(alternatif)} agen telur ayam di Manado "
        f"berdasarkan {len(kriteria)} kriteria."
    )
    for pesan in saw["error"]:
        st.error(pesan)

    if saw["peringkat"]:
        id_terbaik = next(i for i, r in saw["peringkat"].items() if r == 1)
        t = next(a for a in alternatif if a["id_pemasok"] == id_terbaik)
        st.markdown(
            f'<div class="hasil"><div class="lbl">Rekomendasi pemasok terbaik</div>'
            f'<div class="nil">{t["kode_alternatif"]} — {t["nama_pemasok"]}</div>'
            f'Nilai preferensi (V) = <b>{angka(saw["skor"][id_terbaik])}</b>, '
            f'peringkat 1 dari {len(alternatif)} pemasok.</div>',
            unsafe_allow_html=True,
        )

    # ---------- TABEL AWAL ----------
    with st.container(border=True):
        label_langkah("TABEL AWAL")
        st.subheader("Matriks Keputusan (X)")
        st.caption("Nilai mentah setiap alternatif (A) terhadap setiap kriteria (C).")

        mode_ubah = is_pemilik() and st.toggle("Ubah nilai pemasok", key="saw_ubah")
        if mode_ubah:
            df = pd.DataFrame(
                [
                    {"Alternatif": a["kode_alternatif"], "Nama Pemasok": a["nama_pemasok"],
                     **{k["kode_kriteria"]: nilai.get(a["id_pemasok"], {}).get(k["id_kriteria"]) for k in kriteria}}
                    for a in alternatif
                ]
            )
            hasil_edit = st.data_editor(
                df,
                hide_index=True,
                use_container_width=True,
                disabled=["Alternatif", "Nama Pemasok"],
                column_config={c: st.column_config.NumberColumn(c, min_value=0.01, format="%g") for c in kode},
                key="editor_nilai",
            )
            if st.button("Simpan nilai & hitung ulang", type="primary"):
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
            tabel(pd.DataFrame([
                {"Alternatif": a["kode_alternatif"], "Nama Pemasok": a["nama_pemasok"],
                 **{k["kode_kriteria"]: (angka_ringkas(x) if (x := nilai.get(a["id_pemasok"], {}).get(k["id_kriteria"])) is not None else "kosong")
                    for k in kriteria}}
                for a in alternatif
            ]))

        st.markdown("**Keterangan Kriteria**")
        tabel(pd.DataFrame([
            {"Kode": k["kode_kriteria"], "Kriteria": k["nama_kriteria"], "Satuan": k["satuan"] or "-",
             "Sifat": k["sifat"].capitalize()}
            for k in kriteria
        ]))

    # ---------- LANGKAH 1 ----------
    with st.container(border=True):
        label_langkah("LANGKAH 1")
        st.subheader("Tentukan Bobot (W)")
        st.caption("Bobot ditulis dalam desimal. Syarat: W1 + W2 + … + Wn = 1 (100%).")
        if is_pemilik():
            kolom = st.columns(len(kriteria))
            bobot_baru = {}
            for kol, k in zip(kolom, kriteria):
                bobot_baru[k["id_kriteria"]] = kol.number_input(
                    k["kode_kriteria"], min_value=0.0, max_value=1.0, step=0.01,
                    value=float(k["bobot"]), format="%.2f", key=f"bobot_{k['id_kriteria']}",
                )
            total = sum(bobot_baru.values())
            ok = abs(total - 1) < SAW_TOLERANSI_BOBOT
            st.markdown(f"Total = **{angka(total, 2)}** " + ("✅ Valid = 1" if ok else "❌ Belum = 1"))
            if st.button("Simpan bobot", type="primary"):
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
            tabel(pd.DataFrame([{"Bobot": "W", **{k["kode_kriteria"]: angka(k["bobot"], 2) for k in kriteria},
                                 "Total": angka(saw["total_bobot"], 2)}]))
            st.markdown("✅ Valid = 1" if saw["bobot_valid"] else "❌ Belum = 1")

    if saw["pembagi"]:
        # ---------- LANGKAH 2 ----------
        with st.container(border=True):
            label_langkah("LANGKAH 2")
            st.subheader("Tentukan Benefit dan Cost")
            st.caption("Benefit memakai nilai terbesar (MAX) pada kolomnya, Cost memakai nilai terkecil (MIN).")
            judul = {k["kode_kriteria"]: f"{k['kode_kriteria']} ({k['sifat']})" for k in kriteria}
            rows = [
                {"Alternatif": a["kode_alternatif"],
                 **{judul[k["kode_kriteria"]]: angka_ringkas(nilai[a["id_pemasok"]][k["id_kriteria"]]) for k in kriteria}}
                for a in alternatif
            ]
            rows.append({"Alternatif": "Pembagi", **{
                judul[k["kode_kriteria"]]: f"{'MAX' if k['sifat'] == 'benefit' else 'MIN'} = {angka_ringkas(saw['pembagi'][k['id_kriteria']])}"
                for k in kriteria}})
            df2 = pd.DataFrame(rows)

            def sorot(_):
                gaya = pd.DataFrame("", index=df2.index, columns=df2.columns)
                for i, a in enumerate(alternatif):
                    for k in kriteria:
                        if nilai[a["id_pemasok"]][k["id_kriteria"]] == saw["pembagi"][k["id_kriteria"]]:
                            gaya.iloc[i, df2.columns.get_loc(judul[k["kode_kriteria"]])] = "background-color:#FFF4D6;font-weight:700"
                gaya.iloc[-1, :] = "background-color:#F2A900;font-weight:700"
                return gaya

            tabel(df2.style.apply(sorot, axis=None))

        # ---------- LANGKAH 3 ----------
        with st.container(border=True):
            label_langkah("LANGKAH 3")
            st.subheader("Normalisasi (R)")
            c1, c2 = st.columns(2)
            c1.latex(r"\text{Benefit: } R_{ij} = \frac{X_{ij}}{\max_i X_{ij}}")
            c2.latex(r"\text{Cost: } R_{ij} = \frac{\min_i X_{ij}}{X_{ij}}")
            rows = []
            for a in alternatif:
                r = {"Alternatif": a["kode_alternatif"]}
                for k in kriteria:
                    x = nilai[a["id_pemasok"]][k["id_kriteria"]]
                    p = saw["pembagi"][k["id_kriteria"]]
                    pecahan = f"{angka_ringkas(x)}/{angka_ringkas(p)}" if k["sifat"] == "benefit" else f"{angka_ringkas(p)}/{angka_ringkas(x)}"
                    r[k["kode_kriteria"]] = f"{angka(saw['normal'][a['id_pemasok']][k['id_kriteria']])}  ({pecahan})"
                rows.append(r)
            tabel(pd.DataFrame(rows))

    if saw["skor"]:
        # ---------- LANGKAH 4 ----------
        with st.container(border=True):
            label_langkah("LANGKAH 4")
            st.subheader("Perangkingan Tabel (1)")
            st.caption("Setiap nilai normalisasi dikalikan bobot kriterianya: Rij × Wj.")
            tabel(pd.DataFrame([
                {"Alternatif": a["kode_alternatif"],
                 **{f"{k['kode_kriteria']} × {angka(k['bobot'], 2)}": angka(saw["terbobot"][a["id_pemasok"]][k["id_kriteria"]]) for k in kriteria}}
                for a in alternatif
            ]))

        # ---------- LANGKAH 5 ----------
        with st.container(border=True):
            label_langkah("LANGKAH 5")
            st.subheader("Perangkingan Tabel (2)")
            st.latex(r"V_i = \sum_{j=1}^{n} R_{ij} \times W_j")
            tabel(pd.DataFrame([
                {"Alternatif": a["kode_alternatif"],
                 **{k["kode_kriteria"]: angka(saw["terbobot"][a["id_pemasok"]][k["id_kriteria"]]) for k in kriteria},
                 "Hasil": angka(saw["skor"][a["id_pemasok"]])}
                for a in alternatif
            ]))

            st.markdown("**Peringkat Pemasok Terbaik**")
            urut = sorted(alternatif, key=lambda a: saw["peringkat"][a["id_pemasok"]])
            tabel(
                pd.DataFrame([
                    {"Peringkat": saw["peringkat"][a["id_pemasok"]], "Alternatif": a["kode_alternatif"],
                     "Nama Pemasok": a["nama_pemasok"], "Hasil (V)": angka(saw["skor"][a["id_pemasok"]]),
                     "Grafik": round(saw["skor"][a["id_pemasok"]], 4)}
                    for a in urut
                ]),
                column_config={"Grafik": st.column_config.ProgressColumn("Grafik", min_value=0, max_value=1, format="%.4f")},
            )


# ----------------------------------------------------------------------
# Halaman: Naive Bayes
# ----------------------------------------------------------------------
def badge(kelas: str) -> str:
    return ("🟠 " if "Cepat" in kelas else "🔵 ") + kelas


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
    st.title("Prediksi Jadwal Restok — Naive Bayes")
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
                            f"Stok telur ayam saat ini {angka(stok_ayam[0] // 30, 0)} baki dari "
                            f"{angka(stok_ayam[1] // 30, 0)} baki ({persen(rasio_stok, 1)}) → **{saran_stok}**"
                        )
                    elif nama == "momentum_waktu":
                        st.caption(f'Hari ini: {saran_momentum}. Pilih "Menjelang Hari Raya" bila mendekati hari raya.')
            hitung = st.form_submit_button("Hitung prediksi", type="primary")
        if hitung:
            st.session_state["nb_input"] = dict(masukan)
        if st.session_state.get("nb_input") and st.button("Reset"):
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
    saran_html = "".join(f"<li>{s}</li>" for s in NB_REKOMENDASI[menang])
    st.markdown(
        f'<div class="hasil"><div class="lbl">Keputusan jadwal restok</div>'
        f'<div class="nil">{menang}</div>'
        f'Tingkat keyakinan relatif <b>{persen(nb["keyakinan"][menang])}</b> '
        f'(V<sub>NB</sub> = {nb_angka(nb["posterior"][menang])}).<ul>{saran_html}</ul></div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        label_langkah("LANGKAH 1")
        st.subheader("Prior Probability")
        st.latex(r"P(C_j) = \frac{N(C_j)}{N_{total}}")
        tabel(pd.DataFrame([
            {"Kelas": NB_KELAS[k], "Keterangan": badge(k), "N(Cj)": pr["n"], "N total": nb["n_total"],
             "P(Cj)": f"{pr['n']}/{nb['n_total']} = {nb_angka(pr['p'], 4)}"}
            for k, pr in nb["prior"].items()
        ]))

    with st.container(border=True):
        label_langkah("LANGKAH 2")
        st.subheader("Conditional Probability (Likelihood + Laplace Smoothing)")
        st.latex(r"P(X_i = x_i \mid C_j) = \frac{\text{count}(X_i = x_i \wedge C_j) + 1}{N(C_j) + k_i}")
        st.caption("ki = jumlah nilai unik atribut ke-i. Penambahan +1 mencegah probabilitas nol (zero-frequency).")
        st.markdown("**Likelihood untuk input yang dipilih**")
        rows = []
        for nama, atr in NB_ATRIBUT.items():
            r = {"Atribut": atr["kode"], "Nilai input": f"{atr['label']} = {masukan[nama]}", "ki": len(atr["nilai"])}
            for k in kelas_list:
                l = nb["likelihood"][nama][k]
                r[f"{NB_KELAS[k]} · {k}"] = f"({l['count']} + 1) / ({l['n']} + {l['k']}) = {nb_angka(l['p'], 4)}"
            rows.append(r)
        tabel(pd.DataFrame(rows))

        with st.expander("Tampilkan tabel probabilitas lengkap semua nilai atribut"):
            for nama, atr in NB_ATRIBUT.items():
                st.markdown(f"**{atr['kode']} · {atr['label']} (k = {len(atr['nilai'])})**")
                rows = []
                for v in atr["nilai"]:
                    r = {"Nilai": ("▶ " if masukan[nama] == v else "") + v}
                    for k in kelas_list:
                        sel = nb["tabel"][nama][v][k]
                        r[f"count | {NB_KELAS[k]}"] = sel["count"]
                        r[f"P(x | {NB_KELAS[k]})"] = f"({sel['count']}+1)/({sel['n']}+{sel['k']}) = {nb_angka(sel['p'], 4)}"
                    rows.append(r)
                tabel(pd.DataFrame(rows))

    with st.container(border=True):
        label_langkah("LANGKAH 3")
        st.subheader("Posterior Probability")
        st.latex(r"V_{NB}(C_j) = P(C_j) \times \prod_{i=1}^{4} P(X_i = x_i \mid C_j)")
        rows = []
        for k in kelas_list:
            faktor = [nb_angka(nb["prior"][k]["p"], 4)] + [nb_angka(nb["likelihood"][n][k]["p"], 4) for n in NB_ATRIBUT]
            rows.append({"Kelas": ("🏆 " if k == menang else "") + badge(k), "Perhitungan": " × ".join(faktor),
                         "V_NB": nb_angka(nb["posterior"][k], 6)})
        tabel(pd.DataFrame(rows))

    with st.container(border=True):
        label_langkah("LANGKAH 4")
        st.subheader("Keputusan Akhir")
        st.latex(r"\text{Keyakinan}(C_j) = \frac{V_{NB}(C_j)}{\sum V_{NB}} \times 100\%")
        kol = st.columns(2)
        for c, k in zip(kol, kelas_list):
            with c:
                st.metric(f"{NB_KELAS[k]} · {k}", persen(nb["keyakinan"][k]))
                st.progress(min(1.0, nb["keyakinan"][k]))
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
            simpan = st.form_submit_button("Simpan data latih", type="primary")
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
            tabel(pd.DataFrame([
                {"No": i + 1, "ID": d["id_data"],
                 "Tanggal": datetime.strptime(d["tanggal_periode"], "%Y-%m-%d").strftime("%d-%m-%Y"),
                 "X1 Momentum": d["momentum_waktu"], "X2 Tren Harga": d["tren_harga"],
                 "X3 Sisa Stok": d["sisa_stok"], "X4 Pesanan": d["pesanan_langganan"],
                 "Kelas": badge(d["kelas_restok"]), "Sumber": d["sumber_data"], "Keterangan": d["keterangan"] or ""}
                for i, d in enumerate(dataset)
            ]))
            if is_pemilik() and dataset:
                st.markdown("**Hapus data latih** (khusus pemilik)")
                pilihan = {
                    d["id_data"]: f"ID {d['id_data']} · {d['tanggal_periode']} · {d['momentum_waktu']} · {d['kelas_restok']}"
                    for d in dataset
                }
                id_hapus = st.selectbox("Pilih data", list(pilihan), format_func=pilihan.get, key="pilih_hapus")
                yakin = st.checkbox("Saya yakin ingin menghapus data ini", key="yakin_hapus")
                if st.button("Hapus", disabled=not yakin):
                    db.ubah("DELETE FROM dataset_naive_bayes WHERE id_data = ?", (int(id_hapus),))
                    flash("sukses", "Data latih berhasil dihapus.")
                    st.session_state.pop("yakin_hapus", None)
                    st.rerun()


# ----------------------------------------------------------------------
# Navigasi
# ----------------------------------------------------------------------
def keluar() -> None:
    st.session_state.clear()
    st.rerun()


def wajib_login(fungsi):
    """Tampilkan form login bila belum masuk; setelah login tetap di halaman yang diminta."""
    @functools.wraps(fungsi)
    def bungkus():
        if pengguna():
            fungsi()
        else:
            halaman_login()
    return bungkus


HAL_DASH = st.Page(wajib_login(halaman_dashboard), title="Dashboard SPK", icon="🏠", url_path="dashboard", default=True)
HAL_SAW = st.Page(wajib_login(halaman_saw), title="Pemilihan Pemasok (SAW)", icon="📊", url_path="saw")
HAL_NB = st.Page(wajib_login(halaman_nb), title="Prediksi Restok (Naive Bayes)", icon="📈", url_path="naive_bayes")

if not pengguna():
    st.navigation([HAL_DASH, HAL_SAW, HAL_NB], position="hidden").run()
else:
    with st.sidebar:
        st.markdown("### 🥚 Kios Telur Kartini")
        st.caption(f"{pengguna()['nama_lengkap']} · {pengguna()['peran'].capitalize()}")
        if st.button("Keluar", use_container_width=True):
            keluar()
    st.navigation([HAL_DASH, HAL_SAW, HAL_NB]).run()
    st.caption(f"© {datetime.now(WITA).year} Kios Telur Kartini · Modul SPK SAW & Naive Bayes")
