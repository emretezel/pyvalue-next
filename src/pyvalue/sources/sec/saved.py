"""The SEC's saved reports of the universe's companies, found without a request (ADR 0055).

The load reads what the download saved. It finds the companies the way the
download found them, from the same saved lists (``lists.read_saved_lists``),
and asks nobody: a load never makes a request (ADR 0041).

A filing two numbers file together is saved under each of them: Rio Tinto
plc and Rio Tinto Limited file one report, and so do Dow Inc. and The Dow
Chemical Company. Here it is one filing that knows every number it is saved
under; the load reads it once, and decides from the report's cover whose it
is.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pyvalue.db import Database
from pyvalue.sources.decisions.identifier import IdentifierDecision, packaged_identifier_decisions
from pyvalue.sources.sec.companies import FoundBy, find_at_sec, securities_of_universe
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.lists import read_saved_lists
from pyvalue.sources.sec.package import package_file


@dataclass(frozen=True, slots=True)
class SavedCompany:
    """A company of the universe found at the SEC.

    Attributes:
        company_id: The database's id of the company.
        numbers: Each SEC number it files under, with how it was found: by
            its ticker for the current one, by a decision row for a former
            one or one code cannot find.
        name: The company's name in the universe.
        isins: Every ISIN of the company, also of a security no number was
            found for: they say whether it is a US company (ADR 0088).
    """

    company_id: int
    numbers: tuple[tuple[str, FoundBy], ...]
    name: str
    isins: frozenset[str]


@dataclass(frozen=True, slots=True)
class SavedFiling:
    """One filing that is saved.

    Attributes:
        filing: The report, as the index names it under the first of its
            numbers.
        path: One saved zip of it. The zips under its other numbers hold
            the same files.
        numbers: Every SEC number it is saved under, in order.
    """

    filing: Filing
    path: Path
    numbers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SavedAtSec:
    """The universe's companies at the SEC, and their saved filings.

    Attributes:
        companies: The companies found, in the order of their ids.
        filings: Each saved filing of theirs once, oldest first.
    """

    companies: tuple[SavedCompany, ...]
    filings: tuple[SavedFiling, ...]


def saved_at_sec(
    database: Database,
    sources_dir: Path,
    *,
    today: date | None = None,
    decisions: Sequence[IdentifierDecision] | None = None,
) -> SavedAtSec:
    """Find the universe's companies at the SEC, and their saved filings, from saved files.

    Args:
        database: The database the universe is read from.
        sources_dir: The folder of everything downloaded.
        today: The day of the run; today when not given.
        decisions: The decisions on identifiers. Defaults to the ones
            shipped with the package; tests pass their own.

    Raises:
        SourceError: If the universe is empty, or a list is not saved.
        DatabaseError: If the database is not ready.
    """
    if decisions is None:
        decisions = packaged_identifier_decisions()
    securities = securities_of_universe(database)
    lists = read_saved_lists(
        sources_dir,
        [each.isin for each in securities],
        today if today is not None else date.today(),
    )
    at_sec = find_at_sec(securities, lists.filings, lists.tickers_of, lists.ticker_list, decisions)

    numbers_of: dict[int, dict[str, FoundBy]] = {}
    names: dict[int, str] = {}
    isins_of: dict[int, set[str]] = {}
    for finding in at_sec.findings:
        security = finding.security
        names[security.company_id] = security.company
        # Every security of the company, whichever of them led to a number.
        isins_of.setdefault(security.company_id, set()).add(security.isin)
        known = numbers_of.setdefault(security.company_id, {})
        for number, found_by in finding.numbers:
            # Found by its ticker for one security and by a decision for
            # another, a number is the company's current one.
            if known.get(number) is not FoundBy.TICKER:
                known[number] = found_by
    companies = tuple(
        SavedCompany(
            company_id,
            tuple(sorted(numbers.items())),
            names[company_id],
            frozenset(isins_of[company_id]),
        )
        for company_id, numbers in sorted(numbers_of.items())
        if numbers
    )

    by_filing: dict[str, tuple[Filing, Path, list[str]]] = {}
    for number in sorted({number for each in companies for number, _ in each.numbers}):
        for filing in at_sec.filings_of.get(number, ()):
            path = package_file(sources_dir, filing)
            if not path.is_file():
                continue
            if filing.accession in by_filing:
                by_filing[filing.accession][2].append(number)
            else:
                by_filing[filing.accession] = (filing, path, [number])
    filings = tuple(
        SavedFiling(filing, path, tuple(numbers))
        for filing, path, numbers in sorted(
            by_filing.values(), key=lambda each: (each[0].filed_on, each[0].accession)
        )
    )
    return SavedAtSec(companies=companies, filings=filings)
