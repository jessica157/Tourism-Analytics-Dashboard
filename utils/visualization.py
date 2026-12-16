"""Helper grafik Plotly dengan gaya konsisten (minimalis, transparan, judul = kesimpulan)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import config as C

FONT = "Poppins, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"


def idn(x, d=0) -> str:
    """Format angka gaya Indonesia: 48.416 dan 4,15."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "-"
    return f"{x:,.{d}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def style(fig: go.Figure, judul: str | None = None, sub: str | None = None, tinggi: int = 360,
          legend: bool = False) -> go.Figure:
    teks = None
    if judul:
        teks = f"<b>{judul}</b>"
        if sub:
            teks += f"<br><span style='font-size:12px;color:{C.COKLAT_TUA}'>{sub}</span>"
    top_margin = 112 if sub else (88 if legend else 56)
    top_margin = top_margin if judul else 16
    fig.update_layout(
        title=dict(text=teks, x=0, xanchor="left", font=dict(size=15, color=C.COKLAT_TUA, family=FONT)),
        font=dict(family=FONT, size=12, color=C.COKLAT_TUA), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=tinggi, showlegend=legend, bargap=0.25, hoverlabel=dict(bgcolor="white", font_family=FONT),
        margin=dict(l=8, r=16, b=42, t=top_margin),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, bgcolor="rgba(0,0,0,0)",
                    font=dict(size=11)),
        transition=dict(duration=400))
    fig.update_xaxes(showgrid=False, zeroline=False, showline=True, linecolor="#DCCBAF", automargin=True)
    fig.update_yaxes(showgrid=False, zeroline=False, automargin=True)
    return fig


def bar_h(labels, values, teks=None, warna=C.HIJAU_TUA, sorot=None, tinggi=None, judul=None, sub=None, rentang=None,
          hover=None) -> go.Figure:
    labels, values = list(labels), list(values)
    teks = teks if teks is not None else [idn(v) for v in values]
    cols = ([warna if (sorot is None or l in sorot) else C.HIJAU_SAGE for l in labels] if not isinstance(warna, list) else warna)
    fig = go.Figure(go.Bar(y=labels, x=values, orientation="h", marker_color=cols, text=teks, textposition="outside",
                           cliponaxis=False, customdata=hover,
                           hovertemplate="%{y}<br>%{text}<extra></extra>" if hover is None else
                           "%{y}<br>%{text}<br>%{customdata}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showline=False, ticks="")
    fig.update_xaxes(visible=False, range=rentang or [0, (max(values) if values else 1) * 1.28])
    return style(fig, judul, sub, tinggi or max(200, 30 * len(labels) + 80))


def donut(labels, values, warna=None, judul=None, sub=None, tinggi=320) -> go.Figure:
    fig = go.Figure(go.Pie(labels=list(labels), values=list(values), hole=0.55, sort=False,
                           marker=dict(colors=warna, line=dict(color="white", width=2)),
                           textinfo="label+percent", hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>"))
    return style(fig, judul, sub, tinggi)


def peringkat_tabel_format(t: pd.DataFrame) -> dict:
    """Konfigurasi kolom st.dataframe yang rapi untuk tabel peringkat atraksi."""
    import streamlit as st
    return {"Transaksi": st.column_config.NumberColumn("Transaksi", format="%d"),
            "Rating": st.column_config.NumberColumn("Rating", format="%.2f"),
            "Median": st.column_config.NumberColumn("Median", format="%.1f"),
            "Pct_4_5": st.column_config.NumberColumn("Rating 4–5 (%)", format="%.1f"),
            "Pct_1_2": st.column_config.NumberColumn("Rating 1–2 (%)", format="%.1f"),
            "Porsi_%": st.column_config.NumberColumn("Porsi (%)", format="%.1f")}
