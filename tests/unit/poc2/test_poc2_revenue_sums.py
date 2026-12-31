"""Tests for what a report's own sums say of its revenue (ADR 0153).

``pyvalue.poc2.revenue_sums``: the line, or the lines, a report takes its
costs off, by period. No test makes a request.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.revenue_sums import top_sums

type MakeEarner = Callable[..., CompanyFilings]

REVENUES: str = "us-gaap:Revenues"
SALES: str = "us-gaap:SalesRevenueGoodsNet"
SERVICE: str = "us-gaap:SalesRevenueServicesNet"
FINANCE: str = "us-gaap:FinancialServicesRevenue"
OTHER: str = "own:OtherIncomeAndGains"
GROSS_SALES: str = "own:SalesIncludingExciseTaxes"
NET_SALES: str = "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax"
EXCISE: str = "us-gaap:ExciseAndSalesTaxes"
GAIN: str = "us-gaap:GainLossOnSaleOfBusiness"
COST_OF_SALES: str = "us-gaap:CostOfGoodsAndServicesSold"
COSTS: str = "us-gaap:CostsAndExpenses"
RESEARCH: str = "us-gaap:ResearchAndDevelopmentExpense"
MARGIN: str = "own:ProductMargin"
OPERATING: str = "us-gaap:OperatingIncomeLoss"

_LABELS: dict[str, str] = {
    REVENUES: "Total revenues and other income",
    SALES: "Sales",
    SERVICE: "Service revenue",
    FINANCE: "Finance and interest income",
    OTHER: "Other income",
    GROSS_SALES: "Sales",
    NET_SALES: "Net sales",
    EXCISE: "Excise taxes",
    GAIN: "Gain on sales of businesses",
    COST_OF_SALES: "Cost of sales",
    COSTS: "Total costs and expenses",
    RESEARCH: "Research and development",
    MARGIN: "Product margin",
    OPERATING: "Operating income",
}
_YEAR: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_FIRST_QUARTER: tuple[date, date] = (date(2025, 1, 1), date(2025, 3, 31))
_MILLION: int = 1_000_000
# No revenue line under the tag the made-up reports print by themselves.
_NO_TOTAL: tuple[None, ...] = (None,) * 4


def test_the_total_the_costs_are_taken_off_is_the_revenue(poc2_earner: MakeEarner) -> None:
    """Sales 100, finance income 10 and other income 5 make 115, and 75 is taken off it."""
    filings = poc2_earner(
        {
            2025: {
                SALES: (100,) * 4,
                FINANCE: (10,) * 4,
                OTHER: (5,) * 4,
                REVENUES: (115,) * 4,
                COSTS: (75,) * 4,
                OPERATING: (40,) * 4,
            }
        },
        labels=_LABELS,
        sums={REVENUES: (SALES, FINANCE, OTHER), OPERATING: (REVENUES, f"-{COSTS}")},
    )

    of_year = top_sums(filings.reports[-1])[_YEAR]

    assert of_year.top == {REVENUES: 460 * _MILLION} and of_year.revenue == 460 * _MILLION


def test_revenues_printed_one_by_one_are_the_revenue_together(poc2_earner: MakeEarner) -> None:
    """70 of sales and 30 of services, and no total of them: 100."""
    filings = poc2_earner(
        {
            2025: {
                REVENUES: _NO_TOTAL,
                SALES: (70,) * 4,
                SERVICE: (30,) * 4,
                COSTS: (60,) * 4,
                OPERATING: (40,) * 4,
            }
        },
        labels=_LABELS,
        sums={OPERATING: (SALES, SERVICE, f"-{COSTS}")},
    )

    of_year = top_sums(filings.reports[-1])[_YEAR]

    assert set(of_year.top) == {SALES, SERVICE} and of_year.revenue == 400 * _MILLION


def test_the_line_after_the_statements_own_deduction_is_the_revenue(
    poc2_earner: MakeEarner,
) -> None:
    """Sales of 120 less excise taxes of 20 are net sales of 100, which the costs are taken off."""
    filings = poc2_earner(
        {
            2025: {
                REVENUES: _NO_TOTAL,
                GROSS_SALES: (120,) * 4,
                EXCISE: (20,) * 4,
                NET_SALES: (100,) * 4,
                COSTS: (60,) * 4,
                OPERATING: (40,) * 4,
            }
        },
        labels=_LABELS,
        sums={NET_SALES: (GROSS_SALES, f"-{EXCISE}"), OPERATING: (NET_SALES, f"-{COSTS}")},
    )

    assert top_sums(filings.reports[-1])[_YEAR].top == {NET_SALES: 400 * _MILLION}


def test_an_excise_tax_among_the_costs_is_not_taken_off(poc2_earner: MakeEarner) -> None:
    """Altria's form: 115 of revenue, with 60 of costs and 15 of excise taxes below it."""
    filings = poc2_earner(
        {
            2025: {
                REVENUES: (115,) * 4,
                COST_OF_SALES: (60,) * 4,
                EXCISE: (15,) * 4,
                OPERATING: (40,) * 4,
            }
        },
        labels=_LABELS,
        sums={OPERATING: (REVENUES, f"-{COST_OF_SALES}", f"-{EXCISE}")},
    )

    assert top_sums(filings.reports[-1])[_YEAR].revenue == 460 * _MILLION


def test_a_part_the_total_holds_is_left_out(poc2_earner: MakeEarner) -> None:
    """A statement takes the cost of its products off its product sales first."""
    filings = poc2_earner(
        {
            2025: {
                SALES: (70,) * 4,
                SERVICE: (30,) * 4,
                REVENUES: (100,) * 4,
                COST_OF_SALES: (40,) * 4,
                MARGIN: (30,) * 4,
                COSTS: (60,) * 4,
                OPERATING: (40,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            MARGIN: (SALES, f"-{COST_OF_SALES}"),
            REVENUES: (SALES, SERVICE),
            OPERATING: (REVENUES, f"-{COSTS}"),
        },
    )

    assert top_sums(filings.reports[-1])[_YEAR].top == {REVENUES: 400 * _MILLION}


def test_a_gain_on_a_sale_added_beside_the_revenue_is_no_revenue(poc2_earner: MakeEarner) -> None:
    """What the sale of a business brought in is no sale to a customer."""
    filings = poc2_earner(
        {2025: {REVENUES: (100,) * 4, GAIN: (10,) * 4, COSTS: (70,) * 4, OPERATING: (40,) * 4}},
        labels=_LABELS,
        sums={OPERATING: (REVENUES, GAIN, f"-{COSTS}")},
    )

    assert top_sums(filings.reports[-1])[_YEAR].top == {REVENUES: 400 * _MILLION}


def test_a_revenue_below_zero_is_the_revenue_as_stated(poc2_earner: MakeEarner) -> None:
    """Blackstone's first quarter of 2020: investment losses inside the total of revenues."""
    filings = poc2_earner(
        {
            2025: {
                REVENUES: (-30, 50, 50, 50),
                COSTS: (20,) * 4,
                OPERATING: (-50, 30, 30, 30),
            }
        },
        labels=_LABELS,
        sums={OPERATING: (REVENUES, f"-{COSTS}")},
    )

    assert top_sums(filings.reports[0])[_FIRST_QUARTER].revenue == -30 * _MILLION


def test_a_sum_the_amounts_do_not_add_up_by_says_nothing(poc2_earner: MakeEarner) -> None:
    """A subsidiary's sum under the company's tags: 115 less 75 is not 50."""
    filings = poc2_earner(
        {2025: {REVENUES: (115,) * 4, COSTS: (75,) * 4, OPERATING: (50,) * 4}},
        labels=_LABELS,
        sums={OPERATING: (REVENUES, f"-{COSTS}")},
    )

    assert all(top_sums(report) == {} for report in filings.reports)


def test_costs_that_no_line_states_for_the_company_are_added_up_by_their_own_sum(
    poc2_earner: MakeEarner,
) -> None:
    """PACCAR's form: the costs taken off are a subtotal printed for a part of the company only."""
    filings = poc2_earner(
        {
            2025: {
                REVENUES: (115,) * 4,
                COST_OF_SALES: (60,) * 4,
                RESEARCH: (15,) * 4,
                OPERATING: (40,) * 4,
            }
        },
        parts={2025: {COSTS: {"own:BusinessAxis=own:TrucksMember": (50,) * 4}}},
        labels=_LABELS,
        sums={COSTS: (COST_OF_SALES, RESEARCH), OPERATING: (REVENUES, f"-{COSTS}")},
    )

    assert top_sums(filings.reports[-1])[_YEAR].top == {REVENUES: 460 * _MILLION}


def test_a_statement_without_a_revenue_line_says_nothing(poc2_earner: MakeEarner) -> None:
    """A company that sells nothing yet: 80 of costs and a loss of 80."""
    filings = poc2_earner(
        {2025: {REVENUES: _NO_TOTAL, COSTS: (80,) * 4, OPERATING: (-80,) * 4}},
        labels=_LABELS,
        sums={OPERATING: (REVENUES, f"-{COSTS}")},
    )

    assert all(top_sums(report) == {} for report in filings.reports)
