"""Compare predicted nuclei with a DeepLIIF ground-truth mask."""

from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def read_ground_truth(mask_rgb: np.ndarray, min_area: int = 30):
    """Red = Ki-67 positive, blue = negative, green = cell outline.

    Returns centroids (row, col) and a bool array 'positive'.
    """
    m = mask_rgb.astype(int)
    not_green = m[..., 1] < 100
    centroids, positive = [], []
    for channel, is_pos in ((0, True), (2, False)):
        lab, n = ndi.label((m[..., channel] > 150) & not_green)
        if n == 0:
            continue
        index = np.arange(1, n + 1)
        area = ndi.sum_labels(np.ones(lab.shape), lab, index)
        centre = np.array(ndi.center_of_mass(np.ones(lab.shape), lab, index))
        centroids.append(centre[area >= min_area])
        positive += [is_pos] * int((area >= min_area).sum())
    if not centroids:
        return np.zeros((0, 2)), np.zeros(0, dtype=bool)
    return np.vstack(centroids), np.array(positive, dtype=bool)


def match(pred: np.ndarray, truth: np.ndarray, radius: float = 10.0):
    """One-to-one matching of centres no more than `radius` pixels apart."""
    if len(pred) == 0 or len(truth) == 0:
        return np.zeros((0, 2), dtype=int)
    d = cdist(pred, truth)
    i, j = linear_sum_assignment(np.where(d <= radius, d, 1e6))
    ok = d[i, j] <= radius
    return np.column_stack([i[ok], j[ok]])


def _f1(tp: int, n_pred: int, n_true: int) -> float:
    return 2 * tp / (n_pred + n_true) if n_pred + n_true else float("nan")


def counts(result, truth_xy, truth_pos, radius: float = 10.0) -> dict:
    """Raw counts, so that several tiles can be added up before dividing."""
    pairs = match(result.centroids, truth_xy, radius)
    pp, tp = result.positive[pairs[:, 0]], truth_pos[pairs[:, 1]]
    return {
        "pred": len(result.positive), "true": len(truth_pos), "matched": len(pairs),
        "pred_pos": int(result.positive.sum()), "true_pos": int(truth_pos.sum()),
        "both_pos": int((pp & tp).sum()), "both_neg": int((~pp & ~tp).sum()),
    }


def metrics(c: dict) -> dict:
    pred_neg, true_neg = c["pred"] - c["pred_pos"], c["true"] - c["true_pos"]
    li_pred = 100 * c["pred_pos"] / c["pred"] if c["pred"] else float("nan")
    li_true = 100 * c["true_pos"] / c["true"] if c["true"] else float("nan")
    return {
        "detection_precision": c["matched"] / c["pred"] if c["pred"] else float("nan"),
        "detection_recall": c["matched"] / c["true"] if c["true"] else float("nan"),
        "detection_f1": _f1(c["matched"], c["pred"], c["true"]),
        "positive_f1": _f1(c["both_pos"], c["pred_pos"], c["true_pos"]),
        "negative_f1": _f1(c["both_neg"], pred_neg, true_neg),
        # Of the nuclei found AND annotated, how many get the same colour call?
        "class_agreement": (c["both_pos"] + c["both_neg"]) / c["matched"]
        if c["matched"] else float("nan"),
        "li_pred": li_pred, "li_true": li_true, "li_error": li_pred - li_true,
    }


def add(all_counts: list[dict]) -> dict:
    return {k: sum(c[k] for c in all_counts) for k in all_counts[0]}
