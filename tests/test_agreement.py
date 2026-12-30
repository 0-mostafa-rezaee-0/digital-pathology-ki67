import numpy as np
import pytest

from dpscore.agreement import concordance, mean_interval, split_error, summary


def test_summary_by_hand():
    s = summary([12, 18, 30], [10, 20, 24])
    assert s["mae"] == pytest.approx((2 + 2 + 6) / 3)
    assert s["bias"] == pytest.approx((2 - 2 + 6) / 3)
    assert s["worst"] == 6
    assert s["limits"][0] < s["bias"] < s["limits"][1]


def test_concordance_punishes_a_constant_shift():
    a = np.array([1.0, 2, 3, 4])
    assert concordance(a, a) == pytest.approx(1)
    assert concordance(a + 5, a) < 0.2  # correlation would still be 1


def test_error_parts_add_up_to_the_error():
    # Truth 20 of 100. Tool found 60, of which 50 match; 18 of those are truly brown.
    parts = split_error(pred_pos=21, pred=60, true_pos=20, true=100, matched=50,
                        match_pred_pos=17, match_true_pos=18)
    assert parts["missed"] == pytest.approx(16)
    assert parts["colour"] == pytest.approx(-2)
    assert parts["extra"] == pytest.approx(1)
    assert sum(parts.values()) == pytest.approx(100 * 21 / 60 - 20)


def test_groups_make_the_interval_wider():
    # Ten regions of 20 identical tiles hold ten pieces of evidence, not 200.
    values = np.repeat(np.random.default_rng(0).normal(5, 2, 10), 20)
    by_region = mean_interval(values, np.repeat(np.arange(10), 20))
    by_tile = mean_interval(values, np.arange(200))
    assert by_region[1] - by_region[0] > 2 * (by_tile[1] - by_tile[0])


def test_bad_input():
    with pytest.raises(ValueError):
        summary([], [])
    with pytest.raises(ValueError):
        split_error(0, 0, 1, 10, 0, 0, 0)
