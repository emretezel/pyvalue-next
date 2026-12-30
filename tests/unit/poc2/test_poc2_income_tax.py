"""Tests for income tax, the line taken off pretax income (ADR 0148).

Its description (``pyvalue.poc2.income_tax``), its opening, its doubts
(``pyvalue.poc2.income_tax_doubts``) and a conversation on it with a
scripted model. No test makes a request.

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
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.income_tax import INCOME_TAX, speaks_of_income_tax
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer, DayState
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure

PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
CURRENT: str = "us-gaap:CurrentIncomeTaxExpenseBenefit"
DEFERRED: str = "us-gaap:DeferredIncomeTaxExpenseBenefit"
# ADP's tag for the tax of the business it no longer continues.
OF_DISCONTINUED: str = "us-gaap:DiscontinuedOperationTaxEffectOfDiscontinuedOperation"
NET: str = "us-gaap:ProfitLoss"
OPERATING: str = "us-gaap:OperatingIncomeLoss"
# The parts Yum! Brands states its tax by in its reports for 2016 and 2017.
_BY_OPERATIONS: str = "us-gaap:StatementOperatingActivitiesSegmentAxis=us-gaap:Segment"
CONTINUING: str = f"{_BY_OPERATIONS}ContinuingOperationsMember"
DISCONTINUED: str = f"{_BY_OPERATIONS}DiscontinuedOperationsMember"

type MakeEarner = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    PRETAX: "Income before income taxes",
    TAX: "(Provision for) benefit from taxes",
    CURRENT: "Current income taxes",
    DEFERRED: "Deferred income taxes",
    OF_DISCONTINUED: "Provision for income taxes",
    NET: "Net income",
    OPERATING: "Operating income",
}
_SUMS: dict[str, tuple[str, ...]] = {NET: (PRETAX, f"-{TAX}")}
_MILLION: int = 1_000_000
_FIGURE = INCOME_TAX.figure

# What the words sent to the model, and the forms of its tools, hash to.
_SYSTEM_HASH: str = "bd494e342e5ab8d2fe9e673fb172512f1a83fd76ce301b5bb450788de692571d"
_TOOLS_HASH: str = "a4278849df79ae12959f48828f695fba6cf776fef31be395732c6cb6178410a6"


def _row(
    *tags: str,
    weight: int = 1,
    part: str | None = None,
    kind: RowKind = RowKind.READ_ANY,
    since: date | None = None,
    until: date | None = None,
) -> AgentRow:
    terms = tuple(Term(tag, weight, part) for tag in tags)
    return AgentRow(_FIGURE, kind, terms, since=since, until=until)


def _none(until: date | None = None) -> AgentRow:
    return AgentRow(_FIGURE, RowKind.NOT_PRINTED, (), until=until)


def _judge(
    filings: CompanyFilings, *rows: AgentRow, reasons: Mapping[str, str] | None = None
) -> Judgement:
    desk = desk_of(filings, (INCOME_TAX,))
    return desk.judge(Answer(INCOME_TAX, rows), reasons or {}, Pages())


def _values(judgement: Judgement) -> set[int | None]:
    assert judgement.periods is not None
    return {each.value for each in (*judgement.periods.quarters, *judgement.periods.years)}


def _a_quarter(judgement: Judgement) -> set[int | None]:
    assert judgement.periods is not None
    return {each.value for each in judgement.periods.quarters}


@pytest.fixture
def taxed(poc2_earner: MakeEarner) -> CompanyFilings:
    """A company of 100 before a tax of 20, of which a note calls 5 deferred."""
    return poc2_earner(
        {2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (80,) * 4}},
        notes={2025: {DEFERRED: (5,) * 4}},
        labels=_LABELS,
        sums=_SUMS,
    )


@pytest.fixture
def untaxed_at_first(poc2_earner: MakeEarner) -> CompanyFilings:
    """Revolution Medicines' form: a loss of 100 and no tax line in 2024, a tax of 20 in 2025."""
    return poc2_earner(
        {
            2024: {PRETAX: (-100,) * 4, NET: (-100,) * 4},
            2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (80,) * 4},
        },
        labels=_LABELS,
        sums=_SUMS,
    )


def test_the_words_on_income_tax_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(INCOME_TAX)
        ],
        sort_keys=True,
    )

    assert INCOME_TAX.version == "2"
    assert hashlib.sha256(INCOME_TAX.system.encode()).hexdigest() == _SYSTEM_HASH
    assert hashlib.sha256(told.encode()).hexdigest() == _TOOLS_HASH


def test_it_is_a_figure_a_run_can_ask_for_on_twenty_six_companies() -> None:
    """Pretax income's, with the two the one standard tag does not reach."""
    picked = picked_for(["income_tax"])
    added = set(picked) - set(picked_for(["pretax_income"]))

    assert FIGURES["income_tax"] is INCOME_TAX and INCOME_TAX.of_a_period
    assert len(picked) == 21 and len(set(picked + DRAWN)) == 26
    assert {company.name for company in added} == {"Yum! Brands", "Revolution Medicines"}


@pytest.mark.parametrize(
    ("name", "is_one"),
    [
        (f"provision for income taxes {TAX.lower()}", True),
        # HP's and S&P Global's names leave the word 'income' out or turn it.
        (f"(provision for) benefit from taxes {TAX.lower()}", True),
        ("provision for taxes on income own:taxprovision", True),
        (f"income before income taxes {PRETAX.lower()}", False),
        (f"provision for income taxes {OF_DISCONTINUED.lower()}", False),
        (
            "equity earnings, net of income tax "
            "us-gaap:incomelossfromequitymethodinvestmentsnetoftax",
            False,
        ),
        ("taxes other than on income us-gaap:taxesother", False),
        (
            "income taxes related to other comprehensive income items "
            "us-gaap:othercomprehensiveincomelosstax",
            False,
        ),
        (f"income tax provision {TAX.lower()}[{DISCONTINUED.lower()}]", False),
        (f"income tax provision {TAX.lower()}[{CONTINUING.lower()}]", True),
    ],
)
def test_a_name_tells_the_tax_of_the_periods_profit(name: str, is_one: bool) -> None:
    """And not a profit before or after the tax, nor the tax of something else."""
    assert speaks_of_income_tax(name) is is_one


def test_the_opening_shows_the_statements_line_and_no_part_of_it(taxed: CompanyFilings) -> None:
    """A note's deferred tax is a part of the figure, and is not listed."""
    desk = desk_of(taxed, (INCOME_TAX,))
    flows = desk.flows_of(INCOME_TAX)

    opening = period_opening(INCOME_TAX, desk.filings, flows.lines, flows.calendar, desk.tags, 12)

    tables, _, every_tag = opening.partition(TAGS_HEAD)

    assert f"| {TAX} | income statement | 20 | 20 | 20 | 20" in tables
    assert DEFERRED not in tables and PRETAX not in tables
    # A line no table shows is in the list of every tag (ADR 0151).
    assert f"| {DEFERRED} | period |" in every_tag and f"| {PRETAX} | period |" in every_tag


def test_the_line_taken_off_the_pretax_income_is_kept(taxed: CompanyFilings) -> None:
    """20 a quarter and 80 a year, above zero though the page calls it a benefit."""
    judgement = _judge(taxed, _row(TAX))

    assert judgement.kept and judgement.doubts == ()
    assert _values(judgement) == {20 * _MILLION, 80 * _MILLION}


def test_a_turned_sign_is_refused(taxed: CompanyFilings) -> None:
    """The printed name turns the sign on the page, not in the amount."""
    (refusal,) = _judge(taxed, _row(TAX, weight=-1)).refusals

    assert "takes off its income before income taxes" in refusal and TAX in refusal


def test_a_part_of_the_tax_is_refused(taxed: CompanyFilings) -> None:
    """The note's deferred 5 is not the 20 the statement takes off."""
    reasons = {f"outside:{DEFERRED}": "the note on income taxes"}

    (refusal,) = _judge(taxed, _row(DEFERRED), reasons=reasons).refusals

    assert f"that is {TAX}" in refusal and "2025-12-31" in refusal


def test_the_tax_of_a_discontinued_business_is_refused(poc2_earner: MakeEarner) -> None:
    """ADP prints a second 'Provision for income taxes', of the business it sold."""
    filings = poc2_earner(
        {
            2025: {
                PRETAX: (100,) * 4,
                TAX: (20,) * 4,
                OF_DISCONTINUED: (3,) * 4,
                NET: (80,) * 4,
            }
        },
        labels=_LABELS,
        sums=_SUMS,
    )
    desk = desk_of(filings, (INCOME_TAX,))
    flows = desk.flows_of(INCOME_TAX)

    opening = period_opening(INCOME_TAX, desk.filings, flows.lines, flows.calendar, desk.tags, 12)

    assert OF_DISCONTINUED not in opening.partition(TAGS_HEAD)[0]
    assert _judge(filings, _row(TAX)).kept
    assert any(f"that is {TAX}" in each for each in _judge(filings, _row(OF_DISCONTINUED)).refusals)


def test_a_current_and_a_deferred_tax_printed_apart_are_read_together(
    poc2_earner: MakeEarner,
) -> None:
    """12 and 8 are the tax of 20; either alone is refused."""
    filings = poc2_earner(
        {2025: {PRETAX: (100,) * 4, CURRENT: (12,) * 4, DEFERRED: (8,) * 4, NET: (80,) * 4}},
        labels=_LABELS,
        sums={NET: (PRETAX, f"-{CURRENT}", f"-{DEFERRED}")},
    )

    both = _judge(filings, _row(CURRENT, DEFERRED, kind=RowKind.READ_ALL))
    one = _judge(filings, _row(CURRENT))

    assert both.kept and _a_quarter(both) == {20 * _MILLION}
    assert any(f"{CURRENT} + {DEFERRED}" in each for each in one.refusals)


def test_a_year_without_a_tax_line_is_zero_where_the_sum_shows_it(
    untaxed_at_first: CompanyFilings,
) -> None:
    """A loss of 100 before tax and a net loss of 100: 'none' is kept, and nothing is asked."""
    judgement = _judge(
        untaxed_at_first, _none(until=date(2024, 12, 31)), _row(TAX, since=date(2025, 1, 1))
    )

    assert judgement.kept and judgement.doubts == ()
    assert judgement.periods is not None
    first, second = judgement.periods.years
    assert (first.state, first.value) == (DayState.NONE, 0)
    assert (second.state, second.value) == (DayState.READ, 80 * _MILLION)


def test_the_line_alone_leaves_the_untaxed_year_empty(untaxed_at_first: CompanyFilings) -> None:
    """Code never takes a missing amount for zero: the answer has to say 'none'."""
    refusals = _judge(untaxed_at_first, _row(TAX)).refusals

    assert any("No amount for the fiscal years that end on 2024-12-31" in each for each in refusals)


def test_none_is_refused_where_a_report_states_a_tax(taxed: CompanyFilings) -> None:
    """Also for one quarter of a year, and whatever the tax is."""
    (refusal,) = _judge(taxed, _none()).refusals

    assert "says 'none'" in refusal and f"states an income tax for them: {TAX}" in refusal


def test_none_is_asked_about_where_no_sum_shows_it(poc2_earner: MakeEarner) -> None:
    """A statement without a line before tax has no sum that could show the tax to be zero."""
    filings = poc2_earner(
        {
            2024: {OPERATING: (-100,) * 4, NET: (-100,) * 4},
            2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (80,) * 4},
        },
        labels=_LABELS,
        sums=_SUMS,
    )
    rows = (_none(until=date(2024, 12, 31)), _row(TAX, since=date(2025, 1, 1)))

    asked = _judge(filings, *rows)
    answered = _judge(filings, *rows, reasons={"zero": "the statement prints no tax line"})

    assert not asked.kept and not asked.refusals
    assert [doubt.key for doubt in asked.unanswered] == ["zero"]
    assert "2024-12-31" in asked.unanswered[0].words
    assert answered.kept


def test_a_tax_stated_by_a_part_only_is_read_from_that_part(poc2_earner: MakeEarner) -> None:
    """Yum! Brands in 2016: 20 of the continuing operations, beside 5 of what it spun off."""
    filings = poc2_earner(
        {
            2024: {PRETAX: (100,) * 4, NET: (80,) * 4},
            2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (80,) * 4},
        },
        parts={2024: {TAX: {CONTINUING: (20,) * 4, DISCONTINUED: (5,) * 4}}},
        labels=_LABELS,
        sums=_SUMS,
    )
    desk = desk_of(filings, (INCOME_TAX,))
    flows = desk.flows_of(INCOME_TAX)

    opening = period_opening(INCOME_TAX, desk.filings, flows.lines, flows.calendar, desk.tags, 12)
    judgement = _judge(
        filings,
        _row(TAX, part=CONTINUING, until=date(2024, 12, 31)),
        _row(TAX, since=date(2025, 1, 1)),
    )

    assert f"{TAX}[{CONTINUING}] | income statement, by part" in opening
    assert DISCONTINUED not in opening.partition(TAGS_HEAD)[0]
    assert judgement.kept and _a_quarter(judgement) == {20 * _MILLION}
    # 'none' is no way round the part: a report states a tax for the year.
    (refusal,) = _judge(
        filings, _none(until=date(2024, 12, 31)), _row(TAX, since=date(2025, 1, 1))
    ).refusals
    assert CONTINUING in refusal


@pytest.mark.regression
def test_a_line_named_whole_and_by_a_part_is_read_and_refused(poc2_earner: MakeEarner) -> None:
    """Yum! Brands' report for 2018 states both: 40 for 20.

    Putting a quarter's two stretches on one basis sorted the lines of a
    stretch, and could not hold the line of the whole against a part's.
    """
    filings = poc2_earner(
        {2025: {PRETAX: (100,) * 4, TAX: (20,) * 4, NET: (80,) * 4}},
        parts={2025: {TAX: {CONTINUING: (20,) * 4}}},
        labels=_LABELS,
        sums=_SUMS,
    )
    both = AgentRow(_FIGURE, RowKind.READ_ANY, (Term(TAX, 1), Term(TAX, 1, CONTINUING)))

    judgement = _judge(filings, both)

    assert 40 * _MILLION in _a_quarter(judgement)
    assert any(f"that is {TAX}. Name it alone" in each for each in judgement.refusals)


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    pretax=st.integers(min_value=-500, max_value=500),
    tax=st.integers(min_value=-200, max_value=200),
    other=st.integers(min_value=-200, max_value=200),
)
def test_only_the_amount_the_sum_takes_off_is_kept(
    poc2_earner: MakeEarner, pretax: int, tax: int, other: int
) -> None:
    """Whatever the profit and the tax: the line taken off is kept, and another amount is not."""
    filings = poc2_earner(
        {2025: {PRETAX: (pretax,) * 4, TAX: (tax,) * 4, NET: (pretax - tax,) * 4}},
        notes={2025: {DEFERRED: (other,) * 4}},
        labels=_LABELS,
        sums=_SUMS,
    )
    reasons = {f"outside:{DEFERRED}": "a note"}

    right = _judge(filings, _row(TAX))
    turned = _judge(filings, _row(TAX, weight=-1))
    wrong = _judge(filings, _row(DEFERRED), reasons=reasons)

    assert right.kept and _a_quarter(right) == {tax * _MILLION}
    assert turned.kept is (tax == 0)
    assert wrong.kept is (other == tax)


def test_a_conversation_is_mended(
    tmp_path: Path, taxed: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer turns the sign, and is told which line the statement takes off."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": TAX, "sign": "-" if turn == 1 else "+", "part": ""}],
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
    desk = desk_of(taxed, (INCOME_TAX,))

    outcome = work_figure(INCOME_TAX, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert f"that is {TAX}" in sent[0]
