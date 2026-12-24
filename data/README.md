# Image Data

Raw GeoTIFFs are stored on Google Drive, **not** in the Git repository:

[Dataset folder on Google Drive](https://drive.google.com/drive/folders/12A_iHhy28JFPORsoAK2LcWTwFo-6Ot0b) (access limited to institutional accounts; sign in with a campus account).

The project uses 12 dates of Sentinel-1 GRD images (IW, VV and VH polarisation). File naming:

```text
S1_YYYYMMDD_VV.tif
S1_YYYYMMDD_VH.tif
```

Each scene is also listed in `scene_table.csv`. Do not add GeoTIFF files to Git; files under `data/raw/` are ignored by `.gitignore`.

## How to Download (automatic)

These steps are only for starting from scratch. Group members only need to copy `raw/` from the group's Drive folder (see below) to `data/raw/`;
the correct `aoi/aoi.geojson` is already in the repo and should not be recreated. Check with
`python -c "import rasterio; print(rasterio.open('data/raw/S1_20260712_VV.tif').bounds)"`: the result must be
`left=219260, bottom=9412920, right=239260, top=9432920`.

```bash
python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20   # the group's AOI (already in the repo)
python scripts/s1_download.py search       # fill scene_table.csv from the CDSE catalogue (no login)
cp .env.example .env                       # then fill in CDSE_CLIENT_ID and CDSE_CLIENT_SECRET
python scripts/s1_download.py download     # download the AOI crop per date
```

Each date yields `S1_YYYYMMDD_VV.tif` and `S1_YYYYMMDD_VH.tif`: linear sigma0 (float32), EPSG:32750, 10 m pixels, NaN outside coverage.

## Dataset Copy on Google Drive

The group's Drive folder (link above) contains `raw/` (24 VV/VH GeoTIFFs from 12 dates). Its contents are byte-for-byte identical
to `raw/` in `Ship-Traffic-dataset.zip` (±640 MB, which also contains `processed/` and `BACA_SAYA.txt`).

- **Local:** download `raw/` (or the zip), copy its contents to `data/raw/`, then run the bounds check above.
- **Colab:** open the folder with an institutional account, right-click → *Organize* → *Add shortcut* to MyDrive, then replace
  `TODO_DRIVE_DATA_FOLDER` in the notebook setup cell with that folder's name. `raw/` is enough; notebooks 02–03 create
  `processed/` in the same folder, so the account that runs them needs Editor access. With Viewer access, copy
  `raw/` to your own Drive and use the name of that copy.
