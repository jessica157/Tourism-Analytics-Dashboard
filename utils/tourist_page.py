"""Isi halaman Local Tourist dan International Tourist (struktur sama, filter wisatawan berbeda)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import config as C
from . import data_processing as P
from . import ui
from .data_loader import get_data, panel_data_hilang
from .visualization import bar_h, donut, idn, peringkat_tabel_format, style


def render(jenis: str) -> None:
    """jenis: 'Domestik' atau 'Mancanegara'."""
    data = get_data()
    dom = jenis == "Domestik"
    ui.page_start("Local Tourist" if dom else "International Tourist",
                  "Wisatawan domestik (asal Indonesia)" if dom else "Wisatawan mancanegara (asal luar Indonesia)", data)
    if not panel_data_hilang(data):
        return
    semua = data.final
    seg_all = semua[semua["Wisatawan"] == jenis]
    lawan = semua[semua["Wisatawan"] == ("Mancanegara" if dom else "Domestik")]
    n_tak = int((semua["Wisatawan"] == "Tidak diketahui").sum())
    warna = C.WARNA_WISATAWAN[jenis]

    c1, c2 = st.columns([1.2, 2])
    periode = c1.radio("Periode analisis", C.OPSI_PERIODE, key=f"per_{jenis}",
                       help="Analisis bulanan selalu memakai tahun sebelum pandemi, apa pun pilihan ini.")
    df = P.filter_periode(seg_all, periode)
    if not dom:
        negara = c2.multiselect("Filter negara asal (opsional)", sorted(df["Country"].dropna().unique()),
                                key="neg_intl", placeholder="Semua negara asal")
        if negara:
            df = df[df["Country"].isin(negara)]
    if df.empty:
        st.warning("Tidak ada transaksi untuk kombinasi filter ini.")
        return
    if periode == C.OPSI_PERIODE[1]:
        ui.note("Pilihan <b>seluruh tahun</b> menyertakan tahun pandemi yang cakupan bulannya tidak lengkap dan jumlah "
                "transaksinya kecil. Total antar tahun tidak setara; gunakan sebagai gambaran, bukan perbandingan tren.", "warn")
    if n_tak:
        st.caption(f"{idn(n_tak)} transaksi dengan negara asal tidak diketahui/tidak valid tidak masuk klasifikasi domestik "
                   "maupun mancanegara.")

    # ---------------- KPI
    items = [("Transaksi", idn(len(df)), f"{len(df) / len(seg_all) * 100:.0f}% dari semua transaksi segmen ini".replace(".", ",")),
             ("Rata-rata rating", idn(df["Rating"].mean(), 2), f"median {idn(df['Rating'].median(), 1)}"),
             ("Rating 4–5", idn(df["Tinggi"].mean() * 100, 1) + "%", f"rating 1–2: {idn(df['Rendah'].mean() * 100, 1)}%"),
             ("Atraksi dikunjungi", str(df["Attraction"].nunique()), f"dari {semua['Attraction'].nunique()} atraksi"),
             ("Pengguna", idn(df["UserId"].nunique()), f"{df['Country'].nunique()} negara asal")]
    kpi_ratios = [1.3, 1, 1, 1, 1] if jenis in {"Domestik", "Mancanegara"} else None
    ui.kpi_row(items, column_ratios=kpi_ratios)
    st.write("")

    agg = P.agregat_atraksi(df)
    tabs = st.tabs(["🏝️ Destinasi", "🧭 Atraksi & moda", "📅 Tren bulanan", "💡 Preferensi"] + ([] if dom else ["🌍 Negara asal"]))

    # ===================== DESTINASI
    with tabs[0]:
        a, b = st.columns(2)
        with a:
            top = agg.head(10)
            fig = bar_h(top.index, top["Transaksi"], [idn(v) for v in top["Transaksi"]], warna, tinggi=380,
                        judul="10 destinasi paling populer", sub="Menurut jumlah transaksi",
                        hover=[f"Rating {idn(r, 2)}" for r in top["Rating"]])
            st.plotly_chart(fig, width="stretch")
        with b:
            min_n = st.slider("Minimal transaksi agar rating dianggap andal", 1, 300, 30, key=f"min_{jenis}",
                              help="Atraksi bertransaksi sedikit memiliki rata-rata rating yang tidak stabil.")
            ok = agg[agg["Transaksi"] >= min_n].sort_values("Rating", ascending=False).head(10)
            if ok.empty:
                st.info("Tidak ada atraksi yang memenuhi batas minimal transaksi.")
            else:
                fig = bar_h(ok.index, ok["Rating"], [f"{idn(r, 2)} (n={idn(n)})" for r, n in zip(ok["Rating"], ok["Transaksi"])],
                            C.HIJAU_SEDANG, tinggi=380, judul="10 destinasi dengan rating tertinggi",
                            sub=f"Minimal {min_n} transaksi", rentang=[max(0, ok["Rating"].min() - 0.8), 5.6])
                st.plotly_chart(fig, width="stretch")
        p, r = agg.iloc[0], agg[agg["Transaksi"] >= min_n].sort_values("Rating", ascending=False)
        teks = f"Destinasi paling populer di segmen ini adalah <b>{agg.index[0]}</b> ({idn(p['Transaksi'])} transaksi, {idn(p['Porsi_%'], 1)}%)."
        if len(r):
            teks += (f" Rating tertinggi (min. {min_n} transaksi): <b>{r.index[0]}</b> ({idn(r.iloc[0]['Rating'], 2)}, n = {idn(r.iloc[0]['Transaksi'])})."
                     + (" Populer dan berating tertinggi adalah atraksi yang sama." if r.index[0] == agg.index[0]
                        else " Atraksi paling populer tidak sama dengan yang berating tertinggi."))
        ui.note(teks)
        ds = P.ringkas_kategori(df, "Destinasi")
        st.dataframe(ds.rename(columns={"Pct_4_5": "Rating 4–5 (%)", "Porsi_%": "Porsi (%)"}).style.format(
            {"Rating": "{:.2f}", "Rating 4–5 (%)": "{:.1f}", "Porsi (%)": "{:.1f}"}), width="stretch")
        with st.expander("Tabel semua atraksi"):
            st.dataframe(agg.drop(columns=["Alamat", "Pengguna"]), width="stretch", column_config=peringkat_tabel_format(agg))

    # ===================== ATRAKSI & MODA
    with tabs[1]:
        a, b = st.columns(2)
        with a:
            nivel = st.radio("Tingkat jenis atraksi", ["Jenis atraksi (17 jenis)", "Grup atraksi (4 grup)"], horizontal=True,
                             key=f"niv_{jenis}")
            kol = "AttractionType" if nivel.startswith("Jenis") else "GrupAtraksi"
            v = df[kol].value_counts(normalize=True).mul(100)
            fig = bar_h(v.index, v.values, [f"{idn(x, 1)}%" for x in v.values], warna, tinggi=max(260, 28 * len(v) + 80),
                        judul=f"'{v.index[0]}' paling banyak dikunjungi ({idn(v.iloc[0], 0)}%)", sub="% transaksi")
            st.plotly_chart(fig, width="stretch")
        with b:
            m = df[df["VisitMode"].isin(C.MODE_URUT)]["VisitMode"].value_counts()
            fig = donut(m.index, m.values, judul=f"Moda perjalanan: '{m.index[0]}' terbanyak", sub="Jumlah transaksi", tinggi=340)
            st.plotly_chart(fig, width="stretch")
        ct = pd.crosstab(df["VisitMode"], df["GrupAtraksi"], normalize="index") * 100
        ct = ct.reindex([m for m in C.MODE_URUT if m in ct.index])
        fig = go.Figure()
        for g in ct.columns:
            fig.add_trace(go.Bar(name=g, y=ct.index, x=ct[g], orientation="h", text=[f"{x:.0f}%" for x in ct[g]],
                                 hovertemplate="%{y} · " + g + ": %{x:.1f}%<extra></extra>"))
        fig.update_layout(barmode="stack")
        style(fig, "Grup atraksi menurut moda perjalanan", "% transaksi di setiap moda", 320, True)
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, width="stretch")
        ui.note(f"Moda terbanyak: <b>{m.index[0]}</b> ({idn(m.iloc[0] / m.sum() * 100, 0)}%). "
                f"Grup atraksi terbesar: <b>{df['GrupAtraksi'].value_counts().index[0]}</b> "
                f"({idn(df['GrupAtraksi'].value_counts(normalize=True).iloc[0] * 100, 0)}%).")

    # ===================== TREN BULANAN
    with tabs[2]:
        pre = seg_all[seg_all["VisitYear"] < C.PANDEMI_MULAI]
        if not dom and st.session_state.get("neg_intl"):
            pre = pre[pre["Country"].isin(st.session_state["neg_intl"])]
        st.caption(f"Hanya tahun sebelum pandemi ({pre['VisitYear'].min()}–{pre['VisitYear'].max()}) yang dipakai. "
                   "Bulan tanpa transaksi dianggap tidak tercatat, bukan nol.")
        if pre.empty:
            st.info("Tidak ada data sebelum pandemi untuk filter ini.")
        else:
            pb = P.pola_bulanan(pre)
            tampil = st.radio("Ukuran", ["Rata-rata transaksi per bulan", "Indeks musiman (100 = rata-rata)"], horizontal=True,
                              key=f"mb_{jenis}")
            y = pb["rata"] if tampil.startswith("Rata") else pb["indeks"]
            tinggi_b = pb["indeks"] >= 105
            fig = go.Figure(go.Bar(x=C.BULAN, y=y.values, marker_color=[warna if t else C.HIJAU_SAGE for t in tinggi_b],
                                   text=[idn(v, 0) for v in y.values], textposition="outside",
                                   customdata=np.c_[pb["tahun_data"].values, pb["indeks"].values],
                                   hovertemplate="%{x}: %{y:.1f}<br>Indeks %{customdata[1]:.0f} · dari %{customdata[0]} tahun<extra></extra>"))
            if not tampil.startswith("Rata"):
                fig.add_hline(y=100, line_dash="dash", line_color=C.COKLAT_TUA)
            ramai = ", ".join(C.BULAN[m - 1] for m in pb["indeks"].index[tinggi_b]) or "tidak ada bulan yang jelas menonjol"
            style(fig, f"Bulan ramai (indeks ≥ 105): {ramai}", "Warna = bulan dengan indeks ≥ 105", 340)
            fig.update_yaxes(visible=False)
            st.plotly_chart(fig, width="stretch")
            ym = pb["matriks"]
            hm = go.Figure(go.Heatmap(z=ym.values, x=C.BULAN, y=[str(i) for i in ym.index], colorscale=C.SKALA_SEQ,
                                      hoverongaps=False, colorbar=dict(title="Transaksi"),
                                      hovertemplate="%{y} %{x}: %{z:,} transaksi<extra></extra>"))
            style(hm, "Transaksi per tahun dan bulan", "Sel kosong = tidak ada transaksi tercatat (bukan nol)", 330)
            hm.update_yaxes(autorange="reversed")
            st.plotly_chart(hm, width="stretch")
            spread = pb["indeks"].max() - pb["indeks"].min()
            ui.note("Pola musiman " + ("<b>cukup terlihat</b>" if spread >= 30 else "<b>lemah</b> (selisih indeks bulan tertinggi dan terendah "
                    f"{idn(spread, 0)} poin)") + f". Bulan teramai: <b>{C.BULAN[int(pb['rata'].idxmax()) - 1]}</b>, "
                    f"terendah: <b>{C.BULAN[int(pb['rata'].idxmin()) - 1]}</b>. Rating rata-rata per bulan berkisar "
                    f"{idn(pb['rating'].min(), 2)}–{idn(pb['rating'].max(), 2)}.")

    # ===================== PREFERENSI
    with tabs[3]:
        nama_lawan = "mancanegara" if dom else "domestik"
        st.markdown(f"Indeks preferensi membandingkan porsi kategori pada wisatawan **{jenis.lower()}** dengan wisatawan **{nama_lawan}**. "
                    "Indeks 100 = sama; di atas 100 = lebih diminati segmen ini.")
        kat = st.selectbox("Kategori", ["Destinasi", "GrupAtraksi", "VisitMode", "AttractionType"],
                           format_func={"Destinasi": "Destinasi (kota)", "GrupAtraksi": "Grup atraksi", "VisitMode": "Moda perjalanan",
                                        "AttractionType": "Jenis atraksi"}.get, key=f"kat_{jenis}")
        lw = P.filter_periode(lawan, periode)
        ip = P.indeks_preferensi(df, lw, kat).dropna(subset=["Indeks"])
        ip = ip[ip["Porsi_A_%"] >= 0.5].sort_values("Indeks", ascending=True)
        fig = go.Figure(go.Bar(y=ip.index, x=ip["Indeks"], orientation="h",
                               marker_color=[warna if v >= 100 else C.HIJAU_SAGE for v in ip["Indeks"]],
                               text=[f"{idn(v, 0)}" for v in ip["Indeks"]], textposition="outside", cliponaxis=False,
                               customdata=np.c_[ip["Porsi_A_%"], ip["Porsi_B_%"]],
                               hovertemplate="%{y}<br>Indeks %{x:.0f}<br>Segmen ini %{customdata[0]:.1f}% vs pembanding %{customdata[1]:.1f}%<extra></extra>"))
        fig.add_vline(x=100, line_dash="dash", line_color=C.COKLAT_TUA)
        style(fig, f"Kategori yang lebih diminati wisatawan {jenis.lower()}", "Indeks preferensi (100 = sama dengan pembanding)",
              max(280, 28 * len(ip) + 100))
        fig.update_xaxes(visible=False)
        st.plotly_chart(fig, width="stretch")
        if len(ip):
            ui.note(f"Paling condong ke segmen ini: <b>{ip.index[-1]}</b> (indeks {idn(ip['Indeks'].iloc[-1], 0)}). "
                    f"Paling kurang diminati: <b>{ip.index[0]}</b> (indeks {idn(ip['Indeks'].iloc[0], 0)}). "
                    "Kategori dengan porsi < 0,5% pada segmen ini disembunyikan.")
        st.dataframe(P.indeks_preferensi(df, lw, kat).rename(columns={"Porsi_A_%": "Segmen ini (%)", "Porsi_B_%": "Pembanding (%)"})
                     .style.format("{:.1f}"), width="stretch")

    # ===================== NEGARA ASAL (mancanegara)
    if not dom:
        with tabs[4]:
            neg = df.groupby("Country").agg(Transaksi=("Rating", "size"), Rating=("Rating", "mean"), Pct_4_5=("Tinggi", "mean"),
                                            Pct_1_2=("Rendah", "mean")).sort_values("Transaksi", ascending=False)
            neg["Pct_4_5"] *= 100
            neg["Pct_1_2"] *= 100
            neg["Porsi_%"] = neg["Transaksi"] / neg["Transaksi"].sum() * 100
            a, b = st.columns([1, 1.5])
            with a:
                topn = neg.head(15)
                fig = bar_h(topn.index, topn["Transaksi"], [f"{idn(n)} ({idn(p, 1)}%)" for n, p in zip(topn["Transaksi"], topn["Porsi_%"])],
                            C.HIJAU_TUA, tinggi=470, judul="15 negara asal terbanyak", sub="Jumlah transaksi",
                            hover=[f"Rating {idn(r, 2)}" for r in topn["Rating"]])
                st.plotly_chart(fig, width="stretch")
            with b:
                ukur = st.radio("Warna peta", ["Jumlah transaksi", "Rata-rata rating"], horizontal=True, key="ukur_neg")
                min_neg = st.slider("Minimal transaksi per negara (untuk rating)", 1, 200, 30, key="min_neg") if ukur.startswith("Rata") else 1
                t = neg[neg["Transaksi"] >= min_neg].reset_index()
                if ukur.startswith("Jumlah"):
                    z, sk, cb = np.log10(t["Transaksi"]), C.SKALA_SEQ, dict(title="Transaksi", tickvals=[0, 1, 2, 3, 4], ticktext=["1", "10", "100", "1.000", "10.000"])
                    zmid = None
                else:
                    z, sk, zmid = t["Rating"] - df["Rating"].mean(), C.SKALA_DIV, 0
                    cb = dict(title="Selisih rating")
                fig = go.Figure(go.Choropleth(locations=t["Country"], locationmode="country names", z=z, colorscale=sk, zmid=zmid,
                                              colorbar=cb, marker_line_color="white", marker_line_width=.3,
                                              customdata=np.c_[t["Transaksi"], t["Rating"], t["Pct_4_5"]],
                                              hovertemplate="<b>%{location}</b><br>Transaksi %{customdata[0]:,}<br>Rating %{customdata[1]:.2f}"
                                                            "<br>4–5: %{customdata[2]:.1f}%<extra></extra>"))
                fig.update_geos(showframe=False, showcoastlines=False, showcountries=True, countrycolor="#DCCBAF", landcolor="#F8EEDC",
                                projection_type="natural earth", lataxis_range=[-58, 85])
                fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=470, paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, width="stretch")
            ui.note(f"Negara asal terbesar: <b>{neg.index[0]}</b> ({idn(neg.iloc[0]['Porsi_%'], 1)}% transaksi mancanegara); "
                    f"tiga teratas menyumbang {idn(neg['Porsi_%'].head(3).sum(), 1)}%. Nama negara yang tidak dikenali peta tidak berwarna.")

            st.markdown("#### Perbandingan preferensi menurut negara asal")
            pil = st.multiselect("Pilih negara (maks. 8)", list(neg[neg["Transaksi"] >= 100].index), default=list(neg.head(5).index),
                                 max_selections=8, key="neg_bandingkan")
            dimensi = st.radio("Dimensi", ["Destinasi", "GrupAtraksi", "VisitMode"], horizontal=True, key="dim_bandingkan",
                               format_func={"Destinasi": "Destinasi (kota)", "GrupAtraksi": "Grup atraksi", "VisitMode": "Moda"}.get)
            if len(pil) >= 2:
                sub = df[df["Country"].isin(pil)]
                ct = pd.crosstab(sub["Country"], sub[dimensi], normalize="index") * 100
                ct = ct.reindex(pil)
                fig = go.Figure()
                for kcol in ct.columns:
                    fig.add_trace(go.Bar(name=kcol, x=ct.index, y=ct[kcol], text=[f"{v:.0f}%" for v in ct[kcol]],
                                         hovertemplate="%{x} · " + str(kcol) + ": %{y:.1f}%<extra></extra>"))
                fig.update_layout(barmode="group")
                style(fig, f"Komposisi {dimensi} menurut negara asal", "% transaksi tiap negara", 380, True)
                st.plotly_chart(fig, width="stretch")
                from scipy import stats as sps
                tab = pd.crosstab(sub["Country"], sub[dimensi])
                if tab.shape[0] > 1 and tab.shape[1] > 1:
                    chi2, p, dof, _ = sps.chi2_contingency(tab)
                    v = float(np.sqrt(chi2 / (tab.values.sum() * min(tab.shape[0] - 1, tab.shape[1] - 1))))
                    ui.note(f"Uji Chi-Square komposisi {dimensi} antar negara terpilih: χ² = {idn(chi2, 1)}, db = {dof}, "
                            f"p {'< 0,001' if p < 0.001 else '= ' + idn(p, 3)}; Cramér's V = {idn(v, 3)}. "
                            + ("Komposisi berbeda nyata antar negara." if p < C.ALPHA else "Tidak ada bukti perbedaan komposisi."))
            else:
                st.info("Pilih minimal dua negara.")

            st.markdown("#### Pasar asal × destinasi: siapa yang mengulas Malang dan Yogyakarta?")
            min_t = st.slider("Minimal transaksi per negara", 100, 1000, 300, step=50, key="min_pasar")
            tab = pd.crosstab(df["Country"], df["Destinasi"])
            tab["Total"] = tab.sum(axis=1)
            tab = tab[tab["Total"] >= min_t]
            if tab.empty or "Malang" not in tab:
                st.info("Tidak ada negara yang memenuhi batas minimal transaksi.")
            else:
                lo, hi = P.wilson(tab["Malang"], tab["Total"])
                out = pd.DataFrame({"Transaksi": tab["Total"], "% Malang": tab["Malang"] / tab["Total"] * 100, "CI bawah": lo,
                                    "CI atas": hi, "% Yogyakarta": tab.get("Yogyakarta", 0) / tab["Total"] * 100,
                                    "% Rating 4–5": df.groupby("Country")["Tinggi"].mean().reindex(tab.index) * 100})
                out = out.sort_values("% Malang", ascending=False)
                tp = out.head(12).iloc[::-1]
                fig = go.Figure(go.Scatter(x=tp["% Malang"], y=tp.index, mode="markers", marker=dict(color=C.HIJAU_SEDANG, size=10),
                                           error_x=dict(type="data", symmetric=False, array=tp["CI atas"] - tp["% Malang"],
                                                        arrayminus=tp["% Malang"] - tp["CI bawah"], color=C.HIJAU_SEDANG),
                                           customdata=np.c_[tp["Transaksi"], tp["CI bawah"], tp["CI atas"]],
                                           hovertemplate="%{y}<br>%{x:.1f}% (CI %{customdata[1]:.1f}–%{customdata[2]:.1f})<br>%{customdata[0]:,} transaksi<extra></extra>"))
                style(fig, "% transaksi ke Malang menurut negara asal", "Selang kepercayaan Wilson 95%", 420)
                fig.update_xaxes(title="% transaksi ke Malang")
                st.plotly_chart(fig, width="stretch")
                st.dataframe(out.style.format("{:.1f}"), width="stretch")
                st.caption("Jumlah transaksi Malang per negara sangat kecil; selang kepercayaan yang lebar berarti angka ini hanya indikasi.")
