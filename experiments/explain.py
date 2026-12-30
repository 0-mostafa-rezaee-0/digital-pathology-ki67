"""Why is an index wrong? Splits the error into causes, for all test tiles and for v1's four.

python experiments/explain.py INSTANSEG.pt     (InstanSeg is optional)
"""

import json
import sys

import numpy as np
from compare import CUTOFFS_FILE, OUT, SETS, STORED
from PIL import Image

from data import ROOT
from dpscore.__main__ import draw_overlay
from dpscore.agreement import split_error
from dpscore.evaluate import match, read_ground_truth
from dpscore.net import Net, centroids_of, mean_per_label
from dpscore.pipeline import Result, score_image
from dpscore.stain import separate

SAMPLES = ROOT / "data" / "samples" / "test"
CAUSES = ("missed", "colour", "extra")


def recall_by_colour(rows):
    """Share of annotated brown and annotated blue nuclei that the tool found."""
    r = {k: sum(x[i] for x in rows) for i, k in enumerate(STORED)}
    return (
        r["match_true_pos"] / r["true_pos"],
        (r["matched"] - r["match_true_pos"]) / (r["true"] - r["true_pos"]),
    )


def counts_of(result, xy, pos):
    pairs = match(result.centroids, xy)
    return [
        int(result.positive.sum()),
        len(result.positive),
        int(pos.sum()),
        len(pos),
        len(pairs),
        int(result.positive[pairs[:, 0]].sum()),
        int(pos[pairs[:, 1]].sum()),
    ]


def instanseg_runner(path):
    import predict  # needs torch

    model = predict.torch_model(path)
    cutoff = json.loads(CUTOFFS_FILE.read_text())["instanseg"]

    def run(rgb):
        half = predict.instanseg_labels(model, rgb)
        lab = half.repeat(2, axis=0).repeat(2, axis=1).astype(np.int32)
        dab = mean_per_label(lab, separate(rgb)[1])
        return Result(lab, centroids_of(lab), dab, dab >= cutoff)

    return run


def main():
    out = {"recall": {}, "old_tiles": {}}
    tiles = json.loads((OUT / "tiles.json").read_text())
    md = [
        "# Where the error comes from",
        "",
        "Made by `python experiments/explain.py`.",
        "",
        "## Which nuclei are found",
        "",
        "| Test set | Method | Annotated brown nuclei found | Annotated blue nuclei found |",
        "|---|---|---|---|",
    ]
    for name in SETS:
        for method, rows in tiles.get(name, {}).items():
            brown, blue = recall_by_colour(rows.values())
            out["recall"].setdefault(name, {})[method] = {"brown": brown, "blue": blue}
            md.append(f"| {SETS[name]} | {method} | {100 * brown:.0f}% | {100 * blue:.0f}% |")
    methods = {"v1": score_image, "net": Net(ROOT / "models" / "ki67_net.onnx").score}
    if len(sys.argv) > 1:
        methods["instanseg"] = instanseg_runner(sys.argv[1])
    md += [
        "",
        "## Version 1's four tiles, error split into causes",
        "",
        "Points of labeling index. The three causes add up to the error.",
        "",
        "| Tile | Method | Truth | Index | Error | Nuclei missed | Wrong colour call | "
        "Extra objects |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for path in sorted(SAMPLES.glob("*_[0-9].png")):
        rgb = np.asarray(Image.open(path).convert("RGB"))
        mask = np.asarray(Image.open(path.with_name(f"{path.stem}_mask.png")).convert("RGB"))
        xy, pos = read_ground_truth(mask)
        panels = [rgb]
        for method, run in methods.items():
            result = run(rgb)
            c = counts_of(result, xy, pos)
            parts = split_error(*c)
            truth, index = 100 * c[2] / c[3], 100 * c[0] / c[1]
            out["old_tiles"].setdefault(path.stem, {})[method] = {
                "truth": truth,
                "index": index,
                "error": index - truth,
                **parts,
                "recall": dict(zip(("brown", "blue"), recall_by_colour([c]), strict=True)),
                "found": c[1],
                "annotated": c[3],
            }
            md.append(
                f"| {path.stem} | {method} | {truth:.1f}% | {index:.1f}% | {index - truth:+.1f} | "
                + " | ".join(f"{parts[k]:+.1f}" for k in CAUSES)
                + " |"
            )
            if method != "instanseg":
                panels.append(draw_overlay(rgb, result))
        truth_lab = mask.copy()
        truth_lab[(mask == 0).all(axis=2)] = 255  # white background reads better on a page
        gap = np.full((512, 8, 3), 255, np.uint8)
        row = [panels[0], gap, truth_lab]
        for p in panels[1:]:
            row += [gap, p]
        if path.stem == "34_3":
            Image.fromarray(np.hstack(row)).save(OUT / "worst_tile_34_3.png", optimize=True)
    n = len(out["old_tiles"])
    md += [
        "",
        "Mean absolute error on these four tiles: "
        + ", ".join(
            f"`{m}` {sum(abs(t[m]['error']) for t in out['old_tiles'].values()) / n:.1f}"
            for m in methods
        )
        + " points.",
    ]
    (OUT / "causes.json").write_text(json.dumps(out, indent=1) + "\n")
    (OUT / "causes.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
