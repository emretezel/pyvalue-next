"""Figures that were there, plausible and wrong, and that no check raised (2026-12-23).

After every gate of the US companies that are not young could be worked out,
the three samples read against the pages still held figures that were wrong
with nothing asking about them. Each test here is one of them, with the
company it was found at and its amounts made small:

- **Insulet, working capital added of 2022.** Its cash-flow statement gives
  the change in receivables and in accrued liabilities each for related and
  for other parties only. With two such lines in one sum the check of
  ADR 0073 could not work the sum out, and said nothing: 88.3 million was
  loaded where the statement gives 2.5 (ADR 0104).
- **Duke Energy, cost of revenue to 2020.** One tag holds its fuel for the
  company and its cost of natural gas for a part. The amount for the
  company was read, and is one part of the line (ADR 0104).
- **WEC Energy and twenty other utilities, gross profit.** A utility's fuel
  and purchased power, under whatever name, beside its operation and
  maintenance: read by a gross margin of 54% to 85% at some and by the
  operating margin at others (ADR 0105).
- **Bloom Energy and Evergy, debt at the end of 2016.** Answered "not
  printed", which the screen reads as no debt, in a year each paid interest
  (ADR 0106).
- **Rockwell Automation and Duke Energy, net interest expense.** A net figure
  from a note or built from one, where the income statement prints interest
  expense gross (ADR 0107).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

import pytest

from pyvalue.poc.accept import try_rows
from pyvalue.poc.cases import Case, cases, scorecard
from pyvalue.poc.checks import Problem, ProblemKind, check
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Loaded, load
from pyvalue.poc.mapping import PlainMapping, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pipeline import checked
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000
_DAY: date = date(2025, 12, 31)
_YEAR: tuple[date, date] = (date(2025, 1, 1), _DAY)

_REVENUE: str = "us-gaap:Revenues"
_COST: str = "us-gaap:CostOfRevenue"
_GROSS: str = "us-gaap:GrossProfit"
_OPERATING: str = "us-gaap:OperatingIncomeLoss"
_INTEREST: str = "us-gaap:InterestExpense"
_NET: str = "us-gaap:ProfitLoss"
_CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_DEPRECIATION: str = "us-gaap:Depreciation"
_WORKING_CAPITAL: str = "us-gaap:IncreaseDecreaseInOperatingCapital"
_SHORT_DEBT: str = "us-gaap:DebtCurrent"
_LONG_DEBT: str = "us-gaap:LongTermDebtNoncurrent"

# Alpha's healthy year, as each of its statements prints it: every input the
# screen reads, in figures that agree.
_FLOWS: Mapping[str, int] = {
    _REVENUE: 400,
    _COST: 240,
    _GROSS: 160,
    _OPERATING: 80,
    _INTEREST: 8,
    "us-gaap:PretaxIncome": 72,
    "us-gaap:IncomeTaxExpenseBenefit": 16,
    _NET: 56,
    _CASH_FLOW: 60,
    _DEPRECIATION: 12,
    "us-gaap:AmortizationOfIntangibleAssets": 4,
    "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment": 20,
    _WORKING_CAPITAL: 8,
}
_BALANCE: Mapping[str, int] = {
    "us-gaap:Assets": 1000,
    "us-gaap:AssetsCurrent": 300,
    "us-gaap:CashAndCashEquivalentsAtCarryingValue": 100,
    "us-gaap:LiabilitiesAndStockholdersEquity": 1000,
    "us-gaap:LiabilitiesCurrent": 150,
    _SHORT_DEBT: 50,
    _LONG_DEBT: 200,
    "us-gaap:StockholdersEquity": 500,
}


def _state(
    filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow] = ()
) -> tuple[Loaded, tuple[Problem, ...]]:
    """Load and check a company, and return its figures and its problems."""
    loaded = load(filings, mapping, rows)
    return loaded, check(filings, loaded, mapping, rows)


def _newest(loaded: Loaded, figure: Figure) -> int | None:
    """A figure's amount for the newest fiscal year, in millions; None where it has none."""
    amount = loaded.in_year(figure, loaded.closed[-1])
    return None if amount is None else amount.value // _M


def _case(filings: CompanyFilings, mapping: PlainMapping, figure: Figure) -> Case:
    """The case of one figure, as the check raises it."""
    found = cases(filings.company, checked(filings, mapping).problems)
    return next(case for case in found if case.figure is figure)


def _kinds(problems: Sequence[Problem]) -> list[tuple[Figure, ProblemKind]]:
    """What each problem is about, shortly."""
    return [(problem.figure, problem.kind) for problem in problems]


# --- Insulet: two lines of one sum, each stated only by a breakdown (ADR 0104) -----------------

_INVENTORIES: str = "us-gaap:IncreaseDecreaseInInventories"
_RECEIVABLE: str = "us-gaap:IncreaseDecreaseInAccountsReceivable"
_ACCRUED: str = "us-gaap:IncreaseDecreaseInAccruedLiabilitiesAndOtherOperatingLiabilities"
_RELATED: str = "us-gaap:RelatedPartyTransactionsByRelatedPartyAxis=us-gaap:RelatedPartyMember"
_OTHERS: str = "us-gaap:RelatedPartyTransactionsByRelatedPartyAxis=us-gaap:NonrelatedPartyMember"


@pytest.mark.regression
def test_working_capital_without_two_lines_stated_by_party_is_raised_and_mended(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Insulet's 2022: 88.3 million loaded where the statement gives 2.5.

    In small: inventories tied up 50, receivables 10 and 20, and accrued
    liabilities released 60 and 15. The statement's sum of operating cash
    flow holds only with all five. Working capital added was the
    inventories alone, 50, where the statement gives 5.
    """
    flows = {tag: amount for tag, amount in _FLOWS.items() if tag != _WORKING_CAPITAL}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {**flows, _CASH_FLOW: 56 + 12 - 50 - 30 + 75, _INVENTORIES: 50},
            (None, _DAY): _BALANCE,
        },
        parts={
            _YEAR: {
                _RECEIVABLE: {_RELATED: 10, _OTHERS: 20},
                _ACCRUED: {_RELATED: 60, _OTHERS: 15},
            }
        },
        sums={_CASH_FLOW: (_NET, _DEPRECIATION, f"-{_INVENTORIES}", f"-{_RECEIVABLE}", _ACCRUED)},
    )
    filings = poc_filings([report])

    loaded, problems = _state(filings, poc_mapping)

    assert _newest(loaded, Figure.WORKING_CAPITAL_ADDED) == 50
    assert _kinds(problems) == [(Figure.WORKING_CAPITAL_ADDED, ProblemKind.LINE_LEFT_OUT)]

    # The agent names each part, as it did for the years beside 2022.
    whole = AgentRow(
        Figure.WORKING_CAPITAL_ADDED,
        RowKind.READ_ALL,
        (
            Term(_INVENTORIES, 1),
            Term(_RECEIVABLE, 1, _RELATED),
            Term(_RECEIVABLE, 1, _OTHERS),
            Term(_ACCRUED, -1, _RELATED),
            Term(_ACCRUED, -1, _OTHERS),
        ),
    )
    case = _case(filings, poc_mapping, Figure.WORKING_CAPITAL_ADDED)
    assert try_rows(filings, poc_mapping, (), case, [whole]).kept
    mended, left = _state(filings, poc_mapping, [whole])
    assert _newest(mended, Figure.WORKING_CAPITAL_ADDED) == 5
    assert left == ()


# --- Duke Energy: the amount for the company is one part of the line (ADR 0104) ----------------

_GAS: str = "srt:ProductOrServiceAxis=srt:NaturalGasReservesMember"
_EXPENSES: str = "us-gaap:CostsAndExpenses"
_UPKEEP: str = "alph:OperationMaintenanceAndOther"


@pytest.mark.regression
def test_a_cost_stated_for_the_company_and_again_for_a_part_is_raised_and_mended(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Duke's 2020: fuel of 6,051 for the company, natural gas of 460 for a part, one tag.

    In small: 240 of fuel and 30 of gas, and 50 of operation and
    maintenance, in total expenses of 320. The total holds only with the gas.
    """
    flows = {tag: amount for tag, amount in _FLOWS.items() if tag != _GROSS}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: {**flows, _UPKEEP: 50, _EXPENSES: 320}, (None, _DAY): _BALANCE},
        parts={_YEAR: {_COST: {_GAS: 30}}},
        sums={_EXPENSES: (_COST, _UPKEEP)},
    )
    filings = poc_filings([report])

    loaded, problems = _state(filings, poc_mapping)

    assert _newest(loaded, Figure.COST_OF_REVENUE) == 240
    assert (Figure.COST_OF_REVENUE, ProblemKind.LINE_LEFT_OUT) in _kinds(problems)

    with_gas = AgentRow(
        Figure.COST_OF_REVENUE, RowKind.READ_ALL, (Term(_COST, 1), Term(_COST, 1, _GAS))
    )
    mended, left = _state(filings, poc_mapping, [with_gas])
    assert _newest(mended, Figure.COST_OF_REVENUE) == 270
    assert (Figure.COST_OF_REVENUE, ProblemKind.LINE_LEFT_OUT) not in _kinds(left)


# --- A utility: fuel under any name beside operation and maintenance (ADR 0105) ----------------


@pytest.mark.regression
def test_a_utilitys_gross_profit_is_raised_whatever_its_fuel_is_called_and_however_large(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """WEC Energy calls its fuel and purchases "Cost of sales", and passed gate 3 at 67%.

    In small: a cost of sales of 240 beside operation and maintenance of 60,
    which the figure leaves out. Three quarters of the costs are counted, so
    no limit on the cost's size raises it. "Not printed" is the answer for
    every utility, and the gates then read the operating margin (ADR 0083).
    """
    flows = {tag: amount for tag, amount in _FLOWS.items() if tag != _GROSS}
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: {**flows, _UPKEEP: 60}, (None, _DAY): _BALANCE},
        labels={_COST: "Cost of sales", _UPKEEP: "Other operation and maintenance"},
    )
    filings = poc_filings([report])

    loaded, problems = _state(filings, poc_mapping)

    assert _newest(loaded, Figure.GROSS_PROFIT) == 160
    assert _kinds(problems) == [(Figure.GROSS_PROFIT, ProblemKind.SMALL_COST)]
    gates = {state.gate.key: state for state in scorecard(loaded, problems, ())}
    assert not gates["gross_margin"].ready

    answered = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)]
    case = _case(filings, poc_mapping, Figure.GROSS_PROFIT)
    assert try_rows(filings, poc_mapping, (), case, answered).kept
    without, left = _state(filings, poc_mapping, answered)
    assert _newest(without, Figure.GROSS_PROFIT) is None
    assert left == ()
    gates = {state.gate.key: state for state in scorecard(without, left, answered)}
    assert gates["gross_margin"].ready


# --- Bloom Energy: no debt answered for a year with interest (ADR 0106) ------------------------


@pytest.mark.regression
def test_no_debt_is_not_an_answer_for_a_year_the_company_paid_interest_in(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Bloom's 2016: no balance sheet shows the day, and "not printed" made its debt zero.

    Alpha's balance sheet of 2023 has no debt line, and its income statement
    of that year has interest of 8. "Not printed" is refused for it: the
    answer brings a problem of its own. With the answer already kept, as
    Bloom's was, the same problem is raised until an amount stands there.
    """
    flows = {
        tag: (amount // 4, amount // 2, amount * 3 // 4, amount) for tag, amount in _FLOWS.items()
    }
    balance = {tag: (amount,) * 4 for tag, amount in _BALANCE.items()}
    no_debt = {
        tag: amounts for tag, amounts in balance.items() if tag not in (_SHORT_DEBT, _LONG_DEBT)
    }
    filings = poc_filings(
        [
            *poc_year(2023, flows, balance=no_debt),
            *poc_year(2024, flows, balance=balance),
            *poc_year(2025, flows, balance=balance),
        ]
    )
    none = AgentRow(Figure.TOTAL_DEBT, RowKind.NOT_PRINTED, (), until=date(2023, 12, 31))

    case = _case(filings, poc_mapping, Figure.TOTAL_DEBT)
    trial = try_rows(filings, poc_mapping, (), case, [none])

    assert [problem.kind for problem in case.problems] == [ProblemKind.ABSENT]
    assert not trial.kept
    assert [problem.kind for problem in trial.difference.new] == [ProblemKind.INTEREST_WITHOUT_DEBT]
    # Kept before the check was there, the answer is asked about again.
    _, problems = _state(filings, poc_mapping, [none])
    assert _kinds(problems) == [(Figure.TOTAL_DEBT, ProblemKind.INTEREST_WITHOUT_DEBT)]


# --- Rockwell Automation: a net interest figure from a note (ADR 0107) -------------------------

_NET_INTEREST: str = "us-gaap:InterestRevenueExpenseNet"


@pytest.mark.regression
def test_a_net_interest_figure_from_a_note_is_taken_away_where_the_statement_prints_gross(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Rockwell's 118 million of "Interest expense, net", beside a statement that prints 134.

    The row that read the note's line was kept when nothing judged it. Now
    it is a problem no row settles as right, and "not printed" ends it: the
    gross line is the interest figure the gates read.
    """
    flows = {
        tag: (amount // 4, amount // 2, amount * 3 // 4, amount) for tag, amount in _FLOWS.items()
    }
    balance = {tag: (amount,) * 4 for tag, amount in _BALANCE.items()}
    filings = poc_filings(
        poc_year(2025, flows, balance=balance, notes={_NET_INTEREST: (1, 3, 5, 7)})
    )
    from_the_note = AgentRow(
        Figure.NET_INTEREST_EXPENSE, RowKind.READ_AS, (Term(_NET_INTEREST, 1),)
    )

    loaded, problems = _state(filings, poc_mapping, [from_the_note])

    assert _newest(loaded, Figure.NET_INTEREST_EXPENSE) == 7
    assert _kinds(problems) == [(Figure.NET_INTEREST_EXPENSE, ProblemKind.NET_BESIDE_GROSS)]

    none = AgentRow(Figure.NET_INTEREST_EXPENSE, RowKind.NOT_PRINTED)
    without, left = _state(filings, poc_mapping, [from_the_note, none])
    assert _newest(without, Figure.NET_INTEREST_EXPENSE) is None
    assert _newest(without, Figure.INTEREST_EXPENSE) == 8
    assert left == ()
