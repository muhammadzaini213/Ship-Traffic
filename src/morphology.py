"""Wrappers for morphological operations and component labelling."""

import numpy as np
from skimage import morphology
from skimage.measure import label


def opening(binary: np.ndarray, footprint_size: int = 3) -> np.ndarray:
    """Apply opening to remove small noise."""
    return morphology.opening(binary, morphology.disk(footprint_size)).astype(np.uint8)


def closing(binary: np.ndarray, footprint_size: int = 3) -> np.ndarray:
    """Apply closing to fill small holes."""
    return morphology.closing(binary, morphology.disk(footprint_size)).astype(np.uint8)


def connected_components(binary: np.ndarray) -> tuple[np.ndarray, int]:
    """Label binary connected components with skimage.measure.label."""
    return label(binary, connectivity=2, return_num=True)
