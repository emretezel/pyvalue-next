"""Tests for ``pyvalue.sources.http``: the one function every request of pyvalue goes through.

No test here touches the network. A request is tested against a stand-in for
urllib's opener, which records what would have been sent.

Author: Emre Tezel
"""

import gzip
import http.client
import io
import urllib.error
import urllib.request
from email.message import Message
from types import TracebackType
from typing import Self

import pytest

from pyvalue.sources import NotAtSourceError, SourceError
from pyvalue.sources.http import _NoRedirect, fetch_https
from pyvalue.sources.sec import source

_CONTACT: str = "Sample Person sample@example.org"
_HOST: str = "data.example.org"
# Stands in for an API key. The space and the ampersand are there on purpose: a
# key must not be able to break out of its place in the address.
_KEY: str = "sample key&0123456789"
_KEY_SENT: str = "sample+key%260123456789"
_URL: str = "https://data.example.org/files/one.json"
_SEC_URL: str = "https://www.sec.gov/Archives/edgar/data/1/2/primary_doc.xml"


class _Response:
    """What urllib hands back for one request: a body and its headers."""

    def __init__(self, body: bytes, encoding: str | None) -> None:
        self._body = body
        self.headers = Message()
        if encoding is not None:
            self.headers["Content-Encoding"] = encoding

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
    """Stands in for urllib's opener: records the request, answers or fails."""

    def __init__(self, answer: _Response | Exception) -> None:
        self._answer = answer
        self.requests: list[urllib.request.Request] = []

    def open(self, request: urllib.request.Request, timeout: float) -> _Response:
        """Record the request and give the prepared answer."""
        assert timeout > 0
        self.requests.append(request)
        if isinstance(self._answer, Exception):
            raise self._answer
        return self._answer


def _install(monkeypatch: pytest.MonkeyPatch, answer: _Response | Exception) -> _Opener:
    """Make every fetch talk to a stand-in opener and return it."""
    opener = _Opener(answer)

    def build_opener(*handlers: type[urllib.request.BaseHandler]) -> _Opener:
        return opener

    monkeypatch.setattr(urllib.request, "build_opener", build_opener)
    return opener


# --- The shared fetch ------------------------------------------------------------------------


def test_the_headers_are_sent_and_a_compressed_answer_is_asked_for(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The caller's headers go out as given, plus the request for compression."""
    opener = _install(monkeypatch, _Response(b"{}", None))

    body = fetch_https(_URL, _HOST, {"User-Agent": "someone", "Accept": "text/x"})

    (request,) = opener.requests
    assert body == b"{}"
    assert request.full_url == _URL
    assert dict(request.header_items()) == {
        "User-agent": "someone",
        "Accept": "text/x",
        "Accept-encoding": "gzip",
    }


def test_a_compressed_answer_is_unpacked(monkeypatch: pytest.MonkeyPatch) -> None:
    """The filings are several megabytes, so they are asked for compressed."""
    _install(monkeypatch, _Response(gzip.compress(b"<filing/>"), "gzip"))

    assert fetch_https(_URL, _HOST, {}) == b"<filing/>"


@pytest.mark.parametrize(
    "failure",
    [
        pytest.param(urllib.error.URLError("no route to host"), id="network"),
        pytest.param(
            urllib.error.HTTPError(_URL, 403, "Forbidden", Message(), io.BytesIO(b"")), id="http"
        ),
        pytest.param(TimeoutError("timed out"), id="timeout"),
    ],
)
def test_a_failed_download_is_reported_with_the_address_and_never_a_header(
    monkeypatch: pytest.MonkeyPatch, failure: Exception
) -> None:
    """The message names the address and the cause, and nothing that was sent."""
    _install(monkeypatch, failure)

    with pytest.raises(SourceError, match="cannot download https://data.example.org/") as raised:
        fetch_https(_URL, _HOST, {"User-Agent": _CONTACT})

    assert _CONTACT not in str(raised.value)
    assert "sample@example.org" not in str(raised.value)


def test_a_damaged_compressed_answer_is_a_failed_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """A body that claims to be compressed and is not must not escape as a raw error."""
    _install(monkeypatch, _Response(b"not gzip at all", "gzip"))

    with pytest.raises(SourceError, match="cannot download"):
        fetch_https(_URL, _HOST, {})


@pytest.mark.parametrize(
    "url",
    [
        pytest.param("https://example.org/files/one.json", id="other host"),
        pytest.param("http://data.example.org/files/one.json", id="no https"),
        pytest.param("https://data.example.org.evil.example/one.json", id="look-alike host"),
        pytest.param("https://data.example.org@evil.example/one.json", id="host hidden as a user"),
        pytest.param("file:///etc/hosts", id="a local file"),
    ],
)
def test_no_other_address_is_ever_fetched(monkeypatch: pytest.MonkeyPatch, url: str) -> None:
    """A request goes to the named host over HTTPS and nowhere else."""
    opener = _install(monkeypatch, _Response(b"", None))

    with pytest.raises(SourceError, match="refusing to fetch .* only https://data.example.org/"):
        fetch_https(url, _HOST, {"User-Agent": _CONTACT})

    assert opener.requests == []


def test_a_redirect_is_never_followed() -> None:
    """urllib would repeat the request, headers included, at the new address."""
    follow_up = _NoRedirect().redirect_request(
        urllib.request.Request(_URL),
        io.BytesIO(b""),
        302,
        "Found",
        Message(),
        "https://example.org/elsewhere",
    )

    assert follow_up is None


def test_every_request_is_made_with_the_redirect_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    """The guard only works if it is in the opener that sends the request."""
    built: list[tuple[type[urllib.request.BaseHandler], ...]] = []
    opener = _Opener(_Response(b"{}", None))

    def build_opener(*handlers: type[urllib.request.BaseHandler]) -> _Opener:
        built.append(handlers)
        return opener

    monkeypatch.setattr(urllib.request, "build_opener", build_opener)

    fetch_https(_URL, _HOST, {})
    source.fetch(_SEC_URL, _CONTACT)

    assert built == [(_NoRedirect,)] * 2


# --- Secret parts of an address --------------------------------------------------------------


def test_a_secret_part_is_added_to_the_address_that_is_requested(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Some sources take their key as part of the address, so that is where it goes."""
    opener = _install(monkeypatch, _Response(b"[]", None))

    fetch_https(_URL, _HOST, {}, secret_query={"api_token": _KEY})

    (request,) = opener.requests
    assert request.full_url == f"{_URL}?api_token={_KEY_SENT}"


def test_a_secret_part_joins_the_parts_the_address_already_has(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An address with a query keeps it."""
    opener = _install(monkeypatch, _Response(b"[]", None))

    fetch_https(f"{_URL}?fmt=json", _HOST, {}, secret_query={"api_token": _KEY})

    (request,) = opener.requests
    assert request.full_url == f"{_URL}?fmt=json&api_token={_KEY_SENT}"


@pytest.mark.parametrize(
    "failure",
    [
        pytest.param(urllib.error.URLError("no route to host"), id="network"),
        pytest.param(
            urllib.error.HTTPError(
                f"{_URL}?api_token={_KEY_SENT}", 401, "Unauthorized", Message(), io.BytesIO(b"")
            ),
            id="refused",
        ),
        pytest.param(TimeoutError("timed out"), id="timeout"),
        pytest.param(
            # What the standard library raises for an address it will not send:
            # its text quotes the address, secret included.
            http.client.InvalidURL(
                f"URL can't contain control characters. '/files/one.json?api_token={_KEY}'"
            ),
            id="an address the library refuses, quoted plainly",
        ),
        pytest.param(
            http.client.InvalidURL(f"nonnumeric port in '/one.json?api_token={_KEY_SENT}'"),
            id="an address the library refuses, quoted as sent",
        ),
    ],
)
def test_a_secret_part_is_in_no_message_whatever_fails(
    monkeypatch: pytest.MonkeyPatch, failure: Exception
) -> None:
    """The message names the address without its secret parts, and a cleaned cause."""
    _install(monkeypatch, failure)

    with pytest.raises(SourceError, match="cannot download https://data.example.org/") as raised:
        fetch_https(_URL, _HOST, {}, secret_query={"api_token": _KEY})

    message = str(raised.value)
    assert _KEY not in message
    assert _KEY_SENT not in message
    # The cause may quote the address that was requested, and a traceback
    # would print it, so it is not kept.
    assert raised.value.__cause__ is None
    assert raised.value.__suppress_context__


def test_a_refused_address_is_reported_without_the_secret_part(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The host check runs on the address before the secret is added."""
    opener = _install(monkeypatch, _Response(b"", None))

    with pytest.raises(SourceError, match="refusing to fetch") as raised:
        fetch_https(
            "https://elsewhere.example.org/x",
            _HOST,
            {},
            secret_query={"api_token": _KEY},
        )

    assert opener.requests == []
    assert _KEY not in str(raised.value)
    assert _KEY_SENT not in str(raised.value)


def test_a_failure_without_a_secret_keeps_its_cause(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nothing secret was sent, so the cause stays for whoever reads a traceback."""
    failure = urllib.error.URLError("no route to host")
    _install(monkeypatch, failure)

    with pytest.raises(SourceError) as raised:
        fetch_https(_URL, _HOST, {})

    assert raised.value.__cause__ is failure


def test_an_address_the_library_refuses_is_a_failed_download(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """It must not escape as a raw error: the command line prints only pyvalue's own."""
    _install(monkeypatch, http.client.InvalidURL("URL can't contain control characters."))

    with pytest.raises(SourceError, match="cannot download"):
        fetch_https(_URL, _HOST, {})


# --- A document the host does not have -------------------------------------------------------


def _answered(status: int) -> urllib.error.HTTPError:
    """Return the error urllib raises when a host answers with a failure status."""
    return urllib.error.HTTPError(_URL, status, "No", Message(), io.BytesIO(b""))


def test_a_document_the_host_does_not_have_is_told_apart(monkeypatch: pytest.MonkeyPatch) -> None:
    """A host answers so for a document it does not have: an answer, not a fault."""
    _install(monkeypatch, _answered(404))

    with pytest.raises(NotAtSourceError, match="cannot download"):
        fetch_https(_URL, _HOST, {})


@pytest.mark.parametrize("status", [401, 403, 500])
def test_every_other_answer_is_the_ordinary_failure(
    monkeypatch: pytest.MonkeyPatch, status: int
) -> None:
    """Only "not found" has a meaning of its own."""
    _install(monkeypatch, _answered(status))

    with pytest.raises(SourceError) as raised:
        fetch_https(_URL, _HOST, {})

    assert not isinstance(raised.value, NotAtSourceError)


# --- A request with a body -------------------------------------------------------------------


def test_a_body_makes_the_request_a_post(monkeypatch: pytest.MonkeyPatch) -> None:
    """ADR 0045: a lookup service takes its question in the body."""
    opener = _install(monkeypatch, _Response(b"[]", None))

    answer = fetch_https(_URL, _HOST, {"Content-Type": "application/json"}, body=b'[{"q": 1}]')

    (request,) = opener.requests
    assert answer == b"[]"
    assert request.get_method() == "POST"
    assert request.data == b'[{"q": 1}]'
    assert request.get_header("Content-type") == "application/json"


def test_without_a_body_the_request_is_a_get(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every download that sends nothing stays what it was."""
    opener = _install(monkeypatch, _Response(b"{}", None))

    fetch_https(_URL, _HOST, {})

    (request,) = opener.requests
    assert request.get_method() == "GET"
    assert request.data is None


def test_a_body_is_in_no_message(monkeypatch: pytest.MonkeyPatch) -> None:
    """A failed request names the address and the cause, not what was sent."""
    _install(monkeypatch, urllib.error.URLError("no route to host"))

    with pytest.raises(SourceError) as raised:
        fetch_https(_URL, _HOST, {}, body=b"what-was-asked")

    assert "what-was-asked" not in str(raised.value)
