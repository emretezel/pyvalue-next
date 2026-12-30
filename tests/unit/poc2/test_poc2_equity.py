"""Tests for equity, the second trial's figure of the owners' side (ADR 0144).

Its description (``pyvalue.poc2.equity.EQUITY``): the names that tell its
lines, what its opening shows, its doubts, among them the balance sheet's own
sum, and a conversation on it with a scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import ADDED_FOR_EQUITY, DRAWN, picked_for
from pyvalue.poc2.equity import EQUITY, OWNERS, speaks_of_an_interest
from pyvalue.poc2.figures import FIGURES, TOTAL_DEBT
from pyvalue.poc2.judgement import Judgement, judge
from pyvalue.poc2.parts import amounts_on
from pyvalue.poc2.prompt import figure_opening
from pyvalue.poc2.reading import Answer
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure

PARENT: str = "us-gaap:StockholdersEquity"
GROUP: str = "us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
MINORITY: str = "us-gaap:MinorityInterest"
REDEEMABLE: str = "us-gaap:RedeemableNoncontrollingInterestEquityCarryingAmount"
PREFERRED: str = "us-gaap:TemporaryEquityCarryingAmountAttributableToParent"
IN_LIABILITIES: str = "us-gaap:PreferredStockValue"
EARNINGS: str = "us-gaap:RetainedEarningsAccumulatedDeficit"
LIABILITIES: str = "us-gaap:Liabilities"
TOTAL_ASSETS: str = "us-gaap:Assets"
FOOT: str = "us-gaap:LiabilitiesAndStockholdersEquity"
RETAINED: str = "us-gaap:StatementEquityComponentsAxis=us-gaap:RetainedEarningsMember"

type MakeCompany = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    PARENT: "Total shareholders' equity",
    GROUP: "Total equity",
    MINORITY: "Noncontrolling interests",
    REDEEMABLE: "Redeemable noncontrolling interests",
    PREFERRED: "Convertible preferred stock",
    IN_LIABILITIES: "Mandatorily redeemable preferred stock",
}
_SUMS: dict[str, tuple[str, ...]] = {
    FOOT: (LIABILITIES, REDEEMABLE, PREFERRED, GROUP),
    GROUP: (PARENT, MINORITY),
    PARENT: (EARNINGS,),
    LIABILITIES: (IN_LIABILITIES,),
}


def _company(make: MakeCompany, **changed: int | None) -> CompanyFilings:
    """The example of ADR 0144, the same on every day of 2025; an amount of None is not stated."""
    amounts: dict[str, int | None] = {
        "parent": 100,
        "minority": 10,
        "redeemable": 5,
        "preferred": 8,
        "liabilities": 177,
        **changed,
    }
    parent, minority = amounts["parent"] or 0, amounts["minority"] or 0
    beside = (amounts["redeemable"] or 0) + (amounts["preferred"] or 0)
    foot = 177 + parent + minority + beside
    sheet = {
        PARENT: parent,
        GROUP: parent + minority,
        MINORITY: amounts["minority"],
        REDEEMABLE: amounts["redeemable"],
        PREFERRED: amounts["preferred"],
        IN_LIABILITIES: 20,
        EARNINGS: parent,
        LIABILITIES: amounts["liabilities"],
        TOTAL_ASSETS: foot,
        FOOT: foot,
    }
    return make(
        {2025: {tag: (value,) * 4 for tag, value in sheet.items()}},
        # Retained earnings are more than the whole: the shares bought back are below zero.
        parts={2025: {PARENT: {RETAINED: (900,) * 4}}},
        labels=_LABELS,
        sums=_SUMS,
    )


@pytest.fixture
def alpha(poc2_company: MakeCompany) -> CompanyFilings:
    """Assets 300, liabilities 177, equity 110, and 5 and 8 between the two."""
    return _company(poc2_company)


def _judge(filings: CompanyFilings, *tags: str) -> Judgement:
    desk = desk_of(filings)
    terms = tuple(Term(tag, 1) for tag in tags)
    answer = Answer(EQUITY, (AgentRow(EQUITY.figure, RowKind.READ_ANY, terms),))
    return judge(desk.filings, desk.listed(EQUITY), desk.days, answer, {}, Pages())


def _keys(judgement: Judgement) -> set[str]:
    return {doubt.key for doubt in judgement.doubts}


def _off_balance(judgement: Judgement) -> tuple[str, ...]:
    """The refusals of equity that is not total assets less total liabilities."""
    said = "is not total assets less total liabilities"
    return tuple(each for each in judgement.refusals if said in each)


def test_the_words_on_equity_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [[tool.name, tool.description, tool.schema, tool.strict] for tool in figure_specs(EQUITY)],
        sort_keys=True,
    )

    assert EQUITY.version == "5"
    assert (
        hashlib.sha256(EQUITY.system.encode()).hexdigest()
        == "241c0770bfb63b230de56d4f44c387b44bc8bf61a99c7648d13bdf0bfb952f65"
    )
    assert (
        hashlib.sha256(told.encode()).hexdigest()
        == "a0dc9ab9eeaa434418b0f972191b2ae9af54e57b84c37922de7ddbb6984ba08f"
    )


def test_equity_is_a_figure_a_run_can_ask_for_on_twenty_two_companies() -> None:
    """The twenty of cash with Coherent and S&P Global, of which seventeen are picked."""
    assert FIGURES["total_equity"] is EQUITY and EQUITY.place is OWNERS
    assert picked_for(["total_equity"]) == picked_for(["cash"]) + ADDED_FOR_EQUITY
    assert len(picked_for(["total_equity"])) == 17
    assert len(picked_for(["total_equity"]) + DRAWN) == 22


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("noncontrolling interests us-gaap:minorityinterest", True),
        ("convertible preferred stock", True),
        ("us-gaap:temporaryequitycarryingamountattributabletoparent", True),
        ("contingently redeemable noncontrolling interest", True),
        ("total equity " + GROUP.lower(), False),
        ("floating rate capital debt ntrs:trustpreferredsecurities", False),
        ("total liabilities, redeemable noncontrolling interests and equity", False),
        ("preferred stock, liquidation preference", False),
        ("dividends payable on preferred stock", False),
        ("retained earnings", False),
    ],
)
def test_what_speaks_of_an_interest_a_total_may_leave_out(name: str, expected: bool) -> None:
    """Minority interests and preferred stock: no total, no debt, no number about the stock."""
    assert speaks_of_an_interest(name) is expected


def test_the_opening_shows_equity_and_the_two_sums_to_check_by(alpha: CompanyFilings) -> None:
    """Not what equity is made of, and not preferred stock among the liabilities' own lines."""
    desk = desk_of(alpha)

    opening = figure_opening(EQUITY, desk.filings, desk.listed(EQUITY), desk.days, desk.tags, 12)
    tables, _, every_tag = opening.partition(TAGS_HEAD)

    for tag in (PARENT, GROUP, MINORITY, REDEEMABLE, PREFERRED, TOTAL_ASSETS, LIABILITIES):
        assert tables.count(f"| {tag} | balance sheet |") == 1
    assert EARNINGS not in tables and FOOT not in tables
    # What no table shows is in the list of every tag (ADR 0151).
    assert f"| {EARNINGS} | day |" in every_tag and f"| {FOOT} | day |" in every_tag


def test_the_total_with_what_stands_beside_it_is_kept(alpha: CompanyFilings) -> None:
    """110 + 5 + 8 is 300 less 177; retained earnings above the whole are not asked about."""
    judgement = _judge(alpha, GROUP, REDEEMABLE, PREFERRED)

    assert judgement.kept and judgement.doubts == ()
    assert {each.value for each in judgement.days} == {123_000_000}


def test_a_line_left_out_is_asked_about_by_its_name_and_refused_by_the_balance(
    alpha: CompanyFilings,
) -> None:
    """The preferred stock is missing: 115 where the balance sheet leaves 123."""
    judgement = _judge(alpha, GROUP, REDEEMABLE)

    assert not judgement.kept
    assert _keys(judgement) == {f"unnamed:{PREFERRED}"}
    (balance,) = _off_balance(judgement)
    assert "leaves 123 million: 8 million is missing" in balance


def test_the_parents_total_alone_lacks_the_minority_shareholders(alpha: CompanyFilings) -> None:
    """113 for 123: the group's total holds the parent's, so the line it adds is asked about."""
    judgement = _judge(alpha, PARENT, REDEEMABLE, PREFERRED)

    assert _keys(judgement) == {f"unnamed:{MINORITY}"} and _off_balance(judgement)


def test_two_totals_are_refused_also_where_no_sum_says_how_they_add_up(
    alpha: CompanyFilings, poc2_company: MakeCompany
) -> None:
    """Nine of twenty companies state both; PayPal's reports do not say how they add up."""
    no_sum = poc2_company(
        {
            2025: {
                PARENT: (100,) * 4,
                GROUP: (104,) * 4,
                LIABILITIES: (196,) * 4,
                TOTAL_ASSETS: (300,) * 4,
            }
        },
        labels=_LABELS,
    )

    assert _judge(alpha, GROUP, PARENT, REDEEMABLE, PREFERRED).refusals
    doubled = _judge(no_sum, GROUP, PARENT)
    (refusal,) = doubled.refusals
    assert "100 million is too much" in refusal


def test_a_company_without_a_sum_of_its_liabilities_is_asked_by_the_name(
    poc2_company: MakeCompany,
) -> None:
    """Sempra: nothing to check the amount by, and the line beside equity still asked about."""
    filings = _company(poc2_company, liabilities=None)

    assert _judge(filings, GROUP, REDEEMABLE, PREFERRED).kept
    assert _keys(_judge(filings, GROUP, PREFERRED)) == {f"unnamed:{REDEEMABLE}"}


def test_preferred_stock_among_the_liabilities_is_no_equity(alpha: CompanyFilings) -> None:
    """It is not asked about, and named it is refused: 20 more than the balance leaves."""
    assert f"unnamed:{IN_LIABILITIES}" not in _keys(_judge(alpha, GROUP, REDEEMABLE, PREFERRED))

    named = _judge(alpha, GROUP, REDEEMABLE, PREFERRED, IN_LIABILITIES)

    assert f"outside:{IN_LIABILITIES}" in _keys(named) and _off_balance(named)


def test_equity_below_zero_stays_and_is_not_asked_about(poc2_company: MakeCompany) -> None:
    """McDonald's fell below zero in 2016: a fall no missing line explains."""
    filings = poc2_company(
        {
            2024: {PARENT: (640, -200, -300, -400), LIABILITIES: (10, 900, 900, 900)},
            2025: {PARENT: (-500, -500, -500, 700), LIABILITIES: (900, 900, 900, 10)},
        },
        labels=_LABELS,
    )

    judgement = _judge(filings, PARENT)

    # Equity can be below zero: nothing refuses it and no line is asked about (ADR 0152).
    assert judgement.kept and judgement.doubts == () and judgement.refusals == ()
    assert judgement.days[1].value == -200_000_000


def test_a_low_stretch_above_zero_is_still_asked_about(poc2_company: MakeCompany) -> None:
    """And the doubt speaks of equity, not of borrowings."""
    filings = poc2_company({2025: {PARENT: (500, 3, 4, 500)}}, labels=_LABELS)

    (doubt,) = _judge(filings, PARENT).doubts

    assert doubt.key == "low:2025-06-30" and "Say whether the equity fell so" in doubt.words


@pytest.mark.regression
def test_a_line_not_stated_on_a_day_below_zero_is_no_error(poc2_company: MakeCompany) -> None:
    """Nothing stated was taken for zero, which is more than an amount below zero (ADR 0144)."""
    filings = poc2_company(
        {2025: {PARENT: (-5, -5, -5, -5), REDEEMABLE: (None, None, 3, 3)}}, labels=_LABELS
    )

    judgement = _judge(filings, PARENT, REDEEMABLE)

    assert not any(key.startswith("left:") for key in _keys(judgement))


def test_an_equity_a_later_report_restates_is_not_refused(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """The balance sheet's own amount goes before one a later note restates (ADR 0097)."""

    def report(year: int, equity: int, notes: dict[tuple[None, date], dict[str, int]]) -> Report:
        return poc_report(
            "10-K",
            date(year + 1, 2, 1),
            {
                (date(year, 1, 1), date(year, 12, 31)): {"us-gaap:Revenues": 5},
                (None, date(year, 12, 31)): {
                    PARENT: equity,
                    LIABILITIES: 200,
                    TOTAL_ASSETS: 200 + equity,
                },
            },
            notes=notes,
        )

    filings = poc_filings(
        [report(2024, 100, {}), report(2025, 130, {(None, date(2024, 12, 31)): {PARENT: 110}})]
    )

    judgement = _judge(filings, PARENT)

    assert [each.value for each in judgement.days] == [100_000_000, 130_000_000]
    assert judgement.kept and judgement.doubts == ()


@settings(
    max_examples=40, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    parent=st.integers(-500, 500),
    minority=st.integers(3, 90),
    redeemable=st.integers(3, 90),
    preferred=st.integers(3, 90),
)
def test_the_balance_refuses_a_wrong_sum_and_never_a_right_one(
    poc2_company: MakeCompany, parent: int, minority: int, redeemable: int, preferred: int
) -> None:
    """Whatever the amounts: every line named is let through, any one left out is refused."""
    filings = _company(
        poc2_company,
        parent=parent,
        minority=minority,
        redeemable=redeemable,
        preferred=preferred,
    )

    def off(*tags: str) -> bool:
        return bool(_off_balance(_judge(filings, *tags)))

    assert not off(GROUP, REDEEMABLE, PREFERRED)
    assert not off(PARENT, MINORITY, REDEEMABLE, PREFERRED)
    assert off(GROUP, REDEEMABLE) and off(GROUP, PREFERRED) and off(PARENT, REDEEMABLE, PREFERRED)


def test_a_debt_is_never_held_against_the_balance(alpha: CompanyFilings) -> None:
    """The check is of the owners' share alone."""
    desk = desk_of(alpha)
    row = AgentRow(TOTAL_DEBT.figure, RowKind.READ_ANY, (Term(IN_LIABILITIES, 1),))

    judgement = judge(
        desk.filings, desk.listed(TOTAL_DEBT), desk.days, Answer(TOTAL_DEBT, (row,)), {}, Pages()
    )

    assert not _off_balance(judgement)


def test_a_conversation_on_equity_is_mended_by_what_the_balance_says(
    tmp_path: Path, alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The total alone is given back with what is missing, and then answered whole."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        tags = (GROUP,) if turn == 1 else (GROUP, REDEEMABLE, PREFERRED)
        line = {
            "read": "sum",
            "tags": [{"tag": tag, "sign": "+", "part": ""} for tag in tags],
            "since": "",
            "until": "",
        }
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [line],
            "page_amounts": [],
            "not_stated": [],
            "reasons": [],
            "reason": "the balance sheet",
        }
        return Reply("", (ToolCall("call", SUBMIT, answer),), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))

    outcome = work_figure(EQUITY, desk_of(alpha), scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert "13 million is missing" in sent[0] and "no reason is taken" in sent[0]


@pytest.mark.regression
def test_the_agent_is_shown_the_amount_that_is_read_and_not_a_later_notes(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """McDonald's 2018-03-31: a report of 2019 tags the day with the wrong sign (ADR 0144)."""
    day, later = date(2024, 12, 31), date(2025, 12, 31)

    def report(last: date, notes: dict[tuple[None, date], dict[str, int]]) -> Report:
        return poc_report(
            "10-K",
            date(last.year + 1, 2, 1),
            {
                (date(last.year, 1, 1), last): {"us-gaap:Revenues": 5},
                (None, last): {PARENT: -47, TOTAL_ASSETS: 300, LIABILITIES: 347, FOOT: 300},
            },
            notes=notes,
        )

    filings = poc_filings(
        [report(day, {}), report(later, {(None, day): {PARENT: 47, REDEEMABLE: 6}})]
    )
    lines = {line.tag: line for line in desk_of(filings).lines}

    assert lines[PARENT].by_day[day].value == -47_000_000
    assert amounts_on(filings, Term(PARENT, 1), [day]) == {day: -47_000_000}
    # What no balance sheet states for the day is still shown.
    assert lines[REDEEMABLE].by_day[day].value == 6_000_000
    assert _judge(filings, PARENT).days[0].value == -47_000_000


@pytest.mark.regression
def test_a_total_only_a_later_note_states_is_held_against_the_days_balance_sheet(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """ADP's 2017-06-30 was read as what a note of a later year restates it to (ADR 0144)."""
    day, later = date(2024, 12, 31), date(2025, 12, 31)

    def report(last: date, notes: dict[tuple[None, date], dict[str, int]]) -> Report:
        return poc_report(
            "10-K",
            date(last.year + 1, 2, 1),
            {
                (date(last.year, 1, 1), last): {"us-gaap:Revenues": 5},
                (None, last): {PARENT: 40, TOTAL_ASSETS: 300, LIABILITIES: 260, FOOT: 300},
            },
            notes=notes,
        )

    filings = poc_filings([report(day, {}), report(later, {(None, day): {GROUP: 50}})])
    desk = desk_of(filings)
    rows = (
        AgentRow(EQUITY.figure, RowKind.READ_ANY, (Term(GROUP, 1),), until=day),
        AgentRow(EQUITY.figure, RowKind.READ_ANY, (Term(PARENT, 1),), since=later),
    )

    # The agent of that run had this reason ready. None is taken.
    reasons = {"balance:2024-12-31": "restated under new accounting rules"}

    judgement = judge(
        desk.filings, desk.listed(EQUITY), desk.days, Answer(EQUITY, rows), reasons, Pages()
    )

    assert not judgement.kept and "On 2024-12-31 equity" in _off_balance(judgement)[0]
    assert _judge(filings, PARENT).doubts == ()
