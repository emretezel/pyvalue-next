"""Tests for the agent's ``fixer`` and ``answers``: one case, its answer, and its saved file.

The model is a stand-in that says what each test writes for it. The company
is Alpha Corp, made up by hand: its capital expenditure is under a standard
tag in 2024 and under a tag of its own in 2025.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Protocol

import pytest

from pyvalue.poc.agent.answers import ANSWERS_FOLDER, answer_file, load_answer, save_answer
from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, ToolSpec, Usage
from pyvalue.poc.agent.fixer import (
    MAX_TURNS,
    Outcome,
    Verdict,
    budget_words,
    fix,
    running_out,
)
from pyvalue.poc.agent.ledger import LEDGER_FILE, Ledger
from pyvalue.poc.agent.model import OPUS, SONNET, cost
from pyvalue.poc.agent.prompt import SYSTEM, brief
from pyvalue.poc.agent.tools import SPECS, Desk
from pyvalue.poc.cases import cases
from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import PlainMapping, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.poc.pipeline import checked
from pyvalue.statements.figures import Figure

type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]
type Play = Callable[[str, int, str | Sequence[ToolResult]], Reply]

_REVENUE: str = "us-gaap:Revenues"
_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
_OWN_CAPEX: str = "alph:PurchasesOfEquipment"
_USAGE = Usage(input=1_000, output=100, cache_read=4_000, cache_write=500)

# The right answer, and one that loses the amount of 2024.
_RIGHT = AgentRow(
    Figure.CAPITAL_EXPENDITURE, RowKind.READ_AS, (Term(_OWN_CAPEX, 1),), date(2025, 1, 1)
)
_TOO_WIDE = AgentRow(Figure.CAPITAL_EXPENDITURE, RowKind.READ_AS, (Term(_OWN_CAPEX, 1),))


class _Scripted(Model, Protocol):
    """What the ``scripted`` fixture makes: a model that also keeps what it was given."""

    opened: list[tuple[str, tuple[ToolSpec, ...]]]
    sent: list[str | tuple[ToolResult, ...]]


@pytest.fixture
def desk(poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping) -> Desk:
    """Return the case of Alpha's capital expenditure, absent from 2025."""
    filings = poc_filings(
        [
            *poc_year(2024, {_REVENUE: (100, 200, 300, 400), _CAPEX: (5, 10, 15, 20)}),
            *poc_year(2025, {_REVENUE: (100, 200, 300, 400), _OWN_CAPEX: (6, 12, 18, 24)}),
        ]
    )
    state = checked(filings, poc_mapping)
    case = next(
        each
        for each in cases(filings.company, state.problems)
        if each.figure is Figure.CAPITAL_EXPENDITURE
    )
    return Desk(filings, poc_mapping, (), case, state)


@pytest.fixture
def ledger(tmp_path: Path) -> Ledger:
    """Return an empty ledger with the trial's limit."""
    return Ledger(tmp_path / LEDGER_FILE)


def _as_written(row: AgentRow) -> dict[str, object]:
    """Write a row as a model writes it."""
    return {
        "figure": row.figure.value,
        "kind": row.kind.value,
        "tags": [{"tag": term.tag, "sign": "+" if term.weight > 0 else "-"} for term in row.terms],
        "since": "" if row.since is None else row.since.isoformat(),
        "until": "" if row.until is None else row.until.isoformat(),
    }


def _asks(name: str, arguments: dict[str, object]) -> Reply:
    """A reply that asks for one tool."""
    return Reply("", (ToolCall("call", name, arguments),), "tool_use", _USAGE)


def _submits(
    *rows: AgentRow, answer: str = "rows", reason: str = "its own line from 2025"
) -> Reply:
    """A reply that gives an answer."""
    return _asks(
        "submit",
        {
            "answer": answer,
            "rows": [_as_written(row) for row in rows],
            "label": "Purchases of equipment",
            "filing": "0001001001-26-010100",
            "reason": reason,
        },
    )


def _in_turn(*replies: Reply) -> Play:
    """A script: the replies in order, the last one again where the model is asked further."""
    return lambda opening, turn, sent: replies[min(turn, len(replies)) - 1]


def test_a_model_that_looks_tries_and_answers_rightly_has_its_rows_kept(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """Three requests: the figure's history, a trial of the row, the answer."""
    model = scripted(
        _in_turn(
            _asks("show_history", {"name": "capital_expenditure"}),
            _asks("try_rows", {"rows": [_as_written(_RIGHT)]}),
            _submits(_RIGHT),
        )
    )

    outcome = fix(desk, model, ledger, "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.rows == (_RIGHT,)
    assert (outcome.label, outcome.filing) == ("Purchases of equipment", "0001001001-26-010100")
    assert outcome.reason == "its own line from 2025"
    assert outcome.refusals == ()
    assert outcome.turns == 3
    # Every request is in the ledger, at the model's prices.
    assert outcome.cost == 3 * cost(OPUS, _USAGE) == ledger.spent
    assert len(ledger.path.read_text(encoding="utf-8").splitlines()) == 1 + 3
    assert outcome.case == desk.case.key
    # The model was given the prompt, the five tools, and the case.
    assert model.opened == [(SYSTEM, SPECS)]
    # ... which ends by saying how many requests it may take (ADR 0101).
    assert model.sent[0] == f"{brief(desk)}\n\n{budget_words(MAX_TURNS)}"
    # What it tried was judged as its answer is.
    tried = model.sent[2]
    assert isinstance(tried, tuple)
    assert tried[0].text.startswith("Code would keep this answer.")


def test_rows_code_refuses_go_back_with_the_reasons_and_the_model_answers_once_more(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """The refusal is the answer tool's result, in the same conversation."""
    model = scripted(_in_turn(_submits(_TOO_WIDE), _submits(_RIGHT)))

    outcome = fix(desk, model, ledger, "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.rows == (_RIGHT,)
    assert outcome.turns == 2
    refused = model.sent[1]
    assert isinstance(refused, tuple)
    assert refused[0].text.startswith("Code would refuse this answer:")
    assert "- lost: capital_expenditure of 20000000" in refused[0].text
    assert refused[0].text.endswith("You may answer once more: another answer, or cannot_tell.")
    assert not refused[0].is_error


def test_rows_code_refuses_twice_send_the_case_to_a_person(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """Two attempts, and no third: the last rows and the reasons are kept for the review."""
    model = scripted(_in_turn(_submits(_TOO_WIDE), _submits(_TOO_WIDE)))

    outcome = fix(desk, model, ledger, "trial")

    assert outcome.verdict is Verdict.REFUSED
    assert outcome.rows == (_TOO_WIDE,)
    assert any(reason.startswith("lost: capital_expenditure") for reason in outcome.refusals)
    assert outcome.turns == 2


def test_a_model_that_cannot_tell_says_so_and_the_case_goes_to_a_person(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """A good answer: nothing is tried, and the reason is kept."""
    model = scripted(
        _in_turn(
            _submits(answer="cannot_tell", reason="two lines could be it, and no sum says which")
        )
    )

    outcome = fix(desk, model, ledger, "trial")

    assert outcome.verdict is Verdict.CANNOT_TELL
    assert outcome.rows == ()
    assert outcome.reason == "two lines could be it, and no sum says which"
    assert outcome.turns == 1


def test_a_model_that_never_answers_is_stopped_and_the_case_is_not_settled(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """Code ends the case, not the model: the requests it may take are counted."""
    model = scripted(_in_turn(_asks("show_history", {"name": "capital_expenditure"})))

    outcome = fix(desk, model, ledger, "trial", max_turns=3)

    assert outcome.verdict is Verdict.NOT_SETTLED
    assert outcome.reason == "no answer within the requests a case may take"
    assert outcome.turns == 3
    assert outcome.cost == 3 * cost(OPUS, _USAGE)


def test_the_case_says_how_many_requests_it_may_take_and_when_they_run_out(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """Thirty-two where a run does not say, told at the start and again near the end (ADR 0101)."""
    model = scripted(_in_turn(_asks("show_history", {"name": "capital_expenditure"})))

    fix(desk, model, ledger, "trial", max_turns=6)

    opening, *results = model.sent
    assert isinstance(opening, str)
    assert opening.endswith(budget_words(6))
    assert "You may make 6 requests in this case" in opening
    # What came with the results before the requests 2 to 6, which had 5 to 1 left.
    told = [
        each[-1].text.partition("\n\n")[2] if "\n\n" in each[-1].text else None
        for each in results
        if not isinstance(each, str)
    ]
    assert told == [running_out(left) for left in (5, 4, 3, 2, 1)]
    assert told[0] is None
    assert told[1] is not None and told[1].startswith("You have 4 requests left in this case.")
    assert told[4] is not None and told[4].startswith("This is your last request in this case.")
    assert MAX_TURNS == 32


def test_rows_refused_once_and_never_answered_again_stay_refused(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """The conversation ended before a second answer: the first one stands as refused."""
    model = scripted(
        _in_turn(_submits(_TOO_WIDE), _asks("show_history", {"name": "capital_expenditure"}))
    )

    outcome = fix(desk, model, ledger, "trial", max_turns=3)

    assert outcome.verdict is Verdict.REFUSED
    assert outcome.rows == (_TOO_WIDE,)
    assert outcome.refusals


def test_no_request_is_made_for_a_case_when_the_money_is_spent(
    desk: Desk, tmp_path: Path, scripted: Callable[..., _Scripted]
) -> None:
    """A ledger at its limit: the case is not settled, and costs nothing."""
    spent = Ledger(tmp_path / LEDGER_FILE, Decimal("0.001"))
    spent.record("before", "another", OPUS, 1, _USAGE)
    model = scripted(_in_turn(_submits(_RIGHT)))

    outcome = fix(desk, model, spent, "trial")

    assert outcome.verdict is Verdict.NOT_SETTLED
    assert outcome.reason == "the money limit of the run was reached"
    assert (outcome.turns, outcome.cost, model.sent) == (0, Decimal(0), [])


def test_an_answer_that_is_not_in_the_form_is_told_back_and_can_be_given_again(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """Rows without a row, or an answer that is neither: an error, and the case goes on."""
    model = scripted(_in_turn(_submits(), _submits(answer="maybe"), _submits(_RIGHT)))

    outcome = fix(desk, model, ledger, "trial")

    assert outcome.verdict is Verdict.KEPT
    first, second = model.sent[1], model.sent[2]
    assert isinstance(first, tuple) and isinstance(second, tuple)
    assert (first[0].text, first[0].is_error) == (
        "An answer of rows names a row or a page amount. Else answer cannot_tell.",
        True,
    )
    assert second[0].text == "'answer' is rows or cannot_tell."


# --- Saved answers -----------------------------------------------------------------------------


def _kept(desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]) -> Outcome:
    """Work the case to a kept answer."""
    model = scripted(
        _in_turn(_asks("show_history", {"name": "capital_expenditure"}), _submits(_RIGHT))
    )
    return fix(desk, model, ledger, "trial")


def test_an_answer_comes_back_from_its_file_marked_saved_and_costing_nothing(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted], tmp_path: Path
) -> None:
    """A second run reads the file and asks nothing (ADR 0038)."""
    outcome = _kept(desk, ledger, scripted)
    path = answer_file(tmp_path, desk, OPUS, "effort=medium")

    save_answer(path, outcome)
    read = load_answer(path)

    assert read is not None
    assert (read.verdict, read.rows, read.label, read.filing, read.reason) == (
        outcome.verdict,
        outcome.rows,
        outcome.label,
        outcome.filing,
        outcome.reason,
    )
    assert (read.turns, read.usage) == (2, outcome.usage)
    assert (read.saved, read.cost, read.talk) == (True, Decimal(0), None)
    # The conversation is in the file, for a person to read.
    written = path.read_text(encoding="utf-8")
    assert '"name": "show_history"' in written
    assert "fiscal year to 2025-12-31 | - | no amount" in written
    assert path.parent == tmp_path / ANSWERS_FOLDER
    assert path.name.startswith("0000001001-capital_expenditure-")


def test_a_saved_answer_keeps_the_part_a_tag_is_read_for(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted], tmp_path: Path
) -> None:
    """ADR 0070: a row that names a part comes back as it was; an older file has no part."""
    part = "srt:ProductOrServiceAxis=us-gaap:ProductMember"
    row = AgentRow(
        Figure.COST_OF_REVENUE,
        RowKind.READ_AS,
        (Term("us-gaap:OtherCost", 1), Term("us-gaap:Cost", 1, part)),
    )
    outcome = replace(_kept(desk, ledger, scripted), rows=(row,))
    path = tmp_path / "answer.json"

    save_answer(path, outcome)
    read = load_answer(path)

    assert read is not None
    assert read.rows == (row,)

    # An answer saved before a tag could name a part says nothing of one.
    earlier = outcome.rows[0].terms[0]
    path.write_text(
        path.read_text(encoding="utf-8").replace('"breakdown": null,', ""), encoding="utf-8"
    )
    older = load_answer(path)
    assert older is not None
    assert older.rows[0].terms[0] == earlier


def test_an_answers_file_is_named_by_what_the_model_was_given(desk: Desk, tmp_path: Path) -> None:
    """The same inputs find the file; another model, setting or row kept before does not."""
    path = answer_file(tmp_path, desk, OPUS, "effort=medium")
    after_a_row = Desk(desk.filings, desk.mapping, (_RIGHT,), desk.case, desk.before)

    assert answer_file(tmp_path, desk, OPUS, "effort=medium") == path
    assert (
        len(
            {
                path,
                answer_file(tmp_path, desk, SONNET, "effort=medium"),
                answer_file(tmp_path, desk, OPUS, "effort=low"),
                answer_file(tmp_path, after_a_row, OPUS, "effort=medium"),
            }
        )
        == 4
    )


def test_no_file_is_no_saved_answer_and_a_file_of_something_else_is_refused(tmp_path: Path) -> None:
    """A case never asked is asked; a file that cannot be read stops the run."""
    assert load_answer(tmp_path / "none.json") is None
    for content in (
        "not json",
        "[1, 2]",
        '{"case": "c"}',
        '{"rows": [], "usage": {}, "refusals": []}',
    ):
        path = tmp_path / "answer.json"
        path.write_text(content, encoding="utf-8")
        with pytest.raises(PocError, match="saved answer"):
            load_answer(path)


def test_a_case_with_no_answer_is_saved_too(
    desk: Desk, ledger: Ledger, scripted: Callable[..., _Scripted], tmp_path: Path
) -> None:
    """Refused rows keep their days and signs, and the reasons code gave."""
    model = scripted(_in_turn(_submits(_TOO_WIDE), _submits(_TOO_WIDE)))
    outcome = fix(desk, model, ledger, "trial")
    path = tmp_path / "answer.json"

    save_answer(path, outcome)
    read = load_answer(path)

    assert read is not None
    assert (read.verdict, read.rows, read.refusals) == (
        Verdict.REFUSED,
        (_TOO_WIDE,),
        outcome.refusals,
    )


# --- An answer that quotes a number from a page (ADR 0070) --------------------------------------

_YEARLY: str = "0001001001-26-010100"
_FROM_THE_PAGE = PageAmount(
    Figure.COST_OF_REVENUE,
    _YEARLY,
    date(2025, 1, 1),
    date(2025, 12, 31),
    (
        PrintedNumber("annual-report-2015.htm", 7, "190", 1),
        PrintedNumber("annual-report-2015.htm", 8, "350", 1),
    ),
    Scale.MILLIONS,
)


@pytest.fixture
def unprinted(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping, saved_pages: Path
) -> Desk:
    """Return the case of Alpha's gross profit: no tag gives its cost of revenue, its page does."""
    reports = poc_year(2025, {_REVENUE: (250, 500, 750, 1000)})
    reports[-1] = replace(reports[-1], path=saved_pages)
    filings = poc_filings(reports)
    state = checked(filings, poc_mapping)
    case = next(
        each
        for each in cases(filings.company, state.problems)
        if each.figure is Figure.GROSS_PROFIT
    )
    return Desk(filings, poc_mapping, (), case, state)


def _quotes(*numbers: tuple[int, str]) -> Reply:
    """A reply that answers with a page amount: the lines of the old annual report, and quotes."""
    return _asks(
        "submit",
        {
            "answer": "rows",
            "rows": [],
            "page_amounts": [
                {
                    "figure": "cost_of_revenue",
                    "filing": _YEARLY,
                    "first_day": "2025-01-01",
                    "last_day": "2025-12-31",
                    "scale": "millions",
                    "numbers": [
                        {
                            "page": "annual-report-2015.htm",
                            "line": line,
                            "printed": printed,
                            "sign": "+",
                        }
                        for line, printed in numbers
                    ],
                }
            ],
            "label": "Equipment; Other cost of services",
            "filing": _YEARLY,
            "reason": "no tag gives the cost lines; the page prints them",
        },
    )


def test_an_answer_that_quotes_a_page_is_kept_when_the_numbers_stand_there(
    unprinted: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """The model looks in the page and answers with what it prints; code adds the numbers up."""
    model = scripted(
        _in_turn(
            _asks("search_pages", {"filing": _YEARLY, "words": "cost of services", "page": ""}),
            _quotes((7, "190"), (8, "350")),
        )
    )

    outcome = fix(unprinted, model, ledger, "trial")

    assert outcome.verdict is Verdict.KEPT
    assert (outcome.rows, outcome.amounts) == ((), (_FROM_THE_PAGE,))
    assert outcome.amounts[0].value == 540_000_000
    # The search showed the lines the answer quotes.
    searched = model.sent[1]
    assert isinstance(searched, tuple)
    assert "8:   Other cost of services | 350 | 340" in searched[0].text


def test_a_quote_that_does_not_stand_in_the_page_goes_back_and_can_be_mended(
    unprinted: Desk, ledger: Ledger, scripted: Callable[..., _Scripted]
) -> None:
    """A mistyped number is refused with its line; the second answer is kept."""
    model = scripted(_in_turn(_quotes((7, "191"), (8, "350")), _quotes((7, "190"), (8, "350"))))

    outcome = fix(unprinted, model, ledger, "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.amounts == (_FROM_THE_PAGE,)
    refused = model.sent[1]
    assert isinstance(refused, tuple)
    assert "line 7 of annual-report-2015.htm: '191' does not stand in the line" in refused[0].text
    assert refused[0].text.endswith("You may answer once more: another answer, or cannot_tell.")


def test_a_saved_answer_keeps_its_page_amounts(
    unprinted: Desk, ledger: Ledger, scripted: Callable[..., _Scripted], tmp_path: Path
) -> None:
    """A second run reads the amounts back as they were kept."""
    outcome = fix(unprinted, scripted(_in_turn(_quotes((7, "190"), (8, "350")))), ledger, "trial")
    path = answer_file(tmp_path, unprinted, OPUS, "effort=medium")

    save_answer(path, outcome)
    read = load_answer(path)

    assert read is not None
    assert (read.verdict, read.rows, read.amounts) == (Verdict.KEPT, (), (_FROM_THE_PAGE,))
    # A page amount kept before changes what the next case of the company is given.
    after = replace(unprinted, kept_amounts=(_FROM_THE_PAGE,))
    assert answer_file(tmp_path, after, OPUS, "effort=medium") != path
