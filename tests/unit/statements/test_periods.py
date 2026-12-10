"""Tests for ``pyvalue.statements.periods``: a figure's rows of one year (ADR 0050, ADR 0055).

The made-up figures are ADR 0055's own examples; Aptiv's are real, and so
are CVS's buybacks of 2023 (ADR 0063).

Author: Emre Tezel
"""

from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.db import FoundAs
from pyvalue.statements.periods import Restated, Row, Stated, balance_rows, flow_rows

_FIRST: date = date(2025, 1, 1)
_Q1: date = date(2025, 3, 31)
_H1: date = date(2025, 6, 30)
_NINE: date = date(2025, 9, 30)
_YEAR: date = date(2025, 12, 31)
_STATED: FoundAs = FoundAs.STATED
_SUBTRACTED: FoundAs = FoundAs.SUBTRACTED


def _s(
    rank: int,
    first: date | None,
    last: date,
    value: int | None,
    fact: int,
    rounding: int = 1,
    currency: str = "USD",
) -> Stated:
    """Return one statement resting on one fact."""
    return Stated(rank, first, last, value, currency, rounding, _STATED, (fact,))


def _quarterly(nine: int = 330) -> list[Stated]:
    """ADR 0055's net income: Q1 100; Q2 110 and half 210; Q3 120 and nine months; year 460."""
    return [
        _s(1, _FIRST, _Q1, 100, 1),
        _s(2, date(2025, 4, 1), _H1, 110, 2),
        _s(2, _FIRST, _H1, 210, 3),
        _s(3, date(2025, 7, 1), _NINE, 120, 4),
        _s(3, _FIRST, _NINE, nine, 5),
        _s(4, _FIRST, _YEAR, 460, 6),
    ]


def test_quarters_are_made_from_the_years_to_date() -> None:
    """Q1, Q2 and Q3 printed; Q4 the year less nine months."""
    rows, restated = flow_rows(_quarterly(), _FIRST, _YEAR)

    assert rows == (
        Row(_FIRST, _Q1, 100, "USD", _STATED, (1,)),
        Row(date(2025, 4, 1), _H1, 110, "USD", _STATED, (2,)),
        Row(date(2025, 7, 1), _NINE, 120, "USD", _STATED, (4,)),
        Row(date(2025, 10, 1), _YEAR, 130, "USD", _SUBTRACTED, (6, 5)),
    )
    assert restated == ()


def test_a_stretch_restated_without_being_split_is_one_longer_row() -> None:
    """Option A: nine months 310 less Q3 120 is a half of 190, not the 210 of Q1 and Q2."""
    rows, restated = flow_rows(_quarterly(nine=310), _FIRST, _YEAR)

    assert [(row.first_day, row.last_day, row.value) for row in rows] == [
        (_FIRST, _H1, 190),
        (date(2025, 7, 1), _NINE, 120),
        (date(2025, 10, 1), _YEAR, 150),
    ]
    assert rows[0].found_as is _SUBTRACTED
    assert restated == (Restated(_FIRST, _H1, 210, 190, "USD"),)


def test_the_newer_report_wins_for_a_quarter_it_gives_as_a_difference() -> None:
    """Aptiv 2026: first quarter 5,086 as first printed, 3,032 from the second report."""
    first = date(2026, 1, 1)
    stated = [
        _s(1, first, date(2026, 3, 31), 5086, 1),
        _s(2, date(2026, 4, 1), date(2026, 6, 30), 3274, 2),
        _s(2, first, date(2026, 6, 30), 6306, 3),
    ]

    rows, restated = flow_rows(stated, first, None)

    assert [(row.value, row.found_as) for row in rows] == [(3032, _SUBTRACTED), (3274, _STATED)]
    assert rows[0].facts == (3, 2)
    assert restated == (Restated(first, date(2026, 3, 31), 5086, 3032, "USD"),)


def test_a_figure_that_differs_only_by_rounding_is_the_same_and_the_more_exact_stays() -> None:
    """The author's answer: 210,736 in thousands against 211,000 in millions."""
    stated = [
        _s(1, _FIRST, _Q1, 100_400, 1, rounding=1000),
        _s(2, date(2025, 4, 1), _H1, 110_336, 2, rounding=1000),
        _s(2, _FIRST, _H1, 210_736, 3, rounding=1000),
        _s(3, date(2025, 7, 1), _NINE, 120_000, 4, rounding=1_000_000),
        _s(3, _FIRST, _NINE, 331_000, 5, rounding=1_000_000),
    ]

    rows, restated = flow_rows(stated, _FIRST, None)

    assert [(row.value, row.found_as) for row in rows] == [
        (100_400, _STATED),
        (110_336, _STATED),
        (120_264, _SUBTRACTED),
    ]
    assert restated == ()


def test_a_cash_flow_printed_as_years_to_date_only_has_its_quarters_as_differences() -> None:
    """Q1 50, half 120, nine months 200, year 280: rows 50, 70, 80, 80."""
    stated = [
        _s(1, _FIRST, _Q1, 50, 1),
        _s(2, _FIRST, _H1, 120, 2),
        _s(3, _FIRST, _NINE, 200, 3),
        _s(4, _FIRST, _YEAR, 280, 4),
    ]

    rows, _ = flow_rows(stated, _FIRST, _YEAR)

    assert [(row.value, row.found_as) for row in rows] == [
        (50, _STATED),
        (70, _SUBTRACTED),
        (80, _SUBTRACTED),
        (80, _SUBTRACTED),
    ]


def test_a_line_the_quarterly_reports_leave_out_is_one_row_of_the_year() -> None:
    """Never zero: interest income printed only in the yearly report."""
    rows, _ = flow_rows([_s(4, _FIRST, _YEAR, 40, 1)], _FIRST, _YEAR)

    assert rows == (Row(_FIRST, _YEAR, 40, "USD", _STATED, (1,)),)


def test_a_missing_quarterly_report_leaves_the_rows_around_it_to_the_differences() -> None:
    """No second-quarter report: the third gives the half as nine months less its quarter."""
    stated = [s for s in _quarterly() if s.rank != 2]

    rows, _ = flow_rows(stated, _FIRST, _YEAR)

    assert [(row.last_day, row.value, row.found_as) for row in rows] == [
        (_Q1, 100, _STATED),
        (_H1, 110, _SUBTRACTED),
        (_NINE, 120, _STATED),
        (_YEAR, 130, _SUBTRACTED),
    ]


def test_a_statement_the_checks_left_out_is_not_replaced_by_an_older_one() -> None:
    """ADR 0050: the newest report states it; no older statement takes its place."""
    stated = [*_quarterly()[:3], _s(3, _FIRST, _NINE, None, 5), _s(4, _FIRST, _YEAR, 460, 6)]

    rows, _ = flow_rows(stated, _FIRST, _YEAR)

    assert [(row.last_day, row.value) for row in rows] == [(_Q1, 100), (_H1, 110), (_YEAR, 250)]


def test_a_year_keeps_the_currency_of_its_newest_figure() -> None:
    """A figure the newer report does not state again keeps the old currency, and is left out."""
    stated = [_s(1, _FIRST, _Q1, 80, 1, currency="GBP"), _s(4, _FIRST, _YEAR, 460, 2)]

    rows, _ = flow_rows(stated, _FIRST, _YEAR)

    assert rows == (Row(_FIRST, _YEAR, 460, "USD", _STATED, (2,)),)


def test_a_balance_is_the_newest_reports_figure_of_its_day() -> None:
    """The newer report wins; an amount within rounding of an older, more exact one is that one."""
    stated = [
        _s(1, None, _YEAR, 1_000, 1),
        _s(2, None, _YEAR, 1_200, 2),
        _s(1, None, _H1, 900_400, 3, rounding=1000),
        _s(2, None, _H1, 900_000, 4, rounding=1_000_000),
        _s(3, None, _NINE, None, 5),
    ]

    rows, restated = balance_rows(stated)

    assert [(row.last_day, row.value, row.facts) for row in rows] == [
        (_H1, 900_400, (3,)),
        (_YEAR, 1_200, (2,)),
    ]
    assert restated == (Restated(None, _YEAR, 1_000, 1_200, "USD"),)


_MILLION: int = 1_000_000


@pytest.mark.parametrize(
    ("year", "never_negative", "fourth_quarter"),
    [
        # 2,012 after 2,013, each rounded to a million: nothing happened in the quarter.
        (2012, True, 0),
        # 2,010 is not the same figure as 2,013: something is wrong, and the row says so.
        (2010, True, -3),
        # A small amount the other way can be true.
        (2014, True, 1),
        # So can a small negative of a figure that can be negative, such as income tax.
        (2012, False, -1),
    ],
)
def test_a_negative_difference_within_the_rounding_is_zero_for_a_figure_that_cannot_be_negative(
    year: int, never_negative: bool, fourth_quarter: int
) -> None:
    """ADR 0063: CVS's buybacks of 2023, 2,013 million for nine months and 2,012 for the year."""
    stated = [
        _s(1, _FIRST, _NINE, 2013 * _MILLION, 1, rounding=_MILLION),
        _s(2, _FIRST, _YEAR, year * _MILLION, 2, rounding=_MILLION),
    ]

    rows, _ = flow_rows(stated, _FIRST, _YEAR, never_negative=never_negative)

    assert rows == (
        Row(_FIRST, _NINE, 2013 * _MILLION, "USD", _STATED, (1,)),
        # Zero or not, the row is a difference and rests on both facts.
        Row(date(2025, 10, 1), _YEAR, fourth_quarter * _MILLION, "USD", _SUBTRACTED, (2, 1)),
    )


def test_the_coarser_rounding_of_the_two_amounts_is_the_one_that_counts() -> None:
    """Nine months to the thousand and a year to the million: 400 thousand is within it."""
    stated = [
        _s(1, _FIRST, _NINE, 12_403_000, 1, rounding=1_000),
        _s(2, _FIRST, _YEAR, 12 * _MILLION, 2, rounding=_MILLION),
    ]

    rows, _ = flow_rows(stated, _FIRST, _YEAR, never_negative=True)

    assert [row.value for row in rows] == [12_403_000, 0]


@pytest.mark.parametrize(("never_negative", "first_quarter"), [(True, 0), (False, -29_000)])
def test_a_years_first_row_that_one_report_gives_as_a_difference_follows_the_same_rule(
    never_negative: bool, first_quarter: int
) -> None:
    """Logitech's dividends: six months to the thousand, less a second quarter to 100 thousand."""
    stated = [
        _s(1, _FIRST, _H1, 113_971_000, 1, rounding=1_000),
        _s(1, date(2025, 4, 1), _H1, 114_000_000, 2, rounding=100_000),
    ]

    rows, _ = flow_rows(stated, _FIRST, _YEAR, never_negative=never_negative)

    assert rows == (
        Row(_FIRST, _Q1, first_quarter, "USD", _SUBTRACTED, (1, 2)),
        # The second quarter is the one the report prints, as before.
        Row(date(2025, 4, 1), _H1, 114_000_000, "USD", _STATED, (2,)),
    )


@st.composite
def _years(draw: st.DrawFn) -> tuple[list[Stated], date]:
    """Draw a year's statements by up to six reports, in any order."""
    first = date(2024, 1, 1)
    ends = [date(2024, 3, 31), date(2024, 6, 30), date(2024, 9, 30), date(2024, 12, 31)]
    stated: list[Stated] = []
    fact = 0
    for rank in range(draw(st.integers(1, 6))):
        for index in sorted(draw(st.sets(st.integers(0, 3), max_size=3))):
            fact += 1
            stated.append(_s(rank, first, ends[index], draw(st.integers(-500, 500)), fact))
            if index and draw(st.booleans()):
                fact += 1
                quarter_start = ends[index - 1] + timedelta(days=1)
                value = draw(st.integers(-500, 500))
                stated.append(_s(rank, quarter_start, ends[index], value, fact))
    return draw(st.permutations(stated)), first


@given(_years())
def test_the_rows_never_overlap_and_add_up_to_the_newest_year_to_date(
    year: tuple[list[Stated], date],
) -> None:
    """Whatever the reports state, and in whatever order they are given."""
    stated, first = year

    rows, _ = flow_rows(stated, first, None)
    again, _ = flow_rows(list(reversed(stated)), first, None)

    assert rows == again
    for before, after in zip(rows, rows[1:], strict=False):
        assert before.last_day + timedelta(days=1) == after.first_day
    if rows:
        assert rows[0].first_day == first
        last = rows[-1].last_day
        newest = [s for s in stated if s.first_day == first and s.last_day == last]
        assert sum(row.value for row in rows) in {s.value for s in newest} | {
            s2.value - s3.value
            for s2 in stated
            for s3 in stated
            if s2.rank == s3.rank
            and s2.first_day == first
            and s3.first_day is not None
            and s3.first_day > first
            and s2.value is not None
            and s3.value is not None
            and s3.first_day - timedelta(days=1) == last
            and s2.last_day == s3.last_day
        }


@given(_years())
def test_the_rule_for_a_figure_that_cannot_be_negative_changes_only_a_difference_within_rounding(
    year: tuple[list[Stated], date],
) -> None:
    """ADR 0063: the drawn amounts are exact to a unit, so only a difference of -1 is zero."""
    stated, first = year

    plain, restated = flow_rows(stated, first, None)
    ruled, again = flow_rows(stated, first, None, never_negative=True)

    assert again == restated
    assert [(row.first_day, row.last_day) for row in ruled] == [
        (row.first_day, row.last_day) for row in plain
    ]
    for index, (before, after) in enumerate(zip(plain, ruled, strict=True)):
        # A year's first row is a difference only where no report prints it.
        difference = index > 0 or before.found_as is _SUBTRACTED
        assert after.value == (0 if difference and before.value == -1 else before.value)
