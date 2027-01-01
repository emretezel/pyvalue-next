"""Regression: a part of the cost tag that is another line of the statement was kept (ADR 0165).

Coeur Mining prints "Costs applicable to sales" and, further down,
"Exploration". Since 2018 its reports state both under the standard tag of
a cost of goods sold, by part: the product and the mineral exploration. In
the run `cor-drawn-1` of 2027-01-01 the agent named both parts, and said
that together they make the printed line. Code asked why a line not called
a cost of sales is named, and took the reason: the answer was kept with
985 million for 2025 where the page prints 898. The blind reading found it.
The first trial made the same mistake, and its prompt came to say that the
parts of a cost of sales add up to the printed line (ADR 0105).

A part named for exploration, depreciation, research, selling or
administration is now refused, whatever its tag and whatever the reason.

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
COST: str = "us-gaap:CostOfGoodsAndServicesSold"
SELLING: str = "us-gaap:SellingGeneralAndAdministrativeExpense"
COSTS: str = "us-gaap:CostsAndExpenses"
OPERATING: str = "us-gaap:OperatingIncomeLoss"
PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
PROFIT: str = "us-gaap:ProfitLoss"
# The parts the cost tag is stated by: what is sold, and the search for new ore.
_BY_KIND: str = "srt:ProductOrServiceAxis=us-gaap:"
PRODUCT: str = f"{_BY_KIND}ProductMember"
EXPLORATION: str = f"{_BY_KIND}MineralExplorationMember"

_LABELS: dict[str, str] = {
    REVENUES: "Revenue",
    COST: "Costs applicable to sales",
    SELLING: "General and administrative",
    COSTS: "Total costs and expenses",
    OPERATING: "Operating income",
    PRETAX: "Income before income taxes",
    TAX: "Income and mining tax expense",
    PROFIT: "Net income",
}
_FIGURE = COST_OF_REVENUE.figure
_MILLION: int = 1_000_000


@pytest.fixture
def a_miner(poc2_earner: MakeEarner) -> CompanyFilings:
    """Costs applicable to sales of 40 and exploration of 6 a quarter, both parts of one tag."""
    lines = {
        SELLING: (20,) * 4,
        COSTS: (66,) * 4,
        OPERATING: (34,) * 4,
        PRETAX: (34,) * 4,
        TAX: (5,) * 4,
        PROFIT: (29,) * 4,
    }
    return poc2_earner(
        {2025: lines},
        parts={2025: {COST: {PRODUCT: (40,) * 4, EXPLORATION: (6,) * 4}}},
        labels=_LABELS,
        sums={
            OPERATING: (REVENUES, f"-{COSTS}"),
            PRETAX: (OPERATING,),
            PROFIT: (PRETAX, f"-{TAX}"),
        },
    )


def _judge(filings: CompanyFilings, *parts: str) -> Judgement:
    row = AgentRow(_FIGURE, RowKind.READ_ANY, tuple(Term(COST, 1, part) for part in parts))
    desk = desk_of(filings, (COST_OF_REVENUE,))
    reasons = {f"other:{COST}[{part}]": "together they make the printed line" for part in parts} | {
        "rest": "the rest is no cost of what is sold",
        "small": "as printed",
    }
    return desk.judge(Answer(COST_OF_REVENUE, (row,)), reasons, Pages())


def test_the_exploration_part_of_the_cost_tag_is_refused_whatever_the_reason(
    a_miner: CompanyFilings,
) -> None:
    """46 a quarter is not the line the page prints: the exploration is another line."""
    judgement = _judge(a_miner, PRODUCT, EXPLORATION)

    assert not judgement.kept
    assert any(
        "a part named for exploration" in refusal and EXPLORATION in refusal
        for refusal in judgement.refusals
    )


def test_the_part_that_is_sold_is_read_alone(a_miner: CompanyFilings) -> None:
    """40 a quarter, the costs applicable to sales: nothing refuses it."""
    judgement = _judge(a_miner, PRODUCT)

    assert not judgement.refusals
    assert judgement.periods is not None
    assert [each.value for each in judgement.periods.years] == [160 * _MILLION]
