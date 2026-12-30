import json

import numpy as np
import pytest
from PIL import Image
from skimage.color import rgb_from_hdx
from synthetic import make_tile

from dpscore.__main__ import main
from dpscore.evaluate import counts, match, metrics, read_ground_truth
from dpscore.pipeline import score_image
from dpscore.stain import separate, stain_matrix


def test_deconvolution_recovers_known_amounts():
    white = np.array([255.0, 255.0, 255.0])
    od = 0.3 * stain_matrix()[0] + 0.5 * stain_matrix()[1]
    img = np.full((20, 20, 3), 255, np.uint8)
    img[5:8, 5:8] = np.round(white * 10 ** (-od))
    hema, dab = separate(img)
    assert hema[6, 6] == pytest.approx(0.3, abs=0.02)
    assert dab[6, 6] == pytest.approx(0.5, abs=0.02)
    assert hema[0, 0] == dab[0, 0] == 0


def test_dye_vectors_agree_with_scikit_image():
    """An independent copy of the published vectors (it keeps more decimals)."""
    theirs = rgb_from_hdx[:2] / np.linalg.norm(rgb_from_hdx[:2], axis=1, keepdims=True)
    np.testing.assert_allclose(stain_matrix()[:2], theirs, atol=0.01)


@pytest.mark.parametrize("positive, negative", [(0, 20), (5, 15), (12, 12), (20, 0)])
def test_known_index_is_found_exactly(positive, negative):
    img, centres, truth = make_tile(positive, negative)
    result = score_image(img)
    assert result.summary["nuclei"] == positive + negative
    assert result.summary["labeling_index"] == pytest.approx(
        100 * positive / (positive + negative))
    assert metrics(counts(result, centres, truth))["detection_f1"] == 1.0


def test_colour_cast_does_not_change_the_answer():
    plain, _, _ = make_tile(6, 18, white=(245, 245, 245))
    tinted, _, _ = make_tile(6, 18, white=(235, 215, 200))
    assert score_image(plain).summary["positive"] == score_image(tinted).summary["positive"] == 6


def test_empty_glass_gives_no_score():
    result = score_image(np.full((128, 128, 3), 240, np.uint8))
    assert result.summary["nuclei"] == 0
    assert result.summary["labeling_index"] is None


def test_touching_nuclei_are_split():
    img = np.full((120, 120, 3), 240, np.uint8)
    yy, xx = np.indices((120, 120))
    for c in (48, 71):
        img[(yy - 60) ** 2 + (xx - c) ** 2 <= 13**2] = (90, 110, 170)
    assert score_image(img).summary["nuclei"] == 2


def test_rejects_greyscale():
    with pytest.raises(ValueError):
        score_image(np.zeros((10, 10), np.uint8))


def test_ground_truth_reader():
    mask = np.zeros((60, 60, 3), np.uint8)
    mask[5:15, 5:15] = (255, 0, 0)
    mask[30:40, 30:40] = (0, 0, 255)
    mask[50:52, 50:52] = (0, 0, 255)  # speck, ignored
    xy, pos = read_ground_truth(mask)
    np.testing.assert_allclose(xy, [[9.5, 9.5], [34.5, 34.5]])
    assert pos.tolist() == [True, False]


def test_matching_is_one_to_one():
    pairs = match(np.array([[0.0, 0.0], [0.0, 1.0]]), np.array([[0.0, 0.0]]))
    assert pairs.tolist() == [[0, 0]]
    assert len(match(np.array([[0.0, 0.0]]), np.array([[0.0, 11.0]]))) == 0


def test_command_line(tmp_path, capsys):
    img, _, _ = make_tile(5, 15)
    Image.fromarray(img).save(tmp_path / "tile.png")
    main([str(tmp_path / "tile.png"), "--json", "--overlay", str(tmp_path / "out.png")])
    assert json.loads(capsys.readouterr().out)["labeling_index"] == 25.0
    assert Image.open(tmp_path / "out.png").size == (400, 400)
