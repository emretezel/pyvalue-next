"""The download of the SEC's reports, from start to finish.

The decisions are in ADR 0045, ADR 0046, ADR 0054, ADR 0069 and ADR 0088.

This is the one function the command line calls. It reads the securities of
the universe from the database, brings the lists up to date, finds the
companies, downloads the tagged data of every yearly and quarterly report that
is not saved yet, and writes the two report files. For a report without tagged statements
it downloads the company's pages as well, for an agent to read later. For
the reports it is told to, it downloads the pages though the statements are
tagged, for whoever has to check a figure against the page (ADR 0069). When
such a report was saved before without its pages, they are added to its zip,
and nothing else of it is asked for again (ADR 0088).

Several filings are downloaded side by side, at one pace for all of them
(ADR 0088). Each is a file of its own, so they do not meet; what a run did is
counted in one place, by the thread that started them.

It writes no table: a download saves files and never the database (ADR 0041).
And it can be run again at any time. A filing that is saved is a whole file
under its final name, so a run fetches exactly what is missing.

Author: Emre Tezel
"""

import time
from collections import Counter
from collections.abc import Callable, Collection, Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import date
from enum import Enum, auto
from functools import partial
from itertools import islice
from pathlib import Path

from pyvalue.db import Database
from pyvalue.sources import openfigi
from pyvalue.sources.decisions.identifier import IdentifierDecision, packaged_identifier_decisions
from pyvalue.sources.errors import SourceError
from pyvalue.sources.pace import Pace
from pyvalue.sources.sec import source
from pyvalue.sources.sec.companies import (
    Finding,
    FoundBy,
    find_at_sec,
    isins_by_number,
    securities_of_universe,
)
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
from pyvalue.sources.sec.package import (
    Member,
    build_package,
    package_file,
    read_manifest,
    read_members,
)
from pyvalue.sources.sec.report import FilingOutcome, FilingStatus, ReportFiles, write_reports
from pyvalue.sources.store import save_whole

# How many filings in a row may fail before the run gives up. A client the
# SEC has blocked fails on every request, and must not go on asking for hours.
# In a row is in the order they end, which side by side is not quite the order
# they were started in.
FAILURES_IN_A_ROW_THAT_STOP_A_RUN: int = 10

# What says of a report whether it is saved with its pages though its
# statements are tagged: told the report and every ISIN of its company.
type KeepPages = Callable[[Filing, frozenset[str]], bool]


def _of_no_report(filing: Filing, isins: frozenset[str]) -> bool:
    """Keep the pages of no report with tagged statements: the rule of ADR 0046 alone."""
    return False


class _Done(Enum):
    """What a run did for one filing."""

    # Everything there is to keep of it was saved before.
    NOTHING = auto()
    # The filing was not saved, and is now.
    DOWNLOADED = auto()
    # It was saved without its pages, and has them now.
    PAGES_ADDED = auto()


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
        pages_added: How many that were saved before without their pages got
            them in this run.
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
    pages_added: int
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

        None unless the download was told to keep the pages of such reports
        (ADR 0069, ADR 0088).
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


def _fetch_pages(
    chosen: Sequence[tuple[str, Kind]], folder: str, get: Callable[[str], bytes]
) -> list[Member]:
    """Fetch the pages chosen of one filing's folder.

    Raises:
        SourceError: If one cannot be fetched, or is not what its name says.
    """
    fetched: list[Member] = []
    for name, kind in chosen:
        body = get(folder + name)
        if not is_page(name, body):
            raise SourceError(f"{folder}{name} is not the page its name says it is")
        fetched.append(Member(name=name, kind=kind, body=body))
    return fetched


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
    says so, for a report that is kept with its pages (ADR 0069).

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
    # Decided on the data file itself, not on its size: one tagged fact of
    # a statement is enough, and a cover page has none.
    with_statements = any(
        carries_statements(each.body, folder + each.name)
        for each in members
        if each.kind is Kind.INSTANCE
    )
    if keep_pages or not with_statements:
        members += _fetch_pages(pages(names, filing.accession), folder, get)
    # The description says what was found in the data file: with pages kept
    # for some tagged reports, the files no longer tell (ADR 0069).
    package = build_package(filing, fetched_on, listing, members, with_statements=with_statements)
    save_whole(package, destination)


def _add_pages(filing: Filing, path: Path, get: Callable[[str], bytes]) -> bool:
    """Give a saved filing its pages, when it was saved without them (ADR 0088).

    Which pages it has is in the SEC's listing of the folder, which the zip
    holds. So the pages are all that is asked for. The files the zip had go
    into the new one as they are, checked against their checksums, and the
    day they were fetched stays: the result is the zip a download with the
    pages would have saved that day.

    Args:
        filing: The filing, as the index names it.
        path: Its zip.
        get: What fetches an address of the SEC, at the SEC's pace.

    Returns:
        Whether pages were added. False when the zip has them, or the folder
        holds none.

    Raises:
        SourceError: If the zip cannot be read, or a page cannot be fetched
            or is not what its name says. The zip stays as it was then, and
            the next run tries again.
    """
    manifest = read_manifest(path)
    if manifest.has_pages:
        return False
    saved = read_members(path, manifest)
    listings = [each.body for each in saved if each.kind is Kind.LISTING]
    if len(listings) != 1:
        raise SourceError(f"{path}: {len(listings)} listings of the folder; a zip has one")
    (listing,) = listings
    chosen = pages(read_listing(listing, f"{path}:{LISTING_NAME}"), filing.accession)
    if not chosen:
        return False
    try:
        added = _fetch_pages(chosen, folder_address(filing.cik, filing.accession), get)
    except SourceError as failure:
        # The message goes into the list of filings, beside filings of which
        # nothing is saved. This one has its tagged data.
        raise SourceError(f"saved, but its pages were not added: {failure}") from failure
    kept = [each for each in saved if each.kind is not Kind.LISTING]
    package = build_package(
        filing,
        manifest.fetched_on,
        listing,
        [*kept, *added],
        with_statements=manifest.with_statements,
    )
    save_whole(package, path)
    return True


def _bring_filing_up_to_date(
    filing: Filing,
    destination: Path,
    today: date,
    get: Callable[[str], bytes],
    keep_pages: bool,
) -> _Done:
    """Fetch what is missing of one filing, and nothing that is saved.

    Raises:
        SourceError: If something of it cannot be fetched or kept.
    """
    if not destination.is_file():
        _download_filing(filing, destination, today, get, keep_pages)
        return _Done.DOWNLOADED
    if keep_pages and _add_pages(filing, destination, get):
        return _Done.PAGES_ADDED
    return _Done.NOTHING


@dataclass(slots=True)
class _Tally:
    """What a run has done so far. Only the thread that starts the downloads writes it.

    Attributes:
        done: How many filings each thing was done for.
        failures: Why each filing that failed did, by the SEC's numbers for
            the company and the filing.
        in_a_row: How many of the last filings failed, one after the other.
        stopped_early: Whether so many failed in a row that no further
            filing was started.
    """

    done: Counter[_Done] = field(default_factory=Counter)
    failures: dict[tuple[str, str], str] = field(default_factory=dict)
    in_a_row: int = 0
    stopped_early: bool = False

    def note(self, filing: Filing, ended: Future[_Done]) -> None:
        """Count one filing whose work has ended.

        An error that is not a ``SourceError`` is raised here: it is a fault
        of the code, and no list of failed filings should hide it.
        """
        try:
            did = ended.result()
        except SourceError as failure:
            self.failures[(filing.cik, filing.accession)] = str(failure)
            self.in_a_row += 1
            if self.in_a_row >= FAILURES_IN_A_ROW_THAT_STOP_A_RUN:
                self.stopped_early = True
            return
        self.done[did] += 1
        # A filing nothing was asked for says nothing about the SEC.
        if did is not _Done.NOTHING:
            self.in_a_row = 0


def _work_side_by_side(
    filings: Sequence[Filing],
    work: Callable[[Filing], _Done],
    workers: int,
    progress: Progress | None,
) -> _Tally:
    """Do the work of every filing, several at a time, and count what was done.

    A filing is started only when another has ended and been counted. So a
    run that has to stop starts not one more, and what is under way then is
    ended and counted: a filing is whole or absent.

    Args:
        filings: The filings, started in this order.
        work: What is done for one. It runs in a thread of its own.
        workers: How many at a time. With one, they are done in order.
        progress: Told, after each, how many have ended.
    """
    tally = _Tally()
    ended_so_far = 0
    left = iter(filings)
    under_way: dict[Future[_Done], Filing] = {}
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="download") as pool:
        while True:
            if not tally.stopped_early:
                for filing in islice(left, workers - len(under_way)):
                    under_way[pool.submit(work, filing)] = filing
            if not under_way:
                return tally
            ended, _ = wait(under_way, return_when=FIRST_COMPLETED)
            # In the order they were started, where several ended together.
            for each in [future for future in under_way if future in ended]:
                tally.note(under_way.pop(each), each)
                ended_so_far += 1
                if progress is not None:
                    progress(ended_so_far, len(filings))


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
    keep_pages: KeepPages = _of_no_report,
    side_by_side: int = source.DOWNLOADS_SIDE_BY_SIDE,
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
        keep_pages: Says of a report whether it is saved with its pages
            though its statements are tagged (ADR 0069, ADR 0088). It is told
            the report and every ISIN of its company. A report saved before
            without its pages gets them added. By default it says no: pages
            are then kept only for a report without tagged statements.
        side_by_side: How many filings are downloaded at a time. They share
            the SEC's pace, so more of them ask no faster than it allows
            (ADR 0088).
        today: The day of the run; today when not given. Tests pass their
            own.
        fetch: What fetches an address of the SEC, from several threads at
            once. Tests pass their own.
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
    isins_under = isins_by_number(findings)

    def bring_up_to_date_one(filing: Filing) -> _Done:
        return _bring_filing_up_to_date(
            filing,
            package_file(sources_dir, filing),
            day,
            get,
            keep_pages(filing, isins_under[filing.cik]),
        )

    tally = _work_side_by_side(chosen, bring_up_to_date_one, side_by_side, filings_progress)

    # Every report of every company found, not only those this run was to
    # have: the files describe what is on disk.
    outcomes = tuple(
        _outcome(sources_dir, filing, tally.failures.get((filing.cik, filing.accession)))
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
        downloaded=tally.done[_Done.DOWNLOADED],
        pages_added=tally.done[_Done.PAGES_ADDED],
        stopped_early=tally.stopped_early,
        reports=write_reports(reports_dir / source.SOURCE_FOLDER, findings, filings_of, outcomes),
    )
