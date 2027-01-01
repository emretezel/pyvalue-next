"""Tests for ``pyvalue.poc2.tools`` and ``pyvalue.poc2.work``: the two conversations of a company.

No test makes a request: a scripted model says what the test wrote for it.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Protocol

import pytest

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, ToolSpec, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.pages import Pages
from pyvalue.poc2.figures import TOTAL_DEBT
from pyvalue.poc2.kinds import Kind
from pyvalue.poc2.lines import Side
from pyvalue.poc2.prompt import SYSTEM_KIND
from pyvalue.poc2.tools import (
    KIND_SPECS,
    LIST_LINES,
    SEARCH_ALL_REPORTS,
    SHOW_COMPANY_PROFILE,
    SHOW_LINES_OVER_TIME,
    SUBMIT,
    SUBMIT_KIND,
    TRY_LINES,
    desk_of,
    figure_specs,
    figure_tools,
    kind_tools,
)
from pyvalue.poc2.work import (
    MAX_ANSWERS,
    replay_figure,
    replay_kind,
    running_out,
    work_figure,
    work_kind,
)

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
_USAGE: Usage = Usage(1_000, 100, 0, 0)
_UNNAMED: str = f"unnamed:{COMMERCIAL_PAPER}"


class _Scripted(Model, Protocol):
    """What the ``scripted`` fixture makes: a model that also keeps what it was told."""

    opened: list[tuple[str, tuple[ToolSpec, ...]]]
    sent: list[str | tuple[ToolResult, ...]]


type Scripted = Callable[..., _Scripted]
type Play = Callable[[str, int, str | Sequence[ToolResult]], Reply]


def _call(tool: str, arguments: dict[str, object]) -> Reply:
    """A reply that asks for one tool."""
    return Reply("", (ToolCall("call", tool, arguments),), "tool_use", _USAGE)


def _calls(*asked: tuple[str, dict[str, object]]) -> Reply:
    """A reply that asks for several tools at once, in the order given."""
    calls = tuple(
        ToolCall(f"call-{place}", tool, arguments) for place, (tool, arguments) in enumerate(asked)
    )
    return Reply("", calls, "tool_use", _USAGE)


def _lines(*tags: str, reasons: dict[str, str] | None = None) -> dict[str, object]:
    """An answer that reads total debt as some tags and Alpha's long-term debt, added up.

    Every answer here names the long-term debt, 400 and then 380: what the
    tests differ in is which of the two borrowings due within a year they
    name beside it.
    """
    return {
        "lines": [
            {
                "read": "sum",
                "tags": [{"tag": tag, "sign": "+", "part": ""} for tag in (*tags, LONG_TERM)],
                "since": "",
                "until": "",
            }
        ],
        "page_amounts": [],
        "not_stated": [],
        "reasons": [
            {"doubt": doubt, "reason": reason} for doubt, reason in (reasons or {}).items()
        ],
    }


def _submit(*tags: str, reasons: dict[str, str] | None = None) -> dict[str, object]:
    return {"answer": "lines", **_lines(*tags, reasons=reasons), "reason": "the balance sheet"}


def _ledger(tmp_path: Path, limit: str = "55") -> Ledger:
    return Ledger(tmp_path / "ledger.csv", Decimal(limit))


def _texts(sent: str | tuple[ToolResult, ...]) -> str:
    """Return what the model was sent in one turn, as one text."""
    return sent if isinstance(sent, str) else "\n".join(result.text for result in sent)


def test_the_agent_tries_its_lines_sees_a_doubt_mends_the_answer_and_code_keeps_it(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The back and forth: code reads what the agent names and answers with its doubts."""

    def play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
        if turn == 1:
            return _call(TRY_LINES, _lines(CURRENT_PART))
        return _call(SUBMIT, _submit(COMMERCIAL_PAPER, CURRENT_PART))

    model = scripted(play)
    ledger = _ledger(tmp_path)

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, ledger, "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.judgement is not None
    assert [each.value for each in outcome.judgement.days] == [450_000_000] * 4 + [405_000_000] * 4
    assert outcome.note == "the balance sheet"
    assert outcome.arguments == _submit(COMMERCIAL_PAPER, CURRENT_PART)
    assert model.opened == [(TOTAL_DEBT.system, figure_specs(TOTAL_DEBT))]
    # The opening words hold the picture: the reports, the borrowings of the
    # balance sheets on every wanted day, and the lines that can be the figure.
    opening = _texts(model.sent[0])
    assert opening.startswith("The company is Alpha. Name the lines its total debt is read")
    assert "for each of 8 wanted days from 2024-03-31 to 2025-12-31" in opening
    assert "ITS REPORTS, the newest first:" in opening
    assert "THE LINES OF THE BALANCE SHEETS WHOSE NAME SPEAKS OF BORROWING" in opening
    assert "THE LINES THAT CAN BE TOTAL DEBT:" in opening
    assert "You may make 32 requests in this conversation" in opening
    # What trying the first answer gave: the amounts, and the line left out.
    tried = _texts(model.sent[1])
    assert tried.startswith("Code would not keep this answer.")
    assert f"- {_UNNAMED}: The balance sheet prints CommercialPaper" in tried
    # Two requests, each in the ledger under the company and the figure.
    assert outcome.spent.turns == 2
    assert outcome.spent.usage == Usage(2_000, 200, 0, 0)
    assert outcome.spent.cost == ledger.spent > 0
    rows = (tmp_path / "ledger.csv").read_text(encoding="utf-8").splitlines()
    assert [row.split(",")[1:3] for row in rows[1:]] == [
        ["trial", "0000001001-total_debt"],
        ["trial", "0000001001-total_debt"],
    ]


def test_a_doubt_answered_with_a_reason_lets_the_answer_stand(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The reason is kept with the answer, for whoever checks the run."""
    reasons = {_UNNAMED: "it is repaid within days and the company nets it"}
    model = scripted(lambda *_: _call(SUBMIT, _submit(CURRENT_PART, reasons=reasons)))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.reasons == reasons
    assert outcome.judgement is not None
    assert [doubt.key for doubt in outcome.judgement.doubts] == [_UNNAMED]


def test_an_answer_code_refuses_three_times_goes_to_a_person(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The agent is told why each time, and how often it may still answer."""
    model = scripted(lambda *_: _call(SUBMIT, _submit(CURRENT_PART)))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert outcome.verdict is Verdict.REFUSED
    assert outcome.spent.turns == MAX_ANSWERS == 3
    assert _texts(model.sent[1]).endswith("You may answer 2 more times.")
    assert _texts(model.sent[2]).endswith("You may answer 1 more time.")
    # The last answer and code's reading of it are kept all the same.
    assert outcome.judgement is not None and not outcome.judgement.kept


# An answer with nothing in it, as the agent gave after its answer on McDonald's
# total debt in the run `debt-3`: every day is left without an amount.
_PLACEHOLDER: dict[str, object] = {
    "answer": "lines",
    "lines": [],
    "page_amounts": [],
    "not_stated": [],
    "reasons": [],
    "reason": "placeholder",
}


def test_an_answer_code_keeps_stands_behind_an_empty_answer_of_the_same_reply(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer code can keep is the answer, wherever it stands in the reply."""
    kept = _submit(COMMERCIAL_PAPER, CURRENT_PART)
    model = scripted(lambda *_: _calls((SUBMIT, _PLACEHOLDER), (SUBMIT, kept)))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.arguments == kept
    assert outcome.spent.turns == 1


def test_an_answer_code_keeps_stands_behind_the_third_answer_it_refused(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The third refusal ends the conversation, and the reply's next answer is read all the same."""
    kept = _submit(COMMERCIAL_PAPER, CURRENT_PART)

    def play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
        if turn < MAX_ANSWERS:
            return _call(SUBMIT, _submit(CURRENT_PART))
        return _calls((SUBMIT, _PLACEHOLDER), (SUBMIT, kept))

    outcome = work_figure(
        TOTAL_DEBT, desk_of(poc2_alpha), scripted(play), _ledger(tmp_path), "trial"
    )

    assert outcome.verdict is Verdict.KEPT
    assert outcome.arguments == kept
    assert outcome.spent.turns == MAX_ANSWERS


def test_an_answer_code_keeps_stands_behind_any_number_it_refused_in_one_reply(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """Three answers refused and a fourth kept, all in one reply."""
    refused = (SUBMIT, _submit(CURRENT_PART))
    kept = _submit(COMMERCIAL_PAPER, CURRENT_PART)
    model = scripted(lambda *_: _calls(refused, refused, refused, (SUBMIT, kept)))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.arguments == kept


def test_of_two_answers_code_can_keep_the_first_is_the_answer(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The second is not read: its lines and its reasons are not the conversation's."""
    first = _submit(COMMERCIAL_PAPER, CURRENT_PART)
    second = _submit(CURRENT_PART, reasons={_UNNAMED: "it is repaid within days"})
    model = scripted(lambda *_: _calls((SUBMIT, first), (SUBMIT, second)))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.arguments == first and outcome.reasons == {}


def test_a_reply_of_answers_code_cannot_keep_uses_up_one_attempt_for_each(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """Two refused in the first reply and the third in the second: it goes to a person."""
    model = scripted(lambda *_: _calls((SUBMIT, _submit(CURRENT_PART)), (SUBMIT, _PLACEHOLDER)))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert outcome.verdict is Verdict.REFUSED
    assert outcome.spent.turns == 2
    assert _texts(model.sent[1]).endswith("You may answer 1 more time.")


def test_a_kind_code_keeps_is_not_replaced_by_a_second_kind_of_the_same_reply(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The conversation on the kind of company goes by the same rule."""
    kept: dict[str, object] = {
        "kind": "ordinary",
        "left_out": False,
        "reason": "it sells equipment and services",
        "tag": "",
        "filing": "",
        "page": "",
        "line": 0,
        "words": "",
    }
    # A lender that is not left out: code would refuse it.
    after = {**kept, "kind": "lender_or_insurer", "tag": COMMERCIAL_PAPER}
    model = scripted(lambda *_: _calls((SUBMIT_KIND, kept), (SUBMIT_KIND, after)))

    outcome = work_kind(desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.answer is not None and outcome.answer.kind is Kind.ORDINARY
    assert outcome.arguments == kept


def test_the_agent_may_say_it_cannot_tell(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The company goes to a person with the agent's reason."""
    arguments: dict[str, object] = {
        "answer": "cannot_tell",
        "lines": [],
        "page_amounts": [],
        "not_stated": [],
        "reasons": [],
        "reason": "two notes state different amounts",
    }
    model = scripted(lambda *_: _call(SUBMIT, arguments))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert (outcome.verdict, outcome.note) == (
        Verdict.CANNOT_TELL,
        "two notes state different amounts",
    )
    assert outcome.judgement is None


def test_a_conversation_without_an_answer_is_not_settled_and_says_why(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The model ends its turn twice without calling a tool."""
    model = scripted(lambda *_: Reply("I think it is the current part.", (), "end_turn", _USAGE))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path), "trial")

    assert (outcome.verdict, outcome.note) == (
        Verdict.NOT_SETTLED,
        "the model ended its turn twice without an answer",
    )
    assert outcome.spent.turns == 2
    assert not outcome.spent.stopped_for_money


def test_no_request_is_made_once_the_money_is_spent(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """The first request takes the ledger past its limit, and no second one is made."""
    model = scripted(lambda *_: _call(TRY_LINES, _lines(CURRENT_PART)))

    outcome = work_figure(
        TOTAL_DEBT, desk_of(poc2_alpha), model, _ledger(tmp_path, "0.000001"), "trial"
    )

    assert outcome.verdict is Verdict.NOT_SETTLED
    assert outcome.spent.stopped_for_money
    assert outcome.spent.turns == 1
    assert outcome.note == "the money limit of the trial was reached"


def test_a_saved_answer_is_judged_again_with_no_request(poc2_alpha: CompanyFilings) -> None:
    """From what the model wrote: the code of the day reads it."""
    desk = desk_of(poc2_alpha)

    kept = replay_figure(TOTAL_DEBT, desk, _submit(COMMERCIAL_PAPER, CURRENT_PART), Pages())
    refused = replay_figure(TOTAL_DEBT, desk, _submit(CURRENT_PART), Pages())

    assert (kept.verdict, refused.verdict) == (Verdict.KEPT, Verdict.REFUSED)
    assert kept.spent.turns == 0
    with pytest.raises(ToolError, match="'read' is one of"):
        replay_figure(
            TOTAL_DEBT,
            desk,
            {"answer": "lines", "lines": [{"read": "as_is"}], "reason": ""},
            Pages(),
        )


def test_the_tools_show_every_line_and_any_line_on_every_wanted_day(
    poc2_alpha: CompanyFilings,
) -> None:
    """By nothing, by tags and by words."""
    tools = figure_tools(TOTAL_DEBT, desk_of(poc2_alpha), Pages())

    under = tools[SHOW_LINES_OVER_TIME]({"lines": ""}).text
    by_tag = tools[SHOW_LINES_OVER_TIME](
        {"lines": f"{COMMERCIAL_PAPER}, us-gaap:LongTermDebtNoncurrent us-gaap:Nothing"}
    ).text
    by_words = tools[SHOW_LINES_OVER_TIME]({"lines": "commercial | payable"}).text
    listed = tools[LIST_LINES]({"words": ""}).text
    some = tools[LIST_LINES]({"words": "longtermdebt"}).text

    assert under.startswith(
        "The lines of the balance sheets whose name speaks of borrowing. Amounts in millions;"
    )
    # The commercial paper, the current part and the long-term debt.
    assert under.count("\n") == 4
    assert by_tag.startswith(
        "The lines asked for. No report states a balance for: us-gaap:Nothing. Amounts"
    )
    assert f"| {COMMERCIAL_PAPER} |" in by_tag and "LongTermDebtNoncurrent |" in by_tag
    assert by_words.startswith("2 lines with 'commercial | payable'.")
    assert listed.startswith("5 lines state a balance")
    assert some.startswith("2 lines state a balance")
    with pytest.raises(ToolError, match="'lines' has to be given, as text"):
        tools[SHOW_LINES_OVER_TIME]({})


def test_the_tools_show_a_line_printed_by_parts_with_its_parts(
    poc2_by_parts: CompanyFilings,
) -> None:
    """ADR 0140: asked for Ford's debt, the tool said that no report states a balance."""
    debt = "us-gaap:DebtCurrent"
    maker = "us-gaap:StatementBusinessSegmentsAxis=alph:MakerMember"
    desk = desk_of(poc2_by_parts)
    tools = figure_tools(TOTAL_DEBT, desk, Pages())

    under = tools[SHOW_LINES_OVER_TIME]({"lines": ""}).text
    by_tag = tools[SHOW_LINES_OVER_TIME]({"lines": debt}).text
    as_written = tools[SHOW_LINES_OVER_TIME]({"lines": f"{debt}[{maker}]"}).text
    listed = tools[LIST_LINES]({"words": ""}).text

    assert len(desk.parts[Side.OWED]) == 5 and len(desk.listed(TOTAL_DEBT)) == len(desk.lines) + 5
    # The five parts: the payables and the sum of the current liabilities are no borrowing.
    assert under.count("\n") == 6
    assert by_tag.startswith(
        "The lines asked for. 5 of the 5 parts of the company they are stated for are shown, "
        "the largest, each as tag[part]. Amounts in millions;"
    )
    assert "No report states a balance" not in by_tag
    assert (
        f"| {debt}[{maker}] | current liabilities, by part | 100 | 100 | 100 | 100 | - | - | - | -"
    ) in by_tag
    # A tag written with its part is the tag: every part of it is shown.
    assert as_written == by_tag
    assert "5 more rows, marked 'by part'" in listed


def test_the_tools_search_every_report_and_try_an_answer(poc2_alpha: CompanyFilings) -> None:
    """Trying changes nothing and ends nothing."""
    tools = figure_tools(TOTAL_DEBT, desk_of(poc2_alpha), Pages())

    searched = tools[SEARCH_ALL_REPORTS]({"words": "commercial paper"})
    tried = tools[TRY_LINES](_lines(COMMERCIAL_PAPER, CURRENT_PART))

    assert searched.text.startswith("Tagged lines found in all reports: 1.")
    assert tried.text.startswith("Code would keep this answer.")
    assert not tried.done
    assert set(tools) == {spec.name for spec in figure_specs(TOTAL_DEBT)} - {SUBMIT}


def test_the_kind_of_a_company_is_asked_with_its_profile_and_kept_where_it_holds(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Scripted
) -> None:
    """A lender that is not left out is refused, mended, and kept."""

    def play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
        answer: dict[str, object] = {
            "kind": "lender_or_insurer",
            "left_out": turn > 1,
            "reason": "it takes deposits and lends them",
            "tag": COMMERCIAL_PAPER,
            "filing": "",
            "page": "",
            "line": 0,
            "words": "",
        }
        return _call(SUBMIT_KIND, answer)

    model = scripted(play)
    ledger = _ledger(tmp_path)

    outcome = work_kind(desk_of(poc2_alpha), model, ledger, "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.answer is not None
    assert (outcome.answer.kind, outcome.answer.left_out) == (Kind.LENDER_OR_INSURER, True)
    assert model.opened == [(SYSTEM_KIND, KIND_SPECS)]
    opening = _texts(model.sent[0])
    assert opening.startswith("The company is Alpha. Say what kind of business it is")
    assert "Industry: the saved filings state none." in opening
    assert "each line with its share of total assets:" in opening
    assert _texts(model.sent[1]) == (
        "Code would not keep this answer:\n- a lender or an insurer is left out\n"
        "You may answer 2 more times."
    )
    assert outcome.spent.turns == 2
    rows = (tmp_path / "ledger.csv").read_text(encoding="utf-8").splitlines()
    assert rows[1].split(",")[2] == "0000001001-kind"


def test_a_saved_answer_on_the_kind_is_judged_again_with_no_request(
    poc2_alpha: CompanyFilings,
) -> None:
    """An ordinary company needs a reason and nothing else."""
    desk = desk_of(poc2_alpha)
    arguments: dict[str, object] = {"kind": "ordinary", "left_out": False, "reason": "a maker"}

    kept = replay_kind(desk, {**arguments, "line": 0}, Pages())
    refused = replay_kind(desk, {**arguments, "left_out": True, "line": 0}, Pages())

    assert (kept.verdict, kept.refusals) == (Verdict.KEPT, ())
    assert refused.verdict is Verdict.REFUSED
    assert refused.refusals == ("an ordinary company is not left out; say which kind it is",)


def test_the_tools_of_the_kind_show_the_profile_and_search(poc2_alpha: CompanyFilings) -> None:
    """What says what kind of business it is, and a search of every report."""
    tools = kind_tools(desk_of(poc2_alpha), Pages())

    assert tools[SHOW_COMPANY_PROFILE]({}).text.startswith("Industry: the saved filings")
    assert tools[SEARCH_ALL_REPORTS]({"words": "payable"}).text.startswith("Tagged lines found")
    assert set(tools) == {spec.name for spec in KIND_SPECS} - {SUBMIT_KIND}


def test_the_model_is_told_when_its_requests_run_out() -> None:
    """From four left; with one left it is told to answer."""
    assert running_out(5) is None
    assert running_out(4) == (
        "You have 4 requests left. Stop looking, and give the answer you have."
    )
    assert running_out(1) == "This is your last request. Give your answer now."
