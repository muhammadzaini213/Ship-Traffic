"""I/O for GeoTIFF files and the AOI."""

from pathlib import Path
from typing import Any, Tuple

import numpy as np
import rasterio


def read_geotiff(path: str) -> Tuple[np.ndarray, Any, Any]:
    """Read a GeoTIFF and return the array, transform, and CRS."""
    with rasterio.open(path) as src:
        array = src.read(1)
        return array, src.transform, src.crs


def save_geotiff(path: str, array: np.ndarray, transform: Any, crs: Any,
                 nodata: Any = None, tags: dict = None) -> None:
    """Save an array as a single-band GeoTIFF (deflate compression)."""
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
    """Return the sorted list of dates (YYYYMMDD) from the S1_YYYYMMDD_VV.tif files."""
    return sorted(p.name.split("_")[1] for p in Path(raw_dir).glob("S1_*_VV.tif"))


def load_stack(raw_dir: str, pol: str = "VV", dates: list = None) -> Tuple[np.ndarray, list, Any, Any]:
    """Load all dates of one polarisation as an array (n_dates, height, width).

    The returned values are linear sigma0 as stored (float32).
    Output: (stack, dates, transform, crs).
    """
    dates = dates or list_scene_dates(raw_dir)
    arrays, transform, crs = [], None, None
    for d in dates:
        arr, transform, crs = read_geotiff(str(Path(raw_dir) / f"S1_{d}_{pol}.tif"))
        arrays.append(arr.astype(np.float32))
    return np.stack(arrays), dates, transform, crs


def load_aoi(path: str):
    """Load the AOI GeoJSON with GeoPandas."""
    import geopandas as gpd

    return gpd.read_file(path)
