"""Read the public datasets (parquet files) and split them by region, not by tile."""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

HOLDOUT = ("Bladder_22000_46000", "Bladder_22000_56000", "Lung_22000_44000", "Lung_24000_22000")
_TILE = re.compile(r"^((?:Bladder|Lung)_\d+_\d+)_(\d)_(\d)(?:_(.+))?$")


def parse(tile_id: str) -> dict:
    """'Lung_24000_14000_1_1_1.10_0.70' -> region, position in the region, altered-copy suffix."""
    m = _TILE.match(tile_id)
    if m:
        return {"region": m[1], "base": f"{m[1]}_{m[2]}_{m[3]}", "variant": m[4]}
    base, _, variant = tile_id.partition("_")  # BC-DeepLIIF: '34' and its copies '34_0' ... '34_9'
    return {"region": base, "base": base, "variant": variant or None}


def _image(cell, mode="RGB"):
    img = Image.open(io.BytesIO(cell["bytes"]))
    return np.asarray(img.convert(mode) if mode else img)


def tiles(folder, pattern: str, columns=("sample_id", "ihc", "seg_mask")):
    """Yield (id, image, mask) from every parquet file that matches."""
    import pyarrow.parquet as pq

    for path in sorted(Path(folder).glob(pattern)):
        for batch in pq.ParquetFile(path).iter_batches(16, columns=list(columns)):
            for row in batch.to_pylist():
                yield row[columns[0]], _image(row[columns[1]]), _image(row[columns[2]])


def lynsec(folder):
    """Yield (id, image, centroids, class 1 or 2 per nucleus)."""
    import pyarrow.parquet as pq

    for path in sorted(Path(folder).glob("lynsec1_ihc-*.parquet")):
        for batch in pq.ParquetFile(path).iter_batches(
                16, columns=["id", "image", "instance_mask", "class_mask"]):
            for row in batch.to_pylist():
                lab = _image(row["instance_mask"], None).astype(np.int64)
                cls = _image(row["class_mask"], "L")
                index = np.unique(lab)[1:]
                centre = np.array(ndi.center_of_mass(lab > 0, lab, index)).reshape(-1, 2)
                kind = np.round(ndi.mean(cls, lab, index)).astype(int)
                yield row["id"], _image(row["image"]), centre, kind


def instances(mask_rgb: np.ndarray, min_area: int = 30):
    """Label image and positive flag per nucleus, same rules as dpscore.evaluate."""
    m = mask_rgb.astype(int)
    not_green = m[..., 1] < 100
    out = np.zeros(m.shape[:2], np.int32)
    positive = []
    for channel, is_pos in ((0, True), (2, False)):
        lab, n = ndi.label((m[..., channel] > 150) & not_green)
        for i, box in enumerate(ndi.find_objects(lab), 1):
            blob = lab[box] == i
            if blob.sum() >= min_area:
                positive.append(is_pos)
                out[box][blob] = len(positive)
    return out, np.array(positive, dtype=bool)
