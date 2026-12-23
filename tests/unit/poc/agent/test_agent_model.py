"""Tests for the agent's ``model``: a conversation on the Claude API, with the library stubbed.

No test makes a request: a stand-in takes the place of Anthropic's client,
keeps what it is asked, and answers with a reply a test wrote. A reply is
streamed (ADR 0074), so the stand-in gives a stream that is entered, read
whole and left, as the library's is.

Author: Emre Tezel
"""

from types import SimpleNamespace

import anthropic
import pytest

from pyvalue.poc.agent.conversation import ToolCall, ToolResult, ToolSpec, Usage
from pyvalue.poc.agent.model import (
    DEFAULT_EFFORT,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    EFFORTS,
    HAIKU,
    OPUS,
    ClaudeModel,
)
from pyvalue.poc.errors import PocError

_TOOL = ToolSpec(
    "try_rows",
    "Try rows.",
    {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    strict=True,
)


class _WhileRead:
    """A failure that comes while a reply arrives, not when the request is made."""

    def __init__(self, failure: Exception) -> None:
        self.failure = failure


class _Stream:
    """A stand-in for the library's stream of one reply."""

    def __init__(self, reply: object) -> None:
        self._reply = reply
        self.left = False

    def __enter__(self) -> _Stream:
        # The library makes the request here: a refused sign-in is told now.
        if isinstance(self._reply, Exception):
            raise self._reply
        return self

    def __exit__(self, *failure: object) -> None:
        self.left = True

    def get_final_message(self) -> object:
        if isinstance(self._reply, _WhileRead):
            raise self._reply.failure
        return self._reply


class _Client:
    """A stand-in for Anthropic's client: it keeps each request and says what it was told to."""

    def __init__(self, replies: list[object]) -> None:
        self.requests: list[dict[str, object]] = []
        self.streams: list[_Stream] = []
        self._replies = replies
        self.messages = SimpleNamespace(stream=self._stream)

    def _stream(self, **request: object) -> _Stream:
        # The messages are one list that grows: keep what it held at this request.
        messages = request["messages"]
        assert isinstance(messages, list)
        self.requests.append({**request, "messages": list(messages)})
        stream = _Stream(self._replies.pop(0))
        self.streams.append(stream)
        return stream


def _response(*blocks: object, stop: str = "tool_use") -> SimpleNamespace:
    """A reply of the API, as far as the module reads one."""
    return SimpleNamespace(
        content=list(blocks),
        stop_reason=stop,
        usage=SimpleNamespace(
            input_tokens=1_000,
            output_tokens=100,
            cache_read_input_tokens=4_000,
            cache_creation_input_tokens=None,
        ),
    )


def _model(
    monkeypatch: pytest.MonkeyPatch, *replies: object, name: str = OPUS
) -> tuple[ClaudeModel, _Client]:
    """Make a model whose client is the stand-in."""
    client = _Client(list(replies))
    monkeypatch.setattr(anthropic, "Anthropic", lambda timeout, max_retries: client)
    return ClaudeModel(name, "low"), client


def test_a_request_carries_the_prompt_the_tools_and_the_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The system prompt and the conversation are cached; the effort is the run's."""
    model, client = _model(monkeypatch, _response(SimpleNamespace(type="text", text="Looking.")))

    model.open("the prompt", [_TOOL]).send("the case")

    (request,) = client.requests
    assert request["model"] == OPUS
    assert request["system"] == [
        {"type": "text", "text": "the prompt", "cache_control": {"type": "ephemeral"}}
    ]
    assert request["tools"] == [
        {
            "name": "try_rows",
            "description": "Try rows.",
            "input_schema": dict(_TOOL.schema),
            "strict": True,
        }
    ]
    assert request["messages"] == [{"role": "user", "content": "the case"}]
    assert request["cache_control"] == {"type": "ephemeral"}
    assert request["output_config"] == {"effort": "low"}
    assert request["max_tokens"] == DEFAULT_MAX_TOKENS == 64_000
    # Thinking is left to the model, and no other model answers in its place.
    assert "thinking" not in request
    assert "fallbacks" not in request
    assert model.name == OPUS


def test_a_reply_is_read_into_its_words_its_calls_and_its_tokens(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A thinking block is neither words nor a call; a missing count of tokens is none."""
    model, _ = _model(
        monkeypatch,
        _response(
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text="The line is its own."),
            SimpleNamespace(type="tool_use", id="toolu_1", name="try_rows", input={"rows": []}),
            SimpleNamespace(type="tool_use", id="toolu_2", name="submit", input="not a mapping"),
        ),
    )

    reply = model.open("the prompt", [_TOOL]).send("the case")

    assert reply.text == "The line is its own."
    assert reply.calls == (
        ToolCall("toolu_1", "try_rows", {"rows": []}),
        ToolCall("toolu_2", "submit", {}),
    )
    assert reply.stop == "tool_use"
    assert reply.usage == Usage(input=1_000, output=100, cache_read=4_000, cache_write=0)


def test_the_next_request_holds_the_reply_as_it_came_and_every_result_in_one_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The model reads its own turns again, thinking included."""
    blocks = [
        SimpleNamespace(type="thinking", thinking=""),
        SimpleNamespace(type="tool_use", id="toolu_1", name="try_rows", input={}),
    ]
    model, client = _model(
        monkeypatch, _response(*blocks), _response(SimpleNamespace(type="text", text="Done."))
    )
    conversation = model.open("the prompt", [_TOOL])

    conversation.send("the case")
    conversation.send([ToolResult("toolu_1", "kept"), ToolResult("toolu_2", "no such tool", True)])

    messages = client.requests[1]["messages"]
    assert isinstance(messages, list)
    assert messages[1] == {"role": "assistant", "content": blocks}
    assert messages[2] == {
        "role": "user",
        "content": [
            {"type": "tool_result", "tool_use_id": "toolu_1", "content": "kept", "is_error": False},
            {
                "type": "tool_result",
                "tool_use_id": "toolu_2",
                "content": "no such tool",
                "is_error": True,
            },
        ],
    }


def test_a_request_that_cannot_reach_the_api_is_one_line_a_person_can_act_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The library has already tried again; what still fails is told plainly."""
    # Made without its request: only its kind matters here.
    unreachable = anthropic.APIConnectionError.__new__(anthropic.APIConnectionError)
    model, _ = _model(monkeypatch, unreachable)

    with pytest.raises(PocError, match="could not be reached, or did not answer in time"):
        model.open("the prompt", [_TOOL]).send("the case")


def test_a_reply_is_streamed_and_taken_whole_and_the_stream_is_left(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Also when it fails while it arrives: a silence of three minutes is told in one line."""
    silent = anthropic.APITimeoutError.__new__(anthropic.APITimeoutError)
    model, client = _model(
        monkeypatch, _response(SimpleNamespace(type="text", text="Done.")), _WhileRead(silent)
    )
    conversation = model.open("the prompt", [_TOOL])

    assert conversation.send("the case").text == "Done."
    with pytest.raises(PocError, match="could not be reached, or did not answer in time"):
        conversation.send([ToolResult("toolu_1", "kept")])

    assert [stream.left for stream in client.streams] == [True, True]


def test_the_cap_of_a_reply_is_the_runs_and_is_named_in_the_settings_but_for_the_first_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The answers saved before the cap was a setting keep their names (ADR 0074).

    They were given under 16,000 tokens, which is why that cap, and no
    other, goes unnamed: the default of today is named (ADR 0101).
    """
    client = _Client([_response(SimpleNamespace(type="text", text="Looking."))])
    monkeypatch.setattr(anthropic, "Anthropic", lambda timeout, max_retries: client)

    ClaudeModel(HAIKU, "high", 32_000).open("the prompt", [_TOOL]).send("the case")

    assert client.requests[0]["max_tokens"] == 32_000
    assert ClaudeModel(HAIKU, "high", 32_000).settings == "effort=high,max_tokens=32000"
    assert ClaudeModel(HAIKU, "medium", 16_000).settings == "effort=medium"
    assert ClaudeModel(HAIKU, "low", DEFAULT_MAX_TOKENS).settings == "effort=low,max_tokens=64000"


def test_a_run_is_asked_with_haiku_at_high_effort_where_it_does_not_say(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The author's choice of 2026-12-20 (ADR 0075), with the longer reply of ADR 0101."""
    client = _Client([_response(SimpleNamespace(type="text", text="Looking."))])
    monkeypatch.setattr(anthropic, "Anthropic", lambda timeout, max_retries: client)

    assert (DEFAULT_MODEL, DEFAULT_EFFORT, DEFAULT_MAX_TOKENS) == (HAIKU, "high", 64_000)
    assert EFFORTS == ("low", "medium", "high", "xhigh", "max")
    model = ClaudeModel(DEFAULT_MODEL)
    model.open("the prompt", [_TOOL]).send("the case")

    (request,) = client.requests
    assert request["model"] == "claude-haiku-5-5"
    assert request["output_config"] == {"effort": "high"}
    assert request["max_tokens"] == 64_000
    assert model.settings == "effort=high,max_tokens=64000"


def test_a_run_without_a_name_is_named_by_the_model_the_effort_and_a_cap_that_is_not_the_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The effort is always named: a run under the defaults must not go on in the folder of
    an earlier run, such as `claude-haiku-5-5`, the run of 2026-12-17 at medium effort."""
    monkeypatch.setattr(anthropic, "Anthropic", lambda timeout, max_retries: _Client([]))

    assert ClaudeModel(HAIKU).run_name == "claude-haiku-5-5-high-64000"
    assert ClaudeModel(HAIKU, "medium", 16_000).run_name == "claude-haiku-5-5-medium"
    assert ClaudeModel(OPUS, "xhigh", 32_000).run_name == "claude-opus-5-5-xhigh-32000"
    # The first default, under which the runs to 2026-12-23 were made, goes unnamed.
    assert ClaudeModel(HAIKU, "high", 16_000).run_name == "claude-haiku-5-5-high"


def test_a_request_may_be_silent_for_three_minutes_and_not_the_librarys_ten(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One that hung held a run for half an hour on 2026-12-17."""
    asked: list[float] = []

    def client(timeout: float, max_retries: int) -> _Client:
        asked.append(timeout)
        return _Client([])

    monkeypatch.setattr(anthropic, "Anthropic", client)

    ClaudeModel(OPUS)

    assert asked == [180.0]


def test_a_failed_request_is_made_five_times_in_all(monkeypatch: pytest.MonkeyPatch) -> None:
    """Agents that ask side by side are turned away for pace now and then (ADR 0089).

    The library waits before each further try as long as the API says; two
    further tries, its own number, do not outlast a sharp rise in requests.
    """
    further: list[int] = []

    def client(timeout: float, max_retries: int) -> _Client:
        further.append(max_retries)
        return _Client([])

    monkeypatch.setattr(anthropic, "Anthropic", client)

    ClaudeModel(OPUS)

    assert further == [4]


def test_every_conversation_of_a_model_is_held_through_one_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Agents that work side by side share the model, and with it the sign-in (ADR 0089)."""
    made: list[_Client] = []

    def client(timeout: float, max_retries: int) -> _Client:
        made.append(_Client([_response(SimpleNamespace(type="text", text="One.")) for _ in "ab"]))
        return made[-1]

    monkeypatch.setattr(anthropic, "Anthropic", client)
    model = ClaudeModel(OPUS)

    model.open("the prompt", [_TOOL]).send("a first case")
    model.open("the prompt", [_TOOL]).send("a second case")

    assert len(made) == 1


def test_a_machine_that_is_not_signed_in_is_told_how_to_sign_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The library says so at the first request; another fault of its kind is not hidden."""
    missing = TypeError("Could not resolve authentication method. Expected one of api_key ...")
    model, _ = _model(monkeypatch, missing)
    faulty, _ = _model(monkeypatch, TypeError("unexpected keyword argument"))

    with pytest.raises(PocError, match="sign in with `ant auth login`, or set ANTHROPIC_API_KEY"):
        model.open("the prompt", [_TOOL]).send("the case")
    with pytest.raises(TypeError, match="unexpected keyword argument"):
        faulty.open("the prompt", [_TOOL]).send("the case")


@pytest.mark.parametrize("cap", [0, -1, 128_001])
def test_a_cap_below_one_token_or_above_the_largest_reply_is_refused(
    monkeypatch: pytest.MonkeyPatch, cap: int
) -> None:
    """Before anything is asked; the largest reply a model gives is itself a cap."""
    monkeypatch.setattr(anthropic, "Anthropic", lambda timeout, max_retries: _Client([]))

    with pytest.raises(PocError, match="the cap is between 1 and 128,000"):
        ClaudeModel(HAIKU, "medium", cap)
    assert ClaudeModel(HAIKU, "medium", 128_000).name == HAIKU


def test_a_model_without_a_price_or_an_effort_that_is_no_word_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Before anything is asked: a run on it could not count its money."""
    monkeypatch.setattr(anthropic, "Anthropic", lambda timeout, max_retries: _Client([]))

    with pytest.raises(PocError, match="no price is known for the model claude-opus-4"):
        ClaudeModel("claude-opus-4")
    with pytest.raises(PocError, match="'extreme' is not an effort"):
        ClaudeModel(HAIKU, "extreme")
    assert ClaudeModel(HAIKU).name == HAIKU
