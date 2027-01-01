"""One company's conversations, and what came of each (ADR 0139, 0141).

One conversation says what kind of company it is and whether it is left
out; one for each figure asked for names the lines the figure is read from.
All are held for every company, also for one the first leaves out, so that
all are measured on the whole sample (ADR 0139, decision 9).

A conversation is the first trial's loop (``pyvalue.poc.agent.loop.talk``),
which knows nothing of figures: it sends, carries out the tools asked for,
and ends when the tool that gives the answer says so, or a bound is reached.
The answer is judged by code, never by the model: it is kept where code's
reading and its doubts let it stand.

A reply may hold several calls, and so several answers. The first answer
code can keep is the conversation's answer, wherever it stands in the reply:
once one is kept, a later answer is not read. In the run `debt-3` of
2026-12-30 McDonald's answer on total debt was kept and then replaced by an
empty second answer of the same reply, and the company had no figure.

An answer can be judged again from what the model wrote, with no request
(``replay_figure``, ``replay_kind``): a saved answer is read by the code of
the day, so a doubt added later holds for an answer given before it.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from decimal import Decimal

from pyvalue.poc.agent.answer_form import text_of
from pyvalue.poc.agent.conversation import Model, Reply, ToolSpec, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.agent.loop import Stopped, Talk, Tool, ToolError, ToolOutput, talk
from pyvalue.poc.pages import Pages
from pyvalue.poc2.form import parse_answer, parse_kind
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.kinds import KindAnswer, kind_refusals
from pyvalue.poc2.prompt import SYSTEM_KIND, figure_opening, kind_opening, period_opening
from pyvalue.poc2.reading import Answer
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.tools import (
    CANNOT_TELL,
    KIND_SPECS,
    LINES,
    SUBMIT,
    SUBMIT_KIND,
    Desk,
    figure_specs,
    figure_tools,
    kind_tools,
)
from pyvalue.poc2.views import judgement_text

# The most requests a conversation takes, and how often an answer may be
# given before the company goes to a person.
MAX_TURNS: int = 32
MAX_ANSWERS: int = 3

# From how many requests left the model is told that they are running out.
_WARN_FROM: int = 4

# What the conversation on the kind is called in the ledger and the run's
# files. One on a figure is called by the figure (``FigureSpec.key``).
KIND: str = "kind"

# Why no answer came, in words for the run's files.
_WHY: Mapping[Stopped, str] = {
    Stopped.TURNS: "no answer within the requests a conversation may take",
    Stopped.MONEY: "the money limit of the trial was reached",
    Stopped.NO_ANSWER: "the model ended its turn twice without an answer",
    Stopped.CUT_OFF: "the model's reply was cut off",
    Stopped.DECLINED: "the model declined the request",
}


@dataclass(frozen=True, slots=True)
class Spent:
    """What a conversation took.

    Attributes:
        turns: How many requests were made.
        usage: Their tokens, added up.
        cost: What they cost, in US dollars.
        talk: The conversation, for reading; None for an answer replayed.
        stopped_for_money: Whether the money limit ended it.
        replayed: Whether the answer was read from a saved file, with no
            request: what it took then is what the saved conversation took,
            and nothing was spent again.
    """

    turns: int = 0
    usage: Usage = field(default_factory=Usage)
    cost: Decimal = Decimal(0)
    talk: Talk | None = None
    stopped_for_money: bool = False
    replayed: bool = False


@dataclass(frozen=True, slots=True)
class FigureOutcome:
    """How the conversation on a figure ended.

    Attributes:
        spec: The figure.
        verdict: Kept, refused, the model could not tell, or no answer came.
        answer: The answer last given; None where none was.
        reasons: The agent's reasons, by the doubt's key.
        judgement: Code's reading of that answer and its doubts; None where
            no answer was given.
        arguments: The answer as the model wrote it, from which it can be
            judged again; None where none was given.
        note: What the answer rests on, in the model's words; or why none
            came.
        spent: What the conversation took.
    """

    spec: FigureSpec
    verdict: Verdict
    answer: Answer | None = None
    reasons: Mapping[str, str] = field(default_factory=dict)
    judgement: Judgement | None = None
    arguments: Mapping[str, object] | None = None
    note: str = ""
    spent: Spent = field(default_factory=Spent)


@dataclass(frozen=True, slots=True)
class KindOutcome:
    """How the conversation on the kind of company ended.

    Attributes:
        verdict: Kept, refused, or no answer came.
        answer: The answer last given; None where none was.
        refusals: Why code did not keep it; empty where it did.
        arguments: The answer as the model wrote it; None where none was.
        note: Why no answer came; empty where one did.
        spent: What the conversation took.
    """

    verdict: Verdict
    answer: KindAnswer | None = None
    refusals: tuple[str, ...] = ()
    arguments: Mapping[str, object] | None = None
    note: str = ""
    spent: Spent = field(default_factory=Spent)


def running_out(left: int) -> str | None:
    """Say what the model is told as its requests run out; None while there are enough."""
    if left > _WARN_FROM:
        return None
    if left == 1:
        return "This is your last request. Give your answer now."
    return f"You have {left} requests left. Stop looking, and give the answer you have."


def _hold(
    model: Model,
    ledger: Ledger,
    run: str,
    case: str,
    system: str,
    specs: tuple[ToolSpec, ...],
    opening: str,
    tools: Mapping[str, Tool],
    max_turns: int,
) -> Spent:
    """Hold one conversation, writing every request into the ledger."""
    used = Usage()
    cost = Decimal(0)

    def asked(turn: int, reply: Reply) -> None:
        nonlocal used, cost
        used += reply.usage
        cost += ledger.record(run, case, model.name, turn, reply.usage)

    held = talk(
        model.open(system, specs),
        opening,
        tools,
        max_turns=max_turns,
        may_ask=lambda: ledger.open,
        asked=asked,
        running_out=running_out,
    )
    return Spent(len(held.turns), used, cost, held, held.stopped is Stopped.MONEY)


# What the model is told where it answers again though code has kept an answer.
_ALREADY_KEPT: str = "Code kept an answer of this conversation already. This one is not read."


def _kept[Outcome: (FigureOutcome, KindOutcome)](given: Sequence[Outcome]) -> bool:
    """Say whether code has kept one of the answers given in a conversation.

    The loop carries out every call of a reply, also after a call that ends
    the conversation: that is what lets an answer be read that stands
    behind an empty one, or behind a third one refused. So a kept answer
    has to be guarded here against what the reply holds after it.
    """
    return any(each.verdict is Verdict.KEPT for each in given)


def _again(answers: int) -> str:
    """Say how often the model may still answer."""
    left = MAX_ANSWERS - answers
    return f"You may answer {left} more time{'s' if left > 1 else ''}."


def _opening(spec: FigureSpec, desk: Desk, max_turns: int) -> str:
    """Write the opening words of the conversation on a figure, of a day or of a period."""
    if spec.of_a_period:
        flows = desk.flows_of(spec)
        return period_opening(spec, desk.filings, flows.lines, flows.calendar, desk.tags, max_turns)
    return figure_opening(spec, desk.filings, desk.listed(spec), desk.days, desk.tags, max_turns)


def replay_figure(
    spec: FigureSpec, desk: Desk, arguments: Mapping[str, object], pages: Pages
) -> FigureOutcome:
    """Judge an answer on a figure again from what the model wrote, with no request.

    Args:
        spec: The figure.
        desk: The company, laid out.
        arguments: The arguments of the call that gave the answer.
        pages: The company's saved pages.

    Raises:
        ToolError: If the arguments are no answer in the form of today.
    """
    note = text_of(arguments, "reason")
    if arguments.get("answer") == CANNOT_TELL:
        return FigureOutcome(spec, Verdict.CANNOT_TELL, arguments=arguments, note=note)
    answer, reasons = parse_answer(spec, arguments)
    judgement = desk.judge(answer, reasons, pages)
    verdict = Verdict.KEPT if judgement.kept else Verdict.REFUSED
    return FigureOutcome(spec, verdict, answer, reasons, judgement, arguments, note)


def work_figure(
    spec: FigureSpec,
    desk: Desk,
    model: Model,
    ledger: Ledger,
    run: str,
    *,
    max_turns: int = MAX_TURNS,
    pages: Pages | None = None,
) -> FigureOutcome:
    """Hold the conversation on one figure of a company, and judge its answer.

    Args:
        spec: The figure.
        desk: The company, laid out.
        model: The model to ask.
        ledger: Where every request is written, and which says when to stop.
        run: The run's name, for the ledger.
        max_turns: The most requests the conversation may take; fewer where
            the figure's description says so.
        pages: The company's saved pages; read afresh when not given.

    Raises:
        PocError: If the model cannot be asked, or the ledger not written.
    """
    pages = Pages() if pages is None else pages
    if spec.most_requests is not None:
        max_turns = min(max_turns, spec.most_requests)
    last: list[FigureOutcome] = []

    def submit(arguments: Mapping[str, object]) -> ToolOutput:
        if _kept(last):
            return ToolOutput(_ALREADY_KEPT, done=True)
        if text_of(arguments, "answer") not in (LINES, CANNOT_TELL):
            raise ToolError(f"'answer' is {LINES} or {CANNOT_TELL}.")
        outcome = replay_figure(spec, desk, arguments, pages)
        last.append(outcome)
        if outcome.verdict is Verdict.CANNOT_TELL:
            return ToolOutput("Noted. The company goes to a person.", done=True)
        if outcome.verdict is Verdict.KEPT:
            return ToolOutput("Code kept the answer.", done=True)
        if len(last) >= MAX_ANSWERS:
            return ToolOutput("Code refused the answer again. It goes to a person.", done=True)
        assert outcome.judgement is not None
        shown = judgement_text(
            spec.name, outcome.judgement, outcome.reasons, none_is_zero=spec.none_means is None
        )
        return ToolOutput(f"{shown}\n{_again(len(last))}")

    spent = _hold(
        model,
        ledger,
        run,
        f"{desk.filings.company.number}-{spec.key}",
        spec.system,
        figure_specs(spec),
        _opening(spec, desk, max_turns),
        {**figure_tools(spec, desk, pages), SUBMIT: submit},
        max_turns,
    )
    return _ended(last, spent, lambda note: FigureOutcome(spec, Verdict.NOT_SETTLED, note=note))


def _ended[Outcome: (FigureOutcome, KindOutcome)](
    last: list[Outcome], spent: Spent, unsettled: Callable[[str], Outcome]
) -> Outcome:
    """Return how a conversation ended: its last answer, or that none came, with what it took."""
    assert spent.talk is not None
    if last:
        return replace(last[-1], spent=spent)
    why = _WHY.get(spent.talk.stopped, spent.talk.stopped.value)
    return replace(unsettled(why), spent=spent)


def replay_kind(desk: Desk, arguments: Mapping[str, object], pages: Pages) -> KindOutcome:
    """Judge an answer on the kind of company again from what the model wrote, with no request.

    Raises:
        ToolError: If the arguments are no answer in the form of today.
    """
    answer = parse_kind(arguments)
    refusals = kind_refusals(desk.filings, pages, answer)
    verdict = Verdict.REFUSED if refusals else Verdict.KEPT
    return KindOutcome(verdict, answer, refusals, arguments)


def work_kind(
    desk: Desk,
    model: Model,
    ledger: Ledger,
    run: str,
    *,
    max_turns: int = MAX_TURNS,
    pages: Pages | None = None,
) -> KindOutcome:
    """Hold the conversation on the kind of a company, and judge its answer.

    Args:
        desk: The company, laid out.
        model: The model to ask.
        ledger: Where every request is written, and which says when to stop.
        run: The run's name, for the ledger.
        max_turns: The most requests the conversation may take.
        pages: The company's saved pages; read afresh when not given.

    Raises:
        PocError: If the model cannot be asked, or the ledger not written.
    """
    pages = Pages() if pages is None else pages
    last: list[KindOutcome] = []

    def submit_kind(arguments: Mapping[str, object]) -> ToolOutput:
        if _kept(last):
            return ToolOutput(_ALREADY_KEPT, done=True)
        outcome = replay_kind(desk, arguments, pages)
        last.append(outcome)
        if outcome.verdict is Verdict.KEPT:
            return ToolOutput("Code kept the answer.", done=True)
        if len(last) >= MAX_ANSWERS:
            return ToolOutput("Code refused the answer again. It goes to a person.", done=True)
        told = "\n".join(f"- {reason}" for reason in outcome.refusals)
        return ToolOutput(f"Code would not keep this answer:\n{told}\n{_again(len(last))}")

    spent = _hold(
        model,
        ledger,
        run,
        f"{desk.filings.company.number}-{KIND}",
        SYSTEM_KIND,
        KIND_SPECS,
        kind_opening(desk.filings, max_turns),
        {**kind_tools(desk, pages), SUBMIT_KIND: submit_kind},
        max_turns,
    )
    return _ended(last, spent, lambda note: KindOutcome(Verdict.NOT_SETTLED, note=note))
