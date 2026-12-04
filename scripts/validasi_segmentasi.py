"""Validasi cepat CFAR dan Otsu pada satu tanggal citra.

Contoh:
    python scripts/validasi_segmentasi.py --date 20260829 --pfa 1e-6

Keluaran:
    results/tables/03_komponen_cfar_<tanggal>.csv
    results/figures/03_validasi_segmentasi_<tanggal>.png
"""

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import ndimage as ndi

REPO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_DIR))

from src import config as C  # noqa: E402
from src.cfar import segment_cfar  # noqa: E402
from src.io_utils import read_geotiff  # noqa: E402
from src.otsu import otsu_threshold, segment_otsu  # noqa: E402
from src.preprocess import linear_to_db  # noqa: E402


def komponen(binary: np.ndarray, db: np.ndarray, min_px: int) -> pd.DataFrame:
    """Mengembalikan tabel komponen biner yang lolos ukuran minimum."""
    labels, n = ndi.label(binary, structure=np.ones((3, 3), dtype=bool))
    rows = []
    for label_id in range(1, n + 1):
        mask = labels == label_id
        area = int(mask.sum())
        if area < min_px:
            continue
        rr, cc = np.nonzero(mask)
        rows.append({
            "label": label_id,
            "row": int(round(rr.mean())),
            "col": int(round(cc.mean())),
            "area_px": area,
            "area_m2": area * C.PIXEL_AREA_M2,
            "db_max": float(np.nanmax(db[mask])),
            "db_mean": float(np.nanmean(db[mask])),
        })
    return pd.DataFrame(rows).sort_values("area_px", ascending=False, ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default="20260829", help="tanggal YYYYMMDD")
    parser.add_argument("--pfa", type=float, default=C.CFAR_PFA)
    parser.add_argument("--guard", type=int, default=C.CFAR_GUARD_SIZE_PX)
    parser.add_argument("--window", type=int, default=C.CFAR_WINDOW_SIZE_PX)
    parser.add_argument("--enl", type=float, default=C.CFAR_ENL)
    parser.add_argument("--min-px", type=int, default=C.MIN_OBJECT_PX)
    args = parser.parse_args()

    path = REPO_DIR / C.PROCESSED_DATA_DIR / f"S1_{args.date}_VV_prep.tif"
    image, _, _ = read_geotiff(str(path))
    db = linear_to_db(image)
    db[~np.isfinite(image)] = np.nan

    cfar = segment_cfar(image, guard_size=args.guard, window_size=args.window,
                        pfa=args.pfa, enl=args.enl)
    otsu_t = otsu_threshold(image)
    otsu = segment_otsu(image)

    tabel = komponen(cfar, db, args.min_px)
    out_table = REPO_DIR / C.RESULTS_DIR / "tables" / f"03_komponen_cfar_{args.date}.csv"
    out_table.parent.mkdir(parents=True, exist_ok=True)
    tabel.to_csv(out_table, index=False)

    valid = np.isfinite(image)
    print(f"Citra       : {path.name} {image.shape}")
    print(f"CFAR        : guard radius {args.guard} px (lebar {2*args.guard+1}), "
          f"window radius {args.window} px (lebar {2*args.window+1}), "
          f"pfa {args.pfa:g}, enl {args.enl:g}")
    print(f"CFAR piksel : {int(cfar.sum())} ({cfar.mean()*100:.4f}% seluruh citra)")
    print(f"CFAR objek  : {len(tabel)} komponen >= {args.min_px} px")
    print(f"Otsu ambang : {otsu_t:.3f} dB; lolos {otsu.sum()/valid.sum()*100:.2f}% piksel valid")
    if len(tabel):
        print(tabel.head(15).to_string(index=False))
    print(f"Tabel       : {out_table.relative_to(REPO_DIR)}")

    vmin, vmax = -28, -2
    fig, axes = plt.subplots(2, 2, figsize=(13, 11), constrained_layout=True)
    axes[0, 0].imshow(db, cmap="gray", vmin=vmin, vmax=vmax)
    axes[0, 0].set_title(f"VV {args.date} (dB)")
    axes[0, 1].imshow(db, cmap="gray", vmin=vmin, vmax=vmax)
    if len(tabel):
        axes[0, 1].scatter(tabel["col"], tabel["row"], s=60, facecolors="none",
                           edgecolors="red", linewidths=1.2)
    axes[0, 1].set_title(f"CFAR pfa={args.pfa:g}: {len(tabel)} objek >= {args.min_px} px")

    axes[1, 0].imshow(cfar, cmap="gray", vmin=0, vmax=1)
    axes[1, 0].set_title(f"Biner CFAR ({int(cfar.sum())} px)")
    axes[1, 1].imshow(otsu, cmap="gray", vmin=0, vmax=1)
    axes[1, 1].set_title(f"Biner Otsu, ambang {otsu_t:.2f} dB ({otsu.sum()/valid.sum()*100:.1f}%)")

    for ax in axes.flat:
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle("Validasi segmentasi — citra asli (bukan Lee)")
    out_fig = REPO_DIR / C.RESULTS_DIR / "figures" / f"03_validasi_segmentasi_{args.date}.png"
    out_fig.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_fig, dpi=150)
    print(f"Gambar      : {out_fig.relative_to(REPO_DIR)}")


if __name__ == "__main__":
    main()
