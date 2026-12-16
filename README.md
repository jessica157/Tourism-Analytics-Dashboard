# Tourism Analytics Dashboard

Dashboard Streamlit untuk analisis ulasan TripAdvisor wisata **Bali, Malang, dan Yogyakarta** (sumber: notebook `FP_ADS_revisi_v3`).
Navigasi dan animasi mengikuti dashboard Breast Cancer (sidebar dengan merek dan tombol navigasi, animasi fade-up, hover geser,
grafik yang muncul bertahap); warna dan isi disesuaikan untuk pariwisata.

## Halaman

| Halaman | Isi |
|---|---|
| **Overview** | KPI; tren transaksi dan rating per tahun dengan keterangan cakupan bulan; perbandingan sebelum vs selama pandemi; distribusi rating; **peta 30 destinasi**; perbandingan data raw vs cleaned |
| **Local Tourist** | Wisatawan domestik: destinasi terpopuler dan berating tertinggi, jenis atraksi, moda perjalanan, tren bulanan (sebelum pandemi), indeks preferensi |
| **International Tourist** | Seperti Local Tourist, ditambah negara asal (peta dan peringkat), perbandingan preferensi antar negara, dan pasar asal × destinasi (Malang) dengan selang kepercayaan Wilson |
| **Tourism Analysis** | Popularitas vs kepuasan (Spearman), segmentasi atraksi (Star / Hidden Gems / Popular but Underperforming / Low Priority), moda × jenis atraksi (Chi-Square, Cramér's V, standardized residual), konsentrasi (Pareto, Gini, HHI) |
| **Insights & Recommendations** | Temuan dan rekomendasi yang disusun otomatis dari hasil analisis, lengkap dengan dasar data dan kehati-hatian |

## Cara menjalankan (Windows, PowerShell)

Butuh Python 3.10 atau lebih baru.

```powershell
cd Tourism_Analytics
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # bila diblokir: Set-ExecutionPolicy -Scope Process RemoteSigned
pip install -r requirements.txt
# letakkan data_tourism_final.xlsx dan data_tourism.xlsx di folder data\
streamlit run app.py
```

Aplikasi terbuka di <http://localhost:8501>. macOS/Linux: `source .venv/bin/activate`.

**Mencoba tanpa data asli** (data sintetis; angkanya acak, dashboard menampilkan banner peringatan):

```powershell
python scripts/make_sample_data.py
$env:TOURISM_DATA_DIR = "sample_data"
streamlit run app.py
```

## Data

| File | Fungsi |
|---|---|
| `data/data_tourism_final.xlsx` | Data hasil cleaning, **sumber utama analisis**. Tidak dibersihkan ulang oleh dashboard. |
| `data/data_tourism.xlsx` | Data gabungan awal (raw). Hanya dipakai untuk membandingkan sebelum dan sesudah cleaning. |
| `data/attraction_locations.csv` | Koordinat destinasi, terpisah dari tabel transaksi. |

Bila file tidak ditemukan, halaman menampilkan pesan yang menjelaskan file apa yang kurang; aplikasi tidak berhenti. Kolom wajib dan opsional dijelaskan di `data/README.md`.

### Aturan analisis yang diterapkan
- **Periode.** Tahun ≥ 2020 dianggap pandemi (`PANDEMI_MULAI` di `utils/config.py`). Analisis bulanan dan musiman **hanya** memakai tahun sebelum pandemi.
  Tahun pandemi hanya dipakai untuk total transaksi dan rata-rata rating per tahun serta perbandingannya dengan tahun sebelum pandemi.
- **Data tidak lengkap bukan nol.** Setiap tahun diberi keterangan cakupan bulan (`k/12 bulan`). Rata-rata bulanan dihitung hanya dari tahun yang memiliki bulan itu.
  Karena total tidak setara, perbandingan periode juga menampilkan transaksi per bulan tercatat.
- **Transaksi** = satu ulasan. Dashboard memeriksa `TransactionId` ganda (indikasi merge ganda) dan menampilkan peringatan bila ada.
- **Domestik vs mancanegara** berdasarkan `Country`: `Indonesia` = domestik; negara valid lain = mancanegara; `-`, `Asia`, `Europe`, dan kosong dikeluarkan dari klasifikasi.
  Nama negara dirapikan (spasi, huruf besar-kecil) tanpa membuang baris.
- **Duplikat** tidak dibuang oleh dashboard. Definisi notebook (pengguna, atraksi, tahun, bulan, moda, rating sama, `TransactionId` berbeda) hanya dipakai untuk menjelaskan apa yang dibuang saat cleaning.
- **Statistik.** α = 0,05. Spearman untuk popularitas vs kepuasan; Chi-Square dengan Cramér's V (dan versi terkoreksi bias) serta standardized residual; Gini dan HHI untuk konsentrasi.
  Segmentasi atraksi memakai median jumlah transaksi dan median rating sebagai batas, dilengkapi uji kepekaan batas alternatif. Atraksi bertransaksi sedikit diberi penanda bukti terbatas.

## Peta, koordinat, dan foto

Peta membutuhkan latitude dan longitude. Data transaksi tidak memuatnya, jadi koordinat dikelola di `data/attraction_locations.csv`
(kolom: `attraction, destinasi, address, latitude, longitude, tipe_koordinat, status_koordinat, catatan, wikipedia_title, photo_file`).

> **Perlu diverifikasi.** Koordinat tidak diturunkan otomatis dari nama tempat dan tidak diambil dari layanan geocoding. Hanya **Jomblang Cave** yang dicocokkan dengan sumber web
> (status *Terverifikasi*). Koordinat lainnya adalah **perkiraan** dari pengetahuan umum tentang lokasi tersebut dan diberi status *Perkiraan - belum diverifikasi*.
> Tiga di antaranya (*Goa Cina Beach, Khayangan Reflexology & Massage, Kalibiru National Park*) berstatus *Perkiraan kasar*, karena alamat sumber hanya nama wilayah.
> Kolom `tipe_koordinat` membedakan **titik lokasi** dari **titik representatif** (pantai, kawasan, jalan, atau kota). Cocokkan dengan Google Maps lalu perbarui CSV; status berubah di kartu secara otomatis
> bila Anda mengisi `status_koordinat` dengan kata awal "Terverifikasi".

**Foto.** Tidak ada foto yang disertakan dan tidak ada foto acak. Kartu destinasi memakai `assets/images/<slug-atraksi>.jpg` (slug = nama atraksi huruf kecil dengan tanda hubung, mis. `kuta-beach-bali.jpg`)
atau `photo_file` pada CSV. Untuk mengunduh foto dari Wikipedia/Wikimedia sekali saja di komputer Anda:

```powershell
python scripts/fetch_photos.py
```

Skrip mencetak artikel yang dipilih untuk tiap atraksi dan mencatat sumbernya di `assets/images/credits.csv`. **Periksa kecocokan foto**; hapus yang salah dan perbaiki `wikipedia_title` lalu jalankan lagi.
Lisensi mengikuti halaman sumber; cantumkan atribusi bila dashboard dipublikasikan. Atraksi tanpa foto menampilkan placeholder.

Klik marker untuk membuka kartu (foto, rating, jumlah transaksi, alamat, status koordinat); bisa juga memilih dari daftar. Peta dapat di-zoom dan digeser; peta dasar memerlukan internet.

## Struktur

```
app.py                       # entry point, navigasi sidebar
data/                        # data + attraction_locations.csv
pages/                       # overview, local_tourist, international_tourist, tourism_analysis, insights
utils/
  config.py                  # konstanta (tahun pandemi, α, palet)
  data_loader.py             # pembacaan data + pesan galat informatif
  data_processing.py         # ringkasan tahunan, periode, bulanan, raw vs cleaned
  statistical_analysis.py    # Spearman, Chi-Square, Cramér's V, Pareto/Gini/HHI
  visualization.py           # gaya Plotly
  map_utils.py               # peta PyDeck + kartu destinasi
  tourist_page.py            # isi bersama Local/International
  ui.py                      # CSS, animasi, navigasi
assets/                      # logo.png, images/ (foto destinasi)
scripts/                     # make_sample_data.py, fetch_photos.py
```

## Yang berubah dibanding versi sebelumnya
Halaman Predictive Modeling, Segmentation (PCA/klaster negara), dan Geographic Explorer bertingkat tidak lagi menjadi halaman terpisah karena struktur baru
memiliki lima halaman. Isinya dipertahankan sebagian: peta negara asal dan pasar asal × destinasi ada di International Tourist, sedangkan ringkasan temuan model dan klaster
dari notebook ada di kotak *Temuan tambahan dari notebook* pada halaman Insights (angka disalin dari notebook, tidak dihitung ulang).

## Pemecahan masalah
- *Peta kosong atau abu-abu*: butuh internet untuk peta dasar.
- *"Data belum dapat dimuat"*: periksa nama file (`data_tourism_final.xlsx`) dan folder `data\`.
- *Nama kolom berbeda*: pesan galat menyebut kolom yang kurang dan kolom yang tersedia.
- *Kartu destinasi tanpa foto*: lihat bagian Foto di atas.
