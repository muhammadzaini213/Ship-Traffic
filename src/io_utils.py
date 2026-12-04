"""I/O untuk GeoTIFF dan AOI."""

from pathlib import Path
from typing import Any, Tuple

import numpy as np
import rasterio


def read_geotiff(path: str) -> Tuple[np.ndarray, Any, Any]:
    """Membaca GeoTIFF dan mengembalikan array, transform, serta CRS."""
    with rasterio.open(path) as src:
        array = src.read(1)
        return array, src.transform, src.crs


def save_geotiff(path: str, array: np.ndarray, transform: Any, crs: Any,
                 nodata: Any = None, tags: dict = None) -> None:
    """Menyimpan array sebagai GeoTIFF satu band (kompresi deflate)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=array.shape[0],
        width=array.shape[1],
        count=1,
        dtype=array.dtype,
        crs=crs,
        transform=transform,
        nodata=nodata,
        compress="deflate",
    ) as dst:
        dst.write(array, 1)
        if tags:
            dst.update_tags(**tags)


def list_scene_dates(raw_dir: str) -> list:
    """Mengembalikan daftar tanggal (YYYYMMDD) dari berkas S1_YYYYMMDD_VV.tif, terurut."""
    return sorted(p.name.split("_")[1] for p in Path(raw_dir).glob("S1_*_VV.tif"))


def load_stack(raw_dir: str, pol: str = "VV", dates: list = None) -> Tuple[np.ndarray, list, Any, Any]:
    """Memuat seluruh tanggal satu polarisasi sebagai array (n_tanggal, tinggi, lebar).

    Nilai yang dikembalikan adalah sigma0 linear apa adanya (float32).
    Output: (stack, dates, transform, crs).
    """
    dates = dates or list_scene_dates(raw_dir)
    arrays, transform, crs = [], None, None
    for d in dates:
        arr, transform, crs = read_geotiff(str(Path(raw_dir) / f"S1_{d}_{pol}.tif"))
        arrays.append(arr.astype(np.float32))
    return np.stack(arrays), dates, transform, crs


def load_aoi(path: str):
    """Memuat GeoJSON AOI dengan GeoPandas."""
    import geopandas as gpd

    return gpd.read_file(path)
