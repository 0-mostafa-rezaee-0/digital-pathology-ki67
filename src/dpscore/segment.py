"""Find nuclei with classical image processing (no trained model).

Steps: smooth -> threshold against the local background -> fill holes ->
distance transform -> one seed per bump -> watershed to split touching nuclei.
Every step has a line-by-line twin in web/ihc.mjs; tests check they agree.
"""

from __future__ import annotations

import heapq

import numpy as np
from scipy import ndimage as ndi

_N4 = ((-1, 0), (0, -1), (0, 1), (1, 0))


def gaussian(img: np.ndarray, sigma: float) -> np.ndarray:
    """Separable Gaussian blur, kernel cut at 3 sigma, edges repeated."""
    r = int(np.ceil(3 * sigma))
    x = np.arange(-r, r + 1)
    k = np.exp(-(x * x) / (2.0 * sigma * sigma))
    k /= k.sum()
    out = ndi.correlate1d(img, k, axis=1, mode="nearest")
    return ndi.correlate1d(out, k, axis=0, mode="nearest")


def nuclear_mask(nuclear: np.ndarray, smooth: float, local: float,
                 offset: float, min_area: int) -> np.ndarray:
    """Pixels clearly darker than their neighbourhood."""
    s = gaussian(nuclear, smooth)
    mask = np.round(s - gaussian(nuclear, local), 9) > offset
    mask = ndi.binary_fill_holes(mask)  # pale nuclei look like rings
    mask = ndi.binary_opening(mask, structure=np.ones((3, 3)), iterations=1)
    lab, n = ndi.label(mask)
    if n == 0:
        return mask
    areas = np.bincount(lab.ravel())
    keep = areas >= min_area
    keep[0] = False
    return keep[lab]


def split_touching(mask: np.ndarray, seed_smooth: float, seed_radius: int) -> np.ndarray:
    """Label image: one integer per nucleus, 0 for background."""
    if not mask.any():
        return np.zeros(mask.shape, dtype=np.int32)
    padded = np.pad(mask, 1, mode="edge")  # do not treat the tile border as an edge
    dist = ndi.distance_transform_edt(padded)[1:-1, 1:-1] if not padded.all() \
        else np.full(mask.shape, 1.0)
    d = np.round(gaussian(dist, seed_smooth), 6)
    size = 2 * seed_radius + 1
    peak = (d == ndi.maximum_filter(d, size=size, mode="constant", cval=-1.0)) & mask
    seeds, _ = ndi.label(peak, structure=np.ones((3, 3)))
    return _watershed(-d, seeds, mask)


def _watershed(height: np.ndarray, seeds: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Priority flood from the seeds, lowest height first, inside the mask."""
    rows, cols = mask.shape
    labels = seeds.astype(np.int32).copy()
    heap: list[tuple[float, int, int, int]] = []
    order = 0
    for r, c in np.argwhere(labels):
        heap.append((float(height[r, c]), order, int(r), int(c)))
        order += 1
    heapq.heapify(heap)
    while heap:
        _, _, r, c = heapq.heappop(heap)
        for dr, dc in _N4:
            rr, cc = r + dr, c + dc
            if 0 <= rr < rows and 0 <= cc < cols and mask[rr, cc] and labels[rr, cc] == 0:
                labels[rr, cc] = labels[r, c]
                heapq.heappush(heap, (float(height[rr, cc]), order, rr, cc))
                order += 1
    return labels
