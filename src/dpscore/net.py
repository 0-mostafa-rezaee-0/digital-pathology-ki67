"""Version 2 nucleus finder: a small U-Net, then the same watershed as version 1.

The network works at half resolution (about 0.5 micrometres per pixel) and gives three maps:
    0  is this pixel inside a nucleus?
    1  how close is it to the centre of its nucleus?
    2  if it is a nucleus, is it Ki-67 positive?
Turning the maps into nuclei is plain image processing, with a twin in web/net.mjs.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from .pipeline import Params, Result, classify
from .segment import _watershed, gaussian
from .stain import background_white, separate

NET_PARAMS_FILE = Path(__file__).with_name("net_params.json")
MULTIPLE = 16  # the network halves the image four times


@dataclass(frozen=True)
class NetParams:
    """Settings of the step from maps to nuclei. Lengths are half-resolution pixels."""

    inside: float = 0.5
    seed_smooth: float = 1.0
    seed_radius: int = 3
    seed_height: float = 0.3
    min_area: int = 15
    positive: float = 0.5

    @classmethod
    def load(cls, path: Path = NET_PARAMS_FILE) -> NetParams:
        return cls(**json.loads(Path(path).read_text()))


def prepare(rgb: np.ndarray) -> np.ndarray:
    """RGB uint8 image -> float32 (1, 3, H/2, W/2), white balanced, 0 to 1.

    Halving averages 2 x 2 blocks. An odd last row or column is dropped. Edges are
    repeated until both sides are multiples of 16.
    """
    rgb = rgb[..., :3]
    h, w = rgb.shape[0] // 2, rgb.shape[1] // 2
    if h < 1 or w < 1:
        raise ValueError("image too small")
    half = rgb[: 2 * h, : 2 * w].astype(np.float64).reshape(h, 2, w, 2, 3).mean(axis=(1, 3))
    x = np.minimum(half / background_white(rgb), 1.0)
    pad_h, pad_w = -h % MULTIPLE, -w % MULTIPLE
    x = np.pad(x, ((0, pad_h), (0, pad_w), (0, 0)), mode="edge")
    return x.transpose(2, 0, 1)[None].astype(np.float32)


def nuclei_from_maps(inside: np.ndarray, centre: np.ndarray, p: NetParams) -> np.ndarray:
    """Label image at half resolution. One seed per peak of the centre map, then watershed."""
    mask = inside > p.inside
    if not mask.any():
        return np.zeros(mask.shape, dtype=np.int32)
    d = np.round(gaussian(centre.astype(np.float64), p.seed_smooth), 6)
    size = 2 * p.seed_radius + 1
    top = ndi.maximum_filter(d, size=size, mode="constant", cval=-1.0)
    peak = (d == top) & (d >= p.seed_height) & mask
    seeds, _ = ndi.label(peak, structure=np.ones((3, 3)))
    labels = _watershed(-d, seeds, mask)
    area = np.bincount(labels.ravel())
    keep = area >= p.min_area
    keep[0] = False
    renumber = np.zeros(len(area), dtype=np.int32)
    renumber[keep] = np.arange(1, keep.sum() + 1)
    return renumber[labels]


def mean_per_label(labels: np.ndarray, values: np.ndarray) -> np.ndarray:
    n = int(labels.max())
    total = np.bincount(labels.ravel(), weights=values.astype(np.float64).ravel(),
                        minlength=n + 1)[1:]
    return total / np.maximum(np.bincount(labels.ravel(), minlength=n + 1)[1:], 1)


def centroids_of(labels: np.ndarray) -> np.ndarray:
    rr, cc = np.indices(labels.shape)
    return np.column_stack([mean_per_label(labels, rr), mean_per_label(labels, cc)])


def score_maps(rgb: np.ndarray, maps: np.ndarray, p: NetParams | None = None,
               stain: Params | None = None) -> Result:
    """Maps (3, h, w) in 0..1 plus the original image -> the same Result as version 1.

    `result.dab` still holds the measured brown, used only for the H-score bins.
    Positive or negative is the network's call.
    """
    p, stain = p or NetParams.load(), stain or Params.load()
    h, w = rgb.shape[0] // 2, rgb.shape[1] // 2
    inside, centre, positive = maps[:, :h, :w]
    labels = nuclei_from_maps(inside, centre, p)
    probability = mean_per_label(labels, positive)
    _, dab = separate(rgb, stain.white_percentile)
    half_dab = dab[: 2 * h, : 2 * w].reshape(h, 2, w, 2).mean(axis=(1, 3))
    centres = centroids_of(labels) * 2 + 0.5  # back to full-resolution pixels
    full = np.zeros(rgb.shape[:2], dtype=np.int32)
    full[: 2 * h, : 2 * w] = labels.repeat(2, axis=0).repeat(2, axis=1)
    result = classify(full, centres, mean_per_label(labels, half_dab), stain,
                      positive=probability >= p.positive)
    result.probability = probability
    return result


class Net:
    """Runs models/ki67_net.onnx with onnxruntime (install the `net` extra)."""

    def __init__(self, path):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        self.session = ort.InferenceSession(str(path), options,
                                            providers=["CPUExecutionProvider"])

    def maps(self, rgb: np.ndarray) -> np.ndarray:
        return self.session.run(None, {"image": prepare(rgb)})[0][0]

    def score(self, rgb: np.ndarray, p: NetParams | None = None) -> Result:
        return score_maps(rgb, self.maps(rgb), p)
