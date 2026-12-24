<div align="left">

# Masalembo Corridor Ship Traffic Detection

**Finding ships in Sentinel-1 GRD radar images with CFAR, morphology, shape features, and VH confirmation. Java Sea, July–December 2026.**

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
  <img src="results/maps/peta_akhir.png" width="48%" alt="Final ship traffic map" />
  <img src="results/figures/05_metrik_per_tahap.png" width="48%" alt="Metrics per pipeline stage" />
</p>

> Left: 32 ships from 12 acquisitions with a 1 km kernel density. Right: precision, recall, and F1 of each pipeline stage.

## Features

- **Real Sentinel-1 data:** 12 dates of IW GRDH VV+VH, linear sigma0, UTM 50S, 10 m pixels, 20 × 20 km AOI in the open sea.
- **Our own CFAR:** CA-CFAR with a Gamma model (ENL 3.7, Pfa 1e-6), compared with Otsu as the global-threshold baseline.
- **Physical features per object:** length, area, axis ratio, VV/VH contrast, and GLCM texture, with sizes in metres and contrast in dB.
- **VH confirmation:** an object is kept only if it is also a CFAR target in the VH channel. This removes 57 of 59 labelled false alarms, at the cost of 3 ships with weak VH.
- **Evaluation against manual ground truth:** 295 points on 12 dates. F1 is 0.89 on the development set and 0.95 on the separate test set.
- **ML experiment (optional):** logistic regression and random forest on the object features, compared with the VH rule, which needs no training.

## Installation

```bash
git clone https://github.com/muhammadzaini213/Ship-Traffic   # 1. get the repository
cd Ship-Traffic                                              # 2. enter the project folder
python -m venv .venv                                         # 3. create a virtual environment
source .venv/bin/activate                                    # 4. activate it
pip install -r requirements.txt                              # 5. install the libraries
```

> Google Colab: open `notebooks/00_masalembo_ship_traffic.ipynb` (every stage in one notebook) or the separate notebooks 01–06. The first cell detects Colab, mounts Drive, and installs the libraries. Data: open the group's Drive folder (link under Usage, institutional account), add a shortcut to MyDrive, then enter that folder name in the settings cell. Only the `raw/` folder is needed; notebook 02 creates `processed/` in the same folder, so you need Editor access.

## Usage

### Download the images

```bash
python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20   # 1. the group's AOI (already in the repo)
python scripts/s1_download.py search       # 2. fill data/scene_table.csv from the CDSE catalogue (no login)
cp .env.example .env                       # 3. fill in CDSE_CLIENT_ID and CDSE_CLIENT_SECRET
python scripts/s1_download.py download     # 4. download the AOI crop of each date to data/raw/
```

> Group members **do not need to download again**: `aoi/aoi.geojson` is already in the repo, and the images can be copied from `raw/` in `Ship-Traffic-dataset.zip` to `data/raw/`. Make sure `data/raw/` holds images of the group's AOI, not old downloads of another AOI.
>
> Raw GeoTIFFs are not in Git. Dataset copy: [Google Drive folder](https://drive.google.com/drive/folders/12A_iHhy28JFPORsoAK2LcWTwFo-6Ot0b) (restricted to institutional accounts).

### Run the pipeline

```bash
jupyter lab                                # 1. open Jupyter
# notebooks/01_eksplorasi.ipynb            # 2. image exploration and AOI choice
# notebooks/02_prapemrosesan.ipynb         # 3. dB, mask, speckle filter -> data/processed/
# notebooks/03_segmentasi.ipynb            # 4. Otsu vs CFAR, morphology, label rasters
# notebooks/04_fitur.ipynb                 # 5. feature table and VH confirmation
# notebooks/05_evaluasi.ipynb              # 6. metrics, density map, final map
# notebooks/06_ml_eksperimen.ipynb         # 7. (optional) object classification with ML
```

> Run the notebooks in order: each one reads the output of the previous one.

### Label the ground truth

```bash
python scripts/labeling_server.py --labeler "Name" --dates 20260712 20260724   # 1. first labeller
python scripts/labeling_server.py --labeler "Name" --csv ground_truth/ground_truth_name.csv \
    --progress ground_truth/labeling_progress_name.json                        # 2. second labeller (blind, separate file)
# buka http://127.0.0.1:8765                                                   # 3. scan 25 tiles per date
python scripts/kesepakatan_pelabel.py ground_truth/ground_truth_athif.csv ground_truth/ground_truth_terra.csv  # 4. agreement + AOI check
```

> Blind cross-check by two other labellers: Athif shares 26 ships out of 33 and 26 (positive agreement 0.88), and all 25 of Terra's ships match the main labels (0.85). No ship was labelled `bukan_kapal` (not a ship) by another labeller. Details are in `ground_truth/README.md`.

> The second panel next to VV shows the same raw data as coloured VV, VH, or a VV/VH composite. Detector results are never shown.

### Tests

```bash
PYTHONPATH=. python -m unittest discover -s tests -p "test_*.py" -v   # 1. test CFAR and Otsu
```

## Pipeline

| Stage | Notebook | Output |
|---|---|---|
| Exploration | `01_eksplorasi.ipynb` | channel statistics, target candidates, initial parameters |
| Preprocessing | `02_prapemrosesan.ipynb` | `S1_*_VV_prep.tif`, `mask_analisis.tif`, Lee vs median comparison |
| Segmentation | `03_segmentasi.ipynb` | `S1_*_VV_label.tif`, `03_deteksi.csv`, Pfa/window sensitivity |
| Features | `04_fitur.ipynb` | `04_fitur_objek.csv`, `04_seleksi_fitur.csv` |
| Evaluation | `05_evaluasi.ipynb` | `05_metrik_per_tahap.csv`, `05_metrik_per_set.csv`, density map, `peta_akhir.png`, `05_kapal_final.geojson` |
| ML experiment | `06_ml_eksperimen.ipynb` | `06_perbandingan_model.csv`, `06_kepentingan_fitur.csv` |

## Parameter

| Parameter | Value | Reason |
|---|---|---|
| `CFAR_GUARD_SIZE_PX` | 10 (21 px box) | larger than the longest ship in the images |
| `CFAR_WINDOW_SIZE_PX` | 42 (85 px box) | enough sea samples to estimate the background |
| `CFAR_PFA` | 1e-6 | threshold 7.5 dB above the local background |
| `CFAR_ENL` | 3.7 | ENL estimated from the raw images (stage 02) |
| `CLOSING_RADIUS_PX` / `MIN_OBJECT_PX` | 1 / 5 | joins ship fragments, drops speckle |
| `VH_CONFIRM_PFA` | 1e-6 | same VH threshold as the detector, not tuned on the labels |
| `MATCH_TOL_PX` | 10 (100 m) | well above the resolution, well below the distance between ship pairs (≈383 m) |

> All parameters are recorded in `src/config.py`. Random seed: `RANDOM_SEED = 42`.

## Results

| Stage | Detections | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| Otsu | 105,275 | 9 | 105,266 | 24 | 0.00 | 0.27 | 0.00 |
| Raw CFAR | 1,592 | 33 | 1,558 | 0 | 0.02 | 1.00 | 0.04 |
| CFAR + morphology | 92 | 32 | 59 | 1 | 0.35 | 0.97 | 0.52 |
| + VH confirmation | 32 | 29 | 2 | 4 | 0.94 | 0.88 | 0.91 |

> Object-level evaluation on 12 labelled dates. Mean traffic is 2.7 ships per acquisition, or 0.72 detections per 100 km² per acquisition.

| Final stage | Dates | Ships | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| Development set | 6 | 24 | 20 | 1 | 4 | 0.95 | 0.83 | 0.89 |
| Separate test set | 6 | 9 | 9 | 1 | 0 | 0.90 | 1.00 | 0.95 |

> The test set was labelled after the pipeline was frozen. Remaining errors: 2 FP are pieces of long ships that were split; 3 FN are ships with weak VH rejected by VH confirmation (two on the calm-sea date 2026-12-03); 1 FN is *target masking* next to a very bright ship.

## Project structure

```text
Ship-Traffic/
├── aoi/aoi.geojson                  # 20 x 20 km AOI boundary (EPSG:4326)
├── data/
│   ├── scene_table.csv              # the 12 Sentinel-1 scenes used
│   ├── raw/                         # raw VV/VH GeoTIFFs (not in Git)
│   └── processed/                   # output of notebooks 02-03 (not in Git)
├── ground_truth/
│   ├── ground_truth.csv             # 295 manual points: kapal / bukan_kapal / ragu
│   ├── ground_truth_athif.csv       # blind cross-check labels (positive agreement 0.88)
│   ├── ground_truth_terra.csv       # second blind cross-check labels (positive agreement 0.85)
│   └── README.md                    # labelling guidelines
├── notebooks/                       # workflow 01-06 + 00 (every stage in one notebook)
├── scripts/
│   ├── make_aoi.py                  # builds a square UTM AOI
│   ├── s1_download.py               # CDSE catalogue search and download
│   ├── cari_aoi_ramai.py            # finds the busiest AOI
│   ├── labeling_server.py           # browser-based labelling tool
│   ├── kesepakatan_pelabel.py       # labeller agreement and AOI check
│   ├── build_split_ship_figures.py  # figures of long ships split into two objects
│   └── build_hero_image.py          # radar picture and markers for the website hero
├── src/
│   ├── cfar.py                      # CA-CFAR (written by the students)
│   ├── otsu.py                      # Otsu (written by the students)
│   ├── preprocess.py                # dB, ENL, Lee filter, mask
│   ├── morphology.py                # opening, closing, connected components
│   ├── features.py                  # shape features, VV/VH contrast, GLCM
│   ├── metrics.py                   # point matching and object metrics
│   └── config.py                    # all parameters
├── tests/                           # CFAR and Otsu unit tests
├── results/                         # figures/, tables/, maps/
├── site/                            # project website (GitHub Pages)
└── docs/
    ├── user-guide/                  # User Guide (PDF, in Indonesian): how to run the project
    ├── proses/                      # Process and Rationale (PDF, in Indonesian): every stage and why
    ├── laporan.md                   # written report draft (source of the 4–6 page PDF)
    └── *.md                         # proposal, contribution log, AI disclosure, attribution
```

> The core Otsu and CFAR algorithms were written by the students in `src/otsu.py` and `src/cfar.py`.

### Indonesian names in the data

File names, column names, and label values keep their original Indonesian spelling, because the notebooks, scripts, and saved labels depend on them.

| Name | Meaning |
|---|---|
| `kapal` / `bukan_kapal` / `ragu` | ship / not a ship / uncertain |
| `tidak_dilabel` | unlabelled |
| `pengembangan` / `uji` | development set / test set |
| `tanggal`, `tahap`, `deteksi` | date, stage, detections |
| `lolos_vh`, `kelas` | passed VH confirmation, class |
| `laut_sangat_tenang` | very calm sea |

## Team

**Group 9B**

| Member | Student ID |
|---|---|
| Muhammad Athif Azzaky | 11231052 |
| Muhammad Zaini | 11241064 |
| Terrano Jazil Fadiatmoko | 11241082 |

> Digital Image Processing final project, Institut Teknologi Kalimantan, odd semester 2026/2027. Theme 5: ship traffic.

## License

The code is for academic use in the ITK Digital Image Processing course. The image data follows the open Copernicus licence:

"Contains modified Copernicus Sentinel data 2026"

## Privacy

> CDSE credentials are kept in a local `.env` that Git ignores. Never commit that file.

## Connect

[![GitHub](https://img.shields.io/badge/GitHub-fed001?style=for-the-badge&logo=github&logoColor=1a1a00)](https://github.com/muhammadzaini213/Ship-Traffic)
[![Copernicus](https://img.shields.io/badge/Copernicus-2d2d2d?style=for-the-badge&logo=esa&logoColor=fed001)](https://dataspace.copernicus.eu)
