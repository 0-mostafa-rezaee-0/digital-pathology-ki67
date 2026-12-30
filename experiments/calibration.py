"""After the fact: how much of the error is only the line between brown and blue?

    python experiments/calibration.py PRED_FOLDER

NOT part of the protocol. This was added after the test results were known, so it can suggest an
explanation but cannot prove a method better. A new site hands over a few annotated fields, the
cut-off is chosen on them, and the error is measured on all the others. Repeated with many
random choices of fields.
"""

import json
import sys

import numpy as np
from compare import METHODS, MIN_CELLS, OUT, SETS, cutoff_of, load

FIELDS = 5
TIMES = 300
GRID = {"net": np.arange(0.05, 1.0, 0.025), "other": np.arange(0.02, 0.81, 0.01)}


def index_grid(pred, truth, grid):
    """Index of every tile at every cut-off, the true index and the region of each tile."""
    names = [t for t, row in truth.items() if len(row[3]) >= MIN_CELLS]
    at = np.array(
        [[100 * (pred[t][3] >= c).mean() if len(pred[t][3]) else 0 for c in grid] for t in names]
    )
    reference = np.array([100 * (truth[t][3] >= 0.5).mean() for t in names])
    return at, reference, np.array([truth[t][0] for t in names])


def study(pred, truth, method):
    grid = np.union1d(GRID["net" if method == "net" else "other"], cutoff_of(method))
    at, reference, group = index_grid(pred, truth, grid)
    error = np.abs(at - reference[:, None])
    rng = np.random.default_rng(0)
    regions, results, cuts = np.unique(group), [], []
    for _ in range(TIMES):
        mine = np.isin(group, rng.choice(regions, FIELDS, replace=False))
        k = error[mine].mean(axis=0).argmin()
        results.append(error[~mine, k].mean())
        cuts.append(grid[k])
    frozen = np.abs(grid - cutoff_of(method)).argmin()
    return {
        "frozen": float(error[:, frozen].mean()),
        "calibrated": float(np.mean(results)),
        "calibrated_range": [float(v) for v in np.percentile(results, [2.5, 97.5])],
        "frozen_cutoff": float(cutoff_of(method)),
        "usual_cutoff": float(np.median(cuts)),
    }


def main(folder):
    out = {}
    md = [
        "# Exploratory: a cut-off chosen at the new site",
        "",
        "Made by `python experiments/calibration.py`. **Added after the test results were known**, "
        "so it explains, it does not prove.",
        "",
        f"{FIELDS} annotated fields of the new set choose the cut-off, all other fields measure "
        f"the error. Average over {TIMES} random choices, with the range that holds 95% of them. "
        "A field is a region on Test A, an image on Test B and a tile on Test C.",
        "",
        "| Test set | Method | Error, frozen cut-off | Error, local cut-off | Frozen cut-off | "
        "Usual local cut-off |",
        "|---|---|---|---|---|---|",
    ]
    for name, title in SETS.items():
        truth = load(folder, "truth", name)
        for method in METHODS:
            r = study(load(folder, method, name), truth, method)
            out.setdefault(name, {})[method] = r
            low, high = r["calibrated_range"]
            md.append(
                f"| {title} | {method} | {r['frozen']:.1f} | {r['calibrated']:.1f} "
                f"({low:.1f} to {high:.1f}) | {r['frozen_cutoff']:.3f} | "
                f"{r['usual_cutoff']:.2f} |"
            )
    (OUT / "calibration.json").write_text(json.dumps(out, indent=1) + "\n")
    (OUT / "calibration.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1])
