"""Tests for ``pyvalue.statements.periods``: a figure's rows of one year (ADR 0050, ADR 0055).

The made-up figures are ADR 0055's own examples; Aptiv's are real, and so
are CVS's buybacks of 2023 (ADR 0063) and Exelon's share issuance of 2020
(ADR 0064).

Author: Emre Tezel
"""

from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.db import FoundAs
from pyvalue.statements.periods import Joined, Restated, Row, Stated, balance_rows, flow_rows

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
    rows, restated, _ = flow_rows(_quarterly(), _FIRST, _YEAR)

    assert rows == (
        Row(_FIRST, _Q1, 100, "USD", _STATED, (1,)),
        Row(date(2025, 4, 1), _H1, 110, "USD", _STATED, (2,)),
        Row(date(2025, 7, 1), _NINE, 120, "USD", _STATED, (4,)),
        Row(date(2025, 10, 1), _YEAR, 130, "USD", _SUBTRACTED, (6, 5)),
    )
    assert restated == ()


def test_a_stretch_restated_without_being_split_is_one_longer_row() -> None:
    """Option A: nine months 310 less Q3 120 is a half of 190, not the 210 of Q1 and Q2."""
    rows, restated, _ = flow_rows(_quarterly(nine=310), _FIRST, _YEAR)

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

    rows, restated, _ = flow_rows(stated, first, None)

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

    rows, restated, _ = flow_rows(stated, _FIRST, None)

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

    rows, _, _ = flow_rows(stated, _FIRST, _YEAR)

    assert [(row.value, row.found_as) for row in rows] == [
        (50, _STATED),
        (70, _SUBTRACTED),
        (80, _SUBTRACTED),
        (80, _SUBTRACTED),
    ]


def test_a_line_the_quarterly_reports_leave_out_is_one_row_of_the_year() -> None:
    """Never zero: interest income printed only in the yearly report."""
    rows, _, _ = flow_rows([_s(4, _FIRST, _YEAR, 40, 1)], _FIRST, _YEAR)

    assert rows == (Row(_FIRST, _YEAR, 40, "USD", _STATED, (1,)),)


def test_a_missing_quarterly_report_leaves_the_rows_around_it_to_the_differences() -> None:
    """No second-quarter report: the third gives the half as nine months less its quarter."""
    stated = [s for s in _quarterly() if s.rank != 2]

    rows, _, _ = flow_rows(stated, _FIRST, _YEAR)

    assert [(row.last_day, row.value, row.found_as) for row in rows] == [
        (_Q1, 100, _STATED),
        (_H1, 110, _SUBTRACTED),
        (_NINE, 120, _STATED),
        (_YEAR, 130, _SUBTRACTED),
    ]


def test_a_statement_the_checks_left_out_is_not_replaced_by_an_older_one() -> None:
    """ADR 0050: the newest report states it; no older statement takes its place."""
    stated = [*_quarterly()[:3], _s(3, _FIRST, _NINE, None, 5), _s(4, _FIRST, _YEAR, 460, 6)]

    rows, _, _ = flow_rows(stated, _FIRST, _YEAR)

    assert [(row.last_day, row.value) for row in rows] == [(_Q1, 100), (_H1, 110), (_YEAR, 250)]


def test_a_year_keeps_the_currency_of_its_newest_figure() -> None:
    """A figure the newer report does not state again keeps the old currency, and is left out."""
    stated = [_s(1, _FIRST, _Q1, 80, 1, currency="GBP"), _s(4, _FIRST, _YEAR, 460, 2)]

    rows, _, _ = flow_rows(stated, _FIRST, _YEAR)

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

    rows, _, joined = flow_rows(stated, _FIRST, _YEAR, never_negative=never_negative)

    assert joined == ()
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

    rows, _, _ = flow_rows(stated, _FIRST, _YEAR, never_negative=True)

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

    rows, _, _ = flow_rows(stated, _FIRST, _YEAR, never_negative=never_negative)

    assert rows == (
        Row(_FIRST, _Q1, first_quarter, "USD", _SUBTRACTED, (1, 2)),
        # The second quarter is the one the report prints, as before.
        Row(date(2025, 4, 1), _H1, 114_000_000, "USD", _STATED, (2,)),
    )


def _to_date(q1: int, half: int, nine: int, year: int, rounding: int = 1) -> list[Stated]:
    """Four reports, each printing the year to date of its quarter; fact 1 to fact 4."""
    amounts = zip((_Q1, _H1, _NINE, _YEAR), (q1, half, nine, year), strict=True)
    return [
        _s(rank, _FIRST, day, amount, rank, rounding=rounding)
        for rank, (day, amount) in enumerate(amounts, start=1)
    ]


def test_a_period_that_would_be_negative_is_joined_with_the_one_before() -> None:
    """ADR 0064's made-up year: 100 for nine months, 90 for the year."""
    stated = _to_date(30, 60, 100, 90)

    rows, _, joined = flow_rows(stated, _FIRST, _YEAR, never_negative=True)

    assert rows == (
        Row(_FIRST, _Q1, 30, "USD", _STATED, (1,)),
        Row(date(2025, 4, 1), _H1, 30, "USD", _SUBTRACTED, (2, 1)),
        # The second half: the year less the half year. The nine months are not used.
        Row(date(2025, 7, 1), _YEAR, 30, "USD", _SUBTRACTED, (4, 2)),
    )
    # What plain subtraction gives is still told: a fourth quarter of -10.
    assert joined == (Joined(date(2025, 10, 1), _YEAR, -10),)


def test_a_figure_that_can_be_negative_keeps_its_negative_row() -> None:
    """The same year of income tax: a fourth quarter of -10 can be true."""
    rows, _, joined = flow_rows(_to_date(30, 60, 100, 90), _FIRST, _YEAR)

    assert [row.value for row in rows] == [30, 30, 40, -10]
    assert joined == ()


@pytest.mark.parametrize(
    ("q1", "rows_of_the_year"),
    [
        # The first quarter can stand before a year of 76: 40, then 36 for the rest.
        (40, [(_FIRST, _Q1, 40), (date(2025, 4, 1), _YEAR, 36)]),
        # Every earlier amount is above the year's: the year is one row.
        (80, [(_FIRST, _YEAR, 76)]),
    ],
)
def test_the_longer_row_grows_back_while_it_would_still_be_negative(
    q1: int, rows_of_the_year: list[tuple[date, date, int]]
) -> None:
    """85 for the half year and 129 for nine months, where the year says 76."""
    stated = _to_date(q1, 85, 129, 76)

    rows, _, joined = flow_rows(stated, _FIRST, _YEAR, never_negative=True)

    assert [(row.first_day, row.last_day, row.value) for row in rows] == rows_of_the_year
    # One period is negative by plain subtraction, however far the row grows.
    assert joined == (Joined(date(2025, 10, 1), _YEAR, 76 - 129),)


def test_a_years_first_period_that_would_be_negative_is_joined_with_the_one_after() -> None:
    """Six months of 50 less a second quarter of 70: no first quarter of -20 is made."""
    stated = [
        _s(1, _FIRST, _H1, 50, 1),
        _s(1, date(2025, 4, 1), _H1, 70, 2),
    ]

    rows, _, joined = flow_rows(stated, _FIRST, _YEAR, never_negative=True)
    plain, _, _ = flow_rows(stated, _FIRST, _YEAR)

    # The half year is the one row, as the report prints it.
    assert rows == (Row(_FIRST, _H1, 50, "USD", _STATED, (1,)),)
    assert joined == (Joined(_FIRST, _Q1, -20),)
    assert [row.value for row in plain] == [-20, 70]


def test_a_joined_row_that_is_a_difference_within_the_rounding_is_zero() -> None:
    """Exelon's share issuance of 2020, in millions: 30, 46 and 62 to date, and 45 for the year.

    The nine months cannot stand before the year. The half year can: 46 and
    45 are one figure within their rounding (ADR 0063), so the second half
    is zero, and the year's rows add up to 46.
    """
    stated = _to_date(30 * _MILLION, 46 * _MILLION, 62 * _MILLION, 45 * _MILLION, _MILLION)

    rows, _, joined = flow_rows(stated, _FIRST, _YEAR, never_negative=True)

    assert [(row.last_day, row.value // _MILLION) for row in rows] == [
        (_Q1, 30),
        (_H1, 16),
        (_YEAR, 0),
    ]
    assert joined == (Joined(date(2025, 10, 1), _YEAR, -17 * _MILLION),)


def test_a_year_whose_only_year_to_date_is_below_zero_has_no_row() -> None:
    """A half year given as a difference, -30, and a newer report whose nine months are left out."""
    stated = [
        _s(1, _FIRST, _NINE, 100, 1),
        _s(1, date(2025, 7, 1), _NINE, 130, 2),
        # The newer report prints the nine months with a minus: the checks left the amount out.
        _s(2, _FIRST, _NINE, None, 3),
    ]

    rows, _, joined = flow_rows(stated, _FIRST, _YEAR, never_negative=True)
    plain, _, _ = flow_rows(stated, _FIRST, _YEAR)

    assert rows == ()
    assert joined == (Joined(_FIRST, _H1, -30),)
    assert [row.value for row in plain] == [-30]


@st.composite
def _years(draw: st.DrawFn, lowest_to_date: int = -500) -> tuple[list[Stated], date]:
    """Draw a year's statements by up to six reports, in any order.

    Args:
        draw: Hypothesis's draw.
        lowest_to_date: The lowest year to date a report prints. The load's
            first pass leaves out a negative amount of a figure that cannot
            be negative, so a test of such a figure draws none below zero.
    """
    first = date(2024, 1, 1)
    ends = [date(2024, 3, 31), date(2024, 6, 30), date(2024, 9, 30), date(2024, 12, 31)]
    stated: list[Stated] = []
    fact = 0
    for rank in range(draw(st.integers(1, 6))):
        for index in sorted(draw(st.sets(st.integers(0, 3), max_size=3))):
            fact += 1
            to_date = draw(st.integers(lowest_to_date, 500))
            stated.append(_s(rank, first, ends[index], to_date, fact))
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

    rows, _, _ = flow_rows(stated, first, None)
    again, _, _ = flow_rows(list(reversed(stated)), first, None)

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
def test_what_is_joined_is_what_plain_subtraction_makes_negative_beyond_the_rounding(
    year: tuple[list[Stated], date],
) -> None:
    """ADR 0064: the drawn amounts are exact to a unit, so every row below -1 is told."""
    stated, first = year

    plain, restated, none = flow_rows(stated, first, None)
    ruled, again, joined = flow_rows(stated, first, None, never_negative=True)

    assert none == ()
    assert again == restated
    assert joined == tuple(
        Joined(row.first_day, row.last_day, row.value)
        for row in plain
        if row.first_day is not None and row.value < -1
    )
    # The rule only takes cuts away: it never makes a new one.
    assert {row.last_day for row in ruled} <= {row.last_day for row in plain}
    if not joined:
        # ADR 0063 alone: the same periods, and only a difference of -1 is zero.
        assert [(row.first_day, row.last_day) for row in ruled] == [
            (row.first_day, row.last_day) for row in plain
        ]
        for index, (before, after) in enumerate(zip(plain, ruled, strict=True)):
            # A year's first row is a difference only where no report prints it.
            difference = index > 0 or before.found_as is _SUBTRACTED
            assert after.value == (0 if difference and before.value == -1 else before.value)


@given(_years(lowest_to_date=0))
def test_no_row_of_a_figure_that_cannot_be_negative_is_negative(
    year: tuple[list[Stated], date],
) -> None:
    """ADR 0064: whatever the reports state, where none prints a year to date below zero."""
    stated, first = year

    plain, _, _ = flow_rows(stated, first, None)
    rows, _, _ = flow_rows(stated, first, None, never_negative=True)

    assert all(row.value >= 0 for row in rows)
    for before, after in zip(rows, rows[1:], strict=False):
        assert before.last_day + timedelta(days=1) == after.first_day
    if rows:
        assert rows[0].first_day == first
    newest = sum(row.value for row in plain)
    if plain and newest >= 0:
        # The year's newest year to date stays, and the rows add up to it: to
        # a unit more for each difference of -1 that is zero (ADR 0063).
        assert rows[-1].last_day == plain[-1].last_day
        assert 0 <= sum(row.value for row in rows) - newest <= len(rows)
