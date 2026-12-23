"""One case from start to finish: the conversation, the answer, and its judgement (ADR 0068).

The fixer opens a conversation with the prompt and the tools, lets the
loop run it, and judges the answer:

- ``kept``: the rows passed code's check (``accept``).
- ``refused``: the model answered with rows twice, and code refused both.
- ``cannot_tell``: the model said so. A good answer: a person looks.
- ``not_settled``: no answer came: the turns ran out, the money did, the
  reply was cut off, or the model declined.

The answer is judged inside the answer tool. A refusal goes back to the model
as that tool's result, with the reasons, and the model may answer once more
in the same conversation, where it still has everything it looked at.

Author: Emre Tezel
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum

from pyvalue.poc.agent.answer_form import parse_amounts, parse_rows, text_of
from pyvalue.poc.agent.conversation import Model, Reply, Usage
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.agent.loop import Stopped, Talk, ToolError, ToolOutput, talk
from pyvalue.poc.agent.prompt import SYSTEM, brief
from pyvalue.poc.agent.tools import (
    CANNOT_TELL,
    ROWS,
    SPECS,
    SUBMIT,
    Desk,
    reading_tools,
    trial_text,
    try_answer,
)
from pyvalue.poc.overrides import AgentRow
from pyvalue.poc.page_amounts import PageAmount
from pyvalue.poc.pages import Pages

# How many requests a case may take, and how many answers with rows. Twelve
# requests were enough for five tools on two models and all used by a third
# in one case; with the two tools that read the pages it was sixteen (ADR
# 0070). On every US company 13 of 1,598 cases ended at sixteen with no
# answer, most of them one request short of the answer they were trying: a
# figure made of several lines under other tags in every stretch of years
# takes a request for each stretch. It is thirty-two since ADR 0101, and the
# model is told the number, and again as they run out.
MAX_TURNS: int = 32
MAX_ANSWERS: int = 2

# From how many requests left the model is told that they are running out.
_WARN_FROM: int = 4


class Verdict(StrEnum):
    """How a case ended."""

    KEPT = "kept"
    REFUSED = "refused"
    CANNOT_TELL = "cannot_tell"
    NOT_SETTLED = "not_settled"


@dataclass(frozen=True, slots=True)
class Outcome:
    """How one case ended.

    Attributes:
        case: The case's name (``Case.key``).
        model: The model that was asked.
        verdict: How it ended.
        rows: The rows kept; for a refused case, the rows last answered with.
        label: The words the answer rests on.
        filing: The report those words are in.
        reason: The model's reason; for a case with no answer, why none came.
        refusals: Why code refused the last answer, where it did.
        turns: How many requests were made.
        usage: Their tokens.
        cost: What they cost, in US dollars; nothing for an answer read from
            a saved file.
        saved: Whether the answer was read from a saved file, and nothing
            was asked.
        talk: The conversation; None for a saved answer.
        amounts: The page amounts kept with the rows (ADR 0070); for a
            refused case, those last answered with.
    """

    case: str
    model: str
    verdict: Verdict
    rows: tuple[AgentRow, ...]
    label: str
    filing: str
    reason: str
    refusals: tuple[str, ...]
    turns: int
    usage: Usage
    cost: Decimal
    saved: bool = False
    talk: Talk | None = None
    amounts: tuple[PageAmount, ...] = ()


@dataclass(slots=True)
class _Answered:
    """What the answer tool has heard so far in one case."""

    verdict: Verdict | None = None
    rows: tuple[AgentRow, ...] = ()
    amounts: tuple[PageAmount, ...] = ()
    label: str = ""
    filing: str = ""
    reason: str = ""
    refusals: tuple[str, ...] = ()
    answers: int = field(default=0)


def budget_words(max_turns: int) -> str:
    """Say, at the end of a case's opening words, how many requests the case may take."""
    return (
        f"You may make {max_turns} requests in this case, each with several tool calls. Try an "
        "answer with try_rows well before they run out, and keep the last for submit."
    )


def running_out(left: int) -> str | None:
    """Say what the model is told as its requests run out; None while there are enough.

    Args:
        left: How many requests are left, the one about to be made included.
    """
    if left > _WARN_FROM:
        return None
    if left == 1:
        return (
            "This is your last request in this case. Call submit now: the rows that try_rows "
            "kept, or cannot_tell with what is missing."
        )
    return (
        f"You have {left} requests left in this case. Stop looking: try the answer you have "
        "with try_rows, and give it with submit. Mend the fiscal years even where the newest "
        "twelve months stay open."
    )


# Why no answer came, in words for the review list.
_WHY: Mapping[Stopped, str] = {
    Stopped.TURNS: "no answer within the requests a case may take",
    Stopped.MONEY: "the money limit of the run was reached",
    Stopped.NO_ANSWER: "the model ended its turn twice without an answer",
    Stopped.CUT_OFF: "the model's reply was cut off",
    Stopped.DECLINED: "the model declined the request",
}


def fix(
    desk: Desk, model: Model, ledger: Ledger, run: str, *, max_turns: int = MAX_TURNS
) -> Outcome:
    """Work one case with a model, and judge its answer.

    Args:
        desk: The case, with the company loaded and checked.
        model: The model to ask.
        ledger: Where every request is written, and which says when to stop.
        run: The run's name, for the ledger.
        max_turns: The most requests the case may take.

    Raises:
        PocError: If the model cannot be asked, or the ledger not written.
    """
    heard = _Answered()
    # The pages the model looks at and those an answer quotes are the same,
    # read once for the case.
    pages = Pages()

    def submit(arguments: Mapping[str, object]) -> ToolOutput:
        answer = text_of(arguments, "answer")
        if answer not in (ROWS, CANNOT_TELL):
            raise ToolError(f"'answer' is {ROWS} or {CANNOT_TELL}.")
        heard.label = text_of(arguments, "label")
        heard.filing = text_of(arguments, "filing")
        heard.reason = text_of(arguments, "reason")
        if answer == CANNOT_TELL:
            heard.verdict = Verdict.CANNOT_TELL
            return ToolOutput("Noted. The case goes to a person.", done=True)
        rows = parse_rows(arguments)
        amounts = parse_amounts(arguments)
        if not rows and not amounts:
            raise ToolError(
                f"An answer of {ROWS} names a row or a page amount. Else answer {CANNOT_TELL}."
            )
        trial = try_answer(desk, rows, amounts, pages)
        heard.rows = rows
        heard.amounts = amounts
        heard.refusals = trial.refusals
        heard.answers += 1
        if trial.kept:
            heard.verdict = Verdict.KEPT
            return ToolOutput("Code kept the answer.", done=True)
        if heard.answers >= MAX_ANSWERS:
            heard.verdict = Verdict.REFUSED
            return ToolOutput(
                "Code refused the answer again. The case goes to a person.", done=True
            )
        return ToolOutput(
            f"{trial_text(trial)}\nYou may answer once more: another answer, or {CANNOT_TELL}."
        )

    used = Usage()
    spent = Decimal(0)

    def asked(turn: int, reply: Reply) -> None:
        nonlocal used, spent
        used += reply.usage
        spent += ledger.record(run, desk.case.key, model.name, turn, reply.usage)

    conversation = model.open(SYSTEM, SPECS)
    held = talk(
        conversation,
        f"{brief(desk)}\n\n{budget_words(max_turns)}",
        {**reading_tools(desk, pages), SUBMIT: submit},
        max_turns=max_turns,
        may_ask=lambda: ledger.open,
        asked=asked,
        running_out=running_out,
    )

    verdict = heard.verdict
    reason = heard.reason
    if verdict is None:
        # The conversation ended before an answer was final. Rows that were
        # refused once and never answered again stay refused.
        verdict = Verdict.REFUSED if heard.answers else Verdict.NOT_SETTLED
        reason = _WHY.get(held.stopped, held.stopped.value)
    return Outcome(
        case=desk.case.key,
        model=model.name,
        verdict=verdict,
        rows=heard.rows,
        label=heard.label,
        filing=heard.filing,
        reason=reason,
        refusals=() if verdict is Verdict.KEPT else heard.refusals,
        turns=len(held.turns),
        usage=used,
        cost=spent,
        talk=held,
        amounts=heard.amounts,
    )
