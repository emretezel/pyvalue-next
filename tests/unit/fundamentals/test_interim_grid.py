"""Tests for ``pyvalue.fundamentals.interim_grid``: which interim dates fit a fiscal year.

The named cases are the shapes measured in the saved payloads on 2026-11-30
(ADR 0034).

Author: Emre Tezel
"""

from datetime import date, timedelta

from hypothesis import given
from hypothesis import strategies as st

from pyvalue.fundamentals.interim_grid import Cadence, Grid, running_grid, within, year_grid

_YEAR_BEFORE = date(2024, 12, 31)
_YEAR_END = date(2025, 12, 31)
_QUARTERS = (date(2025, 3, 31), date(2025, 6, 30), date(2025, 9, 30), date(2025, 12, 31))


def test_four_calendar_quarters_ending_on_the_year_end_are_quarters() -> None:
    """The common case, nine years in ten."""
    assert year_grid(_YEAR_BEFORE, _YEAR_END, _QUARTERS) == Grid(Cadence.QUARTERS, _QUARTERS)


def test_two_half_years_ending_on_the_year_end_are_halves() -> None:
    """An Australian or London company."""
    halves = (date(2025, 6, 30), date(2025, 12, 31))

    assert year_grid(_YEAR_BEFORE, _YEAR_END, halves) == Grid(Cadence.HALVES, halves)


def test_quarters_of_thirteen_weeks_are_quarters() -> None:
    """A retailer's year of 52 weeks: quarters of 91 days, from the end of January."""
    year_before = date(2024, 2, 3)
    dates = tuple(year_before + timedelta(days=91 * step) for step in range(1, 5))

    assert year_grid(year_before, dates[-1], dates) == Grid(Cadence.QUARTERS, dates)


def test_dates_outside_the_year_are_not_looked_at() -> None:
    """The quarters of the year before and of the running year belong to other years."""
    dates = (date(2024, 9, 30), date(2024, 12, 31), *_QUARTERS, date(2026, 3, 31))

    assert year_grid(_YEAR_BEFORE, _YEAR_END, dates) == Grid(Cadence.QUARTERS, _QUARTERS)


def test_a_missing_quarter_is_not_read_as_a_half() -> None:
    """Measured: with the second quarter missing, a looser walk took the first for a half."""
    dates = (date(2025, 3, 31), date(2025, 9, 30), date(2025, 12, 31))

    assert year_grid(_YEAR_BEFORE, _YEAR_END, dates) is None


def test_a_stray_row_between_quarters_spoils_the_year() -> None:
    """Which row covers what can no longer be told."""
    dates = (*_QUARTERS, date(2025, 11, 30))

    assert year_grid(_YEAR_BEFORE, _YEAR_END, dates) is None


def test_quarters_that_do_not_end_on_the_year_end_are_not_read() -> None:
    """The last quarter is missing: the year end has no interim row."""
    assert year_grid(_YEAR_BEFORE, _YEAR_END, _QUARTERS[:3]) is None


def test_a_year_without_interim_dates_has_no_grid_and_nothing_within_it() -> None:
    """The caller tells a company reporting yearly only from one with irregular dates."""
    assert year_grid(_YEAR_BEFORE, _YEAR_END, ()) is None
    assert within(_YEAR_BEFORE, _YEAR_END, (date(2024, 6, 30),)) == ()


def test_the_running_year_goes_on_with_the_latest_years_cadence() -> None:
    """Two quarters after the year end are the running year's first two."""
    dates = (*_QUARTERS, date(2026, 3, 31), date(2026, 6, 30))

    assert running_grid(Cadence.QUARTERS, _YEAR_END, dates) == Grid(
        Cadence.QUARTERS, (date(2026, 3, 31), date(2026, 6, 30))
    )


def test_a_running_half_year_follows_a_year_of_halves() -> None:
    """A half-year reporter's next half."""
    assert running_grid(Cadence.HALVES, _YEAR_END, (date(2026, 6, 30),)) == Grid(
        Cadence.HALVES, (date(2026, 6, 30),)
    )


def test_running_dates_that_skip_a_step_do_not_go_on_with_the_year() -> None:
    """A lone row nine months after the year end, as in the sample payloads."""
    assert running_grid(Cadence.QUARTERS, _YEAR_END, (date(2026, 9, 30),)) is None


def test_a_quarter_after_a_year_of_halves_does_not_go_on_with_it() -> None:
    """The cadence is the latest year's."""
    assert running_grid(Cadence.HALVES, _YEAR_END, (date(2026, 3, 31),)) is None


def test_more_running_dates_than_a_year_holds_are_not_read() -> None:
    """Five quarters after the year end: the yearly list is behind, and they span two years."""
    dates = tuple(_YEAR_END + timedelta(days=91 * step) for step in range(1, 6))

    assert running_grid(Cadence.QUARTERS, _YEAR_END, dates) is None


def test_no_running_date_gives_no_grid() -> None:
    """The latest fiscal year is the newest row."""
    assert running_grid(Cadence.QUARTERS, _YEAR_END, _QUARTERS) is None


_STEP = {Cadence.QUARTERS: st.integers(80, 100), Cadence.HALVES: st.integers(170, 195)}


@st.composite
def _spaced_year(draw: st.DrawFn) -> tuple[Cadence, date, tuple[date, ...]]:
    """Return a cadence, the end of the year before, and a year of dates spaced by it."""
    cadence = draw(st.sampled_from(Cadence))
    start = draw(st.dates(min_value=date(2000, 1, 1), max_value=date(2030, 1, 1)))
    dates: list[date] = []
    day = start
    for _ in range(cadence.per_year):
        day += timedelta(days=draw(_STEP[cadence]))
        dates.append(day)
    return cadence, start, tuple(dates)


@given(_spaced_year())
def test_dates_spaced_within_the_span_are_read_with_their_cadence(
    year: tuple[Cadence, date, tuple[date, ...]],
) -> None:
    """Any spacing within the span of a cadence is that cadence."""
    cadence, start, dates = year

    assert year_grid(start, dates[-1], dates) == Grid(cadence, dates)


@given(_spaced_year(), st.data())
def test_dropping_any_one_date_never_gives_a_grid(
    year: tuple[Cadence, date, tuple[date, ...]], data: st.DataObject
) -> None:
    """In particular, three quarters are never read as halves."""
    _, start, dates = year
    dropped = data.draw(st.integers(0, len(dates) - 2))
    kept = dates[:dropped] + dates[dropped + 1 :]

    assert year_grid(start, dates[-1], kept) is None


@given(
    st.sampled_from(Cadence),
    st.lists(st.integers(1, 400), min_size=1, max_size=8),
)
def test_the_running_year_never_has_more_dates_than_its_cadence_holds(
    cadence: Cadence, offsets: list[int]
) -> None:
    """Every date it gives is after the year end and one step from the one before."""
    dates = [_YEAR_END + timedelta(days=offset) for offset in offsets]

    grid = running_grid(cadence, _YEAR_END, dates)

    if grid is not None:
        assert 1 <= len(grid.dates) <= cadence.per_year
        points = (_YEAR_END, *grid.dates)
        for earlier, later in zip(points, points[1:], strict=False):
            assert cadence.spaced((later - earlier).days)
