"""Copy tiles, settings and the numbers the page quotes into web/.

    python scripts/build_web.py

The page never carries a hand-typed result: they all come from results/v2.
"""

import json
import shutil

from _common import ROOT, SAMPLES, load_split

from dpscore.net import NET_PARAMS_FILE
from dpscore.pipeline import PARAMS_FILE

WEB = ROOT / "web"
RESULTS = ROOT / "results" / "v2"
KINDS = {"test": "Breast, enlarged copy", "dev": "Used to tune version 1"}
NOTES = {
    "test": "One of version 1's four test tiles: an enlarged copy of a breast image.",
    "dev": "Version 1's settings were chosen on this tile, so its score here is flattering.",
}


def samples() -> list[dict]:
    why = json.loads((SAMPLES / "extra" / "why.json").read_text())
    index = []
    for split in ("extra", "test", "dev"):
        for name, _, _, positive in load_split(split):
            shutil.copy(SAMPLES / split / f"{name}.png", WEB / "samples" / f"{name}.png")
            index.append(
                {
                    "name": name,
                    "label": name.replace("_", " "),
                    "split": split,
                    "kind": why.get(name) or KINDS[split],
                    "note": NOTES.get(
                        split,
                        "From the test sets. No method was trained or tuned on it. "
                        "Picked by rule, not by eye.",
                    ),
                    "annotated": len(positive),
                    "true_positive": int(positive.sum()),
                    "true_index": round(100 * float(positive.mean()), 1),
                }
            )
    order = list(why)
    index.sort(key=lambda s: order.index(s["name"]) if s["name"] in order else len(order))
    return index


def fields() -> dict:
    """Counts per region of Test A, with the whole-area interval and the luck estimate."""
    counts: dict = {}
    stored = json.loads((RESULTS / "tiles.json").read_text())["testA"]
    for method in ("v1", "net"):
        for tile, row in stored[method].items():
            tissue, x, y, *_ = tile.split("_")
            field = counts.setdefault(tissue, {}).setdefault(
                (int(x), int(y)), {"truth": [0, 0], "v1": [0, 0], "net": [0, 0]}
            )
            field[method] = [field[method][0] + row[0], field[method][1] + row[1]]
            if method == "v1":
                field["truth"] = [field["truth"][0] + row[2], field["truth"][1] + row[3]]
    summary = json.loads((RESULTS / "fields.json").read_text())
    check = json.loads((RESULTS / "annotation.json").read_text())["regions"]
    pale = {r["region"]: round(100 * r["positive_but_pale"]) for r in check}
    out = {"scale": [0, 0]}
    for tissue, group in counts.items():
        out[tissue] = {
            "fields": [{"x": x, "y": y, **f} for (x, y), f in sorted(group.items())],
            "summary": {
                k: {"interval": summary[tissue][k]["interval"], "luck": summary[tissue][k]["luck"]}
                for k in ("truth", "v1", "net")
            },
        }
        hot = summary[tissue]["truth"]["hotspot_region"]
        out[tissue]["note"] = (f"In the annotated hotspot, {pale[hot]}% of the nuclei labelled "
                               "positive look blue in this stain, so the label may be wrong there.")
        for f in group.values():
            out["scale"][1] = max(
                [out["scale"][1]] + [100 * f[k][0] / f[k][1] for k in f if f[k][1]]
            )
    return out


def accuracy() -> dict:
    metrics = json.loads((RESULTS / "metrics.json").read_text())
    titles = {
        "testA": "Bladder and lung",
        "testB": "Breast, new organ",
        "testC": "Lymphoma, new lab, three markers",
    }
    rows = [
        {
            "title": titles[name],
            "size": f"{block['v1']['tile']['n']} tiles",
            **{
                m: {"mae": block[m]["tile"]["mae"], "interval": block[m]["tile"]["mae_interval"]}
                for m in ("v1", "net")
            },
        }
        for name, block in metrics.items()
    ]
    return {
        "rows": rows,
        "caveats": [
            "Version 2 finds more of the nuclei on every set, but on bladder and lung its index is "
            "worse: it calls too many faintly brown nuclei positive. Better cell finding does not "
            "guarantee a better score.",
            "The bladder and lung test tiles come from the same lab and stain as the training "
            "tiles, from other parts of the tissue. The data does not say how many patients.",
            "Every nucleus counts here. A clinical index counts invasive tumor cells only.",
            "The annotation is a strong reference, not the truth: some nuclei have no outline.",
        ],
    }


def main() -> None:
    (WEB / "samples").mkdir(exist_ok=True)
    for old in (WEB / "samples").glob("*.png"):
        old.unlink()
    shutil.copy(PARAMS_FILE, WEB / "params.json")
    shutil.copy(NET_PARAMS_FILE, WEB / "model" / "net_params.json")
    index = samples()
    (WEB / "samples" / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    (WEB / "study.json").write_text(json.dumps({"accuracy": accuracy(), "fields": fields()}) + "\n")
    print(f"copied {len(index)} samples")


if __name__ == "__main__":
    main()
