"""Alat bantu pelabelan kebenaran dasar (ground truth) kapal pada citra Sentinel-1 VV.

Menjalankan server web lokal (hanya 127.0.0.1) yang menampilkan citra per petak
sehingga SELURUH citra dipindai, bukan hanya kandidat detektor (menghindari bias
recall). Klik pada citra menambah titik berlabel; hasil langsung disimpan ke CSV.

Pemakaian:
    # pelabel pertama
    python scripts/labeling_server.py --labeler "Nama Anda"

    # pemeriksa silang (pelabel kedua): meninjau titik yang sudah ada
    python scripts/labeling_server.py --labeler "Nama Pemeriksa" --review

lalu buka http://127.0.0.1:8765 di browser.

Keluaran:
    ground_truth/ground_truth.csv         id,date,row,col,label,labeler,second_labeler,label_awal
    ground_truth/labeling_progress.json   petak yang sudah dipindai per tanggal & pelabel

Citra ditampilkan dari data/raw/S1_YYYYMMDD_VV.tif (dB, rentang median-6 s.d.
median+14 dB per tanggal); salinan PNG 8-bit disimpan di data/processed/labeling/ (tidak masuk Git).
Panel referensi kedua (opsional) menampilkan data mentah yang sama dengan cara lain: VV berwarna,
VH, atau komposit VV/VH. Detektor CFAR dan keluaran pipeline lainnya sengaja TIDAK ditampilkan.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import tempfile
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import rasterio

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CACHE_DIR = ROOT / "data" / "processed" / "labeling"
UI_FILE = Path(__file__).resolve().parent / "labeling" / "index.html"
COLUMNS = ["id", "date", "row", "col", "label", "labeler", "second_labeler", "label_awal"]
LABELS = {"kapal", "bukan_kapal", "ragu"}

LOCK = threading.Lock()


def list_dates() -> list[str]:
    return sorted(p.name.split("_")[1] for p in RAW_DIR.glob("S1_*_VV.tif"))


REF_KINDS = {"vv_warna", "vh", "komposit"}   # panel referensi kedua (data citra mentah, bukan hasil pipeline)


def _db_stretch(band: str, date: str, lo_off: float = -6.0, hi_off: float = 14.0):
    """Membaca kanal mentah, mengubah ke dB, dan meregang ke 0..1 (median+lo_off s.d. median+hi_off dB per tanggal)."""
    with rasterio.open(RAW_DIR / f"S1_{date}_{band}.tif") as src:
        a = src.read(1).astype(np.float64)
    valid = np.isfinite(a) & (a > 0)
    db = np.full(a.shape, np.nan)
    db[valid] = 10 * np.log10(a[valid])
    # laut abu-abu gelap, kapal (+15..30 dB di atas laut) putih: rentang median-6 s.d. median+14 dB
    med = np.median(db[valid])
    lo, hi = med + lo_off, med + hi_off
    return np.clip((np.nan_to_num(db, nan=lo) - lo) / (hi - lo), 0, 1), db


def ensure_png(date: str, kind: str = "vv") -> Path:
    """Membuat PNG 8-bit bila belum ada.

    vv       : VV dB abu-abu (tampilan utama; dipakai juga untuk snap titik ke piksel terang)
    vv_warna : VV yang sama dengan colormap magma (data identik, hanya lebih mudah dibaca)
    vh       : VH dB abu-abu
    komposit : R = VV, G = VH, B = VV - VH (kapal tampak kuning-hijau, laut biru gelap)
    """
    name = f"S1_{date}_VV.png" if kind == "vv" else f"S1_{date}_{kind}.png"
    out = CACHE_DIR / name
    if out.exists():
        return out
    import matplotlib.pyplot as plt

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    # panel referensi: laut lebih gelap (median-2 s.d. median+20 dB) agar objek terang lebih menonjol dari speckle
    ref = dict(lo_off=-2.0, hi_off=20.0)
    if kind == "vv":
        img, _ = _db_stretch("VV", date)
        plt.imsave(out, img, cmap="gray", vmin=0, vmax=1)
    elif kind == "vv_warna":
        img, _ = _db_stretch("VV", date, **ref)
        plt.imsave(out, img, cmap="magma", vmin=0, vmax=1)
    elif kind == "vh":
        img, _ = _db_stretch("VH", date, **ref)
        plt.imsave(out, img, cmap="gray", vmin=0, vmax=1)
    elif kind == "komposit":
        vv, vv_db = _db_stretch("VV", date, **ref)
        vh, vh_db = _db_stretch("VH", date, **ref)
        ratio = np.clip((np.nan_to_num(vv_db - vh_db, nan=0.0) - 2.0) / 14.0, 0, 1) * 0.6
        plt.imsave(out, np.dstack([vv, vh, ratio]))
    else:
        raise ValueError(kind)
    return out


def read_points(csv_path: Path) -> list[dict]:
    if not csv_path.exists():
        return []
    with csv_path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["id"] = int(r["id"])
        r["row"] = int(float(r["row"]))
        r["col"] = int(float(r["col"]))
        r.setdefault("second_labeler", "")
        r.setdefault("label_awal", "")
        r["label_awal"] = r.get("label_awal") or ""
        r["second_labeler"] = r.get("second_labeler") or ""
    return rows


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    with os.fdopen(fd, "w", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def write_points(csv_path: Path, points: list[dict]) -> None:
    import io

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for p in sorted(points, key=lambda p: p["id"]):
        w.writerow(p)
    write_atomic(csv_path, buf.getvalue())


def make_handler(args, shape):
    csv_path, prog_path = Path(args.csv), Path(args.progress)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):  # senyap kecuali error
            pass

        def _send(self, code, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code=HTTPStatus.OK):
            self._send(code, json.dumps(obj).encode(), "application/json")

        def do_GET(self):
            if self.path == "/":
                self._send(HTTPStatus.OK, UI_FILE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/config":
                self._json({"dates": args.dates, "labeler": args.labeler, "review": args.review,
                            "height": shape[0], "width": shape[1], "tile": args.tile,
                            "margin": args.margin, "edge": args.edge})
            elif self.path == "/api/points":
                with LOCK:
                    self._json(read_points(csv_path))
            elif self.path == "/api/progress":
                with LOCK:
                    self._json(json.loads(prog_path.read_text()) if prog_path.exists() else {})
            elif self.path.startswith("/img/") and self.path.endswith(".png"):
                date, _, kind = self.path[5:-4].partition("_")
                kind = kind or "vv"
                if date not in args.dates or (kind != "vv" and kind not in REF_KINDS):
                    self._send(HTTPStatus.NOT_FOUND, b"tanggal/jenis tidak dikenal", "text/plain")
                    return
                self._send(HTTPStatus.OK, ensure_png(date, kind).read_bytes(), "image/png")
            else:
                self._send(HTTPStatus.NOT_FOUND, b"not found", "text/plain")

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(n) or b"null")
            except json.JSONDecodeError:
                self._json({"error": "JSON tidak valid"}, HTTPStatus.BAD_REQUEST)
                return
            if self.path == "/api/points":
                if not isinstance(data, list):
                    self._json({"error": "harus list"}, HTTPStatus.BAD_REQUEST)
                    return
                clean = []
                for p in data:
                    try:
                        q = {"id": int(p["id"]), "date": str(p["date"]), "row": int(p["row"]), "col": int(p["col"]),
                             "label": str(p["label"]), "labeler": str(p.get("labeler", "")),
                             "second_labeler": str(p.get("second_labeler", "")),
                             "label_awal": str(p.get("label_awal", ""))}
                    except (KeyError, TypeError, ValueError):
                        self._json({"error": f"titik tidak valid: {p}"}, HTTPStatus.BAD_REQUEST)
                        return
                    if q["label"] not in LABELS or not (0 <= q["row"] < shape[0] and 0 <= q["col"] < shape[1]):
                        self._json({"error": f"label/posisi tidak valid: {p}"}, HTTPStatus.BAD_REQUEST)
                        return
                    clean.append(q)
                with LOCK:
                    write_points(csv_path, clean)
                self._json({"saved": len(clean)})
            elif self.path == "/api/progress":
                with LOCK:
                    write_atomic(prog_path, json.dumps(data, indent=1, sort_keys=True))
                self._json({"ok": True})
            else:
                self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labeler", required=True, help="nama pelabel (atau pemeriksa bila --review)")
    ap.add_argument("--review", action="store_true", help="mode pemeriksa silang")
    ap.add_argument("--dates", nargs="*", help="YYYYMMDD; default semua tanggal di data/raw")
    ap.add_argument("--csv", default=str(ROOT / "ground_truth" / "ground_truth.csv"))
    ap.add_argument("--progress", default=str(ROOT / "ground_truth" / "labeling_progress.json"))
    ap.add_argument("--tile", type=int, default=400, help="ukuran petak (px)")
    ap.add_argument("--margin", type=int, default=24, help="tepi konteks di sekitar petak (px)")
    ap.add_argument("--edge", type=int, default=40, help="tepi AOI yang dibuang di analisis (px), ditandai")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()

    args.dates = args.dates or list_dates()
    if not args.dates:
        raise SystemExit("Tidak ada citra di data/raw. Jalankan scripts/s1_download.py dulu.")
    with rasterio.open(RAW_DIR / f"S1_{args.dates[0]}_VV.tif") as src:
        shape = (src.height, src.width)

    print("Menyiapkan citra PNG ...", flush=True)
    for d in args.dates:
        ensure_png(d)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args, shape))
    mode = "PEMERIKSA" if args.review else "PELABEL"
    print(f"{mode}: {args.labeler} | {len(args.dates)} tanggal | CSV: {args.csv}")
    print(f"Buka http://127.0.0.1:{args.port}  (Ctrl+C untuk berhenti)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBerhenti.")


if __name__ == "__main__":
    main()
