"""Membuat DATA SINTETIS dengan skema sama seperti data_tourism.xlsx dan data_tourism_final.xlsx, hanya untuk mencoba tampilan.

    python scripts/make_sample_data.py
    $env:TOURISM_DATA_DIR = "sample_data"      # PowerShell (Windows)
    streamlit run app.py

Angka pada data ini ACAK dan TIDAK mewakili dataset sebenarnya. Folder keluaran berisi SAMPLE_DATA.txt sehingga
dashboard menampilkan banner 'DATA SINTETIS'. Nama atraksi dan alamat dibaca dari data/attraction_locations.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sample_data"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(11)

loc = pd.read_csv(ROOT / "data" / "attraction_locations.csv")
tipe = ["Beaches", "Nature & Wildlife Areas", "National Parks", "Volcanos", "Waterfalls", "Caverns & Caves", "Religious Sites",
        "Historic Sites", "Ancient Ruins", "History Museums", "Speciality Museums", "Ballets", "Water Parks",
        "Flea & Street Markets", "Neighborhoods", "Points of Interest & Landmarks", "Spas"]
tipe_atraksi = ["Beaches", "Beaches", "Nature & Wildlife Areas", "Beaches", "Beaches", "Religious Sites", "Nature & Wildlife Areas",
                "Waterfalls", "Religious Sites", "Water Parks", "Beaches", "National Parks", "Waterfalls", "Beaches", "Neighborhoods",
                "Spas", "Points of Interest & Landmarks", "Volcanos", "History Museums", "Nature & Wildlife Areas", "Caverns & Caves",
                "National Parks", "Flea & Street Markets", "Volcanos", "Ballets", "Ancient Ruins", "Ancient Ruins", "Speciality Museums",
                "Points of Interest & Landmarks", "Historic Sites"]
kota_id = {"Bali": 1, "Malang": 2, "Yogyakarta": 3}
item = pd.DataFrame({"AttractionId": range(101, 101 + len(loc)), "AttractionCityId": loc["destinasi"].map(kota_id),
                     "AttractionTypeId": [tipe.index(t) + 1 for t in tipe_atraksi[:len(loc)]],
                     "Attraction": loc["attraction"], "AttractionAddress": loc["address"]})
item["AttractionType"] = [tipe_atraksi[i] for i in range(len(loc))]

grup = {"Beaches": "Pantai", "Water Parks": "Rekreasi", "Spas": "Rekreasi", "Neighborhoods": "Rekreasi", "Flea & Street Markets": "Rekreasi",
        "Points of Interest & Landmarks": "Rekreasi"}
efek_tipe = {"Beaches": -.7, "Water Parks": .5, "Spas": .3, "Neighborhoods": .2, "Points of Interest & Landmarks": .2}

negara = [("Indonesia", "Asia", 30), ("Australia", "Australia & Oceania", 20), ("United Kingdom", "Europe", 8), ("Singapore", "Asia", 6),
          ("Malaysia", "Asia", 5), ("United States", "America", 6), ("Netherlands", "Europe", 3), ("Germany", "Europe", 3), ("France", "Europe", 3),
          ("India", "Asia", 4), ("China", "Asia", 3), ("Japan", "Asia", 2), ("New Zealand", "Australia & Oceania", 3), ("Canada", "America", 2),
          ("Brazil", "America", 1), ("South Africa", "Africa", 1), ("Nigeria", "Africa", .5), ("Thailand", "Asia", 1.2), ("Poland", "Europe", 1)]
w = np.array([n[2] for n in negara], float)
w /= w.sum()
mode = {1: "Business", 2: "Couples", 3: "Family", 4: "Friends", 5: "Solo"}

n_user, n_tx = 7000, 16000
uc = rng.choice(len(negara), n_user, p=w)
# pola kunjungan: pasar domestik lebih banyak ke Malang/Yogyakarta
tahun_p = {2013: .08, 2014: .13, 2015: .18, 2016: .22, 2017: .11, 2018: .10, 2019: .18}
rows = []
for t in range(1, n_tx + 1):
    u = int(rng.integers(0, n_user))
    c = uc[u]
    dom = negara[c][0] == "Indonesia"
    pd_ = [.55, .18, .27] if dom else [.84, .02, .14]
    d = rng.choice([1, 2, 3], p=pd_)
    pool = item[item["AttractionCityId"] == d]
    a = pool.iloc[int(rng.integers(0, len(pool)))]
    z = 1.3 + efek_tipe.get(a["AttractionType"], 0) + (-.6 if d == 3 else 0) + (.2 if dom else 0) + rng.normal(0, .4)
    tinggi = rng.random() < 1 / (1 + np.exp(-z))
    r = rng.choice([4, 5], p=[.4, .6]) if tinggi else rng.choice([1, 2, 3], p=[.15, .25, .6])
    if rng.random() < .045:                      # sebagian transaksi pandemi
        y = int(rng.choice([2020, 2021, 2022], p=[.5, .35, .15]))
        m = {2020: int(rng.integers(1, 4)), 2021: int(rng.integers(9, 13)), 2022: 10}[y]
    else:
        y = int(rng.choice(list(tahun_p), p=list(tahun_p.values())))
        m = int(rng.integers(1, 13))
    rows.append((t, u + 1, y, m, int(rng.integers(1, 6)), int(a["AttractionId"]), int(r)))
trx = pd.DataFrame(rows, columns=["TransactionId", "UserId", "VisitYear", "VisitMonth", "VisitModeId", "AttractionId", "Rating"])

user = pd.DataFrame({"UserId": range(1, n_user + 1), "Country": [negara[c][0] for c in uc], "Contenent": [negara[c][1] for c in uc]})
user["CountryId"] = user["Country"].map({n[0]: i + 1 for i, n in enumerate(negara)})
user["ContenentId"] = user["Contenent"].map({"Asia": 1, "America": 2, "Africa": 3, "Australia & Oceania": 4, "Europe": 5})
user["RegionId"] = user["ContenentId"] * 4
user["CityName"] = user["Country"].map(lambda c: f"Kota {c}")
user["CityId"] = pd.factorize(user["CityName"])[0] + 1
user["Region"] = "Region " + user["Contenent"]

# duplikat crawling, negara tidak valid, dan penulisan huruf berbeda (hanya di raw)
dup = trx.sample(700, random_state=1).copy()
dup["TransactionId"] = range(n_tx + 1, n_tx + 1 + len(dup))
trx = pd.concat([trx, dup], ignore_index=True).sort_values("TransactionId").reset_index(drop=True)

raw = (trx.merge(user, on="UserId", how="left")
       .merge(item.drop(columns=[]), on="AttractionId", how="left"))
raw["VisitMode"] = raw["VisitModeId"].map(mode)
bad = raw.sample(25, random_state=2).index
raw.loc[bad, "Country"] = rng.choice(["Asia", "Europe"], len(bad))
nig = raw.index[raw["Country"] == "Nigeria"][:15]
raw.loc[nig, "Country"] = "NIGERIA"
kolom = ["TransactionId", "UserId", "VisitYear", "VisitMonth", "VisitModeId", "AttractionId", "Rating", "ContenentId", "RegionId", "CountryId",
         "CityId", "Contenent", "Region", "Country", "CityName", "AttractionTypeId", "AttractionType", "AttractionCityId", "Attraction",
         "AttractionAddress", "VisitMode"]
raw = raw[kolom]
raw.to_excel(OUT / "data_tourism.xlsx", index=False)

# --- versi final mengikuti langkah notebook: rapikan teks, buang negara tidak valid, buang duplikat, kolom turunan
fin = raw.rename(columns={"Contenent": "Continent"}).copy()
fin["Country"] = fin["Country"].str.strip().str.title()
fin = fin[~fin["Country"].isin(["Asia", "Europe"])]
fin = fin.drop_duplicates(subset=["UserId", "AttractionId", "VisitYear", "VisitMonth", "VisitModeId", "Rating"], keep="first")
fin["Destinasi"] = fin["AttractionCityId"].map({1: "Bali", 2: "Malang", 3: "Yogyakarta"})
peta_grup = {"Beaches": "Pantai", "Nature & Wildlife Areas": "Alam", "National Parks": "Alam", "Volcanos": "Alam", "Waterfalls": "Alam",
             "Caverns & Caves": "Alam", "Religious Sites": "Budaya & Sejarah", "Historic Sites": "Budaya & Sejarah", "Ancient Ruins": "Budaya & Sejarah",
             "History Museums": "Budaya & Sejarah", "Speciality Museums": "Budaya & Sejarah", "Ballets": "Budaya & Sejarah"}
fin["GrupAtraksi"] = fin["AttractionType"].map(peta_grup).fillna("Rekreasi & Perkotaan")
fin["Asal"] = np.where(fin["Country"] == "Indonesia", "Indonesia", fin["Continent"])
fin["Tinggi"] = (fin["Rating"] >= 4).astype(int)
fin.to_excel(OUT / "data_tourism_final.xlsx", index=False)
(OUT / "SAMPLE_DATA.txt").write_text("Data sintetis hanya untuk uji tampilan. Bukan hasil dari dataset sebenarnya.\n", encoding="utf-8")
print(f"Data sintetis ditulis ke {OUT} (raw {len(raw):,} baris, final {len(fin):,} baris)")
