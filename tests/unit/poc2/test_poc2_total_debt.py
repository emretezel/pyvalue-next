"""Tests for total debt, the second figure of the second trial (ADR 0141).

Its description (``pyvalue.poc2.figures.TOTAL_DEBT``): where its lines stand,
what its opening shows, the doubts that are its own, and a conversation on
it with a scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from pathlib import Path

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, ToolSpec, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.borrowing import (
    due_later,
    liabilities_held_for_sale,
    of_a_business_held_for_sale,
    speaks_of_borrowing,
)
from pyvalue.poc2.companies import (
    ADDED_FOR_TOTAL_DEBT,
    DRAWN,
    KNOWN,
    PICKED,
    SAMPLE,
    named,
    picked_for,
)
from pyvalue.poc2.figures import FIGURES, LIABILITIES, SHORT_TERM_DEBT, TOTAL_DEBT
from pyvalue.poc2.judgement import Judgement, judge
from pyvalue.poc2.lines import census
from pyvalue.poc2.prompt import figure_opening
from pyvalue.poc2.reading import Answer, wanted_days, years_of
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.tools import SHOW_LINES_OVER_TIME, desk_of, figure_specs, figure_tools
from pyvalue.poc2.work import work_figure
from pyvalue.statements.figures import Figure

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
LIABILITIES_TOTAL: str = "us-gaap:Liabilities"
# What a note states: all the long-term debt, its current part included.
ALL_LONG_TERM: str = "us-gaap:LongTermDebt"
HELD_FOR_SALE: str = "us-gaap:LiabilitiesOfDisposalGroupIncludingDiscontinuedOperationCurrent"
DEBT_HELD_FOR_SALE: str = "alph:LongTermDebtHeldForSale"

type MakeCompany = Callable[..., CompanyFilings]


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _forms(tools: Sequence[ToolSpec]) -> str:
    return json.dumps(
        [[tool.name, tool.description, tool.schema, tool.strict] for tool in tools], sort_keys=True
    )


def _sum(spec: FigureSpec, *tags: str) -> Answer:
    """An answer of one line that adds some tags up."""
    row = AgentRow(spec.figure, RowKind.READ_ANY, tuple(Term(tag, 1) for tag in tags))
    return Answer(spec, (row,))


def _judge(
    filings: CompanyFilings, answer: Answer, reasons: Mapping[str, str] | None = None
) -> Judgement:
    days = wanted_days(filings, years_of(filings))
    return judge(filings, census(filings), days, answer, reasons or {}, Pages())


def _doubts(judgement: Judgement) -> Mapping[str, str]:
    return {doubt.key: doubt.words for doubt in judgement.doubts}


def test_total_debt_is_the_figure_a_run_asks_for_first() -> None:
    """The gates of the screen read total debt, and none reads short-term debt alone."""
    assert list(FIGURES) == [
        "total_debt",
        "short_term_debt",
        "cash",
        "total_equity",
        "operating_income",
        "pretax_income",
        "income_tax",
        "revenue",
        "net_income",
        "operating_cash_flow",
        "depreciation_amortization",
        "interest_expense",
    ]
    assert FIGURES["total_debt"] is TOTAL_DEBT
    assert (TOTAL_DEBT.figure, TOTAL_DEBT.name) == (Figure.TOTAL_DEBT, "total debt")
    assert not TOTAL_DEBT.within_a_year
    assert TOTAL_DEBT.place is LIABILITIES


def test_the_words_on_total_debt_are_held_to_their_version() -> None:
    """A change of the words is a change of their version (ADR 0141)."""
    assert (TOTAL_DEBT.version, _digest(TOTAL_DEBT.system)) == (
        "3",
        "f1ec8accae7d9e41509685f7bfbabbf26ddf60b9c08495a0cf32fdcc56d31317",
    )
    assert _digest(_forms(figure_specs(TOTAL_DEBT))) == (
        "65af28b87ab19629b141660c23eb50771a976192f0546b5a85f66fcc85bba635"
    )


def test_the_model_is_told_what_total_debt_is_and_its_own_rules() -> None:
    """Every borrowing whenever it falls due, a total never beside its parts (ADR 0141)."""
    words = TOTAL_DEBT.system

    assert words.startswith("You work out one figure of one company for a stock screen: its total")
    assert TOTAL_DEBT.meaning in words
    assert "the part due within a year and the part due later" in TOTAL_DEBT.meaning
    assert "a lease is no borrowing" in TOTAL_DEBT.meaning
    assert "- Never name a total beside its parts." in words
    assert "A note's principal or face amount, its fair value and the credit not drawn" in words
    assert "stand inside its liabilities held for sale, on no line of debt" in words
    assert "A lending arm's borrowings are the company's debt" in words
    assert "'none' is for a company that owes no borrowed money at all" in words
    # The rules of naming lines are those of every figure.
    for shared in (
        "- sum: whichever of the tags a report states, added up",
        "Name every tag the line has had in one line read as 'sum'",
        "- Say 'cannot_tell' where the reports do not let you decide",
    ):
        assert shared in words and shared in SHORT_TERM_DEBT.system
    # And those of short-term debt alone are not here.
    assert "Follow the balance sheet's own split" not in words
    assert "short-term debt is" not in words


def test_the_place_of_total_debt_is_all_the_liabilities(poc2_company: MakeCompany) -> None:
    """What a balance sheet prints outside its assets and its equity; its sum is their total."""
    filings = poc2_company(
        {
            2025: {
                "us-gaap:Cash": (5, 5, 5, 5),
                "us-gaap:Assets": (500, 500, 500, 500),
                PAYABLES: (60, 60, 60, 60),
                CURRENT_PART: (7, 7, 7, 7),
                LONG_TERM: (90, 90, 90, 90),
                HELD_FOR_SALE: (12, 12, 12, 12),
                LIABILITIES_TOTAL: (169, 169, 169, 169),
            }
        },
        notes={2025: {ALL_LONG_TERM: (97, 97, 97, 97)}},
        sums={"us-gaap:Assets": ("us-gaap:Cash",)},
    )
    lines = {line.tag: line for line in census(filings)}
    place = TOTAL_DEBT.place

    assert {tag for tag, line in lines.items() if place.holds(line)} == {
        PAYABLES,
        CURRENT_PART,
        LONG_TERM,
        HELD_FOR_SALE,
        LIABILITIES_TOTAL,
    }
    assert [tag for tag, line in lines.items() if place.is_total(line)] == [LIABILITIES_TOTAL]
    # Shown on every wanted day: what can hold a borrowing by its name, the sum last.
    shown = [line.tag for line in place.lines(tuple(lines.values()))]
    assert set(shown[:-1]) == {CURRENT_PART, LONG_TERM, HELD_FOR_SALE}
    assert shown[-1] == LIABILITIES_TOTAL


def test_the_opening_on_total_debt_shows_the_borrowings_of_the_balance_sheets(
    poc2_alpha: CompanyFilings,
) -> None:
    """Long-term debt stands outside the current liabilities, and is shown on every day."""
    desk = desk_of(poc2_alpha)

    opening = figure_opening(
        TOTAL_DEBT, desk.filings, desk.listed(TOTAL_DEBT), desk.days, desk.tags, 32
    )
    shown = figure_tools(TOTAL_DEBT, desk, Pages())[SHOW_LINES_OVER_TIME]({"lines": ""}).text

    assert "Name the lines its total debt is read from, for each of 8 wanted days" in opening
    assert "THE LINES OF THE BALANCE SHEETS WHOSE NAME SPEAKS OF BORROWING" in opening
    assert f"| {LONG_TERM} | balance sheet | 400 | 400 | 400 | 400 | 380 |" in opening
    assert "THE LINES THAT CAN BE TOTAL DEBT:" in opening
    assert shown.startswith(
        "The lines of the balance sheets whose name speaks of borrowing. Amounts in millions"
    )
    # Payables are among the liabilities, and no borrowing: listed, and not shown over time.
    assert PAYABLES not in shown and f"| {PAYABLES} |" in opening


def test_an_answer_that_names_every_borrowing_of_the_balance_sheet_is_kept(
    poc2_alpha: CompanyFilings,
) -> None:
    """Commercial paper, the current part and the long-term debt, added up."""
    judgement = _judge(poc2_alpha, _sum(TOTAL_DEBT, COMMERCIAL_PAPER, CURRENT_PART, LONG_TERM))

    assert judgement.kept and judgement.doubts == ()
    assert [each.value for each in judgement.days] == [450_000_000] * 4 + [405_000_000] * 4


def test_a_borrowing_among_the_liabilities_that_is_not_named_is_asked_about(
    poc2_alpha: CompanyFilings,
) -> None:
    """Also one named long-term, which short-term debt passes over."""
    judgement = _judge(poc2_alpha, _sum(TOTAL_DEBT, COMMERCIAL_PAPER, CURRENT_PART))

    doubts = _doubts(judgement)
    assert set(doubts) == {f"unnamed:{LONG_TERM}"}
    assert "under its liabilities, its name speaks of borrowing" in doubts[f"unnamed:{LONG_TERM}"]
    assert not judgement.kept


def test_more_debt_than_the_liabilities_refuses_the_answer(poc2_company: MakeCompany) -> None:
    """Where a balance sheet prints the sum of its liabilities; where it prints none, nothing."""
    with_total = poc2_company(
        {2025: {LONG_TERM: (90, 90, 90, 90), LIABILITIES_TOTAL: (80, 95, 95, 95)}}
    )
    without = poc2_company({2025: {LONG_TERM: (90, 90, 90, 90)}})

    refused = _judge(with_total, _sum(TOTAL_DEBT, LONG_TERM))

    assert refused.refusals == (
        "Total debt is more than the liabilities on 2025-03-31. A line named is not a part of "
        "them, or is counted twice.",
    )
    assert _judge(without, _sum(TOTAL_DEBT, LONG_TERM)).kept


def test_a_total_read_beside_its_parts_is_asked_about(poc2_company: MakeCompany) -> None:
    """A note's long-term debt holds the current part and the rest: named with them, twice.

    No sum of a balance sheet says so, since the total stands in a note:
    the amounts do.
    """
    filings = poc2_company(
        {2025: {CURRENT_PART: (7, 7, 7, 9), LONG_TERM: (90, 90, 90, 88)}},
        notes={2025: {ALL_LONG_TERM: (97, 97, 97, 97)}},
    )

    twice = _judge(filings, _sum(TOTAL_DEBT, CURRENT_PART, LONG_TERM, ALL_LONG_TERM))
    once = _judge(filings, _sum(TOTAL_DEBT, CURRENT_PART, LONG_TERM))

    doubts = _doubts(twice)
    assert [each.value for each in twice.days] == [194_000_000] * 4
    assert f"adds:{ALL_LONG_TERM}" in doubts
    assert doubts[f"adds:{ALL_LONG_TERM}"].startswith(
        f"On 2025-03-31, 2025-06-30, 2025-09-30, 2025-12-31 the answer reads {ALL_LONG_TERM} "
        "beside lines it is the sum of, from the same report. On 2025-03-31 it states 97 "
        f"million, and beside it are read {CURRENT_PART} and {LONG_TERM}, of which it is the "
        "others added up."
    )
    assert "or say why they are different total debt." in doubts[f"adds:{ALL_LONG_TERM}"]
    assert once.kept and [each.value for each in once.days] == [97_000_000] * 4
    # A reason lets it stand: two borrowings may be of the same amount.
    reasons = {key: "they are different notes" for key in doubts}
    assert _judge(filings, _sum(TOTAL_DEBT, CURRENT_PART, LONG_TERM, ALL_LONG_TERM), reasons).kept


def test_a_line_that_changed_its_tag_is_not_taken_for_a_total_beside_its_part(
    poc2_company: MakeCompany,
) -> None:
    """A day is read from one report, which states the tag of its day and no other.

    Deere's long-term borrowings have two tags over the years, and a later
    report states an earlier day again under the newer one. Named in one
    line, as the rules say, they are never both read on a day.
    """
    old = "alph:LongTermBorrowingsOld"
    filings = poc2_company(
        {2024: {old: (90, 90, 90, 90)}, 2025: {LONG_TERM: (90, 90, 90, 90)}},
    )

    judgement = _judge(filings, _sum(TOTAL_DEBT, old, LONG_TERM))

    assert judgement.kept and judgement.doubts == ()
    assert [each.value for each in judgement.days] == [90_000_000] * 8


def test_one_day_on_which_a_line_is_the_sum_of_others_is_not_asked_about(
    poc2_company: MakeCompany,
) -> None:
    """One day may be chance: 10 and 20 beside 30."""
    filings = poc2_company(
        {2025: {CURRENT_PART: (10, 11, 12, 13), LONG_TERM: (20, 25, 30, 35)}},
        notes={2025: {"us-gaap:SeniorNotes": (30, 50, 70, 90)}},
    )

    judgement = _judge(filings, _sum(TOTAL_DEBT, CURRENT_PART, LONG_TERM, "us-gaap:SeniorNotes"))

    assert not any(key.startswith("adds:") for key in _doubts(judgement))


def test_liabilities_held_for_sale_of_a_fifth_of_the_debt_are_asked_about(
    poc2_company: MakeCompany,
) -> None:
    """ADR 0110: the borrowings of a business held for sale stand on no line of debt."""
    filings = poc2_company(
        {
            2025: {
                LONG_TERM: (300, 300, 300, 300),
                # A fifth of the debt in the last two quarters, less before.
                HELD_FOR_SALE: (0, 59, 60, 100),
            }
        },
        notes={2025: {DEBT_HELD_FOR_SALE: (None, None, 40, 70)}},
    )

    judgement = _judge(filings, _sum(TOTAL_DEBT, LONG_TERM))

    doubts = _doubts(judgement)
    assert set(doubts) == {"held:2025-09-30"}
    assert doubts["held:2025-09-30"].startswith(
        "On 2025-09-30, 2025-12-31 the balance sheet prints liabilities held for sale, 60 "
        "million on 2025-09-30, a fifth or more of the total debt read there (300 million)."
    )
    # Naming the note's line of that business's debt counts it, and settles it.
    with_note = _judge(filings, _sum(TOTAL_DEBT, LONG_TERM, DEBT_HELD_FOR_SALE))
    assert "held:2025-09-30" not in _doubts(with_note)
    assert [each.value for each in with_note.days][-2:] == [340_000_000, 370_000_000]
    # Short-term debt is not all a company owes, and is not asked.
    assert not any(
        key.startswith("held:")
        for key in _doubts(_judge(filings, _sum(SHORT_TERM_DEBT, LONG_TERM)))
    )


def test_a_company_said_to_have_no_debt_beside_liabilities_held_for_sale_is_asked_about(
    poc2_company: MakeCompany,
) -> None:
    """All its borrowings may have moved into that line."""
    filings = poc2_company({2025: {PAYABLES: (5, 5, 5, 5), HELD_FOR_SALE: (0, 0, 0, 100)}})
    none = Answer(TOTAL_DEBT, (AgentRow(TOTAL_DEBT.figure, RowKind.NOT_PRINTED),))

    assert set(_doubts(_judge(filings, none))) == {"held:2025-12-31"}


def test_the_words_of_a_debt_tell_notes_sold_to_lenders_and_a_business_held_for_sale() -> None:
    """PulteGroup's and Northern Trust's "Senior Notes" are no borrowing by the older words."""
    assert speaks_of_borrowing("senior notes us-gaap:seniornotes")
    assert speaks_of_borrowing("convertible notes, net")
    # They run for years: only their current portion says it is due within one.
    assert due_later("senior notes us-gaap:seniornotes")
    assert not due_later("current portion of senior notes")
    assert liabilities_held_for_sale(HELD_FOR_SALE)
    assert liabilities_held_for_sale("own:LiabilitiesHeldForSaleCurrent")
    assert not liabilities_held_for_sale(
        "us-gaap:AssetsOfDisposalGroupIncludingDiscontinuedOperation"
    )
    assert of_a_business_held_for_sale(DEBT_HELD_FOR_SALE)
    assert of_a_business_held_for_sale("de:DisposalGroupIncludingDiscontinuedOperationDebtCurrent")
    assert not of_a_business_held_for_sale(LONG_TERM)


def test_total_debt_is_tried_on_the_sixteen_and_two_more() -> None:
    """Caterpillar and Sempra, picked for what is hard about total debt (ADR 0141)."""
    assert [company.name for company in ADDED_FOR_TOTAL_DEBT] == ["Caterpillar", "Sempra"]
    assert picked_for(["total_debt"]) == PICKED + ADDED_FOR_TOTAL_DEBT
    assert len(picked_for(["total_debt"]) + DRAWN) == 18
    # The sample of short-term debt stays the sixteen it was.
    assert picked_for(["short_term_debt"]) == PICKED
    assert picked_for(["short_term_debt"]) + DRAWN == SAMPLE
    assert picked_for(["short_term_debt", "total_debt"]) == PICKED + ADDED_FOR_TOTAL_DEBT
    # Each company is known once, by its name: Caterpillar is of the first trial too.
    assert len({company.name for company in KNOWN}) == len(KNOWN)
    assert named(["Sempra", "Caterpillar"]) == ADDED_FOR_TOTAL_DEBT


_USAGE: Usage = Usage(1_000, 100, 0, 0)


def test_a_conversation_on_total_debt_is_held_under_its_words_and_kept(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Callable[..., Model]
) -> None:
    """The model names the three borrowings of the balance sheet; code reads and keeps them."""
    answer: dict[str, object] = {
        "answer": "lines",
        "lines": [
            {
                "read": "sum",
                "tags": [
                    {"tag": tag, "sign": "+", "part": ""}
                    for tag in (COMMERCIAL_PAPER, CURRENT_PART, LONG_TERM)
                ],
                "since": "",
                "until": "",
            }
        ],
        "page_amounts": [],
        "not_stated": [],
        "reasons": [],
        "reason": "every borrowing of the balance sheet",
    }
    opened: list[str] = []

    def play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
        opened.append(opening)
        return Reply("", (ToolCall("call", "submit", answer),), "tool_use", _USAGE)

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(55))
    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spec is TOTAL_DEBT
    assert outcome.judgement is not None
    assert [each.value for each in outcome.judgement.days][-1] == 405_000_000
    assert opened[0].startswith("The company is Alpha. Name the lines its total debt is read from")
    rows = (tmp_path / "ledger.csv").read_text(encoding="utf-8").splitlines()
    assert rows[1].split(",")[2] == "0000001001-total_debt"


def test_a_financing_obligation_is_total_debt_and_a_lease_is_not(
    poc2_company: MakeCompany,
) -> None:
    """ADR 0142: Amazon states its financing obligations in a note alone.

    The opening on total debt lists them, and not the payments to come,
    which hold interest too. The opening on short-term debt is as it was.
    """
    obligation, payments, lease = (
        "alph:FinancingObligationsNoncurrent",
        "alph:FinancingObligationsFutureMinimumPaymentsDue",
        "us-gaap:FinanceLeaseLiabilityNoncurrent",
    )
    filings = poc2_company(
        {2025: {LONG_TERM: (90, 90, 90, 100)}},
        notes={
            2025: {
                obligation: (12, 12, 12, 12),
                payments: (15, 15, 15, 15),
                lease: (20, 20, 20, 20),
            }
        },
    )
    lines = census(filings)

    assert "Financing obligations are borrowings too" in TOTAL_DEBT.meaning
    assert "Financing obligations mostly stand inside accrued expenses" in TOTAL_DEBT.system
    assert "a lease is no borrowing" in TOTAL_DEBT.meaning
    listed = {line.tag for line in lines if TOTAL_DEBT.listed(line)}
    assert obligation in listed and not listed & {payments, lease}
    assert obligation not in {line.tag for line in lines if SHORT_TERM_DEBT.listed(line)}
    newest = _judge(filings, _sum(TOTAL_DEBT, LONG_TERM, obligation)).days[-1]
    assert newest.value == 112_000_000
