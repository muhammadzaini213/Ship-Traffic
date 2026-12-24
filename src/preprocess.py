"""Preprocessing functions for Sentinel-1 images."""

from typing import Any, Tuple

import numpy as np
from rasterio.windows import from_bounds


def linear_to_db(array: np.ndarray, eps: float = 1e-10) -> np.ndarray:
    """Convert linear intensity to dB; eps prevents log of zero."""
    return 10.0 * np.log10(np.maximum(array, eps))


def crop_to_aoi(array: np.ndarray, transform: Any, aoi: Any, crs: Any) -> Tuple[np.ndarray, Any]:
    """Crop an array to the AOI bounds; the aoi parameter is a GeoDataFrame."""
    import rasterio

    bounds = aoi.to_crs(crs).total_bounds
    from_rasterio = from_bounds(*bounds, transform=transform)
    with rasterio.MemoryFile() as memfile:
        profile = {"driver": "GTiff", "height": array.shape[0], "width": array.shape[1], "count": 1,
                   "dtype": array.dtype, "crs": crs, "transform": transform}
        with memfile.open(**profile) as dataset:
            dataset.write(array, 1)
            cropped = dataset.read(1, window=from_rasterio)
            cropped_transform = dataset.window_transform(from_rasterio)
    return cropped, cropped_transform


def apply_land_mask(array: np.ndarray, land_mask: np.ndarray) -> np.ndarray:
    """Apply a land mask; land pixels become NaN."""
    return np.where(land_mask.astype(bool), np.nan, array)


def contrast_stretch(array: np.ndarray, low_pct: float = 2.0, high_pct: float = 98.0) -> np.ndarray:
    """Stretch contrast from the low percentile to the high percentile."""
    valid = array[np.isfinite(array)]
    if valid.size == 0:
        return np.array(array, copy=True)
    low, high = np.percentile(valid, [low_pct, high_pct])
    if high <= low:
        return np.array(array, copy=True)
    stretched = (array - low) / (high - low)
    return np.clip(stretched, 0.0, 1.0)


def estimate_enl(array: np.ndarray, mask: np.ndarray = None, block: int = 50) -> float:
    """Estimate the Equivalent Number of Looks (ENL = mean^2 / var) on homogeneous sea blocks.

    The image is split into block x block pixel blocks; only blocks that are entirely True in
    the mask are counted. The median ENL across blocks is returned so that it is robust to blocks
    containing targets or wind variation.
    """
    if mask is None:
        mask = np.isfinite(array)
    h, w = array.shape
    values = []
    for r in range(0, h - block + 1, block):
        for c in range(0, w - block + 1, block):
            if mask[r:r + block, c:c + block].all():
                x = array[r:r + block, c:c + block]
                var = x.var()
                if var > 0:
                    values.append(x.mean() ** 2 / var)
    return float(np.median(values)) if values else float("nan")


def lee_filter(array: np.ndarray, size: int = 7, enl: float = None) -> np.ndarray:
    """Lee filter (Lee, 1980) for linear-scale SAR intensity images.

    out = mean + w * (pixel - mean), with w = 1 - Cu^2 / Ci^2 limited to [0, 1].
    Cu^2 = 1 / ENL is the speckle variation; Ci^2 = local_var / local_mean^2 is the
    local variation. Over homogeneous sea (Ci ~ Cu) w ~ 0, so pixels are smoothed; around
    targets (Ci >> Cu) w ~ 1, so the original value is preserved.
    The size parameter is the window size (pixels); enl is estimated from the image if None.
    """
    from scipy.ndimage import uniform_filter

    array = array.astype(np.float64)
    if enl is None:
        enl = estimate_enl(array)
    mean = uniform_filter(array, size=size)
    mean_sq = uniform_filter(array * array, size=size)
    variance = np.maximum(mean_sq - mean * mean, 0.0)
    cu2 = 1.0 / enl
    ci2 = variance / np.maximum(mean * mean, 1e-20)
    weight = np.clip(1.0 - cu2 / np.maximum(ci2, 1e-20), 0.0, 1.0)
    return (mean + weight * (array - mean)).astype(np.float32)


def edge_mask(shape: Tuple[int, int], width: int) -> np.ndarray:
    """Mask that is True for pixels at a distance >= width from the image edge."""
    mask = np.zeros(shape, dtype=bool)
    mask[width:shape[0] - width, width:shape[1] - width] = True
    return mask


def median_filter(array: np.ndarray, size: int = 7) -> np.ndarray:
    """Thin wrapper around the median filter; size is the window size in pixels."""
    from scipy.ndimage import median_filter as scipy_median

    return scipy_median(array, size=size)
