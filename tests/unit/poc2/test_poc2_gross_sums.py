"""Tests for what a report's own sums say of its cost of revenue (ADR 0165).

``pyvalue.poc2.gross_sums``: what a report takes off its revenue to reach
the gross profit it prints, and everything it takes off down to its
operating profit, by period. No test makes a request.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.gross_sums import cost_sums

type MakeEarner = Callable[..., CompanyFilings]

REVENUES: str = "us-gaap:Revenues"
SALES: str = "us-gaap:SalesRevenueGoodsNet"
SERVICE: str = "us-gaap:SalesRevenueServicesNet"
COST_OF_SALES: str = "us-gaap:CostOfGoodsAndServicesSold"
EXCISE: str = "us-gaap:ExciseAndSalesTaxes"
GROSS: str = "us-gaap:GrossProfit"
MARGIN: str = "own:ProductMargin"
SELLING: str = "us-gaap:SellingGeneralAndAdministrativeExpense"
COSTS: str = "us-gaap:CostsAndExpenses"
OPERATING: str = "us-gaap:OperatingIncomeLoss"
PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
PROFIT: str = "us-gaap:ProfitLoss"

_LABELS: dict[str, str] = {
    REVENUES: "Total revenues",
    SALES: "Product sales",
    SERVICE: "Service revenue",
    COST_OF_SALES: "Cost of sales",
    EXCISE: "Excise taxes",
    GROSS: "Gross profit",
    MARGIN: "Product gross margin",
    SELLING: "Selling, general and administrative",
    COSTS: "Total costs and expenses",
    OPERATING: "Operating income",
    PRETAX: "Income before income taxes",
    TAX: "Provision for income taxes",
    PROFIT: "Net income",
}
_YEAR: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_MILLION: int = 1_000_000
# No revenue line under the tag the made-up reports print by themselves.
_NO_TOTAL: tuple[None, ...] = (None,) * 4


def test_the_cost_is_what_the_statement_takes_off_to_its_gross_profit(
    poc2_earner: MakeEarner,
) -> None:
    """Revenue 100, cost of sales 60, gross profit 40: the cost is 60, by the report's own sum."""
    filings = poc2_earner(
        {
            2025: {
                COST_OF_SALES: (60,) * 4,
                GROSS: (40,) * 4,
                SELLING: (25,) * 4,
                OPERATING: (15,) * 4,
            }
        },
        labels=_LABELS,
        sums={GROSS: (REVENUES, f"-{COST_OF_SALES}"), OPERATING: (GROSS, f"-{SELLING}")},
    )

    of_year = cost_sums(filings.reports[-1])[_YEAR]

    assert of_year.revenue == 400 * _MILLION and of_year.gross == 160 * _MILLION
    assert of_year.cost == 240 * _MILLION
    assert of_year.taken_off == {COST_OF_SALES: 240 * _MILLION}
    # Everything taken off down to the operating profit: 100 less 15, four times.
    assert of_year.spent == 340 * _MILLION


def test_an_excise_tax_above_the_gross_profit_is_in_the_cost(poc2_earner: MakeEarner) -> None:
    """Altria's form: 100 less a cost of sales of 30 and excise taxes of 15 is 55."""
    filings = poc2_earner(
        {
            2025: {
                COST_OF_SALES: (30,) * 4,
                EXCISE: (15,) * 4,
                GROSS: (55,) * 4,
                SELLING: (20,) * 4,
                OPERATING: (35,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            GROSS: (REVENUES, f"-{COST_OF_SALES}", f"-{EXCISE}"),
            OPERATING: (GROSS, f"-{SELLING}"),
        },
    )

    of_year = cost_sums(filings.reports[-1])[_YEAR]

    assert of_year.cost == 180 * _MILLION
    assert set(of_year.taken_off) == {COST_OF_SALES, EXCISE}


def test_a_statement_without_a_gross_profit_says_what_is_spent(poc2_earner: MakeEarner) -> None:
    """No gross profit: the cost is not told, and 80 a quarter is taken off the revenue."""
    filings = poc2_earner(
        {
            2025: {
                COST_OF_SALES: (60,) * 4,
                SELLING: (20,) * 4,
                COSTS: (80,) * 4,
                OPERATING: (20,) * 4,
            }
        },
        labels=_LABELS,
        sums={COSTS: (COST_OF_SALES, SELLING), OPERATING: (REVENUES, f"-{COSTS}")},
    )

    of_year = cost_sums(filings.reports[-1])[_YEAR]

    assert of_year.gross is None and of_year.cost is None and not of_year.taken_off
    assert of_year.revenue == 400 * _MILLION and of_year.spent == 320 * _MILLION


def test_what_is_spent_is_told_by_the_income_before_tax_without_an_operating_line(
    poc2_earner: MakeEarner,
) -> None:
    """A statement that goes from its costs to its income before tax: 100 less 25."""
    filings = poc2_earner(
        {
            2025: {
                COST_OF_SALES: (60,) * 4,
                SELLING: (15,) * 4,
                COSTS: (75,) * 4,
                PRETAX: (25,) * 4,
                TAX: (5,) * 4,
                PROFIT: (20,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            COSTS: (COST_OF_SALES, SELLING),
            PRETAX: (REVENUES, f"-{COSTS}"),
            PROFIT: (PRETAX, f"-{TAX}"),
        },
    )

    of_year = cost_sums(filings.reports[-1])[_YEAR]

    assert of_year.gross is None and of_year.spent == 300 * _MILLION


def test_the_gross_margin_of_one_business_says_nothing_of_the_company(
    poc2_earner: MakeEarner,
) -> None:
    """A product margin of 70 less 40, beside services of 30: no gross profit of the company."""
    filings = poc2_earner(
        {
            2025: {
                REVENUES: _NO_TOTAL,
                SALES: (70,) * 4,
                SERVICE: (30,) * 4,
                COST_OF_SALES: (40,) * 4,
                MARGIN: (30,) * 4,
                SELLING: (35,) * 4,
                OPERATING: (25,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            MARGIN: (SALES, f"-{COST_OF_SALES}"),
            OPERATING: (SALES, SERVICE, f"-{COST_OF_SALES}", f"-{SELLING}"),
        },
    )

    of_year = cost_sums(filings.reports[-1])[_YEAR]

    assert of_year.revenue == 400 * _MILLION
    assert of_year.gross is None and of_year.cost is None


def test_a_gross_profit_whose_sum_does_not_add_up_is_not_believed(
    poc2_earner: MakeEarner,
) -> None:
    """100 less 60 is not 55: the sum is another company's, or a line is missing."""
    filings = poc2_earner(
        {
            2025: {
                COST_OF_SALES: (60,) * 4,
                GROSS: (55,) * 4,
                SELLING: (20,) * 4,
                COSTS: (80,) * 4,
                OPERATING: (20,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            GROSS: (REVENUES, f"-{COST_OF_SALES}"),
            COSTS: (COST_OF_SALES, SELLING),
            OPERATING: (REVENUES, f"-{COSTS}"),
        },
    )

    of_year = cost_sums(filings.reports[-1])[_YEAR]

    assert of_year.gross is None and of_year.spent == 320 * _MILLION
