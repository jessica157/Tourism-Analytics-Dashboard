"""Peta interaktif 30 destinasi (PyDeck). Koordinat dikelola terpisah di data/attraction_locations.csv.

Peta memerlukan latitude/longitude. Data transaksi tidak memuatnya, jadi koordinat dibaca dari file lokasi dan
digabungkan lewat nama atraksi. Koordinat TIDAK diturunkan otomatis dari nama tempat. Kolom `tipe_koordinat` dan
`status_koordinat` menandai apakah titik adalah lokasi spesifik, titik representatif suatu kawasan, atau masih perkiraan.
"""
from __future__ import annotations

import re
from urllib.parse import quote

import pandas as pd
import pydeck as pdk
import streamlit as st

from . import config as C
from .visualization import idn

WARNA_PIN = {"Bali": C.BIRU, "Malang": C.HIJAU, "Yogyakarta": C.PINK}


def slug(nama: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(nama).lower()).strip("-")


def _kunci(nama: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(nama).lower())


def _ikon(warna: str) -> dict:
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='64' height='84' viewBox='0 0 64 84'>"
           f"<path d='M32 2C15 2 2 15 2 32c0 23 30 50 30 50s30-27 30-50C62 15 49 2 32 2z' fill='{warna}' stroke='white' stroke-width='4'/>"
           "<circle cx='32' cy='32' r='12' fill='white'/></svg>")
    return {"url": "data:image/svg+xml;charset=utf-8," + quote(svg), "width": 64, "height": 84, "anchorY": 84}


def cari_foto(nama: str, kolom_file: str | None = None):
    if kolom_file and isinstance(kolom_file, str) and (C.IMG_DIR / kolom_file).exists():
        return C.IMG_DIR / kolom_file
    for ext in ("jpg", "jpeg", "png", "webp"):
        p = C.IMG_DIR / f"{slug(nama)}.{ext}"
        if p.exists():
            return p
    return None


def kredit_foto(nama: str) -> str | None:
    p = C.IMG_DIR / "credits.csv"
    if p.exists():
        try:
            k = pd.read_csv(p)
            r = k[k["attraction"] == nama]
            if len(r):
                return str(r.iloc[0]["credit"])
        except Exception:  # noqa: BLE001
            return None
    return None


def gabung_lokasi(lokasi: pd.DataFrame, final: pd.DataFrame):
    """Gabungkan koordinat dengan metrik atraksi (semua tahun pada data final). Mengembalikan (tabel, info_kecocokan)."""
    wajib = {"attraction", "latitude", "longitude"}
    if not wajib.issubset(lokasi.columns):
        raise ValueError(f"{C.FILE_LOC} harus memiliki kolom: {', '.join(sorted(wajib))}")
    g = final.groupby("Attraction")
    m = g.agg(n=("Rating", "size"), rating=("Rating", "mean"), destinasi_data=("Destinasi", "first"),
              tipe=("AttractionType", "first"), alamat_data=("AttractionAddress", "first")).reset_index()
    m["kunci"] = m["Attraction"].map(_kunci)
    lok = lokasi.copy()
    lok["kunci"] = lok["attraction"].map(_kunci)
    t = lok.merge(m, on="kunci", how="outer", indicator=True)
    info = {"hanya_lokasi": t.loc[t["_merge"] == "left_only", "attraction"].tolist(),
            "hanya_data": t.loc[t["_merge"] == "right_only", "Attraction"].tolist()}
    t = t[t["_merge"] == "both"].drop(columns="_merge").copy()
    t["latitude"] = pd.to_numeric(t["latitude"], errors="coerce")
    t["longitude"] = pd.to_numeric(t["longitude"], errors="coerce")
    info["tanpa_koordinat"] = t.loc[t["latitude"].isna() | t["longitude"].isna(), "attraction"].tolist()
    t = t.dropna(subset=["latitude", "longitude"])
    t["destinasi"] = t.get("destinasi", pd.Series(index=t.index, dtype=object)).fillna(t["destinasi_data"])
    t["alamat"] = t.get("address", pd.Series(index=t.index, dtype=object)).fillna(t["alamat_data"]).fillna("-")
    t["rating_txt"] = t["rating"].map(lambda x: idn(x, 2))
    t["n_txt"] = t["n"].map(lambda x: idn(x))
    return t.reset_index(drop=True), info


def buat_deck(t: pd.DataFrame, terpilih: str | None = None) -> pdk.Deck:
    d = t[["attraction", "destinasi", "alamat", "latitude", "longitude", "rating_txt", "n_txt"]].copy()
    d["icon_data"] = d["destinasi"].map(lambda x: _ikon(WARNA_PIN.get(x, C.BIRU)))
    layers = []
    if terpilih:
        s = d[d["attraction"] == terpilih]
        if len(s):
            layers.append(pdk.Layer("ScatterplotLayer", s, id="terpilih", pickable=False, get_position="[longitude, latitude]", get_radius=22,
                                    radius_units="pixels", stroked=True, filled=False, get_line_color=[15, 45, 82, 255],
                                    line_width_min_pixels=3))
    layers.append(pdk.Layer("IconLayer", d, id="atraksi", get_icon="icon_data", get_position="[longitude, latitude]",
                            get_size=5, size_scale=8, pickable=True, auto_highlight=True))
    tooltip = {"html": "<b>{attraction}</b><br/>⭐ {rating_txt} · {n_txt} ulasan<br/>"
                       "<span style='opacity:.85'>{destinasi} · {alamat}</span>",
               "style": {"backgroundColor": "#0F2D52", "color": "white", "fontFamily": "Poppins, sans-serif",
                         "fontSize": "12px", "borderRadius": "8px", "maxWidth": "260px"}}
    view = pdk.ViewState(latitude=-8.0, longitude=112.6, zoom=6.0, pitch=0)
    return pdk.Deck(layers=layers, initial_view_state=view, map_style="light", tooltip=tooltip)


def kartu_destinasi(r: pd.Series) -> None:
    foto = cari_foto(r["attraction"], r.get("photo_file"))
    if foto is not None:
        st.image(str(foto), width="stretch")
        kr = kredit_foto(r["attraction"])
        if kr:
            st.caption(kr)
    else:
        st.markdown("<div class='photo-ph'>📷 Foto belum tersedia.<br>Letakkan file di <code>assets/images/"
                    f"{slug(r['attraction'])}.jpg</code> atau jalankan <code>scripts/fetch_photos.py</code>.</div>",
                    unsafe_allow_html=True)
    st.markdown(f"### {r['attraction']}")
    st.markdown(f"<span class='chip'>{r['destinasi']}</span><span class='chip'>{r.get('tipe', '')}</span>",
                unsafe_allow_html=True)
    a, b = st.columns(2)
    a.metric("Rata-rata rating", r["rating_txt"])
    b.metric("Jumlah transaksi", r["n_txt"])
    st.markdown(f"📍 {r['alamat']}")
    tipe = str(r.get("tipe_koordinat", "") or "")
    status = str(r.get("status_koordinat", "") or "")
    verif = status.lower().startswith("terverifikasi")
    st.markdown(f"<span class='chip {'ok' if verif else 'warn'}'>{tipe or 'Koordinat'} · {status or 'status tidak diketahui'}</span>",
                unsafe_allow_html=True)
    cat = r.get("catatan")
    if isinstance(cat, str) and cat:
        st.caption(cat)


def render_peta(data, key: str = "peta_destinasi") -> None:
    """Peta + kartu destinasi. Klik marker atau pilih dari daftar untuk melihat kartu."""
    if data.lokasi is None:
        st.info(f"Peta tidak ditampilkan karena `{C.FILE_LOC}` belum ada di folder data.")
        return
    try:
        t, info = gabung_lokasi(data.lokasi, data.final)
    except Exception as e:  # noqa: BLE001
        st.error(f"Peta tidak dapat dibuat: {e}")
        return
    if t.empty:
        st.warning("Tidak ada atraksi yang cocok antara file lokasi dan data transaksi.")
        return

    kol_peta, kol_kartu = st.columns([1.7, 1])
    sel_key, last_key = f"{key}_pilih", f"{key}_last"
    with kol_peta:
        ev = st.pydeck_chart(buat_deck(t, st.session_state.get(sel_key)), on_select="rerun",
                             selection_mode="single-object", key=key, height=540)
    klik = None
    try:
        objs = ev.selection["objects"].get("atraksi", [])
        klik = objs[0].get("attraction") if objs else None
    except Exception:  # noqa: BLE001
        klik = None
    if klik and klik != st.session_state.get(last_key):
        st.session_state[last_key] = klik
        st.session_state[sel_key] = klik
        st.rerun()
    with kol_kartu:
        nama = sorted(t["attraction"])
        st.selectbox("Pilih destinasi (atau klik marker di peta)", [""] + nama, key=sel_key,
                     format_func=lambda x: x or "— pilih destinasi —")
        pilih = st.session_state.get(sel_key)
        if pilih:
            kartu_destinasi(t[t["attraction"] == pilih].iloc[0])
        else:
            st.markdown("<div class='photo-ph'>Klik marker pada peta atau pilih destinasi untuk melihat kartu informasi "
                        "(foto, rating, jumlah ulasan, alamat).</div>", unsafe_allow_html=True)

    lg = st.columns(3)
    for col, (d, w) in zip(lg, WARNA_PIN.items()):
        col.markdown(f"<span class='chip' style='background:{w}22;color:{w}'>● {d}</span>", unsafe_allow_html=True)
    n_perk = int((~t["status_koordinat"].fillna("").str.lower().str.startswith("terverifikasi")).sum()) \
        if "status_koordinat" in t else len(t)
    st.caption(f"{len(t)} destinasi dipetakan dari `{C.FILE_LOC}`. Koordinat yang belum diverifikasi: {n_perk}. Titik "
               "'representatif' mewakili pantai/kawasan/kota, bukan lokasi persis. Rating dan jumlah transaksi memakai semua "
               "tahun pada data final.")
    if info["hanya_lokasi"] or info["hanya_data"] or info["tanpa_koordinat"]:
        with st.expander("Peringatan pencocokan nama atraksi"):
            if info["hanya_lokasi"]:
                st.write("Ada di file lokasi tetapi tidak di data transaksi:", info["hanya_lokasi"])
            if info["hanya_data"]:
                st.write("Ada di data transaksi tetapi tidak punya koordinat:", info["hanya_data"])
            if info["tanpa_koordinat"]:
                st.write("Koordinat kosong atau tidak valid:", info["tanpa_koordinat"])
