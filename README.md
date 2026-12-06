<div align="left">

# Deteksi Trafik Kapal Koridor Masalembo

**Deteksi kapal pada citra Sentinel-1 GRD dengan CFAR, morfologi, fitur bentuk, dan konfirmasi VH — Laut Jawa, Juli–Desember 2026.**

![Python](https://img.shields.io/badge/Python-fed001?style=for-the-badge&logo=python&logoColor=1a1a00)
![Jupyter](https://img.shields.io/badge/Jupyter-2d2d2d?style=for-the-badge&logo=jupyter&logoColor=fed001)
![NumPy](https://img.shields.io/badge/NumPy-fed001?style=for-the-badge&logo=numpy&logoColor=1a1a00)
![SciPy](https://img.shields.io/badge/SciPy-2d2d2d?style=for-the-badge&logo=scipy&logoColor=fed001)
![scikit--image](https://img.shields.io/badge/scikit--image-fed001?style=for-the-badge&logo=python&logoColor=1a1a00)
![Rasterio](https://img.shields.io/badge/Rasterio-2d2d2d?style=for-the-badge&logo=gdal&logoColor=fed001)
![scikit--learn](https://img.shields.io/badge/scikit--learn-2d2d2d?style=for-the-badge&logo=scikitlearn&logoColor=fed001)
![Copernicus](https://img.shields.io/badge/Copernicus-fed001?style=for-the-badge&logo=esa&logoColor=1a1a00)

</div>

## Preview

<p align="center">
  <img src="results/maps/peta_akhir.png" width="48%" alt="Peta akhir trafik kapal" />
  <img src="results/figures/05_metrik_per_tahap.png" width="48%" alt="Metrik per tahap pipeline" />
</p>

> Kiri: 32 kapal dari 12 akuisisi dengan kerapatan kernel 1 km. Kanan: precision, recall, dan F1 tiap tahap pipeline.

## Features

- **Data asli Sentinel-1:** 12 tanggal IW GRDH VV+VH — sigma0 linear, UTM 50S, piksel 10 m, AOI 20 × 20 km di laut terbuka.
- **CFAR buatan sendiri:** CA-CFAR model Gamma (ENL 3,7, Pfa 1e-6) — dibandingkan dengan Otsu sebagai baseline ambang global.
- **Fitur fisik per objek:** panjang, luas, rasio sumbu, kontras VV/VH, dan GLCM — semua dalam meter dan dB.
- **Konfirmasi VH:** objek dipertahankan hanya bila juga target CFAR di kanal VH — menghapus 57 dari 59 alarm palsu berlabel, dengan harga 3 kapal ber-VH lemah ikut tertolak.
- **Evaluasi terhadap kebenaran dasar manual:** 295 titik pada 12 tanggal — F1 0,89 pada set pengembangan dan 0,95 pada set uji terpisah.
- **Eksperimen ML (opsional):** regresi logistik dan random forest pada fitur objek, dibandingkan dengan aturan VH tanpa pelatihan.

## Installation

```bash
git clone https://github.com/muhammadzaini213/Ship-Traffic   # 1. ambil repository
cd Ship-Traffic                                              # 2. masuk ke folder proyek
python -m venv .venv                                         # 3. buat virtual environment
source .venv/bin/activate                                    # 4. aktifkan environment
pip install -r requirements.txt                              # 5. pasang pustaka
```

> Google Colab: buka `notebooks/00_masalembo_ship_traffic.ipynb` (seluruh tahap dalam satu notebook) atau notebook terpisah 01–06. Sel pertama mendeteksi Colab, me-mount Drive, dan memasang pustaka. Data: buka folder Drive kelompok (tautan di bagian Usage, akun institusi), tambahkan pintasannya ke MyDrive, lalu isi nama folder itu di sel Pengaturan. Cukup folder `raw/`; notebook 02 membuat `processed/` di folder yang sama, jadi perlu akses Editor.

## Usage

### Unduh citra

```bash
python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20   # 1. AOI kelompok (sudah ada di repo)
python scripts/s1_download.py search       # 2. isi data/scene_table.csv dari katalog CDSE (tanpa login)
cp .env.example .env                       # 3. isi CDSE_CLIENT_ID dan CDSE_CLIENT_SECRET
python scripts/s1_download.py download     # 4. unduh potongan AOI per tanggal ke data/raw/
```

> Anggota kelompok **tidak perlu mengunduh ulang**: `aoi/aoi.geojson` sudah ada di repo, dan citra cukup disalin dari `raw/` di `Ship-Traffic-dataset.zip` ke `data/raw/`. Pastikan `data/raw/` berisi citra AOI kelompok, bukan unduhan lama dari AOI lain.
>
> GeoTIFF mentah tidak masuk Git. Salinan dataset: [folder Google Drive](https://drive.google.com/drive/folders/12A_iHhy28JFPORsoAK2LcWTwFo-6Ot0b) (akses terbatas akun institusi).

### Jalankan pipeline

```bash
jupyter lab                                # 1. buka Jupyter
# notebooks/01_eksplorasi.ipynb            # 2. eksplorasi citra dan pemilihan AOI
# notebooks/02_prapemrosesan.ipynb         # 3. dB, mask, filter speckle -> data/processed/
# notebooks/03_segmentasi.ipynb            # 4. Otsu vs CFAR, morfologi, raster label
# notebooks/04_fitur.ipynb                 # 5. tabel fitur dan konfirmasi VH
# notebooks/05_evaluasi.ipynb              # 6. metrik, density map, peta akhir
# notebooks/06_ml_eksperimen.ipynb         # 7. (opsional) klasifikasi objek dengan ML
```

> Jalankan notebook berurutan — tiap notebook membaca keluaran notebook sebelumnya.

### Pelabelan kebenaran dasar

```bash
python scripts/labeling_server.py --labeler "Nama" --dates 20260712 20260724   # 1. pelabel pertama
python scripts/labeling_server.py --labeler "Nama" --csv ground_truth/ground_truth_nama.csv \
    --progress ground_truth/labeling_progress_nama.json                        # 2. pelabel kedua (buta, berkas terpisah)
# buka http://127.0.0.1:8765                                                   # 3. pindai 25 petak per tanggal
python scripts/kesepakatan_pelabel.py ground_truth/ground_truth_athif.csv ground_truth/ground_truth_terra.csv  # 4. kesepakatan + cek AOI
```

> Pemeriksaan silang buta oleh dua pelabel lain: Athif 26 kapal sama dari 33 dan 26 (kesepakatan positif 0,88), Terra 25 kapal yang semuanya cocok dengan label utama (0,85). Tidak ada kapal yang dilabel bukan_kapal oleh pelabel lain. Rincian di `ground_truth/README.md`.

> Panel kedua di samping VV menampilkan data mentah yang sama sebagai VV berwarna, VH, atau komposit VV/VH. Hasil detektor tidak pernah ditampilkan.

### Tes

```bash
PYTHONPATH=. python -m unittest discover -s tests -p "test_*.py" -v   # 1. uji CFAR dan Otsu
```

## Pipeline

| Tahap | Notebook | Keluaran |
|---|---|---|
| Eksplorasi | `01_eksplorasi.ipynb` | statistik kanal, kandidat target, parameter awal |
| Prapemrosesan | `02_prapemrosesan.ipynb` | `S1_*_VV_prep.tif`, `mask_analisis.tif`, perbandingan Lee vs median |
| Segmentasi | `03_segmentasi.ipynb` | `S1_*_VV_label.tif`, `03_deteksi.csv`, sensitivitas Pfa/jendela |
| Fitur | `04_fitur.ipynb` | `04_fitur_objek.csv`, `04_seleksi_fitur.csv` |
| Evaluasi | `05_evaluasi.ipynb` | `05_metrik_per_tahap.csv`, `05_metrik_per_set.csv`, density map, `peta_akhir.png`, `05_kapal_final.geojson` |
| Eksperimen ML | `06_ml_eksperimen.ipynb` | `06_perbandingan_model.csv`, `06_kepentingan_fitur.csv` |

## Parameter

| Parameter | Nilai | Alasan |
|---|---|---|
| `CFAR_GUARD_SIZE_PX` | 10 (kotak 21 px) | lebih besar dari kapal terpanjang pada citra |
| `CFAR_WINDOW_SIZE_PX` | 42 (kotak 85 px) | cukup sampel laut untuk estimasi latar |
| `CFAR_PFA` | 1e-6 | ambang 7,5 dB di atas latar lokal |
| `CFAR_ENL` | 3,7 | estimasi ENL citra mentah (tahap 02) |
| `CLOSING_RADIUS_PX` / `MIN_OBJECT_PX` | 1 / 5 | menyatukan fragmen kapal, membuang speckle |
| `VH_CONFIRM_PFA` | 1e-6 | ambang VH sama dengan detektor, tidak di-tuning dari label |
| `MATCH_TOL_PX` | 10 (100 m) | jauh di atas resolusi, jauh di bawah jarak pasangan kapal (≈383 m) |

> Semua parameter tercatat di `src/config.py`. Seed acak `RANDOM_SEED = 42`.

## Results

| Tahap | Deteksi | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| Otsu | 105 275 | 9 | 105 266 | 24 | 0,00 | 0,27 | 0,00 |
| CFAR mentah | 1 592 | 33 | 1 558 | 0 | 0,02 | 1,00 | 0,04 |
| CFAR + morfologi | 92 | 32 | 59 | 1 | 0,35 | 0,97 | 0,52 |
| + konfirmasi VH | 32 | 29 | 2 | 4 | 0,94 | 0,88 | 0,91 |

> Evaluasi per objek pada 12 tanggal berlabel. Rerata trafik 2,7 kapal per akuisisi — 0,72 deteksi per 100 km² per akuisisi.

| Tahap akhir | Tanggal | Kapal | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| Set pengembangan | 6 | 24 | 20 | 1 | 4 | 0,95 | 0,83 | 0,89 |
| Set uji terpisah | 6 | 9 | 9 | 1 | 0 | 0,90 | 1,00 | 0,95 |

> Set uji dilabel setelah pipeline dibekukan. Sisa kesalahan: 2 FP berupa potongan kapal panjang yang terbelah; 3 FN kapal ber-VH lemah yang ditolak konfirmasi VH (dua di tanggal laut tenang 2026-12-03); 1 FN *target masking* di dekat kapal sangat terang.

## Project structure

```text
Ship-Traffic/
├── aoi/aoi.geojson                  # batas AOI 20 x 20 km (EPSG:4326)
├── data/
│   ├── scene_table.csv              # 12 scene Sentinel-1 yang dipakai
│   ├── raw/                         # GeoTIFF mentah VV/VH (tidak masuk Git)
│   └── processed/                   # keluaran notebook 02-03 (tidak masuk Git)
├── ground_truth/
│   ├── ground_truth.csv             # 295 titik manual: kapal / bukan_kapal / ragu
│   ├── ground_truth_athif.csv       # pelabelan buta pemeriksa silang (kesepakatan positif 0,88)
│   ├── ground_truth_terra.csv       # pelabelan buta pemeriksa silang kedua (kesepakatan positif 0,85)
│   └── README.md                    # pedoman pelabelan
├── notebooks/                       # alur kerja 01-06 + 00 (semua tahap dalam satu notebook)
├── scripts/
│   ├── make_aoi.py                  # pembuat AOI persegi UTM
│   ├── s1_download.py               # pencarian katalog dan unduhan CDSE
│   ├── cari_aoi_ramai.py            # penyaringan AOI terpadat
│   ├── labeling_server.py           # alat pelabelan berbasis browser
│   └── kesepakatan_pelabel.py       # kesepakatan antar-pelabel dan cek AOI
├── src/
│   ├── cfar.py                      # CA-CFAR (implementasi mahasiswa)
│   ├── otsu.py                      # Otsu (implementasi mahasiswa)
│   ├── preprocess.py                # dB, ENL, filter Lee, mask
│   ├── morphology.py                # opening, closing, komponen terhubung
│   ├── features.py                  # fitur bentuk, kontras VV/VH, GLCM
│   ├── metrics.py                   # pencocokan titik dan metrik objek
│   └── config.py                    # seluruh parameter
├── tests/                           # uji unit CFAR dan Otsu
├── results/                         # figures/, tables/, maps/
└── docs/
    ├── user-guide/                  # Buku Panduan (PDF): cara menjalankan proyek
    ├── proses/                      # Proses dan Alasan (PDF): setiap tahap dan alasan pemilihannya
    ├── laporan.md                   # draf laporan tertulis (sumber PDF 4–6 halaman)
    └── *.md                         # proposal, log kontribusi, pengungkapan AI, atribusi
```

> Algoritma inti Otsu dan CFAR ditulis sendiri oleh mahasiswa di `src/otsu.py` dan `src/cfar.py`.

## Team

**Kelompok 9B**

| Anggota | NIM |
|---|---|
| Muhammad Athif Azzaky | 11231052 |
| Muhammad Zaini | 11241064 |
| Terrano Jazil Fadiatmoko | 11241082 |

> Tugas Besar Pengolahan Citra Digital, Institut Teknologi Kalimantan, Gasal 2026/2027 — tema 5, trafik kapal.

## License

Kode untuk keperluan akademik mata kuliah Pengolahan Citra Digital ITK. Data citra mengikuti lisensi terbuka Copernicus:

"Contains modified Copernicus Sentinel data 2026"

## Privacy

> Kredensial CDSE disimpan di `.env` lokal dan diabaikan Git — jangan pernah meng-commit berkas itu.

## Connect

[![GitHub](https://img.shields.io/badge/GitHub-fed001?style=for-the-badge&logo=github&logoColor=1a1a00)](https://github.com/muhammadzaini213/Ship-Traffic)
[![Copernicus](https://img.shields.io/badge/Copernicus-2d2d2d?style=for-the-badge&logo=esa&logoColor=fed001)](https://dataspace.copernicus.eu)
