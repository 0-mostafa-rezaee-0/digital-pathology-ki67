"""Run one method on one dataset and store every nucleus it finds.

    python experiments/predict.py METHOD SET DATA_FOLDER OUT.npz [--model FILE] [--part 0/4]

METHOD: truth, v1, v1-retuned, instanseg, net.   SET: dev, testA, testB, testC.
Storing nuclei, not scores, means cut-offs can be studied later without running the method again.
"""

import argparse

import numpy as np

from data import lynsec, parse, tiles
from dpscore.evaluate import read_ground_truth
from dpscore.net import Net, NetParams, centroids_of, mean_per_label
from dpscore.pipeline import Params, score_image
from dpscore.stain import separate


def wanted(name):
    """Yield (group, position, truth class or mask, image) for the original, unaltered tiles."""
    patterns = {"dev": ("train-*", "validation-*"), "testA": ("test-*",),
                "testB": ("bc_train-*", "bc_validation-*")}
    if name == "testC":
        for tile, image, centre, kind in lynsec(A.data):
            yield tile, tile, image, (centre, kind == 2)  # 1 negative, 2 positive (Zenodo)
        return
    for pattern in patterns[name]:
        for tile, image, mask in tiles(A.data, pattern):
            if parse(tile)["variant"] is None:
                yield tile, parse(tile)["region"], image, mask


def torch_model(path):
    """InstanSeg is a TorchScript file. Newer torch versions cannot open those; 2.8 can."""
    import torch

    torch.set_num_threads(1)
    return torch.jit.load(path).eval()


def instanseg_labels(model, rgb):
    """InstanSeg at 0.5 micrometres per pixel, with the scaling its model card asks for."""
    import torch

    h, w = rgb.shape[0] // 2, rgb.shape[1] // 2
    half = rgb[: 2 * h, : 2 * w].astype(np.float32).reshape(h, 2, w, 2, 3).mean(axis=(1, 3))
    x = torch.from_numpy(half).permute(2, 0, 1)
    lo, hi = (torch.quantile(x.flatten(1), q, dim=1)[:, None, None] for q in (0.001, 0.999))
    with torch.no_grad():
        out = model(((x - lo) / (hi - lo + 1e-6))[None])[0, 0].numpy().astype(np.int64)
    return np.unique(out, return_inverse=True)[1].reshape(out.shape)


def make(method):
    """Return a function image -> (centroids, brown per nucleus, positive score per nucleus)."""
    if method in ("v1", "v1-retuned"):
        p = Params.load(A.model) if A.model else Params.load()

        def run(rgb):
            r = score_image(rgb, p)
            return r.centroids, r.dab, r.dab
    elif method == "instanseg":
        model = torch_model(A.model)

        def run(rgb):
            lab = instanseg_labels(model, rgb)
            _, dab = separate(rgb)
            h, w = lab.shape
            brown = dab[: 2 * h, : 2 * w].reshape(h, 2, w, 2).mean(axis=(1, 3))
            if lab.max() == 0:
                return np.zeros((0, 2)), np.zeros(0), np.zeros(0)
            value = mean_per_label(lab, brown)
            return centroids_of(lab) * 2 + 0.5, value, value
    elif method == "net":
        net, p = Net(A.model), NetParams.load()

        def run(rgb):
            r = net.score(rgb, p)
            return r.centroids, r.dab, r.probability
    return run


def main():
    out = {"ids": [], "group": [], "xy": [], "brown": [], "score": [], "n": []}
    part, parts = (int(v) for v in A.part.split("/"))
    run = None if A.method == "truth" else make(A.method)
    for i, (tile, group, image, truth) in enumerate(wanted(A.set)):
        if i % parts != part:
            continue
        if run is None:
            xy, pos = (truth[0], truth[1]) if A.set == "testC" else read_ground_truth(truth)
            brown = score = pos.astype(float)
        else:
            xy, brown, score = run(image)
        for key, value in (("ids", tile), ("group", group), ("xy", xy), ("brown", brown),
                           ("score", score), ("n", len(brown))):
            out[key].append(value)
    np.savez_compressed(A.output, ids=np.array(out["ids"]), group=np.array(out["group"]),
                        n=np.array(out["n"]), xy=np.concatenate(out["xy"]),
                        brown=np.concatenate(out["brown"]), score=np.concatenate(out["score"]))
    print(A.method, A.set, A.part, len(out["ids"]), "tiles", sum(out["n"]), "nuclei")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    for name in ("method", "set", "data", "output"):
        a.add_argument(name)
    a.add_argument("--model")
    a.add_argument("--part", default="0/1")
    A = a.parse_args()
    main()
