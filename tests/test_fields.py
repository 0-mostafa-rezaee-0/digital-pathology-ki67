import pytest

from dpscore.fields import (
    field_bootstrap,
    global_index,
    hotspot_by_luck,
    hotspot_index,
    wilson,
)


def test_global_adds_cells_and_does_not_average_percentages():
    assert global_index([10, 0], [20, 80]) == pytest.approx(10)  # not (50 + 0) / 2


def test_hotspot_skips_tiny_fields():
    index, where = hotspot_index([3, 20, 10], [3, 100, 100])
    assert (index, where) == (20.0, 1)
    with pytest.raises(ValueError):
        hotspot_index([1], [10])


def test_wilson_matches_a_textbook_value():
    low, high = wilson(20, 100)
    assert (low, high) == pytest.approx((13.34, 28.88), abs=0.01)
    assert wilson(0, 50)[0] == 0


def test_uneven_fields_are_less_certain_than_even_ones():
    even, patchy = field_bootstrap([20] * 10, [100] * 10), field_bootstrap([0, 40] * 5, [100] * 10)
    assert even == pytest.approx([20, 20])
    assert patchy[1] - patchy[0] > 15


def test_picking_the_maximum_finds_a_hotspot_where_there_is_none():
    assert hotspot_by_luck(20, [100] * 20) > 25
    assert hotspot_by_luck(20, [10000] * 20) < 21
