# Data citra

GeoTIFF mentah disimpan pada Google Drive, **bukan** repository Git:

`TODO_TAUTAN_GOOGLE_DRIVE_DATASET`

Proyek memakai 12 tanggal citra Sentinel-1 GRD (IW, polarisasi VV dan VH). Penamaan berkas:

```text
S1_YYYYMMDD_VV.tif
S1_YYYYMMDD_VH.tif
```

Setiap scene juga dicatat pada `scene_table.csv`. Jangan menambahkan berkas GeoTIFF ke Git; berkas di bawah `data/raw/` diabaikan oleh `.gitignore`.

## Cara mengunduh (otomatis)

```bash
python scripts/make_aoi.py                 # buat aoi/aoi.geojson (20x20 km, pusat Masalembo)
python scripts/s1_download.py search       # isi scene_table.csv dari katalog CDSE (tanpa login)
cp .env.example .env                       # lalu isi CDSE_CLIENT_ID dan CDSE_CLIENT_SECRET
python scripts/s1_download.py download     # unduh potongan AOI per tanggal
```

Setiap tanggal menghasilkan `S1_YYYYMMDD_VV.tif` dan `S1_YYYYMMDD_VH.tif`: sigma0 linear (float32), EPSG:32750, piksel 10 m, NaN di luar liputan.

## Salinan dataset di Google Drive

`Ship-Traffic-dataset.zip` (±640 MB) berisi `raw/` (24 GeoTIFF VV/VH dari 12 tanggal), `processed/` (keluaran
notebook 02–03), dan `BACA_SAYA.txt`. Ekstrak ke satu folder di MyDrive, misalnya `MyDrive/Ship-Traffic-data/`, lalu
ganti `TODO_DRIVE_DATA_FOLDER` di sel setup notebook dengan nama folder itu. `processed/` dapat dibuat ulang dengan
menjalankan notebook 02–03, tetapi disertakan agar notebook 04–06 bisa langsung dijalankan.
