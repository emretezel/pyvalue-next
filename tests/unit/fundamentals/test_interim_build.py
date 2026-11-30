"""Tests for ``pyvalue.fundamentals.interim_build``: how a year's interim values are built.

The named cases are shapes measured in the saved payloads on 2026-11-30
(ADR 0034). The property tests build values the way each build does and
check that the build is recognised.

Author: Emre Tezel
"""

from itertools import accumulate

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.fundamentals.interim_build import (
    Build,
    fitting_builds,
    statement_build,
    stored_months,
)
from pyvalue.fundamentals.interim_grid import Cadence

_Q, _H = Cadence.QUARTERS, Cadence.HALVES
_PARTS, _TO_DATE, _HALVES = Build.PARTS, Build.YEAR_TO_DATE, Build.HALVES_INSIDE_QUARTERS


def test_quarters_that_add_up_to_the_year_are_parts() -> None:
    """Apple's revenue: four quarters, one year."""
    assert fitting_builds(_Q, 1000, [240, 250, 245, 265]) == {_PARTS}


def test_a_running_total_that_ends_on_the_year_is_year_to_date() -> None:
    """Depreciation reported to date: 3, 6, 9 and 12 months."""
    assert fitting_builds(_Q, 400, [100, 200, 300, 400]) == {_TO_DATE}


def test_a_running_total_of_a_buyback_grows_more_negative_and_is_year_to_date() -> None:
    """The size grows; the sign does not matter."""
    assert fitting_builds(_Q, -80, [-20, -40, -60, -80]) == {_TO_DATE}


def test_a_series_that_falls_before_ending_on_the_year_is_not_year_to_date() -> None:
    """Quarters with the year written into the last row, as for SHE 000975's dividends.

    8, 1,022 and 27 are quarters; read as year to date, 27 would be nine months.
    """
    assert fitting_builds(_Q, 1013, [8, 1022, 27, 1013]) == frozenset()


def test_the_second_and_fourth_rows_making_the_year_are_halves_inside_quarters() -> None:
    """BAMNB.AS's revenue of 2023: the first and third rows are half of the next."""
    assert fitting_builds(_Q, 6270, [1484, 2969, 1651, 3302]) == {_HALVES}


def test_two_halves_that_add_up_are_parts_and_a_half_that_ends_on_the_year_is_to_date() -> None:
    """A half-year reporter's own rows."""
    assert fitting_builds(_H, 600, [250, 350]) == {_PARTS}
    assert fitting_builds(_H, 600, [250, 600]) == {_TO_DATE}


def test_a_dividend_paid_once_a_year_fits_every_build() -> None:
    """0, 0, 0, 5 adds up to 5, builds up to it, and the 2nd plus the 4th make it."""
    assert fitting_builds(_Q, 5, [0, 0, 0, 5]) == {_PARTS, _TO_DATE, _HALVES}


def test_values_within_the_tolerance_of_the_year_fit() -> None:
    """1%: the provider's rounding of each quarter."""
    assert fitting_builds(_Q, 1000, [250, 250, 250, 259]) == {_PARTS}
    assert fitting_builds(_Q, 1000, [250, 250, 250, 261]) == frozenset()


@pytest.mark.parametrize(
    ("year", "values"),
    [(None, [1, 2, 3, 4]), (10, [1, None, 3, 4]), (10, [1, 2, 3])],
    ids=["the year gives none", "a row gives none", "a row too few"],
)
def test_nothing_fits_when_a_value_is_missing(year: int | None, values: list[int | None]) -> None:
    """Nothing can be proven then."""
    assert fitting_builds(_Q, year, values) == frozenset()


def test_the_build_most_figures_fit_on_their_own_is_the_statements() -> None:
    """Revenue and net income are parts; depreciation to date is outvoted."""
    fits = [frozenset({_PARTS}), frozenset({_PARTS}), frozenset({_TO_DATE}), frozenset()]

    assert statement_build(fits) is _PARTS


def test_a_figure_that_several_builds_fit_has_no_vote() -> None:
    """A dividend paid once does not decide; the one depreciation to date does."""
    fits = [frozenset({_PARTS, _TO_DATE, _HALVES}), frozenset({_TO_DATE})]

    assert statement_build(fits) is _TO_DATE


def test_a_tie_goes_to_parts_and_no_vote_to_the_first_build_some_figure_fits() -> None:
    """Parts is what an interim row is nine years in ten."""
    assert statement_build([frozenset({_TO_DATE}), frozenset({_PARTS})]) is _PARTS
    assert statement_build([frozenset({_TO_DATE, _HALVES})]) is _TO_DATE


def test_when_no_figure_fits_the_length_is_not_known() -> None:
    """The statement's rows of the year are then left out."""
    assert statement_build([frozenset(), frozenset()]) is None
    assert statement_build([]) is None


def test_the_length_of_each_value_by_cadence_and_build() -> None:
    """A value in brackets in the module's table is not stored."""
    assert stored_months(_Q, _PARTS) == (3, 3, 3, 3)
    assert stored_months(_Q, _TO_DATE) == (3, 6, 9, None)
    assert stored_months(_Q, _HALVES) == (None, 6, None, 6)
    assert stored_months(_H, _PARTS) == (6, 6)
    assert stored_months(_H, _TO_DATE) == (6, None)


def test_halves_inside_halves_do_not_exist() -> None:
    """``fitting_builds`` never gives it for halves."""
    with pytest.raises(ValueError, match="halves_inside_quarters"):
        stored_months(_H, _HALVES)


@pytest.mark.parametrize("cadence", list(Cadence))
@pytest.mark.parametrize("build", list(Build))
def test_a_stored_length_is_never_a_year(cadence: Cadence, build: Build) -> None:
    """A twelve-month value is the year itself, which is stored once."""
    if (cadence, build) == (_H, _HALVES):
        return
    assert 12 not in stored_months(cadence, build)
    assert len(stored_months(cadence, build)) == cadence.per_year


_AMOUNTS = st.integers(min_value=1, max_value=10**12)


@given(st.lists(_AMOUNTS, min_size=4, max_size=4))
def test_any_four_positive_quarters_are_parts_against_their_sum(quarters: list[int]) -> None:
    """The year is what the quarters add up to."""
    assert _PARTS in fitting_builds(_Q, sum(quarters), quarters)


@given(st.lists(_AMOUNTS, min_size=4, max_size=4))
def test_the_running_totals_of_any_positive_quarters_are_year_to_date(quarters: list[int]) -> None:
    """Cumulated, they build up to the year and end on it."""
    totals = list(accumulate(quarters))

    assert _TO_DATE in fitting_builds(_Q, totals[-1], totals)


@given(_AMOUNTS, _AMOUNTS)
def test_two_halves_each_split_into_a_made_up_quarter_are_halves_inside_quarters(
    first: int, second: int
) -> None:
    """The provider writes half of each half-year into the row before it."""
    values = [first // 2, first, second // 2, second]

    assert _HALVES in fitting_builds(_Q, first + second, values)
