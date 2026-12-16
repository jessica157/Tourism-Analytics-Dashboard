"""Analisis statistik untuk halaman Tourism Analysis. Setiap fungsi mengembalikan angka mentah dan teks interpretasi."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from . import config as C

ID = lambda x, d=2: f"{x:,.{d}f}".replace(",", "§").replace(".", ",").replace("§", ".")  # noqa: E731


def fmt_p(p: float) -> str:
    return "< 0,001" if p < 0.001 else ID(p, 3)


# --------------------------------------------------------------------------------------
# 1. Popularitas vs kepuasan
# --------------------------------------------------------------------------------------
def popularitas_vs_kepuasan(agg: pd.DataFrame) -> dict:
    """Korelasi Spearman antara jumlah transaksi dan rata-rata/median rating per atraksi."""
    n = len(agg)
    out = {"n": n}
    if n < 4:
        out["teks"] = "Jumlah atraksi terlalu sedikit untuk uji korelasi (minimal 4)."
        return out
    for nama, kol in (("rata", "Rating"), ("median", "Median"), ("pct", "Pct_4_5")):
        r, p = stats.spearmanr(agg["Transaksi"], agg[kol])
        out[nama] = {"rho": float(r), "p": float(p)}
    tau, ptau = stats.kendalltau(agg["Transaksi"], agg["Rating"])
    out["tau"] = {"tau": float(tau), "p": float(ptau)}
    # selang kepercayaan Fisher z (aproksimasi untuk Spearman)
    r = out["rata"]["rho"]
    if n > 3 and abs(r) < 1:
        z, se = np.arctanh(r), 1.06 / np.sqrt(n - 3)
        out["rata"]["ci"] = (float(np.tanh(z - 1.96 * se)), float(np.tanh(z + 1.96 * se)))
    # garis tren OLS pada log10(transaksi) sebagai panduan visual
    x = np.log10(agg["Transaksi"].clip(lower=1))
    b, a = np.polyfit(x, agg["Rating"], 1)
    out["tren"] = {"a": float(a), "b": float(b)}

    rho, p = out["rata"]["rho"], out["rata"]["p"]
    kuat = abs(rho)
    tingkat = "sangat lemah" if kuat < 0.2 else "lemah" if kuat < 0.4 else "sedang" if kuat < 0.6 else "kuat" if kuat < 0.8 else "sangat kuat"
    arah = "positif" if rho > 0 else "negatif"
    sig = p < C.ALPHA
    teks = (f"Korelasi Spearman jumlah transaksi dengan rata-rata rating: ρ = {ID(rho)} (n = {n} atraksi, "
            f"p = {fmt_p(p)}). Hubungan {tingkat} dan {arah}; pada α = {ID(C.ALPHA, 2)} hasilnya "
            f"{'signifikan' if sig else 'tidak signifikan'}. ")
    if sig:
        teks += ("Atraksi yang lebih ramai cenderung " + ("lebih" if rho > 0 else "kurang") + " memuaskan, "
                 "tetapi ini asosiasi antar atraksi, bukan sebab-akibat.")
    else:
        teks += ("Tidak ada bukti bahwa atraksi yang paling banyak dikunjungi juga berating tertinggi: "
                 "popularitas dan kepuasan berjalan relatif terpisah.")
    if n < 30:
        teks += " Jumlah atraksi kecil sehingga kuasa uji terbatas."
    out["teks"] = teks
    return out


# --------------------------------------------------------------------------------------
# 2. Segmentasi atraksi
# --------------------------------------------------------------------------------------
KATEGORI = ["Star Attractions", "Hidden Gems", "Popular but Underperforming", "Low Priority"]


def segmentasi_atraksi(agg: pd.DataFrame, min_ulasan_rating: int = 100) -> dict:
    """Batas = median jumlah transaksi dan median rata-rata rating antar atraksi.
    Tinggi = >= median, rendah = < median. Atraksi dengan transaksi < min_ulasan_rating diberi penanda bukti terbatas."""
    t = agg.copy()
    med_n, med_r = float(t["Transaksi"].median()), float(t["Rating"].median())
    pop, puas = t["Transaksi"] >= med_n, t["Rating"] >= med_r
    t["Segmen"] = np.select([pop & puas, ~pop & puas, pop & ~puas], KATEGORI[:3], default=KATEGORI[3])
    t["Bukti_terbatas"] = t["Transaksi"] < min_ulasan_rating
    # uji kepekaan: batas rating alternatif = rata-rata rating tertimbang (seluruh transaksi)
    rata_w = float(np.average(t["Rating"], weights=t["Transaksi"]))
    puas2 = t["Rating"] >= rata_w
    t["Segmen_alt"] = np.select([pop & puas2, ~pop & puas2, pop & ~puas2], KATEGORI[:3], default=KATEGORI[3])
    t["Berubah_alt"] = t["Segmen"] != t["Segmen_alt"]
    return {"tabel": t, "med_n": med_n, "med_r": med_r, "rata_w": rata_w,
            "ringkas": t.groupby("Segmen").agg(Atraksi=("Transaksi", "size"), Transaksi=("Transaksi", "sum"),
                                               Rating=("Rating", "mean")).reindex(KATEGORI).fillna(0)}


# --------------------------------------------------------------------------------------
# 3. Moda perjalanan x jenis atraksi
# --------------------------------------------------------------------------------------
def chi_square_asosiasi(df: pd.DataFrame, baris: str = "VisitMode", kolom: str = "AttractionType") -> dict:
    d = df[[baris, kolom]].dropna()
    d = d[~d[baris].isin(["-", "", "Tidak diketahui"])]
    tab = pd.crosstab(d[baris], d[kolom])
    tab = tab.loc[tab.sum(axis=1) > 0, tab.sum(axis=0) > 0]
    r, c = tab.shape
    if r < 2 or c < 2:
        return {"ok": False, "teks": "Tabel kontingensi kurang dari 2 baris/kolom sehingga uji tidak dapat dilakukan."}
    chi2, p, dof, exp = stats.chi2_contingency(tab)
    n = tab.values.sum()
    k = min(r - 1, c - 1)
    v = float(np.sqrt(chi2 / (n * k)))
    # Cramér's V terkoreksi bias (Bergsma, 2013)
    phi2 = max(0.0, chi2 / n - (r - 1) * (c - 1) / (n - 1))
    rk, ck = r - (r - 1) ** 2 / (n - 1), c - (c - 1) ** 2 / (n - 1)
    v_kor = float(np.sqrt(phi2 / max(1e-12, min(rk - 1, ck - 1))))
    expd = pd.DataFrame(exp, index=tab.index, columns=tab.columns)
    pr, pc = tab.sum(axis=1) / n, tab.sum(axis=0) / n
    resid = (tab - expd) / np.sqrt(expd * (1 - pr.values[:, None]) * (1 - pc.values[None, :]))
    kecil = float((expd < 5).values.mean() * 100)
    # ambang kekuatan efek Cohen disesuaikan df* = min(r-1, c-1)
    s = 1 / np.sqrt(k)
    kekuatan = ("dapat diabaikan" if v < 0.1 * s else "kecil" if v < 0.3 * s else "sedang" if v < 0.5 * s else "besar")
    sel = resid.stack().rename("Residual").reset_index()
    sel.columns = [baris, kolom, "Residual"]
    sel["Amatan"] = [tab.loc[a, b] for a, b in zip(sel[baris], sel[kolom])]
    sel["Harapan"] = [expd.loc[a, b] for a, b in zip(sel[baris], sel[kolom])]
    sel = sel.reindex(sel["Residual"].abs().sort_values(ascending=False).index)
    teks = (f"Uji Chi-Square independensi: χ² = {ID(chi2, 1)}, db = {dof}, p = {fmt_p(p)} (n = {ID(n, 0)}). "
            f"Pada α = {ID(C.ALPHA, 2)} hubungan moda perjalanan dan jenis atraksi "
            f"{'signifikan' if p < C.ALPHA else 'tidak signifikan'}. Cramér's V = {ID(v, 3)} "
            f"(terkoreksi {ID(v_kor, 3)}), kekuatan hubungan {kekuatan}. ")
    if p < C.ALPHA and v < 0.1 * s:
        teks += "Karena n besar, perbedaan kecil pun signifikan; ukuran efek menunjukkan hubungannya lemah secara praktis. "
    if kecil > 20:
        teks += (f"Peringatan: {ID(kecil, 0)}% sel punya frekuensi harapan < 5, sehingga aproksimasi chi-square kurang andal; "
                 "pertimbangkan menggabungkan jenis atraksi yang jarang (opsi grup atraksi).")
    return {"ok": True, "tabel": tab, "harapan": expd, "residual": resid, "chi2": float(chi2), "p": float(p), "dof": int(dof),
            "n": int(n), "v": v, "v_kor": v_kor, "kekuatan": kekuatan, "pct_harapan_kecil": kecil,
            "min_harapan": float(expd.values.min()), "teratas": sel.head(8), "teks": teks}


# --------------------------------------------------------------------------------------
# 4. Konsentrasi popularitas
# --------------------------------------------------------------------------------------
def gini(x) -> float:
    x = np.sort(np.asarray(x, float))
    n = len(x)
    if n == 0 or x.sum() == 0:
        return float("nan")
    return float((2 * np.arange(1, n + 1) - n - 1) @ x / (n * x.sum()))


def konsentrasi(agg: pd.DataFrame) -> dict:
    t = agg[["Transaksi", "Destinasi"]].sort_values("Transaksi", ascending=False).copy()
    t["Porsi_%"] = t["Transaksi"] / t["Transaksi"].sum() * 100
    t["Kumulatif_%"] = t["Porsi_%"].cumsum()
    t["Peringkat"] = np.arange(1, len(t) + 1)
    n = len(t)
    share = t["Porsi_%"] / 100
    hhi = float((share ** 2).sum())
    n80 = int((t["Kumulatif_%"] < 80).sum() + 1)
    top = {k: float(t["Porsi_%"].head(k).sum()) for k in (1, 3, 5)}
    g = gini(t["Transaksi"])
    teks = (f"{n80} dari {n} atraksi ({ID(n80 / n * 100, 0)}%) menghasilkan 80% transaksi. Tiga atraksi teratas menyumbang "
            f"{ID(top[3], 1)}% dan satu atraksi teratas ({t.index[0]}) {ID(top[1], 1)}%. Koefisien Gini = {ID(g, 2)} "
            f"(0 = merata, 1 = sangat terkonsentrasi); HHI = {ID(hhi, 3)}, setara ±{ID(1 / hhi, 1)} atraksi dengan porsi sama "
            f"(dari {n}). ")
    teks += ("Transaksi terkonsentrasi pada sedikit atraksi." if (n80 / n <= 0.4 or g >= 0.5)
             else "Transaksi relatif tersebar.")
    return {"tabel": t, "n80": n80, "top": top, "gini": g, "hhi": hhi, "eff": 1 / hhi, "teks": teks,
            "per_destinasi": t.groupby("Destinasi")["Transaksi"].sum().sort_values(ascending=False)}


# --------------------------------------------------------------------------------------
# Pembanding umum: domestik vs mancanegara
# --------------------------------------------------------------------------------------
def asosiasi_kategori(df: pd.DataFrame, kolom: str, grup: str = "Wisatawan") -> dict:
    d = df[df[grup].isin(["Domestik", "Mancanegara"])]
    tab = pd.crosstab(d[grup], d[kolom])
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    n = tab.values.sum()
    v = float(np.sqrt(chi2 / (n * min(tab.shape[0] - 1, tab.shape[1] - 1))))
    return {"kolom": kolom, "chi2": float(chi2), "p": float(p), "dof": int(dof), "v": v, "n": int(n)}
