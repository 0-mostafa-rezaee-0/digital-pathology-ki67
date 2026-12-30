"""RGB tile in, Ki-67 digital score out."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from .scores import h_score, labeling_index
from .segment import nuclear_mask, split_touching
from .stain import separate

PARAMS_FILE = Path(__file__).with_name("params.json")


@dataclass(frozen=True)
class Params:
    """All tunable numbers. Lengths are pixels at 40x."""

    white_percentile: float = 95.0
    smooth: float = 1.5
    local: float = 30.0
    offset: float = 0.03
    min_area: int = 80
    seed_smooth: float = 1.5
    seed_radius: int = 7
    dab_positive: float = 0.20
    dab_moderate: float = 0.40
    dab_strong: float = 0.60

    @classmethod
    def load(cls, path: Path = PARAMS_FILE) -> "Params":
        return cls(**json.loads(Path(path).read_text()))

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Result:
    labels: np.ndarray
    centroids: np.ndarray  # (n, 2) row, column
    dab: np.ndarray  # mean DAB per nucleus
    positive: np.ndarray  # bool per nucleus
    summary: dict = field(default_factory=dict)
    probability: np.ndarray | None = None  # version 2 only: how sure the network is of "brown"


def score_image(rgb: np.ndarray, params: Params | None = None) -> Result:
    p = params or Params.load()
    hema, dab = separate(rgb, p.white_percentile)
    mask = nuclear_mask(hema + dab, p.smooth, p.local, p.offset, p.min_area)
    labels = split_touching(mask, p.seed_smooth, p.seed_radius)
    labels, centroids, mean_dab = _measure(labels, dab, p.min_area)
    return classify(labels, centroids, mean_dab, p)


def _measure(labels: np.ndarray, dab: np.ndarray, min_area: int):
    """Drop fragments, renumber 1..n, and measure each nucleus."""
    area = np.bincount(labels.ravel())
    keep = area >= min_area
    keep[0] = False
    renumber = np.zeros(len(area), dtype=np.int32)
    renumber[keep] = np.arange(1, keep.sum() + 1)
    labels = renumber[labels]
    n = int(keep.sum())
    area = np.bincount(labels.ravel(), minlength=n + 1)[1:]
    if n == 0:
        return labels, np.zeros((0, 2)), np.zeros(0)
    rr, cc = np.indices(labels.shape)
    flat = labels.ravel()
    rows = np.bincount(flat, weights=rr.ravel(), minlength=n + 1)[1:] / area
    cols = np.bincount(flat, weights=cc.ravel(), minlength=n + 1)[1:] / area
    mean_dab = np.bincount(flat, weights=dab.ravel(), minlength=n + 1)[1:] / area
    return labels, np.column_stack([rows, cols]), mean_dab


def classify(labels, centroids, mean_dab, p: Params, positive=None) -> Result:
    """Count and score. `positive` replaces the brown cut-off when another method made the call."""
    if positive is None:
        positive = mean_dab >= p.dab_positive
    strong = positive & (mean_dab >= p.dab_strong)
    moderate = positive & (mean_dab >= p.dab_moderate) & ~strong
    weak = positive & ~moderate & ~strong
    n = len(mean_dab)
    summary = {
        "nuclei": n,
        "positive": int(positive.sum()),
        "negative": int(n - positive.sum()),
        "weak": int(weak.sum()),
        "moderate": int(moderate.sum()),
        "strong": int(strong.sum()),
        "labeling_index": None,
        "h_score": None,
    }
    if n:
        summary["labeling_index"] = labeling_index(summary["positive"], n)
        summary["h_score"] = h_score(summary["negative"], summary["weak"],
                                     summary["moderate"], summary["strong"])
    return Result(labels, centroids, mean_dab, positive, summary)
