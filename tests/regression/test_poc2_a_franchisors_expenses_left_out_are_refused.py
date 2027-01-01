"""Regression: a franchisor's cost read from its own restaurants alone was kept (ADR 0166).

Yum! Brands prints three revenues: the sales of the restaurants it runs, the
fees of its franchisees, and what the franchisees pay into its advertising
funds. The run of cost of revenue named the restaurants' expenses alone.
Code asked once why the franchise expenses and the advertising beside them
were left out, and took the agent's reason: a marketing cost, a mixed cost.
The gross margin came to 67% where 45% is right, and rose as restaurants
were sold to franchisees, so that the steadiness gate failed on it.

The author's choice of 2027-01-01: those expenses are a cost of revenue,
since the fees and the contributions are in the revenue. Code now refuses
an answer that leaves such a line out, whatever reason it gives.

Author: Emre Tezel
"""

from collections.abc import Callable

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
RESTAURANT_SALES: str = "us-gaap:SalesRevenueGoodsNet"
FRANCHISE_FEES: str = "us-gaap:FranchiseRevenue"
CONTRIBUTIONS: str = "us-gaap:AdvertisingRevenue"
RESTAURANTS: str = "us-gaap:CostOfGoodsAndServicesSold"
FRANCHISE: str = "us-gaap:FranchisorCosts"
ADVERTISING: str = "us-gaap:CooperativeAdvertisingExpense"
ADMINISTRATION: str = "us-gaap:GeneralAndAdministrativeExpense"
REFRANCHISING: str = "own:RefranchisingGainLoss"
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
    RESTAURANT_SALES: "Company sales",
    FRANCHISE_FEES: "Franchise and property revenues",
    CONTRIBUTIONS: "Franchise contributions for advertising and other services",
    RESTAURANTS: "Company restaurant expenses",
    FRANCHISE: "Franchise and property expenses",
    ADVERTISING: "Franchise advertising and other services expense",
    ADMINISTRATION: "General and administrative expenses",
    REFRANCHISING: "Refranchising (gain) loss",
    COSTS: "Total costs and expenses, net",
    OPERATING: "Operating profit",
    PRETAX: "Income before income taxes",
    TAX: "Income tax provision",
    PROFIT: "Net income",
}
_FIGURE = COST_OF_REVENUE.figure
# The reasons an agent gave, and code once took, for what it left out.
_REASONS: dict[str, str] = {
    f"other:{RESTAURANTS}": "the cost of the company's own restaurant sales",
    f"other:{FRANCHISE}": "what the franchise business costs",
    f"other:{ADVERTISING}": "spent from the franchisees' contributions",
    "rest": "advertising is a marketing cost, and the franchise expenses are a mixed cost",
    "small": "as printed",
}


@pytest.fixture
def a_franchisor(poc2_earner: MakeEarner) -> CompanyFilings:
    """The example put to the author: 40, 50 and 10 of revenue; costs of 33, 4, 10 and 12."""
    lines = {
        RESTAURANT_SALES: (40,) * 4,
        FRANCHISE_FEES: (50,) * 4,
        CONTRIBUTIONS: (10,) * 4,
        REVENUES: (100,) * 4,
        RESTAURANTS: (33,) * 4,
        FRANCHISE: (4,) * 4,
        ADVERTISING: (10,) * 4,
        ADMINISTRATION: (12,) * 4,
        REFRANCHISING: (1,) * 4,
        COSTS: (60,) * 4,
        OPERATING: (40,) * 4,
        PRETAX: (40,) * 4,
        TAX: (8,) * 4,
        PROFIT: (32,) * 4,
    }
    return poc2_earner(
        {2025: lines},
        labels=_LABELS,
        sums={
            REVENUES: (RESTAURANT_SALES, FRANCHISE_FEES, CONTRIBUTIONS),
            COSTS: (RESTAURANTS, FRANCHISE, ADVERTISING, ADMINISTRATION, REFRANCHISING),
            OPERATING: (REVENUES, f"-{COSTS}"),
            PRETAX: (OPERATING,),
            PROFIT: (PRETAX, f"-{TAX}"),
        },
    )


def _judge(filings: CompanyFilings, *tags: str) -> Judgement:
    row = AgentRow(_FIGURE, RowKind.READ_ANY, tuple(Term(tag, 1, None) for tag in tags))
    desk = desk_of(filings, (COST_OF_REVENUE,))
    return desk.judge(Answer(COST_OF_REVENUE, (row,)), _REASONS, Pages())


def test_the_restaurants_expenses_alone_are_refused_whatever_the_reason(
    a_franchisor: CompanyFilings,
) -> None:
    """33 of the example: both franchise lines are named in a refusal, with the rule."""
    judgement = _judge(a_franchisor, RESTAURANTS)

    assert not judgement.kept
    refused = [refusal for refusal in judgement.refusals if "franchisees' contributions" in refusal]
    assert len(refused) == 2
    assert any(f"Franchise and property expenses ({FRANCHISE})" in each for each in refused)
    assert any(
        f"Franchise advertising and other services expense ({ADVERTISING})" in each
        for each in refused
    )


def test_the_restaurants_with_the_advertising_alone_are_refused(
    a_franchisor: CompanyFilings,
) -> None:
    """43 of the example: the franchise expenses are still left out."""
    judgement = _judge(a_franchisor, RESTAURANTS, ADVERTISING)

    assert not judgement.kept
    assert [FRANCHISE in refusal for refusal in judgement.refusals] == [True]


def test_all_three_lines_are_kept_and_make_the_authors_figure(
    a_franchisor: CompanyFilings,
) -> None:
    """47 of the example, each quarter: and a named franchise line is not asked about."""
    judgement = _judge(a_franchisor, RESTAURANTS, FRANCHISE, ADVERTISING)

    assert judgement.kept and not judgement.refusals
    asked = {doubt.key: doubt.words for doubt in judgement.doubts}
    # The restaurants' line is still asked about, and so is what else the
    # statement prints beside the three: the sale of restaurants.
    assert set(asked) == {f"other:{RESTAURANTS}", "rest"}
    assert REFRANCHISING in asked["rest"]
    assert FRANCHISE not in asked["rest"] and ADVERTISING not in asked["rest"]
    assert judgement.periods is not None
    # Four quarters of 33, 4 and 10, in the millions the made-up reports are in.
    assert [year.value for year in judgement.periods.years] == [188 * 1_000_000]


def test_a_franchise_revenue_and_a_refranchising_gain_are_not_asked_for(
    a_franchisor: CompanyFilings,
) -> None:
    """Only the two expenses are refused for: a revenue and a sale of restaurants are no cost."""
    judgement = _judge(a_franchisor, RESTAURANTS)

    named = " ".join(judgement.refusals)
    assert FRANCHISE_FEES not in named and CONTRIBUTIONS not in named
    assert REFRANCHISING not in named
