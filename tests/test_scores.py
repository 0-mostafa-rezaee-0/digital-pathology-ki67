import numpy as np
import pytest

from dpscore import scores as s


def test_labeling_index():
    assert s.labeling_index(30, 200) == 15.0


def test_tps_counts_only_tumour_cells():
    assert s.tumor_proportion_score(60, 120) == 50.0


def test_cps_adds_immune_cells_and_is_capped_at_100():
    assert s.combined_positive_score(10, 15, 100) == 25.0
    assert s.combined_positive_score(90, 40, 100) == 100.0


@pytest.mark.parametrize("cells, expected", [
    ((100, 0, 0, 0), 0), ((0, 100, 0, 0), 100), ((0, 0, 0, 100), 300),
    ((40, 30, 20, 10), 100),  # 30 + 2*20 + 3*10
])
def test_h_score(cells, expected):
    assert s.h_score(*cells) == pytest.approx(expected)


def test_nmr_is_membrane_share_of_total():
    np.testing.assert_allclose(s.normalized_membrane_ratio([1, 3, 0], [1, 1, 2]), [0.5, 0.75, 0])


def test_low_nmr_is_the_positive_direction():
    assert s.nmr_positive([0.4, 0.5, 0.56, 0.9])      # 75% at or below 0.56
    assert not s.nmr_positive([0.4, 0.5, 0.57, 0.9])  # only 50%


@pytest.mark.parametrize("call", [
    lambda: s.labeling_index(0, 0),
    lambda: s.labeling_index(5, 4),
    lambda: s.tumor_proportion_score(5, 4),
    lambda: s.combined_positive_score(1, -1, 10),
    lambda: s.h_score(-1, 2, 0, 0),
    lambda: s.normalized_membrane_ratio([1], [1, 2]),
    lambda: s.normalized_membrane_ratio([0], [0]),
    lambda: s.nmr_positive([]),
])
def test_impossible_inputs_are_refused(call):
    with pytest.raises(ValueError):
        call()
