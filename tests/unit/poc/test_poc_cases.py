"""Tests for ``pyvalue.poc.cases``: cases, what a row did to them, and the gates.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

from pyvalue.poc.cases import cases, difference, scorecard
from pyvalue.poc.checks import Problem, ProblemKind, check
from pyvalue.poc.filings import Company, CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping
from pyvalue.statements.figures import Figure

type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_ALPHA = Company("Alpha", "0000001001")

_REVENUE: str = "us-gaap:Revenues"
_GROSS: str = "us-gaap:GrossProfit"
_CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_NET: str = "us-gaap:ProfitLoss"


def _problem(
    figure: Figure,
    kind: ProblemKind,
    year: int,
    *,
    asked: bool = True,
    amount: int | None = None,
) -> Problem:
    """Make a problem about a calendar year."""
    return Problem(figure, kind, date(year, 1, 1), date(year, 12, 31), amount, "", asked)


def test_the_problems_of_one_figure_are_one_case() -> None:
    """One wrong line shows in every year: the agent sees them together."""
    found = [
        _problem(Figure.CAPITAL_EXPENDITURE, ProblemKind.ABSENT, 2024),
        _problem(Figure.CAPITAL_EXPENDITURE, ProblemKind.ABSENT, 2025),
        _problem(Figure.CASH, ProblemKind.IMPOSSIBLE, 2025),
    ]

    capex, cash = cases(_ALPHA, found)

    assert (capex.figure, len(capex.problems)) == (Figure.CAPITAL_EXPENDITURE, 2)
    assert (cash.figure, len(cash.problems)) == (Figure.CASH, 1)
    assert capex.key == "0000001001-capital_expenditure"
    assert capex.company is _ALPHA


def test_a_problem_in_an_older_quarter_is_shown_with_its_case_and_makes_none_alone() -> None:
    """The agent is asked about what the screen reads (ADR 0068)."""
    found = [
        _problem(Figure.CAPITAL_EXPENDITURE, ProblemKind.ABSENT, 2025),
        _problem(Figure.CAPITAL_EXPENDITURE, ProblemKind.IMPOSSIBLE, 2019, asked=False),
        _problem(Figure.INTEREST_EXPENSE, ProblemKind.IMPOSSIBLE, 2019, asked=False),
    ]

    (case,) = cases(_ALPHA, found)

    assert case.figure is Figure.CAPITAL_EXPENDITURE
    assert [problem.kind for problem in case.problems] == [ProblemKind.ABSENT]
    assert [problem.kind for problem in case.others] == [ProblemKind.IMPOSSIBLE]


def test_two_checks_are_compared_by_what_each_problem_is_about() -> None:
    """A problem whose amount changed is still there; one about another period is new."""
    before = [
        _problem(Figure.CAPITAL_EXPENDITURE, ProblemKind.ABSENT, 2024),
        _problem(Figure.GROSS_PROFIT, ProblemKind.DOES_NOT_ADD_UP, 2025, amount=170),
    ]
    after = [
        _problem(Figure.GROSS_PROFIT, ProblemKind.DOES_NOT_ADD_UP, 2025, amount=165),
        _problem(Figure.CASH, ProblemKind.IMPOSSIBLE, 2025),
    ]

    changed = difference(before, after)

    assert [problem.figure for problem in changed.gone] == [Figure.CAPITAL_EXPENDITURE]
    assert [problem.figure for problem in changed.new] == [Figure.CASH]
    assert [(problem.figure, problem.amount) for problem in changed.stay] == [
        (Figure.GROSS_PROFIT, 165)
    ]


def test_a_gate_can_be_worked_out_when_every_input_is_there_and_undoubted(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Alpha prints revenue, gross profit, cash flow and net income for one year."""
    filings = poc_filings(
        poc_year(
            2025,
            {
                _REVENUE: (100, 200, 300, 400),
                _GROSS: (40, 80, 120, 160),
                _CASH_FLOW: (15, 30, 45, 60),
                _NET: (14, 28, 42, 56),
            },
        )
    )
    loaded = load(filings, poc_mapping)

    states = {
        state.gate.key: state for state in scorecard(loaded, check(filings, loaded, poc_mapping))
    }

    # The trailing gates need only the newest twelve months.
    assert states["gross_margin"].ready
    assert states["cash_conversion"].ready
    # A gate that reads ten years says how many there are.
    assert not states["gross_margin_steadiness"].ready
    assert states["gross_margin_steadiness"].why == "1 closed fiscal years where 10 are read"
    # A gate whose input is absent says which.
    assert states["leverage"].why == "no debt for the newest period"
    # The share count is not checked, so its gate is not listed.
    assert "share_count_growth" not in states


def test_a_gate_whose_input_is_doubted_cannot_be_worked_out(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """An amount that is there and has a problem is not one to work a gate out on."""
    filings = poc_filings(
        poc_year(2025, {_REVENUE: (100, 200, 300, 400), _GROSS: (40, 80, 120, 160)})
    )
    loaded = load(filings, poc_mapping)
    doubt = _problem(Figure.GROSS_PROFIT, ProblemKind.OFF_STATEMENT, 2025)

    states = {state.gate.key: state for state in scorecard(loaded, [doubt])}

    assert not states["gross_margin"].ready
    assert (
        states["gross_margin"].why == "gross_profit is off_statement for the period to 2025-12-31"
    )
    # A problem that is not asked, in an older quarter, is not held against a gate.
    old = _problem(Figure.GROSS_PROFIT, ProblemKind.IMPOSSIBLE, 2025, asked=False)
    assert {state.gate.key: state for state in scorecard(loaded, [old])}["gross_margin"].ready
