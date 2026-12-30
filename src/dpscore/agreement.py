"""How far is a tool's index from the reference, and how sure are we of that number?"""

from __future__ import annotations

import numpy as np


def summary(tool, reference) -> dict:
    """Error of paired scores, all in percentage points except `ccc`."""
    tool, reference = np.asarray(tool, float), np.asarray(reference, float)
    if tool.shape != reference.shape or tool.size == 0:
        raise ValueError("need two lists of the same length")
    diff = tool - reference
    sd = float(diff.std(ddof=1)) if diff.size > 1 else 0.0
    return {
        "n": int(diff.size),
        "mae": float(np.abs(diff).mean()),
        "bias": float(diff.mean()),
        "worst": float(np.abs(diff).max()),
        # Bland-Altman limits: about 95% of single differences fall between these two.
        "limits": [float(diff.mean() - 1.96 * sd), float(diff.mean() + 1.96 * sd)],
        "ccc": concordance(tool, reference),
    }


def concordance(a, b) -> float:
    """Lin's concordance: 1 means identical scores, not just scores that rise together."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    spread = a.var() + b.var() + (a.mean() - b.mean()) ** 2
    return float(2 * ((a - a.mean()) * (b - b.mean())).mean() / spread) if spread else 1.0


def resample_groups(groups, times: int = 2000, seed: int = 0):
    """Yield row numbers for a bootstrap that draws whole groups (regions), with replacement.

    Neighbouring tiles look alike. Drawing single tiles would pretend we have more
    independent evidence than we do.
    """
    groups = np.asarray(groups)
    members = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    rng = np.random.default_rng(seed)
    for _ in range(times):
        yield np.concatenate([members[i] for i in rng.integers(len(members), size=len(members))])


def interval(values, level: float = 95.0) -> list[float]:
    tail = (100 - level) / 2
    return [float(v) for v in np.percentile(values, [tail, 100 - tail])]


def mean_interval(values, groups, times: int = 2000, seed: int = 0) -> list[float]:
    """95% interval of a mean, resampling groups. Pass error differences for a paired test."""
    values = np.asarray(values, float)
    return interval([values[rows].mean() for rows in resample_groups(groups, times, seed)])


def split_error(pred_pos, pred, true_pos, true, matched, match_pred_pos, match_true_pos) -> dict:
    """Split one tile's index error into three causes that add up to the whole error.

    Start from the annotated nuclei and walk to the tool's answer in three steps:
    drop the nuclei the tool missed, use the tool's brown or blue call, then add the
    objects the tool found that nobody annotated.
    """
    if min(pred, true, matched) <= 0:
        raise ValueError("needs found, annotated and matched nuclei")
    start, missed = 100 * true_pos / true, 100 * match_true_pos / matched
    called, end = 100 * match_pred_pos / matched, 100 * pred_pos / pred
    return {"missed": missed - start, "colour": called - missed, "extra": end - called}
