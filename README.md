<div align="left">

# Deteksi Trafik Kapal Koridor Masalembo

**Deteksi kapal pada citra Sentinel-1 GRD dengan CFAR, morfologi, fitur bentuk, dan konfirmasi VH — Laut Jawa, Juli–Desember 2026.**

![Python](https://img.shields.io/badge/Python-fed001?style=for-the-badge&logo=python&logoColor=1a1a00)
![Jupyter](https://img.shields.io/badge/Jupyter-2d2d2d?style=for-the-badge&logo=jupyter&logoColor=fed001)
![NumPy](https://img.shields.io/badge/NumPy-fed001?style=for-the-badge&logo=numpy&logoColor=1a1a00)
![SciPy](https://img.shields.io/badge/SciPy-2d2d2d?style=for-the-badge&logo=scipy&logoColor=fed001)
![scikit--image](https://img.shields.io/badge/scikit--image-fed001?style=for-the-badge&logo=python&logoColor=1a1a00)
![Rasterio](https://img.shields.io/badge/Rasterio-2d2d2d?style=for-the-badge&logo=gdal&logoColor=fed001)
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
- **Konfirmasi VH:** objek dipertahankan hanya bila juga target CFAR di kanal VH — menghapus 50 dari 50 alarm palsu berlabel.
- **Evaluasi terhadap kebenaran dasar manual:** 146 titik pada 6 tanggal — precision, recall, dan F1 sebesar 0,95 pada tahap akhir.

## Installation

```bash
git clone https://github.com/muhammadzaini213/Ship-Traffic   # 1. ambil repository
cd Ship-Traffic                                              # 2. masuk ke folder proyek
python -m venv .venv                                         # 3. buat virtual environment
source .venv/bin/activate                                    # 4. aktifkan environment
pip install -r requirements.txt                              # 5. pasang pustaka
```

> Google Colab: buka notebook di `notebooks/`, sel pertama mendeteksi Colab, me-mount Drive, dan memasang pustaka.

## Usage

### Unduh citra

```bash
python scripts/make_aoi.py                 # 1. buat aoi/aoi.geojson (20 x 20 km)
python scripts/s1_download.py search       # 2. isi data/scene_table.csv dari katalog CDSE (tanpa login)
cp .env.example .env                       # 3. isi CDSE_CLIENT_ID dan CDSE_CLIENT_SECRET
python scripts/s1_download.py download     # 4. unduh potongan AOI per tanggal ke data/raw/
```

> GeoTIFF mentah tidak masuk Git. Salinan dataset: `TODO_TAUTAN_GOOGLE_DRIVE_DATASET`.

### Jalankan pipeline

```bash
jupyter lab                                # 1. buka Jupyter
# notebooks/01_eksplorasi.ipynb            # 2. eksplorasi citra dan pemilihan AOI
# notebooks/02_prapemrosesan.ipynb         # 3. dB, mask, filter speckle -> data/processed/
# notebooks/03_segmentasi.ipynb            # 4. Otsu vs CFAR, morfologi, raster label
# notebooks/04_fitur.ipynb                 # 5. tabel fitur dan konfirmasi VH
# notebooks/05_evaluasi.ipynb              # 6. metrik, density map, peta akhir
```

> Jalankan notebook berurutan — tiap notebook membaca keluaran notebook sebelumnya.

### Pelabelan kebenaran dasar

```bash
python scripts/labeling_server.py --labeler "Nama" --dates 20260712 20260724   # 1. pelabel pertama
python scripts/labeling_server.py --labeler "Nama" --review                    # 2. pemeriksa silang
# buka http://127.0.0.1:8765                                                   # 3. pindai 25 petak per tanggal
```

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
| Evaluasi | `05_evaluasi.ipynb` | `05_metrik_per_tahap.csv`, density map, `peta_akhir.png`, `05_kapal_final.geojson` |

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
| Otsu | 60 171 | 5 | 60 164 | 14 | 0,00 | 0,26 | 0,00 |
| CFAR mentah | 978 | 19 | 955 | 0 | 0,02 | 1,00 | 0,04 |
| CFAR + morfologi | 73 | 18 | 51 | 1 | 0,26 | 0,95 | 0,41 |
| + konfirmasi VH | 22 | 18 | 1 | 1 | 0,95 | 0,95 | 0,95 |

> Evaluasi per objek pada 6 tanggal berlabel. Rerata trafik 2,7 kapal per akuisisi — 0,72 deteksi per 100 km² per akuisisi.

## Project structure

```text
Ship-Traffic/
├── aoi/aoi.geojson                  # batas AOI 20 x 20 km (EPSG:4326)
├── data/
│   ├── scene_table.csv              # 12 scene Sentinel-1 yang dipakai
│   ├── raw/                         # GeoTIFF mentah VV/VH (tidak masuk Git)
│   └── processed/                   # keluaran notebook 02-03 (tidak masuk Git)
├── ground_truth/
│   ├── ground_truth.csv             # 146 titik manual: kapal / bukan_kapal / ragu
│   └── README.md                    # pedoman pelabelan
├── notebooks/                       # alur kerja 01-05
├── scripts/
│   ├── make_aoi.py                  # pembuat AOI persegi UTM
│   ├── s1_download.py               # pencarian katalog dan unduhan CDSE
│   ├── cari_aoi_ramai.py            # penyaringan AOI terpadat
│   └── labeling_server.py           # alat pelabelan berbasis browser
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
└── docs/                            # proposal, log kontribusi, pengungkapan AI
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
