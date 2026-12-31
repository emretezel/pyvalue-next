"""Tests for net income, the group's as printed (ADR 0155).

Its description (``pyvalue.poc2.net_income``), its opening, its doubts
(``pyvalue.poc2.net_income_doubts``) and a conversation on it with a
scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.net_income import NET_INCOME, speaks_of_net_income
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure

PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
CONTINUING: str = "us-gaap:IncomeLossFromContinuingOperations"
SOLD: str = "us-gaap:IncomeLossFromDiscontinuedOperationsNetOfTax"
GROUP: str = "us-gaap:ProfitLoss"
OUTSIDE: str = "us-gaap:NetIncomeLossAttributableToNoncontrollingInterest"
PARENT: str = "us-gaap:NetIncomeLoss"
PREFERRED: str = "us-gaap:PreferredStockDividendsIncomeStatementImpact"
COMMON: str = "us-gaap:NetIncomeLossAvailableToCommonStockholdersBasic"

type MakeEarner = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    PRETAX: "Income before income taxes",
    TAX: "Income taxes",
    CONTINUING: "Income from continuing operations",
    SOLD: "Loss of a sold business",
    GROUP: "Net income",
    OUTSIDE: "Net income attributable to noncontrolling interests",
    PARENT: "Net income attributable to Alpha",
    PREFERRED: "Preferred dividends",
    COMMON: "Net income available to common shareholders",
}
_AFTER_TAX: tuple[str, ...] = (PRETAX, f"-{TAX}")
_MILLION: int = 1_000_000
_FIGURE = NET_INCOME.figure

# What the words sent to the model, and the forms of its tools, hash to.
_SYSTEM_HASH: str = "fd1293d0ef041866615a34360088672e8a757c3d3b83e4f7723a575c18ba00d3"
_TOOLS_HASH: str = "8f0fc94635d14fe77034d47430a8b3b9b0dde1665b707354f2299216c4d06224"


def _row(*tags: str, weight: int = 1, kind: RowKind = RowKind.READ_ANY) -> AgentRow:
    return AgentRow(_FIGURE, kind, tuple(Term(tag, weight, None) for tag in tags))


def _judge(
    filings: CompanyFilings, *rows: AgentRow, reasons: Mapping[str, str] | None = None
) -> Judgement:
    desk = desk_of(filings, (NET_INCOME,))
    return desk.judge(Answer(NET_INCOME, rows), reasons or {}, Pages())


def _a_quarter(judgement: Judgement) -> set[int | None]:
    assert judgement.periods is not None
    return {each.value for each in judgement.periods.quarters}


def _a_year(judgement: Judgement) -> set[int | None]:
    assert judgement.periods is not None
    return {each.value for each in judgement.periods.years}


@pytest.fixture
def owned_with_others(poc2_earner: MakeEarner) -> CompanyFilings:
    """A group that earns 14 a quarter, of which 1 belongs to outside owners."""
    return poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                GROUP: (14,) * 4,
                OUTSIDE: (1,) * 4,
                PARENT: (13,) * 4,
            }
        },
        labels=_LABELS,
        sums={GROUP: _AFTER_TAX, PARENT: (GROUP, f"-{OUTSIDE}")},
    )


@pytest.fixture
def owned_alone(poc2_earner: MakeEarner) -> CompanyFilings:
    """A company with no outside owners: one net income of 14, tagged as the parent's."""
    return poc2_earner(
        {2025: {PRETAX: (18,) * 4, TAX: (4,) * 4, PARENT: (14,) * 4}},
        labels=_LABELS | {PARENT: "Net income"},
        sums={PARENT: _AFTER_TAX},
    )


@pytest.fixture
def sold_a_business(poc2_earner: MakeEarner) -> CompanyFilings:
    """14 a quarter from the continuing business and a loss of 20 on the one it sold."""
    return poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                CONTINUING: (14,) * 4,
                SOLD: (-20,) * 4,
                PARENT: (-6,) * 4,
            }
        },
        labels=_LABELS | {PARENT: "Net income (loss)"},
        sums={CONTINUING: _AFTER_TAX, PARENT: (CONTINUING, SOLD)},
    )


def test_the_words_on_net_income_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(NET_INCOME)
        ],
        sort_keys=True,
    )

    assert NET_INCOME.version == "1"
    assert hashlib.sha256(NET_INCOME.system.encode()).hexdigest() == _SYSTEM_HASH
    assert hashlib.sha256(told.encode()).hexdigest() == _TOOLS_HASH


def test_it_is_a_figure_a_run_can_ask_for_on_the_companies_of_operating_cash_flow() -> None:
    """Thirty: those of revenue, and the two added for operating cash flow (ADR 0158).

    Gates 6 and 7 divide the cash by the net income, so a company one figure
    is read on and the other is not would have neither gate.
    """
    picked = picked_for(["net_income"])

    assert FIGURES["net_income"] is NET_INCOME and NET_INCOME.of_a_period
    assert picked == picked_for(["operating_cash_flow"])
    assert picked[:23] == picked_for(["revenue"])
    assert [company.name for company in picked[23:]] == ["T-Mobile", "Archer-Daniels-Midland"]
    assert len(set(picked + DRAWN)) == 30


def test_net_income_can_be_below_zero() -> None:
    """A loss is what gate 10 looks for."""
    assert not NET_INCOME.never_below_zero


@pytest.mark.parametrize(
    ("name", "is_one"),
    [
        (f"net income {GROUP.lower()}", True),
        (f"net earnings attributable to alpha {PARENT.lower()}", True),
        (f"net loss {PARENT.lower()}", True),
        (f"net (loss) income {PARENT.lower()}", True),
        # Monster Beverage's one line.
        (f"net income {COMMON.lower()}", True),
        # Caterpillar's name speaks of no net income; its tag does.
        (f"profit of consolidated and affiliated companies {GROUP.lower()}", True),
        (f"net income attributable to noncontrolling interests {OUTSIDE.lower()}", False),
        (
            "net income attributable to non-controlling interests in consolidated entities "
            "us-gaap:incomelossattributabletononcontrollinginterest",
            False,
        ),
        ("net income per share us-gaap:earningspersharebasic", False),
        ("comprehensive net income us-gaap:comprehensiveincomenetoftax", False),
        (f"net income from discontinued operations {SOLD.lower()}", False),
        (f"income before income taxes {PRETAX.lower()}", False),
        ("net loss on the sale of a business own:lossonsale", False),
        (
            "equity in net income of affiliates us-gaap:incomelossfromequitymethodinvestments",
            False,
        ),
        ("net income tax expense own:taxexpense", False),
        (
            "net income allocated to participating securities "
            "us-gaap:participatingsecuritiesdistributedandundistributedearningslossbasic",
            False,
        ),
    ],
)
def test_a_name_tells_a_profit_of_the_period_after_tax(name: str, is_one: bool) -> None:
    """And not a part an owner is given, an amount by share, or a gain on one thing."""
    assert speaks_of_net_income(name) is is_one


def test_the_opening_shows_the_net_incomes_and_not_the_outside_owners_part(
    owned_with_others: CompanyFilings,
) -> None:
    """The group's line and the parent's are shown; the part taken off is in the list of tags."""
    desk = desk_of(owned_with_others, (NET_INCOME,))
    flows = desk.flows_of(NET_INCOME)

    opening = period_opening(NET_INCOME, desk.filings, flows.lines, flows.calendar, desk.tags, 12)

    tables, _, every_tag = opening.partition(TAGS_HEAD)

    assert f"| {GROUP} | income statement | 14 | 14 | 14 | 14" in tables
    assert f"| {PARENT} | income statement | 13 | 13 | 13 | 13" in tables
    assert OUTSIDE not in tables and PRETAX not in tables
    assert f"| {OUTSIDE} | period |" in every_tag


def test_a_profit_called_continuing_is_not_shown_where_only_its_name_says_so(
    sold_a_business: CompanyFilings,
) -> None:
    """The line before the sold business is no net income; the one after it is."""
    desk = desk_of(sold_a_business, (NET_INCOME,))
    flows = desk.flows_of(NET_INCOME)

    opening = period_opening(NET_INCOME, desk.filings, flows.lines, flows.calendar, desk.tags, 12)

    tables = opening.partition(TAGS_HEAD)[0]

    assert f"| {PARENT} | income statement | -6 | -6 | -6 | -6" in tables
    assert CONTINUING not in tables and SOLD not in tables


def test_the_groups_net_income_is_kept(owned_with_others: CompanyFilings) -> None:
    """14 a quarter and 56 a year, with the outside owners' part in it."""
    judgement = _judge(owned_with_others, _row(GROUP))

    assert judgement.kept and judgement.doubts == ()
    assert _a_quarter(judgement) == {14 * _MILLION} and _a_year(judgement) == {56 * _MILLION}


def test_the_shareholders_part_is_refused_where_outside_owners_have_a_part(
    owned_with_others: CompanyFilings,
) -> None:
    """13 is not the 14 of the group, and code names the line above it."""
    (refusal,) = _judge(owned_with_others, _row(PARENT)).refusals

    assert f"that is {GROUP}" in refusal and "taken off for an owner" in refusal
    assert "2025-12-31" in refusal


def test_the_two_named_together_are_refused(owned_with_others: CompanyFilings) -> None:
    """14 and 13 would be added up to 27."""
    judgement = _judge(owned_with_others, _row(GROUP, PARENT))

    assert not judgement.kept and judgement.refusals


def test_the_one_net_income_of_a_company_owned_alone_is_kept_whatever_its_tag(
    owned_alone: CompanyFilings,
) -> None:
    """McDonald's form: the tag is the parent's, and the line is the statement's only profit."""
    judgement = _judge(owned_alone, _row(PARENT))

    assert judgement.kept and judgement.doubts == ()
    assert _a_quarter(judgement) == {14 * _MILLION}


def test_a_loss_on_a_sold_business_makes_a_loss(sold_a_business: CompanyFilings) -> None:
    """As printed: 14 and a loss of 20 are 6 below zero, kept with no question."""
    judgement = _judge(sold_a_business, _row(PARENT))

    assert judgement.kept and judgement.doubts == ()
    assert _a_quarter(judgement) == {-6 * _MILLION} and _a_year(judgement) == {-24 * _MILLION}


def test_the_profit_of_the_continuing_business_is_refused(
    sold_a_business: CompanyFilings,
) -> None:
    """14 leaves the sold business out."""
    refusals = _judge(sold_a_business, _row(CONTINUING)).refusals

    assert any(f"that is {PARENT}" in each for each in refusals)


def test_the_income_left_to_common_shareholders_is_refused(poc2_earner: MakeEarner) -> None:
    """14 of net income, of which 2 are preferred dividends: 12 is not the figure."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (18,) * 4,
                TAX: (4,) * 4,
                PARENT: (14,) * 4,
                PREFERRED: (2,) * 4,
                COMMON: (12,) * 4,
            }
        },
        labels=_LABELS | {PARENT: "Net income"},
        sums={PARENT: _AFTER_TAX, COMMON: (PARENT, f"-{PREFERRED}")},
    )

    assert _judge(filings, _row(PARENT)).kept
    assert any(f"that is {PARENT}" in each for each in _judge(filings, _row(COMMON)).refusals)


def test_a_statement_whose_one_line_is_tagged_as_left_to_common_shareholders_is_read_from_it(
    poc2_earner: MakeEarner,
) -> None:
    """Monster Beverage's form: go by the printed name, not by the tag's."""
    filings = poc2_earner(
        {2025: {PRETAX: (18,) * 4, TAX: (4,) * 4, COMMON: (14,) * 4}},
        labels=_LABELS | {COMMON: "Net income"},
        sums={COMMON: _AFTER_TAX},
    )

    judgement = _judge(filings, _row(COMMON))

    assert judgement.kept and _a_quarter(judgement) == {14 * _MILLION}


def test_a_turned_sign_is_refused(owned_with_others: CompanyFilings) -> None:
    """A loss is below zero in the amount, whatever the page calls the line."""
    (refusal,) = _judge(owned_with_others, _row(GROUP, weight=-1)).refusals

    assert f"that is {GROUP}" in refusal


def test_none_is_refused(owned_with_others: CompanyFilings) -> None:
    """Every income statement prints a net income."""
    none = AgentRow(_FIGURE, RowKind.NOT_PRINTED, ())

    (refusal,) = _judge(owned_with_others, none).refusals

    assert "says 'none'" in refusal and "Every income statement prints a net income" in refusal


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    pretax=st.integers(min_value=-500, max_value=500),
    tax=st.integers(min_value=-200, max_value=200),
    outside=st.integers(min_value=-50, max_value=50),
)
def test_only_the_amount_before_the_outside_owners_part_is_kept(
    poc2_earner: MakeEarner, pretax: int, tax: int, outside: int
) -> None:
    """Whatever the profit, its sign and the part taken off: the group's line is kept.

    The part of the company's own shareholders is kept only where it is the
    same amount, printed rounded, and a turned sign only on a profit of
    zero.
    """
    group = pretax - tax
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (pretax,) * 4,
                TAX: (tax,) * 4,
                GROUP: (group,) * 4,
                OUTSIDE: (outside,) * 4,
                PARENT: (group - outside,) * 4,
            }
        },
        labels=_LABELS,
        sums={GROUP: _AFTER_TAX, PARENT: (GROUP, f"-{OUTSIDE}")},
    )

    right = _judge(filings, _row(GROUP))
    turned = _judge(filings, _row(GROUP, weight=-1))
    parents = _judge(filings, _row(PARENT))

    assert right.kept and _a_quarter(right) == {group * _MILLION}
    assert turned.kept is (group == 0)
    assert parents.kept is (abs(outside) <= 0.005 * abs(group))


def test_a_conversation_is_mended(
    tmp_path: Path, owned_with_others: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer names the shareholders' part, and is told the line above it."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": PARENT if turn == 1 else GROUP, "sign": "+", "part": ""}],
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
    desk = desk_of(owned_with_others, (NET_INCOME,))

    outcome = work_figure(NET_INCOME, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert f"that is {GROUP}" in sent[0]
