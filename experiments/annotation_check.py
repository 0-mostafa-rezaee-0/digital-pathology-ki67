"""After the fact: does the annotation agree with what the eye sees in the brown stain?

    python experiments/annotation_check.py DEEPLIIF_FOLDER

NOT part of the protocol. Ki-67 status in DeepLIIF came from a fluorescent image of the same tissue,
not from the brown stain. This measures the brown inside every ANNOTATED nucleus, so no nucleus
finder is involved, and counts the nuclei whose label and brown stain contradict each other.
"""

import json
import sys
from multiprocessing import Pool

import numpy as np
from compare import OUT

from data import instances, parse, tiles
from dpscore.net import mean_per_label
from dpscore.stain import separate

PALE, DARK = 0.10, 0.40  # mean brown below which a nucleus looks blue, above which plainly brown
SETS = {
    "Development pool": ("train-*", "validation-*"),
    "Test A": ("test-*",),
    "Test B": ("bc_train-*", "bc_validation-*"),
}


def work(item):
    tile, image, mask = item
    lab, positive = instances(mask)
    if len(positive) == 0:
        return parse(tile)["region"], np.zeros(0), positive
    return parse(tile)["region"], mean_per_label(lab, separate(image)[1]), positive


def auc(value, positive):
    """Chance that a random brown-labelled nucleus is browner than a random blue-labelled one."""
    order = np.argsort(np.argsort(value)) + 1
    p, n = positive.sum(), (~positive).sum()
    return float((order[positive].sum() - p * (p + 1) / 2) / (p * n))


def main(folder):
    out = {}
    md = [
        "# Exploratory: annotation against the brown stain",
        "",
        "Made by `python experiments/annotation_check.py`. **Added after the test results were "
        "known.** Uses the annotated outlines only.",
        "",
        "| Set | Annotated nuclei | Labelled positive but looks blue | Labelled negative but "
        "plainly brown | Separation (AUC) |",
        "|---|---|---|---|---|",
    ]
    regions = {}
    with Pool() as pool:
        for name, patterns in SETS.items():
            items = (
                t for p in patterns for t in tiles(folder, p) if parse(t[0])["variant"] is None
            )
            rows = pool.map(work, items, chunksize=8)
            brown = np.concatenate([r[1] for r in rows])
            label = np.concatenate([r[2] for r in rows]).astype(bool)
            pale, dark = brown[label] < PALE, brown[~label] >= DARK
            out[name] = {
                "nuclei": len(label),
                "positive": int(label.sum()),
                "positive_but_pale": float(pale.mean()),
                "negative_but_dark": float(dark.mean()),
                "auc": auc(brown, label),
            }
            md.append(
                f"| {name} | {len(label):,} | {100 * pale.mean():.0f}% of positives | "
                f"{100 * dark.mean():.1f}% of negatives | {out[name]['auc']:.3f} |"
            )
            if name == "Test A":
                for region, b, p in rows:
                    regions.setdefault(region, [[], []])
                    regions[region][0].append(b)
                    regions[region][1].append(p)
    table = []
    for region, (b, p) in regions.items():
        b, p = np.concatenate(b), np.concatenate(p).astype(bool)
        table.append(
            {
                "region": region,
                "nuclei": len(p),
                "index": 100 * float(p.mean()),
                "positive_but_pale": float((b[p] < PALE).mean()),
            }
        )
    table.sort(key=lambda r: -r["positive_but_pale"])
    out["regions"] = table
    md += [
        "",
        f'"Looks blue" means a mean brown value below {PALE}, "plainly brown" at least {DARK}.',
        "",
        "Test A regions with the most positives that look blue:",
        "",
        "| Region | Nuclei | Annotated index | Positives that look blue |",
        "|---|---|---|---|",
    ]
    md += [
        f"| {r['region']} | {r['nuclei']} | {r['index']:.1f}% | "
        f"{100 * r['positive_but_pale']:.0f}% |"
        for r in table[:6]
    ]
    middle = table[len(table) // 2]
    md += ["", f"The middle region of the list has {100 * middle['positive_but_pale']:.0f}%."]
    (OUT / "annotation.json").write_text(json.dumps(out, indent=1) + "\n")
    (OUT / "annotation.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1])
