"""Turn the development pool into half-resolution training arrays.

    python experiments/prepare_training.py DEEPLIIF_FOLDER OUTPUT.npz
"""

import sys
from multiprocessing import Pool

import numpy as np
from scipy import ndimage as ndi
from skimage.segmentation import expand_labels

from data import instances, parse, tiles


def targets(mask):
    """inside, centre, positive maps at half resolution, uint8."""
    lab, positive = instances(mask)
    lab = expand_labels(lab, 2)  # the green outline belongs to the nucleus; give back part of it
    inside = lab > 0
    centre = np.zeros(lab.shape)
    for i, box in enumerate(ndi.find_objects(lab), 1):
        if box is None:
            continue
        blob = np.pad(lab[box] == i, 1)
        dist = ndi.distance_transform_edt(blob)[1:-1, 1:-1]
        centre[box] = np.maximum(centre[box], dist / dist.max())
    pos = np.concatenate([[False], positive])[lab]
    halves = [x.astype(float).reshape(256, 2, 256, 2).mean(axis=(1, 3))
              for x in (inside, centre, pos)]
    return np.stack([np.round(255 * x) for x in halves], -1).astype(np.uint8)


def work(item):
    tile_id, image, mask = item
    half = image.astype(float).reshape(256, 2, 256, 2, 3).mean(axis=(1, 3))
    return tile_id, np.round(half).astype(np.uint8), targets(mask)


def main(folder, output):
    with Pool() as pool:
        rows = [r for part in ("train-*", "validation-*")
                for r in pool.imap(work, tiles(folder, part), chunksize=8)]
    ids = np.array([r[0] for r in rows])
    np.savez(output, ids=ids, region=np.array([parse(i)["region"] for i in ids]),
             x=np.stack([r[1] for r in rows]), y=np.stack([r[2] for r in rows]))
    print(len(ids), "tiles")


if __name__ == "__main__":
    main(*sys.argv[1:])
