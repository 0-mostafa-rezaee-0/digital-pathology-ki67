"""Stain separation: from an RGB image to 'how much blue' and 'how much brown'.

Method: colour deconvolution (Ruifrok & Johnston, 2001). Light absorbed by a dye
adds up in optical density (OD) space, so a pixel's OD is a weighted sum of the
OD vectors of the dyes. Inverting the stain matrix gives the weights.
"""

from __future__ import annotations

import numpy as np

# OD direction (R, G, B) of each dye, from Ruifrok & Johnston (2001).
HEMATOXYLIN = (0.65, 0.70, 0.29)
DAB = (0.27, 0.57, 0.78)


def _unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    return v / np.sqrt((v * v).sum())


def stain_matrix() -> np.ndarray:
    """Rows: hematoxylin, DAB, and a residual direction orthogonal to both."""
    h, d = _unit(HEMATOXYLIN), _unit(DAB)
    return np.stack([h, d, _unit(np.cross(h, d))])


def background_white(rgb: np.ndarray, percentile: float = 95.0) -> np.ndarray:
    """Estimate the colour of empty glass, one value per channel.

    Scanners differ in white balance. Dividing by the local 'white' removes most
    of that cast. Uses the lower value at the percentile rank (no interpolation)
    so that the browser version gives the same number.
    """
    flat = rgb.reshape(-1, 3)
    rank = int(np.floor((flat.shape[0] - 1) * percentile / 100.0))
    return np.maximum(np.sort(flat, axis=0)[rank].astype(np.float64), 1.0)


def optical_density(rgb: np.ndarray, white: np.ndarray) -> np.ndarray:
    """OD = -log10(I / I0), clipped at 0 (nothing is brighter than glass)."""
    intensity = np.maximum(rgb.astype(np.float64), 1.0)
    return np.maximum(-np.log10(intensity / white), 0.0)


def separate(rgb: np.ndarray, white_percentile: float = 95.0):
    """Return (hematoxylin, dab) concentration maps, both >= 0."""
    if rgb.ndim != 3 or rgb.shape[2] < 3:
        raise ValueError("expected an RGB image of shape (height, width, 3)")
    rgb = rgb[..., :3]
    od = optical_density(rgb, background_white(rgb, white_percentile))
    conc = od @ np.linalg.inv(stain_matrix())
    return np.maximum(conc[..., 0], 0.0), np.maximum(conc[..., 1], 0.0)
