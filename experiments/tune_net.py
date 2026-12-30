"""Choose how the network's maps become nuclei, on the four held-out development regions.

    python experiments/tune_net.py DEEPLIIF_FOLDER [--write]

Same rule as for version 1: best cell F1 first, then the smallest index error among near-ties.
"""

import json
import sys
from dataclasses import asdict, replace
from multiprocessing import Pool

import numpy as np

from data import HOLDOUT, ROOT, parse, tiles
from dpscore.evaluate import counts, metrics, read_ground_truth
from dpscore.net import (
    NET_PARAMS_FILE,
    Net,
    NetParams,
    centroids_of,
    mean_per_label,
    nuclei_from_maps,
)

CHOICES = {
    "inside": [0.4, 0.5, 0.6, 0.7],
    "seed_height": [0.05, 0.15, 0.3, 0.45, 0.6],
    "seed_smooth": [0.7, 1.0, 1.5, 2.0],
    "seed_radius": [2, 3, 4, 6, 8],
    "min_area": [8, 15, 25, 40],
}
CALLS = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
TOLERANCE = 0.02
CASES = []


class Found:
    """The two fields that dpscore.evaluate.counts needs."""

    def __init__(self, centroids, positive):
        self.centroids, self.positive = centroids, positive


def one(job):
    p, i = job
    (inside, centre, positive), xy, truth = CASES[i]
    lab = nuclei_from_maps(inside, centre, p)
    if lab.max() == 0:
        return [(0.0, 100 * truth.mean())] * len(CALLS)
    where, call = centroids_of(lab) * 2 + 0.5, mean_per_label(lab, positive)
    rows = []
    for cut in CALLS:
        m = metrics(counts(Found(where, call >= cut), xy, truth))
        rows.append(((m["positive_f1"] + m["negative_f1"]) / 2, abs(m["li_error"])))
    return rows


def main(folder):
    net = Net(ROOT / "models" / "ki67_net.onnx")
    for pattern in ("train-*", "validation-*"):
        for tile, image, mask in tiles(folder, pattern):
            info = parse(tile)
            if info["variant"] is None and info["region"] in HOLDOUT:
                xy, truth = read_ground_truth(mask)
                if len(truth) >= 10:
                    CASES.append((net.maps(image), xy, truth))
    print(len(CASES), "held-out tiles")
    seen = {}
    with Pool() as pool:

        def rate(p):
            if p not in seen:
                r = np.array(pool.map(one, [(p, i) for i in range(len(CASES))], chunksize=4))
                f1, err = np.nanmean(r[:, :, 0], axis=0), np.nanmean(r[:, :, 1], axis=0)
                ok = np.flatnonzero(f1 >= f1.max() - TOLERANCE)
                k = min(ok, key=lambda j: err[j])
                seen[p] = (float(f1.max()), CALLS[k], float(err[k]))
            return seen[p][0]

        best = NetParams()
        rate(best)
        for _ in range(3):
            before = best
            for name, values in CHOICES.items():
                best = max((replace(best, **{name: v}) for v in values), key=rate)
                print(name, asdict(best)[name], "F1 %.4f call %.1f index error %.2f" % seen[best])
            if best == before:
                break
    final = replace(best, positive=seen[best][1])
    print("start ", "F1 %.4f call %.1f index error %.2f" % seen[NetParams()])
    print("chosen", asdict(final))
    if "--write" in sys.argv:
        NET_PARAMS_FILE.write_text(json.dumps(asdict(final)) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
