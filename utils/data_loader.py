"""Pembacaan data. File yang hilang tidak menghentikan aplikasi: halaman menampilkan pesan yang informatif.

- data_tourism_final.xlsx  : data hasil cleaning, sumber utama analisis.
- data_tourism.xlsx        : data gabungan awal (raw), hanya untuk membandingkan sebelum/sesudah cleaning.
- attraction_locations.csv : koordinat destinasi (terpisah dari tabel transaksi).

Pembersihan TIDAK diulang di sini. Yang dilakukan hanyalah merapikan format (nama kolom benua, spasi/huruf besar
pada nama negara) dan menambah kolom turunan yang belum ada, tanpa membuang satu baris pun.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from . import config as C

KOLOM_WAJIB = ["UserId", "VisitYear", "VisitMonth", "Rating", "Attraction", "AttractionType", "Country", "VisitMode"]
ALIAS_NEGARA = {"Republic Of Indonesia": "Indonesia", "Usa": "United States", "Uk": "United Kingdom"}


@dataclass
class Data:
    final: pd.DataFrame | None = None
    raw: pd.DataFrame | None = None
    lokasi: pd.DataFrame | None = None
    galat: dict = field(default_factory=dict)       # nama -> pesan galat
    catatan: list = field(default_factory=list)     # peringatan non-fatal
    sintetis: bool = False
    info: dict = field(default_factory=dict)


def _signature(folder: Path) -> str:
    parts = []
    for n in (C.FILE_FINAL, C.FILE_RAW, C.FILE_LOC, C.FILE_SAMPLE_MARK):
        p = folder / n if (folder / n).exists() or n != C.FILE_LOC else C.ROOT / "data" / n
        parts.append(f"{n}:{p.stat().st_size}:{p.stat().st_mtime_ns}" if p.exists() else f"{n}:-")
    return "|".join(parts)


def normalisasi_negara(s: pd.Series) -> pd.Series:
    """Rapikan nama negara seperti notebook: buang spasi, samakan huruf (NIGERIA -> Nigeria), alias sederhana."""
    t = s.astype("string").str.strip().str.title()
    return t.replace(ALIAS_NEGARA)


def _siapkan_final(df: pd.DataFrame, info: dict) -> pd.DataFrame:
    df = df.copy()
    if "Contenent" in df.columns and "Continent" not in df.columns:
        df = df.rename(columns={"Contenent": "Continent"})
    kurang = [c for c in KOLOM_WAJIB if c not in df.columns]
    if kurang:
        raise ValueError(f"Kolom wajib tidak ditemukan di {C.FILE_FINAL}: {', '.join(kurang)}. "
                         f"Kolom yang tersedia: {', '.join(map(str, df.columns))}.")
    for c in ("VisitYear", "VisitMonth", "Rating"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    baris_cacat = int(df[["VisitYear", "VisitMonth", "Rating"]].isna().any(axis=1).sum())
    info["baris_tahun_bulan_rating_kosong"] = baris_cacat
    df = df.dropna(subset=["VisitYear", "VisitMonth", "Rating"]).astype({"VisitYear": int, "VisitMonth": int})

    asli = df["Country"].astype("string")
    df["Country"] = normalisasi_negara(df["Country"])
    info["negara_dirapikan"] = int((asli != df["Country"]).fillna(False).sum())
    df["VisitMode"] = df["VisitMode"].astype("string").str.strip()

    # kolom turunan: dipakai dari file jika ada, diturunkan hanya jika belum ada
    if "Destinasi" not in df.columns:
        df["Destinasi"] = df["AttractionCityId"].map(C.PETA_DESTINASI) if "AttractionCityId" in df.columns else pd.NA
    if "GrupAtraksi" not in df.columns:
        df["GrupAtraksi"] = df["AttractionType"].map(C.PETA_GRUP).fillna("Lainnya")
    df["Tinggi"] = (df["Rating"] >= 4).astype(int)
    df["Rendah"] = (df["Rating"] <= 2).astype(int)

    valid = ~df["Country"].isna() & ~df["Country"].isin(C.NEGARA_TIDAK_VALID)
    df["Wisatawan"] = np.where(~valid, "Tidak diketahui",
                               np.where(df["Country"] == C.NEGARA_LOKAL, "Domestik", "Mancanegara"))
    df["Periode"] = np.where(df["VisitYear"] >= C.PANDEMI_MULAI, C.PERIODE_PANDEMI, C.PERIODE_PRE)
    if "AttractionAddress" not in df.columns:
        df["AttractionAddress"] = ""

    info["wisatawan_tidak_diketahui"] = int((df["Wisatawan"] == "Tidak diketahui").sum())
    if "TransactionId" in df.columns:
        info["transaksi_id_duplikat"] = int(df["TransactionId"].duplicated().sum())
    return df.reset_index(drop=True)


def _siapkan_raw(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "Contenent" in df.columns and "Continent" not in df.columns:
        df = df.rename(columns={"Contenent": "Continent"})
    return df


@st.cache_resource(show_spinner="Memuat data…")
def _muat(folder: str, signature: str) -> Data:
    # cache_resource: objek yang sama dipakai ulang di tiap rerun (tanpa salinan). Jangan dimutasi.
    d = Data()
    f = Path(folder)
    d.sintetis = (f / C.FILE_SAMPLE_MARK).exists()

    p = f / C.FILE_FINAL
    if not p.exists():
        d.galat["final"] = f"File `{C.FILE_FINAL}` tidak ditemukan di folder `{f}`."
    else:
        try:
            d.final = _siapkan_final(pd.read_excel(p), d.info)
        except Exception as e:  # noqa: BLE001
            d.galat["final"] = f"`{C.FILE_FINAL}` tidak dapat dibaca: {e}"

    p = f / C.FILE_RAW
    if not p.exists():
        d.catatan.append(f"File `{C.FILE_RAW}` tidak ditemukan. Perbandingan sebelum/sesudah cleaning tidak ditampilkan.")
    else:
        try:
            d.raw = _siapkan_raw(pd.read_excel(p))
        except Exception as e:  # noqa: BLE001
            d.catatan.append(f"`{C.FILE_RAW}` tidak dapat dibaca: {e}")

    p = f / C.FILE_LOC
    if not p.exists():                               # koordinat bersifat tetap: cadangan ke folder data proyek
        p = C.ROOT / "data" / C.FILE_LOC
    if not p.exists():
        d.catatan.append(f"File `{C.FILE_LOC}` tidak ditemukan. Peta destinasi tidak dapat ditampilkan.")
    else:
        try:
            d.lokasi = pd.read_csv(p)
        except Exception as e:  # noqa: BLE001
            d.catatan.append(f"`{C.FILE_LOC}` tidak dapat dibaca: {e}")
    return d


def get_data() -> Data:
    folder = C.DATA_DIR
    return _muat(str(folder), _signature(folder))


def panel_data_hilang(data: Data, butuh: tuple = ("final",)) -> bool:
    """Tampilkan panduan bila data wajib belum ada. Mengembalikan True bila data siap dipakai."""
    ada = [k for k in butuh if k in data.galat]
    if not ada:
        return True
    st.error("Data belum dapat dimuat, tetapi aplikasi tetap berjalan.")
    for k in ada:
        st.markdown(f"- {data.galat[k]}")
    st.markdown(
        f"**Cara memperbaiki:** letakkan `{C.FILE_FINAL}` (dan opsional `{C.FILE_RAW}`) di folder:\n\n`{C.DATA_DIR}`\n\n"
        "Folder lain dapat dipakai lewat variabel lingkungan `TOURISM_DATA_DIR`. "
        "Untuk mencoba tampilan tanpa data asli, jalankan `python scripts/make_sample_data.py` (data sintetis) "
        "dan lihat README.")
    return False
