"""Search version 1's settings again, on 42 development tiles instead of 2.

    python experiments/retune_v1.py DEEPLIIF_FOLDER OUT.json [--processes 2]

Same goal and same tie-break as scripts/tune.py. A full grid would take hours, so one setting is
changed at a time, starting from version 1, until nothing improves (at most three rounds).
"""

import argparse
import json
from dataclasses import replace
from multiprocessing import Pool

import numpy as np

from data import parse, tiles
from dpscore.evaluate import counts, metrics, read_ground_truth
from dpscore.pipeline import Params, classify, score_image

CHOICES = {
    "offset": [0.02, 0.03, 0.045, 0.06, 0.08],
    "smooth": [1.0, 2.0, 3.0],
    "local": [20.0, 30.0, 50.0, 80.0],
    "seed_smooth": [1.0, 2.0, 3.0],
    "seed_radius": [6, 9, 13],
    "min_area": [80, 150, 250],
}
CUTOFFS = [round(float(c), 3) for c in np.arange(0.05, 0.41, 0.025)]
TOLERANCE = 0.02
TILES = []


def one(job):
    p, i = job
    _, image, xy, pos = TILES[i]
    r = score_image(image, p)
    rows = []
    for cutoff in CUTOFFS:
        m = metrics(counts(classify(r.labels, r.centroids, r.dab, replace(p, dab_positive=cutoff)),
                           xy, pos))
        rows.append(((m["positive_f1"] + m["negative_f1"]) / 2, abs(m["li_error"])))
    return rows


def main():
    a = argparse.ArgumentParser()
    a.add_argument("data")
    a.add_argument("output")
    a.add_argument("--processes", type=int, default=2)
    a = a.parse_args()
    by_region = {}
    for pattern in ("train-*", "validation-*"):
        for tile, image, mask in tiles(a.data, pattern):
            info = parse(tile)
            xy, pos = read_ground_truth(mask)
            if info["variant"] is None and len(pos) >= 10 and 0 < pos.sum() < len(pos):
                by_region.setdefault(info["region"], []).append((tile, image, xy, pos))
    rng = np.random.default_rng(0)
    for group in by_region.values():  # two tiles from every region
        TILES.extend(group[i] for i in rng.permutation(len(group))[:2])
    print(len(TILES), "tiles", flush=True)
    seen = {}
    with Pool(a.processes) as pool:
        def rate(p):
            if p not in seen:
                r = np.nanmean(np.array(pool.map(one, [(p, i) for i in range(len(TILES))],
                                                 chunksize=2)), axis=0)
                ok = r[:, 0] >= r[:, 0].max() - TOLERANCE
                k = min(np.flatnonzero(ok), key=lambda j: r[j, 1])
                seen[p] = (float(r[:, 0].max()), CUTOFFS[k], float(r[k, 1]))
                print(f"{seen[p][0]:.4f} cut {CUTOFFS[k]} index error {r[k, 1]:.2f}", p.to_dict(),
                      flush=True)
            return seen[p][0]

        best = Params.load()
        rate(best)
        for _ in range(3):
            before = best
            for name, values in CHOICES.items():
                best = max((replace(best, **{name: v}) for v in values), key=rate)
            if best == before:
                break
    final = replace(best, dab_positive=seen[best][1])
    print("chosen", final.to_dict(), seen[best])
    with open(a.output, "w") as f:
        f.write(json.dumps(final.to_dict(), indent=2) + "\n")


if __name__ == "__main__":
    main()
