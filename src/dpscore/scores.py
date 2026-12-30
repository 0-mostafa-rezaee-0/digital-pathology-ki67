"""The arithmetic behind common IHC scores, given per-cell results.

Each function mirrors a published definition; docs/sources.md links the
sources. These are teaching implementations, not clinical software.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def _percent(part: float, whole: float) -> float:
    if whole <= 0:
        raise ValueError("no cells to score")
    if part < 0:
        raise ValueError("counts cannot be negative")
    return 100.0 * part / whole


def labeling_index(positive: int, total: int) -> float:
    """Ki-67 index: % of nuclei that are positive, at any intensity."""
    if positive > total:
        raise ValueError("more positive cells than cells")
    return _percent(positive, total)


def tumor_proportion_score(positive_tumor: int, viable_tumor: int) -> float:
    """PD-L1 TPS: % of viable tumour cells with membrane staining."""
    if positive_tumor > viable_tumor:
        raise ValueError("more positive tumour cells than tumour cells")
    return _percent(positive_tumor, viable_tumor)


def combined_positive_score(positive_tumor: int, positive_immune: int,
                            viable_tumor: int) -> float:
    """PD-L1 CPS: positive tumour + immune cells per 100 tumour cells, max 100."""
    if positive_tumor > viable_tumor:
        raise ValueError("more positive tumour cells than tumour cells")
    if positive_immune < 0:
        raise ValueError("counts cannot be negative")
    return min(_percent(positive_tumor + positive_immune, viable_tumor), 100.0)


def h_score(negative: int, weak: int, moderate: int, strong: int) -> float:
    """H-score: 1 x %weak + 2 x %moderate + 3 x %strong, from 0 to 300."""
    if min(negative, weak, moderate, strong) < 0:
        raise ValueError("counts cannot be negative")
    return _percent(weak + 2 * moderate + 3 * strong, negative + weak + moderate + strong)


def normalized_membrane_ratio(membrane: Sequence[float],
                              cytoplasm: Sequence[float]) -> np.ndarray:
    """TROP2-style NMR per cell: membrane / (membrane + cytoplasm).

    Inputs are staining intensities. The exact measurement inside AstraZeneca's
    QCS is proprietary; this is only the ratio described in the literature.
    """
    m = np.asarray(membrane, dtype=float)
    c = np.asarray(cytoplasm, dtype=float)
    if m.shape != c.shape:
        raise ValueError("membrane and cytoplasm must have the same length")
    if (m < 0).any() or (c < 0).any() or (m + c <= 0).any():
        raise ValueError("intensities must be >= 0 and not both zero")
    return m / (m + c)


def nmr_positive(nmr: Sequence[float], cutoff: float = 0.56,
                 min_fraction: float = 0.75) -> bool:
    """Tumour-level call: enough tumour cells at or below the NMR cut-off.

    Defaults are the values published for TROPION-Lung01. Note the direction:
    a LOW ratio (more TROP2 inside the cell) counts as positive.
    """
    values = np.asarray(nmr, dtype=float)
    if values.size == 0:
        raise ValueError("no cells to score")
    return bool((values <= cutoff).mean() >= min_fraction)
