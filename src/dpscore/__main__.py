"""Command line: python -m dpscore image.png [--net MODEL] [--overlay out.png] [--json]"""

import argparse
import json

import numpy as np
from PIL import Image

from .pipeline import score_image


def draw_overlay(rgb: np.ndarray, result) -> np.ndarray:
    """Outline positive nuclei in red and negative ones in blue."""
    lab = result.labels
    edge = np.zeros(lab.shape, bool)
    edge[1:, :] |= lab[1:, :] != lab[:-1, :]
    edge[:, 1:] |= lab[:, 1:] != lab[:, :-1]
    is_positive = np.concatenate([[False], result.positive])[lab]
    out = rgb.copy()
    out[edge & (lab > 0) & is_positive] = (220, 30, 30)
    out[edge & (lab > 0) & ~is_positive] = (30, 80, 220)
    return out


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="dpscore", description=(
        "Ki-67 digital score for one IHC tile at 40x (research demo, not for diagnosis)."))
    parser.add_argument("image")
    parser.add_argument("--overlay", help="save the image with outlined nuclei here")
    parser.add_argument("--json", action="store_true", help="print JSON only")
    parser.add_argument("--net", metavar="MODEL", help=(
        "use the version 2 network, for example models/ki67_net.onnx"))
    args = parser.parse_args(argv)
    rgb = np.asarray(Image.open(args.image).convert("RGB"))
    if args.net:
        from .net import Net

        result = Net(args.net).score(rgb)
    else:
        result = score_image(rgb)
    s = result.summary
    if args.json:
        print(json.dumps(s))
    elif not s["nuclei"]:
        print("No nuclei found.")
    else:
        print(f"Nuclei: {s['nuclei']} ({s['positive']} positive, {s['negative']} negative)")
        print(f"Ki-67 labeling index: {s['labeling_index']:.1f}%")
        print(f"H-score: {s['h_score']:.0f} / 300")
    if args.overlay:
        Image.fromarray(draw_overlay(rgb, result)).save(args.overlay)


if __name__ == "__main__":
    main()
