"""Score stored nuclei against the ground truth and write results/v2/.

python experiments/compare.py dev PRED_FOLDER      # choose the InstanSeg cut-off
python experiments/compare.py test PRED_FOLDER     # the one final run
"""

import json
import sys
from pathlib import Path

import numpy as np

from data import ROOT
from dpscore.agreement import interval, mean_interval, resample_groups, split_error, summary
from dpscore.evaluate import match
from dpscore.net import NetParams

OUT = ROOT / "results" / "v2"
CUTOFFS_FILE = ROOT / "experiments" / "cutoffs.json"
METHODS = ("v1", "v1-retuned", "instanseg", "net")
SETS = {"testA": "Test A: bladder and lung", "testB": "Test B: breast", "testC": "Test C: lymphoma"}
MIN_CELLS = 10
STORED = ("pred_pos", "pred", "true_pos", "true", "matched", "match_pred_pos", "match_true_pos")


def load(folder, method, name):
    parts = [np.load(p) for p in sorted(Path(folder).glob(f"{method}_{name}*.npz"))]
    if not parts:
        return None
    rows = {}
    for d in parts:
        ends = np.cumsum(d["n"])
        for i, tile in enumerate(d["ids"]):
            s = slice(ends[i] - d["n"][i], ends[i])
            rows[str(tile)] = (str(d["group"][i]), d["xy"][s], d["brown"][s], d["score"][s])
    return rows


def tile_counts(pred, truth, cutoff):
    """One dict per tile with the counts that every score is made of."""
    out = {}
    for tile, (group, xy, _, positive) in truth.items():
        _, pxy, _, score = pred[tile]
        call, true = score >= cutoff, positive >= 0.5
        pairs = match(pxy, xy)
        a, b = call[pairs[:, 0]], true[pairs[:, 1]]
        out[tile] = {
            "group": group,
            "pred": len(call),
            "true": len(true),
            "matched": len(pairs),
            "pred_pos": int(call.sum()),
            "true_pos": int(true.sum()),
            "both_pos": int((a & b).sum()),
            "both_neg": int((~a & ~b).sum()),
            "match_pred_pos": int(a.sum()),
            "match_true_pos": int(b.sum()),
        }
    return out


def column(rows, key):
    return np.array([r[key] for r in rows])


def index(pos, n):
    return 100 * pos / np.maximum(n, 1)  # no nuclei found counts as 0%


def describe(counts):
    rows = [r for r in counts.values() if r["true"] >= MIN_CELLS]
    c = {k: column(rows, k) for k in rows[0]}
    li, ref = index(c["pred_pos"], c["pred"]), index(c["true_pos"], c["true"])
    err = np.abs(li - ref)
    # Add up all tiles of a region first, then divide.
    names, where = np.unique(c["group"], return_inverse=True)
    total = {k: np.bincount(where, weights=c[k]) for k in ("pred", "pred_pos", "true", "true_pos")}
    area = summary(index(total["pred_pos"], total["pred"]), index(total["true_pos"], total["true"]))
    f1 = [
        2 * c["matched"][r].sum() / (c["pred"][r].sum() + c["true"][r].sum())
        for r in resample_groups(c["group"], 1000)
    ]
    n = {k: int(v.sum()) for k, v in c.items() if k != "group"}
    parts = [split_error(*(r[k] for k in STORED)) for r in rows if r["matched"] and r["pred"]]
    return (
        {
            "tile": {**summary(li, ref), "mae_interval": mean_interval(err, c["group"])},
            "region": {**area, "regions": len(names)},
            "f1": 2 * n["matched"] / (n["pred"] + n["true"]),
            "f1_interval": interval(f1),
            "recall": n["matched"] / n["true"],
            "precision": n["matched"] / max(n["pred"], 1),
            "same_call": (n["both_pos"] + n["both_neg"]) / max(n["matched"], 1),
            "error_parts": {
                k: {
                    "mean": float(np.mean([p[k] for p in parts])),
                    "mean_size": float(np.mean([abs(p[k]) for p in parts])),
                }
                for k in parts[0]
            },
            "cells": n,
        },
        err,
        c["group"],
    )


def choose_cutoffs(folder):
    """Same rule as version 1: near-best cell F1, then the smallest index error."""
    truth = load(folder, "truth", "dev")
    chosen = {}
    for method in ("instanseg",):
        pred = load(folder, method, "dev")
        options = []
        for cutoff in np.arange(0.05, 0.41, 0.025):
            f1, err = [], []
            for r in tile_counts(pred, truth, cutoff).values():
                if r["true"] < MIN_CELLS or not 0 < r["true_pos"] < r["true"]:
                    continue
                p = 2 * r["both_pos"] / (r["pred_pos"] + r["true_pos"])
                q = 2 * r["both_neg"] / (r["pred"] - r["pred_pos"] + r["true"] - r["true_pos"])
                f1.append((p + q) / 2)
                err.append(abs(index(r["pred_pos"], r["pred"]) - index(r["true_pos"], r["true"])))
            options.append((float(np.mean(f1)), float(np.mean(err)), round(float(cutoff), 3)))
            print(
                method,
                "cut-off %.3f  F1 %.3f  index error %.2f"
                % (options[-1][2], options[-1][0], options[-1][1]),
            )
        top = max(o[0] for o in options)
        chosen[method] = min((o for o in options if o[0] >= top - 0.02), key=lambda o: o[1])[2]
    return chosen


def cutoff_of(method):
    if method == "net":
        return NetParams.load().positive
    if method == "instanseg":
        return json.loads(CUTOFFS_FILE.read_text())["instanseg"]
    name = "src/dpscore/params.json" if method == "v1" else "experiments/v1_retuned.json"
    return json.loads((ROOT / name).read_text())["dab_positive"]


def table(block):
    lines = [
        "| Method | Tiles | Mean index error (95% interval) | Bias | Worst tile | "
        "Error per region | Detection F1 | Same +/- call |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for method, r in block.items():
        t = r["tile"]
        lines.append(
            f"| {method} | {t['n']} | {t['mae']:.1f} ({t['mae_interval'][0]:.1f} to "
            f"{t['mae_interval'][1]:.1f}) | {t['bias']:+.1f} | {t['worst']:.1f} | "
            f"{r['region']['mae']:.1f} | {r['f1']:.2f} | {100 * r['same_call']:.0f}% |"
        )
    return lines


def test(folder):
    result, tiles_out = {}, {}
    md = [
        "# Version 2 results",
        "",
        "Made by `python experiments/compare.py test`. "
        "The plan was fixed beforehand in [docs/protocol-v2.md](../../docs/protocol-v2.md).",
        "",
    ]
    for name, title in SETS.items():
        truth = load(folder, "truth", name)
        if truth is None:
            continue
        block, errors = {}, {}
        for method in METHODS:
            pred = load(folder, method, name)
            if pred is None or set(pred) != set(truth):
                print("skipped", method, name)
                continue
            counts = tile_counts(pred, truth, cutoff_of(method))
            block[method], errors[method], groups = describe(counts)
            tiles_out.setdefault(name, {})[method] = {
                t: [r[k] for k in STORED] for t, r in counts.items()
            }
        for method in block:
            if method != "v1":
                d = errors[method] - errors["v1"]
                block[method]["minus_v1"] = {
                    "mean": float(d.mean()),
                    "interval": mean_interval(d, groups),
                }
        result[name] = block
        any_block = next(iter(block.values()))
        md += [
            f"## {title}",
            "",
            f"{any_block['cells']['true']:,} annotated nuclei. "
            f"Tiles with fewer than {MIN_CELLS} are left out.",
            "",
            *table(block),
            "",
        ]
        md += ["Change of the mean error against `v1` (below zero is better):", ""]
        md += [
            f"- `{m}`: {b['minus_v1']['mean']:+.1f} points "
            f"({b['minus_v1']['interval'][0]:+.1f} to {b['minus_v1']['interval'][1]:+.1f})"
            for m, b in block.items()
            if "minus_v1" in b
        ] + [""]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps(result, indent=1) + "\n")
    (OUT / "tiles.json").write_text(json.dumps(tiles_out, separators=(",", ":")) + "\n")
    (OUT / "metrics.md").write_text("\n".join(md).rstrip() + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    if sys.argv[1] == "dev":
        chosen = choose_cutoffs(sys.argv[2])
        CUTOFFS_FILE.write_text(json.dumps(chosen, indent=2) + "\n")
        print(chosen)
    else:
        test(sys.argv[2])
