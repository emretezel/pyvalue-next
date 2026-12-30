"""Tests for cash, the second trial's figure of the asset side (ADR 0143).

Its description (``pyvalue.poc2.cash.CASH``): the names that tell its lines,
what its opening shows and leaves out, its doubts, and a conversation on it
with a scripted model, which has no tool to try an answer. No test makes a
request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings, Report, pages_only_report
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.poc.pages import Pages
from pyvalue.poc2.cash import (
    ASSETS,
    CASH,
    can_be_cash,
    speaks_of_cash,
    speaks_of_something_besides_cash,
)
from pyvalue.poc2.companies import ADDED_FOR_CASH, ADDED_FOR_TOTAL_DEBT, DRAWN, PICKED, picked_for
from pyvalue.poc2.figures import FIGURES, TOTAL_DEBT
from pyvalue.poc2.judgement import Judgement, judge
from pyvalue.poc2.lines import Side
from pyvalue.poc2.prompt import figure_opening
from pyvalue.poc2.reading import Answer
from pyvalue.poc2.tools import SUBMIT, TRY_LINES, desk_of, figure_specs, figure_tools
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure

MONEY: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
SHORT_TERM: str = "us-gaap:ShortTermInvestments"
LONG_TERM: str = "us-gaap:MarketableSecuritiesNoncurrent"
RESTRICTED: str = "us-gaap:RestrictedCashCurrent"
STAKES: str = "us-gaap:LongTermInvestments"
TOTAL_ASSETS: str = "us-gaap:Assets"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
CURRENT_TOTAL: str = "us-gaap:LiabilitiesCurrent"
# What notes state: securities the balance sheet has no line for, and what
# they cost.
NOTE: str = "us-gaap:AvailableForSaleSecuritiesDebtSecurities"
COST: str = "us-gaap:AvailableForSaleDebtSecuritiesAmortizedCostBasis"
TRUCKS: str = "us-gaap:StatementBusinessSegmentsAxis=alph:TrucksMember"
FINANCE: str = "us-gaap:StatementBusinessSegmentsAxis=alph:FinanceMember"
BY_KIND: str = "us-gaap:FinancialInstrumentAxis=us-gaap:USTreasuryAndGovernmentMember"

type MakeCompany = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]


@pytest.fixture
def alpha(poc2_company: MakeCompany) -> CompanyFilings:
    """Alpha in 2025: cash 110, short-term investments 60, securities 40, and what is no cash."""
    return poc2_company(
        {
            2025: {
                MONEY: (110, 110, 110, 110),
                SHORT_TERM: (60, 60, 60, 60),
                LONG_TERM: (40, 40, 40, 40),
                RESTRICTED: (5, 5, 5, 5),
                TOTAL_ASSETS: (300, 300, 300, 300),
                PAYABLES: (9, 9, 9, 9),
                CURRENT_TOTAL: (9, 9, 9, 9),
            }
        },
        notes={2025: {NOTE: (30, 30, 30, 30), COST: (29, 29, 29, 29)}},
        labels={
            MONEY: "Cash and cash equivalents",
            SHORT_TERM: "Short-term investments",
            LONG_TERM: "Marketable securities, long-term",
            RESTRICTED: "Restricted cash",
            NOTE: "Debt securities, available-for-sale",
            COST: "Available-for-sale securities, amortized cost",
        },
        sums={
            TOTAL_ASSETS: (MONEY, SHORT_TERM, LONG_TERM, RESTRICTED),
            CURRENT_TOTAL: (PAYABLES,),
        },
    )


def _sum(*terms: Term) -> Answer:
    """An answer of one line that adds some tags up."""
    return Answer(CASH, (AgentRow(CASH.figure, RowKind.READ_ANY, terms),))


def _judge(filings: CompanyFilings, *tags: str) -> Judgement:
    desk = desk_of(filings)
    answer = _sum(*(Term(tag, 1) for tag in tags))
    return judge(desk.filings, desk.listed(CASH), desk.days, answer, {}, Pages())


def _opening(filings: CompanyFilings) -> str:
    desk = desk_of(filings)
    return figure_opening(CASH, desk.filings, desk.listed(CASH), desk.days, desk.tags, 32)


def test_the_words_on_cash_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [[tool.name, tool.description, tool.schema, tool.strict] for tool in figure_specs(CASH)],
        sort_keys=True,
    )

    assert CASH.version == "4"
    assert (
        hashlib.sha256(CASH.system.encode()).hexdigest()
        == "01fe4d67ba7aa8be3087799cfeae5ba71a400281b5054ab96f46feb8c3f4e16e"
    )
    assert (
        hashlib.sha256(told.encode()).hexdigest()
        == "4adb9410a5c4d9fd38617d86f1c53a48cdc474dbaf7db66eae35938c05dff08b"
    )


def test_cash_is_a_figure_a_run_can_ask_for_on_twenty_companies() -> None:
    """The eighteen of total debt with PACCAR and Insulet, of which fifteen are picked."""
    assert FIGURES["cash"] is CASH and CASH.place is ASSETS
    assert picked_for(["cash"]) == PICKED + ADDED_FOR_TOTAL_DEBT + ADDED_FOR_CASH
    assert [each.name for each in ADDED_FOR_CASH] == ["PACCAR", "Insulet"]
    assert len(picked_for(["cash"]) + DRAWN) == 20


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("cash and cash equivalents", True),
        ("cash and temporary cash investments", True),
        ("us-gaap:marketablesecuritiesnoncurrent", True),
        ("investments us-gaap:longterminvestments", True),
        ("debt securities, held-to-maturity", True),
        ("federal reserve and other central bank deposits", True),
        ("interest-bearing deposits with banks", True),
        ("interest-bearing deposits", False),
        ("restricted cash", False),
        ("cash and investments segregated for regulatory purposes", False),
        ("funds held for clients in cash", False),
        ("treasury stock, held in cash", False),
        ("cash dividends payable", False),
        ("investments in unconsolidated affiliates", False),
        ("inventories", False),
    ],
)
def test_what_speaks_of_cash(name: str, expected: bool) -> None:
    """Money and securities the company could spend: not restricted, others' or its own shares."""
    assert speaks_of_cash(name) is expected


def test_what_speaks_of_something_besides_cash() -> None:
    """A general line of investments may hold stakes, and is read whole only on purpose."""
    assert speaks_of_something_besides_cash("long-term investments")
    assert speaks_of_something_besides_cash("cash and restricted cash")
    assert not speaks_of_something_besides_cash("cash and cash equivalents")
    assert not speaks_of_something_besides_cash("marketable securities")


def test_the_opening_shows_a_line_of_the_balance_sheet_once(alpha: CompanyFilings) -> None:
    """With its amount on every day; the list holds only what a note alone states (ADR 0143)."""
    tables, _, every_tag = _opening(alpha).partition(TAGS_HEAD)

    assert f"| {MONEY} | balance sheet | 110 | 110 | 110 | 110" in tables
    for tag in (MONEY, SHORT_TERM, LONG_TERM, RESTRICTED, NOTE):
        assert tables.count(f"| {tag} |") == 1
    # What the securities cost is not what they are carried at.
    assert f"| {COST} |" not in tables
    # The line of a note has its amount on every day too.
    assert f"| {NOTE} | note only | 30 | 30 | 30 | 30" in tables
    # The cost, total assets, the payables and the current liabilities are in
    # no table, and are not counted: the list below holds them (ADR 0151).
    assert "more lines, which are not listed here" not in tables
    for tag in (COST, TOTAL_ASSETS, PAYABLES, CURRENT_TOTAL):
        assert f"| {tag} | day |" in every_tag


def test_a_debt_still_lists_the_lines_it_shows_on_every_day(poc2_alpha: CompanyFilings) -> None:
    """The exchange on a debt is as it was: its saved answers are named by its words."""
    desk = desk_of(poc2_alpha)

    opening = figure_opening(
        TOTAL_DEBT, desk.filings, desk.listed(TOTAL_DEBT), desk.days, desk.tags, 32
    )

    assert opening.partition(TAGS_HEAD)[0].count("| us-gaap:LongTermDebtCurrent |") == 2


def test_the_three_parts_of_cash_added_up_are_kept(alpha: CompanyFilings) -> None:
    """110 + 60 + 40; restricted cash is not asked about."""
    judgement = _judge(alpha, MONEY, SHORT_TERM, LONG_TERM)

    assert judgement.kept and judgement.doubts == ()
    assert {each.value for each in judgement.days} == {210_000_000}


def test_securities_left_out_are_asked_about(alpha: CompanyFilings) -> None:
    """A line among the assets that speaks of securities and is not named."""
    (doubt,) = _judge(alpha, MONEY, SHORT_TERM).doubts

    assert doubt.key == f"unnamed:{LONG_TERM}"
    assert "under its assets, its name speaks of cash or securities" in doubt.words


def test_restricted_cash_and_a_line_of_a_note_need_a_reason(alpha: CompanyFilings) -> None:
    """The one may not be free to spend, the other may be inside a line already named."""
    judgement = _judge(alpha, MONEY, SHORT_TERM, LONG_TERM, RESTRICTED, NOTE)

    assert not judgement.kept
    assert {doubt.key for doubt in judgement.doubts} == {f"mixed:{RESTRICTED}", f"outside:{NOTE}"}


def test_more_cash_than_the_company_owns_is_refused(poc2_company: MakeCompany) -> None:
    """A line named twice over, or one that is no asset."""
    filings = poc2_company(
        {2025: {MONEY: (100, 100, 100, 100), TOTAL_ASSETS: (90, 120, 120, 120)}},
        labels={MONEY: "Cash"},
    )

    (refusal,) = _judge(filings, MONEY).refusals

    assert refusal.startswith("Cash is more than the assets on 2025-03-31.")


def test_a_general_line_of_long_term_investments_needs_a_reason(poc2_company: MakeCompany) -> None:
    """PayPal's holds stakes in companies beside its securities; Monster Beverage's does not."""
    filings = poc2_company(
        {2025: {MONEY: (10, 10, 10, 10), STAKES: (30, 30, 30, 30)}},
        labels={MONEY: "Cash", STAKES: "Long-term investments"},
    )

    assert [each.key for each in _judge(filings, MONEY, STAKES).doubts] == [f"mixed:{STAKES}"]
    assert [each.key for each in _judge(filings, MONEY).doubts] == [f"unnamed:{STAKES}"]


def _by_business(poc2_company: MakeCompany) -> CompanyFilings:
    """A maker that prints its cash for its trucks and its finance arm only."""
    return poc2_company(
        {2025: {TOTAL_ASSETS: (300, 300, 300, 300)}},
        parts={
            2025: {
                MONEY: {
                    TRUCKS: (90, 90, 90, 90),
                    FINANCE: (10, 10, 10, 10),
                    BY_KIND: (70, 70, 70, 70),
                }
            }
        },
        labels={MONEY: "Cash and cash equivalents"},
        sums={TOTAL_ASSETS: (MONEY,)},
    )


def test_cash_printed_by_business_is_shown_and_read_by_its_parts(poc2_company: MakeCompany) -> None:
    """PACCAR; a breakdown by kind of security is no part of the company, and is not shown."""
    filings = _by_business(poc2_company)
    desk = desk_of(filings)
    answer = _sum(Term(MONEY, 1, TRUCKS), Term(MONEY, 1, FINANCE))

    opening = _opening(filings)
    judgement = judge(desk.filings, desk.listed(CASH), desk.days, answer, {}, Pages())

    assert f"| {MONEY}[{TRUCKS}] |" in opening and f"| {MONEY}[{FINANCE}] |" in opening
    assert BY_KIND not in opening.partition(TAGS_HEAD)[0]
    assert {each.value for each in judgement.days} == {100_000_000}
    # On a debt the assets by part are in no list.
    assert all(line.part is None for line in desk.listed(TOTAL_DEBT))


def test_a_part_is_not_shown_where_another_report_states_the_whole(
    poc2_company: MakeCompany,
) -> None:
    """Sempra's reports print its utilities' cash beside its own, which is stated on every day."""
    filings = poc2_company(
        {
            2024: {MONEY: (100, 100, 100, 100), TOTAL_ASSETS: (300, 300, 300, 300)},
            2025: {MONEY: (100, 100, 100, 100), TOTAL_ASSETS: (300, 300, 300, 300)},
        },
        parts={2025: {MONEY: {TRUCKS: (90, 90, 90, 90)}}},
        sums={TOTAL_ASSETS: (MONEY,)},
    )

    assert desk_of(filings).parts[Side.OWNED] == ()


def test_a_debt_can_never_be_cash(poc2_alpha: CompanyFilings) -> None:
    """No line of what is owed is shown on cash, whatever its name."""
    assert not any(can_be_cash(line) for line in desk_of(poc2_alpha).lines)


def test_a_day_no_tagged_balance_sheet_shows_needs_a_reason_or_its_page(
    poc_report: Callable[..., Report],
    poc_filings: Callable[[Sequence[Report]], CompanyFilings],
    save_pages_only: Callable[[Path, str], Path],
    tmp_path: Path,
) -> None:
    """Airbnb's end of 2019: a later report tags its cash, and nothing its securities (ADR 0143)."""
    first = pages_only_report(save_pages_only(tmp_path, "10-K"), "Alpha")
    assert first is not None
    tagged = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            (date(2024, 1, 1), date(2024, 12, 31)): {"us-gaap:Revenues": 4},
            (date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 5},
            (None, date(2025, 12, 31)): {MONEY: 25, SHORT_TERM: 60, TOTAL_ASSETS: 85},
        },
        # Outside the balance sheet, which is of the end of 2025 only.
        notes={(None, date(2024, 12, 31)): {MONEY: 20}},
        sums={TOTAL_ASSETS: (MONEY, SHORT_TERM)},
    )
    filings = poc_filings([first, tagged])
    answer = _sum(Term(MONEY, 1), Term(SHORT_TERM, 1))
    quote = PageAmount(
        CASH.figure,
        "0001001001-25-000001",
        None,
        date(2024, 12, 31),
        (PrintedNumber("annual-report-2015.htm", 7, "190", 1),),
        Scale.MILLIONS,
    )
    desk = desk_of(filings)

    def judged(given: Answer) -> Judgement:
        return judge(desk.filings, desk.listed(CASH), desk.days, given, {}, Pages())

    (doubt,) = judged(answer).doubts
    # A tag of a later report goes before the quote, so the line starts after the day.
    later = replace(answer.rows[0], since=date(2025, 1, 1))
    quoted = judged(replace(answer, rows=(later,), amounts=(quote,)))

    assert doubt.key == "no_sheet:2024-12-31" and "0001001001-25-000001" in doubt.words
    assert quoted.kept and quoted.days[0].value == 190_000_000


def test_a_conversation_on_cash_takes_few_requests(
    tmp_path: Path, alpha: CompanyFilings, scripted: Scripted
) -> None:
    """A long one costs far more than its share; a run may allow fewer, and no more."""

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        call = ToolCall("call", "list_lines", {"words": "cash"})
        return Reply("", (call,), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))

    outcome = work_figure(CASH, desk_of(alpha), scripted(play), ledger, "trial")
    fewer = work_figure(CASH, desk_of(alpha), scripted(play), ledger, "less", max_turns=3)

    assert CASH.most_requests == 12 and TOTAL_DEBT.most_requests is None
    assert outcome.verdict is Verdict.NOT_SETTLED and outcome.spent.turns == 12
    assert fewer.spent.turns == 3


def _answer(tags: Sequence[str], reasons: Mapping[str, str]) -> Mapping[str, object]:
    return {
        "answer": "lines",
        "lines": [
            {
                "read": "sum",
                "tags": [{"tag": tag, "sign": "+", "part": ""} for tag in tags],
                "since": "",
                "until": "",
            }
        ],
        "page_amounts": [],
        "not_stated": [],
        "reasons": [{"doubt": key, "reason": why} for key, why in reasons.items()],
        "reason": "the balance sheet's lines",
    }


def test_a_conversation_on_cash_has_no_tool_to_try_and_is_told_by_its_answer(
    tmp_path: Path, alpha: CompanyFilings, scripted: Scripted
) -> None:
    """An answer that is not kept gives back the days and the doubts, and is mended (ADR 0143)."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        tags = (MONEY, SHORT_TERM) if turn == 1 else (MONEY, SHORT_TERM, LONG_TERM)
        call = ToolCall("call", SUBMIT, _answer(tags, {}))
        return Reply("", (call,), "tool_use", Usage(10, 10, 0, 0))

    desk = desk_of(alpha)
    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))

    outcome = work_figure(CASH, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert TRY_LINES not in {tool.name for tool in figure_specs(CASH)}
    assert TRY_LINES not in figure_tools(CASH, desk, Pages())
    assert TRY_LINES in {tool.name for tool in figure_specs(TOTAL_DEBT)}
    (first,) = sent
    assert "2025-12-31 | 170 |" in first and f"unnamed:{LONG_TERM}" in first
    assert TRY_LINES not in json.dumps([tool.schema for tool in figure_specs(CASH)])
