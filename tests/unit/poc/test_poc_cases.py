"""Tests for ``pyvalue.poc.cases``: cases, what a row did to them, and the gates.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

from pyvalue.poc.cases import GateState, cases, difference, scorecard
from pyvalue.poc.checks import Problem, ProblemKind, check
from pyvalue.poc.companies import Company
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_ALPHA = Company("Alpha", "0000001001")

_REVENUE: str = "us-gaap:Revenues"
_GROSS: str = "us-gaap:GrossProfit"
_CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_NET: str = "us-gaap:ProfitLoss"
_OPERATING: str = "us-gaap:OperatingIncomeLoss"
_INTEREST: str = "us-gaap:InterestExpense"
_NONOPERATING: str = "us-gaap:NonoperatingIncomeExpense"
_DEPRECIATION: str = "us-gaap:Depreciation"
_AMORTIZATION: str = "us-gaap:AmortizationOfIntangibleAssets"
_CASH: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"

# Alpha's operating profit of a year to date by quarter, and the one net line
# it prints below it: a net expense of 4 for the year.
_PROFIT: tuple[int, int, int, int] = (20, 40, 60, 80)
_BELOW: tuple[int, int, int, int] = (-1, -2, -3, -4)

# The agent's answer that Alpha prints no interest line.
_NO_INTEREST_LINE: AgentRow = AgentRow(Figure.INTEREST_EXPENSE, RowKind.NOT_PRINTED)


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


# --- the debt-service gate and its last resort (ADR 0076) ----------------------


def test_debt_service_is_worked_out_on_the_non_operating_line_once_the_agent_has_answered(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Apple from fiscal 2024: no interest line, and "Other income/(expense), net"."""
    filings = poc_filings(poc_year(2025, {_OPERATING: _PROFIT, _NONOPERATING: _BELOW}))

    # A printed line comes first: until the agent has looked, the question is open.
    loaded = load(filings, poc_mapping)
    open_question = {
        state.gate.key: state for state in scorecard(loaded, check(filings, loaded, poc_mapping))
    }["debt_service"]
    assert not open_question.ready
    assert open_question.why == (
        "interest_expense is no_trailing_twelve_months for the period to 2025-12-31"
    )

    # The agent answers that none is printed, and the last resort serves.
    rows = [_NO_INTEREST_LINE]
    loaded = load(filings, poc_mapping, rows)
    answered = {
        state.gate.key: state
        for state in scorecard(loaded, check(filings, loaded, poc_mapping, rows))
    }["debt_service"]
    assert answered.ready
    assert answered.why == ""


def test_debt_service_cannot_be_worked_out_without_any_of_its_three_readings(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """No interest line and no non-operating line: there is nothing to fall back on."""
    filings = poc_filings(poc_year(2025, {_OPERATING: _PROFIT}))
    rows = [_NO_INTEREST_LINE]
    loaded = load(filings, poc_mapping, rows)

    states = {
        state.gate.key: state
        for state in scorecard(loaded, check(filings, loaded, poc_mapping, rows))
    }

    assert not states["debt_service"].ready
    assert states["debt_service"].why == "no interest expense for the newest period"


def test_a_doubt_about_the_last_resort_counts_only_where_the_gate_reads_it(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """At a company that prints interest expense the gate does not read the wider line."""
    doubt = _problem(Figure.NONOPERATING_INCOME, ProblemKind.OFF_STATEMENT, 2025)

    without = poc_filings(poc_year(2025, {_OPERATING: _PROFIT, _NONOPERATING: _BELOW}))
    falls_back = {
        state.gate.key: state for state in scorecard(load(without, poc_mapping), [doubt])
    }["debt_service"]
    assert not falls_back.ready
    assert falls_back.why == "nonoperating_income is off_statement for the period to 2025-12-31"

    printed = poc_filings(
        poc_year(2025, {_OPERATING: _PROFIT, _INTEREST: (2, 4, 6, 8), _NONOPERATING: _BELOW})
    )
    assert {state.gate.key: state for state in scorecard(load(printed, poc_mapping), [doubt])}[
        "debt_service"
    ].ready


def test_a_doubt_about_the_printed_interest_line_holds_the_gate_whatever_else_is_there(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The last resort does not stand in for a printed line that is in doubt."""
    filings = poc_filings(
        poc_year(2025, {_OPERATING: _PROFIT, _INTEREST: (2, 4, 6, 8), _NONOPERATING: _BELOW})
    )
    doubt = _problem(Figure.INTEREST_EXPENSE, ProblemKind.OFF_STATEMENT, 2025)

    state = {state.gate.key: state for state in scorecard(load(filings, poc_mapping), [doubt])}[
        "debt_service"
    ]

    assert not state.ready
    assert state.why == "interest_expense is off_statement for the period to 2025-12-31"


# --- debt answered not printed (ADR 0079) ----------------------------------------


# --- a doubt holds a gate only for a period the gate reads (ADR 0117) ---------------------------

_TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
_PRETAX: str = "us-gaap:PretaxIncome"
_SHORT_DEBT: str = "us-gaap:DebtCurrent"
_LONG_DEBT: str = "us-gaap:LongTermDebtNoncurrent"
_EQUITY: str = "us-gaap:StockholdersEquity"


def _seven_years(
    poc_year: PocYear,
    poc_filings: PocFilings,
    mapping: PlainMapping,
    doubt: Problem,
    *,
    since: int = 2019,
) -> dict[str, str]:
    """A young company with one doubt: why each gate is open, nothing where it is not.

    Alpha has closed 2019 to 2025, or the years from ``since``. Its leverage
    reads the newest balance sheet, its return on added capital the six
    years from 2020, and its price gate eight years of owner earnings.
    """
    flows = {
        _OPERATING: _PROFIT,
        _PRETAX: (18, 36, 54, 72),
        _TAX: (4, 8, 12, 16),
        _DEPRECIATION: (3, 6, 9, 12),
        _AMORTIZATION: (1, 2, 3, 4),
        _CASH_FLOW: (15, 30, 45, 60),
        "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment": (5, 10, 15, 20),
        "us-gaap:IncreaseDecreaseInOperatingCapital": (2, 4, 6, 8),
    }
    balance = {
        _CASH: (50,) * 4,
        _SHORT_DEBT: (10,) * 4,
        _LONG_DEBT: (90,) * 4,
        _EQUITY: (400,) * 4,
    }
    filings = poc_filings(
        [report for year in range(since, 2026) for report in poc_year(year, flows, balance=balance)]
    )
    states = scorecard(load(filings, mapping), [doubt])
    return {state.gate.key: state.why for state in states}


def _debt_on(year: int) -> Problem:
    """A doubt about the debt total on the last day of a year."""
    kind = ProblemKind.INTEREST_WITHOUT_DEBT
    return Problem(Figure.TOTAL_DEBT, kind, None, date(year, 12, 31), None, "", True)


def test_a_doubt_about_a_day_a_gate_does_not_read_does_not_hold_it(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """AppLovin: no report prints its debt at the end of 2019, its oldest year.

    The doubt held its leverage, which is made from the newest balance
    sheet, and its return on added capital, which reads the years from 2020.
    """
    why = _seven_years(poc_year, poc_filings, poc_mapping, _debt_on(2019))

    assert why["leverage"] == ""
    assert why["return_on_added_capital"] == ""
    # The gates that would read 2019 need more years than the company has.
    assert why["return_on_capital_years"] == "7 closed fiscal years where 10 are read"


def test_a_doubt_about_a_day_a_gate_reads_holds_it(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A year-end inside the six years holds the six-year gate; the newest day holds both."""
    in_the_six = _seven_years(poc_year, poc_filings, poc_mapping, _debt_on(2020))
    newest = _seven_years(poc_year, poc_filings, poc_mapping, _debt_on(2025))
    said = "total_debt is interest_without_debt for the period to"

    assert in_the_six["leverage"] == ""
    assert in_the_six["return_on_added_capital"] == f"{said} 2020-12-31"
    assert newest["leverage"] == f"{said} 2025-12-31"
    assert newest["return_on_added_capital"] == f"{said} 2025-12-31"


def test_a_doubt_about_a_flow_holds_the_newest_period_from_the_year_its_twelve_months_begin_in(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Operating profit of 2019 is not what the newest twelve months are made from; 2025 is."""
    kind = ProblemKind.FAR_OFF
    old = _seven_years(
        poc_year, poc_filings, poc_mapping, _problem(Figure.OPERATING_INCOME, kind, 2019)
    )
    new = _seven_years(
        poc_year, poc_filings, poc_mapping, _problem(Figure.OPERATING_INCOME, kind, 2025)
    )

    assert old["leverage"] == ""
    assert old["return_on_added_capital"] == ""
    assert new["leverage"] == "operating_income is far_off for the period to 2025-12-31"
    # The seven-year gate reads 2019 too.
    assert old["operating_margin_floor"].startswith("operating_income is far_off")


def test_the_price_gate_reads_debt_and_cash_on_the_newest_day_alone(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Vertiv: no report prints its debt at the end of 2018, the first of the price gate's years.

    An enterprise value is made from the debt and the cash of today. The
    eight years are those of the owner earnings beside it.
    """
    oldest = _seven_years(poc_year, poc_filings, poc_mapping, _debt_on(2018), since=2018)
    newest = _seven_years(poc_year, poc_filings, poc_mapping, _debt_on(2025), since=2018)

    assert oldest["reasonable_price"] == ""
    assert newest["reasonable_price"] == (
        "total_debt is interest_without_debt for the period to 2025-12-31"
    )


def _no_interest_line(
    poc_year: PocYear, poc_filings: PocFilings, mapping: PlainMapping, debt: int
) -> str:
    """Why debt service is open at a company with a debt and no interest line of any kind."""
    filings = poc_filings(
        poc_year(
            2025,
            {_OPERATING: _PROFIT, _DEPRECIATION: (3, 6, 9, 12), _AMORTIZATION: (1, 2, 3, 4)},
            balance={_CASH: (50,) * 4, _LONG_DEBT: (debt,) * 4},
        )
    )
    rows = [_NO_INTEREST_LINE]
    loaded = load(filings, mapping, rows)
    states = scorecard(loaded, check(filings, loaded, mapping, rows), rows)
    return {state.gate.key: state.why for state in states}["debt_service"]


def test_debt_service_is_worked_out_without_interest_where_leverage_is_low(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Airbnb: notes without a coupon, more cash than debt, and no interest line.

    Gate 9 passes a company whose gate 8 is at most one and a half without
    reading its interest. Alpha earns 80 and 16 of depreciation: with debt
    of 194 and cash of 50 its leverage is exactly one and a half, and with
    195 it is above.
    """
    assert _no_interest_line(poc_year, poc_filings, poc_mapping, 40) == ""
    assert _no_interest_line(poc_year, poc_filings, poc_mapping, 194) == ""
    assert _no_interest_line(poc_year, poc_filings, poc_mapping, 195) == (
        "no interest expense for the newest period"
    )


def _without_debt(poc_year: PocYear, poc_filings: PocFilings) -> CompanyFilings:
    """Alpha with an operating profit, depreciation and amortisation, cash and no debt line."""
    return poc_filings(
        poc_year(
            2025,
            {_OPERATING: _PROFIT, _DEPRECIATION: (3, 6, 9, 12), _AMORTIZATION: (1, 2, 3, 4)},
            balance={_CASH: (50, 55, 60, 65)},
        )
    )


def _leverage(filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow]) -> str:
    """The leverage gate's reason it cannot be worked out, or nothing where it can."""
    loaded = load(filings, mapping, rows)
    states = scorecard(loaded, check(filings, loaded, mapping, rows), rows)
    state = {state.gate.key: state for state in states}["leverage"]
    assert state.ready == (state.why == "")
    return state.why


def test_debt_the_agent_answered_is_not_printed_is_zero_for_the_gates(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Williams-Sonoma, Incyte, F5: no borrowings, so no debt line, and gates left open."""
    filings = _without_debt(poc_year, poc_filings)

    # Until the agent has looked, an absent debt may be a line the load did not find.
    assert _leverage(filings, poc_mapping, []) == "no debt for the newest period"
    # Its answer that none is printed makes the debt zero.
    answered = [AgentRow(Figure.TOTAL_DEBT, RowKind.NOT_PRINTED)]
    assert _leverage(filings, poc_mapping, answered) == ""
    # The load is unchanged: the figure still has no amount.
    assert Figure.TOTAL_DEBT not in load(filings, poc_mapping, answered).rows


def test_debt_is_zero_only_for_the_periods_the_answer_holds_for(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Williams-Sonoma's answer holds to January 2017; the newest balance sheet is not in it."""
    filings = _without_debt(poc_year, poc_filings)
    earlier = [AgentRow(Figure.TOTAL_DEBT, RowKind.NOT_PRINTED, (), None, date(2024, 12, 31))]

    assert _leverage(filings, poc_mapping, earlier) == "no debt for the newest period"


def test_another_input_answered_not_printed_stays_absent(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Gross profit answered not printed is not zero: its gates read operating profit instead.

    This company has no operating profit either, so the gate stays open, and
    its reason names what it read (ADR 0083).
    """
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 200, 300, 400)}))
    rows = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)]
    loaded = load(filings, poc_mapping, rows)

    states = {
        state.gate.key: state
        for state in scorecard(loaded, check(filings, loaded, poc_mapping, rows), rows)
    }

    assert not states["gross_margin"].ready
    assert states["gross_margin"].why == (
        "no operating profit in place of gross profit for the newest period"
    )
    assert Figure.GROSS_PROFIT not in loaded.rows


# --- interest where debt is answered not printed (ADR 0080) ----------------------


def _debt_service(filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow]) -> str:
    """The debt-service gate's reason it cannot be worked out, or nothing where it can."""
    loaded = load(filings, mapping, rows)
    states = scorecard(loaded, check(filings, loaded, mapping, rows), rows)
    state = {state.gate.key: state for state in states}["debt_service"]
    assert state.ready == (state.why == "")
    return state.why


def test_interest_is_zero_where_the_agent_answered_no_debt_is_printed(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """F5: no debt, no interest line, and a non-operating line the mapping does not read."""
    filings = poc_filings(poc_year(2025, {_OPERATING: _PROFIT}))
    no_interest_line = [_NO_INTEREST_LINE]

    # Not printed, with nothing to fall back on: the gate stays open, as before.
    assert _debt_service(filings, poc_mapping, no_interest_line) == (
        "no interest expense for the newest period"
    )
    # With no debt printed either, the company pays no interest.
    no_debt = [*no_interest_line, AgentRow(Figure.TOTAL_DEBT, RowKind.NOT_PRINTED)]
    assert _debt_service(filings, poc_mapping, no_debt) == ""


def test_a_company_without_debt_that_prints_an_interest_line_is_read_as_printed(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The rule fills in only where nothing serves: the printed interest stays the interest."""
    filings = poc_filings(poc_year(2025, {_OPERATING: _PROFIT, _INTEREST: (2, 4, 6, 8)}))
    rows = [AgentRow(Figure.TOTAL_DEBT, RowKind.NOT_PRINTED)]
    loaded = load(filings, poc_mapping, rows)

    assert _debt_service(filings, poc_mapping, rows) == ""
    interest = loaded.trailing(Figure.INTEREST_EXPENSE)
    assert interest is not None
    assert interest.value == 8_000_000


# --- interest where the debt total is zero (ADR 0094) ----------------------------


def test_interest_is_zero_where_the_debt_total_is_zero(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Lululemon: a credit line nothing is drawn on, printed as zero, and no interest line."""
    no_interest_line = [_NO_INTEREST_LINE]
    undrawn = poc_filings(poc_year(2025, {_OPERATING: _PROFIT}, balance={_SHORT_DEBT: (0,) * 4}))
    borrowed = poc_filings(poc_year(2025, {_OPERATING: _PROFIT}, balance={_SHORT_DEBT: (5,) * 4}))

    assert _debt_service(undrawn, poc_mapping, no_interest_line) == ""
    # A company that borrows and prints no interest line is not read as paying none.
    assert _debt_service(borrowed, poc_mapping, no_interest_line) == (
        "no interest expense for the newest period"
    )


def test_a_debt_of_zero_does_not_answer_an_open_question_about_interest(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Until the agent has looked, an absent interest line may be one the load did not find."""
    undrawn = poc_filings(poc_year(2025, {_OPERATING: _PROFIT}, balance={_SHORT_DEBT: (0,) * 4}))

    assert _debt_service(undrawn, poc_mapping, []) == (
        "interest_expense is no_trailing_twelve_months for the period to 2025-12-31"
    )


# --- the newest period read from the newest fiscal year (ADR 0092) ---------------

_NEWEST: date = date(2026, 3, 31)


def _a_quarter_on(
    poc_year: PocYear,
    poc_report: PocReport,
    poc_filings: PocFilings,
    year: dict[str, tuple[int, int, int, int]],
    quarter: dict[str, int],
) -> CompanyFilings:
    """Alpha's year 2025 and the first quarter of 2026, each with the lines it prints."""
    return poc_filings(
        [
            *poc_year(2025, year),
            poc_report("10-Q", date(2026, 4, 1), {(date(2026, 1, 1), _NEWEST): quarter}),
        ]
    )


def _states(
    filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow]
) -> dict[str, GateState]:
    """Every gate of a company, loaded and checked with some rows of the agent."""
    loaded = load(filings, mapping, rows)
    return {
        state.gate.key: state
        for state in scorecard(loaded, check(filings, loaded, mapping, rows), rows)
    }


def test_a_gate_reads_the_newest_fiscal_year_where_the_agent_says_quarters_are_missing(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """EMCOR prints interest expense in its yearly report and one net line in each quarter."""
    filings = _a_quarter_on(
        poc_year,
        poc_report,
        poc_filings,
        {_OPERATING: _PROFIT, _INTEREST: (2, 4, 6, 8)},
        {_OPERATING: 25},
    )

    # The question comes first: the twelve months may only want another tag.
    asked = _states(filings, poc_mapping, [])["debt_service"]
    assert not asked.ready
    assert asked.why == "interest_expense is no_trailing_twelve_months for the period to 2026-03-31"
    assert asked.from_fiscal_year == ()

    # The agent looked: no report gives the quarter. The gate reads the year 2025.
    missing = [AgentRow(Figure.INTEREST_EXPENSE, RowKind.QUARTERS_MISSING, (), _NEWEST, _NEWEST)]
    answered = _states(filings, poc_mapping, missing)["debt_service"]
    assert answered.ready
    assert answered.from_fiscal_year == ("interest expense",)
    # Operating profit makes its twelve months, and is not read from the year.
    assert load(filings, poc_mapping, missing).trailing(Figure.OPERATING_INCOME) is not None


def test_not_printed_for_the_newest_period_reads_the_newest_fiscal_year_too(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Ares: the line was last printed in the yearly report, and in no report since."""
    filings = _a_quarter_on(
        poc_year,
        poc_report,
        poc_filings,
        {_OPERATING: _PROFIT, _INTEREST: (2, 4, 6, 8)},
        {_OPERATING: 25},
    )
    since_2026 = [AgentRow(Figure.INTEREST_EXPENSE, RowKind.NOT_PRINTED, (), date(2026, 1, 1))]

    state = _states(filings, poc_mapping, since_2026)["debt_service"]

    assert state.ready
    assert state.from_fiscal_year == ("interest expense",)


def test_a_gate_whose_twelve_months_are_formed_reads_nothing_from_the_fiscal_year(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The year is the reading of last resort for a period, never the first."""
    filings = _a_quarter_on(
        poc_year,
        poc_report,
        poc_filings,
        {_OPERATING: _PROFIT, _INTEREST: (2, 4, 6, 8)},
        {_OPERATING: 25, _INTEREST: 3},
    )

    state = _states(filings, poc_mapping, [])["debt_service"]

    assert state.ready
    assert state.from_fiscal_year == ()


def test_quarters_missing_opens_no_gate_where_the_fiscal_year_has_nothing_either(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Neurocrine's yearly report prints no interest line: there is no year to read."""
    filings = _a_quarter_on(
        poc_year, poc_report, poc_filings, {_OPERATING: _PROFIT}, {_OPERATING: 25, _INTEREST: 3}
    )
    missing = [AgentRow(Figure.INTEREST_EXPENSE, RowKind.QUARTERS_MISSING, (), _NEWEST, _NEWEST)]

    state = _states(filings, poc_mapping, missing)["debt_service"]

    assert not state.ready
    assert state.why == "no interest expense for the newest period"


def test_the_last_resort_is_read_after_the_fiscal_year_of_the_printed_line(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A wider line of the newest quarters does not come before last year's interest line."""
    filings = _a_quarter_on(
        poc_year,
        poc_report,
        poc_filings,
        {_OPERATING: _PROFIT, _INTEREST: (2, 4, 6, 8), _NONOPERATING: _BELOW},
        {_OPERATING: 25, _NONOPERATING: -1},
    )
    missing = [AgentRow(Figure.INTEREST_EXPENSE, RowKind.QUARTERS_MISSING, (), _NEWEST, _NEWEST)]
    # A doubt about the wider line holds a gate only where the gate reads it.
    doubt = Problem(
        Figure.NONOPERATING_INCOME, ProblemKind.OFF_STATEMENT, None, _NEWEST, None, "", True
    )
    loaded = load(filings, poc_mapping, missing)

    state = {state.gate.key: state for state in scorecard(loaded, [doubt], missing)}["debt_service"]

    assert state.ready
    assert state.from_fiscal_year == ("interest expense",)


# --- operating profit in place of a gross profit not printed (ADR 0083) ----------

# The two gates that read gross profit, and nothing else of this section.
_GROSS_MARGIN_GATES: tuple[str, str] = ("gross_margin", "gross_margin_steadiness")


def _fee_business(poc_year: PocYear, poc_filings: PocFilings) -> CompanyFilings:
    """Alpha as a payment network: ten years of revenue and operating profit, no cost of sales."""
    return poc_filings(
        [
            report
            for year in range(2016, 2026)
            for report in poc_year(
                year, {_REVENUE: (100, 200, 300, 400), _OPERATING: (60, 120, 180, 240)}
            )
        ]
    )


def _gross_margin_gates(
    filings: CompanyFilings,
    mapping: PlainMapping,
    rows: Sequence[AgentRow],
    problems: Sequence[Problem] = (),
) -> dict[str, str]:
    """Each gross-margin gate's reason it cannot be worked out, or nothing where it can.

    ``problems`` are added to what the check finds.
    """
    loaded = load(filings, mapping, rows)
    found = [*check(filings, loaded, mapping, rows), *problems]
    states = {state.gate.key: state for state in scorecard(loaded, found, rows)}
    for key in _GROSS_MARGIN_GATES:
        assert states[key].ready == (states[key].why == "")
    return {key: states[key].why for key in _GROSS_MARGIN_GATES}


def test_a_company_that_sells_nothing_at_a_cost_is_read_by_its_operating_margin(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Visa, CME, Marsh: no cost of sales, so no gross profit, and both gates left open."""
    filings = _fee_business(poc_year, poc_filings)

    # Until the agent has looked, an absent gross profit may be a cost the load did not read.
    assert _gross_margin_gates(filings, poc_mapping, []) == {
        "gross_margin": "no gross profit for the newest period",
        "gross_margin_steadiness": "no gross profit for the fiscal year to 2016-12-31",
    }
    # Its answer that none is printed lets both gates read operating profit.
    answered = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)]
    assert _gross_margin_gates(filings, poc_mapping, answered) == {
        "gross_margin": "",
        "gross_margin_steadiness": "",
    }
    # The load is unchanged: gross profit still has no amount.
    assert Figure.GROSS_PROFIT not in load(filings, poc_mapping, answered).rows


def test_an_answer_for_some_years_only_keeps_the_steadiness_gate_on_gross_profit(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A spread is never taken over two measures: the answer has to hold for all ten years."""
    filings = _fee_business(poc_year, poc_filings)
    since_2021 = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED, (), date(2021, 1, 1))]

    assert _gross_margin_gates(filings, poc_mapping, since_2021) == {
        # Gate 3 reads the newest period alone, which the answer holds for.
        "gross_margin": "",
        "gross_margin_steadiness": "no gross profit for the fiscal year to 2016-12-31",
    }


def test_a_doubted_operating_profit_keeps_the_gross_margin_gates_open(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """What serves in place of gross profit is read in every way, its doubts included."""
    filings = _fee_business(poc_year, poc_filings)
    answered = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)]
    doubt = _problem(Figure.OPERATING_INCOME, ProblemKind.OFF_STATEMENT, 2025)

    assert _gross_margin_gates(filings, poc_mapping, answered, [doubt]) == {
        "gross_margin": "operating_income is off_statement for the period to 2025-12-31",
        "gross_margin_steadiness": "operating_income is off_statement for the period to 2025-12-31",
    }


# --- working capital added from the cash-flow statement (ADR 0085) --------------

_WORKING_CAPITAL: str = "us-gaap:IncreaseDecreaseInOperatingCapital"
_OWNER_EARNINGS_GATES: tuple[str, str] = ("reasonable_price", "owner_earnings_growth")

# Everything else gates 12 and 14 read, by year to date, and on the balance
# sheet cash and debt alone: no current assets, no current liabilities.
_OWNER_EARNINGS_FLOWS: dict[str, tuple[int, int, int, int]] = {
    _REVENUE: (100, 200, 300, 400),
    _OPERATING: _PROFIT,
    "us-gaap:PretaxIncome": (18, 36, 54, 72),
    "us-gaap:IncomeTaxExpenseBenefit": (4, 8, 12, 16),
    _CASH_FLOW: (15, 30, 45, 60),
    _DEPRECIATION: (3, 6, 9, 12),
    _AMORTIZATION: (1, 2, 3, 4),
    "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment": (5, 10, 15, 20),
}
_WITHOUT_SPLIT: dict[str, tuple[int, int, int, int]] = {
    _CASH: (50, 55, 60, 65),
    "us-gaap:DebtCurrent": (10,) * 4,
    "us-gaap:LongTermDebtNoncurrent": (90,) * 4,
}


def _owner_earnings_gates(
    poc_year: PocYear, poc_filings: PocFilings, mapping: PlainMapping, working_capital: bool
) -> dict[str, str]:
    """Gates 12 and 14 of ten years of Alpha without a split, with or without the change."""
    flows = dict(_OWNER_EARNINGS_FLOWS)
    if working_capital:
        flows[_WORKING_CAPITAL] = (2, 4, 6, 8)
    filings = poc_filings(
        [
            report
            for year in range(2016, 2026)
            for report in poc_year(year, flows, balance=_WITHOUT_SPLIT)
        ]
    )
    loaded = load(filings, mapping, [])
    states = {
        state.gate.key: state for state in scorecard(loaded, check(filings, loaded, mapping, []))
    }
    return {key: states[key].why for key in _OWNER_EARNINGS_GATES}


def test_a_company_without_current_assets_has_its_owner_earnings_gates(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Blackstone, Lennar: no split on the balance sheet, a cash-flow statement as any other.

    Gates 12 and 14 read the change the cash-flow statement prints, and never
    ask for a current item; without that change they ask for it.
    """
    assert _owner_earnings_gates(poc_year, poc_filings, poc_mapping, working_capital=True) == {
        "reasonable_price": "",
        "owner_earnings_growth": "",
    }
    assert _owner_earnings_gates(poc_year, poc_filings, poc_mapping, working_capital=False) == {
        "reasonable_price": "no working capital added for the fiscal year to 2018-12-31",
        "owner_earnings_growth": "no working capital added for the fiscal year to 2016-12-31",
    }
