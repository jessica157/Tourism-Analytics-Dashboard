"""Mengunduh foto destinasi dari Wikipedia/Wikimedia ke assets/images/ (dijalankan SEKALI di komputer Anda, perlu internet).

    python scripts/fetch_photos.py            # unduh yang belum ada
    python scripts/fetch_photos.py --force    # unduh ulang semua

Foto dicari berdasarkan kolom `wikipedia_title` pada data/attraction_locations.csv. Bila kosong atau artikelnya tidak ada,
skrip mencari artikel berdasarkan nama atraksi dan MENCETAK judul artikel yang dipilih. Periksa hasilnya: bila foto salah,
hapus file gambarnya, perbaiki `wikipedia_title` di CSV, lalu jalankan lagi. Atraksi tanpa foto yang cocok dibiarkan kosong
(dashboard menampilkan placeholder), tidak diganti foto acak.

Sumber dan tautan tiap foto dicatat di assets/images/credits.csv. Lisensi foto mengikuti halaman Wikipedia/Commons masing-masing;
cantumkan atribusi bila dashboard dipublikasikan. Anda juga dapat menaruh foto sendiri dengan nama <slug-atraksi>.jpg.
"""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOC = ROOT / "data" / "attraction_locations.csv"
IMG = ROOT / "assets" / "images"
UA = {"User-Agent": "TourismAnalyticsDashboard/1.0 (student project; contact: isi-email-anda@example.com)"}
IMG.mkdir(parents=True, exist_ok=True)


def slug(nama):
    return re.sub(r"[^a-z0-9]+", "-", str(nama).lower()).strip("-")


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read() if binary else json.loads(r.read().decode("utf-8"))


def ringkasan(judul):
    try:
        return get("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(judul.replace(" ", "_")))
    except Exception:
        return None


def cari_judul(nama):
    q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": f"{nama} Indonesia", "format": "json", "srlimit": 3})
    try:
        hasil = get("https://en.wikipedia.org/w/api.php?" + q)["query"]["search"]
        return hasil[0]["title"] if hasil else None
    except Exception:
        return None


def main(force=False):
    kredit, ok, gagal = [], 0, []
    with open(LOC, newline="", encoding="utf-8") as f:
        baris = list(csv.DictReader(f))
    for r in baris:
        nama = r["attraction"]
        ada = [p for p in IMG.glob(slug(nama) + ".*")]
        if ada and not force:
            print(f"[lewati] {nama} (sudah ada)")
            continue
        judul = (r.get("wikipedia_title") or "").strip()
        info = ringkasan(judul) if judul else None
        if not info or "thumbnail" not in info:
            alt = cari_judul(nama)
            print(f"   judul '{judul}' tidak punya gambar; pencarian memilih: {alt}")
            info = ringkasan(alt) if alt else None
        if not info or "thumbnail" not in info:
            gagal.append(nama)
            print(f"[gagal ] {nama}")
            continue
        url = re.sub(r"/\d+px-", "/800px-", info["thumbnail"]["source"])
        try:
            isi = get(url, binary=True)
        except Exception:
            isi = get(info["thumbnail"]["source"], binary=True)
        ext = Path(urllib.parse.urlparse(url).path).suffix.lower() or ".jpg"
        (IMG / f"{slug(nama)}{ext}").write_bytes(isi)
        halaman = info.get("content_urls", {}).get("desktop", {}).get("page", "")
        kredit.append({"attraction": nama, "wikipedia_title": info.get("title", ""), "page": halaman,
                       "credit": f"Foto: Wikipedia/Wikimedia Commons, artikel '{info.get('title', '')}' ({halaman}); lisensi mengikuti halaman sumber"})
        ok += 1
        print(f"[ok    ] {nama}  <-  {info.get('title')}")
        time.sleep(0.5)
    if kredit:
        p = IMG / "credits.csv"
        lama = list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []
        sudah = {k["attraction"] for k in kredit}
        gabung = [k for k in lama if k["attraction"] not in sudah] + kredit
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["attraction", "wikipedia_title", "page", "credit"])
            w.writeheader()
            w.writerows(gabung)
    print(f"\nSelesai: {ok} foto diunduh, {len(gagal)} gagal. PERIKSA kecocokan tiap foto sebelum dipublikasikan.")
    if gagal:
        print("Tanpa foto:", ", ".join(gagal))


if __name__ == "__main__":
    main("--force" in sys.argv)
