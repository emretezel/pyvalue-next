"""Tests for ``pyvalue.poc.agent.loop``: one conversation, until it is answered or stopped.

The model is a stand-in that says what each test writes for it.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from typing import Protocol

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.loop import REMINDER, Stopped, Tool, ToolError, ToolOutput, talk

type Play = Callable[[str, int, str | Sequence[ToolResult]], Reply]

_USAGE = Usage(input=10, output=5)


class _Model(Model, Protocol):
    """What the ``scripted`` fixture makes: a model that also keeps what it was sent."""

    sent: list[str | tuple[ToolResult, ...]]


type Scripted = Callable[..., _Model]


def _calls(*names: str) -> Reply:
    """A reply that asks for some tools, each with one argument."""
    calls = tuple(ToolCall(f"call-{index}", name, {"n": index}) for index, name in enumerate(names))
    return Reply("", calls, "tool_use", _USAGE)


def _says(text: str, stop: str = "end_turn") -> Reply:
    """A reply of words."""
    return Reply(text, (), stop, _USAGE)


def _look(arguments: Mapping[str, object]) -> ToolOutput:
    """A tool that looks: it answers with what it was asked."""
    return ToolOutput(f"looked at {arguments['n']}")


def _done(arguments: Mapping[str, object]) -> ToolOutput:
    """A tool that ends the case."""
    return ToolOutput("kept", done=True)


def _broken(arguments: Mapping[str, object]) -> ToolOutput:
    """A tool that cannot be carried out as asked."""
    raise ToolError("that report is not one of the company's")


_TOOLS: dict[str, Tool] = {"look": _look, "submit": _done, "broken": _broken}


def _talk(
    scripted: Scripted,
    play: Play,
    *,
    max_turns: int = 12,
    may_ask: Callable[[], bool] = lambda: True,
    running_out: Callable[[int], str | None] | None = None,
) -> tuple[_Model, list[int], Stopped, int]:
    """Hold a conversation with a scripted model; return what was sent, asked, and why it ended."""
    model = scripted(play)
    turns: list[int] = []
    held = talk(
        model.open("system", ()),
        "the case",
        _TOOLS,
        max_turns=max_turns,
        may_ask=may_ask,
        asked=lambda turn, reply: turns.append(turn),
        running_out=running_out,
    )
    return model, turns, held.stopped, len(held.turns)


def test_tools_are_carried_out_until_one_ends_the_case(scripted: Scripted) -> None:
    """Look, look again, answer: three requests, each told to the ledger."""
    script = [_calls("look"), _calls("look"), _calls("submit")]

    model, turns, stopped, held = _talk(scripted, lambda opening, turn, sent: script[turn - 1])

    assert stopped is Stopped.DONE
    assert turns == [1, 2, 3]
    assert held == 3
    assert model.sent == [
        "the case",
        (ToolResult("call-0", "looked at 0"),),
        (ToolResult("call-0", "looked at 0"),),
    ]


def test_every_result_of_one_turn_goes_back_together(scripted: Scripted) -> None:
    """A model that asks for two things at once gets both answers in one message."""
    script = [_calls("look", "look"), _calls("submit")]

    model, _, _, _ = _talk(scripted, lambda opening, turn, sent: script[turn - 1])

    assert model.sent[1] == (
        ToolResult("call-0", "looked at 0"),
        ToolResult("call-1", "looked at 1"),
    )


def test_a_tool_that_cannot_be_carried_out_tells_the_model_and_the_case_goes_on(
    scripted: Scripted,
) -> None:
    """The model can ask again differently; an unknown tool is told the same way."""
    script = [_calls("broken"), _calls("guess"), _calls("submit")]

    model, _, stopped, _ = _talk(scripted, lambda opening, turn, sent: script[turn - 1])

    assert stopped is Stopped.DONE
    assert model.sent[1] == (ToolResult("call-0", "that report is not one of the company's", True),)
    assert model.sent[2] == (
        ToolResult("call-0", "There is no tool guess. The tools are: broken, look, submit.", True),
    )


def test_a_model_that_ends_its_turn_without_an_answer_is_reminded_once(scripted: Scripted) -> None:
    """An answer goes through the answer tool; a second time ends the case."""
    reminded = [_says("I think the line is right."), _calls("submit")]
    never = [_says("I think the line is right."), _says("As I said.")]

    model, _, stopped, _ = _talk(scripted, lambda opening, turn, sent: reminded[turn - 1])
    _, _, gave_up, held = _talk(scripted, lambda opening, turn, sent: never[turn - 1])

    assert stopped is Stopped.DONE
    assert model.sent[1] == REMINDER
    assert gave_up is Stopped.NO_ANSWER
    assert held == 2


def test_a_case_stops_at_its_number_of_turns(scripted: Scripted) -> None:
    """A model that goes on looking is stopped by code, not by itself."""
    _, turns, stopped, held = _talk(
        scripted, lambda opening, turn, sent: _calls("look"), max_turns=3
    )

    assert stopped is Stopped.TURNS
    assert (turns, held) == ([1, 2, 3], 3)


def test_the_model_is_told_with_its_last_results_that_its_requests_run_out(
    scripted: Scripted,
) -> None:
    """A model cannot count against a bound it was never told (ADR 0101)."""
    model, _, stopped, held = _talk(
        scripted,
        lambda opening, turn, sent: _calls("look", "look"),
        max_turns=4,
        running_out=lambda left: f"{left} left" if left <= 2 else None,
    )

    assert (stopped, held) == (Stopped.TURNS, 4)
    # Nothing with the opening words or while there are enough: then with the
    # last of the results, where the model reads what it asked for.
    assert model.sent == [
        "the case",
        (ToolResult("call-0", "looked at 0"), ToolResult("call-1", "looked at 1")),
        (ToolResult("call-0", "looked at 0"), ToolResult("call-1", "looked at 1\n\n2 left")),
        (ToolResult("call-0", "looked at 0"), ToolResult("call-1", "looked at 1\n\n1 left")),
    ]


def test_no_request_is_made_when_the_money_is_spent(scripted: Scripted) -> None:
    """The ledger is asked before every request, the first one too."""
    model, turns, stopped, held = _talk(
        scripted, lambda opening, turn, sent: _calls("look"), may_ask=lambda: False
    )

    assert stopped is Stopped.MONEY
    assert (model.sent, turns, held) == ([], [], 0)


def test_a_reply_cut_off_or_declined_ends_the_case(scripted: Scripted) -> None:
    """Neither is an answer; both are counted, and the request is in the ledger."""
    _, cut_turns, cut_off, _ = _talk(
        scripted, lambda opening, turn, sent: _says("The line is", "max_tokens")
    )
    _, _, declined, _ = _talk(scripted, lambda opening, turn, sent: _says("", "refusal"))

    assert cut_off is Stopped.CUT_OFF
    assert cut_turns == [1]
    assert declined is Stopped.DECLINED
