"""Membuat petak 500 x 500 px untuk pelabelan manual ground truth.

Setiap tanggal dipecah menjadi grid 4 x 4. Petak disimpan sebagai PNG dengan
stretch dB tetap dan sumbu koordinat piksel absolut, sehingga pelabel dapat
mencatat ``row`` dan ``col`` langsung dari gambar. Petak juga bisa dibuka di
QGIS memakai GeoTIFF mentah; skrip ini hanya alat bantu visual.

Contoh:
    python scripts/buat_petak_labeling.py
    python scripts/buat_petak_labeling.py --dates 20260829,20261203
"""

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_DIR))

from src import config as C  # noqa: E402
from src.io_utils import read_geotiff  # noqa: E402
from src.preprocess import linear_to_db  # noqa: E402

TANGGAL_DEFAULT = "20260712,20260724,20260829,20260910,20261004,20261203"
TILE_PX = 500
GRID = 4


def buat_petak(path: Path, db: np.ndarray, out_dir: Path, vmin: float, vmax: float) -> None:
    tanggal = path.stem.split("_")[1]
    h, w = db.shape
    out_dir.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(8, 8))
    ax.imshow(db, cmap="gray", vmin=vmin, vmax=vmax)
    for i in range(1, GRID):
        ax.axhline(i * TILE_PX - 0.5, color="tab:red", lw=0.8, alpha=0.7)
        ax.axvline(i * TILE_PX - 0.5, color="tab:red", lw=0.8, alpha=0.7)
    for r in range(GRID):
        for c in range(GRID):
            ax.text(c * TILE_PX + 12, r * TILE_PX + 28, f"r{r}c{c}", color="yellow",
                    fontsize=11, weight="bold")
    ax.set_title(f"VV {tanggal} — grid {GRID}x{GRID}, petak {TILE_PX} px")
    ax.set_xlabel("kolom (piksel)")
    ax.set_ylabel("baris (piksel)")
    fig.tight_layout()
    fig.savefig(out_dir / "00_ikhtisar.png", dpi=150)
    plt.close(fig)

    for r in range(GRID):
        for c in range(GRID):
            row0, col0 = r * TILE_PX, c * TILE_PX
            crop = db[row0:row0 + TILE_PX, col0:col0 + TILE_PX]
            fig, ax = plt.subplots(figsize=(7.5, 7.5))
            ax.imshow(crop, cmap="gray", vmin=vmin, vmax=vmax,
                      extent=(col0, col0 + crop.shape[1], row0 + crop.shape[0], row0))
            ax.set_title(f"VV {tanggal} — petak r{r}c{c}")
            ax.set_xlabel("kolom (piksel)")
            ax.set_ylabel("baris (piksel)")
            ax.grid(color="yellow", alpha=0.25, lw=0.4)
            fig.tight_layout()
            fig.savefig(out_dir / f"r{r}c{c}.png", dpi=150)
            plt.close(fig)
    try:
        shown = out_dir.relative_to(REPO_DIR)
    except ValueError:
        shown = out_dir
    print(f"{tanggal}: {GRID * GRID} petak -> {shown}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dates", default=TANGGAL_DEFAULT,
                        help="daftar tanggal YYYYMMDD dipisah koma")
    parser.add_argument("--vmin", type=float, default=-28.0, help="batas bawah stretch dB")
    parser.add_argument("--vmax", type=float, default=-2.0, help="batas atas stretch dB")
    parser.add_argument("--out", default=str(REPO_DIR / "results" / "labeling"),
                        help="folder keluaran")
    args = parser.parse_args()

    out_root = Path(args.out)
    for tanggal in [d.strip() for d in args.dates.split(",") if d.strip()]:
        path = REPO_DIR / C.RAW_DATA_DIR / f"S1_{tanggal}_VV.tif"
        if not path.exists():
            print(f"LEWATI {tanggal}: {path} tidak ditemukan")
            continue
        image, _, _ = read_geotiff(str(path))
        db = linear_to_db(image)
        db[~np.isfinite(image)] = np.nan
        buat_petak(path, db, out_root / tanggal, args.vmin, args.vmax)

    print("\nCara pakai:")
    print("1. Buka PNG petak atau GeoTIFF mentah di QGIS.")
    print("2. Tandai kapal dan sekitar 50-100 titik laut acak (bukan kapal).")
    print("3. Isi ground_truth/ground_truth.csv dengan kolom yang sudah ditentukan.")
    print("4. Minta pelabel kedua memeriksa dan mengisi second_labeler.")


if __name__ == "__main__":
    main()
