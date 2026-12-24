"""Draw the two figures that show long ships split into separate CFAR objects.

    python scripts/build_split_ship_figures.py

Input:  data/raw/S1_*_VV.tif and VH, data/processed/S1_*_VV_label.tif (notebook 03),
        ground_truth/ground_truth.csv, results/tables/04_fitur_objek.csv
Output: results/figures/05_labeling_vs_pipeline.png, results/figures/05_kapal_terbelah_warna.png
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_DIR))

from src import config as C  # noqa: E402
from src.io_utils import read_geotiff  # noqa: E402
from src.preprocess import linear_to_db  # noqa: E402

FIG_DIR = REPO_DIR / "results" / "figures"
CREDIT = "Contains modified Copernicus Sentinel data 2026"
CHIPS = [("2026-10-16", 1641, 581), ("2026-08-29", 700, 1198)]        # 81 x 81 px chip centres
COLOR_CHIPS = [("2026-10-16", (7, 8)), ("2026-08-29", (1, 2))]        # date, object ids of the split ship
LABEL_EN = {"kapal": "ship", "bukan_kapal": "not a ship", "ragu": "uncertain"}


def band(date: str, pol: str) -> np.ndarray:
    return read_geotiff(str(REPO_DIR / C.RAW_DATA_DIR / f"S1_{date.replace('-', '')}_{pol}.tif"))[0].astype(float)


def db_above_sea(a: np.ndarray) -> np.ndarray:
    db = linear_to_db(np.where(a > 0, a, np.nan))
    return np.nan_to_num(db - np.nanmedian(db), nan=-30.0)


def labelling_vs_pipeline(objects: pd.DataFrame, truth: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(15, 10.4))
    r = 40
    for row, (date, cr, cc) in zip(axes, CHIPS):
        labels = read_geotiff(str(REPO_DIR / C.PROCESSED_DATA_DIR / f"S1_{date.replace('-', '')}_VV_label.tif"))[0]
        window = (slice(cr - r, cr + r + 1), slice(cc - r, cc + r + 1))
        ext = (cc - r - .5, cc + r + .5, cr + r + .5, cr - r - .5)
        vv, lab = db_above_sea(band(date, "VV"))[window], labels[window]
        inside = lambda d: d[(d.row.sub(cr).abs() <= r) & (d.col.sub(cc).abs() <= r)]  # noqa: E731
        obj, points = inside(objects[objects.tanggal == date]), inside(truth[truth.date == date])
        row[0].imshow(vv, cmap="gray", vmin=-6, vmax=16, extent=ext, interpolation="nearest")
        row[1].imshow(lab > 0, cmap="gray", vmin=0, vmax=1, extent=ext, interpolation="nearest")
        row[2].imshow(vv, cmap="gray", vmin=-6, vmax=16, extent=ext, interpolation="nearest")
        yy, xx = np.mgrid[cr - r:cr + r + 1, cc - r:cc + r + 1]
        for o, color in zip(obj.itertuples(), ("orange", "magenta", "cyan")):
            row[2].contour(xx, yy, lab == labels[int(o.peak_row), int(o.peak_col)], levels=[.5], colors=color)
            for ax, c in ((row[1], "red"), (row[2], "white")):
                ax.annotate(f"object {o.id} ({o.major_axis_m:.0f} m)", (o.col, o.row), (o.col + 11, o.row - 8),
                            color=c, fontsize=9, arrowprops=dict(arrowstyle="->", color=c))
        for ax in (row[0], row[2]):
            for p in points.itertuples():
                ax.plot(p.col, p.row, "+", color="lime", ms=14, mew=2)
                ax.text(p.col - 14, p.row + 6, f"label #{p.id}\n({LABEL_EN[p.label]})", color="lime", fontsize=8)
        for ax, title in zip(row, ("labelling tool view (VV)", "pipeline: CFAR + morphology (white = object)",
                                   "overlay: object outlines on the labelling view")):
            ax.set(title=f"{date}: {title}", xlabel="pixel column", ylabel="pixel row", xlim=ext[:2], ylim=ext[2:])
            ax.title.set_fontsize(10)
            ax.plot([cc - 37, cc - 27], [cr + 36] * 2, color="yellow", lw=3)
            ax.text(cc - 32, cr + 34.5, "100 m", color="yellow", ha="center", fontsize=8)
    fig.suptitle("What the labeller sees and what the pipeline finds, at the same coordinates (81 × 81 px chip = 810 m)")
    fig.text(.995, .004, CREDIT, ha="right", fontsize=8, color="gray")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "05_labeling_vs_pipeline.png", dpi=110)


def split_ship_colour(objects: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(15, 10.2))
    r = 30
    norm = lambda a, lo, hi: np.clip((a - lo) / (hi - lo), 0, 1)  # noqa: E731
    for row, (date, ids) in zip(axes, COLOR_CHIPS):
        obj = objects[(objects.tanggal == date) & objects.id.isin(ids)]
        cr, cc = int(round(obj.row.mean())), int(round(obj.col.mean()))
        window = (slice(cr - r, cr + r + 1), slice(cc - r, cc + r + 1))
        vv, vh = (db_above_sea(band(date, p))[window] for p in ("VV", "VH"))
        rgb = np.dstack([norm(vv, 0, 20), norm(vh, 0, 20), norm(vv - vh, -5, 15)])
        ext = (-r * 10 - 5, r * 10 + 5, r * 10 + 5, -r * 10 - 5)
        row[0].imshow(vv, cmap="magma", vmin=0, vmax=25, extent=ext, interpolation="nearest")
        row[1].imshow(vh, cmap="viridis", vmin=-5, vmax=20, extent=ext, interpolation="nearest")
        row[2].imshow(rgb, extent=ext, interpolation="nearest")
        for ax, title in zip(row, ("VV (dB above sea), magma", "VH (dB above sea), viridis",
                                   "colour composite: R=VV, G=VH, B=VV−VH")):
            ax.set(title=f"{date}: {title}", xlabel="metres", ylabel="metres")
            ax.title.set_fontsize(10)
            for o in obj.itertuples():
                xy = ((o.col - cc) * 10, (o.row - cr) * 10)
                ax.annotate(f"object {o.id}\n{o.major_axis_m:.0f} m", xy, (xy[0] + 90, xy[1] - 50), color="white",
                            fontsize=9, bbox=dict(fc="black", ec="none", alpha=.6),
                            arrowprops=dict(arrowstyle="-", color="white"))
            ax.plot([-280, -180], [275] * 2, color="white", lw=3)
            ax.text(-230, 262, "100 m", color="white", ha="center", fontsize=8)
    fig.suptitle("Long ships split into two CFAR objects (610 × 610 m chips)")
    fig.text(.995, .004, CREDIT, ha="right", fontsize=8, color="gray")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "05_kapal_terbelah_warna.png", dpi=110)


if __name__ == "__main__":
    plt.switch_backend("Agg")
    OBJECTS = pd.read_csv(REPO_DIR / "results" / "tables" / "04_fitur_objek.csv")
    labelling_vs_pipeline(OBJECTS, pd.read_csv(REPO_DIR / "ground_truth" / "ground_truth.csv"))
    split_ship_colour(OBJECTS)
