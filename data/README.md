# Data citra

GeoTIFF mentah disimpan pada Google Drive, **bukan** repository Git:

[Folder Google Drive dataset](https://drive.google.com/drive/folders/12A_iHhy28JFPORsoAK2LcWTwFo-6Ot0b) (akses terbatas akun institusi; masuk dengan akun kampus).

Proyek memakai 12 tanggal citra Sentinel-1 GRD (IW, polarisasi VV dan VH). Penamaan berkas:

```text
S1_YYYYMMDD_VV.tif
S1_YYYYMMDD_VH.tif
```

Setiap scene juga dicatat pada `scene_table.csv`. Jangan menambahkan berkas GeoTIFF ke Git; berkas di bawah `data/raw/` diabaikan oleh `.gitignore`.

## Cara mengunduh (otomatis)

Langkah ini hanya untuk mulai dari nol. Anggota kelompok cukup menyalin `raw/` dari folder Drive kelompok (bagian bawah) ke `data/raw/`;
`aoi/aoi.geojson` yang benar sudah ada di repo dan jangan dibuat ulang. Cek dengan
`python -c "import rasterio; print(rasterio.open('data/raw/S1_20260712_VV.tif').bounds)"`: hasilnya harus
`left=219260, bottom=9412920, right=239260, top=9432920`.

```bash
python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20   # AOI kelompok (sudah ada di repo)
python scripts/s1_download.py search       # isi scene_table.csv dari katalog CDSE (tanpa login)
cp .env.example .env                       # lalu isi CDSE_CLIENT_ID dan CDSE_CLIENT_SECRET
python scripts/s1_download.py download     # unduh potongan AOI per tanggal
```

Setiap tanggal menghasilkan `S1_YYYYMMDD_VV.tif` dan `S1_YYYYMMDD_VH.tif`: sigma0 linear (float32), EPSG:32750, piksel 10 m, NaN di luar liputan.

## Salinan dataset di Google Drive

Folder Drive kelompok (tautan di atas) berisi `raw/` (24 GeoTIFF VV/VH dari 12 tanggal). Isinya sama byte demi byte
dengan `raw/` di `Ship-Traffic-dataset.zip` (±640 MB, juga berisi `processed/` dan `BACA_SAYA.txt`).

- **Lokal:** unduh `raw/` (atau zip) lalu salin isinya ke `data/raw/`, kemudian jalankan cek batas di atas.
- **Colab:** buka folder dengan akun institusi, klik kanan → *Organize* → *Add shortcut* ke MyDrive, lalu ganti
  `TODO_DRIVE_DATA_FOLDER` di sel setup notebook dengan nama folder itu. Cukup `raw/`; notebook 02–03 membuat
  `processed/` di folder yang sama, sehingga akun yang menjalankan perlu akses Editor. Dengan akses Viewer, salin
  `raw/` ke Drive sendiri dan pakai nama salinan itu.
