"""Copy five test tiles into data/samples/extra, picked by rule and not by eye.

    python experiments/pick_tiles.py DEEPLIIF_FOLDER

For lung, bladder and breast: the tile with the median error of `net`.
Then the tile where `net` is most wrong and the one where `v1` is most wrong, over Tests A and B.
"""

import json
import shutil
import sys

import numpy as np
from compare import MIN_CELLS, OUT, STORED
from PIL import Image

from data import ROOT, parse, tiles

FOLDER = ROOT / "data" / "samples" / "extra"


def error(row):
    r = dict(zip(STORED, row, strict=True))
    return abs(100 * r["pred_pos"] / max(r["pred"], 1) - 100 * r["true_pos"] / r["true"])


def main(folder):
    stored = json.loads((OUT / "tiles.json").read_text())
    errors = {m: {} for m in ("net", "v1")}
    for name in ("testA", "testB"):
        for method in errors:
            for tile, row in stored[name][method].items():
                if row[STORED.index("true")] >= MIN_CELLS:
                    errors[method][tile] = error(row)
    picked = {}
    for tissue in ("Lung", "Bladder", "Breast"):
        mine = sorted(
            (e, t)
            for t, e in errors["net"].items()
            if (t.split("_")[0] if "_" in t else "Breast") == tissue
        )
        picked[mine[len(mine) // 2][1]] = f"{tissue}, typical"
    for method, words in (("net", "worst for version 2"), ("v1", "worst for version 1")):
        ranked = sorted(errors[method], key=errors[method].get, reverse=True)
        tile = next(t for t in ranked if t not in picked)
        tissue = tile.split("_")[0] if "_" in tile else "Breast"
        picked[tile] = f"{tissue}, {words}"
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir(parents=True)
    index = {}
    for pattern in ("test-*", "bc_*"):
        for tile, image, mask in tiles(folder, pattern):
            if tile in picked and parse(tile)["variant"] is None:
                name = tile if "_" in tile else f"Breast_{tile}"
                Image.fromarray(np.asarray(image)).save(FOLDER / f"{name}.png", optimize=True)
                Image.fromarray(np.asarray(mask)).save(FOLDER / f"{name}_mask.png", optimize=True)
                index[name] = picked[tile]
    (FOLDER / "why.json").write_text(json.dumps(index, indent=2) + "\n")
    print(json.dumps(index, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
