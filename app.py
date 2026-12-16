"""Tourism Analytics Dashboard. Jalankan:  streamlit run app.py"""
import streamlit as st

st.set_page_config(page_title="Tourism Analytics Dashboard", page_icon="🧭", layout="wide", initial_sidebar_state="expanded")

from utils import ui  # noqa: E402  (set_page_config harus dipanggil lebih dulu)
from utils.data_loader import get_data  # noqa: E402

ui.inject_css()
halaman = [st.Page(berkas, title=judul, icon=ikon, url_path=url, default=(url == "overview")) for judul, ikon, berkas, url in ui.NAV]
aktif = st.navigation(halaman, position="hidden")      # navigasi kustom di sidebar (lihat utils/ui.py)
ui.sidebar(halaman, aktif, get_data())
aktif.run()
