"""Whole-area index, hotspot index and their uncertainty on the 47 test regions.

python experiments/fields_study.py        (reads results/v2/tiles.json)
"""

import json

import numpy as np
from compare import OUT, STORED

from data import parse
from dpscore.agreement import interval
from dpscore.fields import field_bootstrap, global_index, hotspot_by_luck, hotspot_index, wilson

TISSUES = ("Bladder", "Lung")
COUNTERS = ("truth", "v1", "instanseg", "net")


def regions():
    """{tissue: {counter: {region: [positive, nuclei]}}}"""
    tiles = json.loads((OUT / "tiles.json").read_text())["testA"]
    out = {t: {c: {} for c in COUNTERS} for t in TISSUES}
    for counter in COUNTERS:
        keys = ("true_pos", "true") if counter == "truth" else ("pred_pos", "pred")
        for tile, row in tiles["v1" if counter == "truth" else counter].items():
            region, r = parse(tile)["region"], dict(zip(STORED, row, strict=True))
            total = out[region.split("_")[0]][counter].setdefault(region, [0, 0])
            total[0] += r[keys[0]]
            total[1] += r[keys[1]]
    return out


def spread(pos, n, k, times=4000):
    """95% range of the index when a reader happens to look at k random fields."""
    rng = np.random.default_rng(0)
    values = []
    for _ in range(times):
        pick = rng.choice(len(n), size=k, replace=False)
        values.append(100 * pos[pick].sum() / n[pick].sum())
    return interval(values)


def study():
    data, out = regions(), {}
    for tissue in TISSUES:
        block = {}
        for counter in COUNTERS:
            names = sorted(data[tissue][counter])
            pos, n = np.array([data[tissue][counter][r] for r in names]).T
            whole, (hot, where) = global_index(pos, n), hotspot_index(pos, n)
            block[counter] = {
                "fields": len(n),
                "nuclei": int(n.sum()),
                "global": whole,
                "interval": field_bootstrap(pos, n),
                "cell_only_interval": list(wilson(int(pos.sum()), int(n.sum()))),
                "hotspot": hot,
                "hotspot_region": names[where],
                "luck": hotspot_by_luck(whole, n),
                "field_range": [float((100 * pos / n).min()), hot],
            }
            if counter == "truth":
                block["looking_at_k_fields"] = {
                    str(k): spread(pos, n, k) for k in (1, 3, 5, 10) if k < len(n)
                }
        out[tissue] = block
    return out


def main():
    out = study()
    (OUT / "fields.json").write_text(json.dumps(out, indent=1) + "\n")
    md = [
        "# Whole area or hotspot?",
        "",
        "Made by `python experiments/fields_study.py` from Test A. "
        "One field is a region of up to 16 tiles, about 0.5 mm wide.",
        "",
        "| Tissue | Counted by | Fields | Nuclei | Whole area (95% interval) | Interval if cells "
        "were independent | Hotspot | Hotspot by luck alone |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for tissue, block in out.items():
        for counter in COUNTERS:
            b = block[counter]
            i, c = b["interval"], b["cell_only_interval"]
            md.append(
                f"| {tissue} | {counter} | {b['fields']} | {b['nuclei']:,} | {b['global']:.1f}% "
                f"({i[0]:.1f} to {i[1]:.1f}) | {c[0]:.1f} to {c[1]:.1f} | {b['hotspot']:.1f}% "
                f"in {b['hotspot_region']} | {b['luck']:.1f}% |"
            )
    md += [
        "",
        "## If a reader looks at only a few random fields",
        "",
        "95% range of the index they would report, from the annotation:",
        "",
        "| Tissue | 1 field | 3 fields | 5 fields | 10 fields |",
        "|---|---|---|---|---|",
    ]
    for tissue, block in out.items():
        k = block["looking_at_k_fields"]
        md.append(
            f"| {tissue} | "
            + " | ".join(
                f"{k[n][0]:.1f} to {k[n][1]:.1f}" if n in k else "-" for n in ("1", "3", "5", "10")
            )
            + " |"
        )
    (OUT / "fields.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
