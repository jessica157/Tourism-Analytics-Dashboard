"""Halaman Tourism Analysis: apakah destinasi yang paling banyak dikunjungi juga yang berating tertinggi?"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import config as C
from utils import data_processing as P
from utils import statistical_analysis as S
from utils import ui
from utils.data_loader import get_data, panel_data_hilang
from utils.visualization import idn, peringkat_tabel_format, style

WARNA_SEG = {"Star Attractions": C.HIJAU_TUA, "Hidden Gems": C.HIJAU_SEDANG, "Popular but Underperforming": C.ORANYE, "Low Priority": C.HIJAU_SAGE}


def render():
    data = get_data()
    ui.page_start("Tourism Analysis", "Apakah destinasi yang paling banyak dikunjungi juga destinasi yang memiliki rating tertinggi?", data)
    if not panel_data_hilang(data):
        return
    f = data.final
    c1, c2 = st.columns([1.3, 1])
    per = c1.radio("Periode analisis", C.OPSI_PERIODE, key="ta_per",
                   help="Default memakai tahun sebelum pandemi karena cakupan bulan dan jumlah transaksi pandemi tidak setara.")
    df = P.filter_periode(f, per)
    min_rating = c2.number_input("Batas 'bukti terbatas' (transaksi per atraksi)", 10, 1000, 100, step=10,
                                 help="Atraksi di bawah batas ini tetap dianalisis tetapi diberi penanda karena rata-rata ratingnya kurang stabil.")
    agg = P.agregat_atraksi(df)
    if len(agg) < 4:
        st.warning("Jumlah atraksi terlalu sedikit untuk analisis ini.")
        return
    ui.note(f"Unit analisis: <b>{len(agg)} atraksi</b> (disebut destinasi), {idn(len(df))} transaksi, tahun {df['VisitYear'].min()}–{df['VisitYear'].max()}. "
            f"Tingkat signifikansi α = {idn(C.ALPHA, 2)}. Semua hasil adalah asosiasi antar atraksi, bukan sebab-akibat.")

    t1, t2, t3, t4 = st.tabs(["1 · Popularitas vs kepuasan", "2 · Segmentasi atraksi", "3 · Moda × jenis atraksi", "4 · Konsentrasi popularitas"])

    # ===================================================== 1
    with t1:
        res = S.popularitas_vs_kepuasan(agg)
        ui.kpi_row([("Spearman ρ (n vs rata-rata rating)", idn(res["rata"]["rho"], 2), f"p = {S.fmt_p(res['rata']['p'])}"),
                    ("Spearman ρ (n vs median rating)", idn(res["median"]["rho"], 2), f"p = {S.fmt_p(res['median']['p'])}"),
                    ("Kendall τ (uji ketahanan)", idn(res["tau"]["tau"], 2), f"p = {S.fmt_p(res['tau']['p'])}"),
                    ("Atraksi dianalisis", str(res["n"]), "unit korelasi")])
        st.write("")
        a, b = st.columns([1.5, 1])
        with a:
            fig = go.Figure()
            for d, g in agg.groupby("Destinasi"):
                fig.add_trace(go.Scatter(x=g["Transaksi"], y=g["Rating"], mode="markers", name=d,
                                         marker=dict(size=np.where(g["Transaksi"] < min_rating, 9, 13), color=C.WARNA_DESTINASI.get(d, C.HIJAU_SAGE),
                                                     symbol=np.where(g["Transaksi"] < min_rating, "diamond-open", "circle"), line=dict(color="white", width=1)),
                                         customdata=np.c_[g.index, g["Median"], g["Pct_4_5"]],
                                         hovertemplate="<b>%{customdata[0]}</b><br>Transaksi %{x:,}<br>Rata-rata %{y:.2f} · median %{customdata[1]:.1f}"
                                                       "<br>Rating 4–5: %{customdata[2]:.1f}%<extra></extra>"))
            xs = np.linspace(np.log10(agg["Transaksi"].min()), np.log10(agg["Transaksi"].max()), 50)
            fig.add_trace(go.Scatter(x=10 ** xs, y=res["tren"]["a"] + res["tren"]["b"] * xs, mode="lines", name="Tren (OLS pada log n)",
                                     line=dict(color=C.COKLAT_TUA, dash="dash", width=1.5), hoverinfo="skip"))
            for r_ in pd.concat([agg.nlargest(3, "Transaksi"), agg.nlargest(2, "Rating"), agg.nsmallest(2, "Rating")]).drop_duplicates().itertuples():
                fig.add_annotation(x=np.log10(r_.Transaksi), y=r_.Rating, text=r_.Index, showarrow=False, xanchor="left", xshift=8, yshift=6,
                                   font=dict(size=10, color=C.COKLAT_TUA))
            style(fig, "Popularitas vs kepuasan setiap atraksi", "Setiap titik = 1 atraksi · belah ketupat = transaksi di bawah batas bukti terbatas", 480, True)
            fig.update_xaxes(type="log", title="Jumlah transaksi (skala log)")
            fig.update_yaxes(title="Rata-rata rating", visible=True)
            st.plotly_chart(fig, width="stretch")
        with b:
            st.markdown("**Statistik per atraksi**")
            st.dataframe(agg[["Destinasi", "Transaksi", "Rating", "Median", "Pct_4_5"]], width="stretch", height=430,
                         column_config=peringkat_tabel_format(agg))
        ui.note(res["teks"])
        pop = agg.index[0]
        top_r = agg[agg["Transaksi"] >= min_rating].sort_values("Rating", ascending=False)
        if len(top_r):
            ui.note(f"Atraksi paling populer: <b>{pop}</b> (peringkat rating {int((agg['Rating'] > agg.loc[pop, 'Rating']).sum()) + 1} dari {len(agg)}). "
                    f"Rating tertinggi di antara atraksi dengan ≥ {min_rating} transaksi: <b>{top_r.index[0]}</b> ({idn(top_r.iloc[0]['Rating'], 2)}, "
                    f"peringkat popularitas {list(agg.index).index(top_r.index[0]) + 1}).", "pink")
        with st.expander("Metode"):
            st.markdown("Korelasi **Spearman** dipilih karena hubungan tidak harus linear dan jumlah transaksi sangat miring (skala log). "
                        "Selang kepercayaan ρ memakai aproksimasi Fisher-z (SE = 1,06/√(n−3)). Kendall τ dihitung sebagai uji ketahanan. "
                        "Garis tren adalah regresi OLS rating terhadap log10(transaksi), hanya sebagai panduan visual.")
            if "ci" in res["rata"]:
                st.write(f"Selang kepercayaan 95% ρ: {idn(res['rata']['ci'][0], 2)} sampai {idn(res['rata']['ci'][1], 2)}")

    # ===================================================== 2
    with t2:
        seg = S.segmentasi_atraksi(agg, min_rating)
        t = seg["tabel"]
        st.markdown(f"<div style='margin:0 0 2px 0'><b>Batas klasifikasi (metodologi):</b> popularitas tinggi bila jumlah transaksi ≥ median antar atraksi (<b>{idn(seg['med_n'], 0)}</b>); "
                    f"kepuasan tinggi bila rata-rata rating ≥ median antar atraksi (<b>{idn(seg['med_r'], 2)}</b>). "
                    f"<span style='color:#6D604F'>Garis putus = median jumlah transaksi dan median rating.</span></div>", unsafe_allow_html=True)
        fig = go.Figure()
        for k in S.KATEGORI:
            g = t[t["Segmen"] == k]
            fig.add_trace(go.Scatter(x=g["Transaksi"], y=g["Rating"], mode="markers+text", name=f"{k} ({len(g)})",
                                     text=g.index,
                                     textposition="top center", textfont=dict(size=7, color=C.COKLAT_TUA),
                                     marker=dict(size=11, color=WARNA_SEG[k], line=dict(color="white", width=1)),
                                     customdata=g.index,
                                     hovertemplate="<b>%{customdata}</b><br>Transaksi %{x:,}<br>Rating %{y:.2f}<extra></extra>"))
        fig.add_vline(x=seg["med_n"], line_dash="dash", line_color=C.COKLAT_TUA)
        fig.add_hline(y=seg["med_r"], line_dash="dash", line_color=C.COKLAT_TUA)
        style(fig, "Peta kuadran atraksi", None, 460, True)
        fig.update_layout(autosize=True, margin=dict(l=52, r=28, b=96, t=58),
                           legend=dict(orientation="h", y=-0.20, yanchor="top", x=0.5, xanchor="center",
                                      bgcolor="rgba(0,0,0,0)", font=dict(size=9)))
        fig.update_xaxes(type="log", title="Jumlah transaksi (skala log)", fixedrange=True,
                         title_standoff=24)
        rating_min = float(t["Rating"].min())
        rating_max = float(t["Rating"].max())
        rating_pad = max(0.05, (rating_max - rating_min) * 0.08)
        fig.update_yaxes(title="Rata-rata rating", visible=True, fixedrange=True,
                         range=[max(0, rating_min - rating_pad), min(5, rating_max + rating_pad)], rangemode="normal")
        st.plotly_chart(fig, width="stretch", config={"responsive": True, "displayModeBar": False})
        cols = st.columns(4)
        arti = {"Star Attractions": "populer dan berating tinggi: pertahankan", "Hidden Gems": "berating tinggi, belum banyak dikunjungi: promosikan",
                "Popular but Underperforming": "ramai tetapi berating rendah: prioritas perbaikan", "Low Priority": "kurang ramai dan berating rendah: pantau"}
        for col, k in zip(cols, S.KATEGORI):
            g = t[t["Segmen"] == k].sort_values("Transaksi", ascending=False)
            with col:
                ui.card(k, str(len(g)), arti[k])
                st.caption(", ".join(f"{n}{'*' if r else ''}" for n, r in zip(g.index, g["Bukti_terbatas"])) or "tidak ada")
        st.caption("* = transaksi di bawah batas bukti terbatas; rata-rata rating atraksi tersebut kurang stabil.")
        st.dataframe(t[["Destinasi", "Tipe", "Transaksi", "Rating", "Segmen", "Bukti_terbatas", "Segmen_alt"]].sort_values(["Segmen", "Transaksi"], ascending=[True, False])
                     .rename(columns={"Segmen_alt": "Segmen (batas rating = rata-rata tertimbang)"}), width="stretch",
                     column_config={"Rating": st.column_config.NumberColumn(format="%.2f")})
        n_ubah = int(t["Berubah_alt"].sum())
        ui.note(f"<b>Uji kepekaan batas:</b> bila batas rating diganti rata-rata tertimbang seluruh transaksi ({idn(seg['rata_w'], 2)}), "
                f"{n_ubah} dari {len(t)} atraksi berpindah segmen" + (": " + ", ".join(t.index[t["Berubah_alt"]]) + "." if n_ubah else ". Klasifikasi stabil."))

    # ===================================================== 3
    with t3:
        pilih = st.radio("Granularitas jenis atraksi", ["Jenis atraksi (AttractionType)", "Grup atraksi (4 grup)"], horizontal=True, key="ta_gran")
        kol = "AttractionType" if pilih.startswith("Jenis") else "GrupAtraksi"
        ch = S.chi_square_asosiasi(df, "VisitMode", kol)
        if not ch["ok"]:
            st.warning(ch["teks"])
        else:
            ui.kpi_row([("χ²", idn(ch["chi2"], 1), f"db = {ch['dof']}"), ("p-value", S.fmt_p(ch["p"]), "signifikan" if ch["p"] < C.ALPHA else "tidak signifikan"),
                        ("Cramér's V", idn(ch["v"], 3), f"terkoreksi {idn(ch['v_kor'], 3)} · {ch['kekuatan']}"),
                        ("Sel frekuensi harapan < 5", idn(ch["pct_harapan_kecil"], 0) + "%", f"minimum {idn(ch['min_harapan'], 1)}")])
            st.write("")
            a, b = st.columns(2)
            with a:
                tab = ch["tabel"]
                st.markdown("**Tabel kontingensi (frekuensi amatan)**")
                st.dataframe(tab.reindex([m for m in C.MODE_URUT if m in tab.index]), width="stretch", height=300)
            with b:
                z = ch["residual"].reindex([m for m in C.MODE_URUT if m in ch["residual"].index])
                lim = float(max(3, np.nanmax(np.abs(z.values))))
                fig = go.Figure(go.Heatmap(z=z.values, x=z.columns, y=z.index, zmid=0, zmin=-lim, zmax=lim, colorscale=C.SKALA_DIV[::-1],
                                           text=np.round(z.values, 1), texttemplate="%{text}", colorbar=dict(title="Residual"),
                                           hovertemplate="%{y} × %{x}<br>Residual terstandar %{z:.2f}<extra></extra>"))
                style(fig, "Standardized residual", "|nilai| > 1,96 = sel berkontribusi nyata (α = 0,05)", 360)
                fig.update_xaxes(tickangle=-40)
                fig.update_yaxes(autorange="reversed")
                st.plotly_chart(fig, width="stretch")
            ui.note(ch["teks"])
            top = ch["teratas"].head(6).copy()
            top["Arah"] = np.where(top["Residual"] > 0, "lebih banyak dari harapan", "lebih sedikit dari harapan")
            st.markdown("**Sel yang paling berkontribusi**")
            st.dataframe(top.rename(columns={"VisitMode": "Moda", kol: "Atraksi"}).style.format({"Residual": "{:.2f}", "Amatan": "{:.0f}", "Harapan": "{:.1f}"}),
                         hide_index=True, width="stretch")
            with st.expander("Metode"):
                st.markdown("Uji **Chi-Square independensi** pada tabel moda perjalanan × jenis atraksi. **Cramér's V** = √(χ²/(n·min(r−1,c−1))); "
                            "versi terkoreksi bias (Bergsma) juga ditampilkan. Ambang kekuatan efek Cohen disesuaikan dengan derajat bebas "
                            "min(r−1,c−1). **Standardized residual** = (O−E)/√(E(1−pᵢ.)(1−p.ⱼ)). Moda tidak valid ('-') dikeluarkan.")

    # ===================================================== 4
    with t4:
        ko = S.konsentrasi(agg)
        tt = ko["tabel"]
        ui.kpi_row([("Atraksi untuk 80% transaksi", f"{ko['n80']} dari {len(tt)}", f"{idn(ko['n80'] / len(tt) * 100, 0)}% dari atraksi"),
                    ("Porsi 3 teratas", idn(ko["top"][3], 1) + "%", f"teratas: {tt.index[0]}"),
                    ("Koefisien Gini", idn(ko["gini"], 2), "0 = merata · 1 = terpusat"),
                    ("Atraksi efektif (1/HHI)", idn(ko["eff"], 1), f"HHI = {idn(ko['hhi'], 3)}")])
        st.write("")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=tt.index, y=tt["Transaksi"], name="Transaksi", marker_color=[C.WARNA_DESTINASI.get(d, C.HIJAU_SAGE) for d in tt["Destinasi"]],
                             hovertemplate="%{x}<br>%{y:,} transaksi<extra></extra>"))
        fig.add_trace(go.Scatter(x=tt.index, y=tt["Kumulatif_%"], name="Kumulatif (%)", yaxis="y2", mode="lines+markers", line=dict(color=C.COKLAT_TUA, width=2.5),
                                 hovertemplate="%{x}<br>Kumulatif %{y:.1f}%<extra></extra>"))
        fig.add_hline(y=80, line_dash="dash", line_color=C.ORANYE, yref="y2", annotation_text="80%", annotation_position="top right")
        style(fig, "Pareto: kontribusi atraksi terhadap total transaksi", "Warna batang = kota tujuan · garis = kumulatif %", 460, True)
        fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 105], title="Kumulatif (%)", showgrid=False))
        fig.update_xaxes(tickangle=-50)
        fig.update_yaxes(title="Transaksi", visible=True)
        st.plotly_chart(fig, width="stretch")
        ui.note(ko["teks"])
        pdst = ko["per_destinasi"]
        st.markdown("**Konsentrasi menurut kota tujuan:** " + ", ".join(f"{d} {idn(v / pdst.sum() * 100, 1)}%" for d, v in pdst.items()) + ".")
        with st.expander("Tabel Pareto"):
            st.dataframe(tt.style.format({"Porsi_%": "{:.2f}", "Kumulatif_%": "{:.1f}"}), width="stretch")
        with st.expander("Metode"):
            st.markdown("Atraksi diurutkan menurun menurut transaksi; kumulatif dihitung dari porsi. **Gini** mengukur ketimpangan distribusi transaksi "
                        "antar atraksi, **HHI** = Σ porsi², dan 1/HHI adalah jumlah atraksi 'setara' bila porsinya sama.")


render()
