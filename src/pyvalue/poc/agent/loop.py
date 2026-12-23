"""The bounded loop: one conversation about one case, until it is answered or stopped (ADR 0068).

The model asks for tools; code carries each out and sends the results back;
this goes on until a tool says the case is done, or one of the bounds is
reached. The bounds are code's, not the model's:

- a number of turns,
- the ledger's limit, read before every request,
- a reply the API cut off, or a request the model declined.

A model that ends its turn without calling a tool is reminded once that an
answer goes through the answer tool; a second time ends the case.

The model cannot count its requests against a bound it was never told, so
the caller may say what it is told as they run out (ADR 0101): the words go
with the results of the tools it asked for last.

The loop knows nothing about statements. What the tools do, and which tool
ends a case, is the fixer's (``tools``, ``fixer``). Every turn is kept, so
that a case can be read again afterwards.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from pyvalue.poc.agent.conversation import (
    MAX_TOKENS,
    REFUSAL,
    Conversation,
    Reply,
    ToolCall,
    ToolResult,
)

# What the model is told when it ends a turn without an answer.
REMINDER: str = (
    "Your turn ended without an answer. Give your answer by calling the submit tool: rows, "
    "or cannot_tell with the reason."
)


class ToolError(Exception):
    """A tool could not be carried out as asked. The model is told why, and may ask again."""


@dataclass(frozen=True, slots=True)
class ToolOutput:
    """What a tool gave.

    Attributes:
        text: Its answer, for the model.
        done: Whether the case is over with this answer.
    """

    text: str
    done: bool = False


# A tool: its arguments, as the model wrote them, to its answer.
type Tool = Callable[[Mapping[str, object]], ToolOutput]


class Stopped(StrEnum):
    """Why a conversation ended."""

    DONE = "done"
    TURNS = "turns"
    MONEY = "money"
    NO_ANSWER = "no_answer"
    CUT_OFF = "cut_off"
    DECLINED = "declined"


@dataclass(frozen=True, slots=True)
class Turn:
    """One request and its reply, as kept for reading.

    Attributes:
        sent: What was sent: the opening words, a reminder, or the results
            of the tools asked for in the turn before.
        reply: What the model said.
    """

    sent: str | tuple[ToolResult, ...]
    reply: Reply


@dataclass(frozen=True, slots=True)
class Talk:
    """A conversation that has ended.

    Attributes:
        turns: Its turns, in order.
        stopped: Why it ended.
    """

    turns: tuple[Turn, ...]
    stopped: Stopped


def _carry_out(tools: Mapping[str, Tool], call: ToolCall) -> tuple[ToolResult, bool]:
    """Carry one call out, and say whether the case is over."""
    tool = tools.get(call.name)
    if tool is None:
        known = ", ".join(sorted(tools))
        return ToolResult(
            call.id, f"There is no tool {call.name}. The tools are: {known}.", True
        ), False
    try:
        output = tool(call.arguments)
    except ToolError as failure:
        return ToolResult(call.id, str(failure), True), False
    return ToolResult(call.id, output.text), output.done


def talk(
    conversation: Conversation,
    opening: str,
    tools: Mapping[str, Tool],
    *,
    max_turns: int,
    may_ask: Callable[[], bool],
    asked: Callable[[int, Reply], None],
    running_out: Callable[[int], str | None] | None = None,
) -> Talk:
    """Hold one conversation until a tool ends it or a bound is reached.

    Args:
        conversation: The conversation, opened with its prompt and tools.
        opening: The first words: the case.
        tools: The tools by name. A tool that returns ``done`` ends the
            conversation.
        max_turns: The most requests that are made.
        may_ask: Asked before every request; False where the money is spent.
        asked: Told after every request its number, from 1, and the reply,
            so that the ledger has the request even if the next step fails.
        running_out: Given how many requests are left, the one about to be
            made included, it returns what the model is told about that, or
            None for nothing. The words are added to the last result sent.

    Returns:
        The turns, and why the conversation ended.
    """
    turns: list[Turn] = []
    sending: str | Sequence[ToolResult] = opening
    reminded = False
    while True:
        if len(turns) >= max_turns:
            return Talk(tuple(turns), Stopped.TURNS)
        if not may_ask():
            return Talk(tuple(turns), Stopped.MONEY)
        notice = None if running_out is None else running_out(max_turns - len(turns))
        if notice and not isinstance(sending, str):
            # With the results of the tools, not as a turn of its own: the
            # model reads it where it reads what it asked for.
            *before, last = sending
            sending = [*before, ToolResult(last.call, f"{last.text}\n\n{notice}", last.is_error)]
        reply = conversation.send(sending)
        turns.append(Turn(sending if isinstance(sending, str) else tuple(sending), reply))
        asked(len(turns), reply)

        if reply.stop == REFUSAL:
            return Talk(tuple(turns), Stopped.DECLINED)
        if reply.stop == MAX_TOKENS:
            return Talk(tuple(turns), Stopped.CUT_OFF)
        if not reply.calls:
            if reminded:
                return Talk(tuple(turns), Stopped.NO_ANSWER)
            reminded = True
            sending = REMINDER
            continue

        results: list[ToolResult] = []
        done = False
        for call in reply.calls:
            result, ended = _carry_out(tools, call)
            results.append(result)
            done = done or ended
        if done:
            return Talk(tuple(turns), Stopped.DONE)
        sending = results
