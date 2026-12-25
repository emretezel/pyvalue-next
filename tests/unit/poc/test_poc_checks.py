"""Tests for ``pyvalue.poc.checks``: each kind of problem is found, and is not found.

The company is Alpha Corp, made up by hand (``tests/conftest.py``). A healthy
year has every input the screen reads, in figures that agree with each other;
each test spoils one thing and says what the check then finds.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.poc.checks import (
    BUILT_COST_HUNDREDTHS,
    FAR_FACTOR,
    INTEREST_FLOOR,
    SMALL_COST_HUNDREDTHS,
    Problem,
    ProblemKind,
    check,
    is_far_off,
    is_small_cost,
)
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping, Reading, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.section import PrintedSection
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_REVENUE: str = "us-gaap:Revenues"
_COST: str = "us-gaap:CostOfRevenue"
_GROSS: str = "us-gaap:GrossProfit"
_OPERATING: str = "us-gaap:OperatingIncomeLoss"
_INTEREST: str = "us-gaap:InterestExpense"
_NONOPERATING: str = "us-gaap:NonoperatingIncomeExpense"
_PRETAX: str = "us-gaap:PretaxIncome"
_TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
_NET: str = "us-gaap:ProfitLoss"
_CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_DEPRECIATION: str = "us-gaap:Depreciation"
_AMORTIZATION: str = "us-gaap:AmortizationOfIntangibleAssets"
_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
_WORKING_CAPITAL: str = "us-gaap:IncreaseDecreaseInOperatingCapital"
_ASSETS: str = "us-gaap:Assets"
_CURRENT_ASSETS: str = "us-gaap:AssetsCurrent"
_CASH: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
_BOTH_SIDES: str = "us-gaap:LiabilitiesAndStockholdersEquity"
_CURRENT_LIABILITIES: str = "us-gaap:LiabilitiesCurrent"
_SHORT_DEBT: str = "us-gaap:DebtCurrent"
_LONG_DEBT: str = "us-gaap:LongTermDebtNoncurrent"
_EQUITY: str = "us-gaap:StockholdersEquity"

# A healthy year, to date by quarter: pretax income less income tax is net
# income, and revenue less cost of revenue is gross profit.
_FLOWS: Mapping[str, tuple[int, int, int, int]] = {
    _REVENUE: (100, 200, 300, 400),
    _COST: (60, 120, 180, 240),
    _GROSS: (40, 80, 120, 160),
    _OPERATING: (20, 40, 60, 80),
    _INTEREST: (2, 4, 6, 8),
    _PRETAX: (18, 36, 54, 72),
    _TAX: (4, 8, 12, 16),
    _NET: (14, 28, 42, 56),
    _CASH_FLOW: (15, 30, 45, 60),
    _DEPRECIATION: (3, 6, 9, 12),
    _AMORTIZATION: (1, 2, 3, 4),
    _CAPEX: (5, 10, 15, 20),
    _WORKING_CAPITAL: (2, 4, 6, 8),
}
_BALANCE: Mapping[str, tuple[int, int, int, int]] = {
    _ASSETS: (1000,) * 4,
    _CURRENT_ASSETS: (300,) * 4,
    _CASH: (100,) * 4,
    _BOTH_SIDES: (1000,) * 4,
    _CURRENT_LIABILITIES: (150,) * 4,
    _SHORT_DEBT: (50,) * 4,
    _LONG_DEBT: (200,) * 4,
    _EQUITY: (500,) * 4,
}

# Builds Alpha's reports of some years, each healthy but for what a test
# changes: (years, year -> tag -> the four amounts to date, or None to leave
# the tag out).
type Spoil = Mapping[int, Mapping[str, tuple[int, int, int, int] | None]]
type Years = Callable[..., list[Report]]


@pytest.fixture
def years(poc_year: PocYear) -> Years:
    """Return a function that builds healthy years of Alpha, with changes by year."""

    def build(which: Sequence[int], spoil: Spoil | None = None) -> list[Report]:
        reports: list[Report] = []
        for year in which:
            changed = (spoil or {}).get(year, {})
            flows = {**_FLOWS, **{tag: new for tag, new in changed.items() if tag in _FLOWS}}
            balance = {**_BALANCE, **{tag: new for tag, new in changed.items() if tag in _BALANCE}}
            reports.extend(
                poc_year(
                    year,
                    {tag: amounts for tag, amounts in flows.items() if amounts is not None},
                    balance={
                        tag: amounts for tag, amounts in balance.items() if amounts is not None
                    },
                )
            )
        return reports

    return build


# Checks Alpha's reports with the made-up mapping and some rows of the agent.
type Check = Callable[..., tuple[Problem, ...]]


@pytest.fixture
def problems(poc_filings: PocFilings, poc_mapping: PlainMapping) -> Check:
    """Return a function that loads and checks some reports of Alpha."""

    def run(reports: Sequence[Report], rows: Sequence[AgentRow] = ()) -> tuple[Problem, ...]:
        filings = poc_filings(reports)
        return check(filings, load(filings, poc_mapping, rows), poc_mapping, rows)

    return run


def _kinds(found: Sequence[Problem]) -> list[tuple[Figure, ProblemKind, date]]:
    """Return what each problem is about, shortly."""
    return [(problem.figure, problem.kind, problem.last_day) for problem in found]


def test_a_company_with_every_input_in_agreeing_figures_has_no_problem(
    years: Years, problems: Check
) -> None:
    """The control: nothing is found where nothing is wrong."""
    assert problems(years([2023, 2024, 2025])) == ()


# --- absent, and no trailing twelve months ----------------------------------------------------


def test_an_input_a_gate_reads_that_has_no_amount_in_a_year_is_absent(
    years: Years, problems: Check
) -> None:
    """No finding of the statements load says this (ADR 0068)."""
    found = problems(years([2023, 2024, 2025], {2024: {_CAPEX: None}}))

    assert found == (
        Problem(
            Figure.CAPITAL_EXPENDITURE,
            ProblemKind.ABSENT,
            date(2024, 1, 1),
            date(2024, 12, 31),
            None,
            "no capital expenditure for the fiscal year",
            True,
        ),
    )


def test_an_input_that_can_be_read_two_ways_is_absent_only_without_both(
    years: Years, problems: Check
) -> None:
    """Operating profit: the printed line, or pretax income with the interest taken back out."""
    # Without the operating line, EBIT needs interest income, which Alpha does not print.
    found = problems(years([2023, 2024, 2025], {2024: {_OPERATING: None}}))

    interest_income, operating = found
    assert (operating.figure, operating.kind) == (Figure.OPERATING_INCOME, ProblemKind.ABSENT)
    assert operating.detail == (
        "no operating profit for the fiscal year: neither operating_income nor ebit"
    )
    # The line EBIT lacks is asked too (ADR 0081).
    assert (interest_income.figure, interest_income.kind, interest_income.last_day) == (
        Figure.INTEREST_INCOME,
        ProblemKind.ABSENT,
        date(2024, 12, 31),
    )


# --- the line EBIT lacks (ADR 0081) --------------------------------------------------


def _without_operating_line(years: Years) -> list[Report]:
    """Chevron: pretax income and interest expense, no operating line, no interest income."""
    return years([2023, 2024, 2025], {year: {_OPERATING: None} for year in (2023, 2024, 2025)})


def test_the_line_ebit_lacks_is_asked_where_no_operating_line_is_printed(
    years: Years, problems: Check
) -> None:
    """Chevron prints its interest income only in a footnote, for one segment."""
    found = problems(_without_operating_line(years))

    interest_income = [problem for problem in found if problem.figure is Figure.INTEREST_INCOME]
    assert _kinds(interest_income) == [
        (Figure.INTEREST_INCOME, ProblemKind.ABSENT, date(2023, 12, 31)),
        (Figure.INTEREST_INCOME, ProblemKind.ABSENT, date(2024, 12, 31)),
        (Figure.INTEREST_INCOME, ProblemKind.NO_TRAILING, date(2025, 12, 31)),
        (Figure.INTEREST_INCOME, ProblemKind.ABSENT, date(2025, 12, 31)),
    ]
    assert all(problem.asked for problem in interest_income)
    assert interest_income[0].detail == (
        "no interest income for the fiscal year: operating profit is EBIT where no operating "
        "line is printed, and EBIT needs it"
    )
    # The lines EBIT has are not asked.
    assert {problem.figure for problem in found} == {
        Figure.OPERATING_INCOME,
        Figure.INTEREST_INCOME,
    }


def test_the_answer_that_the_operating_line_is_not_printed_makes_no_problem_new(
    years: Years, problems: Check
) -> None:
    """The line EBIT lacks is asked before the answer, so the answer is not refused for it."""
    reports = _without_operating_line(years)
    before = {problem.key for problem in problems(reports)}

    after = problems(reports, [AgentRow(Figure.OPERATING_INCOME, RowKind.NOT_PRINTED)])

    assert {problem.key for problem in after} <= before
    assert {problem.figure for problem in after} == {Figure.INTEREST_INCOME}


def test_a_line_of_ebit_answered_not_printed_is_not_asked(years: Years, problems: Check) -> None:
    """The agent looked, and the company prints no interest income: a person reads the answer."""
    rows = [
        AgentRow(Figure.OPERATING_INCOME, RowKind.NOT_PRINTED),
        AgentRow(Figure.INTEREST_INCOME, RowKind.NOT_PRINTED),
    ]

    assert problems(_without_operating_line(years), rows) == ()


def test_not_printed_settles_an_absent_input(years: Years, problems: Check) -> None:
    """The agent's answer that a company prints no such line is a decision, not a problem."""
    reports = years([2023, 2024, 2025], {2024: {_CAPEX: None}})
    row = AgentRow(
        Figure.CAPITAL_EXPENDITURE, RowKind.NOT_PRINTED, (), date(2024, 1, 1), date(2024, 12, 31)
    )

    assert problems(reports, [row]) == ()
    # "Right as loaded" does not: the figure is still not there.
    as_loaded = AgentRow(Figure.CAPITAL_EXPENDITURE, RowKind.AS_LOADED)
    assert _kinds(problems(reports, [as_loaded])) == [
        (Figure.CAPITAL_EXPENDITURE, ProblemKind.ABSENT, date(2024, 12, 31))
    ]


def test_an_input_without_its_newest_quarter_has_no_trailing_twelve_months(
    years: Years, problems: Check, poc_report: PocReport
) -> None:
    """Apple stopped printing its interest expense: the newest twelve months cannot be formed."""
    first_quarter = {tag: amounts[0] for tag, amounts in _FLOWS.items() if tag != _INTEREST}
    reports = [
        *years([2023, 2024, 2025]),
        poc_report(
            "10-Q",
            date(2026, 4, 1),
            {
                (date(2026, 1, 1), date(2026, 3, 31)): first_quarter,
                (None, date(2026, 3, 31)): {tag: amounts[0] for tag, amounts in _BALANCE.items()},
            },
        ),
    ]

    found = problems(reports)

    assert found == (
        Problem(
            Figure.INTEREST_EXPENSE,
            ProblemKind.NO_TRAILING,
            None,
            date(2026, 3, 31),
            None,
            "no interest expense for the trailing twelve months",
            True,
        ),
    )


# --- twelve months that no report's quarters make up (ADR 0092) ---------------------


def _a_quarter_without(years: Years, poc_report: PocReport, *left_out: str) -> list[Report]:
    """Three healthy years and a first quarter of 2026 that leaves some lines out."""
    first_quarter = {tag: amounts[0] for tag, amounts in _FLOWS.items() if tag not in left_out}
    return [
        *years([2023, 2024, 2025]),
        poc_report(
            "10-Q",
            date(2026, 4, 1),
            {
                (date(2026, 1, 1), date(2026, 3, 31)): first_quarter,
                (None, date(2026, 3, 31)): {tag: amounts[0] for tag, amounts in _BALANCE.items()},
            },
        ),
    ]


def test_quarters_missing_settles_twelve_months_that_cannot_be_formed(
    years: Years, problems: Check, poc_report: PocReport
) -> None:
    """United prints its working capital line by line once a year: nothing is left to ask."""
    reports = _a_quarter_without(years, poc_report, _WORKING_CAPITAL)
    newest = date(2026, 3, 31)

    assert _kinds(problems(reports)) == [
        (Figure.WORKING_CAPITAL_ADDED, ProblemKind.NO_TRAILING, newest)
    ]
    row = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.QUARTERS_MISSING, (), newest, newest)
    assert problems(reports, [row]) == ()


def test_quarters_missing_holds_only_to_its_last_day(
    years: Years, problems: Check, poc_report: PocReport
) -> None:
    """A row given a quarter ago does not answer for the newest period: it is asked again."""
    reports = _a_quarter_without(years, poc_report, _WORKING_CAPITAL)
    a_quarter_ago = date(2025, 12, 31)
    row = AgentRow(
        Figure.WORKING_CAPITAL_ADDED, RowKind.QUARTERS_MISSING, (), a_quarter_ago, a_quarter_ago
    )

    assert _kinds(problems(reports, [row])) == [
        (Figure.WORKING_CAPITAL_ADDED, ProblemKind.NO_TRAILING, date(2026, 3, 31))
    ]


def test_quarters_missing_settles_nothing_but_the_twelve_months(
    years: Years, problems: Check
) -> None:
    """A fiscal year without the figure is still absent: only "not printed" answers that."""
    reports = years([2023, 2024, 2025], {2024: {_CAPEX: None}})
    row = AgentRow(
        Figure.CAPITAL_EXPENDITURE,
        RowKind.QUARTERS_MISSING,
        (),
        date(2024, 1, 1),
        date(2025, 12, 31),
    )

    assert _kinds(problems(reports, [row])) == [
        (Figure.CAPITAL_EXPENDITURE, ProblemKind.ABSENT, date(2024, 12, 31))
    ]


def test_quarters_missing_settles_the_twelve_months_of_a_line_ebit_lacks(
    years: Years, problems: Check, poc_report: PocReport
) -> None:
    """KLA prints no operating line, and its interest income once a year, in a note."""
    # No report prints an operating line, and the newest quarter no interest expense.
    newest_quarter = _a_quarter_without(years, poc_report, _OPERATING, _INTEREST)[-1]
    reports = [
        *years([2023, 2024, 2025], {year: {_OPERATING: None} for year in (2023, 2024, 2025)}),
        newest_quarter,
    ]
    newest = date(2026, 3, 31)
    answered = [
        AgentRow(Figure.OPERATING_INCOME, RowKind.NOT_PRINTED),
        # The three years print interest expense and no interest income.
        AgentRow(Figure.INTEREST_INCOME, RowKind.NOT_PRINTED, (), None, date(2025, 12, 31)),
    ]

    # So EBIT has its years, and no twelve months.
    asked = [problem for problem in problems(reports, answered) if problem.last_day == newest]
    assert _kinds(asked) == [
        (Figure.INTEREST_EXPENSE, ProblemKind.NO_TRAILING, newest),
        (Figure.INTEREST_INCOME, ProblemKind.NO_TRAILING, newest),
    ]
    missing = [
        AgentRow(figure, RowKind.QUARTERS_MISSING, (), newest, newest)
        for figure in (Figure.INTEREST_EXPENSE, Figure.INTEREST_INCOME)
    ]
    assert problems(reports, [*answered, *missing]) == ()


def test_a_balance_absent_on_the_newest_balance_sheet_is_told_in_its_own_words(
    years: Years, problems: Check, poc_report: PocReport
) -> None:
    """Caterpillar's newest quarter prints its debt by business only."""
    reports = [
        *years([2023, 2024, 2025]),
        poc_report(
            "10-Q",
            date(2026, 4, 1),
            {
                (date(2026, 1, 1), date(2026, 3, 31)): {t: a[0] for t, a in _FLOWS.items()},
                (None, date(2026, 3, 31)): {
                    tag: amounts[0]
                    for tag, amounts in _BALANCE.items()
                    if tag not in (_SHORT_DEBT, _LONG_DEBT)
                },
            },
        ),
    ]

    found = problems(reports)

    assert [(problem.figure, problem.kind, problem.detail) for problem in found] == [
        (Figure.TOTAL_DEBT, ProblemKind.NO_TRAILING, "no debt on the newest balance sheet")
    ]


# --- impossible ---------------------------------------------------------------------------------


def test_a_negative_amount_a_report_states_where_none_can_be_is_impossible(
    years: Years, problems: Check
) -> None:
    """A company that types its interest expense with a minus, in its newest year."""
    found = problems(years([2023, 2024, 2025], {2025: {_INTEREST: (-2, -4, -6, -8)}}))

    impossible = [problem for problem in found if problem.kind is ProblemKind.IMPOSSIBLE]
    assert {problem.figure for problem in impossible} == {Figure.INTEREST_EXPENSE}
    assert all(problem.asked for problem in impossible)
    assert {problem.detail for problem in impossible} == {"a report states a negative amount"}
    assert impossible[-1].amount == -8 * _M


def test_a_row_that_turns_the_sign_takes_the_problem_away(years: Years, problems: Check) -> None:
    """The amounts are then there, so the newest twelve months are too."""
    reports = years([2023, 2024, 2025], {2025: {_INTEREST: (-2, -4, -6, -8)}})
    row = AgentRow(
        Figure.INTEREST_EXPENSE, RowKind.READ_AS, (Term(_INTEREST, -1),), since=date(2025, 1, 1)
    )

    assert problems(reports) != ()
    assert problems(reports, [row]) == ()


def test_a_negative_quarter_in_an_older_year_is_counted_and_not_asked(
    years: Years, problems: Check
) -> None:
    """A quarter of 2023 that would be negative: the year adds up, and no gate reads the quarter."""
    found = problems(years([2023, 2024, 2025], {2023: {_CAPEX: (5, 15, 12, 20)}}))

    assert found == (
        Problem(
            Figure.CAPITAL_EXPENDITURE,
            ProblemKind.NEGATIVE_QUARTER,
            date(2023, 7, 1),
            date(2023, 9, 30),
            -3 * _M,
            "the difference of two years to date is negative",
            False,
        ),
    )


def test_a_negative_quarter_of_the_newest_year_is_a_doubt_right_as_loaded_settles(
    years: Years, problems: Check
) -> None:
    """Two years to date that both reports print: a doubt, not an amount that cannot be true.

    The capital expenditure of 2025 is 20 for the year and 22 for its first
    nine months: the company stated the year again on another basis.
    """
    reports = years([2023, 2024, 2025], {2025: {_CAPEX: (5, 15, 22, 20)}})

    found = problems(reports)
    assert _kinds(found) == [
        (Figure.CAPITAL_EXPENDITURE, ProblemKind.NEGATIVE_QUARTER, date(2025, 12, 31))
    ]
    assert found[0].asked

    looked = AgentRow(Figure.CAPITAL_EXPENDITURE, RowKind.AS_LOADED, since=date(2025, 12, 31))
    assert problems(reports, [looked]) == ()
    # The answer is about that period: a row for other days settles nothing.
    elsewhere = AgentRow(Figure.CAPITAL_EXPENDITURE, RowKind.AS_LOADED, until=date(2025, 9, 30))
    assert problems(reports, [elsewhere]) == found


def test_a_negative_amount_a_report_states_is_not_settled_by_right_as_loaded(
    years: Years, problems: Check
) -> None:
    """An amount a report types negative is wrong as it is loaded: only its sign mends it."""
    reports = years([2023, 2024, 2025], {2025: {_INTEREST: (-2, -4, -6, -8)}})
    looked = AgentRow(Figure.INTEREST_EXPENSE, RowKind.AS_LOADED)

    still = problems(reports, [looked])

    assert ProblemKind.IMPOSSIBLE in {problem.kind for problem in still}


def test_a_balance_that_cannot_be_negative_is_impossible_where_it_is(
    years: Years, problems: Check
) -> None:
    """Negative cash on the newest balance sheet."""
    found = problems(years([2023, 2024, 2025], {2025: {_CASH: (100, 100, 100, -100)}}))

    assert (Figure.CASH, ProblemKind.IMPOSSIBLE, date(2025, 12, 31)) in _kinds(found)


# --- does not add up ----------------------------------------------------------------------------


def test_a_printed_gross_profit_that_contradicts_revenue_and_cost_does_not_add_up(
    years: Years, problems: Check
) -> None:
    """Revenue of 400 less a cost of 240 is 160; the report prints 170."""
    found = problems(years([2023, 2024, 2025], {2025: {_GROSS: (40, 80, 120, 170)}}))

    (problem,) = found
    assert (problem.figure, problem.kind) == (Figure.GROSS_PROFIT, ProblemKind.DOES_NOT_ADD_UP)
    assert problem.amount == 170 * _M
    assert "is 160000000" in problem.detail


def test_a_gross_profit_worked_out_from_the_two_cannot_contradict_them(
    years: Years, problems: Check
) -> None:
    """A company that prints no gross profit gets revenue less cost of revenue."""
    assert problems(years([2023, 2024, 2025], {2025: {_GROSS: None}})) == ()


def test_the_two_sides_of_a_balance_sheet_that_differ_do_not_add_up(
    years: Years, problems: Check
) -> None:
    """Total assets are the total of liabilities and equity, to the unit."""
    found = problems(years([2023, 2024, 2025], {2025: {_BOTH_SIDES: (1000, 1000, 1000, 990)}}))

    (problem,) = found
    assert (problem.figure, problem.kind, problem.first_day, problem.last_day) == (
        Figure.TOTAL_ASSETS,
        ProblemKind.DOES_NOT_ADD_UP,
        None,
        date(2025, 12, 31),
    )


def test_cash_above_current_assets_does_not_add_up(years: Years, problems: Check) -> None:
    """A part cannot be larger than its whole: one of the two lines is another line."""
    found = problems(years([2023, 2024, 2025], {2024: {_CASH: (100, 100, 100, 400)}}))

    assert _kinds(found) == [(Figure.CASH, ProblemKind.DOES_NOT_ADD_UP, date(2024, 12, 31))]


def test_a_profit_sum_that_holds_only_with_one_sign_turned_names_that_figure(
    years: Years, problems: Check
) -> None:
    """Income tax typed as -16: pretax income of 72 gives net income of 56 only with 16."""
    found = problems(years([2023, 2024, 2025], {2025: {_TAX: (-4, -8, -12, -16)}}))

    (problem,) = found
    assert (problem.figure, problem.kind) == (Figure.INCOME_TAX, ProblemKind.DOES_NOT_ADD_UP)
    assert problem.detail.endswith("only with the sign of income_tax turned")


def test_a_profit_sum_that_holds_in_no_way_is_no_problem(years: Years, problems: Check) -> None:
    """A discontinued business stands between the two profits."""
    assert problems(years([2023, 2024, 2025], {2025: {_NET: (14, 28, 42, 30)}})) == ()


# --- far off ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("before", "value", "after", "expected"),
    [
        (400, 400 * FAR_FACTOR, 400, True),  # A unit typed wrong.
        (400, 400 // FAR_FACTOR, 400, True),  # One year read from a smaller line.
        (400, 1900, 400, False),  # Less than five times.
        (400, 2000, 2000, False),  # A step the business took, not a spike.
        (400, -2000, 400, False),  # A figure that changes sign is not judged.
        (0, 2000, 0, False),  # Below the floor.
        (None, 2000, 400, False),
        (400, 2000, None, False),
    ],
)
def test_far_off_is_a_spike_between_two_neighbours_that_are_close(
    before: int | None, value: int, after: int | None, expected: bool
) -> None:
    """Five times larger or smaller than both, which are within three times of each other."""
    scale = _M
    assert (
        is_far_off(
            None if before is None else before * scale,
            value * scale,
            None if after is None else after * scale,
        )
        is expected
    )


def test_a_year_of_a_steady_figure_far_from_both_neighbours_is_far_off(
    years: Years, problems: Check
) -> None:
    """Revenue of 2024 typed in thousands where the years around it are in millions."""
    thousand = {
        _REVENUE: (100_000, 200_000, 300_000, 400_000),
        _COST: (60_000, 120_000, 180_000, 240_000),
        _GROSS: (40_000, 80_000, 120_000, 160_000),
    }

    found = problems(years([2023, 2024, 2025], {2024: thousand}))

    assert set(_kinds(found)) == {
        (Figure.REVENUE, ProblemKind.FAR_OFF, date(2024, 12, 31)),
        (Figure.COST_OF_REVENUE, ProblemKind.FAR_OFF, date(2024, 12, 31)),
        (Figure.GROSS_PROFIT, ProblemKind.FAR_OFF, date(2024, 12, 31)),
    }
    # "Right as loaded" settles the doubt for the figure the row names.
    settled = problems(
        years([2023, 2024, 2025], {2024: thousand}), [AgentRow(Figure.REVENUE, RowKind.AS_LOADED)]
    )
    assert Figure.REVENUE not in {problem.figure for problem in settled}


# --- comes and goes -----------------------------------------------------------------------------


def test_a_figure_no_gate_reads_that_stops_being_there_comes_and_goes(
    years: Years, problems: Check
) -> None:
    """Adobe's long-term debt from 2022: the debt total went on with the short-term part alone."""
    found = problems(years([2022, 2023, 2024, 2025], {2025: {_LONG_DEBT: None}}))

    assert found == (
        Problem(
            Figure.LONG_TERM_DEBT,
            ProblemKind.COMES_AND_GOES,
            None,
            date(2025, 12, 31),
            None,
            "an amount in 3 of the 4 newest fiscal years, and none in this one",
            True,
        ),
    )


@pytest.mark.parametrize("kind", [RowKind.NOT_PRINTED, RowKind.AS_LOADED])
def test_the_agent_settles_a_figure_that_comes_and_goes_either_way(
    years: Years, problems: Check, kind: RowKind
) -> None:
    """The company paid its debt back, and prints no such line that year."""
    reports = years([2022, 2023, 2024, 2025], {2025: {_LONG_DEBT: None}})

    assert problems(reports, [AgentRow(Figure.LONG_TERM_DEBT, kind, since=date(2025, 1, 1))]) == ()


def test_a_figure_printed_now_and_then_does_not_come_and_go(years: Years, problems: Check) -> None:
    """In two of four years: nothing is to be found, the company prints it when it has it."""
    spoil: Spoil = {2022: {_LONG_DEBT: None}, 2023: {_LONG_DEBT: None}}

    assert problems(years([2022, 2023, 2024, 2025], spoil)) == ()


# --- a gross profit made with a small part of the costs (ADR 0103) ------------------------------

# A carrier that lists its costs one by one. Revenue is 400 and the operating
# line 80, so it spends 320 to operate; one line of 80, a quarter of that, was
# read as its cost of revenue, and it prints no gross profit.
_ONE_LINE_OF_MANY: Mapping[str, tuple[int, int, int, int] | None] = {
    _COST: (20, 40, 60, 80),
    _GROSS: None,
}


@pytest.mark.parametrize(
    ("revenue", "gross", "operating", "expected"),
    [
        (100, 75, 6, True),  # A carrier: 25 of 94 spent, 27 hundredths.
        (100, 80, 30, True),  # A software company: 20 of 70, raised as well.
        (100, 79, 30, False),  # 21 of 70 is 30 hundredths: at the limit, not under it.
        (100, 30, 5, False),  # A retailer: 70 of 95.
        (100, 100, 10, True),  # No cost at all: a margin of 100%.
        (100, 110, 10, False),  # A negative cost is another check's.
        (100, 90, 120, False),  # Operating profit above revenue: nothing spent.
        (0, 0, -50, False),  # No revenue.
    ],
)
def test_a_cost_is_small_under_three_tenths_of_what_the_company_spends_to_operate(
    revenue: int, gross: int, operating: int, expected: bool
) -> None:
    """The cost is revenue less gross profit; the operating costs, revenue less operating profit."""
    assert is_small_cost(revenue * _M, gross * _M, operating * _M) is expected


@given(
    cost=st.integers(min_value=0, max_value=10**12),
    other=st.integers(min_value=0, max_value=10**12),
    profit=st.integers(min_value=-(10**12), max_value=10**12),
    times=st.integers(min_value=1, max_value=1000),
)
def test_a_small_cost_is_told_by_its_share_alone(
    cost: int, other: int, profit: int, times: int
) -> None:
    """Whatever the profit and the unit: the cost against all that is spent, and nothing else."""
    revenue = cost + other + profit
    gross = revenue - cost
    operating = profit

    small = is_small_cost(revenue, gross, operating)

    spent = cost + other
    assert small is (revenue > 0 and spent > 0 and cost * 100 < spent * SMALL_COST_HUNDREDTHS)
    # A cost that is everything the company spends is never small.
    if other == 0:
        assert not small
    # The same company in another unit is judged the same.
    assert is_small_cost(revenue * times, gross * times, operating * times) is small


def test_a_gross_profit_made_with_one_line_of_many_is_a_small_cost(
    years: Years, problems: Check
) -> None:
    """FedEx: purchased transportation alone gave a margin of 75% beside an operating 6%."""
    spoil: Spoil = dict.fromkeys((2023, 2024, 2025), _ONE_LINE_OF_MANY)

    found = problems(years([2023, 2024, 2025], spoil))

    assert _kinds(found) == [
        (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2023, 12, 31)),
        (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2024, 12, 31)),
        (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2025, 12, 31)),
    ]
    newest = found[-1]
    assert (newest.first_day, newest.amount, newest.asked) == (date(2025, 1, 1), 320 * _M, True)
    assert newest.detail == (
        "made with a cost of 80000000, which is 25% of the operating costs of 320000000: "
        "no line states the gross profit"
    )


def test_a_gross_profit_the_company_prints_is_not_doubted(years: Years, problems: Check) -> None:
    """A software company that prints a gross profit of 320 on a revenue of 400: its own line."""
    printed = {_COST: (20, 40, 60, 80), _GROSS: (80, 160, 240, 320)}

    assert problems(years([2023, 2024, 2025], dict.fromkeys((2023, 2024, 2025), printed))) == ()


def test_a_small_cost_only_in_one_year_is_raised_for_that_year(
    years: Years, problems: Check
) -> None:
    """The years beside it have a cost of 240 of 320, and are not doubted."""
    found = problems(years([2023, 2024, 2025], {2024: _ONE_LINE_OF_MANY}))

    assert (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2024, 12, 31)) in _kinds(found)
    assert not [
        problem
        for problem in found
        if problem.kind is ProblemKind.SMALL_COST and problem.last_day != date(2024, 12, 31)
    ]


def test_right_as_loaded_settles_a_small_cost_for_the_periods_the_row_holds_for(
    years: Years, problems: Check
) -> None:
    """The agent read the statement: the line is the company's own cost of revenue."""
    reports = years([2023, 2024, 2025], dict.fromkeys((2023, 2024, 2025), _ONE_LINE_OF_MANY))

    assert problems(reports, [AgentRow(Figure.GROSS_PROFIT, RowKind.AS_LOADED)]) == ()
    # A row for the newest year alone leaves the two years before it in doubt.
    in_part = [AgentRow(Figure.GROSS_PROFIT, RowKind.AS_LOADED, (), date(2025, 1, 1))]
    assert _kinds(problems(reports, in_part)) == [
        (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2023, 12, 31)),
        (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2024, 12, 31)),
    ]


def test_not_printed_for_a_year_ends_the_doubt_about_the_other_years(
    years: Years, problems: Check
) -> None:
    """The gates then read the operating margin for every year (ADR 0100)."""
    reports = years([2023, 2024, 2025], dict.fromkeys((2023, 2024, 2025), _ONE_LINE_OF_MANY))
    answered = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED, (), date(2025, 1, 1))]

    assert problems(reports, answered) == ()


def test_a_gross_profit_a_row_builds_from_one_cost_line_is_doubted_like_a_worked_out_one(
    years: Years, problems: Check
) -> None:
    """A row that subtracts one line of many makes the same figure, and the same doubt."""
    reports = years([2023, 2024, 2025], dict.fromkeys((2023, 2024, 2025), _ONE_LINE_OF_MANY))
    built = AgentRow(Figure.GROSS_PROFIT, RowKind.READ_ALL, (Term(_REVENUE, 1), Term(_COST, -1)))

    assert _kinds(problems(reports, [built])) == [
        (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2023, 12, 31)),
        (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2024, 12, 31)),
        (Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, date(2025, 12, 31)),
    ]


def test_the_newest_twelve_months_are_judged_where_the_newest_report_is_a_quarterly_one(
    years: Years, problems: Check, poc_report: PocReport
) -> None:
    """Gate 3 reads the twelve months: they are a period of their own after a first quarter."""
    spoiled = {**_FLOWS, **_ONE_LINE_OF_MANY}
    first_quarter = {tag: amounts[0] for tag, amounts in spoiled.items() if amounts is not None}
    reports = [
        *years([2023, 2024, 2025], dict.fromkeys((2023, 2024, 2025), _ONE_LINE_OF_MANY)),
        poc_report(
            "10-Q",
            date(2026, 4, 1),
            {
                (date(2026, 1, 1), date(2026, 3, 31)): first_quarter,
                (None, date(2026, 3, 31)): {tag: amounts[0] for tag, amounts in _BALANCE.items()},
            },
        ),
    ]

    found = problems(reports)

    assert found[-1].key == (
        Figure.GROSS_PROFIT,
        ProblemKind.SMALL_COST,
        None,
        date(2026, 3, 31),
    )
    assert len(found) == 4


# --- off statement ------------------------------------------------------------------------------


def test_an_amount_read_from_a_note_where_the_statement_has_its_own_line_is_off_statement(
    poc_year: PocYear, problems: Check
) -> None:
    """Microsoft's depreciation and amortisation, from two amounts of a note."""
    flows = {
        tag: amounts for tag, amounts in _FLOWS.items() if tag not in (_DEPRECIATION, _AMORTIZATION)
    }
    in_notes = {_DEPRECIATION: _FLOWS[_DEPRECIATION], _AMORTIZATION: _FLOWS[_AMORTIZATION]}
    reports = [
        report
        for year in (2023, 2024, 2025)
        for report in poc_year(year, flows, balance=_BALANCE, notes=in_notes)
    ]

    found = problems(reports)

    assert _kinds(found) == [
        (Figure.DEPRECIATION_AMORTIZATION, ProblemKind.OFF_STATEMENT, date(2023, 12, 31)),
        (Figure.DEPRECIATION_AMORTIZATION, ProblemKind.OFF_STATEMENT, date(2024, 12, 31)),
        (Figure.DEPRECIATION_AMORTIZATION, ProblemKind.OFF_STATEMENT, date(2025, 12, 31)),
    ]
    assert found[0].detail == (
        f"read from {_DEPRECIATION}, {_AMORTIZATION}, which the cash-flow statement does not show"
    )
    assert found[0].amount == 16 * _M
    # Any row of the agent for the figure means it has looked.
    looked = AgentRow(Figure.DEPRECIATION_AMORTIZATION, RowKind.AS_LOADED)
    assert problems(reports, [looked]) == ()


def test_a_line_the_statement_shows_in_another_report_raises_no_doubt(
    poc_year: PocYear, problems: Check
) -> None:
    """One report in which a statement was not told apart says nothing about a line."""
    flows = {tag: amounts for tag, amounts in _FLOWS.items() if tag != _INTEREST}
    in_notes = {_INTEREST: _FLOWS[_INTEREST]}
    reports = [
        *poc_year(2023, _FLOWS, balance=_BALANCE),
        *poc_year(2024, flows, balance=_BALANCE, notes=in_notes),
        *poc_year(2025, _FLOWS, balance=_BALANCE),
    ]

    assert problems(reports) == ()


# --- a line left out (ADR 0072, ADR 0073) -------------------------------------------------------

_PAPER: str = "us-gaap:CommercialPaper"
_PAYABLE: str = "us-gaap:AccountsPayableCurrent"
_MACHINES: str = "srt:ConsolidationItemsAxis=alph:MachinesMember"
_FINANCE: str = "srt:ConsolidationItemsAxis=alph:FinanceMember"
_DAY: date = date(2025, 12, 31)
_YEAR: tuple[date, date] = (date(2025, 1, 1), _DAY)

# What a report states only by a breakdown: for a period, or a day, and a tag,
# the amount of each part of the company.
type Parts = Mapping[tuple[date | None, date], Mapping[str, Mapping[str, int]]]

# The made-up balance sheet of ADR 0072. Short-term debt is either of two
# lines, or both (``poc_mapping``). The first is stated for the company, 50.
# The second is stated by business only, 10 and 90, and the balance sheet's
# own sum adds the two lines to the current liabilities of 150.
_BY_BUSINESS: Parts = {(None, _DAY): {_PAPER: {_MACHINES: 10, _FINANCE: 90}}}
_OWN_SUM: Mapping[str, Sequence[str]] = {_CURRENT_LIABILITIES: (_SHORT_DEBT, _PAPER)}

# Builds Alpha's yearly report of 2025, healthy but for what a test says.
type Yearly = Callable[..., Report]


@pytest.fixture
def yearly(poc_report: PocReport) -> Yearly:
    """Return a function that builds the healthy yearly report of 2025, with changes."""

    def build(
        *,
        balance: Mapping[str, int] | None = None,
        parts: Parts | None = None,
        sums: Mapping[str, Sequence[str]] | None = None,
    ) -> Report:
        on_the_day = {tag: amounts[3] for tag, amounts in _BALANCE.items()}
        return poc_report(
            "10-K",
            date(2026, 2, 1),
            {
                _YEAR: {tag: amounts[3] for tag, amounts in _FLOWS.items()},
                (None, _DAY): {**on_the_day, **(balance or {})},
            },
            parts=parts,
            sums=sums,
        )

    return build


def test_a_line_stated_only_by_a_breakdown_that_the_statements_sum_lacks_is_left_out(
    yearly: Yearly, problems: Check
) -> None:
    """Short-term debt is stored as 50 where the report prints 150: Caterpillar's, in small.

    The current liabilities of 150 less the 50 that was read leave 100, and
    the line's parts are 10 and 90.
    """
    found = problems([yearly(parts=_BY_BUSINESS, sums=_OWN_SUM)])

    assert _kinds(found) == [(Figure.SHORT_TERM_DEBT, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].first_day is None
    assert found[0].amount == 50 * _M
    assert found[0].asked
    assert found[0].detail == (
        f"leaves out {_PAPER}, stated only for parts of the company: the balance sheet's own "
        "sum holds with it and not without"
    )


def test_without_a_sum_of_the_report_nothing_tells_the_line_stands_beside_what_was_read(
    yearly: Yearly, problems: Check
) -> None:
    """The parts could be a breakdown of the line that was read: code cannot tell."""
    assert problems([yearly()]) == ()
    assert problems([yearly(parts=_BY_BUSINESS)]) == ()


def test_a_line_the_total_holds_without_is_not_left_out(yearly: Yearly, problems: Check) -> None:
    """A subsidiary's line in a combined report: the sum names it, the parent's total lacks nothing.

    The current liabilities are the 50 that was read. The 80 is stated for a
    subsidiary only, and is no line of this company (ADR 0073).
    """
    subsidiary: Parts = {(None, _DAY): {_PAPER: {"dei:LegalEntityAxis=alph:SubLlcMember": 80}}}
    nothing: Parts = {(None, _DAY): {_PAPER: {_MACHINES: 0, _FINANCE: 0}}}
    whole = {_CURRENT_LIABILITIES: 50}

    assert problems([yearly(balance=whole, parts=subsidiary, sums=_OWN_SUM)]) == ()
    # Parts of zero: the total holds with them and without them.
    assert problems([yearly(balance=whole, parts=nothing, sums=_OWN_SUM)]) == ()


def test_a_line_of_the_sum_with_no_amount_at_all_is_nothing(
    yearly: Yearly, problems: Check
) -> None:
    """A report's sums name every line of every year: one it gives no amount is none (ADR 0104)."""
    sums = {_CURRENT_LIABILITIES: (_SHORT_DEBT, _PAPER, _PAYABLE)}

    assert _kinds(problems([yearly(parts=_BY_BUSINESS, sums=sums)])) == [
        (Figure.SHORT_TERM_DEBT, ProblemKind.LINE_LEFT_OUT, _DAY)
    ]
    # With the accounts payable stated, the sum is judged with them: 250 less 100 and 50.
    stated = {_PAYABLE: 100, _CURRENT_LIABILITIES: 250}
    assert _kinds(problems([yearly(balance=stated, parts=_BY_BUSINESS, sums=sums)])) == [
        (Figure.SHORT_TERM_DEBT, ProblemKind.LINE_LEFT_OUT, _DAY)
    ]
    # Stated and not accounted for by the total, the sum holds in no way.
    assert problems([yearly(balance={_PAYABLE: 100}, parts=_BY_BUSINESS, sums=sums)]) == ()


def test_another_line_of_the_sum_stated_only_by_a_breakdown_counts_with_its_parts(
    yearly: Yearly, problems: Check
) -> None:
    """Two lines of one sum by business only: each is worked out with the other's parts.

    The current liabilities are 250: the 50 that was read, the commercial
    paper of 10 and 90, and accounts payable of 30 and 70, stated by
    business only as well. Until ADR 0104 the sum said nothing, because the
    payable had no amount for the company.
    """
    two: Parts = {
        (None, _DAY): {
            _PAPER: {_MACHINES: 10, _FINANCE: 90},
            _PAYABLE: {_MACHINES: 30, _FINANCE: 70},
        }
    }
    sums = {_CURRENT_LIABILITIES: (_SHORT_DEBT, _PAPER, _PAYABLE)}

    found = problems([yearly(balance={_CURRENT_LIABILITIES: 250}, parts=two, sums=sums)])

    assert _kinds(found) == [(Figure.SHORT_TERM_DEBT, ProblemKind.LINE_LEFT_OUT, _DAY)]
    # The other line's parts do not make the sum hold where they are not what it lacks.
    off = {(None, _DAY): {**two[(None, _DAY)], _PAYABLE: {_MACHINES: 30, _FINANCE: 60}}}
    assert problems([yearly(balance={_CURRENT_LIABILITIES: 250}, parts=off, sums=sums)]) == ()


def test_parts_that_do_not_make_up_what_the_total_lacks_are_not_left_out(
    yearly: Yearly, problems: Check
) -> None:
    """The total lacks 100 and the parts are 70: the report's numbers do not say it is this line."""
    short: Parts = {(None, _DAY): {_PAPER: {_MACHINES: 10, _FINANCE: 60}}}

    assert problems([yearly(parts=short, sums=_OWN_SUM)]) == ()


def test_a_line_split_in_two_ways_is_added_up_each_way_by_itself(
    yearly: Yearly, problems: Check
) -> None:
    """By business 10 and 90, and one region of 40: the two ways are the same money, not 140."""
    two_ways: Parts = {
        (None, _DAY): {
            _PAPER: {
                _MACHINES: 10,
                _FINANCE: 90,
                "srt:StatementGeographicalAxis=country:US": 40,
                # A part of a part, stated for two breakdowns at once, is not counted.
                f"{_FINANCE}|srt:StatementGeographicalAxis=country:US": 30,
            }
        }
    }

    assert _kinds(problems([yearly(parts=two_ways, sums=_OWN_SUM)])) == [
        (Figure.SHORT_TERM_DEBT, ProblemKind.LINE_LEFT_OUT, _DAY)
    ]


def test_a_line_with_an_amount_for_the_whole_company_is_read_and_not_left_out(
    yearly: Yearly, problems: Check
) -> None:
    """A line stated for the company and again by business is counted once, as stated."""
    report = yearly(balance={_PAPER: 100}, parts=_BY_BUSINESS, sums=_OWN_SUM)

    assert problems([report]) == ()


def test_a_line_under_a_total_that_was_read_is_not_left_out(
    yearly: Yearly, problems: Check
) -> None:
    """The report's sums put the line under what was read: its parts are inside the 50."""
    sums = {
        _CURRENT_LIABILITIES: (_SHORT_DEBT, _PAYABLE),
        _SHORT_DEBT: (_PAPER, "us-gaap:LongTermDebtCurrent"),
    }

    assert problems([yearly(parts=_BY_BUSINESS, sums=sums)]) == ()


def test_a_line_of_a_way_that_was_not_read_is_left_out_of_a_flow(
    poc_year: PocYear, problems: Check
) -> None:
    """Depreciation alone is read where amortisation is stated by business only.

    The line is named by the way that needs both lines, which the reports do
    not satisfy. The cash-flow statement's sum is net income, depreciation
    and amortisation: 18 for a quarter, of which 14 and 3 are stated for the
    company. The year's amount rests on four reports, and the problem is
    told once, for the fiscal year.
    """
    flows = {
        **{tag: amounts for tag, amounts in _FLOWS.items() if tag != _AMORTIZATION},
        _CASH_FLOW: (18, 36, 54, 72),
    }
    reports = poc_year(
        2025,
        flows,
        balance=_BALANCE,
        parts={(_AMORTIZATION, _MACHINES): (1, 2, 3, 4)},
        sums={_CASH_FLOW: (_NET, _DEPRECIATION, _AMORTIZATION)},
    )

    found = problems(reports)

    assert _kinds(found) == [
        (Figure.DEPRECIATION_AMORTIZATION, ProblemKind.LINE_LEFT_OUT, _DAY),
    ]
    assert found[0].first_day == date(2025, 1, 1)
    assert found[0].amount == 12 * _M


def test_a_sum_of_another_statement_says_nothing_about_the_figure(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The sum has to be one of the figure's own statement, as the load reads its lines."""
    other = "us-gaap:AdjustmentForAmortization"
    mapping = {
        **poc_mapping,
        Figure.DEPRECIATION_AMORTIZATION: (Reading((Term(_DEPRECIATION, 1), Term(other, 1)), 1),),
    }
    # The income statement's sum: an operating income of 80 is the depreciation
    # of 12 and the other line, 30 and 38 by business. Depreciation and
    # amortisation is a figure of the cash-flow statement.
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {tag: amounts[3] for tag, amounts in _FLOWS.items()},
            (None, _DAY): {tag: amounts[3] for tag, amounts in _BALANCE.items()},
        },
        parts={_YEAR: {other: {_MACHINES: 30, _FINANCE: 38}}},
        sums={_OPERATING: (_DEPRECIATION, other)},
    )
    filings = poc_filings([report])

    assert check(filings, load(filings, mapping), mapping) == ()


def test_a_row_that_reads_the_line_for_its_parts_ends_the_doubt(
    yearly: Yearly, problems: Check
) -> None:
    """The agent names the line for each business, and the figure is whole."""
    whole = AgentRow(
        Figure.SHORT_TERM_DEBT,
        RowKind.READ_ALL,
        (Term(_SHORT_DEBT, 1), Term(_PAPER, 1, _MACHINES), Term(_PAPER, 1, _FINANCE)),
    )

    assert problems([yearly(parts=_BY_BUSINESS, sums=_OWN_SUM)], [whole]) == ()


def test_right_as_loaded_settles_a_line_left_out(yearly: Yearly, problems: Check) -> None:
    """The agent looked: the line is not part of this company's figure."""
    looked = AgentRow(Figure.SHORT_TERM_DEBT, RowKind.AS_LOADED)

    assert problems([yearly(parts=_BY_BUSINESS, sums=_OWN_SUM)], [looked]) == ()


def test_a_row_that_leaves_the_line_out_does_not_end_the_doubt(
    yearly: Yearly, problems: Check
) -> None:
    """Unlike a doubt about a note: such a row is itself the sum with a part missing."""
    partial = AgentRow(Figure.SHORT_TERM_DEBT, RowKind.READ_AS, (Term(_SHORT_DEBT, 1),))

    found = problems([yearly(parts=_BY_BUSINESS, sums=_OWN_SUM)], [partial])

    assert _kinds(found) == [(Figure.SHORT_TERM_DEBT, ProblemKind.LINE_LEFT_OUT, _DAY)]


def test_a_line_stated_for_the_company_with_less_than_its_parts_is_left_out_in_part(
    yearly: Yearly, problems: Check
) -> None:
    """Duke Energy's cost of natural gas, in small: one tag for the company and for a part.

    The short-term debt of 50 is stated for the company, and 100 more under
    the same tag for the finance business. The balance sheet's sum, current
    liabilities of 150, holds only with the two.
    """
    beside: Parts = {(None, _DAY): {_SHORT_DEBT: {_FINANCE: 100}}}
    sums = {_CURRENT_LIABILITIES: (_SHORT_DEBT,)}

    found = problems([yearly(parts=beside, sums=sums)])

    assert _kinds(found) == [(Figure.SHORT_TERM_DEBT, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].detail == (
        f"reads {_SHORT_DEBT} as stated for the company, which is less than the line's parts "
        "together: the balance sheet's own sum holds only with the parts"
    )
    # The same where the report gives both parts: 50 and 100 make the 150.
    both: Parts = {(None, _DAY): {_SHORT_DEBT: {_MACHINES: 50, _FINANCE: 100}}}
    assert _kinds(problems([yearly(parts=both, sums=sums)])) == [
        (Figure.SHORT_TERM_DEBT, ProblemKind.LINE_LEFT_OUT, _DAY)
    ]


def test_a_line_whose_parts_make_up_the_amount_for_the_company_is_whole(
    yearly: Yearly, problems: Check
) -> None:
    """An ordinary breakdown: the sum holds with the amount stated for the company."""
    split: Parts = {(None, _DAY): {_SHORT_DEBT: {_MACHINES: 20, _FINANCE: 30}}}
    sums = {_CURRENT_LIABILITIES: (_SHORT_DEBT,)}

    assert problems([yearly(balance={_CURRENT_LIABILITIES: 50}, parts=split, sums=sums)]) == ()
    # A subsidiary's line of a combined report is no part beside the parent's amount.
    subsidiary: Parts = {(None, _DAY): {_SHORT_DEBT: {"dei:LegalEntityAxis=alph:SubMember": 100}}}
    assert problems([yearly(parts=subsidiary, sums=sums)]) == ()


def test_working_capital_leaves_out_two_lines_its_own_sum_adds_by_part(
    poc_report: PocReport, problems: Check
) -> None:
    """Insulet's 2022: receivables and accrued liabilities for related and other parties only.

    The cash-flow statement's sum is net income 56, depreciation 12, less
    the inventories' increase of 5, less the receivables' of 10 and 20, plus
    the accrued liabilities' of 30 and 10: 73. Working capital added was the
    inventories alone, 5, where the statement says it released 5.
    """
    inventories = "us-gaap:IncreaseDecreaseInInventories"
    receivable = "us-gaap:IncreaseDecreaseInAccountsReceivable"
    accrued = "alph:IncreaseDecreaseInAccruedLiabilities"
    related = "us-gaap:RelatedPartyTransactionsByRelatedPartyAxis=us-gaap:RelatedPartyMember"
    others = "us-gaap:RelatedPartyTransactionsByRelatedPartyAxis=us-gaap:NonrelatedPartyMember"
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _CASH_FLOW: 73, inventories: 5},
            (None, _DAY): {tag: amounts[3] for tag, amounts in _BALANCE.items()},
        },
        parts={
            _YEAR: {
                receivable: {related: 10, others: 20},
                accrued: {related: 30, others: 10},
            }
        },
        sums={
            _CASH_FLOW: (_NET, _DEPRECIATION, f"-{inventories}", f"-{receivable}", accrued),
        },
    )

    found = problems([report])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].amount == 5 * _M
    # The company's own tag is named too: the report's sum adds it as a change.
    assert found[0].detail.startswith(f"leaves out {accrued}, {receivable}, stated only for")
    # A row that names every part ends it.
    whole = AgentRow(
        Figure.WORKING_CAPITAL_ADDED,
        RowKind.READ_ALL,
        (
            Term(inventories, 1),
            Term(receivable, 1, related),
            Term(receivable, 1, others),
            Term(accrued, -1, related),
            Term(accrued, -1, others),
        ),
    )
    assert problems([report], [whole]) == ()


# --- a mapped line beside the one that was read (ADR 0109) --------------------------------------

_BOTH: str = "us-gaap:DepreciationDepletionAndAmortization"


def _stops_at_the_first_way(mapping: PlainMapping) -> PlainMapping:
    """The mapping as the shipped one reads depreciation: one tag first, then two together."""
    return {
        **mapping,
        Figure.DEPRECIATION_AMORTIZATION: (
            Reading((Term(_BOTH, 1),)),
            Reading((Term(_DEPRECIATION, 1), Term(_AMORTIZATION, 1)), 2),
        ),
    }


def _two_add_backs(poc_report: PocReport, sums: Mapping[str, Sequence[str]] | None) -> Report:
    """Alpha's yearly report with two add-backs on its cash-flow statement: 12 and 4."""
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag not in (_DEPRECIATION,)}
    return poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _BOTH: 12},
            (None, _DAY): {tag: amounts[3] for tag, amounts in _BALANCE.items()},
        },
        on_cash_flow=[_BOTH],
        sums=sums,
    )


def test_a_line_of_another_way_that_stands_beside_the_one_read_is_left_out(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """CME Group: "Depreciation and amortization" was read, the purchased intangibles' not.

    The mapping reads the first tag a report has and stops. The cash-flow
    statement adds back a second line the mapping names in another way, and
    its own sum adds the two with one sign: 12 was loaded where the
    statement adds back 16.
    """
    mapping = _stops_at_the_first_way(poc_mapping)
    report = _two_add_backs(poc_report, {_CASH_FLOW: (_NET, _BOTH, _AMORTIZATION)})
    filings = poc_filings([report])

    found = check(filings, load(filings, mapping), mapping)

    assert _kinds(found) == [(Figure.DEPRECIATION_AMORTIZATION, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].amount == 12 * _M
    assert found[0].detail == (
        f"leaves out {_AMORTIZATION}, which the cash-flow statement states for the company "
        "beside what was read: its own sum adds the two with one sign"
    )
    # A row that reads both ends it, and so does "right as loaded".
    both = AgentRow(
        Figure.DEPRECIATION_AMORTIZATION,
        RowKind.READ_ALL,
        (Term(_BOTH, 1), Term(_AMORTIZATION, 1)),
    )
    assert check(filings, load(filings, mapping, [both]), mapping, [both]) == ()
    looked = AgentRow(Figure.DEPRECIATION_AMORTIZATION, RowKind.AS_LOADED)
    assert check(filings, load(filings, mapping, [looked]), mapping, [looked]) == ()


def test_a_line_under_the_one_read_or_in_no_sum_does_not_stand_beside_it(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A part of the total that was read is inside it; without a sum code cannot tell."""
    mapping = _stops_at_the_first_way(poc_mapping)
    for sums in (
        None,
        # The amortisation is a part of the line that was read.
        {_CASH_FLOW: (_NET, _BOTH), _BOTH: (_AMORTIZATION,)},
        # The two are added with opposite signs: not two lines of one kind.
        {_CASH_FLOW: (_NET, _BOTH, f"-{_AMORTIZATION}")},
    ):
        filings = poc_filings([_two_add_backs(poc_report, sums)])
        assert check(filings, load(filings, mapping), mapping) == ()


# --- a gross profit made from lines that are not the company's cost of sales (ADR 0105) ---------

_UPKEEP: str = "alph:OperationAndMaintenance"
_STAFF: str = "alph:SalariesAndBenefits"

# Builds Alpha's yearly report of 2025 without a printed gross profit: its
# cost line, what else its income statement prints, and each line's label.
type Costs = Callable[..., Report]


@pytest.fixture
def costs(poc_report: PocReport) -> Costs:
    """Return a function that builds the yearly report of 2025 with labelled cost lines."""

    def build(cost: int, label: str, more: Mapping[str, tuple[int, str]] | None = None) -> Report:
        flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _GROSS}
        lines = {tag: amount for tag, (amount, _) in (more or {}).items()}
        return poc_report(
            "10-K",
            date(2026, 2, 1),
            {
                _YEAR: {**flows, _COST: cost, **lines},
                (None, _DAY): {tag: amounts[3] for tag, amounts in _BALANCE.items()},
            },
            labels={_COST: label, **{tag: words for tag, (_, words) in (more or {}).items()}},
        )

    return build


def test_a_cost_the_company_calls_its_cost_of_sales_is_not_doubted_above_three_tenths(
    costs: Costs, problems: Check
) -> None:
    """150 of the 320 Alpha spends, on a line called cost of sales: the company's own figure."""
    assert problems([costs(150, "Cost of sales")]) == ()
    assert problems([costs(150, "Total costs of revenues")]) == ()
    assert problems([costs(150, "Cost of goods sold, excluding depreciation")]) == ()


def test_a_cost_read_from_a_line_called_something_else_is_doubted_below_six_tenths(
    costs: Costs, problems: Check
) -> None:
    """A coffee chain's product and distribution costs, without its stores' running costs."""
    found = problems([costs(150, "Product and distribution costs")])

    assert _kinds(found) == [(Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, _DAY)]
    assert found[0].detail == (
        "made with a cost of 150000000, which is 46% of the operating costs of 320000000, read "
        "from lines the company does not print as its cost of sales for the whole company"
    )
    # At the limit the lines read are the larger part of the costs, whatever they are called.
    at_the_limit = 320 * BUILT_COST_HUNDREDTHS // 100
    assert problems([costs(at_the_limit, "Product and distribution costs")]) == ()
    assert problems([costs(at_the_limit - 1, "Product and distribution costs")]) != ()


def test_a_cost_of_sales_read_for_a_part_of_the_company_is_doubted(
    poc_report: PocReport, problems: Check
) -> None:
    """Berkshire Hathaway: the cost of sales of one business, against the revenue of all."""
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag not in (_GROSS, _COST)}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: flows, (None, _DAY): {tag: amounts[3] for tag, amounts in _BALANCE.items()}},
        parts={_YEAR: {_COST: {_MACHINES: 150}}},
        labels={_COST: "Cost of sales and services"},
    )
    built = AgentRow(
        Figure.GROSS_PROFIT, RowKind.READ_ALL, (Term(_REVENUE, 1), Term(_COST, -1, _MACHINES))
    )

    found = problems([report], [built])

    assert _kinds(found) == [(Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, _DAY)]
    assert "does not print as its cost of sales for the whole company" in found[0].detail


@pytest.mark.parametrize(
    "label",
    [
        "Other operation and maintenance",
        "Operation, maintenance and other",
        "Operating and maintenance",
        "Maintenance and other operating expenses",
        "Salaries, wages and benefits",
        "Personnel costs",
    ],
)
def test_a_line_of_costs_by_their_nature_left_out_is_doubted_whatever_the_cost(
    costs: Costs, problems: Check, label: str
) -> None:
    """A utility's fuel beside its operation and maintenance: 240 of 320, and still in doubt."""
    found = problems([costs(240, "Cost of sales", {_UPKEEP: (60, label)})])

    assert _kinds(found) == [(Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, _DAY)]
    assert found[0].detail == (
        "made with a cost of 240000000, which is 75% of the operating costs of 320000000, from "
        f"a statement that lists costs by their nature: it prints the line '{label}', which the "
        "figure leaves out"
    )


def test_a_line_of_pay_in_shares_or_of_costs_by_function_is_no_line_by_nature(
    costs: Costs, problems: Check
) -> None:
    """A software company prints its share-based pay apart; that is not its staff by nature."""
    assert problems([costs(240, "Cost of sales", {_STAFF: (30, "Stock-based compensation")})]) == ()
    assert problems([costs(240, "Cost of sales", {_STAFF: (30, "Research and development")})]) == ()
    # International Paper's line of property taxes names the payroll it leaves out.
    taxes = {_STAFF: (30, "Taxes other than payroll and income taxes")}
    assert problems([costs(240, "Cost of products sold", taxes)]) == ()


def test_a_cost_that_reads_the_staff_line_leaves_nothing_out(costs: Costs, problems: Check) -> None:
    """A restaurant chain's labor is part of its cost: the row reads it, and nothing is left out."""
    report = costs(150, "Food and beverage", {_STAFF: (90, "Restaurant labor")})
    with_labor = AgentRow(
        Figure.COST_OF_REVENUE, RowKind.READ_ALL, (Term(_COST, 1), Term(_STAFF, 1))
    )

    assert _kinds(problems([report])) == [(Figure.GROSS_PROFIT, ProblemKind.SMALL_COST, _DAY)]
    assert problems([report], [with_labor]) == ()


def test_right_as_loaded_and_not_printed_settle_a_cost_by_nature(
    costs: Costs, problems: Check
) -> None:
    """The agent read the statement: the figure stands, or the company has none."""
    report = costs(240, "Fuel", {_UPKEEP: (60, "Operation and maintenance")})

    assert problems([report], [AgentRow(Figure.GROSS_PROFIT, RowKind.AS_LOADED)]) == ()
    assert problems([report], [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)]) == ()


# --- debt answered "not printed" in a year with interest (ADR 0106) ----------------------------

_NO_DEBT: Mapping[str, tuple[int, int, int, int] | None] = {_SHORT_DEBT: None, _LONG_DEBT: None}
_NONE_IN_2023 = AgentRow(Figure.TOTAL_DEBT, RowKind.NOT_PRINTED, (), until=date(2023, 12, 31))


def test_debt_answered_not_printed_in_a_year_with_interest_is_doubted(
    years: Years, problems: Check
) -> None:
    """Bloom Energy's 2016: no balance sheet shows the day, and the company paid interest."""
    reports = years([2023, 2024, 2025], {2023: _NO_DEBT})

    found = problems(reports, [_NONE_IN_2023])

    assert _kinds(found) == [
        (Figure.TOTAL_DEBT, ProblemKind.INTEREST_WITHOUT_DEBT, date(2023, 12, 31))
    ]
    assert found[0].first_day is None
    assert found[0].detail == (
        "debt is answered not printed, which the screen reads as no debt, and the period that "
        "ends on this day has interest of 8000000"
    )


def test_debt_answered_not_printed_without_interest_is_no_debt(
    years: Years, problems: Check
) -> None:
    """A company that paid no interest, or a fee under the floor, had no borrowings."""
    under = (INTEREST_FLOOR - 1) // _M
    assert under == 0
    without: Spoil = {2023: {**_NO_DEBT, _INTEREST: None}}

    assert problems(years([2023, 2024, 2025], without), [_NONE_IN_2023]) == ()


def test_right_as_loaded_for_the_debt_total_settles_interest_without_debt(
    years: Years, problems: Check
) -> None:
    """The agent looked: the interest is on a lease, and the company had no borrowings."""
    reports = years([2023, 2024, 2025], {2023: _NO_DEBT})
    looked = AgentRow(
        Figure.TOTAL_DEBT, RowKind.AS_LOADED, (), date(2023, 12, 31), date(2023, 12, 31)
    )

    assert problems(reports, [_NONE_IN_2023, looked]) == ()


# --- a balance read from a note, past the lines of the balance sheet (ADR 0113) -----------------

_SENIOR_NOTES: str = "us-gaap:SeniorNotes"
_CREDIT_FACILITY: str = "us-gaap:LongTermLineOfCredit"


def _debt_in_two_ways(mapping: PlainMapping) -> PlainMapping:
    """Long-term debt as the shipped mapping reads it: one total first, then its kinds."""
    return {
        **mapping,
        Figure.LONG_TERM_DEBT: (
            Reading((Term(_LONG_DEBT, 1),)),
            Reading((Term(_SENIOR_NOTES, 1), Term(_CREDIT_FACILITY, 1)), 1),
        ),
    }


def _debt_by_kind(poc_report: PocReport, credit_facility: int) -> list[Report]:
    """Alpha's reports of 2024 and 2025, the second with its long-term debt by kind.

    In 2024 the balance sheet prints one line of long-term debt. In 2025 it
    prints senior notes of 200 and a credit facility, and a note states the
    senior notes again as long-term debt, the tag the mapping reads first.
    A line that any report's balance sheet shows is not doubted for being
    in a note, so the older check says nothing.
    """
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items()}
    whole = {tag: amounts[3] for tag, amounts in _BALANCE.items()}
    by_kind = {tag: amount for tag, amount in whole.items() if tag != _LONG_DEBT}
    year_before = (date(2024, 1, 1), date(2024, 12, 31))
    return [
        poc_report("10-K", date(2025, 2, 1), {year_before: flows, (None, year_before[1]): whole}),
        poc_report(
            "10-K",
            date(2026, 2, 1),
            {
                _YEAR: flows,
                (None, _DAY): {**by_kind, _SENIOR_NOTES: 200, _CREDIT_FACILITY: credit_facility},
            },
            notes={(None, _DAY): {_LONG_DEBT: 200}},
        ),
    ]


def test_a_balance_read_from_a_note_past_the_lines_of_the_balance_sheet_is_doubted(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """EQT, 2018: long-term debt of 3,993 million from a note, and 800 more on the balance sheet.

    Alpha's note gives 200. Its balance sheet prints senior notes of 200 and
    a credit facility of 80, which a later way of the mapping names.
    """
    mapping = _debt_in_two_ways(poc_mapping)
    filings = poc_filings(_debt_by_kind(poc_report, 80))

    found = check(filings, load(filings, mapping), mapping)

    assert _kinds(found) == [(Figure.LONG_TERM_DEBT, ProblemKind.OFF_STATEMENT, _DAY)]
    assert found[0].amount == 200 * _M
    assert found[0].detail == (
        f"read from {_LONG_DEBT}, which the balance sheet of its report does not show, where "
        f"it prints {_CREDIT_FACILITY}, {_SENIOR_NOTES}"
    )
    # A row of the agent for the figure and the day ends it: the agent has looked.
    both = AgentRow(
        Figure.LONG_TERM_DEBT,
        RowKind.READ_AS,
        (Term(_SENIOR_NOTES, 1), Term(_CREDIT_FACILITY, 1)),
    )
    assert check(filings, load(filings, mapping, [both]), mapping, [both]) == ()


def test_lines_of_the_balance_sheet_that_add_up_to_the_note_are_not_doubted(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The note's total is the statement's lines: 200 of senior notes and 8 of a facility.

    Within the trial's tolerance of the 200 that was read, there is nothing
    for an agent to find.
    """
    mapping = _debt_in_two_ways(poc_mapping)
    filings = poc_filings(_debt_by_kind(poc_report, 8))

    assert check(filings, load(filings, mapping), mapping) == ()


# --- working capital that takes a line from outside the statement's changes (ADR 0118) ---------

_CHANGES: str = "us-gaap:IncreaseDecreaseInOperatingCapitalAbstract"
_ADJUSTMENTS: str = "us-gaap:AdjustmentsToReconcileNetIncomeLossAbstract"
_INVENTORY: str = "us-gaap:IncreaseDecreaseInInventories"
_PAYABLES: str = "us-gaap:IncreaseDecreaseInAccountsPayable"
# A charge of the period under a tag that reads like a change: Carvana's
# "Tax receivable agreement expense" is one of its own.
_CHARGE: str = "alph:IncreaseDecreaseInLegalReserve"


def _with_a_charge(
    poc_report: PocReport, charge: int, *, inventory: int = 30, headed: bool = True
) -> Report:
    """Alpha's report of 2025 with its working capital by line and a charge among its adjustments.

    Inventories took 30 and payables gave 10: working capital added of 20.
    The statement's own sum of operating cash flow adds the charge back as
    well, under a tag that begins as a change does.
    """
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}
    lines = {_INVENTORY: inventory, _PAYABLES: 10, _CHARGE: charge}
    outline = {_CHANGES: (_INVENTORY, _PAYABLES), _ADJUSTMENTS: (_CHARGE, _DEPRECIATION)}
    return poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, **lines},
            (None, _DAY): {tag: amounts[3] for tag, amounts in _BALANCE.items()},
        },
        sums={_CASH_FLOW: (_NET, f"-{_INVENTORY}", _PAYABLES, _CHARGE)},
        under=outline if headed else None,
    )


def test_working_capital_that_takes_a_line_from_among_the_adjustments_is_doubted(
    poc_report: PocReport, problems: Check
) -> None:
    """Carvana: 2,200 million of an expense, under such a tag, made 480 into -1,720.

    Alpha's working capital added is 20 by its two lines. With the charge of
    40 that its statement adds back it was loaded as -20.
    """
    found = problems([_with_a_charge(poc_report, 40)])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)]
    assert found[0].amount == -20 * _M
    assert found[0].detail == (
        f"takes {_CHARGE}, which the cash-flow statement prints outside its changes in assets "
        "and liabilities"
    )
    # A row of the agent for the figure and the year ends it: it has looked.
    without = AgentRow(
        Figure.WORKING_CAPITAL_ADDED,
        RowKind.READ_AS,
        (Term(_INVENTORY, 1), Term(_PAYABLES, -1)),
    )
    assert problems([_with_a_charge(poc_report, 40)], [without]) == ()
    looked = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.AS_LOADED)
    assert problems([_with_a_charge(poc_report, 40)], [looked]) == ()


def test_a_small_line_or_a_statement_without_a_heading_raises_no_such_doubt(
    poc_report: PocReport, problems: Check
) -> None:
    """Under a twentieth of the figure the line moves nothing; without a heading none is outside.

    A charge of 5 beside working capital added of 120 leaves 115.
    """
    assert problems([_with_a_charge(poc_report, 5, inventory=130)]) == ()
    assert problems([_with_a_charge(poc_report, 40, headed=False)]) == ()


_SETTLEMENT: str = "us-gaap:PaymentsForSettlementOfLegalClaims"
_PENSION: str = "us-gaap:PensionContributions"


def _with_a_line_inside(poc_report: PocReport, tag: str, paid: int) -> Report:
    """Alpha's report of 2025 with a line in its section of changes under a tag of another kind.

    Inventories took 30 and payables gave 10. The statement prints one line
    more among them, a payment, which its sum of operating cash flow takes
    away; its tag does not begin as a change does, so the load does not
    read it.
    """
    flows = {tag_: amounts[3] for tag_, amounts in _FLOWS.items() if tag_ != _WORKING_CAPITAL}
    return poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _INVENTORY: 30, _PAYABLES: 10, tag: paid},
            (None, _DAY): {name: amounts[3] for name, amounts in _BALANCE.items()},
        },
        sums={_CASH_FLOW: (_NET, f"-{_INVENTORY}", _PAYABLES, f"-{tag}")},
        under={_CHANGES: (_INVENTORY, _PAYABLES, tag)},
        on_cash_flow=(tag,),
    )


def test_a_line_of_the_section_under_another_tag_is_left_out_of_working_capital(
    poc_report: PocReport, problems: Check
) -> None:
    """PPG: "Other 195" among its changes, under a tag the load does not read (ADR 0119).

    Alpha settled a claim for 15 and prints the payment in its section of
    changes: working capital added is 35 by the section and was loaded as 20.
    """
    report = _with_a_line_inside(poc_report, _SETTLEMENT, 15)

    found = problems([report])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].amount == 20 * _M
    assert found[0].detail == (
        f"leaves out {_SETTLEMENT}, which the cash-flow statement prints among its changes in "
        "assets and liabilities"
    )
    # A row that reads the section's three lines ends it, and so does "right as loaded".
    by_the_section = AgentRow(
        Figure.WORKING_CAPITAL_ADDED,
        RowKind.READ_AS,
        (Term(_INVENTORY, 1), Term(_PAYABLES, -1), Term(_SETTLEMENT, 1)),
    )
    assert problems([report], [by_the_section]) == ()
    assert problems([report], [AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.AS_LOADED)]) == ()


_OWN_CHANGE: str = "alpha:IncreaseDecreaseInAccruedInsurance"


def test_without_a_sum_of_its_own_a_report_is_asked_about_every_line_of_its_section(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Rollins: "Accrued insurance" under its own tag, in a report that states no sum (ADR 0132).

    Alpha's report states no sum of operating cash flow, so the figure is
    read from the mapping's standard lines: inventories took 30 and payables
    gave 10. Its section prints a third line, under the company's own tag,
    of 15, which no standard row can name.
    """
    by_lines = Reading((Term(_INVENTORY, 1), Term(_PAYABLES, -1)), 1)
    mapping = {**poc_mapping, Figure.WORKING_CAPITAL_ADDED: (by_lines,)}
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _INVENTORY: 30, _PAYABLES: 10, _OWN_CHANGE: 15},
            (None, _DAY): {name: amounts[3] for name, amounts in _BALANCE.items()},
        },
        under={_CHANGES: (_INVENTORY, _PAYABLES, _OWN_CHANGE)},
    )

    def problems(rows: Sequence[AgentRow] = ()) -> tuple[Problem, ...]:
        filings = poc_filings([report])
        return check(filings, load(filings, mapping, rows), mapping, rows)

    found = problems()

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].amount == 20 * _M
    assert found[0].detail == (
        f"leaves out {_OWN_CHANGE}, which the cash-flow statement prints among its changes in "
        "assets and liabilities"
    )
    by_the_section = AgentRow(
        Figure.WORKING_CAPITAL_ADDED,
        RowKind.READ_AS,
        (Term(_INVENTORY, 1), Term(_PAYABLES, -1), Term(_OWN_CHANGE, -1)),
    )
    assert problems([by_the_section]) == ()


def test_a_year_one_report_prints_in_two_parts_is_held_against_the_page_part_by_part(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Corteva's 2017: a line of 260 that only its predecessor's column prints (ADR 0132).

    Alpha's report prints 2025 as an old company's period to 9 February and
    a new one's from 10 February, and states no sum of operating cash flow.
    The first period's section prints a line under the company's own tag
    that the second does not: the first period is asked about, by its own
    amount, and the second is not.
    """
    by_lines = Reading((Term(_INVENTORY, 1), Term(_PAYABLES, -1)), 1)
    mapping = {**poc_mapping, Figure.WORKING_CAPITAL_ADDED: (by_lines,)}
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}
    before = (date(2025, 1, 1), date(2025, 2, 9))
    after = (date(2025, 2, 10), date(2025, 12, 31))
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            before: {**flows, _INVENTORY: 30, _PAYABLES: 10, _OWN_CHANGE: 15},
            after: {**flows, _INVENTORY: 50, _PAYABLES: 20},
            (None, _DAY): {name: amounts[3] for name, amounts in _BALANCE.items()},
        },
        under={_CHANGES: (_INVENTORY, _PAYABLES, _OWN_CHANGE)},
    )
    filings = poc_filings([report])

    found = [
        problem
        for problem in check(filings, load(filings, mapping), mapping)
        if problem.kind is ProblemKind.LINE_LEFT_OUT
    ]

    assert [(problem.first_day, problem.last_day, problem.amount) for problem in found] == [
        (*before, 20 * _M)
    ]
    assert found[0].detail.startswith(f"leaves out {_OWN_CHANGE}, which")


_REGULATORY: str = "us-gaap:IncreaseDecreaseInRegulatoryAssetsAndLiabilities"
_RELATED: str = "us-gaap:IncreaseDecreaseInAccountsPayableRelatedParties"


def _with_a_line_beside_the_sum(poc_report: PocReport, tag: str, amount: int, total: int) -> Report:
    """Alpha's report of 2025 with a line in its section that its own sum does not add.

    Net income of 56, inventories that took 30 and payables that gave 10
    add up to an operating cash flow of 36.
    """
    flows = {
        tag_: amounts[3]
        for tag_, amounts in _FLOWS.items()
        if tag_ not in (_WORKING_CAPITAL, _CASH_FLOW)
    }
    return poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _CASH_FLOW: total, _INVENTORY: 30, _PAYABLES: 10, tag: amount},
            (None, _DAY): {name: amounts[3] for name, amounts in _BALANCE.items()},
        },
        sums={_CASH_FLOW: (_NET, f"-{_INVENTORY}", _PAYABLES)},
        under={_CHANGES: (_INVENTORY, _PAYABLES, tag)},
    )


def test_a_line_the_sum_does_not_add_is_asked_for_where_the_sum_lacks_it(
    poc_report: PocReport, problems: Check
) -> None:
    """Exelon's 2020: "Regulatory assets and liabilities, net" is what its sum lacks (ADR 0133).

    Alpha's sum adds up to 36 and its statement prints an operating cash
    flow of 12: the 24 between them is the line the section prints and the
    sum leaves out. Where the sum adds up without the line, as with a
    balance with related parties that is a part of the line above it,
    nothing is asked.
    """
    lacking = _with_a_line_beside_the_sum(poc_report, _REGULATORY, 24, total=12)
    a_part = _with_a_line_beside_the_sum(poc_report, _RELATED, 4, total=36)

    found = problems([lacking])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].detail.startswith(f"leaves out {_REGULATORY}, which")
    assert problems([a_part]) == ()


def test_a_pension_contribution_in_the_section_is_never_working_capital(
    poc_report: PocReport, problems: Check
) -> None:
    """The author's answer of 2026-12-24: Howmet's 290 among its changes is left out.

    The plan's cost is in the profit already. A line of under a twentieth
    of the figure is not asked about either.
    """
    assert problems([_with_a_line_inside(poc_report, _PENSION, 15)]) == ()
    assert problems([_with_a_line_inside(poc_report, _SETTLEMENT, 0)]) == ()


def test_lending_printed_in_the_section_is_never_working_capital(
    poc_report: PocReport, problems: Check
) -> None:
    """Block: "Sales, principal payments, and forgiveness of loans" among its changes.

    The loans it makes are left out of the figure, so what it collects on
    them is too: the check does not ask for the line.
    """
    collected = "alph:ProceedsFromSaleCollectionAndForgivenessOfLoans"

    assert problems([_with_a_line_inside(poc_report, collected, 15)]) == ()


def test_a_remainder_printed_outside_the_section_is_asked_about_too(
    poc_report: PocReport, problems: Check
) -> None:
    """RTX: "other operating activities, net" of 867 after its section, counted by its tag."""
    other = "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet"
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _INVENTORY: 30, _PAYABLES: 10, other: 25},
            (None, _DAY): {tag: amounts[3] for tag, amounts in _BALANCE.items()},
        },
        sums={_CASH_FLOW: (_NET, f"-{_INVENTORY}", _PAYABLES, f"-{other}")},
        under={_CHANGES: (_INVENTORY, _PAYABLES), _ADJUSTMENTS: (other,)},
    )

    found = problems([report])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)]
    assert found[0].amount == 45 * _M


def test_where_the_page_says_it_the_section_is_the_pages_and_not_the_outlines(
    poc_report: PocReport, problems: Check, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ExxonMobil: the outline places "All other items - net" in the section, the page after it.

    Alpha's outline has its "other" of 25 among the changes, and by it
    nothing is wrong with a working capital of 45. Its page sets inventories
    and payables in under the heading and "other" where the heading stands
    (ADR 0121). "Right as loaded" does not settle what the page says; a row
    that reads the page's two lines does.
    """
    other = "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet"
    report = _with_a_line_inside(poc_report, other, 25)
    assert problems([report]) == ()
    monkeypatch.setattr(
        "pyvalue.poc.checks.printed_section",
        lambda _: PrintedSection(
            inside=frozenset({_INVENTORY, _PAYABLES}), never=frozenset(), outside=frozenset({other})
        ),
    )

    found = problems([report])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)]
    assert found[0].detail == (
        f"takes {other}, which the page of {report.printed.report.filing} sets, by how far in "
        "its lines stand, outside its changes in assets and liabilities, or names as a pension "
        "or benefit plan's, as income taxes or as lending"
    )
    as_loaded = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.AS_LOADED)
    assert _kinds(problems([report], [as_loaded])) == _kinds(found)
    by_the_page = AgentRow(
        Figure.WORKING_CAPITAL_ADDED, RowKind.READ_AS, (Term(_INVENTORY, 1), Term(_PAYABLES, -1))
    )
    assert problems([report], [by_the_page]) == ()


def test_a_line_the_page_names_as_a_pension_plans_is_outside_wherever_it_stands(
    poc_report: PocReport, problems: Check, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Xcel Energy: 125 of "pension and other employee benefit obligations" in the section."""
    employees = "us-gaap:IncreaseDecreaseInEmployeeRelatedLiabilities"
    report = _with_a_line_inside(poc_report, employees, 25)
    monkeypatch.setattr(
        "pyvalue.poc.checks.printed_section",
        lambda _: PrintedSection(
            frozenset({_INVENTORY, _PAYABLES, employees}), frozenset({employees})
        ),
    )

    found = problems([report])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)]
    assert found[0].detail.startswith(f"takes {employees}, which the page of ")


def test_a_page_without_tags_is_gone_by_only_where_it_knows_every_line_read(
    poc_report: PocReport, problems: Check, monkeypatch: pytest.MonkeyPatch
) -> None:
    """EOG's page of 2018 names its line of working capital for investing in words of its own.

    That line is known on the page, which sets it outside the section, and
    the year is held against its own page (ADR 0122). Altria's "Other, net"
    stands twice on its statement, so its page of 2018 does not know it:
    the page says too little, and with no other report's page to go by the
    outline is asked, which has the line among the changes.
    """
    other = "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet"
    report = _with_a_line_inside(poc_report, other, 25)
    lines = frozenset({_INVENTORY, _PAYABLES})

    def by_words(outside: frozenset[str]) -> Callable[[Report], PrintedSection]:
        return lambda _: PrintedSection(lines, frozenset(), outside=outside, by_words=True)

    monkeypatch.setattr("pyvalue.poc.checks.printed_section", by_words(frozenset({other})))
    known = problems([report])
    monkeypatch.setattr("pyvalue.poc.checks.printed_section", by_words(frozenset()))

    assert _kinds(known) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)]
    assert problems([report]) == ()


def test_a_line_the_page_sets_in_the_section_is_asked_for_by_the_page(
    poc_report: PocReport, problems: Check, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Casey's: "Other, net" stands in under its heading, and the outline has it outside."""
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _INVENTORY: 30, _PAYABLES: 10, _SETTLEMENT: 15},
            (None, _DAY): {tag: amounts[3] for tag, amounts in _BALANCE.items()},
        },
        sums={_CASH_FLOW: (_NET, f"-{_INVENTORY}", _PAYABLES, f"-{_SETTLEMENT}")},
        under={_CHANGES: (_INVENTORY, _PAYABLES), _ADJUSTMENTS: (_SETTLEMENT,)},
        on_cash_flow=(_SETTLEMENT,),
    )
    assert problems([report]) == ()
    monkeypatch.setattr(
        "pyvalue.poc.checks.printed_section",
        lambda _: PrintedSection(frozenset({_INVENTORY, _PAYABLES, _SETTLEMENT}), frozenset()),
    )

    found = problems([report])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].detail == (
        f"leaves out {_SETTLEMENT}, which the page of {report.printed.report.filing} sets, by "
        "how far in its lines stand, among its changes in assets and liabilities"
    )


def test_by_the_page_a_line_of_the_section_is_asked_for_whatever_its_tag(
    poc_report: PocReport, problems: Check, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Consolidated Edison: the allowance for uncollectible accounts beside its receivables.

    Its tag is a provision's. By the outline such a line is not asked
    about: the outline places charges without cash among the changes that
    the page prints above them. On the page the section is the page's own,
    and the author's rule counts its lines whatever their tags (ADR 0121).
    Lending is the exception: Block prints what it collects on its loans
    among its changes.
    """
    provision = "us-gaap:ProvisionForDoubtfulAccounts"
    collected = "alph:ProceedsFromSaleCollectionAndForgivenessOfLoans"
    report = _with_a_line_inside(poc_report, provision, 15)
    lending = _with_a_line_inside(poc_report, collected, 15)
    assert problems([report]) == ()

    def page(*lines: str) -> Callable[[Report], PrintedSection]:
        return lambda _: PrintedSection(frozenset({_INVENTORY, _PAYABLES, *lines}), frozenset())

    monkeypatch.setattr("pyvalue.poc.checks.printed_section", page(provision))
    found = problems([report])
    monkeypatch.setattr("pyvalue.poc.checks.printed_section", page(collected))

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].detail.startswith(f"leaves out {provision}, which the page of ")
    assert problems([lending]) == ()


def test_income_taxes_in_the_section_are_neither_asked_for_nor_counted(
    poc_report: PocReport, problems: Check, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The author's rule of ADR 0123: RTX's "Income taxes" of 1,579 million in its section.

    A line under a tag for income taxes is not read by the load, and the
    check does not ask for it though the page sets it in the section. A
    line the page names income taxes under a tag of another kind, which the
    load reads, is doubted like a pension line.
    """
    payable = "us-gaap:IncreaseDecreaseInAccruedIncomeTaxesPayable"
    accrued = "us-gaap:IncreaseDecreaseInAccruedTaxesPayable"
    by_its_tag = _with_a_line_inside(poc_report, payable, 25)
    by_its_name = _with_a_line_inside(poc_report, accrued, 25)
    lines = frozenset({_INVENTORY, _PAYABLES})

    monkeypatch.setattr(
        "pyvalue.poc.checks.printed_section",
        lambda _: PrintedSection(lines | {payable}, frozenset({payable})),
    )
    not_asked = problems([by_its_tag])
    monkeypatch.setattr(
        "pyvalue.poc.checks.printed_section",
        lambda _: PrintedSection(lines | {accrued}, frozenset({accrued})),
    )

    assert not_asked == ()
    assert _kinds(problems([by_its_name])) == [
        (Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)
    ]


def test_a_year_whose_own_page_shows_no_layout_is_held_against_the_nearest_reports_page(
    poc_report: PocReport, years: Years, problems: Check, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fiscal 2016 is stated by reports from before the tags were in the page (ADR 0121).

    A company sets its statement the same way from year to year. Alpha's
    report of 2025 shows no layout to code; the page of its report of 2024
    sets "other" where the heading stands. The year 2025 is held against
    that page for the lines it prints, and "right as loaded" settles it,
    for the layout is another report's. A line the other page does not
    print at all is not judged.
    """
    other = "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet"
    year_2024 = years([2024])
    older = next(each for each in year_2024 if each.printed.report.form == "10-K")
    reports = [*year_2024, _with_a_line_inside(poc_report, other, 25)]

    def page(outside: frozenset[str]) -> Callable[[Report], PrintedSection | None]:
        said = PrintedSection(
            inside=frozenset({_INVENTORY, _PAYABLES}), never=frozenset(), outside=outside
        )
        return lambda each: (
            said if each.printed.report.filing == older.printed.report.filing else None
        )

    def of_2025(found: Sequence[Problem]) -> list[Problem]:
        return [
            each
            for each in found
            if each.figure is Figure.WORKING_CAPITAL_ADDED and each.last_day == _DAY
        ]

    monkeypatch.setattr("pyvalue.poc.checks.printed_section", page(frozenset({other})))
    (found,) = of_2025(problems(reports))
    as_loaded = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.AS_LOADED)
    settled = of_2025(problems(reports, [as_loaded]))
    monkeypatch.setattr("pyvalue.poc.checks.printed_section", page(frozenset()))

    assert found.kind is ProblemKind.OFF_STATEMENT
    assert found.detail == (
        f"takes {other}, which the page of {older.printed.report.filing}, the nearest yearly "
        "report whose page shows its layout, sets, by how far in its lines stand, outside its "
        "changes in assets and liabilities, or names as a pension or benefit plan's, as "
        "income taxes or as lending"
    )
    assert settled == []
    assert of_2025(problems(reports)) == []


def test_a_statement_without_a_section_is_asked_about_a_line_it_calls_a_change(
    poc_report: PocReport, problems: Check
) -> None:
    """Arthur J. Gallagher: "Net change in accrued compensation and other accrued liabilities".

    Its statement prints no heading over its changes, and the line stands
    under a tag of the company's own, which the load does not read: 363
    million beside a working capital added of 322 million (ADR 0122). The
    statement's own name for a line says it is a change. A name that speaks
    of a value is no change in an asset or a liability, and "right as
    loaded" settles the doubt.
    """
    accrued = "alph:NetChangeInAccruedCompensationAndOtherAccruedLiabilities"
    earnout = "alph:ChangeInEstimatedAcquisitionEarnoutPayables"
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}

    def report(tag: str, label: str) -> Report:
        return poc_report(
            "10-K",
            date(2026, 2, 1),
            {
                _YEAR: {**flows, _INVENTORY: 30, _PAYABLES: 10, tag: 15},
                (None, _DAY): {name: amounts[3] for name, amounts in _BALANCE.items()},
            },
            sums={_CASH_FLOW: (_NET, f"-{_INVENTORY}", _PAYABLES, tag)},
            on_cash_flow=(tag,),
            labels={tag: label},
        )

    passed_over = report(
        accrued, "Net change in accrued compensation and other accrued liabilities"
    )
    a_value = report(earnout, "Change in fair value of estimated acquisition earnout payables")

    found = problems([passed_over])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.LINE_LEFT_OUT, _DAY)]
    assert found[0].detail == (
        f"leaves out {accrued}, which the cash-flow statement, which prints no heading over "
        "its changes in assets and liabilities, calls a change"
    )
    as_loaded = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.AS_LOADED)
    assert problems([passed_over], [as_loaded]) == ()
    assert problems([a_value]) == ()


def test_a_remainder_named_only_other_is_doubted_in_a_statement_without_a_section(
    poc_report: PocReport, problems: Check
) -> None:
    """CBRE: "Other operating activities, net" under a tag for other operating capital.

    Its statement printed no heading over its changes until 2023, and 207
    million of its working capital added of 553 in 2022 was that line (ADR
    0125). A name that goes on to an asset or a liability is a change in
    one, and "right as loaded" settles the doubt.
    """
    other = "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet"
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}

    def report(label: str) -> Report:
        return poc_report(
            "10-K",
            date(2026, 2, 1),
            {
                _YEAR: {**flows, _INVENTORY: 30, _PAYABLES: 10, other: 25},
                (None, _DAY): {name: amounts[3] for name, amounts in _BALANCE.items()},
            },
            sums={_CASH_FLOW: (_NET, f"-{_INVENTORY}", _PAYABLES, f"-{other}")},
            labels={other: label},
        )

    remainder = report("Other operating activities, net")

    found = problems([remainder])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)]
    assert found[0].amount == 45 * _M
    assert found[0].detail == (
        f"takes {other}, which the cash-flow statement names only as other, on a page that "
        "does not show where its changes in assets and liabilities end: no change in an asset "
        "or a liability by its name"
    )
    as_loaded = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.AS_LOADED)
    assert problems([remainder], [as_loaded]) == ()
    assert problems([report("Other assets and liabilities")]) == ()


def test_a_remainder_named_only_other_is_doubted_wherever_no_page_holds_the_year(
    poc_report: PocReport, problems: Check
) -> None:
    """GE Vernova: "All other operating activities" under a heading that sets nothing in.

    Its statement has a section in the tagged outline, which places the
    line among the changes, and a page that shows no layout. The outline
    alone had nothing to say against the line; a remainder named only
    "other" is doubted wherever no page's layout holds the year (ADR 0126).
    """
    other = "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet"
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _INVENTORY: 30, _PAYABLES: 10, other: 25},
            (None, _DAY): {name: amounts[3] for name, amounts in _BALANCE.items()},
        },
        sums={_CASH_FLOW: (_NET, f"-{_INVENTORY}", _PAYABLES, f"-{other}")},
        under={_CHANGES: (_INVENTORY, _PAYABLES, other)},
        labels={other: "All other operating activities"},
    )

    found = problems([report])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)]
    assert found[0].detail.startswith(f"takes {other}, which the cash-flow statement names only")


def test_lending_a_note_states_beside_one_line_of_working_capital_is_asked_about(
    poc_report: PocReport, problems: Check
) -> None:
    """General Motors: "Wholesale receivables funded by GM Financial" in the note of its one line.

    The author's choice of 2026-12-25 (ADR 0128): lending inside one line
    of working capital is taken out. The line's own tag says nothing of its
    sign inside the line, so the agent reads the note. Alpha's one line
    ties up 40, and its note states lending to dealers of 25 for the year.
    "Right as loaded" settles it, and a figure of several lines holds no
    such part.
    """
    one_line = "us-gaap:IncreaseDecreaseInOperatingCapital"
    lending = "alph:IncreaseDecreaseInWholesaleReceivablesFundedByFinance"
    flows = {tag: amounts[3] for tag, amounts in _FLOWS.items() if tag != _WORKING_CAPITAL}
    balance = {(None, _DAY): {name: amounts[3] for name, amounts in _BALANCE.items()}}

    def report(lines: Mapping[str, int]) -> Report:
        return poc_report(
            "10-K",
            date(2026, 2, 1),
            {_YEAR: {**flows, **lines}, **balance},
            notes={_YEAR: {lending: 25}},
        )

    found = problems([report({one_line: 40})])

    assert _kinds(found) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.OFF_STATEMENT, _DAY)]
    assert found[0].detail == (
        f"rests on {one_line}, one line for every change in working capital, while the report "
        f"states {lending} for the same period outside its cash-flow statement: lending, which "
        "is never working capital and which the one line may hold"
    )
    as_loaded = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.AS_LOADED)
    assert problems([report({one_line: 40})], [as_loaded]) == ()
    several = problems([report({_INVENTORY: 30, _PAYABLES: 10})])
    assert [each for each in several if each.kind is ProblemKind.OFF_STATEMENT] == []


# --- debt beside liabilities held for sale (ADR 0110) -------------------------------------------

_HELD: str = "us-gaap:LiabilitiesOfDisposalGroupIncludingDiscontinuedOperationCurrent"


def test_a_debt_total_beside_large_liabilities_held_for_sale_is_doubted(
    yearly: Yearly, problems: Check
) -> None:
    """Sempra: 35,021 million on the debt lines, and a business held for sale with 8,155 more.

    Alpha's debt is 250, and its balance sheet prints liabilities held for
    sale of 60, about a quarter of it: what they hold only the note says.
    """
    found = problems([yearly(balance={_HELD: 60})])

    assert _kinds(found) == [(Figure.TOTAL_DEBT, ProblemKind.DEBT_HELD_FOR_SALE, _DAY)]
    assert found[0].amount == 250 * _M
    assert found[0].detail == (
        "the balance sheet prints liabilities held for sale of 60000000, which may hold "
        "borrowings that the debt lines do not"
    )
    # Under a fifth of the debt, what is inside would not move the total by a twentieth.
    assert problems([yearly(balance={_HELD: 49})]) == ()
    assert problems([yearly(balance={_HELD: 50})]) != ()


def test_the_agent_settles_debt_held_for_sale_as_loaded_or_by_naming_the_lines(
    yearly: Yearly, problems: Check
) -> None:
    """The line holds no borrowings, or the agent's row reads the debt with those inside it."""
    report = yearly(balance={_HELD: 60})
    looked = AgentRow(Figure.TOTAL_DEBT, RowKind.AS_LOADED, (), _DAY, _DAY)
    named = AgentRow(
        Figure.TOTAL_DEBT,
        RowKind.READ_ALL,
        (Term(_SHORT_DEBT, 1), Term(_LONG_DEBT, 1)),
        _DAY,
        _DAY,
    )

    assert problems([report], [looked]) == ()
    assert problems([report], [named]) == ()
    # "Right as loaded" for another day leaves this one in doubt.
    other = AgentRow(
        Figure.TOTAL_DEBT, RowKind.AS_LOADED, (), date(2024, 12, 31), date(2024, 12, 31)
    )
    assert _kinds(problems([report], [other])) == [
        (Figure.TOTAL_DEBT, ProblemKind.DEBT_HELD_FOR_SALE, _DAY)
    ]


# --- a net interest figure beside a statement that prints interest gross (ADR 0107) ------------

_NET_INTEREST: str = "us-gaap:InterestIncomeExpenseNet"
_READ_NET = AgentRow(Figure.NET_INTEREST_EXPENSE, RowKind.READ_AS, (Term(_NET_INTEREST, 1),))


def test_a_net_interest_figure_from_a_note_beside_gross_interest_is_doubted(
    poc_year: PocYear, problems: Check
) -> None:
    """Rockwell Automation: the statement prints interest expense, a note the net figure."""
    reports = poc_year(2025, _FLOWS, balance=_BALANCE, notes={_NET_INTEREST: (1, 3, 5, 7)})

    found = problems(reports, [_READ_NET])

    assert _kinds(found) == [(Figure.NET_INTEREST_EXPENSE, ProblemKind.NET_BESIDE_GROSS, _DAY)]
    assert found[0].amount == 7 * _M
    assert found[0].detail == (
        f"read from {_NET_INTEREST}, which the income statement does not show, while it "
        "prints interest expense gross, 8000000"
    )
    # Only the figure's absence ends it.
    looked = AgentRow(Figure.NET_INTEREST_EXPENSE, RowKind.AS_LOADED)
    assert _kinds(problems(reports, [_READ_NET, looked])) == _kinds(found)
    none = AgentRow(Figure.NET_INTEREST_EXPENSE, RowKind.NOT_PRINTED)
    assert problems(reports, [none]) == ()


def test_a_net_interest_line_of_the_income_statement_is_the_companys_own(
    poc_year: PocYear, problems: Check
) -> None:
    """A company that prints the net line on its statement has the figure."""
    flows = {**_FLOWS, _NET_INTEREST: (1, 3, 5, 7)}

    assert problems(poc_year(2025, flows, balance=_BALANCE), [_READ_NET]) == ()


def test_each_interest_line_is_held_against_the_statement_of_its_own_report(
    poc_year: PocYear, problems: Check
) -> None:
    """Fiserv: interest expense on the statement to 2022, and only the net line since.

    In 2025 the statement prints the net line and a note the gross one. That
    the statement of 2024 printed interest expense says nothing about 2025.
    """
    later = {tag: amounts for tag, amounts in _FLOWS.items() if tag != _INTEREST}
    reports = [
        *poc_year(2024, _FLOWS, balance=_BALANCE),
        *poc_year(
            2025,
            {**later, _NET_INTEREST: (1, 3, 5, 7)},
            balance=_BALANCE,
            notes={_INTEREST: _FLOWS[_INTEREST]},
        ),
    ]
    looked = AgentRow(Figure.INTEREST_EXPENSE, RowKind.AS_LOADED)

    found = problems(reports, [_READ_NET, looked])

    assert ProblemKind.NET_BESIDE_GROSS not in {problem.kind for problem in found}


def test_a_net_interest_figure_is_not_doubted_where_gross_interest_is_in_a_note_too(
    poc_year: PocYear, problems: Check
) -> None:
    """Neither is the statement's: which of the two is the interest figure is another doubt."""
    flows = {tag: amounts for tag, amounts in _FLOWS.items() if tag != _INTEREST}
    in_notes = {_INTEREST: _FLOWS[_INTEREST], _NET_INTEREST: (1, 3, 5, 7)}
    looked = AgentRow(Figure.INTEREST_EXPENSE, RowKind.AS_LOADED)

    found = problems(poc_year(2025, flows, balance=_BALANCE, notes=in_notes), [_READ_NET, looked])

    assert ProblemKind.NET_BESIDE_GROSS not in {problem.kind for problem in found}


# --- the list -----------------------------------------------------------------------------------


def test_problems_come_each_once_in_a_fixed_order(years: Years, problems: Check) -> None:
    """By figure, then by period: two runs on the same files write the same file."""
    spoil: Spoil = {2024: {_CAPEX: None}, 2025: {_CAPEX: None, _CASH: (100, 100, 100, 400)}}

    found = problems(years([2023, 2024, 2025], spoil))

    assert _kinds(found) == [
        (Figure.CAPITAL_EXPENDITURE, ProblemKind.ABSENT, date(2024, 12, 31)),
        # On one last day, what has no first day comes first.
        (Figure.CAPITAL_EXPENDITURE, ProblemKind.NO_TRAILING, date(2025, 12, 31)),
        (Figure.CAPITAL_EXPENDITURE, ProblemKind.ABSENT, date(2025, 12, 31)),
        (Figure.CASH, ProblemKind.DOES_NOT_ADD_UP, date(2025, 12, 31)),
    ]
    assert len({problem.key for problem in found}) == len(found)


# --- the non-operating line, the last resort of interest (ADR 0076) -----------------


def test_the_check_still_asks_for_an_interest_line_where_the_non_operating_line_is_there(
    poc_year: PocYear, problems: Check
) -> None:
    """A printed interest line comes first: the wider line does not answer the question."""
    flows = {tag: amounts for tag, amounts in _FLOWS.items() if tag != _INTEREST}
    reports = poc_year(2025, {**flows, _NONOPERATING: (-2, -4, -6, -8)}, balance=_BALANCE)

    assert problems(reports) == (
        Problem(
            Figure.INTEREST_EXPENSE,
            ProblemKind.NO_TRAILING,
            None,
            date(2025, 12, 31),
            None,
            "no interest expense for the trailing twelve months",
            True,
        ),
    )
    # The agent's answer that none is printed settles it, as before.
    assert problems(reports, [AgentRow(Figure.INTEREST_EXPENSE, RowKind.NOT_PRINTED)]) == ()


def test_the_non_operating_line_is_read_by_a_gate_so_it_does_not_come_and_go(
    poc_year: PocYear, problems: Check
) -> None:
    """Whether the last resort is there shows in its gate, not as a doubt of its own."""
    reports: list[Report] = []
    for year in (2022, 2023, 2024, 2025):
        flows = dict(_FLOWS)
        if year < 2025:
            flows[_NONOPERATING] = (-2, -4, -6, -8)
        reports.extend(poc_year(year, flows, balance=_BALANCE))

    assert problems(reports) == ()


# The reconciling items of a segment note: where Edwards Lifesciences' older
# reports tag the non-operating income they print (ADR 0111).
_RECONCILING: str = "srt:ConsolidationItemsAxis=us-gaap:MaterialReconcilingItemsMember"


def _non_operating_by_part_in_2022(poc_year: PocYear) -> list[Report]:
    """Four years of Alpha: its non-operating line for the company from 2023, by a part in 2022."""
    reports: list[Report] = []
    for year in (2022, 2023, 2024, 2025):
        if year == 2022:
            by_part = {(_NONOPERATING, _RECONCILING): (-2, -4, -6, -8)}
            reports.extend(poc_year(year, _FLOWS, balance=_BALANCE, parts=by_part))
        else:
            flows = {**_FLOWS, _NONOPERATING: (-2, -4, -6, -8)}
            reports.extend(poc_year(year, flows, balance=_BALANCE))
    return reports


def test_a_year_a_report_states_the_non_operating_line_for_only_by_a_part_is_asked_about(
    poc_year: PocYear, problems: Check
) -> None:
    """Edwards Lifesciences: 19.1 million of 2020 in the segment note, and nothing loaded."""
    found = problems(_non_operating_by_part_in_2022(poc_year))

    assert found == (
        Problem(
            Figure.NONOPERATING_INCOME,
            ProblemKind.COMES_AND_GOES,
            date(2022, 1, 1),
            date(2022, 12, 31),
            None,
            f"no amount in this year, though a report states {_NONOPERATING} for it, only for "
            "parts of the company",
            True,
        ),
    )


def test_the_agent_settles_the_year_stated_by_a_part_with_an_amount_or_an_answer(
    poc_year: PocYear, problems: Check
) -> None:
    """The part is the company's line and is read, or the company prints no line of its own."""
    reports = _non_operating_by_part_in_2022(poc_year)
    year = (date(2022, 1, 1), date(2022, 12, 31))
    read = AgentRow(
        Figure.NONOPERATING_INCOME,
        RowKind.READ_AS,
        (Term(_NONOPERATING, 1, _RECONCILING),),
        *year,
    )

    assert problems(reports, [read]) == ()
    for kind in (RowKind.NOT_PRINTED, RowKind.AS_LOADED):
        assert problems(reports, [AgentRow(Figure.NONOPERATING_INCOME, kind, (), *year)]) == ()


def test_a_non_operating_line_stated_by_a_part_in_every_year_is_not_asked_about(
    poc_year: PocYear, problems: Check
) -> None:
    """With no year that has the line for the company, there is nothing to hold the hole against."""
    reports: list[Report] = []
    for year in (2023, 2024, 2025):
        by_part = {(_NONOPERATING, _RECONCILING): (-2, -4, -6, -8)}
        reports.extend(poc_year(year, _FLOWS, balance=_BALANCE, parts=by_part))

    assert problems(reports) == ()
