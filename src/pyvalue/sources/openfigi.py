"""Ask OpenFIGI for the ticker a security trades under on one market.

Two sources know a company by a code that is found through a ticker: the SEC
by its company number, EDINET by its own code (ADR 0041). OpenFIGI's public
mapping service gives the ticker for an ISIN. The ticker is a key for that one
lookup and is not stored in the database; the answers are saved as files, one
per security and market, so a security is asked about once (ADR 0045).

OpenFIGI is sent ISINs and the market's code, and nothing else: no key, and
no contact line. The service answers several questions in one request; what
is saved per security is that security's part of the answer.

Author: Emre Tezel
"""

import json
from collections.abc import Callable, Sequence
from pathlib import Path

from pyvalue.http import fetch_https
from pyvalue.sources.errors import SourceError
from pyvalue.sources.store import read_packed, safe_part, save_packed

# The one host a question may be sent to.
OPENFIGI_HOST: str = "api.openfigi.com"

_MAPPING_URL: str = f"https://{OPENFIGI_HOST}/v3/mapping"

# How many questions the service takes in one request from a client without
# a key.
JOBS_PER_REQUEST: int = 10

# A client without a key may make about twenty-five requests a minute. One
# every 2.6 seconds stays under that.
SECONDS_BETWEEN_REQUESTS: float = 2.6

# A request that failed is made again after these waits. The service asks a
# client that went too fast to wait a minute.
WAITS_BEFORE_ANOTHER_TRY: tuple[float, ...] = (65.0, 65.0)

# What asks OpenFIGI: the body of one request -> the bytes of its answer. A
# parameter of this type lets tests stand in for the network.
type Ask = Callable[[bytes], bytes]


def fetch_from_openfigi(body: bytes) -> bytes:
    """Send one request of questions to OpenFIGI and return its answer.

    Args:
        body: The questions, as ``jobs_body`` writes them.

    Raises:
        SourceError: If the request fails.
    """
    # Only the header that says what the body is. Nothing identifies who asks.
    return fetch_https(
        _MAPPING_URL, OPENFIGI_HOST, {"Content-Type": "application/json"}, SourceError, body=body
    )


def answer_file(sources_dir: Path, market: str, isin: str) -> Path:
    """Return where the saved answer for one security and market is kept."""
    return sources_dir / "openfigi" / "tickers" / safe_part(market) / safe_part(f"{isin}.json.gz")


def batches(isins: Sequence[str]) -> tuple[tuple[str, ...], ...]:
    """Cut securities into the groups that are asked about in one request.

    The securities are put in order first, so the same securities are always
    asked about in the same requests.
    """
    ordered = sorted(isins)
    return tuple(
        tuple(ordered[start : start + JOBS_PER_REQUEST])
        for start in range(0, len(ordered), JOBS_PER_REQUEST)
    )


def jobs_body(isins: Sequence[str], market: str) -> bytes:
    """Write the body of one request: one question per security.

    Args:
        isins: The securities, at most ``JOBS_PER_REQUEST``.
        market: The market's code as OpenFIGI writes it, such as ``US``.
    """
    jobs = [{"idType": "ID_ISIN", "idValue": isin, "exchCode": market} for isin in isins]
    return json.dumps(jobs).encode("utf-8")


def split_answers(body: bytes, isins: Sequence[str]) -> tuple[bytes, ...]:
    """Cut the answer of one request into one answer per security.

    Args:
        body: The answer as the service sent it.
        isins: The securities that were asked about, in the order asked.

    Returns:
        One answer per security, in the same order, ready to be saved.

    Raises:
        SourceError: If the answer is not a list with one entry per question,
            or an entry is neither a finding nor the plain statement that
            nothing was found. An entry that reports an error is refused, so
            a passing fault of the service is never saved as an answer.
    """
    try:
        answers = json.loads(body)
    except ValueError as failure:
        raise SourceError(f"OpenFIGI's answer is not JSON: {failure}") from failure
    if not isinstance(answers, list) or len(answers) != len(isins):
        raise SourceError(
            f"OpenFIGI's answer does not have one entry for each of the {len(isins)} questions"
        )
    each: list[bytes] = []
    for isin, answer in zip(isins, answers, strict=True):
        found = isinstance(answer, dict) and isinstance(answer.get("data"), list)
        nothing = isinstance(answer, dict) and isinstance(answer.get("warning"), str)
        if not (found or nothing):
            raise SourceError(f"OpenFIGI gave no usable answer for {isin}")
        # Written the same way whatever order the service used for the keys.
        each.append(json.dumps(answer, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    return tuple(each)


def tickers(answer: bytes, where: str) -> frozenset[str]:
    """Return the tickers one saved answer names.

    Args:
        answer: The answer for one security, as ``split_answers`` cut it.
        where: What to call the answer in a message.

    Returns:
        The tickers, as OpenFIGI writes them. None when it found nothing.

    Raises:
        SourceError: If the answer is not what ``split_answers`` saves.
    """
    try:
        content = json.loads(answer)
    except ValueError as failure:
        raise SourceError(f"{where} is not JSON: {failure}") from failure
    if not isinstance(content, dict):
        raise SourceError(f"{where} is not an answer of OpenFIGI")
    rows = content.get("data", [])
    if not isinstance(rows, list):
        raise SourceError(f"{where} is not an answer of OpenFIGI")
    return frozenset(
        row["ticker"]
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("ticker"), str) and row["ticker"]
    )


def save_answer(sources_dir: Path, market: str, isin: str, answer: bytes) -> None:
    """Keep the answer for one security and market."""
    save_packed(answer, answer_file(sources_dir, market, isin))


def saved_tickers(sources_dir: Path, market: str, isin: str) -> frozenset[str] | None:
    """Return the tickers of a security's saved answer, or ``None`` if none is saved.

    Raises:
        SourceError: If the saved file cannot be read or is not an answer.
    """
    path = answer_file(sources_dir, market, isin)
    if not path.is_file():
        return None
    return tickers(read_packed(path), str(path))
