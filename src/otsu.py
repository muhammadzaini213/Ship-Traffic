"""Otsu segmentation from a dB intensity histogram.

The threshold is chosen by maximising between-class variance on a 256-bin
histogram. This implementation is written from scratch; ``skimage.filters.threshold_otsu``
is used only in the tests for comparison.
"""

from typing import Optional, Tuple

import numpy as np


def _to_db(image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Convert a linear image to dB and return the valid mask.

    NaN and zero values are dropped. If the image already contains negative values (a sign
    of a dB image), it is assumed to be in dB and is not transformed again.
    """
    image = np.asarray(image, dtype=np.float64)
    valid = np.isfinite(image) & (image != 0)
    db = np.full(image.shape, np.nan, dtype=np.float64)
    if not np.any(valid):
        return db, valid

    values = image[valid]
    if np.any(values < 0):
        db[valid] = values
    else:
        db[valid] = 10.0 * np.log10(values)
    return db, valid


def _otsu_threshold(values: np.ndarray, bins: int = 256) -> float:
    """Compute the Otsu threshold of the valid values from a histogram."""
    hist, edges = np.histogram(values, bins=bins)
    centers = (edges[:-1] + edges[1:]) / 2.0
    p = hist.astype(np.float64) / hist.sum()

    omega = np.cumsum(p)
    mu = np.cumsum(p * centers)
    mu_total = mu[-1]

    with np.errstate(divide="ignore", invalid="ignore"):
        sigma_b = (mu_total * omega - mu) ** 2 / (omega * (1.0 - omega))
    sigma_b[~np.isfinite(sigma_b)] = -np.inf

    return float(centers[int(np.argmax(sigma_b))])


def otsu_threshold(image: np.ndarray, bins: int = 256) -> float:
    """Return the Otsu threshold in dB for a linear or dB image."""
    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2:
        raise ValueError("otsu_threshold requires a 2D image.")
    db, valid = _to_db(image)
    if not np.any(valid):
        return float("nan")
    return _otsu_threshold(db[valid], bins=bins)


def segment_otsu(image: np.ndarray, threshold: Optional[float] = None) -> np.ndarray:
    """Segment an image with the Otsu threshold on its dB histogram.

    Input:
        image: 2D image of linear intensity (sigma0) or already in dB.
            NaN and pixels equal to 0 are treated as invalid.
        threshold: optional dB threshold. If given, it is used instead of
            the Otsu threshold.

    Output:
        binary: uint8 binary image, 1 = dB value above the threshold, 0 = otherwise.
        NaN/invalid pixels are always 0.

    Formula:
        The 256-bin histogram is normalised to ``p``. For every candidate
        threshold, the cumulative probability ``omega`` and cumulative moment ``mu``
        are computed, then the between-class variance::

            sigma_b^2 = (mu_total * omega - mu)^2 / (omega * (1 - omega))

        The chosen threshold is the bin centre that maximises ``sigma_b^2``.
        Division by zero is ignored with ``np.errstate`` and non-finite values
        are replaced with ``-inf``.
    """
    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2:
        raise ValueError("segment_otsu requires a 2D image.")

    db, valid = _to_db(image)
    if not np.any(valid):
        return np.zeros(image.shape, dtype=np.uint8)

    if threshold is None:
        threshold = otsu_threshold(image)

    binary = valid & (db > float(threshold))
    return binary.astype(np.uint8)
