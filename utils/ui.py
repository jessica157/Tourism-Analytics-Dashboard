"""Tampilan: CSS, animasi, navigasi sidebar, kartu KPI.

Konsep navigasi dan animasi diambil dari dashboard Breast Cancer (Lampiran 1): sidebar bertema gelap dengan merek di
atas, tombol navigasi dengan penanda aktif di sisi kiri dan efek geser saat hover, animasi fade-up pada hero dan
kartu, serta transisi halus. Warna disesuaikan ke tema pariwisata. Animasi dimatikan otomatis bagi pengguna yang
mengaktifkan 'reduce motion'.
"""
from __future__ import annotations

import base64
from html import escape

import streamlit as st

from . import config as C

NAV = [  # (judul, ikon, berkas, url_path)
    ("Overview", ":material/dashboard:", "pages/overview.py", "overview"),
    ("Local Tourist", ":material/home_pin:", "pages/local_tourist.py", "local-tourist"),
    ("International Tourist", ":material/public:", "pages/international_tourist.py", "international-tourist"),
    ("Tourism Analysis", ":material/query_stats:", "pages/tourism_analysis.py", "tourism-analysis"),
    ("Insights & Recommendations", ":material/lightbulb:", "pages/insights.py", "insights"),
]

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, select, textarea {{ font-family: 'Poppins', sans-serif; }}

/* ---------- animasi ---------- */
@keyframes fadeUp {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: translateY(0); }} }}
@keyframes reveal {{ from {{ clip-path: inset(0 100% 0 0); opacity: .2; }} to {{ clip-path: inset(0 0 0 0); opacity: 1; }} }}
@keyframes slideIn {{ from {{ opacity: 0; transform: translateX(-12px); }} to {{ opacity: 1; transform: translateX(0); }} }}

.block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1320px; }}
[data-testid="stAppViewContainer"] {{ background: #FFFCF7; }}
[data-testid="stPlotlyChart"], [data-testid="stDeckGlJsonChart"] {{ animation: reveal .9s ease-out backwards; }}
[data-testid="stDataFrame"], [data-testid="stTabs"], [data-testid="stExpander"] {{ animation: fadeUp .6s ease-out both; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 600; transition: color .2s ease; }}

/* ---------- hero, kartu, catatan ---------- */
.hero {{ background: linear-gradient(120deg, #F2DBBA 0%, #AAB897 55%, #6D7F59 100%); border-radius: 20px;
         padding: 26px 30px; margin-bottom: 18px; animation: fadeUp .6s ease-out both;
         box-shadow: 0 6px 20px rgba(131, 45, 12, .12); }}
.hero h1 {{ color: {C.COKLAT_TUA}; font-size: 2rem; margin: 0 0 4px 0; font-weight: 700; }}
.hero p {{ color: #5B361F; margin: 0; font-size: 1rem; }}
.card {{ background: #FFFDF8; border-radius: 16px; padding: 16px 18px; border: 1px solid #DCCBAF;
         box-shadow: 0 4px 14px rgba(131, 45, 12, .08); animation: fadeUp .6s ease-out both; height: 100%;
         transition: transform .25s ease, box-shadow .25s ease; }}
.card.kpi-card {{ height: 120px; box-sizing: border-box; display: flex; flex-direction: column; justify-content: center; }}
.card:hover {{ transform: translateY(-3px); box-shadow: 0 8px 20px rgba(131, 45, 12, .16); }}
.card .label {{ color: #6D604F; font-size: .82rem; margin-bottom: 2px; }}
.card .value {{ color: {C.COKLAT_TUA}; font-size: 1.65rem; font-weight: 700; line-height: 1.2; }}
.card .sub {{ color: #6D604F; font-size: .76rem; }}
[data-testid="stColumn"]:nth-child(2) .card {{ animation-delay: .07s; }}
[data-testid="stColumn"]:nth-child(3) .card {{ animation-delay: .14s; }}
[data-testid="stColumn"]:nth-child(4) .card {{ animation-delay: .21s; }}
[data-testid="stColumn"]:nth-child(5) .card {{ animation-delay: .28s; }}
.note {{ background: #F8EEDC; border-left: 5px solid {C.HIJAU_TUA}; border-radius: 10px; padding: 12px 16px; color: {C.COKLAT_GELAP};
         animation: fadeUp .6s ease-out both; margin: 6px 0 10px 0; font-size: .93rem; }}
.note.warn {{ background: #F2DBBA; border-left-color: {C.ORANYE}; }}
.note.pink {{ background: #F5E2D2; border-left-color: {C.ORANYE}; }}
.section-title {{ color: {C.COKLAT_TUA}; font-weight: 700; font-size: 1.2rem; margin: 12px 0 4px 0; }}
.chip {{ display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: .74rem; font-weight: 600;
         background: #E6EADA; color: {C.HIJAU_TUA}; margin-right: 6px; }}
.chip.warn {{ background: #F2DBBA; color: #832D0C; }}
.chip.ok {{ background: #AAB897; color: #3F5032; }}
.photo-ph {{ border: 2px dashed #AAB897; border-radius: 14px; padding: 40px 12px; text-align: center; color: #6D604F;
             font-size: .85rem; background: #FFFDF8; }}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #832D0C 0%, #5A2A13 100%); }}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span {{ color: #FFFFFF; }}
[data-testid="stSidebarNav"] {{ display: none; }}
.sidebar-brand {{ display: flex; align-items: center; gap: 14px; padding: 8px 4px 26px 4px; animation: slideIn .6s ease-out both; }}
.sidebar-brand .logo {{ min-width: 56px; width: 56px; height: 56px; border-radius: 16px; overflow: hidden;
    background: linear-gradient(135deg, #F2DBBA, #AAB897); display: flex; align-items: center; justify-content: center;
    font-size: 28px; box-shadow: 0 5px 15px rgba(0, 0, 0, .2); }}
.sidebar-brand .logo img {{ width: 100%; height: 100%; object-fit: cover; }}
.sidebar-brand h3 {{ color: #FFFFFF; font-size: 1.15rem; font-weight: 700; margin: 0; line-height: 1.3; }}
.sidebar-brand p {{ color: #F2DBBA; font-size: .8rem; margin: 0; line-height: 1.4; }}
.nav-heading {{ color: #F2DBBA; font-weight: 700; font-size: .85rem; letter-spacing: 1.2px; margin: 0 0 12px 0; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"], [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {{
    width: 100%; justify-content: flex-start; text-align: left; border: none; border-left: 4px solid transparent;
    border-radius: 15px; padding: .65rem .9rem; box-shadow: none;
    transition: background-color .25s ease, border-color .25s ease, transform .25s ease; animation: slideIn .5s ease-out both; }}
[data-testid="stSidebar"] button[data-testid^="stBaseButton-"] {{
    display: flex !important; justify-content: flex-start !important; text-align: left !important; }}
[data-testid="stSidebar"] button[data-testid^="stBaseButton-"] > div {{
    width: 100%; justify-content: flex-start !important; }}
[data-testid="stSidebar"] button[data-testid^="stBaseButton-"] > div > span {{
    display: flex !important; width: 100%; justify-content: flex-start !important; text-align: left !important; }}
[data-testid="stSidebar"] button[data-testid^="stBaseButton-"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] button[data-testid^="stBaseButton-"] [data-testid="stMarkdownContainer"] p {{
    text-align: left !important; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] {{ background: transparent; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover {{ background: rgba(255, 255, 255, .12); transform: translateX(4px); }}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {{ background: #6D7F59; border-left-color: #F2DBBA; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"]:hover {{ background: #6D7F59; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] p, [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] p
    {{ color: #FFFFFF; font-size: .98rem; margin: 0; width: 100%; text-align: left !important; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] p {{ font-weight: 800; }}
[data-testid="stSidebar"] hr {{ border-color: rgba(255, 255, 255, .2); }}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{ color: #F2DBBA; font-size: .77rem; }}
.ai-declaration {{ color: #F2DBBA; font-size: .77rem; line-height: 1.35; text-align: justify; margin: 0; }}

@media (max-width: 768px) {{
  .block-container {{ padding: 1rem .8rem 2rem; }} .hero {{ padding: 18px; }} .hero h1 {{ font-size: 1.45rem; }}
  .card .value {{ font-size: 1.3rem; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def _logo_html() -> str:
    p = C.ASSETS_DIR / "logo.png"
    if p.exists():
        return f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}">'
    return "🧭"


def sidebar(pages, aktif, data=None) -> None:
    """Merek + tombol navigasi (gaya Lampiran 1). `pages` = daftar st.Page, `aktif` = halaman yang sedang dibuka."""
    with st.sidebar:
        st.markdown(
            f'<div class="sidebar-brand"><div class="logo">{_logo_html()}</div><div class="brand-text">'
            '<h3>Tourism Analytics</h3><p>Bali · Malang · Yogyakarta</p></div></div>'
            '<div class="nav-heading">NAVIGASI</div>', unsafe_allow_html=True)
        for pg in pages:
            if st.button(pg.title, icon=pg.icon, key=f"nav_{pg.url_path}", width="stretch",
                         type="primary" if pg.url_path == aktif.url_path else "secondary"):
                st.switch_page(pg)
        st.divider()
        if data is not None:
            f = data.final
            st.caption(f"Data final: {len(f):,} baris".replace(",", ".") if f is not None else "Data final: belum ada")
            st.caption("Data raw: " + ("tersedia" if data.raw is not None else "belum ada"))
            st.caption("Koordinat peta: " + ("tersedia" if data.lokasi is not None else "belum ada"))
        st.caption("Final Project ADS · sumber: ulasan TripAdvisor")
        st.markdown(
            '<div class="ai-declaration">Pengembangan dashboard ini menggunakan bantuan AI, khususnya untuk debugging. '
            "Ide dasar dan analisis dikerjakan oleh manusia. Seluruh penggunaan AI berada di bawah pengawasan dan tanggung "
            "jawab manusia; hasil AI tidak langsung digunakan secara keseluruhan.</div>",
            unsafe_allow_html=True,
        )


def hero(judul: str, sub: str) -> None:
    st.markdown(f'<div class="hero"><h1>{escape(judul)}</h1><p>{escape(sub)}</p></div>', unsafe_allow_html=True)


def banner_sintetis(data) -> None:
    if data is not None and data.sintetis:
        st.markdown('<div class="note warn"><b>DATA SINTETIS.</b> Angka di halaman ini dibuat acak hanya untuk menguji tampilan '
                    'dan <b>bukan</b> hasil dari dataset Anda. Hapus <code>SAMPLE_DATA.txt</code> dan letakkan data asli '
                    'untuk analisis sebenarnya.</div>', unsafe_allow_html=True)


def page_start(judul: str, sub: str, data=None) -> None:
    hero(judul, sub)
    banner_sintetis(data)
    if data is not None:
        for c in data.catatan:
            st.caption(c)


def card(label: str, value: str, sub: str = "", *, kpi: bool = False) -> None:
    css_class = "card kpi-card" if kpi else "card"
    st.markdown(f'<div class="{css_class}"><div class="label">{label}</div><div class="value">{value}</div>'
                f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def kpi_row(
    items: list[tuple],
    column_ratios: list[float] | None = None,
    *,
    equal_height: bool = False,
) -> None:
    columns = st.columns(column_ratios or len(items))
    for col, it in zip(columns, items):
        with col:
            card(*it, kpi=equal_height)


def note(teks: str, jenis: str = "") -> None:
    st.markdown(f'<div class="note {jenis}">{teks}</div>', unsafe_allow_html=True)


def section(judul: str) -> None:
    st.markdown(f'<div class="section-title">{judul}</div>', unsafe_allow_html=True)
