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
KREM = "#F2DBBA"
KREM_TUA = "#D9C7A3"
COKLAT_TUA = "#832D0C"
COKLAT_GELAP = "#4F3A29"
HIJAU_TUA = "#355E3B"
HIJAU_SEDANG = "#6D7F59"
HIJAU_SAGE = "#AAB897"
HIJAU_MUDA = "#E8EFE0"
ORANYE = "#DF934E"

WARNA_DESTINASI = {"Bali": HIJAU_TUA, "Malang": HIJAU_SEDANG, "Yogyakarta": HIJAU_MUDA}
WARNA_PERIODE = {PERIODE_PRE: HIJAU_TUA, PERIODE_PANDEMI: ORANYE}
WARNA_WISATAWAN = {"Domestik": HIJAU_SEDANG, "Mancanegara": COKLAT_TUA}
SKALA_SEQ = [KREM, KREM_TUA, HIJAU_MUDA, HIJAU_SAGE, HIJAU_SEDANG, HIJAU_TUA, COKLAT_TUA]
SKALA_DIV = [COKLAT_TUA, ORANYE, KREM_TUA, KREM, HIJAU_MUDA, HIJAU_SAGE, HIJAU_TUA]
