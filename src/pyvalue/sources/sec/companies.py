"""Find the companies of the universe at the SEC (ADR 0041, ADR 0045).

A company is found by code: OpenFIGI gives the US ticker of its security, and
the SEC's own list of tickers gives the SEC's number for the company. A number
counts only when the quarterly indexes show a yearly report under it: a
foreign company can have a US ticker and a number and file no yearly report
there. What code cannot find is settled by a decision row, which adds a number
and never takes one away.

Everything here is a pure function of saved files and the universe, so the
same files always find the same companies.

Author: Emre Tezel
"""

import json
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from enum import StrEnum

from pyvalue.sources.errors import SourceError
from pyvalue.sources.identifier_decisions import IdentifierDecision
from pyvalue.sources.sec.source import SOURCE_CODE

# Why code found no number for a security. The words go into the report.
_NO_TICKER: str = "OpenFIGI names no US ticker"
_NOT_LISTED: str = "the ticker is not in the SEC's list"
_NO_YEARLY_REPORT: str = "no yearly report is filed under the ticker's number"
_SEVERAL: str = "the tickers lead to several numbers that file yearly reports"


class FoundBy(StrEnum):
    """How a number of the SEC was found for a security."""

    TICKER = "ticker"
    DECISION = "decision"


@dataclass(frozen=True, slots=True)
class Security:
    """One security of the universe, with the company that issued it.

    Attributes:
        isin: The security's ISIN.
        company_id: The database's id of its company. It groups the
            securities of one company during a run and goes into no file:
            it changes on every rebuild.
        company: The company's name.
    """

    isin: str
    company_id: int
    company: str


@dataclass(frozen=True, slots=True)
class Finding:
    """What was found at the SEC for one security.

    Attributes:
        security: The security.
        tickers: The US tickers OpenFIGI names for it, in order.
        numbers: The SEC's numbers for its company, each with how it was
            found, in order. Empty when nothing was found.
        note: Why code found no number, or empty when it found one. A
            security found by a decision alone keeps the note.
    """

    security: Security
    tickers: tuple[str, ...]
    numbers: tuple[tuple[str, FoundBy], ...]
    note: str


def normal_ticker(ticker: str) -> str:
    """Write a ticker the one way both lists are compared in.

    OpenFIGI writes a class of share as ``BRK/B`` and the SEC as ``BRK-B``.
    """
    return ticker.strip().upper().replace("/", "-").replace(".", "-").replace(" ", "-")


def read_ticker_list(body: bytes, where: str) -> Mapping[str, frozenset[str]]:
    """Read the SEC's list of tickers.

    Args:
        body: The list as the SEC serves it: JSON, one entry per ticker.
        where: What to call the file in a message.

    Returns:
        The SEC's company numbers under each ticker, written with ten
        digits. A ticker normally has one.

    Raises:
        SourceError: If the bytes are not that list.
    """
    try:
        content = json.loads(body)
    except ValueError as failure:
        raise SourceError(f"{where} is not JSON: {failure}") from failure
    numbers: dict[str, set[str]] = {}
    entries = content.values() if isinstance(content, dict) else ()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        ticker, number = entry.get("ticker"), entry.get("cik_str")
        # The number is an integer in the list; a text of digits is read too.
        if isinstance(ticker, str) and ticker and isinstance(number, int | str):
            digits = str(number)
            if digits.isascii() and digits.isdigit():
                numbers.setdefault(normal_ticker(ticker), set()).add(digits.zfill(10))
    if not numbers:
        # An error page, or a list in a new shape: either way nothing can be
        # found with it, and saying so beats finding no company at all.
        raise SourceError(f"{where} is not the SEC's list of tickers")
    return {ticker: frozenset(each) for ticker, each in numbers.items()}


def find_companies(
    securities: Sequence[Security],
    tickers_of: Mapping[str, frozenset[str]],
    ticker_list: Mapping[str, frozenset[str]],
    yearly_filers: AbstractSet[str],
    decisions: Sequence[IdentifierDecision],
) -> tuple[Finding, ...]:
    """Find the SEC's numbers for the securities of the universe.

    Args:
        securities: The securities to find.
        tickers_of: The US tickers OpenFIGI names for each ISIN.
        ticker_list: The SEC's numbers under each ticker, from
            ``read_ticker_list``.
        yearly_filers: The numbers the indexes show a yearly report for.
        decisions: The decisions on identifiers. Those of another source,
            or of a security that is not asked about, are passed over.

    Returns:
        One finding per security, in the order of the ISINs.
    """
    decided = {each.isin: each.identifier for each in decisions if each.source == SOURCE_CODE}
    findings: list[Finding] = []
    for security in sorted(securities, key=lambda each: each.isin):
        named = sorted(tickers_of.get(security.isin, frozenset()))
        listed: set[str] = set()
        for ticker in named:
            listed |= ticker_list.get(normal_ticker(ticker), frozenset())
        filing = sorted(listed & yearly_filers)

        numbers: dict[str, FoundBy] = {}
        note = ""
        if len(filing) == 1:
            numbers[filing[0]] = FoundBy.TICKER
        elif filing:
            # Two companies that both file: code must not choose between them.
            note = _SEVERAL
        elif listed:
            note = _NO_YEARLY_REPORT
        elif named:
            note = _NOT_LISTED
        else:
            note = _NO_TICKER

        # A decision adds its number beside what code found. The same number
        # found both ways stays found by ticker: the row is then not needed.
        if security.isin in decided:
            numbers.setdefault(decided[security.isin], FoundBy.DECISION)

        findings.append(
            Finding(
                security=security,
                tickers=tuple(named),
                numbers=tuple(sorted(numbers.items())),
                note=note,
            )
        )
    return tuple(findings)
