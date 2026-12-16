"""Konstanta, palet warna, dan nama file. Semua pengaturan analisis ada di sini."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("TOURISM_DATA_DIR", ROOT / "data"))
ASSETS_DIR = ROOT / "assets"
IMG_DIR = ASSETS_DIR / "images"

FILE_RAW = "data_tourism.xlsx"            # data gabungan awal (sebelum cleaning)
FILE_FINAL = "data_tourism_final.xlsx"    # data hasil cleaning (sumber utama analisis)
FILE_LOC = "attraction_locations.csv"     # koordinat destinasi (terpisah dari tabel transaksi)
FILE_SAMPLE_MARK = "SAMPLE_DATA.txt"      # penanda data sintetis (hanya untuk uji tampilan)

# Periode. Tahun >= PANDEMI_MULAI dianggap periode pandemi (cakupan bulan tidak lengkap).
PANDEMI_MULAI = 2020
PERIODE_PRE, PERIODE_PANDEMI = "Sebelum pandemi", "Selama pandemi"
OPSI_PERIODE = ["Sebelum pandemi (sampai 2019)", "Seluruh tahun tersedia"]

ALPHA = 0.05
KUNCI_DUP = ["UserId", "AttractionId", "VisitYear", "VisitMonth", "VisitModeId", "Rating"]  # definisi notebook
NEGARA_TIDAK_VALID = ["Asia", "Europe", "-", ""]
NEGARA_LOKAL = "Indonesia"
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
MODE_URUT = ["Couples", "Family", "Friends", "Solo", "Business"]

PETA_DESTINASI = {1: "Bali", 2: "Malang", 3: "Yogyakarta"}
GRUP_ATRAKSI = {
    "Pantai": ["Beaches"],
    "Alam": ["Nature & Wildlife Areas", "National Parks", "Volcanos", "Waterfalls", "Caverns & Caves"],
    "Budaya & Sejarah": ["Religious Sites", "Historic Sites", "Ancient Ruins", "History Museums",
                         "Speciality Museums", "Ballets"],
    "Rekreasi & Perkotaan": ["Water Parks", "Flea & Street Markets", "Neighborhoods",
                             "Points of Interest & Landmarks", "Spas"],
}
PETA_GRUP = {t: g for g, ts in GRUP_ATRAKSI.items() for t in ts}

# Palet
NAVY, BIRU, BIRU_MUDA, PINK, HIJAU, ORANYE, ABU, GELAP = (
    "#832D0C", "#6D7F59", "#AAB897", "#DF934E", "#6D7F59", "#DF934E", "#AAB897", "#832D0C")
WARNA_DESTINASI = {"Bali": BIRU, "Yogyakarta": PINK, "Malang": ORANYE}
WARNA_PERIODE = {PERIODE_PRE: BIRU, PERIODE_PANDEMI: ORANYE}
WARNA_WISATAWAN = {"Domestik": HIJAU, "Mancanegara": BIRU}
SKALA_SEQ = ["#F2DBBA", "#D9C7A3", "#AAB897", "#8E9F7A", "#6D7F59", "#4F603F", "#832D0C"]
SKALA_DIV = ["#832D0C", "#A55A32", "#DF934E", "#F2DBBA", "#AAB897", "#7F9566", "#6D7F59"]
