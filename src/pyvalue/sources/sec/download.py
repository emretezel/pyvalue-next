"""The download of the SEC's reports, from start to finish (ADR 0045, ADR 0046, ADR 0054, ADR 0069).

This is the one function the command line calls. It reads the securities of
the universe from the database, brings the lists up to date, finds the
companies, downloads the tagged data of every yearly and quarterly report that
is not saved yet, and writes the two report files. For a report without tagged statements
it downloads the company's pages as well, for an agent to read later. For
the companies it is told, it downloads the pages of every report, tagged
statements or not, for whoever has to check a figure against the page
(ADR 0069).

It writes no table: a download saves files and never the database (ADR 0041).
And it can be run again at any time. A filing that is saved is a whole file
under its final name, so a run fetches exactly what is missing.

Author: Emre Tezel
"""

import time
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from datetime import date
from functools import partial
from pathlib import Path

from pyvalue.db import Database
from pyvalue.sources import openfigi
from pyvalue.sources.decisions.identifier import IdentifierDecision, packaged_identifier_decisions
from pyvalue.sources.errors import SourceError
from pyvalue.sources.pace import Pace
from pyvalue.sources.sec import source
from pyvalue.sources.sec.companies import Finding, FoundBy, find_at_sec, securities_of_universe
from pyvalue.sources.sec.folder import (
    LISTING_NAME,
    Kind,
    carries_statements,
    folder_address,
    is_kind,
    is_page,
    pages,
    read_listing,
)
from pyvalue.sources.sec.folder import tagged_files as choose_tagged_files
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.lists import Progress, bring_up_to_date
from pyvalue.sources.sec.package import Member, build_package, package_file, read_manifest
from pyvalue.sources.sec.report import FilingOutcome, FilingStatus, ReportFiles, write_reports
from pyvalue.sources.store import save_whole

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
        outcomes: Every yearly and quarterly report of the companies found,
            with what is saved for it.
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

    @property
    def documents(self) -> int:
        """How many pages are saved, over all reports without tagged statements."""
        return sum(
            each.documents for each in self.outcomes if each.status is not FilingStatus.SAVED
        )

    @property
    def documents_beside_statements(self) -> int:
        """How many pages are saved, over all reports with tagged statements.

        None unless the download was told a company to keep the pages of
        (ADR 0069).
        """
        return sum(each.documents for each in self.outcomes if each.status is FilingStatus.SAVED)

    @property
    def yearly(self) -> int:
        """How many of the reports listed are yearly ones."""
        return sum(1 for each in self.outcomes if each.filing.is_yearly)

    @property
    def quarterly(self) -> int:
        """How many of the reports listed are quarterly ones."""
        return len(self.outcomes) - self.yearly

    def count(self, status: FilingStatus) -> int:
        """Return how many reports are in one state."""
        return sum(1 for each in self.outcomes if each.status is status)


def _spread(numbers: Sequence[str], limit: int | None) -> tuple[str, ...]:
    """Choose the companies of a trial run, spread evenly over all of them.

    The numbers are in order and the choice is by position, so a second trial
    run takes the same companies, and no id of the database decides.
    """
    if limit is None or limit >= len(numbers):
        return tuple(numbers)
    return tuple(numbers[position * len(numbers) // limit] for position in range(limit))


def _download_filing(
    filing: Filing,
    destination: Path,
    fetched_on: date,
    get: Callable[[str], bytes],
    keep_pages: bool,
) -> None:
    """Fetch what is kept of one filing and keep it as one zip.

    The tagged data always. The company's pages too when no data file tags a
    statement: the statements are then in the pages, which an agent reads,
    and an agent reads saved files only (ADR 0046). And whenever the caller
    says so, for a company whose every report is kept with its pages
    (ADR 0069).

    Args:
        filing: The filing, as the index names it.
        destination: Where its zip is kept.
        fetched_on: The day of the download.
        get: What fetches an address of the SEC, at the SEC's pace.
        keep_pages: Whether the pages are kept even when the statements are
            tagged.

    Raises:
        SourceError: If the folder's listing or one of the files cannot be
            fetched, or a file is not what its name says. Nothing is kept
            then: the next run tries the whole filing again.
    """
    folder = folder_address(filing.cik, filing.accession)
    listing = get(folder + LISTING_NAME)
    names = read_listing(listing, folder + LISTING_NAME)
    members: list[Member] = []
    for name, kind in choose_tagged_files(names):
        body = get(folder + name)
        if not is_kind(body, kind):
            # A server in trouble answers with a page of text under any name.
            raise SourceError(f"{folder}{name} is not the {kind.value} file its name says it is")
        members.append(Member(name=name, kind=kind, body=body))
    # Decided on the data file itself, not on its size: one tagged figure of
    # a statement is enough, and a cover page has none.
    with_statements = any(
        carries_statements(each.body, folder + each.name)
        for each in members
        if each.kind is Kind.INSTANCE
    )
    if keep_pages or not with_statements:
        for name, kind in pages(names, filing.accession):
            body = get(folder + name)
            if not is_page(name, body):
                raise SourceError(f"{folder}{name} is not the page its name says it is")
            members.append(Member(name=name, kind=kind, body=body))
    # The description says what was found in the data file: with pages kept
    # for some companies' tagged reports, the files no longer tell (ADR 0069).
    package = build_package(filing, fetched_on, listing, members, with_statements=with_statements)
    save_whole(package, destination)


def _outcome(sources_dir: Path, filing: Filing, failure: str | None) -> FilingOutcome:
    """Say what is on disk for one report after the run."""
    path = package_file(sources_dir, filing)
    if failure is not None:
        return FilingOutcome(filing, FilingStatus.FAILED, 0, 0, failure)
    if not path.is_file():
        return FilingOutcome(filing, FilingStatus.NOT_DOWNLOADED, 0, 0, "")
    manifest = read_manifest(path)
    if not manifest.count(Kind.INSTANCE):
        status = FilingStatus.NO_DATA_FILE if manifest.tagged_files else FilingStatus.NO_TAGGED_DATA
    elif manifest.with_statements:
        status = FilingStatus.SAVED
    else:
        # The description says what the download found in the data file, so
        # no data file has to be opened again to know it.
        status = FilingStatus.NO_TAGGED_STATEMENTS
    return FilingOutcome(filing, status, manifest.tagged_files, manifest.documents, "")


def download_sec(
    database: Database,
    sources_dir: Path,
    reports_dir: Path,
    user_agent: Callable[[], str],
    *,
    limit: int | None = None,
    only: Collection[str] | None = None,
    pages_for: Collection[str] = frozenset(),
    today: date | None = None,
    fetch: source.Fetch = source.fetch,
    ask: openfigi.Ask = openfigi.fetch_from_openfigi,
    decisions: Sequence[IdentifierDecision] | None = None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    lists_progress: Progress | None = None,
    filings_progress: Progress | None = None,
) -> SecDownload:
    """Download the yearly and quarterly reports of the universe's companies from the SEC.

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
        only: Download the filings of these SEC numbers only, ten digits
            each: what the other companies have filed since the last run
            is left for a run without it (ADR 0069). The lists are brought
            up to date in full all the same. Every company found when not
            given. With a limit, the limit is taken among these.
        pages_for: The SEC's numbers, ten digits, of the companies whose
            every report is saved with its pages, tagged statements or not
            (ADR 0069). A filing already saved is not fetched again for it:
            delete its zip. None by default: pages are then kept only for a
            report without tagged statements.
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
    securities = securities_of_universe(database)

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

    at_sec = find_at_sec(securities, lists.filings, lists.tickers_of, lists.ticker_list, decisions)
    findings, filings_of = at_sec.findings, at_sec.filings_of
    numbers = sorted({number for each in findings for number, _ in each.numbers})
    # The numbers this run downloads for: all that were found, or of them
    # the ones the caller named.
    wanted = numbers if only is None else [number for number in numbers if number in only]
    chosen = [filing for number in _spread(wanted, limit) for filing in filings_of.get(number, ())]

    failures: dict[tuple[str, str], str] = {}
    downloaded = 0
    in_a_row = 0
    stopped_early = False
    for position, filing in enumerate(chosen, start=1):
        destination = package_file(sources_dir, filing)
        if not destination.is_file():
            try:
                _download_filing(filing, destination, day, get, filing.cik in pages_for)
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
