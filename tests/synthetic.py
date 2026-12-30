"""Draw a fake IHC tile where the right answer is known exactly."""

import numpy as np

from dpscore.stain import stain_matrix


def make_tile(positive: int, negative: int, size: int = 400, step: int = 50,
              radius: int = 11, white=(240, 238, 232), seed: int = 0):
    """Non-touching round nuclei on a grid, coloured with the Beer-Lambert law."""
    n = positive + negative
    per_row = (size - step) // step
    assert n <= per_row**2, "too many nuclei for this tile"
    rng = np.random.default_rng(seed)
    spots = rng.permutation(per_row**2)[:n]
    yy, xx = np.indices((size, size))
    hema, dab = np.zeros((size, size)), np.zeros((size, size))
    centres = []
    for k, spot in enumerate(spots):
        r, c = step * (spot // per_row + 1), step * (spot % per_row + 1)
        disc = (yy - r) ** 2 + (xx - c) ** 2 <= radius**2
        (dab if k < positive else hema)[disc] = 0.7 if k < positive else 0.35
        centres.append((r, c))
    vectors = stain_matrix()
    od = hema[..., None] * vectors[0] + dab[..., None] * vectors[1]
    rgb = np.asarray(white) * 10.0 ** (-od) + rng.normal(0, 1.5, (size, size, 3))
    is_positive = np.arange(n) < positive
    return np.clip(np.round(rgb), 0, 255).astype(np.uint8), np.array(centres), is_positive
