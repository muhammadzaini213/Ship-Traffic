"""Menggabungkan notebook 01-06 menjadi satu notebook lengkap (siap Google Colab).

    python scripts/build_full_notebook.py

Keluaran: notebooks/00_masalembo_ship_traffic.ipynb (tanpa output; jalankan di Colab atau Jupyter).

Notebook terpisah 01-06 tetap menjadi sumber utama. Jalankan ulang skrip ini setelah
mengubah notebook terpisah (misalnya mengisi sel Temuan) agar versi lengkap ikut sinkron.
"""

from pathlib import Path
import re

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebooks"
OUT = NB_DIR / "00_masalembo_ship_traffic.ipynb"
BAGIAN = ["01_eksplorasi", "02_prapemrosesan", "03_segmentasi", "04_fitur", "05_evaluasi", "06_ml_eksperimen"]

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

PEMBUKA = md(r"""# Deteksi Trafik Kapal Koridor Masalembo — Pipeline Lengkap

Notebook ini menjalankan seluruh tahap dalam satu berkas: **akuisisi → eksplorasi → prapemrosesan →
segmentasi → (pelabelan) → fitur → evaluasi, density map, dan peta akhir**, ditambah eksperimen ML opsional.
Isinya sama dengan notebook terpisah `01`–`06` (versi ini dibuat otomatis oleh `scripts/build_full_notebook.py`).

**Kelompok 9B** — Muhammad Athif Azzaky (11231052), Muhammad Zaini (11241064),
Terrano Jazil Fadiatmoko (11241082).

## Cara memakai di Google Colab
1. Atur sel **Pengaturan** di bawah: nama folder Drive dan sumber data.
2. Folder Drive berisi `raw/` (GeoTIFF `S1_YYYYMMDD_VV.tif`, `S1_YYYYMMDD_VH.tif`) dan `processed/` (dibuat otomatis).
3. Bila memilih `SUMBER_DATA = "unduh"`, simpan kredensial CDSE di **Colab Secrets** (ikon kunci di panel kiri)
   dengan nama `CDSE_CLIENT_ID` dan `CDSE_CLIENT_SECRET`, lalu aktifkan akses notebook. Jangan menulis kredensial di sel.
4. Pilih **Runtime → Run all**. Seluruh pipeline memerlukan sekitar 10–20 menit.

Pelabelan kebenaran dasar dilakukan di komputer sendiri dengan `scripts/labeling_server.py` (server web lokal);
notebook ini memakai hasilnya, `ground_truth/ground_truth.csv`, dari repository.

"Contains modified Copernicus Sentinel data 2026"
""")

PENGATURAN = code(r'''
# ==== PENGATURAN (ubah di sini) ==========================================
DRIVE_FOLDER = "TODO_DRIVE_DATA_FOLDER"   # folder di MyDrive yang berisi raw/ dan processed/
SUMBER_DATA = "drive"                    # "drive": GeoTIFF sudah ada di raw/ | "unduh": unduh dari CDSE
# =========================================================================

import os, sys, shutil, subprocess
from pathlib import Path

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
    REPO_DIR = Path("/content/Ship-Traffic")
    if not REPO_DIR.exists():
        os.system("git clone https://github.com/muhammadzaini213/Ship-Traffic /content/Ship-Traffic")
    else:
        os.system(f"git -C {REPO_DIR} pull --ff-only")
    get_ipython().run_line_magic("pip", f"install -q -r {REPO_DIR}/requirements.txt")
    DATA_ROOT = Path("/content/drive/MyDrive") / DRIVE_FOLDER
    RAW_DIR, PROC_DIR = DATA_ROOT / "raw", DATA_ROOT / "processed"
else:
    REPO_DIR = Path.cwd().resolve()
    if REPO_DIR.name == "notebooks":
        REPO_DIR = REPO_DIR.parent
    RAW_DIR, PROC_DIR = REPO_DIR / "data" / "raw", REPO_DIR / "data" / "processed"

for d in (RAW_DIR, PROC_DIR):
    d.mkdir(parents=True, exist_ok=True)
os.chdir(REPO_DIR)
sys.path.insert(0, str(REPO_DIR))
print("IN_COLAB:", IN_COLAB, "| RAW_DIR:", RAW_DIR, "| PROC_DIR:", PROC_DIR)
''')

AKUISISI_MD = md(r"""# Tahap 0: Akuisisi Citra

AOI (`aoi/aoi.geojson`, 20 × 20 km) dan daftar 12 scene (`data/scene_table.csv`) sudah tersimpan di repository,
dibuat dengan:

```bash
python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20
python scripts/s1_download.py search --start 2026-07-01 --end 2026-12-31
```

Sel berikut memeriksa GeoTIFF di `raw/`. Dengan `SUMBER_DATA = "unduh"`, citra yang belum ada diunduh dari
Copernicus Data Space (Sentinel Hub Process API): sigma0 linear VV dan VH, EPSG:32750, piksel 10 m.
""")

AKUISISI = code(r'''
import pandas as pd

scenes = pd.read_csv(REPO_DIR / "data" / "scene_table.csv")
if SUMBER_DATA == "unduh":
    env = dict(os.environ)
    if IN_COLAB:
        from google.colab import userdata          # kredensial dari Colab Secrets, tidak dicetak
        env["CDSE_CLIENT_ID"] = userdata.get("CDSE_CLIENT_ID")
        env["CDSE_CLIENT_SECRET"] = userdata.get("CDSE_CLIENT_SECRET")
    subprocess.run([sys.executable, "scripts/s1_download.py", "download"], cwd=REPO_DIR, env=env, check=True)
    unduhan = REPO_DIR / "data" / "raw"
    if unduhan.resolve() != RAW_DIR.resolve():          # Colab: salin hasil unduhan ke Drive
        for f in unduhan.glob("S1_*.tif"):
            if not (RAW_DIR / f.name).exists():
                shutil.copy2(f, RAW_DIR / f.name)

ada = sorted(p.name for p in RAW_DIR.glob("S1_*_VV.tif"))
print(f"{len(ada)} dari {len(scenes)} tanggal tersedia di {RAW_DIR}")
assert len(ada) >= 3, "Kurang dari 3 tanggal: unggah GeoTIFF ke raw/ atau pakai SUMBER_DATA = 'unduh'."
scenes[["date_utc", "time_utc", "orbit_direction", "polarization", "product_id"]]
''')

PELABELAN_MD = md(r"""# Tahap 3b: Pelabelan Kebenaran Dasar

Kebenaran dasar dibuat dengan alat pelabelan berbasis browser di komputer sendiri (tidak dapat berjalan di Colab):

```bash
python scripts/labeling_server.py --labeler "Nama" --dates 20260712 20260724 20260829 20260910 20261004 20261203
```

Seluruh 25 petak per tanggal dipindai; hasil CFAR tidak ditampilkan agar penilaian tidak terpengaruh model.
Label: `kapal`, `bukan_kapal` (termasuk titik laut acak), dan `ragu`. Pedoman lengkap ada di `ground_truth/README.md`.
""")

PELABELAN = code(r'''
gt = pd.read_csv(REPO_DIR / "ground_truth" / "ground_truth.csv")
print("total titik:", len(gt))
gt.groupby(["date", "label"]).size().unstack(fill_value=0)
''')


def setup_bagian(src: str, nama: str) -> str:
    """Membuang blok deteksi Colab/lokal dari sel setup notebook terpisah (lokasi sudah diatur di Pengaturan)."""
    src = re.sub(r'IN_COLAB = "google\.colab" in sys\.modules\n.*?(?=os\.chdir\(REPO_DIR\))',
                 "# lokasi REPO_DIR, RAW_DIR, PROC_DIR diatur di sel Pengaturan\n", src, flags=re.S)
    return src.replace("# Setup: otomatis mendeteksi Google Colab atau lokal", f"# Setup bagian {nama}")


cells = [PEMBUKA, PENGATURAN, AKUISISI_MD, AKUISISI]
for nama in BAGIAN:
    nb = nbf.read(NB_DIR / f"{nama}.ipynb", as_version=4)
    first = nb.cells[0]
    assert first.cell_type == "code" and "IN_COLAB" in first.source, nama
    sumber = setup_bagian(first.source, nama)
    assert "drive.mount" not in sumber, nama
    cells.append(code(sumber))
    for c in nb.cells[1:]:
        cells.append(md(c.source) if c.cell_type == "markdown" else code(c.source))
    if nama == "03_segmentasi":
        cells += [PELABELAN_MD, PELABELAN]

for i, c in enumerate(cells):
    c.id = f"sel-{i:03d}"          # id tetap agar diff Git hanya menampilkan perubahan isi
out = nbf.v4.new_notebook()
out.cells = cells
out.metadata = {"colab": {"provenance": [], "toc_visible": True},
                "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                "language_info": {"name": "python"}}
nbf.write(out, OUT)
print(f"ditulis: {OUT.relative_to(ROOT)} ({len(cells)} sel)")
