"""Halaman Overview."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import config as C
from utils import data_processing as P
from utils import map_utils, ui
from utils.data_loader import get_data, panel_data_hilang
from utils.visualization import donut, idn, style


def render():
    data = get_data()
    ui.page_start("Overview", "Gambaran umum pariwisata Bali, Malang, dan Yogyakarta berdasarkan transaksi dan rating TripAdvisor", data)
    if not panel_data_hilang(data):
        return
    f = data.final
    th = P.ringkasan_tahunan(f)
    cmp_ = P.bandingkan_periode(f)
    tab_p = cmp_["tabel"]
    n_pre = int(tab_p["Transaksi_total"].get(C.PERIODE_PRE, 0))
    n_pan = int(tab_p["Transaksi_total"].get(C.PERIODE_PANDEMI, 0))

    # ------------------------------------------------------------------ KPI
    ui.kpi_row([
        ("Total transaksi", idn(len(f)), f"{idn(n_pre)} sebelum pandemi · {idn(n_pan)} selama pandemi"),
        ("Destinasi wisata", str(f["Attraction"].nunique()), f"di {f['Destinasi'].nunique()} kota tujuan"),
        ("Wisatawan (pengguna)", idn(f["UserId"].nunique()), f"{idn(len(f) / f['UserId'].nunique(), 2)} transaksi per pengguna"),
        ("Rata-rata rating", idn(f["Rating"].mean(), 2), f"{idn(f['Tinggi'].mean() * 100, 1)}% memberi rating 4–5"),
        ("Negara asal", str(f.loc[f["Wisatawan"] != "Tidak diketahui", "Country"].nunique()),
         f"{idn((f['Wisatawan'] == 'Domestik').mean() * 100, 1)}% domestik"),
    ], column_ratios=[1.2, 0.75, 1, 1, 1], equal_height=True)
    n_dup = data.info.get("transaksi_id_duplikat", 0)
    if n_dup:
        ui.note(f"Peringatan: ada <b>{idn(n_dup)}</b> TransactionId ganda pada data final. Periksa proses merge agar satu transaksi "
                "tidak terhitung lebih dari sekali.", "warn")

    # ------------------------------------------------------------------ Tren tahunan
    ui.section("Tren tahunan dan cakupan data")
    st.caption("Grafik tahunan memakai semua tahun yang tersedia. Tahun dengan bulan tidak lengkap tetap ditampilkan sebagai data "
               "tahunan yang ada (batang berpola), bukan nol. Total tahun tidak lengkap tidak boleh dibaca sebagai penurunan wisata.")
    a, b = st.columns(2)
    xlab = [f"{y}<br>({int(r.Bulan)}/12 bln)" if not r.Lengkap else str(y) for y, r in th.iterrows()]
    with a:
        fig = go.Figure(go.Bar(
            x=xlab, y=th["Transaksi"], marker=dict(color=[C.WARNA_PERIODE[p] for p in th["Periode"]],
                                                     pattern_shape=["" if l else "/" for l in th["Lengkap"]]),
            text=[idn(v) for v in th["Transaksi"]], textposition="outside", cliponaxis=False,
            customdata=np.c_[th["Cakupan"], th["Bulan_tercatat"], th["Periode"]],
            hovertemplate="<b>%{x}</b><br>%{y:,} transaksi<br>%{customdata[2]}<br>%{customdata[0]}<br>Bulan: %{customdata[1]}<extra></extra>"))
        puncak = th["Transaksi"].idxmax()
        style(fig, f"Transaksi tertinggi pada {puncak} ({idn(th['Transaksi'].max())})", "Jumlah transaksi per tahun · biru = sebelum pandemi, oranye = pandemi", 380)
        fig.update_yaxes(visible=False)
        st.plotly_chart(fig, width="stretch")
    with b:
        fig = go.Figure(go.Scatter(
            x=[str(y) for y in th.index], y=th["Rating"], mode="lines+markers",
            line=dict(color=C.COKLAT_TUA, width=2),
            marker=dict(size=9, color=[C.WARNA_PERIODE[per] for per in th["Periode"]]),
            error_y=dict(type="data", array=th["CI95"], color=C.COKLAT_TUA, thickness=1.2, width=4),
            customdata=np.c_[th["Transaksi"], th["Cakupan"], th["Periode"]],
            hovertemplate="%{x}: %{y:.2f} ± %{error_y.array:.2f}<br>%{customdata[2]}<br>"
                          "%{customdata[0]:,} transaksi · %{customdata[1]}<extra></extra>"))
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=9, color=C.HIJAU_TUA),
                                 name=C.PERIODE_PRE))
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=9, color=C.ORANYE),
                                 name=C.PERIODE_PANDEMI))
        style(fig, "Rata-rata rating per tahun",
              "Garis vertikal = selang kepercayaan 95%",
              380, True)
        fig.update_yaxes(title="Rata-rata rating", visible=True, range=[max(1, th["Rating"].min() - 0.4), 5])
        st.plotly_chart(fig, width="stretch")
    r_min, r_max = th["Rating"].idxmin(), th["Rating"].idxmax()
    ui.note(f"Rating rata-rata tahunan berkisar {idn(th['Rating'].min(), 2)} ({r_min}) sampai {idn(th['Rating'].max(), 2)} ({r_max}). "
            f"Dari {len(th)} tahun, {int(th['Lengkap'].sum())} memiliki cakupan 12 bulan. Penurunan jumlah transaksi pada tahun-tahun akhir "
            "dapat mencerminkan cakupan pengumpulan data, bukan perubahan arus wisatawan, sehingga tren dibaca bersama kolom cakupan.")
    with st.expander("Tabel cakupan data per tahun"):
        st.dataframe(th[["Periode", "Transaksi", "Pengguna", "Rating", "Median", "Rating_4_5_%", "Cakupan", "Bulan_tercatat",
                         "Transaksi_per_bulan_tercatat"]].rename(columns={"Rating_4_5_%": "Rating 4–5 (%)",
                         "Bulan_tercatat": "Bulan tercatat", "Transaksi_per_bulan_tercatat": "Transaksi / bulan tercatat"})
                     .style.format({"Rating": "{:.2f}", "Median": "{:.1f}", "Rating 4–5 (%)": "{:.1f}", "Transaksi / bulan tercatat": "{:.0f}"}),
                     width="stretch")

    # ------------------------------------------------------------------ Perbandingan periode
    ui.section("Sebelum pandemi vs selama pandemi")
    if C.PERIODE_PANDEMI not in tab_p.index:
        st.info(f"Data tidak memuat tahun {C.PANDEMI_MULAI} ke atas, sehingga tidak ada periode pandemi untuk dibandingkan.")
    else:
        pre, pan = tab_p.loc[C.PERIODE_PRE], tab_p.loc[C.PERIODE_PANDEMI]
        c1, c2, c3 = st.columns(3)
        warna_p = [C.WARNA_PERIODE[p] for p in tab_p.index]
        with c1:
            fig = go.Figure(go.Bar(x=tab_p.index, y=tab_p["Transaksi_total"], marker_color=warna_p,
                                   text=[idn(v) for v in tab_p["Transaksi_total"]], textposition="outside", cliponaxis=False))
            style(fig, "Total transaksi", f"{int(pre['Tahun_tersedia'])} tahun vs {int(pan['Tahun_tersedia'])} tahun tersedia", 330)
            fig.update_yaxes(visible=False)
            st.plotly_chart(fig, width="stretch")
        with c2:
            fig = go.Figure(go.Bar(x=tab_p.index, y=tab_p["Transaksi_per_bulan_tercatat"], marker_color=warna_p,
                                   text=[idn(v) for v in tab_p["Transaksi_per_bulan_tercatat"]], textposition="outside", cliponaxis=False))
            style(fig, "Transaksi per bulan tercatat", "Menyetarakan jumlah tahun dan cakupan bulan", 330)
            fig.update_yaxes(visible=False)
            st.plotly_chart(fig, width="stretch")
        with c3:
            fig = go.Figure(go.Bar(x=tab_p.index, y=tab_p["Rating_rata2"], marker_color=warna_p,
                                   error_y=dict(type="data", array=tab_p["CI95"], color=C.COKLAT_TUA),
                                   text=[idn(v, 2) for v in tab_p["Rating_rata2"]], textposition="outside", cliponaxis=False))
            style(fig, "Rata-rata rating", "Garis = selang kepercayaan 95%", 330)
            fig.update_yaxes(range=[max(1, tab_p["Rating_rata2"].min() - 0.8), 5], visible=False)
            st.plotly_chart(fig, width="stretch")
        selisih_bulan = (pan["Transaksi_per_bulan_tercatat"] / pre["Transaksi_per_bulan_tercatat"] - 1) * 100
        teks = (f"Sebelum pandemi tercatat <b>{idn(pre['Transaksi_total'])}</b> transaksi ({int(pre['Tahun_tersedia'])} tahun); selama pandemi "
                f"<b>{idn(pan['Transaksi_total'])}</b> transaksi ({int(pan['Tahun_tersedia'])} tahun, {int(pan['Bulan_tercatat_total'])} bulan tercatat). "
                f"Per bulan tercatat, laju transaksi pandemi {idn(abs(selisih_bulan), 0)}% {'lebih rendah' if selisih_bulan < 0 else 'lebih tinggi'} "
                f"daripada sebelum pandemi. Rata-rata rating {idn(pre['Rating_rata2'], 2)} → {idn(pan['Rating_rata2'], 2)}")
        u = cmp_["uji"]
        if u:
            teks += (f" (selisih {u['selisih']:+.2f}".replace(".", ",") + f"; Mann-Whitney p {'< 0,001' if u['p'] < 0.001 else '= ' + idn(u['p'], 3)}; "
                     f"{'signifikan' if u['p'] < C.ALPHA else 'tidak signifikan'} pada α = 0,05; efek Cliff's δ = {idn(u['efek_cliff'], 2)}). ")
        else:
            teks += ". "
        teks += "Karena cakupan bulan pandemi tidak lengkap, perbandingan ini hanya tahunan dan <b>tidak</b> dipakai untuk pola musiman."
        ui.note(teks, "warn")
        with st.expander("Tabel perbandingan periode"):
            st.dataframe(tab_p.style.format({"Transaksi_per_tahun": "{:.0f}", "Transaksi_per_bulan_tercatat": "{:.0f}", "Rating_rata2": "{:.3f}",
                                             "Rating_median": "{:.1f}", "Rating_4_5_%": "{:.1f}", "CI95": "{:.3f}"}), width="stretch")

    # ------------------------------------------------------------------ Distribusi rating
    ui.section("Distribusi rating pengunjung")
    a, b = st.columns([1.5, 1])
    with a:
        per = st.radio("Periode", ["Semua tahun", C.PERIODE_PRE, C.PERIODE_PANDEMI], horizontal=True, key="ov_rating_per")
        d = f if per == "Semua tahun" else f[f["Periode"] == per]
        if d.empty:
            st.info("Tidak ada data untuk periode ini.")
        else:
            r = d["Rating"].round().astype(int).value_counts(normalize=True).reindex(range(1, 6), fill_value=0) * 100
            fig = go.Figure(go.Bar(x=[str(k) for k in r.index], y=r.values, marker_color=[C.HIJAU_SAGE if k <= 3 else C.HIJAU_TUA for k in r.index],
                                   text=[f"{v:.0f}%" for v in r.values], textposition="outside", cliponaxis=False,
                                   hovertemplate="Rating %{x}: %{y:.1f}%<extra></extra>"))
            style(fig, f"{idn(r.loc[[4, 5]].sum(), 0)}% ulasan memberi rating 4–5", f"% transaksi per nilai rating · n = {idn(len(d))}", 340)
            fig.update_yaxes(visible=False)
            fig.update_xaxes(title="Rating")
            st.plotly_chart(fig, width="stretch")
    with b:
        w = d["Wisatawan"].value_counts()
        if d.empty:
            st.info("Tidak ada data untuk donat asal wisatawan pada periode ini.")
        else:
            st.plotly_chart(donut(w.index, w.values,
                                  [{"Domestik": C.HIJAU_SEDANG, "Mancanegara": C.HIJAU_TUA}.get(x, C.HIJAU_SAGE) for x in w.index],
                                  "Asal wisatawan", "Domestik vs mancanegara", 340), width="stretch")
    ui.note(f"Distribusi rating condong ke nilai tinggi: median {idn(f['Rating'].median(), 0)}, rata-rata {idn(f['Rating'].mean(), 2)}. "
            "Rating yang terkumpul di nilai tinggi membuat perbedaan antar atraksi kecil dan perlu dibaca bersama jumlah transaksi.")

    # ------------------------------------------------------------------ Peta
    ui.section("Peta persebaran destinasi wisata")
    map_utils.render_peta(data)

    # ------------------------------------------------------------------ Raw vs cleaned
    ui.section("Kualitas data: raw vs cleaned")
    if data.raw is None:
        st.info(f"`{C.FILE_RAW}` belum ada di folder data, jadi perbandingan sebelum dan sesudah cleaning tidak dapat ditampilkan.")
    else:
        bd = P.bandingkan_raw_final(data.raw, f)
        c1, c2 = st.columns([1.2, 1])
        with c1:
            st.dataframe(bd["ringkas"].style.format("{:,.2f}", na_rep="-").format("{:,.0f}", subset=pd.IndexSlice[
                [i for i in bd["ringkas"].index if "rating" not in i.lower()], :]), width="stretch")
        with c2:
            if "alasan" in bd:
                st.markdown("**Alasan baris tidak ada di data final**")
                st.dataframe(bd["alasan"], width="stretch")
                if bd["baru_di_final"]:
                    st.warning(f"{idn(bd['baru_di_final'])} baris pada data final tidak ditemukan di raw (berdasarkan TransactionId).")
            else:
                st.caption("TransactionId tidak ada di salah satu file, sehingga alasan baris dibuang tidak dapat dihitung.")
        yr = bd["tahun"]
        fig = go.Figure([go.Bar(name="Raw", x=yr.index.astype(str), y=yr["Raw"], marker_color=C.HIJAU_SAGE),
                         go.Bar(name="Cleaned", x=yr.index.astype(str), y=yr["Cleaned"], marker_color=C.HIJAU_TUA)])
        fig.update_layout(barmode="group")
        style(fig, "Jumlah baris per tahun sebelum dan sesudah cleaning", None, 320, True)
        st.plotly_chart(fig, width="stretch")
        if "atraksi" in bd:
            at = bd["atraksi"]
            ui.note(f"Cleaning membuang {idn(len(data.raw) - len(f))} baris ({idn((1 - len(f) / len(data.raw)) * 100, 1)}%). "
                    f"Pengurangan terbesar secara proporsional ada pada <b>{at.index[0]}</b> ({idn(at.iloc[0]['Dibuang_%'], 1)}% barisnya). "
                    "Duplikat tidak dibuang hanya karena kemiripan nilai: definisinya mengikuti notebook (pengguna, atraksi, tahun, bulan, moda, rating sama; "
                    "TransactionId berbeda).")
            with st.expander("Dampak cleaning per atraksi"):
                st.dataframe(at.style.format({"Dibuang_%": "{:.1f}", "Rating_raw": "{:.3f}", "Rating_cleaned": "{:.3f}"}, na_rep="-"), width="stretch")
        if "negara_raw" in bd:
            nr = bd["negara_raw"]
            st.caption(f"Nama negara pada raw: {idn(nr['tidak_valid'])} baris bernilai tidak valid ('Asia', 'Europe', '-') dan "
                       f"{idn(nr['beda_huruf_spasi'])} baris dengan penulisan huruf/spasi berbeda (mis. NIGERIA).")


render()

