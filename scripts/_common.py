"""Shared helpers for the command-line scripts."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SAMPLES = ROOT / "data" / "samples"


def load_rgb(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"))


def load_split(split: str):
    """Yield (name, image, truth centroids, truth positive flags)."""
    from dpscore.evaluate import read_ground_truth

    for path in sorted((SAMPLES / split).glob("*.png")):
        if path.stem.endswith("_mask"):
            continue
        truth = read_ground_truth(load_rgb(path.with_name(f"{path.stem}_mask.png")))
        yield path.stem, load_rgb(path), *truth
