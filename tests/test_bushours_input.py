"""Input checks of bushours, found in the 2026-10 review."""

import numpy as np
import pytest

import busdayaxis


@pytest.mark.parametrize("bushours", [[], (9, 9), {d: [] for d in range(7)}])
def test_a_week_without_business_hours_raises(bushours):
    with pytest.raises(ValueError, match="no business hours"):
        busdayaxis.BusdayMap(bushours=bushours)


def test_a_closed_day_is_still_allowed():
    busday_map = busdayaxis.BusdayMap(bushours={"Mon": []})
    # Monday closed, Tuesday full: Mon 10:00 and Tue 00:00 share a position.
    pos = busday_map.to_busday(
        np.array(["2025-01-06T10:00", "2025-01-07T00:00"], dtype="datetime64[m]")
    )
    assert pos[0] == pytest.approx(pos[1])


@pytest.mark.parametrize("end", ["24:00", "24:00:00"])
def test_midnight_at_the_end_as_text(end):
    by_text = busdayaxis.BusdayMap(bushours=("09:00", end))
    by_number = busdayaxis.BusdayMap(bushours=(9, 24))
    assert by_text._bushours == by_number._bushours


def test_numpy_numbers_as_hours_and_weekdays():
    by_numpy = busdayaxis.BusdayMap(
        bushours={np.int64(0): (np.int64(9), np.float32(17.5))}
    )
    by_python = busdayaxis.BusdayMap(bushours={0: (9, 17.5)})
    assert by_numpy._bushours == by_python._bushours


def test_the_same_weekday_twice_raises():
    with pytest.raises(ValueError, match=r"Mon.*twice"):
        busdayaxis.BusdayMap(bushours={"Mon": (9, 17), 0: (10, 12)})
