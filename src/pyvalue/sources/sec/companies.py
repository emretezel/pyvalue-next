"""Find the companies of the universe at the SEC (ADR 0041, ADR 0045, ADR 0088).

A company is found by code: OpenFIGI gives the US ticker of its security, and
the SEC's own list of tickers gives the SEC's number for the company. A number
counts only when the quarterly indexes show a yearly report under it: a
foreign company can have a US ticker and a number and file no yearly report
there. What code cannot find is settled by a decision row, which adds a number
and never takes one away.

Which of them are US companies is told here too: the rule by which a report is
saved with the pages a person reads (ADR 0088).

Apart from reading the universe's securities, everything here is a pure
function of saved files and the universe, so the same files always find the
same companies: in the download, and in the load that reads what it saved
(ADR 0055).

Author: Emre Tezel
"""

import json
from collections.abc import Iterable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from enum import StrEnum

from pyvalue.db import Database
from pyvalue.sources.decisions.identifier import IdentifierDecision
from pyvalue.sources.errors import SourceError
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.source import SOURCE_CODE

# Why code found no number for a security. The words go into the report.
_NO_TICKER: str = "OpenFIGI names no US ticker"
_NOT_LISTED: str = "the ticker is not in the SEC's list"
_NO_YEARLY_REPORT: str = "no yearly report is filed under the ticker's number"
_SEVERAL: str = "the tickers lead to several numbers that file yearly reports"

# The country an ISIN of a US security begins with.
_US: str = "US"

# The forms a US company reports on: its yearly report, the one for a changed
# fiscal year, and its quarterly report. A foreign company uses others.
_US_FORMS: frozenset[str] = frozenset({"10-K", "10-KT", "10-Q"})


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


@dataclass(frozen=True, slots=True)
class AtSec:
    """The companies found at the SEC, and the reports under each number.

    Attributes:
        findings: What was found for each security, in the order of the
            ISINs.
        filings_of: Every yearly and quarterly report under each SEC number,
            oldest first. A number that files no yearly report is here too;
            it is simply not among those found.
    """

    findings: tuple[Finding, ...]
    filings_of: Mapping[str, tuple[Filing, ...]]


def securities_of_universe(database: Database) -> tuple[Security, ...]:
    """Read the securities of the universe, each with its company.

    Raises:
        SourceError: If the universe is empty.
        DatabaseError: If the database is not ready.
    """
    with database.unit_of_work() as work:
        names = {company.company_id: company.name for company in work.companies.all()}
        securities = tuple(
            Security(isin=each.isin, company_id=each.company_id, company=names[each.company_id])
            for each in work.instruments.all()
        )
    if not securities:
        raise SourceError("the universe is empty; run `pyvalue universe load` first")
    return securities


def find_at_sec(
    securities: Sequence[Security],
    filings: Iterable[Filing],
    tickers_of: Mapping[str, frozenset[str]],
    ticker_list: Mapping[str, frozenset[str]],
    decisions: Sequence[IdentifierDecision],
) -> AtSec:
    """Find the universe's companies at the SEC, and list the reports under each number.

    Args:
        securities: The securities to find.
        filings: Every report the indexes list.
        tickers_of: The US tickers OpenFIGI names for each ISIN.
        ticker_list: The SEC's numbers under each ticker.
        decisions: The decisions on identifiers.
    """
    grouped: dict[str, list[Filing]] = {}
    for filing in filings:
        grouped.setdefault(filing.cik, []).append(filing)
    filings_of = {
        number: tuple(sorted(reports, key=lambda each: (each.filed_on, each.accession)))
        for number, reports in grouped.items()
    }
    # A number counts only when it files a yearly report (ADR 0045). Its
    # quarterly reports are taken with it, never on their own (ADR 0054).
    yearly_filers = {
        number for number, reports in filings_of.items() if any(each.is_yearly for each in reports)
    }
    findings = find_companies(securities, tickers_of, ticker_list, yearly_filers, decisions)
    return AtSec(findings=findings, filings_of=filings_of)


def isins_by_number(findings: Iterable[Finding]) -> dict[str, frozenset[str]]:
    """Return, for each of the SEC's numbers, every ISIN of the company found under it.

    Every ISIN of the company, also of a security no number was found for: a
    company with one ISIN of another country is no US company, whichever of
    its securities led to the number.

    Args:
        findings: What was found for each security of the universe.
    """
    isins_of_company: dict[int, set[str]] = {}
    companies_under: dict[str, set[int]] = {}
    for each in findings:
        company = each.security.company_id
        isins_of_company.setdefault(company, set()).add(each.security.isin)
        for number, _ in each.numbers:
            companies_under.setdefault(number, set()).add(company)
    return {
        number: frozenset(isin for company in companies for isin in isins_of_company[company])
        for number, companies in companies_under.items()
    }


def is_us_company(isins: AbstractSet[str]) -> bool:
    """Say whether a company is a US one: every one of its ISINs begins with ``US``.

    The rule of the trial's draw (ADR 0077), by which a report is saved with
    its pages (ADR 0088) and a company is on the list of the agent's run
    (ADR 0091). Accenture reports as a US company does, under an Irish ISIN,
    and is not one.

    Args:
        isins: Every ISIN of the company. Without one, nothing says that the
            company is a US one.
    """
    return bool(isins) and all(isin.startswith(_US) for isin in isins)


def report_of_a_us_company(filing: Filing, isins: frozenset[str]) -> bool:
    """Say whether a report is a US company's own yearly or quarterly report (ADR 0088).

    Args:
        filing: The report, amended or not.
        isins: Every ISIN of the company it is filed under.
    """
    return filing.form.removesuffix("/A") in _US_FORMS and is_us_company(isins)
