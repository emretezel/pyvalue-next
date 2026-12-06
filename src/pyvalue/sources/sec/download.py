"""The download of the SEC's yearly reports, from start to finish (ADR 0045).

This is the one function the command line calls. It reads the securities of
the universe from the database, brings the lists up to date, finds the
companies, downloads the tagged data of every yearly report that is not saved
yet, and writes the two report files.

It writes no table: a download saves files and never the database (ADR 0041).
And it can be run again at any time. A filing that is saved is a whole file
under its final name, so a run fetches exactly what is missing.

Author: Emre Tezel
"""

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from functools import partial
from pathlib import Path

from pyvalue.db import Database
from pyvalue.saved_file import save_whole
from pyvalue.sources import openfigi
from pyvalue.sources.errors import SourceError
from pyvalue.sources.identifier_decisions import IdentifierDecision, packaged_identifier_decisions
from pyvalue.sources.pace import Pace
from pyvalue.sources.sec import source
from pyvalue.sources.sec.companies import Finding, FoundBy, Security, find_companies
from pyvalue.sources.sec.folder import LISTING_NAME, Kind, folder_address, is_kind, read_listing
from pyvalue.sources.sec.folder import tagged_files as choose_tagged_files
from pyvalue.sources.sec.index import YearlyFiling
from pyvalue.sources.sec.lists import Progress, bring_up_to_date
from pyvalue.sources.sec.package import Member, build_package, read_manifest
from pyvalue.sources.sec.report import FilingOutcome, FilingStatus, ReportFiles, write_reports
from pyvalue.sources.store import filing_file

# How many filings in a row may fail before the run gives up. A client the
# SEC has blocked fails on every request, and must not go on asking for hours.
FAILURES_IN_A_ROW_THAT_STOP_A_RUN: int = 10


@dataclass(frozen=True, slots=True)
class SecDownload:
    """What one run of the download did, and what is on disk after it.

    Attributes:
        securities: How many securities the universe has.
        companies: How many companies they belong to.
        indexes: How many quarterly indexes there are.
        indexes_fetched: How many of them this run fetched.
        asked_of_openfigi: How many securities this run asked OpenFIGI about.
        findings: What was found for each security, in the order of the
            ISINs.
        outcomes: Every yearly report of the companies found, with what is
            saved for it.
        chosen: How many of those reports this run was to have. All of them,
            unless the run was limited to some companies.
        downloaded: How many this run fetched and saved.
        stopped_early: Whether the run gave up after too many failures in a
            row.
        reports: Where the two report files were written.
    """

    securities: int
    companies: int
    indexes: int
    indexes_fetched: int
    asked_of_openfigi: int
    findings: tuple[Finding, ...]
    outcomes: tuple[FilingOutcome, ...]
    chosen: int
    downloaded: int
    stopped_early: bool
    reports: ReportFiles

    @property
    def securities_found(self) -> int:
        """How many securities have a number at the SEC."""
        return sum(1 for each in self.findings if each.numbers)

    @property
    def securities_found_by_decision(self) -> int:
        """How many of them only a decision row found."""
        return sum(
            1
            for each in self.findings
            if each.numbers and all(how is FoundBy.DECISION for _, how in each.numbers)
        )

    @property
    def companies_found(self) -> int:
        """How many companies have a number at the SEC."""
        return len({each.security.company_id for each in self.findings if each.numbers})

    @property
    def numbers(self) -> int:
        """Under how many of the SEC's numbers those companies file."""
        return len({number for each in self.findings for number, _ in each.numbers})

    def count(self, status: FilingStatus) -> int:
        """Return how many yearly reports are in one state."""
        return sum(1 for each in self.outcomes if each.status is status)


def package_file(sources_dir: Path, filing: YearlyFiling) -> Path:
    """Return where the zip of one filing is kept."""
    return filing_file(sources_dir, source.SOURCE_FOLDER, filing.cik, filing.accession, ".zip")


def _universe(database: Database) -> tuple[Security, ...]:
    """Read the securities of the universe, each with its company."""
    with database.unit_of_work() as work:
        names = {company.company_id: company.name for company in work.companies.all()}
        securities = tuple(
            Security(isin=each.isin, company_id=each.company_id, company=names[each.company_id])
            for each in work.instruments.all()
        )
    if not securities:
        raise SourceError("the universe is empty; run `pyvalue universe load` first")
    return securities


def _spread(numbers: Sequence[str], limit: int | None) -> tuple[str, ...]:
    """Choose the companies of a trial run, spread evenly over all of them.

    The numbers are in order and the choice is by position, so a second trial
    run takes the same companies, and no id of the database decides.
    """
    if limit is None or limit >= len(numbers):
        return tuple(numbers)
    return tuple(numbers[position * len(numbers) // limit] for position in range(limit))


def _download_filing(
    filing: YearlyFiling, destination: Path, fetched_on: date, get: Callable[[str], bytes]
) -> None:
    """Fetch the tagged data of one filing and keep it as one zip.

    Raises:
        SourceError: If the folder's listing or one of the files cannot be
            fetched, or a file is not what its name says. Nothing is kept
            then: the next run tries the whole filing again.
    """
    folder = folder_address(filing.cik, filing.accession)
    listing = get(folder + LISTING_NAME)
    members: list[Member] = []
    for name, kind in choose_tagged_files(read_listing(listing, folder + LISTING_NAME)):
        body = get(folder + name)
        if not is_kind(body, kind):
            # A server in trouble answers with a page of text under any name.
            raise SourceError(f"{folder}{name} is not the {kind.value} file its name says it is")
        members.append(Member(name=name, kind=kind, body=body))
    save_whole(build_package(filing, fetched_on, listing, members), destination, SourceError)


def _outcome(sources_dir: Path, filing: YearlyFiling, failure: str | None) -> FilingOutcome:
    """Say what is on disk for one yearly report after the run."""
    path = package_file(sources_dir, filing)
    if failure is not None:
        return FilingOutcome(filing, FilingStatus.FAILED, 0, failure)
    if not path.is_file():
        return FilingOutcome(filing, FilingStatus.NOT_DOWNLOADED, 0, "")
    manifest = read_manifest(path)
    if manifest.count(Kind.INSTANCE):
        status = FilingStatus.SAVED
    elif manifest.tagged_files:
        status = FilingStatus.NO_DATA_FILE
    else:
        status = FilingStatus.NO_TAGGED_DATA
    return FilingOutcome(filing, status, manifest.tagged_files, "")


def download_sec(
    database: Database,
    sources_dir: Path,
    reports_dir: Path,
    user_agent: Callable[[], str],
    *,
    limit: int | None = None,
    today: date | None = None,
    fetch: source.Fetch = source.fetch,
    ask: openfigi.Ask = openfigi.fetch_from_openfigi,
    decisions: Sequence[IdentifierDecision] | None = None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    lists_progress: Progress | None = None,
    filings_progress: Progress | None = None,
) -> SecDownload:
    """Download the yearly reports of the universe's companies from the SEC.

    Args:
        database: The database the universe is read from. Nothing is
            written to it.
        sources_dir: The folder of everything downloaded.
        reports_dir: Where the two report files are written.
        user_agent: Returns the contact string the SEC asks for. It is
            handed to the SEC's fetch and to nothing else.
        limit: Download the filings of this many companies only, spread
            evenly over those found. For a trial run. The lists are brought
            up to date in full all the same.
        today: The day of the run; today when not given. Tests pass their
            own.
        fetch: What fetches an address of the SEC. Tests pass their own.
        ask: What asks OpenFIGI. Tests pass their own.
        decisions: The decisions on identifiers. Defaults to the ones
            shipped with the package; tests pass their own.
        clock: What returns the seconds that have passed, for the pace.
        sleep: What waits, for the pace. Tests pass one that does not.
        lists_progress: Told how far the lists are.
        filings_progress: Told how far the filings are.

    Returns:
        What the run did and what is on disk after it.

    Raises:
        SourceError: If the universe is empty, a list cannot be brought up
            to date, or a file cannot be written. A filing that cannot be
            downloaded does not raise: it is counted and listed.
        ConfigError: If the settings have no contact string.
        DatabaseError: If the database is not ready.
    """
    # Read before anything is fetched: a broken decisions file should stop
    # the run at once, not after the lists.
    if decisions is None:
        decisions = packaged_identifier_decisions()
    day = today if today is not None else date.today()
    securities = _universe(database)

    # Asked for once and kept in a local: it goes to the SEC's fetch only.
    contact = user_agent()
    sec_pace = Pace(source.SECONDS_BETWEEN_REQUESTS, source.WAITS_BEFORE_ANOTHER_TRY, clock, sleep)
    openfigi_pace = Pace(
        openfigi.SECONDS_BETWEEN_REQUESTS, openfigi.WAITS_BEFORE_ANOTHER_TRY, clock, sleep
    )

    def get(address: str) -> bytes:
        return sec_pace.run(partial(fetch, address, contact))

    lists = bring_up_to_date(
        sources_dir,
        [each.isin for each in securities],
        day,
        contact,
        fetch,
        ask,
        sec_pace,
        openfigi_pace,
        lists_progress,
    )

    filings_of: dict[str, list[YearlyFiling]] = {}
    for filing in lists.filings:
        filings_of.setdefault(filing.cik, []).append(filing)
    for reports in filings_of.values():
        reports.sort(key=lambda each: (each.filed_on, each.accession))

    findings = find_companies(
        securities, lists.tickers_of, lists.ticker_list, filings_of.keys(), decisions
    )
    numbers = sorted({number for each in findings for number, _ in each.numbers})
    chosen = [filing for number in _spread(numbers, limit) for filing in filings_of.get(number, ())]

    failures: dict[tuple[str, str], str] = {}
    downloaded = 0
    in_a_row = 0
    stopped_early = False
    for position, filing in enumerate(chosen, start=1):
        destination = package_file(sources_dir, filing)
        if not destination.is_file():
            try:
                _download_filing(filing, destination, day, get)
            except SourceError as failure:
                failures[(filing.cik, filing.accession)] = str(failure)
                in_a_row += 1
                if in_a_row >= FAILURES_IN_A_ROW_THAT_STOP_A_RUN:
                    stopped_early = True
                    break
            else:
                downloaded += 1
                in_a_row = 0
        if filings_progress is not None:
            filings_progress(position, len(chosen))

    # Every report of every company found, not only those this run was to
    # have: the files describe what is on disk.
    outcomes = tuple(
        _outcome(sources_dir, filing, failures.get((filing.cik, filing.accession)))
        for number in numbers
        for filing in filings_of.get(number, ())
    )
    return SecDownload(
        securities=len(securities),
        companies=len({each.company_id for each in securities}),
        indexes=lists.indexes,
        indexes_fetched=lists.indexes_fetched,
        asked_of_openfigi=lists.asked_of_openfigi,
        findings=findings,
        outcomes=outcomes,
        chosen=len(chosen),
        downloaded=downloaded,
        stopped_early=stopped_early,
        reports=write_reports(reports_dir / source.SOURCE_FOLDER, findings, filings_of, outcomes),
    )
