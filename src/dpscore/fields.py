"""From many fields of view to one score: whole-area index, hotspot index, and their uncertainty."""

from __future__ import annotations

import numpy as np

from .agreement import interval
from .scores import labeling_index


def wilson(positive: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval of a percentage if every cell were an independent draw (they are not)."""
    if total <= 0:
        raise ValueError("no cells to score")
    p, n = positive / total, total
    middle = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * max(0.0, middle - half), 100 * min(1.0, middle + half)


def global_index(positive, total) -> float:
    """All cells of all fields added up."""
    return labeling_index(int(np.sum(positive)), int(np.sum(total)))


def hotspot_index(positive, total, min_cells: int = 50) -> tuple[float, int]:
    """Index of the field with the highest index, and its position.

    Fields with fewer than `min_cells` nuclei are skipped: with few cells an extreme
    percentage is mostly luck.
    """
    positive, total = np.asarray(positive), np.asarray(total)
    usable = np.flatnonzero(total >= max(min_cells, 1))
    if usable.size == 0:
        raise ValueError("no field has enough cells")
    best = usable[np.argmax(positive[usable] / total[usable])]
    return 100.0 * positive[best] / total[best], int(best)


def field_bootstrap(positive, total, times: int = 2000, seed: int = 0) -> list[float]:
    """95% interval of the whole-area index when other fields could have been picked."""
    positive, total = np.asarray(positive), np.asarray(total)
    rng = np.random.default_rng(seed)
    pick = rng.integers(len(total), size=(times, len(total)))
    cells = total[pick].sum(axis=1)
    return interval(100 * positive[pick].sum(axis=1)[cells > 0] / cells[cells > 0])


def hotspot_by_luck(index: float, total, min_cells: int = 50, times: int = 2000,
                    seed: int = 0) -> float:
    """Average hotspot index of a tissue that has NO real hotspot.

    Every cell is positive with the same chance (`index` percent). Whatever the highest
    field shows above `index` is the effect of picking the maximum.
    """
    total = np.asarray(total)
    total = total[total >= max(min_cells, 1)]
    if total.size == 0:
        raise ValueError("no field has enough cells")
    draws = np.random.default_rng(seed).binomial(total, index / 100.0, size=(times, total.size))
    return float((100.0 * draws / total).max(axis=1).mean())
