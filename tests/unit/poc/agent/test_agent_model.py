"""Tests for the agent's ``model``: a conversation on the Claude API, with the library stubbed.

No test makes a request: a stand-in takes the place of Anthropic's client,
keeps what it is asked, and answers with a reply a test wrote.

Author: Emre Tezel
"""

from types import SimpleNamespace

import anthropic
import pytest

from pyvalue.poc.agent.conversation import ToolCall, ToolResult, ToolSpec, Usage
from pyvalue.poc.agent.model import HAIKU, OPUS, ClaudeModel
from pyvalue.poc.errors import PocError

_TOOL = ToolSpec(
    "try_rows",
    "Try rows.",
    {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    strict=True,
)


class _Client:
    """A stand-in for Anthropic's client: it keeps each request and says what it was told to."""

    def __init__(self, replies: list[object]) -> None:
        self.requests: list[dict[str, object]] = []
        self._replies = replies
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **request: object) -> object:
        # The messages are one list that grows: keep what it held at this request.
        messages = request["messages"]
        assert isinstance(messages, list)
        self.requests.append({**request, "messages": list(messages)})
        reply = self._replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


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
    monkeypatch.setattr(anthropic, "Anthropic", lambda timeout: client)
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


def test_a_request_is_given_three_minutes_and_not_the_librarys_ten(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One that hung held a run for half an hour on 2026-12-17."""
    asked: list[float] = []

    def client(timeout: float) -> _Client:
        asked.append(timeout)
        return _Client([])

    monkeypatch.setattr(anthropic, "Anthropic", client)

    ClaudeModel(OPUS)

    assert asked == [180.0]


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


def test_a_model_without_a_price_or_an_effort_that_is_no_word_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Before anything is asked: a run on it could not count its money."""
    monkeypatch.setattr(anthropic, "Anthropic", lambda timeout: _Client([]))

    with pytest.raises(PocError, match="no price is known for the model claude-opus-4"):
        ClaudeModel("claude-opus-4")
    with pytest.raises(PocError, match="'extreme' is not an effort"):
        ClaudeModel(HAIKU, "extreme")
    assert ClaudeModel(HAIKU).name == HAIKU
