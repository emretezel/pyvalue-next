"""Tests for ``pyvalue.poc2.flows``: quarters, years and lines of a figure of a period (ADR 0145).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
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
from pyvalue.poc2.output import write_run
from pyvalue.poc2.reading import Answer, DayState, Made, Where, years_of
from pyvalue.poc2.run import CompanyWorked
from pyvalue.poc2.tools import desk_of
from pyvalue.poc2.work import FigureOutcome
from pyvalue.sources.sec import StatementKind

LINE: str = "us-gaap:OperatingIncomeLoss"
PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
EXPENSE: str = "us-gaap:InterestExpense"
CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
INCOME: str = "us-gaap:InvestmentIncomeInterest"
FINANCE: str = "srt:ProductOrServiceAxis=alph:FinanceMember"
UTILITY: str = "dei:LegalEntityAxis=alph:UtilityMember"
# The tag a company moved its operating line to.
NEW_LINE: str = "alph:ProfitFromOperations"

type MakeEarner = Callable[..., CompanyFilings]
type MakeReport = Callable[..., Report]
type MakeFilings = Callable[[Sequence[Report]], CompanyFilings]
type Period = tuple[date, date]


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
    assert [[part.value for part in stretch.parts] for stretch in fourth.stretches] in (
        [[97_000_000], [70_000_000]],
        [[70_000_000], [97_000_000]],
    )
    assert [part.value for part in fourth.parts] == [27_000_000]
    # Nothing was restated, so nothing is taken as first reported.
    assert not fourth.first_reported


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

    lines = _by_tag(flow_census(filings, _calendar(filings), StatementKind.INCOME))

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


def test_the_lines_are_gathered_for_the_statement_a_figure_stands_on(
    poc2_earner: MakeEarner,
) -> None:
    """A line of the cash-flow statement stands on it for a figure of that statement (ADR 0157).

    The statement states the year to date alone, so every quarter after the
    first is worked out: 50 for the half year less 25 is 25.
    """
    filings = poc2_earner(
        {2025: {PRETAX: (90,) * 4, CASH_FLOW: (25, 30, 35, 40)}},
        labels={PRETAX: "Income before income taxes", CASH_FLOW: "Net cash from operations"},
    )
    calendar = _calendar(filings)

    for_cash = _by_tag(flow_census(filings, calendar, StatementKind.CASH_FLOW))
    for_income = _by_tag(flow_census(filings, calendar, StatementKind.INCOME))

    assert (for_cash[CASH_FLOW].on_sheet, for_cash[CASH_FLOW].stands) == (
        True,
        "cash-flow statement",
    )
    assert for_cash[CASH_FLOW].label == "Net cash from operations"
    assert (for_cash[PRETAX].on_sheet, for_cash[PRETAX].stands) == (False, "income statement")
    # For a figure of the income statement the same two lines stand the
    # other way round.
    assert (for_income[CASH_FLOW].on_sheet, for_income[CASH_FLOW].stands) == (
        False,
        "cash-flow statement",
    )
    assert for_income[PRETAX].on_sheet
    assert [each.value for each in for_cash[CASH_FLOW].by_day.values()] == [
        25_000_000,
        30_000_000,
        35_000_000,
        40_000_000,
    ]
    assert [each.value for each in for_cash[CASH_FLOW].by_year.values()] == [130_000_000]
    # The first lines of the list are those of the figure's statement.
    assert flow_census(filings, calendar, StatementKind.CASH_FLOW)[0].tag == CASH_FLOW


def test_a_subsidiarys_line_is_no_part_of_the_companys(poc2_earner: MakeEarner) -> None:
    """Sempra prints an operating income for each of its utilities, PACCAR interest by block."""
    filings = poc2_earner(
        {2025: {PRETAX: (90,) * 4}},
        parts={2025: {LINE: {UTILITY: (30,) * 4}, EXPENSE: {FINANCE: (15,) * 4}}},
    )

    (line,) = flows_printed_by_parts(filings, _calendar(filings), StatementKind.INCOME)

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
        # No report restated anything, so every amount is as the newest report has it.
        assert not each.first_reported
    assert read.twelve_months is not None and not read.twelve_months.first_reported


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


# --- One basis for an amount worked out of two reports (ADR 0147) -------------------------------


def _to(year: int, month: int, day: int) -> Period:
    """Return the year to date that ends on a day."""
    return date(year, 1, 1), date(year, month, day)


def _quarter(year: int, month: int, day: int) -> Period:
    """Return the three months that end on a day."""
    return date(year, month - 2, 1), date(year, month, day)


def _reports(
    poc_report: MakeReport, tag: str, by_report: Mapping[date, Mapping[Period, int]]
) -> list[Report]:
    """Build one report a day, each with what it states under one tag, in millions."""
    return [
        poc_report(
            "10-K" if filed_on.month == 2 else "10-Q",
            filed_on,
            {period: {tag: amount} for period, amount in stated.items()},
        )
        for filed_on, stated in by_report.items()
    ]


def _sold_a_business(poc_report: MakeReport, poc_filings: MakeFilings) -> CompanyFilings:
    """S&P Global's form: 100 a quarter in 2025, the year 400.

    The report of September 2026 restates the nine months of 2025 without a
    business sold, 240 for 300, and their third quarter, 80. No report has
    restated the year yet. The nine months of 2026 are 250.
    """
    return poc_filings(
        _reports(
            poc_report,
            LINE,
            {
                date(2025, 5, 1): {_to(2025, 3, 31): 100},
                date(2025, 8, 1): {_to(2025, 6, 30): 200, _quarter(2025, 6, 30): 100},
                date(2025, 11, 1): {_to(2025, 9, 30): 300, _quarter(2025, 9, 30): 100},
                date(2026, 2, 1): {_to(2025, 12, 31): 400},
                date(2026, 5, 1): {_to(2026, 3, 31): 80},
                date(2026, 8, 1): {_to(2026, 6, 30): 165, _quarter(2026, 6, 30): 85},
                date(2026, 11, 1): {
                    _to(2026, 9, 30): 250,
                    _quarter(2026, 9, 30): 85,
                    _to(2025, 9, 30): 240,
                    _quarter(2025, 9, 30): 80,
                },
            },
        )
    )


@pytest.mark.regression
def test_nine_months_restated_before_their_year_leave_the_last_quarter_as_first_reported(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """400 less 240 was 160, with nine months of the business sold in it: it is 400 less 300."""
    read = _read(_sold_a_business(poc_report, poc_filings), (LINE, 1))

    by_day = {each.day: each for each in read.quarters}
    # The first half of 2025 is one row: restated together, not by quarter.
    assert by_day[date(2025, 3, 31)].state is by_day[date(2025, 6, 30)].state is DayState.JOINED
    third, fourth = by_day[date(2025, 9, 30)], by_day[date(2025, 12, 31)]
    assert (third.value, third.first_reported) == (80_000_000, False)
    assert (fourth.value, fourth.first_reported) == (100_000_000, True)
    assert [[part.value for part in stretch.parts] for stretch in fourth.stretches] == [
        [400_000_000],
        [300_000_000],
    ]
    assert [part.value for part in fourth.parts] == [100_000_000]
    # The fiscal year is what the newest report states, and is not touched.
    (year,) = read.years
    assert (year.value, year.first_reported) == (400_000_000, False)
    # The twelve months take the quarter the same way: 100 and 250, not 410.
    assert read.twelve_months is not None
    assert (read.twelve_months.value, read.twelve_months.first_reported) == (350_000_000, True)


def _restated_under_a_new_tag(
    poc_report: MakeReport, poc_filings: MakeFilings, nine_months_later: int | None = None
) -> tuple[CompanyFilings, Answer]:
    """Intuit's form: 46 a quarter in 2024 and a year of 137, restated to 139 under a new tag.

    The answer reads the year under the new tag, which only the restating
    report states for it, and the nine months under the old one.

    Args:
        poc_report: Builds a report.
        poc_filings: Puts reports together.
        nine_months_later: What a report of 2025 restates the nine months of
            2024 to, under the old tag; None where no report restates them.
    """
    old = {
        date(2024, 5, 1): {_to(2024, 3, 31): 46},
        date(2024, 8, 1): {_to(2024, 6, 30): 92},
        date(2024, 11, 1): {_to(2024, 9, 30): 138},
        date(2025, 2, 1): {_to(2024, 12, 31): 137},
    }
    if nine_months_later is not None:
        old[date(2025, 11, 1)] = {_to(2024, 9, 30): nine_months_later}
    new = {date(2026, 2, 1): {_to(2024, 12, 31): 139, _to(2025, 12, 31): 150}}
    filings = poc_filings([*_reports(poc_report, LINE, old), *_reports(poc_report, NEW_LINE, new)])
    rows = (
        AgentRow(
            OPERATING_PROFIT.figure, RowKind.READ_ANY, (Term(LINE, 1),), until=date(2024, 9, 30)
        ),
        AgentRow(
            OPERATING_PROFIT.figure, RowKind.READ_ANY, (Term(NEW_LINE, 1),), since=date(2024, 10, 1)
        ),
    )
    return filings, Answer(OPERATING_PROFIT, rows)


@pytest.mark.regression
def test_a_year_restated_under_a_new_tag_leaves_the_last_quarter_as_first_reported(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """139 less 138 was 1, a restated year less nine months that never were: it is 137 less 138."""
    filings, answer = _restated_under_a_new_tag(poc_report, poc_filings)

    read = read_periods(filings, _calendar(filings), answer)

    by_day = {each.day: each for each in read.quarters}
    fourth = by_day[date(2024, 12, 31)]
    assert (fourth.value, fourth.first_reported) == (-1_000_000, True)
    assert [part.tag for stretch in fourth.stretches for part in stretch.parts] == [LINE, LINE]
    # The year stays as restated.
    assert read.years[0].value == 139_000_000 and not read.years[0].first_reported
    assert not by_day[date(2024, 9, 30)].first_reported


def test_two_amounts_that_were_both_restated_are_left_alone(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """139 less 141, both as restated, is a loss of 2 on the new basis."""
    filings, answer = _restated_under_a_new_tag(poc_report, poc_filings, nine_months_later=141)

    read = read_periods(filings, _calendar(filings), answer)

    fourth = {each.day: each for each in read.quarters}[date(2024, 12, 31)]
    assert (fourth.value, fourth.first_reported) == (-2_000_000, False)


def test_the_file_says_which_amounts_are_as_first_reported(
    poc_report: MakeReport, poc_filings: MakeFilings, tmp_path: Path
) -> None:
    """The quarter and the twelve months say so in the column of reasons, and no other row."""
    filings = _sold_a_business(poc_report, poc_filings)
    row = AgentRow(OPERATING_PROFIT.figure, RowKind.READ_ANY, (Term(LINE, 1),))
    answer = Answer(OPERATING_PROFIT, (row,))
    judgement = desk_of(filings, (OPERATING_PROFIT,)).judge(answer, {}, Pages())
    outcome = FigureOutcome(OPERATING_PROFIT, Verdict.KEPT, answer, {}, judgement)

    files = write_run(
        tmp_path / "run", [OPERATING_PROFIT], [CompanyWorked(filings.company, (), None, (outcome,))]
    )

    written = files.days["operating_income"].read_text(encoding="utf-8").splitlines()[1:]
    said = {(row.split(",")[2], row.split(",")[4]) for row in written if "as first reported" in row}
    assert said == {("quarter", "2025-12-31"), ("twelve_months", "2026-09-30")}
