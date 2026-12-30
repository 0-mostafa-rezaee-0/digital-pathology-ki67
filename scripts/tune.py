"""Choose the parameters on the two DEV tiles only. Never reads the test tiles.

1. Grid search for the setting with the best cell-level F1 (positive and negative
   averaged).
2. The DAB cut-off curve is nearly flat, because there are only 26 positive nuclei.
   Among cut-offs within TOLERANCE of the best, take the one whose labeling index
   is closest to the truth.

    python scripts/tune.py          # about a minute, prints the best settings
    python scripts/tune.py --write  # also saves them to src/dpscore/params.json
"""

import json
import sys
from dataclasses import replace
from itertools import product
from multiprocessing import Pool

import numpy as np
from _common import load_split

from dpscore.evaluate import counts, metrics
from dpscore.pipeline import PARAMS_FILE, Params, classify, score_image

GRID = {
    "smooth": [1.0, 2.0],
    "local": [20.0, 30.0],
    "offset": [0.02, 0.03, 0.05],
    "min_area": [80, 150],
    "seed_smooth": [1.0, 2.0],
    "seed_radius": [5, 7, 9],
}
DAB_CUTOFFS = [round(float(x), 3) for x in np.arange(0.05, 0.41, 0.025)]


TOLERANCE = 0.02


def trial(values):
    """Mean over tiles, so that the denser tile does not dominate."""
    base = Params(**dict(zip(GRID, values, strict=True)))
    runs = [(score_image(img, base), xy, pos) for _, img, xy, pos in load_split("dev")]
    options = []
    for cutoff in DAB_CUTOFFS:
        p = replace(base, dab_positive=cutoff)
        m = [metrics(counts(classify(r.labels, r.centroids, r.dab, p), xy, pos))
             for r, xy, pos in runs]
        f1 = float(np.mean([(x["positive_f1"] + x["negative_f1"]) / 2 for x in m]))
        options.append((f1, float(np.mean([abs(x["li_error"]) for x in m])), p))
    top = max(f1 for f1, _, _ in options)
    f1, _, p = min((o for o in options if o[0] >= top - TOLERANCE), key=lambda o: o[1])
    return top, f1, p


def main() -> None:
    with Pool() as pool:
        results = pool.map(trial, list(product(*GRID.values())), chunksize=2)
    results.sort(key=lambda r: -r[0])
    for top, f1, p in results[:5]:
        print(f"best F1 {top:.4f}, F1 at chosen cut-off {f1:.4f}", p.to_dict())
    best = results[0][2]
    # Weak / moderate / strong: thirds of the positive nuclei on the dev tiles.
    dab = np.concatenate([r.dab[r.positive] for r in
                          (score_image(img, best) for _, img, _, _ in load_split("dev"))])
    lo, hi = (round(float(x), 2) for x in np.percentile(dab, [33.3, 66.7]))
    best = replace(best, dab_moderate=lo, dab_strong=hi)
    print("chosen:", best.to_dict())
    if "--write" in sys.argv:
        PARAMS_FILE.write_text(json.dumps(best.to_dict(), indent=2) + "\n")
        print("saved to", PARAMS_FILE)


if __name__ == "__main__":
    main()
