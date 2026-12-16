"""Fungsi pengolahan data: ringkasan tahunan, perbandingan periode, pola bulanan, agregat atraksi, raw vs cleaned.

Prinsip: bulan/tahun yang tidak tercatat adalah DATA TIDAK ADA, bukan nol. Karena itu rata-rata bulanan dihitung
hanya dari tahun yang memiliki bulan tersebut, dan setiap tahun diberi keterangan cakupan bulan.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from . import config as C


def filter_periode(df: pd.DataFrame, pilihan: str) -> pd.DataFrame:
    """'Sebelum pandemi (sampai 2019)' -> tahun < PANDEMI_MULAI; selain itu semua tahun yang tersedia."""
    return df[df["VisitYear"] < C.PANDEMI_MULAI] if pilihan == C.OPSI_PERIODE[0] else df


def wilson(k, n, z=1.96):
    """Selang kepercayaan Wilson untuk proporsi (dalam persen)."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    p = np.where(n > 0, k / np.maximum(n, 1), np.nan)
    d = 1 + z ** 2 / np.maximum(n, 1)
    c = p + z ** 2 / (2 * np.maximum(n, 1))
    h = z * np.sqrt(p * (1 - p) / np.maximum(n, 1) + z ** 2 / (4 * np.maximum(n, 1) ** 2))
    return (c - h) / d * 100, (c + h) / d * 100


# --------------------------------------------------------------------------------------
# Tahunan dan perbandingan periode
# --------------------------------------------------------------------------------------
def ringkasan_tahunan(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("VisitYear")
    t = g.agg(Transaksi=("Rating", "size"), Pengguna=("UserId", "nunique"), Rating=("Rating", "mean"),
              Median=("Rating", "median"), SD=("Rating", "std"), Bulan=("VisitMonth", "nunique"))
    t["CI95"] = (1.96 * t["SD"].fillna(0) / np.sqrt(t["Transaksi"])).round(4)
    t["Rating_4_5_%"] = g["Tinggi"].mean() * 100
    t["Bulan_tercatat"] = g["VisitMonth"].apply(lambda s: ", ".join(C.BULAN[m - 1] for m in sorted(s.unique())))
    t["Cakupan"] = t["Bulan"].map(lambda k: "Lengkap (12/12 bulan)" if k == 12 else f"Tidak lengkap ({k}/12 bulan)")
    t["Lengkap"] = t["Bulan"] == 12
    t["Periode"] = np.where(t.index >= C.PANDEMI_MULAI, C.PERIODE_PANDEMI, C.PERIODE_PRE)
    t["Transaksi_per_bulan_tercatat"] = t["Transaksi"] / t["Bulan"]
    return t


def bandingkan_periode(df: pd.DataFrame) -> dict:
    """Bandingkan sebelum vs selama pandemi. Total tidak setara (jumlah tahun dan cakupan bulan beda),
    jadi ditampilkan juga rata-rata per tahun dan per bulan tercatat."""
    th = ringkasan_tahunan(df)
    rows = []
    for per, g in th.groupby("Periode"):
        raw = df[df["Periode"] == per]
        rows.append({"Periode": per, "Tahun_tersedia": len(g), "Bulan_tercatat_total": int(g["Bulan"].sum()),
                     "Transaksi_total": int(g["Transaksi"].sum()),
                     "Transaksi_per_tahun": g["Transaksi"].mean(),
                     "Transaksi_per_bulan_tercatat": g["Transaksi"].sum() / g["Bulan"].sum(),
                     "Rating_rata2": raw["Rating"].mean(), "Rating_median": raw["Rating"].median(),
                     "Rating_4_5_%": raw["Tinggi"].mean() * 100,
                     "CI95": 1.96 * raw["Rating"].std() / np.sqrt(len(raw)) if len(raw) > 1 else np.nan})
    tab = pd.DataFrame(rows).set_index("Periode")
    uji = None
    a = df.loc[df["Periode"] == C.PERIODE_PRE, "Rating"]
    b = df.loc[df["Periode"] == C.PERIODE_PANDEMI, "Rating"]
    if len(a) > 1 and len(b) > 1:
        u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
        uji = {"U": float(u), "p": float(p), "selisih": float(b.mean() - a.mean()),
               "efek_cliff": float(2 * u / (len(a) * len(b)) - 1), "n_pre": len(a), "n_pandemi": len(b)}
    return {"tabel": tab, "uji": uji, "tahunan": th}


# --------------------------------------------------------------------------------------
# Bulanan (hanya untuk periode sebelum pandemi)
# --------------------------------------------------------------------------------------
def pola_bulanan(df_pre: pd.DataFrame) -> dict:
    ym = df_pre.groupby(["VisitYear", "VisitMonth"]).size().unstack("VisitMonth").reindex(columns=range(1, 13))
    rata = ym.mean(axis=0, skipna=True)                       # rata-rata hanya dari tahun yang memiliki bulan itu
    indeks = rata / rata.mean() * 100
    rating = df_pre.groupby("VisitMonth")["Rating"].mean().reindex(range(1, 13))
    return {"matriks": ym, "rata": rata, "indeks": indeks, "tahun_data": ym.notna().sum(), "rating": rating}


# --------------------------------------------------------------------------------------
# Agregat atraksi
# --------------------------------------------------------------------------------------
def agregat_atraksi(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("Attraction")
    t = g.agg(Transaksi=("Rating", "size"), Rating=("Rating", "mean"), Median=("Rating", "median"),
              Pct_4_5=("Tinggi", "mean"), Pct_1_2=("Rendah", "mean"), Pengguna=("UserId", "nunique"),
              Destinasi=("Destinasi", "first"), Tipe=("AttractionType", "first"), Grup=("GrupAtraksi", "first"),
              Alamat=("AttractionAddress", "first"))
    t["Pct_4_5"] *= 100
    t["Pct_1_2"] *= 100
    t["Porsi_%"] = t["Transaksi"] / t["Transaksi"].sum() * 100
    return t.sort_values("Transaksi", ascending=False)


def ringkas_kategori(df: pd.DataFrame, kolom: str) -> pd.DataFrame:
    g = df.groupby(kolom)
    t = g.agg(Transaksi=("Rating", "size"), Rating=("Rating", "mean"), Pct_4_5=("Tinggi", "mean"))
    t["Pct_4_5"] *= 100
    t["Porsi_%"] = t["Transaksi"] / t["Transaksi"].sum() * 100
    return t.sort_values("Transaksi", ascending=False)


def indeks_preferensi(a: pd.DataFrame, b: pd.DataFrame, kolom: str) -> pd.DataFrame:
    """Porsi kategori pada kelompok A dibanding kelompok B. Indeks 100 = sama; > 100 = lebih diminati A."""
    pa = a[kolom].value_counts(normalize=True) * 100
    pb = b[kolom].value_counts(normalize=True) * 100
    t = pd.DataFrame({"Porsi_A_%": pa, "Porsi_B_%": pb}).fillna(0)
    t["Indeks"] = np.where(t["Porsi_B_%"] > 0, t["Porsi_A_%"] / t["Porsi_B_%"] * 100, np.nan)
    t["Selisih_poin"] = t["Porsi_A_%"] - t["Porsi_B_%"]
    return t.sort_values("Porsi_A_%", ascending=False)


# --------------------------------------------------------------------------------------
# Raw vs cleaned
# --------------------------------------------------------------------------------------
def bandingkan_raw_final(raw: pd.DataFrame, final: pd.DataFrame) -> dict:
    out = {}
    r_ok = raw.copy()
    has_id = "TransactionId" in raw.columns and "TransactionId" in final.columns
    ringkas = {
        "Jumlah baris": (len(raw), len(final)),
        "Atraksi unik": (raw["Attraction"].nunique() if "Attraction" in raw else np.nan, final["Attraction"].nunique()),
        "Pengguna unik": (raw["UserId"].nunique() if "UserId" in raw else np.nan, final["UserId"].nunique()),
        "Negara unik": (raw["Country"].nunique() if "Country" in raw else np.nan, final["Country"].nunique()),
        "Rata-rata rating": (raw["Rating"].mean() if "Rating" in raw else np.nan, final["Rating"].mean()),
    }
    if has_id:
        ringkas["TransactionId unik"] = (raw["TransactionId"].nunique(), final["TransactionId"].nunique())
        ringkas["TransactionId ganda (indikasi merge ganda)"] = (int(raw["TransactionId"].duplicated().sum()),
                                                                int(final["TransactionId"].duplicated().sum()))
    out["ringkas"] = pd.DataFrame(ringkas, index=["Raw", "Cleaned"]).T
    out["ringkas"]["Selisih"] = out["ringkas"]["Cleaned"] - out["ringkas"]["Raw"]

    # alasan baris yang hilang (hanya jika TransactionId tersedia di kedua file)
    if has_id:
        dibuang = r_ok[~r_ok["TransactionId"].isin(final["TransactionId"])].copy()
        negara = (dibuang["Country"].astype("string").str.strip().str.title() if "Country" in dibuang else pd.Series(dtype="string"))
        tidak_valid = negara.isin(C.NEGARA_TIDAK_VALID)
        kunci = [k for k in C.KUNCI_DUP if k in r_ok.columns]
        dup = r_ok.duplicated(subset=kunci, keep="first").reindex(dibuang.index) if len(kunci) == len(C.KUNCI_DUP) else None
        alasan = pd.Series("Lainnya / tidak teridentifikasi", index=dibuang.index)
        if dup is not None:
            alasan[dup & ~tidak_valid.reindex(dibuang.index, fill_value=False)] = "Duplikat (kunci notebook)"
        alasan[tidak_valid.reindex(dibuang.index, fill_value=False)] = "Negara tidak valid"
        out["alasan"] = alasan.value_counts().rename("Baris dibuang").to_frame()
        out["baru_di_final"] = int((~final["TransactionId"].isin(r_ok["TransactionId"])).sum())
        out["dibuang"] = dibuang
    # kolom dengan data hilang
    miss = pd.DataFrame({"Raw": raw.isna().sum(), "Cleaned": final.isna().sum()}).fillna(0).astype(int)
    out["hilang"] = miss[(miss["Raw"] > 0) | (miss["Cleaned"] > 0)]
    # per tahun
    yr = pd.DataFrame({"Raw": raw["VisitYear"].value_counts() if "VisitYear" in raw else pd.Series(dtype=int),
                       "Cleaned": final["VisitYear"].value_counts()}).fillna(0).astype(int).sort_index()
    out["tahun"] = yr
    # per atraksi
    if "Attraction" in raw:
        at = pd.DataFrame({"Raw": raw["Attraction"].str.strip().value_counts(),
                           "Cleaned": final["Attraction"].value_counts()}).fillna(0).astype(int)
        at["Dibuang"] = at["Raw"] - at["Cleaned"]
        at["Dibuang_%"] = at["Dibuang"] / at["Raw"].replace(0, np.nan) * 100
        if "Rating" in raw:
            at["Rating_raw"] = raw.groupby(raw["Attraction"].str.strip())["Rating"].mean()
            at["Rating_cleaned"] = final.groupby("Attraction")["Rating"].mean()
        out["atraksi"] = at.sort_values("Dibuang_%", ascending=False)
    # nama negara yang berbeda penulisan di raw
    if "Country" in raw:
        c = raw["Country"].astype("string")
        out["negara_raw"] = {"tidak_valid": int(c.str.strip().str.title().isin(C.NEGARA_TIDAK_VALID).sum()),
                             "beda_huruf_spasi": int((c != c.str.strip().str.title()).fillna(False).sum())}
    return out
