"""Tests for revenue, the total the costs are taken off (ADR 0153).

Its description (``pyvalue.poc2.revenue``), its opening, its doubts
(``pyvalue.poc2.revenue_doubts``) and a conversation on it with a scripted
model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.doubts import held_by_sums
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.flows import PeriodsRead
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.revenue import REVENUE, speaks_of_revenue
from pyvalue.poc2.revenue_doubts import none_unproven
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure

REVENUES: str = "us-gaap:Revenues"
SALES: str = "us-gaap:SalesRevenueGoodsNet"
SERVICE: str = "us-gaap:SalesRevenueServicesNet"
FINANCE: str = "us-gaap:FinancialServicesRevenue"
OTHER: str = "own:OtherIncomeAndGains"
GROSS_SALES: str = "own:SalesIncludingExciseTaxes"
NET_SALES: str = "us-gaap:SalesRevenueNet"
EXCISE: str = "us-gaap:ExciseAndSalesTaxes"
COST_OF_SALES: str = "us-gaap:CostOfGoodsAndServicesSold"
COSTS: str = "us-gaap:CostsAndExpenses"
OPERATING: str = "us-gaap:OperatingIncomeLoss"
# What only a note states: the revenue from contracts, which leaves the
# finance income out, and the revenue of one part of the world.
FROM_CONTRACTS: str = "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax"
AMERICAS: str = "own:RevenueAmericas"

type MakeEarner = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    REVENUES: "Total revenues and other income",
    SALES: "Sales",
    SERVICE: "Service revenue",
    FINANCE: "Finance and interest income",
    OTHER: "Other income",
    GROSS_SALES: "Sales",
    NET_SALES: "Net sales",
    EXCISE: "Excise taxes",
    COST_OF_SALES: "Cost of sales",
    COSTS: "Total costs and expenses",
    OPERATING: "Operating income",
    FROM_CONTRACTS: "Revenue from contracts with customers",
    AMERICAS: "Revenue, Americas",
}
_SUMS: dict[str, tuple[str, ...]] = {
    REVENUES: (SALES, FINANCE, OTHER),
    OPERATING: (REVENUES, f"-{COSTS}"),
}
_MILLION: int = 1_000_000
_FIGURE = REVENUE.figure
# No revenue line under the tag the made-up reports print by themselves.
_NO_TOTAL: tuple[None, ...] = (None,) * 4

# What the words sent to the model, and the forms of its tools, hash to.
_SYSTEM_HASH: str = "51cdfaddca34bf938138834533ccde47b31fcc8e0d56d653c79b14322bf04ce1"
_TOOLS_HASH: str = "6d0ee6c80663716b32c87be39ebe065bb9f31e94a84ed4b793cf6f03c60ecb61"


def _row(
    *tags: str,
    weight: int = 1,
    kind: RowKind = RowKind.READ_ANY,
    since: date | None = None,
    until: date | None = None,
) -> AgentRow:
    terms = tuple(Term(tag, weight, None) for tag in tags)
    return AgentRow(_FIGURE, kind, terms, since=since, until=until)


def _none(until: date | None = None) -> AgentRow:
    return AgentRow(_FIGURE, RowKind.NOT_PRINTED, (), until=until)


def _judge(
    filings: CompanyFilings, *rows: AgentRow, reasons: Mapping[str, str] | None = None
) -> Judgement:
    desk = desk_of(filings, (REVENUE,))
    return desk.judge(Answer(REVENUE, rows), reasons or {}, Pages())


def _values(judgement: Judgement) -> set[int | None]:
    assert judgement.periods is not None
    return {each.value for each in (*judgement.periods.quarters, *judgement.periods.years)}


def _a_quarter(judgement: Judgement) -> set[int | None]:
    assert judgement.periods is not None
    return {each.value for each in judgement.periods.quarters}


@pytest.fixture
def seller(poc2_earner: MakeEarner) -> CompanyFilings:
    """Sales of 100, finance income of 10 and other income of 5: a total of 115, less 75."""
    return poc2_earner(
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
        notes={2025: {FROM_CONTRACTS: (100,) * 4, AMERICAS: (60,) * 4}},
        labels=_LABELS,
        sums=_SUMS,
    )


@pytest.fixture
def selling_since_2025(poc2_earner: MakeEarner) -> CompanyFilings:
    """Revolution Medicines' form: no revenue line in 2024, a revenue of 100 a quarter in 2025."""
    return poc2_earner(
        {
            2024: {REVENUES: _NO_TOTAL, COSTS: (80,) * 4, OPERATING: (-80,) * 4},
            2025: {REVENUES: (100,) * 4, COSTS: (60,) * 4, OPERATING: (40,) * 4},
        },
        labels=_LABELS,
        sums=_SUMS,
    )


def test_the_words_on_revenue_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [[tool.name, tool.description, tool.schema, tool.strict] for tool in figure_specs(REVENUE)],
        sort_keys=True,
    )

    assert REVENUE.version == "1"
    assert hashlib.sha256(REVENUE.system.encode()).hexdigest() == _SYSTEM_HASH
    assert hashlib.sha256(told.encode()).hexdigest() == _TOOLS_HASH


def test_it_is_a_figure_a_run_can_ask_for_on_twenty_eight_companies() -> None:
    """Income tax's, with one that prints an excise tax and one whose total falls below zero."""
    picked = picked_for(["revenue"])
    added = set(picked) - set(picked_for(["income_tax"]))

    assert FIGURES["revenue"] is REVENUE and REVENUE.of_a_period
    assert len(picked) == 23 and len(set(picked + DRAWN)) == 28
    assert {company.name for company in added} == {"Altria", "Blackstone"}


def test_revenue_can_be_below_zero() -> None:
    """An investment firm's total of revenues is, in a quarter of losses (ADR 0153)."""
    assert not REVENUE.never_below_zero


@pytest.mark.parametrize(
    ("name", "is_one"),
    [
        (f"total revenues and other income {REVENUES.lower()}", True),
        (f"net sales {NET_SALES.lower()}", True),
        (f"revenue from contracts with customers {FROM_CONTRACTS.lower()}", True),
        ("total sales and revenues us-gaap:revenues", True),
        ("refining and marketing revenue us-gaap:refiningandmarketingrevenue", True),
        ("revenues us-gaap:regulatedandunregulatedoperatingrevenue", True),
        ("cost of sales us-gaap:costofgoodsandservicessold", False),
        ("costs of revenues us-gaap:costofrevenue", False),
        ("sales and marketing us-gaap:sellingandmarketingexpense", False),
        ("sales and marketing own:salesandmarketing", False),
        (f"excise taxes {EXCISE.lower()}", False),
        ("deferred revenue us-gaap:contractwithcustomerliabilitycurrent", False),
        ("gain on sales of businesses us-gaap:gainlossonsaleofbusiness", False),
        (
            "unrealized gains on securities "
            "us-gaap:othercomprehensiveincomeunrealizedholdinggainlossonsecurities"
            "arisingduringperiodnetoftax available-for-sale",
            False,
        ),
        ("securities us-gaap:availableforsalesecurities", False),
        (
            "revenue of discontinued operations "
            "us-gaap:disposalgroupincludingdiscontinuedoperationrevenue",
            False,
        ),
        ("operating income us-gaap:operatingincomeloss", False),
        ("other income own:otherincomeandgains", False),
    ],
)
def test_a_name_tells_money_earned_from_customers(name: str, is_one: bool) -> None:
    """And not a cost, a tax on sales, money still to be earned, or the sale of an asset."""
    assert speaks_of_revenue(name) is is_one


def test_the_opening_shows_the_statements_lines_and_no_segment_of_a_note(
    seller: CompanyFilings,
) -> None:
    """A note's revenue of one part of the world is a part of the figure, and is not listed."""
    desk = desk_of(seller, (REVENUE,))
    flows = desk.flows_of(REVENUE)

    opening = period_opening(REVENUE, desk.filings, flows.lines, flows.calendar, desk.tags, 12)

    tables, _, every_tag = opening.partition(TAGS_HEAD)

    assert f"| {REVENUES} | income statement | 115 | 115 | 115 | 115" in tables
    assert f"| {SALES} | income statement | 100 | 100 | 100 | 100" in tables
    # A note's line is listed where its tag is the whole revenue of a period.
    assert f"| {FROM_CONTRACTS} | note only | 100 | 100 | 100 | 100" in tables
    assert AMERICAS not in tables and OTHER not in tables and COSTS not in tables
    # A line no table shows is in the list of every tag (ADR 0151).
    assert f"| {AMERICAS} | period |" in every_tag and f"| {OTHER} | period |" in every_tag


def test_the_total_the_costs_are_taken_off_is_kept(seller: CompanyFilings) -> None:
    """115 a quarter and 460 a year, with the finance income and the other income in it."""
    judgement = _judge(seller, _row(REVENUES))

    assert judgement.kept and judgement.doubts == ()
    assert _values(judgement) == {115 * _MILLION, 460 * _MILLION}


def test_a_part_named_in_the_totals_place_is_refused(seller: CompanyFilings) -> None:
    """Sales of 100 are not the 115 the statement takes its costs off."""
    (refusal,) = _judge(seller, _row(SALES)).refusals

    assert "takes its costs off" in refusal and f"that is {REVENUES}" in refusal
    assert "2025-12-31" in refusal


def test_the_total_beside_a_part_of_it_is_refused(seller: CompanyFilings) -> None:
    """115 and the 100 inside it would be 215."""
    refusals = _judge(seller, _row(REVENUES, SALES)).refusals

    assert any(
        f"one report states both {REVENUES} and {SALES}, which the income statement adds into"
        in each
        for each in refusals
    )


def test_one_total_tagged_two_ways_is_read_from_whichever_a_report_states(
    poc2_earner: MakeEarner,
) -> None:
    """PulteGroup's form: the quarterly reports tag the total one way, the yearly one another.

    The quarterly reports add the second tag, stated by business, into the
    first, so a sum of a report says the first holds the second. No period
    reads both, and nothing counts twice: 100 a quarter and 400 a year.
    """
    filings = poc2_earner(
        {2025: {REVENUES: (100, 100, 100, None), COSTS: (60,) * 4, OPERATING: (40,) * 4}},
        parts={2025: {FROM_CONTRACTS: {"own:BusinessAxis=own:HomesMember": (90, 90, 90, None)}}},
        yearly={2025: {FROM_CONTRACTS: 400}},
        labels=_LABELS,
        sums={REVENUES: (FROM_CONTRACTS,), OPERATING: (REVENUES, f"-{COSTS}")},
    )
    reasons = {f"outside:{FROM_CONTRACTS}": "the yearly report's total of revenues"}

    judgement = _judge(filings, _row(REVENUES, FROM_CONTRACTS), reasons=reasons)

    assert tag_key(FROM_CONTRACTS) in held_by_sums(filings)[tag_key(REVENUES)]
    assert judgement.kept and judgement.refusals == ()
    assert _values(judgement) == {100 * _MILLION, 400 * _MILLION}


def test_a_turned_sign_is_refused(seller: CompanyFilings) -> None:
    """The sign is always a plus."""
    refusals = _judge(seller, _row(REVENUES, weight=-1)).refusals

    assert any(f"that is {REVENUES}" in each for each in refusals)


def test_a_notes_revenue_of_another_amount_is_refused(seller: CompanyFilings) -> None:
    """The revenue from contracts leaves the finance income out: 100 for 115."""
    reasons = {f"outside:{FROM_CONTRACTS}": "the note on revenue"}

    (refusal,) = _judge(seller, _row(FROM_CONTRACTS), reasons=reasons).refusals

    assert f"that is {REVENUES}" in refusal


def test_an_excise_tax_among_the_costs_is_not_taken_off(poc2_earner: MakeEarner) -> None:
    """Altria's form: 115 of revenue, and 15 of excise taxes among the costs below it."""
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
    less_the_tax = AgentRow(_FIGURE, RowKind.READ_ANY, (Term(REVENUES, 1), Term(EXCISE, -1)))

    as_printed = _judge(filings, _row(REVENUES))
    taken_off = _judge(filings, less_the_tax)

    assert as_printed.kept and _a_quarter(as_printed) == {115 * _MILLION}
    assert any(f"that is {REVENUES}" in each for each in taken_off.refusals)


def test_the_line_after_the_statements_own_deduction_is_the_figure(
    poc2_earner: MakeEarner,
) -> None:
    """Sales of 120 less excise taxes of 20: the costs are taken off the net sales of 100."""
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

    net = _judge(filings, _row(NET_SALES))
    before = _judge(filings, _row(GROSS_SALES))

    assert net.kept and _a_quarter(net) == {100 * _MILLION}
    assert any(f"that is {NET_SALES}" in each for each in before.refusals)


def test_revenues_printed_one_by_one_are_read_together(poc2_earner: MakeEarner) -> None:
    """70 and 30 are the revenue of 100; either alone is refused."""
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

    both = _judge(filings, _row(SALES, SERVICE, kind=RowKind.READ_ALL))
    one = _judge(filings, _row(SALES))

    assert both.kept and _a_quarter(both) == {100 * _MILLION}
    assert any(f"{SALES} + {SERVICE}" in each for each in one.refusals)


def test_a_revenue_below_zero_is_kept_as_printed(poc2_earner: MakeEarner) -> None:
    """Blackstone's first quarter of 2020: nothing is asked, and nothing is turned."""
    filings = poc2_earner(
        {
            2025: {
                REVENUES: (-30, 50, 50, 50),
                COSTS: (20,) * 4,
                OPERATING: (-50, 30, 30, 30),
            }
        },
        labels=_LABELS,
        sums=_SUMS,
    )

    judgement = _judge(filings, _row(REVENUES))

    assert judgement.kept and judgement.doubts == ()
    assert -30 * _MILLION in _a_quarter(judgement)


def test_a_year_without_a_revenue_line_is_zero(selling_since_2025: CompanyFilings) -> None:
    """Its income statements show the year and print no revenue: 'none' is kept unasked."""
    judgement = _judge(
        selling_since_2025, _none(until=date(2024, 12, 31)), _row(REVENUES, since=date(2025, 1, 1))
    )

    assert judgement.kept and judgement.doubts == ()
    assert judgement.periods is not None
    first, second = judgement.periods.years
    assert (first.state, first.value) == (DayState.NONE, 0)
    assert (second.state, second.value) == (DayState.READ, 400 * _MILLION)


def test_the_line_alone_leaves_the_year_without_revenue_empty(
    selling_since_2025: CompanyFilings,
) -> None:
    """Code never takes a missing amount for zero: the answer has to say 'none'."""
    refusals = _judge(selling_since_2025, _row(REVENUES)).refusals

    assert any("No amount for the fiscal years that end on 2024-12-31" in each for each in refusals)


def test_none_is_refused_where_a_report_states_a_revenue(seller: CompanyFilings) -> None:
    """And the total is named, not the first of its parts."""
    (refusal,) = _judge(seller, _none()).refusals

    assert "says 'none'" in refusal and f"states a revenue for them: {REVENUES}." in refusal


def test_none_is_asked_about_where_no_income_statement_shows_the_period(
    seller: CompanyFilings,
) -> None:
    """A quarter of 2019, which no saved report of the company shows."""
    unseen = DayRead(date(2019, 3, 31), DayState.NONE, 0)
    read = PeriodsRead(quarters=(unseen,), years=(), twelve_months=None)

    (doubt,) = none_unproven(seller, [], read)

    assert doubt.key == "zero" and not doubt.refused and "2019-03-31" in doubt.words


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    sales=st.integers(min_value=-200, max_value=500),
    other=st.integers(min_value=-200, max_value=200),
    costs=st.integers(min_value=0, max_value=500),
)
def test_only_the_amount_the_costs_are_taken_off_is_kept(
    poc2_earner: MakeEarner, sales: int, other: int, costs: int
) -> None:
    """Whatever the sales and the other income: the total is kept, and a part of it is not."""
    total = sales + other
    filings = poc2_earner(
        {
            2025: {
                SALES: (sales,) * 4,
                OTHER: (other,) * 4,
                REVENUES: (total,) * 4,
                COSTS: (costs,) * 4,
                OPERATING: (total - costs,) * 4,
            }
        },
        labels=_LABELS,
        sums={REVENUES: (SALES, OTHER), OPERATING: (REVENUES, f"-{COSTS}")},
    )

    right = _judge(filings, _row(REVENUES))
    part = _judge(filings, _row(SALES))

    assert right.kept and _a_quarter(right) == {total * _MILLION}
    # A part is kept only where it is the total, within what rounding moves.
    assert part.kept is (abs(other) <= 0.005 * abs(total))


def test_a_conversation_is_mended(
    tmp_path: Path, seller: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer names the sales alone, and is told which line the costs are taken off."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": SALES if turn == 1 else REVENUES, "sign": "+", "part": ""}],
                    "since": "",
                    "until": "",
                }
            ],
            "page_amounts": [],
            "not_stated": [],
            "reasons": [],
            "reason": "the income statement",
        }
        return Reply("", (ToolCall("call", SUBMIT, answer),), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))
    desk = desk_of(seller, (REVENUE,))

    outcome = work_figure(REVENUE, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert f"that is {REVENUES}" in sent[0]
