"""The one module that asks a model: conversations on the Claude API (ADR 0038, ADR 0068).

Everything else speaks the records of ``conversation``. This module turns
them into requests of Anthropic's library and back, and is the only one that
imports it, as ``pyvalue.sources.http`` is the only one that downloads; a
test holds both. It asks a model and fetches nothing.

How a request is made:

- **Credentials** are found by the library itself: a key in the environment,
  or a sign-in made with Anthropic's own command. No key is read from a file
  of this repository, and none is ever put into a message.
- **The system prompt and the tools are cached.** They are the same for
  every case, so every request after the first reads them at a fraction of
  the price. The conversation so far is cached as it grows.
- **Thinking is left to the model**, and how much effort it spends is a
  setting of the run.
- **No other model answers in this one's place.** The API can pass a request
  a model declines to another model. The trial compares models, so a reply
  from another one would spoil the measure: a declined request ends the case
  as not settled, and is counted.
- The library tries a failed request again by itself; what still fails is
  told in one line. A request has three minutes, far more than a reply takes,
  so that one that hangs does not hold a run.

The prices are those of the day the trial was planned, 2026-12-17. They are
used for the ledger only.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

import anthropic
from anthropic.types import (
    CacheControlEphemeralParam,
    MessageParam,
    OutputConfigParam,
    TextBlockParam,
    ToolParam,
    ToolResultBlockParam,
)

from pyvalue.poc.agent.conversation import (
    Conversation,
    Reply,
    ToolCall,
    ToolResult,
    ToolSpec,
    Usage,
)
from pyvalue.poc.errors import PocError

# The models the trial runs on (ADR 0068).
OPUS: str = "claude-opus-5-5"
SONNET: str = "claude-sonnet-5-5"
HAIKU: str = "claude-haiku-5-5"

# The most a reply may be. A reply holds a few tool calls or one answer; the
# room is for the model's thinking.
_MAX_TOKENS: int = 16_000

# How long a request may take, in seconds. A reply of a case takes a few
# seconds, a long one half a minute. The library's own limit is ten minutes
# and it tries a request three times, so one that hangs held a run for half
# an hour on 2026-12-17. With this limit it is given up after ten minutes at
# the most, and the run says so; what was answered is not asked again.
_TIMEOUT_SECONDS: float = 180.0

_MILLION: Decimal = Decimal(1_000_000)


@dataclass(frozen=True, slots=True)
class Price:
    """What a model's tokens cost, in US dollars per million.

    Attributes:
        input: Tokens read.
        output: Tokens written.
        cache_write: Tokens written to the cache, for five minutes.
        cache_read: Tokens read from the cache.
    """

    input: Decimal
    output: Decimal
    cache_write: Decimal
    cache_read: Decimal


# Anthropic's prices of 2026-12-17. Claude Haiku 5.5's are for a prompt of up
# to 100,000 tokens, which a case stays far below.
PRICES: Mapping[str, Price] = {
    OPUS: Price(Decimal("4"), Decimal("20"), Decimal("5"), Decimal("0.20")),
    SONNET: Price(Decimal("2"), Decimal("10"), Decimal("2.50"), Decimal("0.10")),
    HAIKU: Price(Decimal("0.10"), Decimal("0.50"), Decimal("0.125"), Decimal("0.01")),
}


def cost(model: str, usage: Usage) -> Decimal:
    """Return what a request cost, in US dollars.

    Raises:
        PocError: If the model has no price here. A run on a model whose
            cost cannot be counted would not know when to stop.
    """
    price = PRICES.get(model)
    if price is None:
        raise PocError(
            f"no price is known for the model {model}; the trial runs on {', '.join(PRICES)}"
        )
    return (
        usage.input * price.input
        + usage.output * price.output
        + usage.cache_write * price.cache_write
        + usage.cache_read * price.cache_read
    ) / _MILLION


_CACHED: CacheControlEphemeralParam = {"type": "ephemeral"}

_NO_CREDENTIALS: str = (
    "no credentials for the Claude API were found; sign in with `ant auth login`, or set "
    "ANTHROPIC_API_KEY"
)


class _ClaudeConversation:
    """One conversation on the Claude API. The library's own records stay in here."""

    def __init__(
        self,
        client: anthropic.Anthropic,
        model: str,
        effort: OutputConfigParam,
        system: str,
        tools: Sequence[ToolSpec],
    ) -> None:
        self._client = client
        self._model = model
        self._effort = effort
        self._system: list[TextBlockParam] = [
            {"type": "text", "text": system, "cache_control": _CACHED}
        ]
        self._tools: list[ToolParam] = [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": dict(tool.schema),
                "strict": tool.strict,
            }
            for tool in tools
        ]
        self._messages: list[MessageParam] = []

    def send(self, content: str | Sequence[ToolResult]) -> Reply:
        """Send the next turn and return the reply."""
        if isinstance(content, str):
            self._messages.append({"role": "user", "content": content})
        else:
            results: list[ToolResultBlockParam] = [
                {
                    "type": "tool_result",
                    "tool_use_id": result.call,
                    "content": result.text,
                    "is_error": result.is_error,
                }
                for result in content
            ]
            # Every result of one turn goes back in one message.
            self._messages.append({"role": "user", "content": results})
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=_MAX_TOKENS,
                system=self._system,
                tools=self._tools,
                messages=self._messages,
                # The conversation so far is cached as it grows.
                cache_control=_CACHED,
                output_config=self._effort,
            )
        except TypeError as failure:
            # The library says a missing sign-in this way, when the first
            # request is made. Any other error of this kind is a fault here,
            # and is not hidden.
            if "authentication" not in str(failure):
                raise
            raise PocError(_NO_CREDENTIALS) from failure
        except anthropic.AuthenticationError as failure:
            raise PocError(
                "the Claude API refused the credentials; sign in with `ant auth login`, or set "
                "ANTHROPIC_API_KEY"
            ) from failure
        except anthropic.RateLimitError as failure:
            raise PocError(
                "the Claude API is still limiting requests; run again later"
            ) from failure
        except anthropic.APIStatusError as failure:
            raise PocError(
                f"the Claude API answered with status {failure.status_code}"
            ) from failure
        except anthropic.APIConnectionError as failure:
            raise PocError(
                "the Claude API could not be reached, or did not answer in time; run the command "
                "again: what was answered is not asked again"
            ) from failure

        # The reply goes back as it came, thinking included: the model reads
        # its own turns again on the next request.
        self._messages.append({"role": "assistant", "content": response.content})
        calls = tuple(
            ToolCall(block.id, block.name, _arguments(block.input))
            for block in response.content
            if block.type == "tool_use"
        )
        text = "\n".join(block.text for block in response.content if block.type == "text")
        usage = response.usage
        return Reply(
            text,
            calls,
            response.stop_reason or "",
            Usage(
                usage.input_tokens,
                usage.output_tokens,
                usage.cache_read_input_tokens or 0,
                usage.cache_creation_input_tokens or 0,
            ),
        )


def _arguments(given: object) -> Mapping[str, object]:
    """Return a tool call's arguments as a mapping; none where the model wrote something else."""
    return {str(key): value for key, value in given.items()} if isinstance(given, dict) else {}


class ClaudeModel:
    """A model of the Claude API, as the loop asks it.

    Attributes:
        name: The model's name at the API.
    """

    def __init__(self, name: str, effort: str = "medium") -> None:
        """Prepare a model.

        Args:
            name: The model's name at the API, one the trial has a price for.
            effort: How much the model spends on a reply: `low`, `medium`,
                `high`, `xhigh` or `max`.

        Raises:
            PocError: If the model has no price here, or the effort is no
                such word.
        """
        if name not in PRICES:
            raise PocError(
                f"no price is known for the model {name}; the trial runs on {', '.join(PRICES)}"
            )
        efforts: Mapping[str, OutputConfigParam] = {
            "low": {"effort": "low"},
            "medium": {"effort": "medium"},
            "high": {"effort": "high"},
            "xhigh": {"effort": "xhigh"},
            "max": {"effort": "max"},
        }
        if effort not in efforts:
            raise PocError(f"'{effort}' is not an effort; it is one of {', '.join(efforts)}")
        self._name = name
        self._effort = efforts[effort]
        # The library looks for credentials when the first request is made,
        # not here: a missing sign-in is told then (``send``).
        self._client = anthropic.Anthropic(timeout=_TIMEOUT_SECONDS)

    @property
    def name(self) -> str:
        """The model's name."""
        return self._name

    def open(self, system: str, tools: Sequence[ToolSpec]) -> Conversation:
        """Open a conversation with a system prompt and a set of tools."""
        return _ClaudeConversation(self._client, self._name, self._effort, system, tools)
