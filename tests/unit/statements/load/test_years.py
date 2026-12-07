"""Tests for ``pyvalue.statements.load.years``: a company's fiscal years (ADR 0050, ADR 0055).

Author: Emre Tezel
"""

from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from pyvalue.statements.load.years import Year, YearlyPeriods, fiscal_years


def _year(first: tuple[int, int, int], last: tuple[int, int, int]) -> tuple[date, date]:
    """A period from two days."""
    return date(*first), date(*last)


def test_a_yearly_report_gives_its_own_year_and_its_comparative_years() -> None:
    """A 10-K shows three years; the oldest reports reach back before the window."""
    years, differ = fiscal_years(
        [
            YearlyPeriods(
                0,
                _year((2025, 1, 1), (2025, 12, 31)),
                frozenset(
                    {
                        _year((2023, 1, 1), (2023, 12, 31)),
                        _year((2024, 1, 1), (2024, 12, 31)),
                        _year((2025, 1, 1), (2025, 12, 31)),
                    }
                ),
            )
        ],
        [],
    )

    assert years == (
        Year(date(2023, 1, 1), date(2023, 12, 31)),
        Year(date(2024, 1, 1), date(2024, 12, 31)),
        Year(date(2025, 1, 1), date(2025, 12, 31)),
    )
    assert differ == ()


def test_a_transition_reports_short_year_is_a_year_and_a_stub_comparative_is_not() -> None:
    """10-KT: six months of its own; a two-month stub in a comparative column is no year."""
    transition = _year((2025, 7, 1), (2025, 12, 31))
    years, _ = fiscal_years(
        [
            YearlyPeriods(
                1,
                transition,
                frozenset(
                    {
                        transition,
                        _year((2024, 7, 1), (2025, 6, 30)),
                        _year((2024, 5, 1), (2024, 6, 30)),
                    }
                ),
            )
        ],
        [],
    )

    assert [(year.first_day, year.last_day) for year in years] == [
        _year((2024, 7, 1), (2025, 6, 30)),
        transition,
    ]


def test_a_53_week_year_is_a_year() -> None:
    """Home Depot's year of 2023 ran from 30 January 2023 to 28 January 2024; 2024 had 53 weeks."""
    long_year = _year((2024, 1, 29), (2025, 2, 2))
    years, _ = fiscal_years([YearlyPeriods(0, long_year, frozenset({long_year}))], [])

    assert years == (Year(*long_year),)


def test_a_period_that_overlaps_a_year_without_matching_it_is_reported() -> None:
    """The newer report's year stands; the older one is reported."""
    years, differ = fiscal_years(
        [
            YearlyPeriods(1, _year((2025, 1, 1), (2025, 12, 31)), frozenset()),
            YearlyPeriods(0, _year((2024, 7, 1), (2025, 6, 30)), frozenset()),
        ],
        [],
    )

    assert years == (Year(date(2025, 1, 1), date(2025, 12, 31)),)
    assert differ == (_year((2024, 7, 1), (2025, 6, 30)),)


def test_a_quarterly_report_after_the_last_year_opens_the_running_year() -> None:
    """It starts the day after the last year ended, and has no last day."""
    year = _year((2025, 2, 3), (2026, 2, 1))

    years, _ = fiscal_years([YearlyPeriods(0, year, frozenset({year}))], [date(2026, 5, 3)])

    assert years[-1] == Year(date(2026, 2, 2), None)


@given(
    st.lists(
        st.tuples(st.dates(date(2010, 1, 1), date(2030, 1, 1)), st.integers(90, 400)),
        max_size=8,
    )
)
def test_fiscal_years_never_overlap_and_hold_each_reports_own_year_or_report_it(
    drawn: list[tuple[date, int]],
) -> None:
    """Whatever the reports say, the years never share a day."""
    reports = [
        YearlyPeriods(rank, (first, date.fromordinal(first.toordinal() + days)), frozenset())
        for rank, (first, days) in enumerate(drawn)
    ]

    years, differ = fiscal_years(reports, [])

    closed = [(year.first_day, year.last_day) for year in years]
    for one, other in zip(closed, closed[1:], strict=False):
        assert one[1] is not None and one[1] < other[0]
    for report in reports:
        assert report.own_year in closed or report.own_year in differ
