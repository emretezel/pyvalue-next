"""A conversation with a model, in records no library owns (ADR 0068).

The loop, the tools and every test speak these records. One module turns
them into requests to the Claude API (``model``); a test puts a scripted
stand-in in its place, so no test makes a request.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """A tool as the model is told about it.

    Attributes:
        name: Its name.
        description: What it gives and when to use it, in words the model
            reads.
        schema: The JSON schema of its arguments.
        strict: Whether the model's arguments are held to the schema
            exactly. Used where a wrong shape would be a wrong answer.
    """

    name: str
    description: str
    schema: Mapping[str, object]
    strict: bool = False


@dataclass(frozen=True, slots=True)
class ToolCall:
    """A tool the model asks for.

    Attributes:
        id: The call's identifier, which its result names.
        name: The tool.
        arguments: The arguments, as the model wrote them. They are checked
            by the tool, never trusted.
    """

    id: str
    name: str
    arguments: Mapping[str, object]


@dataclass(frozen=True, slots=True)
class ToolResult:
    """What a tool answered.

    Attributes:
        call: The identifier of the call it answers.
        text: The answer.
        is_error: Whether the call could not be carried out as asked. The
            model is told, and can ask again differently.
    """

    call: str
    text: str
    is_error: bool = False


@dataclass(frozen=True, slots=True)
class Usage:
    """The tokens one request used.

    Attributes:
        input: Tokens read at the full price.
        output: Tokens written, thinking included.
        cache_read: Tokens read from the cache, at a fraction of the price.
        cache_write: Tokens written to the cache, at a premium.
    """

    input: int = 0
    output: int = 0
    cache_read: int = 0
    cache_write: int = 0

    @property
    def prompt(self) -> int:
        """How long the prompt of one request was, in tokens.

        Everything the model read: at the full price, from the cache, and
        what was written to the cache. A model priced by the length of its
        prompt counts all three (ADR 0074). It says nothing for the tokens of
        several requests added up.
        """
        return self.input + self.cache_read + self.cache_write

    def __add__(self, other: Usage) -> Usage:
        """Add the tokens of two requests."""
        return Usage(
            self.input + other.input,
            self.output + other.output,
            self.cache_read + other.cache_read,
            self.cache_write + other.cache_write,
        )


# Why a reply ended, in the API's own words. The loop reads these four.
END_TURN: str = "end_turn"
TOOL_USE: str = "tool_use"
MAX_TOKENS: str = "max_tokens"
REFUSAL: str = "refusal"


@dataclass(frozen=True, slots=True)
class Reply:
    """What the model said in one turn.

    Attributes:
        text: Its words outside any tool call.
        calls: The tools it asks for, in order.
        stop: Why the reply ended: `tool_use`, `end_turn`, `max_tokens`,
            `refusal`, or another word of the API.
        usage: The tokens of the request.
    """

    text: str
    calls: tuple[ToolCall, ...]
    stop: str
    usage: Usage


class Conversation(Protocol):
    """One conversation with a model, about one case."""

    def send(self, content: str | Sequence[ToolResult]) -> Reply:
        """Send the next turn, words or the results of the tools asked for, and return the reply."""
        ...


class Model(Protocol):
    """A model a conversation can be opened with."""

    @property
    def name(self) -> str:
        """The model's name, as the ledger and the saved answers write it."""
        ...

    def open(self, system: str, tools: Sequence[ToolSpec]) -> Conversation:
        """Open a conversation with a system prompt and a set of tools."""
        ...
