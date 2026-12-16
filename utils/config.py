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
    "#0F2D52", "#2F6FDE", "#9DC8F7", "#E85D9E", "#2F9E7E", "#F2994A", "#B9BFCA", "#4B5563")
WARNA_DESTINASI = {"Bali": BIRU, "Yogyakarta": PINK, "Malang": HIJAU}
WARNA_PERIODE = {PERIODE_PRE: BIRU, PERIODE_PANDEMI: ORANYE}
WARNA_WISATAWAN = {"Domestik": HIJAU, "Mancanegara": BIRU}
SKALA_SEQ = ["#E3EEFC", "#B9D6F7", "#8BBBF1", "#5C9BE8", "#2F6FDE", "#1F4FA8", "#0F2D52"]
SKALA_DIV = ["#C42F31", "#E5686A", "#F3A9AA", "#F3F4F6", "#9DC8F7", "#519CED", "#1757AC"]
