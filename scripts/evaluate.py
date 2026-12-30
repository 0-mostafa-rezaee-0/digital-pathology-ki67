"""Score the frozen parameters on the held-out TEST tiles and write results/.

    python scripts/evaluate.py

Also reports a naive baseline (brown pixels / nuclear pixels) and how much the
labeling index moves when the image colours are disturbed.
"""

import json

import numpy as np
from _common import ROOT, load_split

from dpscore.evaluate import add, counts, metrics
from dpscore.pipeline import Params, score_image
from dpscore.segment import nuclear_mask
from dpscore.stain import separate

PERTURBATIONS = {
    "darker scan (x0.9)": lambda x: x * 0.9,
    "warm cast": lambda x: x * np.array([1.0, 0.95, 0.88]),
    "cool cast": lambda x: x * np.array([0.9, 0.97, 1.0]),
    "paler stain (-20% OD)": lambda x: 255 * (x / 255) ** 0.8,
    "stronger stain (+20% OD)": lambda x: 255 * (x / 255) ** 1.2,
}


def area_baseline(img, p: Params) -> float:
    """% of nuclear area that is brown: no cell counting at all."""
    hema, dab = separate(img, p.white_percentile)
    mask = nuclear_mask(hema + dab, p.smooth, p.local, p.offset, p.min_area)
    return 100.0 * float((dab[mask] >= p.dab_positive).mean())


def evaluate(split: str, p: Params) -> dict:
    tiles, raw = {}, []
    for name, img, xy, pos in load_split(split):
        c = counts(score_image(img, p), xy, pos)
        raw.append(c)
        tiles[name] = {**c, **metrics(c), "li_area_baseline": area_baseline(img, p)}
    pooled = add(raw)
    rows = tiles.values()
    return {
        "tiles": tiles,
        "pooled": {**pooled, **metrics(pooled)},
        "li_mae": float(np.mean([abs(t["li_error"]) for t in rows])),
        "li_mae_area_baseline": float(np.mean([abs(t["li_area_baseline"] - t["li_true"])
                                               for t in rows])),
    }


def robustness(split: str, p: Params) -> dict:
    out = {}
    for label, change in PERTURBATIONS.items():
        shifts = []
        for _, img, _, _ in load_split(split):
            new = np.clip(np.round(change(img.astype(float))), 0, 255).astype(np.uint8)
            shifts.append(score_image(new, p).summary["labeling_index"]
                          - score_image(img, p).summary["labeling_index"])
        out[label] = {"mean_abs_li_change": float(np.mean(np.abs(shifts))),
                      "max_abs_li_change": float(np.max(np.abs(shifts)))}
    return out


def table(result: dict) -> list[str]:
    lines = ["| Tile | Nuclei found / annotated | Detection F1 | Positive F1 | "
             "Same +/- call | Index: tool | Index: ground truth | Error (points) |",
             "|---|---|---|---|---|---|---|---|"]
    for name, t in [*result["tiles"].items(), ("**All cells**", result["pooled"])]:
        lines.append(f"| {name} | {t['pred']} / {t['true']} | {t['detection_f1']:.2f} | "
                     f"{t['positive_f1']:.2f} | {100 * t['class_agreement']:.0f}% | "
                     f"{t['li_pred']:.1f}% | {t['li_true']:.1f}% | "
                     f"{t['li_error']:+.1f} |")
    return lines


def main() -> None:
    p = Params.load()
    out = {"params": p.to_dict(), "test": evaluate("test", p), "dev": evaluate("dev", p),
           "robustness_on_test": robustness("test", p)}
    (ROOT / "results" / "metrics.json").write_text(json.dumps(out, indent=2) + "\n")
    md = ["# Results", "", "Made by `python scripts/evaluate.py`. Do not edit by hand.", "",
          "## Held-out test tiles", "", *table(out["test"]), "",
          f"Mean absolute error of the index: **{out['test']['li_mae']:.1f} points** "
          f"(naive brown-area baseline: {out['test']['li_mae_area_baseline']:.1f}).", "",
          "## Dev tiles (used to choose parameters, so optimistic)", "",
          *table(out["dev"]), "", "## If the scan looked different (test tiles)", "",
          "| Change to the image | Mean change of the index | Largest change |", "|---|---|---|"]
    md += [f"| {k} | {v['mean_abs_li_change']:.1f} points | {v['max_abs_li_change']:.1f} points |"
           for k, v in out["robustness_on_test"].items()]
    (ROOT / "results" / "metrics.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
