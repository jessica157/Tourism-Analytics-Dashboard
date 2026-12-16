# Folder data

Letakkan di folder ini:

| File | Fungsi |
|---|---|
| `data_tourism_final.xlsx` | Data hasil cleaning. **Sumber utama semua analisis.** |
| `data_tourism.xlsx` | Data gabungan awal (raw). Hanya untuk membandingkan sebelum dan sesudah cleaning. |
| `attraction_locations.csv` | Koordinat 30 destinasi untuk peta (sudah disertakan; periksa kolom `status_koordinat`). |

Kolom wajib pada `data_tourism_final.xlsx`: `UserId, VisitYear, VisitMonth, Rating, Attraction, AttractionType, Country, VisitMode`.
Kolom lain yang dipakai bila ada: `TransactionId, Continent (atau Contenent), Region, Destinasi, GrupAtraksi, Asal, Tinggi, AttractionAddress, AttractionCityId`.
Folder lain dapat dipakai lewat variabel lingkungan `TOURISM_DATA_DIR`.
