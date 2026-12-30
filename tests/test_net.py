import numpy as np
import pytest
from synthetic import make_tile

from dpscore.net import NetParams, nuclei_from_maps, prepare, score_maps

P = NetParams()


def bump(shape, centres, radius=7):
    """Perfect network output for round nuclei: inside map and centre map."""
    yy, xx = np.indices(shape)
    d = np.min([np.hypot(yy - r, xx - c) for r, c in centres], axis=0)
    return (d <= radius).astype(float), np.clip(1 - d / radius, 0, 1)


def test_two_touching_nuclei_become_two():
    inside, centre = bump((48, 64), [(24, 22), (24, 35)])
    assert nuclei_from_maps(inside, centre, P).max() == 2


def test_empty_map_gives_no_nuclei():
    zero = np.zeros((32, 32))
    assert nuclei_from_maps(zero, zero, P).max() == 0


def test_prepare_shape_padding_and_white():
    img = np.full((101, 75, 3), (200, 180, 160), np.uint8)
    x = prepare(img)
    assert x.shape == (1, 3, 64, 48) and x.dtype == np.float32
    np.testing.assert_allclose(x, 1.0)  # the tint of the glass is gone
    with pytest.raises(ValueError):
        prepare(np.zeros((1, 1, 3), np.uint8))


def test_score_uses_the_positive_map():
    img, centres, positive = make_tile(5, 15)
    inside, centre = bump((200, 200), centres / 2, radius=5)
    near_positive, _ = bump((200, 200), centres[positive] / 2, radius=8)
    result = score_maps(img, np.stack([inside, centre, near_positive]), P)
    assert (result.summary["nuclei"], result.summary["positive"]) == (20, 5)
    assert result.summary["labeling_index"] == 25
    found = result.centroids[np.lexsort(result.centroids.T)]
    np.testing.assert_allclose(found, centres[np.lexsort(centres.T)], atol=1.5)
    assert result.labels.shape == img.shape[:2]
