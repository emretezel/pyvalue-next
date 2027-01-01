"""Regression: three faults of the doubts of cost of revenue, found with no request (ADR 0165).

Before any model was asked, an answer made by code from the lines the first
trial read was judged at each of the 30 companies, and wrong answers were
tried. Three faults of the figure's own doubts showed on the real reports
and on none of the made-up ones:

- Chevron prints "Purchased crude oil and products" under the standard tag
  of a cost of goods sold, beside "Operating expenses". Named alone, the
  line was kept with nothing asked: the doubts told a cost of sales by its
  tag. The first trial passed Chevron at the gross-margin gate on that
  line, 46% where 32% is right (ADR 0105). A line is now a cost of sales
  by what the page calls it.
- Deere's "Finance and interest income" was asked about as a lending arm's
  interest left out: a line named after interest and after a lending arm.
  It is a revenue. The line has to be an interest expense by its name.
- Caterpillar's "Interest expense excluding Financial Products" was asked
  about as the arm's own: it names the arm it leaves out.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping

import pytest

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.cost_of_revenue import COST_OF_REVENUE
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.reading import Answer
from pyvalue.poc2.tools import desk_of

pytestmark = pytest.mark.regression

type MakeEarner = Callable[..., CompanyFilings]

REVENUES: str = "us-gaap:Revenues"
COST: str = "us-gaap:CostOfGoodsAndServicesSold"
OPERATING_EXPENSES: str = "us-gaap:OperatingCostsAndExpenses"
SELLING: str = "us-gaap:SellingGeneralAndAdministrativeExpense"
FINANCE_INCOME: str = "us-gaap:FinancialServicesRevenue"
SALES: str = "us-gaap:SalesRevenueGoodsNet"
OF_THE_REST: str = "own:InterestExpenseExcludingTheArm"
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
    SALES: "Net sales",
    FINANCE_INCOME: "Finance and interest income",
    COST: "Cost of sales",
    OPERATING_EXPENSES: "Operating expenses",
    SELLING: "Selling, general and administrative",
    OF_THE_REST: "Interest expense excluding Financial Products",
    COSTS: "Total costs and expenses",
    OPERATING: "Operating income",
    PRETAX: "Income before income taxes",
    TAX: "Provision for income taxes",
    PROFIT: "Net income",
}
_FIGURE = COST_OF_REVENUE.figure


def _company(
    poc2_earner: MakeEarner,
    costs: Mapping[str, int],
    *,
    revenues: Mapping[str, int] | None = None,
    labels: Mapping[str, str] | None = None,
) -> CompanyFilings:
    """A company whose statement of 2025 adds its costs up and takes them off 100 of revenue."""
    spent = sum(costs.values())
    lines = {tag: (amount,) * 4 for tag, amount in {**costs, **(revenues or {})}.items()}
    lines |= {
        COSTS: (spent,) * 4,
        OPERATING: (100 - spent,) * 4,
        PRETAX: (100 - spent,) * 4,
        TAX: (5,) * 4,
        PROFIT: (95 - spent,) * 4,
    }
    sums = {
        COSTS: tuple(costs),
        OPERATING: (REVENUES, f"-{COSTS}"),
        PRETAX: (OPERATING,),
        PROFIT: (PRETAX, f"-{TAX}"),
    }
    if revenues:
        sums[REVENUES] = tuple(revenues)
    return poc2_earner({2025: lines}, labels={**_LABELS, **(labels or {})}, sums=sums)


def _judge(filings: CompanyFilings, *tags: str) -> Judgement:
    row = AgentRow(_FIGURE, RowKind.READ_ANY, tuple(Term(tag, 1, None) for tag in tags))
    desk = desk_of(filings, (COST_OF_REVENUE,))
    return desk.judge(Answer(COST_OF_REVENUE, (row,)), {}, Pages())


def test_a_line_under_a_cost_tag_that_the_page_calls_something_else_is_asked_about(
    poc2_earner: MakeEarner,
) -> None:
    """Chevron's form: purchases of 40 under the tag of a cost of goods sold, beside 25 more."""
    filings = _company(
        poc2_earner,
        {COST: 40, OPERATING_EXPENSES: 25, SELLING: 10},
        labels={COST: "Purchased crude oil and products"},
    )

    judgement = _judge(filings, COST)

    assert not judgement.kept
    asked = {doubt.key: doubt.words for doubt in judgement.doubts}
    assert set(asked) == {f"other:{COST}", "rest"}
    assert f"Operating expenses ({OPERATING_EXPENSES})" in asked["rest"]


def test_the_same_line_called_a_cost_of_sales_is_kept(poc2_earner: MakeEarner) -> None:
    """The page's own words decide: a cost of sales of 40 is the figure, with nothing asked."""
    filings = _company(poc2_earner, {COST: 40, OPERATING_EXPENSES: 25, SELLING: 10})

    judgement = _judge(filings, COST)

    assert judgement.kept and not judgement.doubts


def test_a_lending_arms_income_is_not_asked_about_as_its_interest(
    poc2_earner: MakeEarner,
) -> None:
    """Deere's form: "Finance and interest income" is a revenue, and no cost left out."""
    filings = _company(
        poc2_earner,
        {COST: 70, SELLING: 14},
        revenues={SALES: 90, FINANCE_INCOME: 10},
    )

    judgement = _judge(filings, COST)

    assert judgement.kept and not judgement.doubts


def test_the_interest_of_the_rest_of_the_company_is_not_the_arms(
    poc2_earner: MakeEarner,
) -> None:
    """Caterpillar's second line names the arm it leaves out, and is no cost of revenue."""
    filings = _company(poc2_earner, {COST: 70, OF_THE_REST: 4, SELLING: 14})

    left_out = _judge(filings, COST)
    named = _judge(filings, COST, OF_THE_REST)

    assert left_out.kept and not left_out.doubts
    assert {doubt.key for doubt in named.doubts} == {f"interest:{OF_THE_REST}"}
