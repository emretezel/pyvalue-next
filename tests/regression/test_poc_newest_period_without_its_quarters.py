"""Gates that stayed open because a line is not printed for every quarter (run `all-us`).

The agent's run on every US company of 2026-12-23 left 26 gates open at 15
companies that are not young, all for one reason: a gate reads an input for
the newest twelve months, and no four quarters of it could be formed,
although the company's reports state the figure. Three shapes, each with
the company it was found at and its amounts in millions:

- **United Airlines.** Its yearly report prints the changes in operating
  assets and liabilities line by line (-1,190 for 2025); its quarterly
  reports print the net cash from operating activities and nothing above
  it. The agent answered "not printed" for the newest period, which was
  kept, and the gate `reasonable_price` stayed open with nothing asked. The
  gate now reads the fiscal year 2025 (ADR 0092).
- **MasTec.** It prints no operating line in its yearly reports and no
  interest income anywhere; the agent answered "not printed" for interest
  income. EBIT needs interest income, so MasTec had no operating profit for
  2024, 2025 and the newest twelve months: eight gates. Interest income
  answered "not printed" is now none in EBIT (ADR 0093): 251 of pretax
  income plus 193 of interest make 444 for 2024.
- **Lululemon.** It prints no interest line in any year, and its balance
  sheet prints borrowings of zero under its credit line. Interest was zero
  only where debt was answered "not printed", and a debt that is printed as
  zero is not that. A debt total of zero now counts the same (ADR 0094).

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

import pytest

from pyvalue.poc.cases import GateState, scorecard
from pyvalue.poc.checks import check
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_OPERATING: str = "us-gaap:OperatingIncomeLoss"
_INTEREST: str = "us-gaap:InterestExpense"
_PRETAX: str = "us-gaap:PretaxIncome"
_TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
_CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_DEPRECIATION: str = "us-gaap:Depreciation"
_AMORTIZATION: str = "us-gaap:AmortizationOfIntangibleAssets"
_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
_WORKING_CAPITAL: str = "us-gaap:IncreaseDecreaseInOperatingCapital"
_CASH: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
_SHORT_DEBT: str = "us-gaap:DebtCurrent"
_EQUITY: str = "us-gaap:StockholdersEquity"


def _gates(
    filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow]
) -> dict[str, GateState]:
    """Load and check a company with the agent's rows, and return its gates by name."""
    loaded = load(filings, mapping, rows)
    return {
        state.gate.key: state
        for state in scorecard(loaded, check(filings, loaded, mapping, rows), rows)
    }


@pytest.mark.regression
def test_working_capital_printed_once_a_year_is_read_for_the_newest_fiscal_year(
    poc_year: PocYear, poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """United Airlines: the yearly report prints the lines, the quarterly ones do not."""
    printed_each_quarter = {
        _OPERATING: (20, 40, 60, 80),
        _PRETAX: (18, 36, 54, 72),
        _TAX: (4, 8, 12, 16),
        _CASH_FLOW: (15, 30, 45, 60),
        _DEPRECIATION: (3, 6, 9, 12),
        _AMORTIZATION: (1, 2, 3, 4),
        _CAPEX: (5, 10, 15, 20),
    }
    # The working capital added is printed for each year, in its yearly report only.
    reports: list[Report] = []
    for year in range(2018, 2026):
        quarterly = poc_year(
            year, printed_each_quarter, balance={_CASH: (100,) * 4, _SHORT_DEBT: (50,) * 4}
        )[:3]
        first, last = date(year, 1, 1), date(year, 12, 31)
        reports.extend(quarterly)
        reports.append(
            poc_report(
                "10-K",
                date(year + 1, 2, 1),
                {
                    (first, last): {
                        **{tag: amounts[3] for tag, amounts in printed_each_quarter.items()},
                        _WORKING_CAPITAL: 8,
                    },
                    (None, last): {_CASH: 100, _SHORT_DEBT: 50},
                },
            )
        )
    newest = date(2026, 3, 31)
    reports.append(
        poc_report(
            "10-Q",
            date(2026, 5, 1),
            {
                (date(2026, 1, 1), newest): {
                    tag: amounts[0] for tag, amounts in printed_each_quarter.items()
                },
                (None, newest): {_CASH: 100, _SHORT_DEBT: 50},
            },
        )
    )
    filings = poc_filings(reports)

    # The agent's kept answer: no report prints the lines for the newest period.
    kept = [AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.NOT_PRINTED, (), newest)]
    gate = _gates(filings, poc_mapping, kept)["reasonable_price"]

    assert gate.ready
    assert gate.from_fiscal_year == ("working capital added",)
    # And the answer the prompt now asks for, which takes no amount away.
    missing = [AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.QUARTERS_MISSING, (), newest, newest)]
    assert _gates(filings, poc_mapping, missing)["reasonable_price"].ready


@pytest.mark.regression
def test_a_company_without_an_operating_line_or_interest_income_has_an_operating_profit(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """MasTec, 2024: pretax income of 251 and interest expense of 193 are an EBIT of 444."""
    filings = poc_filings(
        poc_year(2024, {_PRETAX: (-46, 18, 155, 251), _INTEREST: (52, 103, 150, 193)})
    )
    no_interest_income = [AgentRow(Figure.INTEREST_INCOME, RowKind.NOT_PRINTED)]

    before = load(filings, poc_mapping)
    after = load(filings, poc_mapping, no_interest_income)

    assert Figure.EBIT not in before.rows
    year = after.in_year(Figure.EBIT, after.closed[-1])
    assert year is not None and year.value == 444 * _M
    # The gates that read operating profit alone for the newest period can be worked out.
    gates = _gates(filings, poc_mapping, no_interest_income)
    assert gates["debt_service"].ready
    assert gates["debt_service"].from_fiscal_year == ()


@pytest.mark.regression
def test_a_company_that_borrows_nothing_and_prints_no_interest_line_pays_no_interest(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Lululemon: borrowings of zero on the balance sheet, and no interest line in any year."""
    filings = poc_filings(
        poc_year(
            2025,
            {_OPERATING: (439, 962, 1398, 2211)},
            balance={_SHORT_DEBT: (0,) * 4, _EQUITY: (4300,) * 4},
        )
    )
    no_interest_line = [AgentRow(Figure.INTEREST_EXPENSE, RowKind.NOT_PRINTED)]

    gate = _gates(filings, poc_mapping, no_interest_line)["debt_service"]

    assert gate.ready
    # Nothing is stored for it: the figure is absent, and the gate reads it as none.
    assert Figure.INTEREST_EXPENSE not in load(filings, poc_mapping, no_interest_line).rows
