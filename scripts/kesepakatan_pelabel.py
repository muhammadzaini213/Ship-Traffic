"""Labeller agreement: compare the independent labels of a second labeller with the main ground truth.

Example:
    python scripts/kesepakatan_pelabel.py ground_truth/ground_truth_athif.csv
    python scripts/kesepakatan_pelabel.py ground_truth/ground_truth_athif.csv ground_truth/ground_truth_terra.csv

Each second labeller file must be made with the labelling tool on the group's AOI images, using separate files
(--csv/--progress) so the labelling is blind. Points are matched to ground truth points on the same date within
C.MATCH_TOL_PX pixels; points in the C.EDGE_MASK_PX edge zone are ignored as in the evaluation, unless
their match lies outside the edge zone.

Each labeller's bukan_kapal points are random sea samples that do not coincide, so Cohen's kappa cannot
be computed. The measure used is positive specific agreement on the kapal (ship) class,
PSA = 2 x kapal_sama / (kapal_utama + kapal_pelabel_kedua).

AOI check: ships marked by the second labeller must look bright in the group's images. If most of their ship
points are not bright (peak contrast < 10 dB against the date median), the file was probably made on another AOI.

Output:
    results/tables/03_kesepakatan_pelabel.csv   summary per second labeller
    results/tables/03_beda_pelabel.csv          every ship without agreement
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_DIR))

from src import config as C  # noqa: E402
from src.io_utils import read_geotiff  # noqa: E402

UKURAN = 2000          # pixels per side of the 20 x 20 km AOI image
AMBANG_TERANG_DB = 10  # minimum peak contrast for a ship point to count as falling on a bright object


def di_tepi(df):
    e = C.EDGE_MASK_PX
    return (df.row < e) | (df.col < e) | (df.row >= UKURAN - e) | (df.col >= UKURAN - e)


def kontras_puncak(df):
    """VV peak contrast (dB) in an 11 x 11 px window at each point, relative to the median of its date."""
    cache, out = {}, []
    for _, r in df.iterrows():
        d = r.date.replace("-", "")
        if d not in cache:
            vv, _, _ = read_geotiff(str(REPO_DIR / C.RAW_DATA_DIR / f"S1_{d}_VV.tif"))
            cache[d] = (vv, np.nanmedian(vv))
        vv, med = cache[d]
        w = vv[max(r.row - 5, 0):r.row + 6, max(r.col - 5, 0):r.col + 6]
        out.append(10 * np.log10(np.nanmax(w) / med))
    return np.array(out)


def cocokkan(a, b):
    """Pair every point in a with the nearest point in b on the same date (<= MATCH_TOL_PX), one-to-one."""
    pasangan, dipakai = {}, set()
    kandidat = []
    for ia, ra in a.iterrows():
        q = b[b.date == ra.date]
        d = np.hypot(q.row - ra.row, q.col - ra.col)
        for ib, dist in d[d <= C.MATCH_TOL_PX].items():
            kandidat.append((dist, ia, ib))
    for dist, ia, ib in sorted(kandidat):
        if ia not in pasangan and ib not in dipakai:
            pasangan[ia] = ib
            dipakai.add(ib)
    return pasangan


def bandingkan(gt, lain, nama):
    # Match on all points first, then drop the edge zone: ships on the boundary (e.g. column 39 vs 40)
    # stay paired and are not counted as a difference just because one click fell in the edge zone.
    pas = cocokkan(gt, lain)                       # gt index -> second labeller index
    gt_tepi, lain_tepi = di_tepi(gt), di_tepi(lain)
    pas = {ig: il for ig, il in pas.items() if not (gt_tepi[ig] and lain_tepi[il])}
    pasangan_lain = set(pas.values())
    gt = gt[~gt_tepi | gt.index.isin(list(pas))]
    lain = lain[~lain_tepi | lain.index.isin(list(pasangan_lain))]
    kapal_lain = lain[lain.label == "kapal"]
    terang = kontras_puncak(kapal_lain) >= AMBANG_TERANG_DB

    beda = []
    for ig, rg in gt[gt.label == "kapal"].iterrows():
        label2 = lain.loc[pas[ig], "label"] if ig in pas else "tidak_ditandai"
        if label2 != "kapal":
            beda.append({"pelabel_kedua": nama, "id_gt": rg.id, "date": rg.date, "row": rg.row, "col": rg.col,
                         "label_utama": "kapal", "label_kedua": label2})
    dibalik = {v: k for k, v in pas.items()}
    for il, rl in kapal_lain.iterrows():
        label1 = gt.loc[dibalik[il], "label"] if il in dibalik else "tidak_ditandai"
        if label1 != "kapal":
            beda.append({"pelabel_kedua": nama, "id_gt": gt.loc[dibalik[il], "id"] if il in dibalik else np.nan,
                         "date": rl.date, "row": rl.row, "col": rl.col, "label_utama": label1, "label_kedua": "kapal"})
    beda = pd.DataFrame(beda)

    n1 = int((gt.label == "kapal").sum())
    n2 = len(kapal_lain)
    sama = sum(1 for ig, il in pas.items() if gt.loc[ig, "label"] == "kapal" and lain.loc[il, "label"] == "kapal")
    lab = beda.label_kedua if len(beda) else pd.Series(dtype=str)
    ringkas = {
        "pelabel_kedua": nama,
        "titik_pelabel_kedua": len(lain),
        "kapal_utama": n1,
        "kapal_pelabel_kedua": n2,
        "kapal_sama": sama,
        "psa_kapal": round(2 * sama / (n1 + n2), 3) if n1 + n2 else np.nan,
        "utama_kapal_kedua_ragu": int((lab == "ragu").sum()),
        "utama_kapal_kedua_bukan_kapal": int((lab == "bukan_kapal").sum()),
        "utama_kapal_kedua_tidak_ditandai": int(((lab == "tidak_ditandai") & (beda.label_utama == "kapal")).sum())
        if len(beda) else 0,
        "kedua_kapal_utama_lain": int((beda.label_kedua == "kapal").sum()) if len(beda) else 0,
        "frac_kapal_kedua_terang": round(float(terang.mean()), 2) if len(terang) else np.nan,
    }
    ringkas["aoi_cocok"] = bool(ringkas["frac_kapal_kedua_terang"] >= 0.8)
    return ringkas, beda


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("berkas", nargs="+", help="second labeller CSV (same format as ground_truth.csv)")
    args = ap.parse_args()

    gt = pd.read_csv(REPO_DIR / C.GROUND_TRUTH_PATH)
    semua, beda_semua = [], []
    for f in args.berkas:
        lain = pd.read_csv(f)
        nama = lain.labeler.dropna().iloc[0] if lain.labeler.notna().any() else Path(f).stem
        ringkas, beda = bandingkan(gt, lain, nama)
        semua.append(ringkas)
        beda_semua.append(beda)
        if not ringkas["aoi_cocok"]:
            print(f"WARNING {nama}: only {ringkas['frac_kapal_kedua_terang']:.0%} of ship points fall on bright "
                  "objects; the file was probably made on another AOI and should not be compared.")

    out = REPO_DIR / C.RESULTS_DIR / "tables"
    ringkas = pd.DataFrame(semua)
    ringkas.to_csv(out / "03_kesepakatan_pelabel.csv", index=False)
    pd.concat(beda_semua, ignore_index=True).to_csv(out / "03_beda_pelabel.csv", index=False)
    print(ringkas.T.to_string(header=False))
    print(f"\nsaved: {out / '03_kesepakatan_pelabel.csv'} and 03_beda_pelabel.csv")


if __name__ == "__main__":
    main()
