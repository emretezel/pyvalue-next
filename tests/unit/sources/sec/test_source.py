"""Tests for ``pyvalue.sources.sec.source``: the one place that asks the SEC.

No test reaches the network: the request level is replaced by a stand-in.

Author: Emre Tezel
"""

import io
import urllib.error
import urllib.request
from email.message import Message
from types import TracebackType
from typing import Self

import pytest

from pyvalue.sources import NotAtSourceError, SourceError
from pyvalue.sources.sec import source

_CONTACT: str = "Sample Person sample@example.org"
_URL: str = "https://www.sec.gov/Archives/edgar/data/1001/000100100116000001/index.json"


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
    """Stands in for urllib's opener: records the request, answers or fails."""

    def __init__(self, answer: _Response | Exception) -> None:
        self._answer = answer
        self.requests: list[urllib.request.Request] = []

    def open(self, request: urllib.request.Request, timeout: float) -> _Response:
        """Record the request and give the prepared answer."""
        self.requests.append(request)
        if isinstance(self._answer, Exception):
            raise self._answer
        return self._answer


def _install(monkeypatch: pytest.MonkeyPatch, answer: _Response | Exception) -> _Opener:
    """Make the fetch talk to a stand-in opener and return it."""
    opener = _Opener(answer)
    monkeypatch.setattr(urllib.request, "build_opener", lambda *handlers: opener)
    return opener


def _answered(status: int) -> urllib.error.HTTPError:
    """Return the error urllib raises when a host answers with a failure status."""
    return urllib.error.HTTPError(_URL, status, "No", Message(), io.BytesIO(b""))


def test_the_contact_string_is_sent_to_the_sec(monkeypatch: pytest.MonkeyPatch) -> None:
    """The SEC asks for it in exactly this header."""
    opener = _install(monkeypatch, _Response(b"{}"))

    assert source.fetch(_URL, _CONTACT) == b"{}"

    (request,) = opener.requests
    assert request.full_url == _URL
    assert request.get_header("User-agent") == _CONTACT


def test_a_document_the_sec_does_not_have_is_told_apart(monkeypatch: pytest.MonkeyPatch) -> None:
    """The download does not ask for it again, and the newest quarter may lack its index."""
    _install(monkeypatch, _answered(404))

    with pytest.raises(NotAtSourceError):
        source.fetch(_URL, _CONTACT)


@pytest.mark.parametrize("status", [403, 429, 503])
def test_every_other_failure_is_one_to_try_again(
    monkeypatch: pytest.MonkeyPatch, status: int
) -> None:
    """A refusal or a busy server is not "not there"; no message carries the contact."""
    _install(monkeypatch, _answered(status))

    with pytest.raises(SourceError) as raised:
        source.fetch(_URL, _CONTACT)

    assert not isinstance(raised.value, NotAtSourceError)
    assert _CONTACT not in str(raised.value)


def test_the_only_host_of_the_contact_string_is_the_sec() -> None:
    """A change of this constant is a change of where personal data may go."""
    assert source.SEC_HOST == "www.sec.gov"


@pytest.mark.parametrize(
    "url",
    [
        pytest.param(
            "https://www.ishares.com/us/products/239696/holdings.csv", id="a fund sponsor's host"
        ),
        pytest.param(
            "https://data.sec.gov/submissions/CIK0000001001.json", id="another server of the SEC"
        ),
        pytest.param("https://example.org/Archives/primary_doc.xml", id="other host"),
        pytest.param("http://www.sec.gov/Archives/primary_doc.xml", id="no https"),
        pytest.param("https://www.sec.gov.example.org/primary_doc.xml", id="look-alike host"),
        pytest.param("https://sec.gov@example.org/primary_doc.xml", id="host hidden as a user"),
    ],
)
def test_the_contact_string_goes_nowhere_but_the_sec(
    monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    """Not to another server of the SEC, nor to the sponsor whose fund the load reads."""
    opener = _install(monkeypatch, _Response(b""))

    with pytest.raises(SourceError, match="refusing to fetch"):
        source.fetch(url, _CONTACT)

    assert opener.requests == []


def test_a_failed_download_names_the_address_and_never_the_contact_string(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """What the command line prints names the address, not the person."""
    _install(monkeypatch, urllib.error.URLError("no route to host"))

    with pytest.raises(SourceError, match="cannot download https://www.sec.gov/") as raised:
        source.fetch(_URL, _CONTACT)

    assert _CONTACT not in str(raised.value)


def test_the_pace_stays_inside_what_the_sec_allows() -> None:
    """The SEC allows ten requests a second; a change here is a change of manners."""
    # Eight a second, the author's choice (ADR 0088), however many downloads
    # run side by side.
    assert source.SECONDS_BETWEEN_REQUESTS >= 0.125
    assert source.DOWNLOADS_SIDE_BY_SIDE == 8
    assert len(source.WAITS_BEFORE_ANOTHER_TRY) == 2
    assert source.SOURCE_CODE == "SEC"
    assert source.SOURCE_FOLDER == "sec"
