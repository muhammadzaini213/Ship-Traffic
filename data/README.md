# Data citra

GeoTIFF mentah disimpan pada Google Drive, **bukan** repository Git:

`TODO_TAUTAN_GOOGLE_DRIVE_DATASET`

Gunakan sekurang-kurangnya tiga tanggal citra Sentinel-1 GRD (IW, polarisasi VV). Penamaan berkas yang diharapkan adalah:

```text
S1_YYYYMMDD_VV.tif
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
