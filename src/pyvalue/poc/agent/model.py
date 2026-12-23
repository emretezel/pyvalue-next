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
  setting of the run. So is the most tokens a reply may be, thinking
  included (ADR 0074). The model never sees that cap: a reply that reaches it
  is cut, and its case is not settled.
- **A reply is streamed**, and taken whole when it has ended (ADR 0074). A
  reply above about 16,000 tokens does not arrive within one wait, and one
  way of asking serves every cap. Nothing is read while it arrives, so the
  API still holds each tool's arguments to the tool's form.
- **No other model answers in this one's place.** The API can pass a request
  a model declines to another model. The trial compares models, so a reply
  from another one would spoil the measure: a declined request ends the case
  as not settled, and is counted.
- The library tries a failed request again by itself, five times in all
  (ADR 0089); what still fails is told in one line. Before a further try of
  a request the API turned away for pace, it waits as long as the API says.
  A request may be silent for three minutes, so that one that hangs does not
  hold a run, however long a reply that keeps arriving takes.
- **One client serves every conversation**, also those of agents that work
  several companies at the same time (ADR 0089). The library is built for
  it: its store of the sign-in's token lets one caller renew the token
  while the others wait, where a client for each agent would renew it once
  each.

The prices are those of the day the trial was planned, 2026-12-17, with the
second list of Claude Haiku 5.5, for a long prompt, added on 2026-12-20
(ADR 0074). They are used for the ledger only.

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

# How much a model spends on a reply, as the API takes it, by the word a run
# says it with.
_EFFORTS: Mapping[str, OutputConfigParam] = {
    "low": {"effort": "low"},
    "medium": {"effort": "medium"},
    "high": {"effort": "high"},
    "xhigh": {"effort": "xhigh"},
    "max": {"effort": "max"},
}

# The efforts a run may ask for, from the least to the most.
EFFORTS: tuple[str, ...] = tuple(_EFFORTS)

# What a run asks with where it does not say (ADR 0075): the author's choice
# of 2026-12-20, after the seven companies were run at four efforts. What the
# check raises is settled alike at every effort; at high effort Claude
# Haiku 5.5 also puts right most of what no check raises, for about twice
# the cost of medium. It may change with the run on every company.
DEFAULT_MODEL: str = HAIKU
DEFAULT_EFFORT: str = "high"

# The most a reply may be where a run does not say, thinking included. A
# reply holds a few tool calls or one answer; the room is for the model's
# thinking. The model never sees it, so a lower cap saves nothing. It was
# 16,000 (ADR 0074, ADR 0075): at high effort the largest reply of 529
# requests on the trial's first companies was 8,487 tokens. On every US
# company three cases had a reply cut at it, each about working capital
# added, where the model weighs twenty lines over ten years in one thought.
# It is 64,000 since ADR 0101; a reply that long costs three cents.
DEFAULT_MAX_TOKENS: int = 64_000

# The cap the answers saved before ADR 0101 were given under, without its
# being named in their files' names.
_FIRST_DEFAULT_MAX_TOKENS: int = 16_000

# The largest reply the trial's models give. No run may ask for more.
_MOST_TOKENS: int = 128_000

# How long a request may be silent, in seconds. A reply is streamed, so this
# is the longest wait for its next part and not for the whole of it: a reply
# of 60,000 tokens takes four to five minutes at the 210 to 250 tokens a
# second measured on 2026-12-20, and keeps arriving. The library's own limit
# is ten minutes and it tries a request three times, so one that hung held a
# run for half an hour on 2026-12-17. With this limit it is given up after
# three minutes of silence, and the run says so; what was answered is not
# asked again.
_TIMEOUT_SECONDS: float = 180.0

# How often the library makes a request again after it failed, where the
# failure may pass: no connection, a timeout, a busy server, or status 429,
# the API turning requests away for pace (ADR 0089). The library's own number
# is two. Several agents ask at the same time, and a sharp rise in an
# organization's requests is itself turned away for a while; two further
# tries a few seconds apart do not outlast that, and a company would count
# as failed. Before a further try the library waits what the API's
# `retry-after` says, and half a second to eight seconds where it says
# nothing. The cost: a request that hangs holds one agent for up to fifteen
# minutes, five tries of three.
_FURTHER_TRIES: int = 4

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


@dataclass(frozen=True, slots=True)
class LongPromptPrice:
    """A model's second list of prices, for a request whose prompt is long (ADR 0074).

    Attributes:
        over: The number of tokens a prompt has to be longer than.
        price: The prices of such a request, for every one of its tokens,
            those written included.
    """

    over: int
    price: Price


# Anthropic's prices of 2026-12-17. Claude Haiku 5.5's are for a prompt of up
# to 100,000 tokens.
PRICES: Mapping[str, Price] = {
    OPUS: Price(Decimal("4"), Decimal("20"), Decimal("5"), Decimal("0.20")),
    SONNET: Price(Decimal("2"), Decimal("10"), Decimal("2.50"), Decimal("0.10")),
    HAIKU: Price(Decimal("0.10"), Decimal("0.50"), Decimal("0.125"), Decimal("0.01")),
}

# Claude Haiku 5.5 costs five times as much where the prompt is longer,
# Anthropic's prices as read on 2026-12-20. A case was thought to stay far
# below 100,000 tokens. Since the agent reads pages (ADR 0070) it does not:
# seven requests of the runs to 2026-12-20 were over it, and the ledger wrote
# them at the prices above (``tests/regression/test_poc_cost_long_prompt.py``).
LONG_PROMPT_PRICES: Mapping[str, LongPromptPrice] = {
    HAIKU: LongPromptPrice(
        100_000,
        Price(Decimal("0.50"), Decimal("2.50"), Decimal("0.625"), Decimal("0.05")),
    ),
}


def cost(model: str, usage: Usage) -> Decimal:
    """Return what a request cost, in US dollars.

    A request is priced by one list as a whole: where the model has a second
    list and the prompt is longer than that list says, every token of the
    request costs the second list's price (ADR 0074).

    Args:
        model: The model's name.
        usage: The tokens of one request, never of several added up: the
            length of each request's own prompt chooses its prices.

    Raises:
        PocError: If the model has no price here. A run on a model whose
            cost cannot be counted would not know when to stop.
    """
    price = PRICES.get(model)
    if price is None:
        raise PocError(
            f"no price is known for the model {model}; the trial runs on {', '.join(PRICES)}"
        )
    long = LONG_PROMPT_PRICES.get(model)
    if long is not None and usage.prompt > long.over:
        price = long.price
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
        max_tokens: int,
        system: str,
        tools: Sequence[ToolSpec],
    ) -> None:
        self._client = client
        self._model = model
        self._effort = effort
        self._max_tokens = max_tokens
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
            # Streamed, and taken whole at its end (ADR 0074). No tool is
            # told to send its arguments on early: nothing here reads a
            # reply before it has ended, and the API would stop holding the
            # arguments to the tool's form.
            with self._client.messages.stream(
                model=self._model,
                max_tokens=self._max_tokens,
                system=self._system,
                tools=self._tools,
                messages=self._messages,
                # The conversation so far is cached as it grows.
                cache_control=_CACHED,
                output_config=self._effort,
            ) as stream:
                response = stream.get_final_message()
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

    def __init__(
        self, name: str, effort: str = DEFAULT_EFFORT, max_tokens: int = DEFAULT_MAX_TOKENS
    ) -> None:
        """Prepare a model.

        Args:
            name: The model's name at the API, one the trial has a price for.
            effort: How much the model spends on a reply: `low`, `medium`,
                `high`, `xhigh` or `max`.
            max_tokens: The most tokens a reply may be, thinking included. A
                reply that reaches it is cut off.

        Raises:
            PocError: If the model has no price here, the effort is no such
                word, or the cap is below one token or above the largest
                reply a model gives.
        """
        if name not in PRICES:
            raise PocError(
                f"no price is known for the model {name}; the trial runs on {', '.join(PRICES)}"
            )
        if effort not in _EFFORTS:
            raise PocError(f"'{effort}' is not an effort; it is one of {', '.join(EFFORTS)}")
        if not 1 <= max_tokens <= _MOST_TOKENS:
            raise PocError(
                f"a reply cannot be capped at {max_tokens:,} tokens; the cap is between 1 and "
                f"{_MOST_TOKENS:,}"
            )
        self._name = name
        self._effort = _EFFORTS[effort]
        self._max_tokens = max_tokens
        # The library looks for credentials when the first request is made,
        # not here: a missing sign-in is told then (``send``).
        self._client = anthropic.Anthropic(timeout=_TIMEOUT_SECONDS, max_retries=_FURTHER_TRIES)

    @property
    def name(self) -> str:
        """The model's name."""
        return self._name

    @property
    def settings(self) -> str:
        """The settings that change an answer, as a saved answer's name holds them.

        The effort, and the cap of a reply where it is not the first
        default of 16,000: the answers saved before the cap was a setting
        were all given under that one, and keep their names (ADR 0074). The
        default of today is named like any other cap (ADR 0101).
        """
        effort = f"effort={self._effort['effort']}"
        if self._max_tokens == _FIRST_DEFAULT_MAX_TOKENS:
            return effort
        return f"{effort},max_tokens={self._max_tokens}"

    @property
    def run_name(self) -> str:
        """The name of a run on this model, where the run is given none (ADR 0075).

        The model with the effort, and with the cap of a reply where it is
        not the first default of 16,000: `claude-haiku-5-5-high`, and
        `claude-haiku-5-5-high-64000` under the default of today. The effort
        is always named, whichever is the default: a run of the same name
        goes on in its folder and applies the rows kept there, so a run
        under the defaults must not take the name of an earlier run under
        other ones.
        """
        name = f"{self._name}-{self._effort['effort']}"
        if self._max_tokens == _FIRST_DEFAULT_MAX_TOKENS:
            return name
        return f"{name}-{self._max_tokens}"

    def open(self, system: str, tools: Sequence[ToolSpec]) -> Conversation:
        """Open a conversation with a system prompt and a set of tools."""
        return _ClaudeConversation(
            self._client, self._name, self._effort, self._max_tokens, system, tools
        )
