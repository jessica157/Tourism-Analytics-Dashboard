"""Halaman Insights & Recommendations. Semua angka dihitung dari data (periode sebelum pandemi), kecuali kotak 'dari notebook'."""
import numpy as np
import pandas as pd
import streamlit as st

from utils import config as C
from utils import data_processing as P
from utils import statistical_analysis as S
from utils import ui
from utils.data_loader import get_data, panel_data_hilang
from utils.visualization import idn


def _daftar(g: pd.DataFrame, n=3, kolom="Rating") -> str:
    return "; ".join(f"<b>{i}</b> ({idn(r[kolom], 2)}, n = {idn(r['Transaksi'])})" for i, r in g.head(n).iterrows()) or "tidak ada"


def render():
    data = get_data()
    ui.page_start("Insights & Recommendations", "Ringkasan temuan dari seluruh halaman dan rekomendasi yang bersumber dari hasil analisis", data)
    if not panel_data_hilang(data):
        return
    f = data.final
    pre = f[f["VisitYear"] < C.PANDEMI_MULAI]
    if pre.empty:
        st.warning("Tidak ada data sebelum pandemi, sehingga insight tidak dapat dihitung.")
        return
    st.caption(f"Insight memakai periode sebelum pandemi ({pre['VisitYear'].min()}–{pre['VisitYear'].max()}, {idn(len(pre))} transaksi); "
               "tahun pandemi hanya dipakai untuk perbandingan tahunan.")
    agg = P.agregat_atraksi(pre)
    seg = S.segmentasi_atraksi(agg)
    st_ = seg["tabel"]
    res = S.popularitas_vs_kepuasan(agg)
    ko = S.konsentrasi(agg)
    cmp_ = P.bandingkan_periode(f)
    dom, intl = pre[pre["Wisatawan"] == "Domestik"], pre[pre["Wisatawan"] == "Mancanegara"]

    # ---------------------------------------------------------------- Temuan utama
    ui.section("Temuan utama")
    c = st.columns(3)
    with c[0]:
        ui.card("Popularitas ≠ kepuasan?", f"ρ = {idn(res['rata']['rho'], 2)}",
                f"p = {S.fmt_p(res['rata']['p'])} · " + ("signifikan" if res["rata"]["p"] < C.ALPHA else "tidak signifikan") + f" · {res['n']} atraksi")
    with c[1]:
        ui.card("Konsentrasi transaksi", f"{ko['n80']} dari {len(agg)} atraksi", f"menghasilkan 80% transaksi · Gini {idn(ko['gini'], 2)}")
    with c[2]:
        ui.card("Atraksi terpopuler", agg.index[0], f"{idn(agg.iloc[0]['Porsi_%'], 1)}% transaksi · rating {idn(agg.iloc[0]['Rating'], 2)}")
    st.write("")
    ui.note(res["teks"])
    ui.note(ko["teks"])
    tp = cmp_["tabel"]
    if C.PERIODE_PANDEMI in tp.index:
        pre_r, pan_r = tp.loc[C.PERIODE_PRE], tp.loc[C.PERIODE_PANDEMI]
        ui.note(f"<b>Pandemi:</b> rata-rata rating {idn(pre_r['Rating_rata2'], 2)} sebelum vs {idn(pan_r['Rating_rata2'], 2)} selama pandemi; "
                f"laju transaksi per bulan tercatat {idn(pre_r['Transaksi_per_bulan_tercatat'], 0)} vs {idn(pan_r['Transaksi_per_bulan_tercatat'], 0)}. "
                "Cakupan bulan pandemi tidak lengkap, jadi hanya perbandingan tahunan yang dibuat.", "warn")

    # ---------------------------------------------------------------- Segmen atraksi
    ui.section("Posisi atraksi: popularitas dan kepuasan")
    cols = st.columns(2)
    info = {"Star Attractions": ("Populer dan berating tinggi", C.HIJAU_TUA), "Hidden Gems": ("Berating tinggi, kurang dikunjungi", C.HIJAU_SEDANG),
            "Popular but Underperforming": ("Ramai tetapi berating rendah", C.ORANYE), "Low Priority": ("Kurang ramai dan berating rendah", C.COKLAT_TUA)}
    for i, k in enumerate(S.KATEGORI):
        g = st_[st_["Segmen"] == k].sort_values("Transaksi", ascending=False)
        with cols[i % 2]:
            with st.container(border=True):
                st.markdown(f"**{k}** · {info[k][0]} ({len(g)} atraksi)")
                if g.empty:
                    st.caption("Tidak ada atraksi pada kategori ini.")
                else:
                    st.dataframe(g[["Destinasi", "Transaksi", "Rating", "Bukti_terbatas"]], width="stretch", height=min(300, 38 * len(g) + 40),
                                 column_config={"Rating": st.column_config.NumberColumn(format="%.2f")})
    st.caption(f"Batas: median transaksi {idn(seg['med_n'], 0)} dan median rating {idn(seg['med_r'], 2)} antar atraksi. "
               "'Bukti_terbatas' = transaksi kurang dari 100.")

    # ---------------------------------------------------------------- Domestik vs mancanegara
    ui.section("Pola preferensi wisatawan domestik dan mancanegara")
    if dom.empty or intl.empty:
        st.info("Salah satu segmen wisatawan tidak memiliki data, sehingga perbandingan tidak dapat dibuat.")
    else:
        def top(d, kol):
            v = d[kol].value_counts(normalize=True) * 100
            return f"{v.index[0]} ({idn(v.iloc[0], 0)}%)"
        t = pd.DataFrame({"Domestik": [len(dom), dom["Rating"].mean(), dom["Tinggi"].mean() * 100, top(dom, "Destinasi"), top(dom, "GrupAtraksi"),
                                       top(dom, "VisitMode"), dom["Attraction"].value_counts().index[0]],
                          "Mancanegara": [len(intl), intl["Rating"].mean(), intl["Tinggi"].mean() * 100, top(intl, "Destinasi"), top(intl, "GrupAtraksi"),
                                          top(intl, "VisitMode"), intl["Attraction"].value_counts().index[0]]},
                         index=["Transaksi", "Rata-rata rating", "Rating 4–5 (%)", "Destinasi terbanyak", "Grup atraksi terbanyak",
                                "Moda terbanyak", "Atraksi terpopuler"])
        st.dataframe(t.astype(str), width="stretch")
        asos = pd.DataFrame([S.asosiasi_kategori(pre, k) for k in ("Destinasi", "GrupAtraksi", "VisitMode")])
        asos["kolom"] = asos["kolom"].map({"Destinasi": "Destinasi (kota)", "GrupAtraksi": "Grup atraksi", "VisitMode": "Moda perjalanan"})
        asos["Kesimpulan"] = np.where(asos["p"] < C.ALPHA, "berbeda nyata", "tidak berbeda nyata")
        asos["Kekuatan"] = pd.cut(asos["v"], [-1, .1, .3, .5, 2], labels=["dapat diabaikan", "kecil", "sedang", "besar"]).astype(str)
        st.dataframe(asos.rename(columns={"kolom": "Dimensi", "chi2": "χ²", "dof": "db", "p": "p-value", "v": "Cramér's V", "n": "n"})[
            ["Dimensi", "χ²", "db", "p-value", "Cramér's V", "Kekuatan", "Kesimpulan"]].style.format({"χ²": "{:.1f}", "p-value": "{:.3g}", "Cramér's V": "{:.3f}"}),
            hide_index=True, width="stretch")
        ui.note("Uji Chi-Square dengan n besar mudah signifikan; gunakan Cramér's V untuk menilai besar perbedaan. "
                "Rincian per kategori ada pada tab Preferensi di halaman Local Tourist dan International Tourist.")

    # ---------------------------------------------------------------- Rekomendasi
    ui.section("Rekomendasi berbasis data")
    hid = st_[st_["Segmen"] == "Hidden Gems"].sort_values("Rating", ascending=False)
    pou = st_[st_["Segmen"] == "Popular but Underperforming"].copy()
    pou["Selisih"] = pou["Rating"] - seg["med_r"]
    pou = pou.sort_values("Selisih")
    pd_ = ko["per_destinasi"] / ko["per_destinasi"].sum() * 100
    pb = P.pola_bulanan(pre)
    sepi = [C.BULAN[m - 1] for m in pb["indeks"].index[pb["indeks"] <= 95]]
    ramai = [C.BULAN[m - 1] for m in pb["indeks"].index[pb["indeks"] >= 105]]
    recs = []
    recs.append(("Promosikan Hidden Gems", f"Atraksi berating di atas median ({idn(seg['med_r'], 2)}) tetapi transaksinya di bawah median ({idn(seg['med_n'], 0)}): {_daftar(hid)}.",
                 "Kampanye dan paket yang menyertakan atraksi ini berpeluang menaikkan kunjungan tanpa risiko kepuasan rendah.",
                 "Rating atraksi bertransaksi sedikit kurang stabil; tandai yang bertanda bukti terbatas dan uji lewat kampanye kecil."))
    recs.append(("Perbaiki atraksi populer berating rendah", f"Atraksi ramai dengan rating di bawah median: {_daftar(pou.assign(Rating=pou['Rating']), 4)}.",
                 "Perbaikan pengalaman di titik ini berdampak pada banyak wisatawan; prioritaskan yang selisih ratingnya terbesar.",
                 "Data tidak memuat teks ulasan, penyebab rating rendah belum diketahui. Lakukan analisis teks ulasan atau survei."))
    recs.append(("Kurangi ketergantungan pada sedikit atraksi dan kota",
                 f"{ko['n80']} dari {len(agg)} atraksi menghasilkan 80% transaksi; porsi tiga teratas {idn(ko['top'][3], 1)}%. Porsi kota: " +
                 ", ".join(f"{d} {idn(v, 1)}%" for d, v in pd_.items()) + ".",
                 "Kembangkan paket gabungan antar-kota dan promosi atraksi bertransaksi rendah agar permintaan lebih tersebar.",
                 "Transaksi adalah jumlah ulasan, bukan jumlah pengunjung; konsentrasi bisa dipengaruhi kebiasaan mengulas dan cakupan data."))
    if not dom.empty and not intl.empty:
        gd = P.indeks_preferensi(dom, intl, "GrupAtraksi").dropna(subset=["Indeks"]).sort_values("Indeks", ascending=False)
        recs.append(("Sesuaikan paket dengan preferensi segmen",
                     f"Wisatawan domestik lebih condong ke <b>{gd.index[0]}</b> (indeks {idn(gd['Indeks'].iloc[0], 0)}), mancanegara lebih condong ke "
                     f"<b>{gd.index[-1]}</b> (domestik hanya {idn(gd['Indeks'].iloc[-1], 0)} dari 100 porsi mancanegara).",
                     "Rancang materi promosi dan paket per segmen sesuai kategori yang lebih diminatinya.",
                     "Indeks preferensi bersifat deskriptif; periksa besar perbedaannya (Cramér's V) sebelum mengambil keputusan besar."))
    if ramai or sepi:
        recs.append(("Atur promosi dan kapasitas menurut musim (pola sebelum pandemi)",
                     f"Bulan dengan indeks ≥ 105: {', '.join(ramai) or '-'}; bulan dengan indeks ≤ 95: {', '.join(sepi) or '-'}.",
                     "Siapkan kapasitas di bulan ramai dan tawarkan insentif di bulan sepi.",
                     "Pola bulanan dihitung dari jumlah ulasan sebelum pandemi; tahun dengan bulan tidak tercatat tidak dianggap nol."))
    recs.append(("Lengkapi pengumpulan data", "Cakupan bulan pada tahun pandemi tidak lengkap sehingga tren bulanan dan musiman pandemi tidak dapat dianalisis.",
                 "Pastikan data tahun berjalan dikumpulkan lengkap per bulan agar pemulihan pariwisata dapat dipantau.", "Tidak ada."))
    for i, (j, dasar, aksi, cat) in enumerate(recs, 1):
        with st.container(border=True):
            st.markdown(f"**{i}. {j}**")
            st.markdown(f"<span class='chip'>Dasar data</span> {dasar}", unsafe_allow_html=True)
            st.markdown(f"<span class='chip ok'>Tindakan</span> {aksi}", unsafe_allow_html=True)
            st.markdown(f"<span class='chip warn'>Kehati-hatian</span> {cat}", unsafe_allow_html=True)

    # ---------------------------------------------------------------- Dari notebook
    with st.expander("Temuan tambahan dari notebook (tidak dihitung ulang di dashboard)"):
        st.markdown(
            "Angka berikut dibaca dari output notebook FP_ADS_revisi_v3 dan dari analisis sebelumnya pada data 2013–2019 setelah cleaning. "
            "Dashboard ini tidak menjalankan ulang model sehingga bila data berubah, angka ini perlu diperbarui manual.\n\n"
            "- Regresi logistik (target rating 4–5): grup **Pantai** OR 0,42 (CI 0,40–0,45) dan **Yogyakarta** OR 0,47 (0,43–0,51) menurunkan peluang rating tinggi; "
            "**Rekreasi & Perkotaan** OR 1,27. **Malang** tidak signifikan (OR 1,18; CI 0,94–1,50).\n"
            "- Tanpa Kuta Beach, efek Pantai tetap ada (OR 0,55). Model tingkat atraksi lebih baik (AUC 0,655) daripada model kategori (0,617).\n"
            "- Random Forest hanya unggul +0,017 AUC pada fitur yang sama; model tetap lemah (pseudo R² 0,035).\n"
            "- Duplikat (7%) dan definisi rating tidak mengubah kesimpulan kecuali Malang. Segmentasi negara tidak stabil (median ARI bootstrap 0,33).\n"
            "- Pasar asal × destinasi (Malang) dihitung langsung dari data pada halaman International Tourist.")

    with st.expander("Keterbatasan"):
        st.markdown(
            "- Ulasan TripAdvisor tidak sama dengan jumlah pengunjung dan tidak memuat harga atau pendapatan; 'transaksi' berarti satu ulasan.\n"
            f"- Hanya {f['Attraction'].nunique()} atraksi; Malang jauh lebih sedikit transaksinya sehingga kesimpulannya rapuh.\n"
            "- Rating cenderung tinggi (efek langit-langit), sehingga selisih antar atraksi kecil.\n"
            "- Hubungan bersifat asosiasi, bukan sebab-akibat; tidak ada teks ulasan untuk menjelaskan penyebab.\n"
            "- Cakupan bulan tidak merata antar tahun; penurunan jumlah transaksi pada tahun tertentu belum tentu penurunan wisata.\n"
            "- Klasifikasi domestik/mancanegara memakai negara asal pada tabel pengguna; negara tidak valid dikeluarkan dari klasifikasi.")


render()
