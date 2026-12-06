"""Tests for ``pyvalue.sources.openfigi``: a ticker for an ISIN, with saved answers.

No test reaches the network: the request level is replaced by a stand-in.

Author: Emre Tezel
"""

import json
import urllib.request
from email.message import Message
from pathlib import Path
from types import TracebackType
from typing import Self

import pytest

from pyvalue.sources import SourceError
from pyvalue.sources.openfigi import (
    JOBS_PER_REQUEST,
    OPENFIGI_HOST,
    answer_file,
    batches,
    fetch_from_openfigi,
    jobs_body,
    save_answer,
    saved_tickers,
    split_answers,
    tickers,
)


class _Response:
    """What urllib hands back for one request."""

    def __init__(self, body: bytes) -> None:
        self._body = body
        self.headers = Message()

    def read(self) -> bytes:
        """Return the body."""
        return self._body

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        return None


class _Opener:
    """Stands in for urllib's opener and records what would be sent."""

    def __init__(self) -> None:
        self.requests: list[urllib.request.Request] = []

    def open(self, request: urllib.request.Request, timeout: float) -> _Response:
        """Record the request and answer with an empty list."""
        self.requests.append(request)
        return _Response(b"[]")


def test_a_question_goes_to_openfigi_with_nothing_that_names_who_asks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ADR 0045: ISINs and the market, no contact line and no key."""
    opener = _Opener()
    monkeypatch.setattr(urllib.request, "build_opener", lambda *handlers: opener)

    answer = fetch_from_openfigi(b"[]")

    (request,) = opener.requests
    assert answer == b"[]"
    assert request.full_url == "https://api.openfigi.com/v3/mapping"
    assert request.get_method() == "POST"
    assert request.data == b"[]"
    assert dict(request.header_items()) == {
        "Content-type": "application/json",
        "Accept-encoding": "gzip",
    }
    assert OPENFIGI_HOST == "api.openfigi.com"


def test_securities_are_asked_about_ten_at_a_time_in_order() -> None:
    """The same securities always go into the same requests."""
    isins = [f"XX{number:010d}" for number in range(23, 0, -1)]

    groups = batches(isins)

    assert [len(group) for group in groups] == [10, 10, 3]
    assert [isin for group in groups for isin in group] == sorted(isins)
    assert JOBS_PER_REQUEST == 10
    assert batches([]) == ()


def test_a_request_holds_one_question_per_security() -> None:
    """Each asks for the security's line on one market."""
    body = jobs_body(["US0000000001", "US0000000002"], "US")

    assert json.loads(body) == [
        {"idType": "ID_ISIN", "idValue": "US0000000001", "exchCode": "US"},
        {"idType": "ID_ISIN", "idValue": "US0000000002", "exchCode": "US"},
    ]


def test_an_answer_is_cut_into_one_answer_per_security() -> None:
    """A finding and "nothing found" are both answers worth saving."""
    body = json.dumps(
        [
            {"data": [{"ticker": "ALPH", "name": "ALPHA CORP"}]},
            {"warning": "No identifier found."},
        ]
    ).encode()

    first, second = split_answers(body, ["US0000000001", "US0000000002"])

    assert tickers(first, "the first") == frozenset({"ALPH"})
    assert tickers(second, "the second") == frozenset()


def test_the_saved_form_does_not_depend_on_the_order_of_the_keys() -> None:
    """The same answer is always the same file."""
    one = split_answers(b'[{"data": [{"ticker": "A", "name": "N"}]}]', ["US0000000001"])
    other = split_answers(b'[{"data": [{"name": "N", "ticker": "A"}]}]', ["US0000000001"])

    assert one == other


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(b"not json", id="not JSON"),
        pytest.param(b'{"data": []}', id="not a list"),
        pytest.param(b'[{"data": []}]', id="fewer entries than questions"),
        pytest.param(b'[{"data": []}, {"data": []}, {"data": []}]', id="more entries"),
        pytest.param(b'[{"data": []}, {"error": "Too many"}]', id="an entry reports an error"),
        pytest.param(b'[{"data": []}, "text"]', id="an entry is no object"),
    ],
)
def test_an_answer_that_cannot_be_trusted_is_refused(body: bytes) -> None:
    """A passing fault of the service is never saved as an answer."""
    with pytest.raises(SourceError, match="OpenFIGI"):
        split_answers(body, ["US0000000001", "US0000000002"])


def test_every_ticker_of_an_answer_is_read() -> None:
    """A security has one row per market line; a row without a ticker is passed over."""
    answer = json.dumps(
        {"data": [{"ticker": "BRK/B"}, {"ticker": "BRK/B"}, {"ticker": ""}, {"name": "x"}, 7]}
    ).encode()

    assert tickers(answer, "the answer") == frozenset({"BRK/B"})


@pytest.mark.parametrize("answer", [b"not json", b"[]", b'{"data": "text"}'])
def test_a_saved_file_that_is_no_answer_is_refused(answer: bytes) -> None:
    """The message names the file."""
    with pytest.raises(SourceError, match="the saved file"):
        tickers(answer, "the saved file")


def test_an_answer_is_saved_per_security_and_market(tmp_path: Path) -> None:
    """ADR 0045: one file per security, under the market it was asked for."""
    assert saved_tickers(tmp_path, "US", "US0000000001") is None

    save_answer(tmp_path, "US", "US0000000001", b'{"data":[{"ticker":"ALPH"}]}')

    path = tmp_path / "openfigi" / "tickers" / "US" / "US0000000001.json.gz"
    assert answer_file(tmp_path, "US", "US0000000001") == path
    assert path.is_file()
    assert saved_tickers(tmp_path, "US", "US0000000001") == frozenset({"ALPH"})


def test_nothing_found_is_a_saved_answer_too(tmp_path: Path) -> None:
    """So the security is not asked about again on every run."""
    save_answer(tmp_path, "US", "US0000000002", b'{"warning":"No identifier found."}')

    assert saved_tickers(tmp_path, "US", "US0000000002") == frozenset()
