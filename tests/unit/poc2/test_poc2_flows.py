"""Tests for ``pyvalue.poc2.flows``: quarters, years and lines of a figure of a period (ADR 0145).

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc2.flows import (
    Calendar,
    FlowLine,
    PeriodsRead,
    calendar_of,
    flow_census,
    flows_printed_by_parts,
    read_periods,
    stated_for,
)
from pyvalue.poc2.operating_profit import OPERATING_PROFIT
from pyvalue.poc2.reading import Answer, DayState, Made, Where, years_of

LINE: str = "us-gaap:OperatingIncomeLoss"
PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
EXPENSE: str = "us-gaap:InterestExpense"
INCOME: str = "us-gaap:InvestmentIncomeInterest"
FINANCE: str = "srt:ProductOrServiceAxis=alph:FinanceMember"
UTILITY: str = "dei:LegalEntityAxis=alph:UtilityMember"

type MakeEarner = Callable[..., CompanyFilings]


def _calendar(filings: CompanyFilings) -> Calendar:
    return calendar_of(filings, years_of(filings))


def _read(filings: CompanyFilings, *terms: tuple[str, int]) -> PeriodsRead:
    """Read the company by one line that adds some tags up, each with its sign."""
    row = AgentRow(
        OPERATING_PROFIT.figure,
        RowKind.READ_ANY,
        tuple(Term(tag, 1 if weight > 0 else -1) for tag, weight in terms),
    )
    return read_periods(filings, _calendar(filings), Answer(OPERATING_PROFIT, (row,)))


def _millions(read: PeriodsRead) -> list[int | None]:
    """The quarters' amounts, in millions."""
    return [None if each.value is None else each.value // 1_000_000 for each in read.quarters]


def _by_tag(lines: Sequence[FlowLine]) -> dict[str, FlowLine]:
    return {line.tag: line for line in lines}


def test_the_calendar_is_every_quarter_and_closed_year(poc2_earner: MakeEarner) -> None:
    """Four quarters a year, known by their last day, although no report states a fourth."""
    calendar = _calendar(poc2_earner({2024: {LINE: (1, 2, 3, 4)}, 2025: {LINE: (5, 6, 7, 8)}}))

    assert calendar.year_ends == (date(2024, 12, 31), date(2025, 12, 31))
    assert calendar.quarters[:5] == (
        date(2024, 3, 31),
        date(2024, 6, 30),
        date(2024, 9, 30),
        date(2024, 12, 31),
        date(2025, 3, 31),
    )
    assert len(calendar.quarters) == 8


def test_a_fourth_quarter_is_the_year_less_nine_months(poc2_earner: MakeEarner) -> None:
    """20 + 25 + 25 is 70 for nine months; the year is 97, so the last quarter is 27."""
    read = _read(poc2_earner({2025: {LINE: (20, 25, 25, 27)}}), (LINE, 1))

    assert _millions(read) == [20, 25, 25, 27]
    (year,) = read.years
    assert (year.value, year.made) == (97_000_000, Made.PRINTED)
    assert (year.first_day, year.day) == (date(2025, 1, 1), date(2025, 12, 31))
    assert read.twelve_months is not None and read.twelve_months.value == 97_000_000
    fourth = read.quarters[-1]
    assert fourth.made is Made.PRINTED
    assert [[part.value for part in stretch] for stretch in fourth.stretches] in (
        [[97_000_000], [70_000_000]],
        [[70_000_000], [97_000_000]],
    )
    assert [part.value for part in fourth.parts] == [27_000_000]


def test_a_figure_worked_out_says_so_and_by_which_lines(poc2_earner: MakeEarner) -> None:
    """90 before tax, 15 of interest paid and 5 earned: 100."""
    read = _read(
        poc2_earner(
            {2025: {PRETAX: (90,) * 4, EXPENSE: (15,) * 4}}, notes={2025: {INCOME: (5,) * 4}}
        ),
        (PRETAX, 1),
        (EXPENSE, 1),
        (INCOME, -1),
    )

    assert _millions(read) == [100] * 4
    assert {each.made for each in (*read.quarters, *read.years)} == {Made.WORKED_OUT}
    assert {(part.tag, part.value, part.weight, part.where) for part in read.years[0].parts} == {
        (PRETAX, 360_000_000, 1, Where.INCOME_STATEMENT),
        (EXPENSE, 60_000_000, 1, Where.INCOME_STATEMENT),
        (INCOME, 20_000_000, -1, Where.NOTE),
    }


def test_a_loss_stays_below_zero(poc2_earner: MakeEarner) -> None:
    """A loss in the year of a profitable last quarter."""
    read = _read(poc2_earner({2025: {LINE: (-20, -5, -10, 8)}}), (LINE, 1))

    assert _millions(read) == [-20, -5, -10, 8]
    assert read.years[0].value == -27_000_000


def test_a_year_a_later_report_restates_is_one_longer_row(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """100 becomes 110 for the year alone: its quarters are no longer known, and say so."""

    def report(form: str, filed: date, columns: dict[tuple[date, date], int]) -> Report:
        return poc_report(form, filed, {period: {LINE: value} for period, value in columns.items()})

    first, last = date(2024, 1, 1), date(2024, 12, 31)
    to = {quarter: date(2024, *day) for quarter, day in enumerate([(3, 31), (6, 30), (9, 30)])}
    filings = poc_filings(
        [
            report("10-Q", date(2024, 5, 1), {(first, to[0]): 20}),
            report("10-Q", date(2024, 8, 1), {(first, to[1]): 45}),
            report("10-Q", date(2024, 11, 1), {(first, to[2]): 70}),
            report("10-K", date(2025, 2, 1), {(first, last): 100}),
            report(
                "10-K",
                date(2026, 2, 1),
                {(first, last): 110, (date(2025, 1, 1), date(2025, 12, 31)): 120},
            ),
        ]
    )

    read = _read(filings, (LINE, 1))

    assert [each.state for each in read.quarters[:4]] == [DayState.JOINED] * 4
    assert all(each.value is None for each in read.quarters[:4])
    assert [each.value for each in read.years] == [110_000_000, 120_000_000]


def test_a_period_no_line_gives_is_empty(poc2_earner: MakeEarner) -> None:
    """Coeur Mining began to print an operating line: the years before it are empty."""
    read = _read(
        poc2_earner({2024: {PRETAX: (9,) * 4}, 2025: {LINE: (10,) * 4, PRETAX: (9,) * 4}}),
        (LINE, 1),
    )

    assert [each.state for each in read.quarters] == [DayState.EMPTY] * 4 + [DayState.READ] * 4
    assert [each.state for each in read.years] == [DayState.EMPTY, DayState.READ]


def test_the_lines_say_where_they_stand_and_hold_quarters_and_years(
    poc2_earner: MakeEarner,
) -> None:
    """Deere states an operating income in a note only; a yearly line has no quarter."""
    filings = poc2_earner(
        {2025: {PRETAX: (90,) * 4}},
        notes={2025: {LINE: (70, 71, 72, 73)}},
        yearly={2025: {INCOME: 5}},
        labels={PRETAX: "Income before income taxes"},
    )

    lines = _by_tag(flow_census(filings, _calendar(filings)))

    assert lines[PRETAX].stands == "income statement"
    assert lines[PRETAX].label == "Income before income taxes"
    assert lines[LINE].stands == "note only"
    assert [each.value for each in lines[LINE].by_day.values()] == [
        70_000_000,
        71_000_000,
        72_000_000,
        73_000_000,
    ]
    assert lines[INCOME].by_day == {}
    assert [each.value for each in lines[INCOME].by_year.values()] == [5_000_000]
    assert stated_for(filings, tag_key(INCOME), None, _calendar(filings).quarters) == {
        date(2025, 12, 31)
    }


def test_a_subsidiarys_line_is_no_part_of_the_companys(poc2_earner: MakeEarner) -> None:
    """Sempra prints an operating income for each of its utilities, PACCAR interest by block."""
    filings = poc2_earner(
        {2025: {PRETAX: (90,) * 4}},
        parts={2025: {LINE: {UTILITY: (30,) * 4}, EXPENSE: {FINANCE: (15,) * 4}}},
    )

    (line,) = flows_printed_by_parts(filings, _calendar(filings))

    assert (line.tag, line.part, line.stands) == (EXPENSE, FINANCE, "income statement, by part")


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    pretax=st.lists(st.integers(-500, 500), min_size=8, max_size=8),
    interest=st.lists(st.integers(1, 90), min_size=8, max_size=8),
)
def test_the_quarters_of_a_year_add_up_to_it(
    poc2_earner: MakeEarner, pretax: list[int], interest: list[int]
) -> None:
    """Whatever was earned, each quarter comes back as it was and each year is its four."""
    read = _read(
        poc2_earner(
            {
                2024: {PRETAX: pretax[:4], EXPENSE: interest[:4]},
                2025: {PRETAX: pretax[4:], EXPENSE: interest[4:]},
            }
        ),
        (PRETAX, 1),
        (EXPENSE, 1),
    )

    earned = [one + other for one, other in zip(pretax, interest, strict=True)]
    assert _millions(read) == earned
    assert [each.value for each in read.years] == [
        sum(earned[:4]) * 1_000_000,
        sum(earned[4:]) * 1_000_000,
    ]
    for each in (*read.quarters, *read.years):
        assert each.value == sum(part.weight * (part.value or 0) for part in each.parts)


@pytest.mark.parametrize("quarters", [1, 2, 3])
def test_the_running_year_is_wanted_by_its_quarters_alone(
    poc2_earner: MakeEarner, quarters: int
) -> None:
    """The year that is not closed has quarters and no year, and the twelve months reach it."""
    whole = poc2_earner({2024: {LINE: (1, 2, 3, 4)}, 2025: {LINE: (5, 6, 7, 8)}})
    filings = CompanyFilings(whole.company, whole.reports[: 4 + quarters], 0)

    read = _read(filings, (LINE, 1))

    assert len(read.years) == 1
    assert _millions(read) == [1, 2, 3, 4, 5, 6, 7][: 4 + quarters]
    assert read.twelve_months is not None
    assert read.twelve_months.value == sum([1, 2, 3, 4, 5, 6, 7][quarters : 4 + quarters]) * 10**6
