"""Bring the lists the SEC download decides on up to date, or read them as saved (ADR 0045).

Three lists say which filings to fetch: the SEC's quarterly indexes (who filed
what), the SEC's list of tickers (which number a ticker stands for), and
OpenFIGI's answers (which ticker a security has). Each is saved as a file, and
a run fetches only what it lacks:

- an index of a finished quarter once, of the current quarter every time;
- the list of tickers every time, because it changes without notice;
- an answer of OpenFIGI once per security.

A failure here stops the run: without the lists nothing can be decided.

The load reads the same lists as they are saved, and asks nobody
(``read_saved_lists``), so that it finds the companies the download found
(ADR 0055).

Author: Emre Tezel
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from functools import partial
from pathlib import Path

from pyvalue.sources import openfigi
from pyvalue.sources.errors import NotAtSourceError, SourceError
from pyvalue.sources.pace import Pace
from pyvalue.sources.sec.companies import read_ticker_list
from pyvalue.sources.sec.index import Filing, Quarter, is_final, quarters, read_index
from pyvalue.sources.sec.source import SOURCE_FOLDER, Fetch
from pyvalue.sources.store import list_file, read_packed, save_packed, unpacked

# The market a security is asked about, as OpenFIGI writes it.
MARKET: str = "US"

# Where the SEC serves its list of tickers.
TICKER_LIST_ADDRESS: str = "https://www.sec.gov/files/company_tickers.json"

# Reports how far a phase is: (steps done, steps in all).
type Progress = Callable[[int, int], None]


@dataclass(frozen=True, slots=True)
class Lists:
    """What the three lists say, after they were brought up to date.

    Attributes:
        filings: Every yearly and quarterly report the indexes list, each
            company's filing once.
        ticker_list: The SEC's numbers under each ticker.
        tickers_of: The US tickers OpenFIGI names for each ISIN.
        indexes: How many quarterly indexes there are.
        indexes_fetched: How many of them this run fetched.
        asked_of_openfigi: How many securities this run asked OpenFIGI about.
    """

    filings: tuple[Filing, ...]
    ticker_list: Mapping[str, frozenset[str]]
    tickers_of: Mapping[str, frozenset[str]]
    indexes: int
    indexes_fetched: int
    asked_of_openfigi: int


def index_file(sources_dir: Path, quarter: Quarter) -> Path:
    """Return where the index of one quarter is kept."""
    return list_file(sources_dir, SOURCE_FOLDER, "full-index", f"{quarter.label}.gz")


def ticker_list_file(sources_dir: Path) -> Path:
    """Return where the SEC's list of tickers is kept."""
    return list_file(sources_dir, SOURCE_FOLDER, "company_tickers.json.gz")


def _quarter_filings(
    sources_dir: Path, quarter: Quarter, newest: bool, get: Callable[[str], bytes]
) -> tuple[tuple[Filing, ...], bool]:
    """Return the reports of one quarter, fetching its index if needed.

    Returns:
        The reports, and whether the index was fetched.
    """
    path = index_file(sources_dir, quarter)
    saved = read_index(read_packed(path), str(path)) if path.is_file() else None
    if saved is not None and is_final(quarter, saved):
        return saved.filings, False
    try:
        body = get(quarter.address)
    except NotAtSourceError:
        # In the first days of a quarter the SEC may not serve its index yet.
        # For any earlier quarter a missing index is a fault like any other.
        if not newest:
            raise
        return (saved.filings if saved is not None else ()), False
    # Read before it is saved: an error page must never get an index's name.
    fetched = read_index(unpacked(body), quarter.address)
    save_packed(body, path)
    return fetched.filings, True


def bring_up_to_date(
    sources_dir: Path,
    isins: Sequence[str],
    today: date,
    contact: str,
    fetch: Fetch,
    ask: openfigi.Ask,
    sec_pace: Pace,
    openfigi_pace: Pace,
    progress: Progress | None = None,
) -> Lists:
    """Fetch what the saved lists lack, and return what they say.

    Args:
        sources_dir: The folder of everything downloaded.
        isins: The securities of the universe.
        today: The day of the run. It decides which quarters exist.
        contact: The contact string the SEC asks for.
        fetch: What fetches an address of the SEC.
        ask: What asks OpenFIGI.
        sec_pace: The pace of the requests to the SEC.
        openfigi_pace: The pace of the requests to OpenFIGI.
        progress: Told after each step how far the lists are.

    Raises:
        SourceError: If a list cannot be fetched, read or saved.
    """
    every_quarter = quarters(today)
    unanswered = [
        isin for isin in isins if openfigi.saved_tickers(sources_dir, MARKET, isin) is None
    ]
    questions = openfigi.batches(unanswered)
    steps = len(every_quarter) + 1 + len(questions)
    done = 0

    def step() -> None:
        nonlocal done
        done += 1
        if progress is not None:
            progress(done, steps)

    def get(address: str) -> bytes:
        return sec_pace.run(partial(fetch, address, contact))

    by_quarter: list[tuple[Filing, ...]] = []
    indexes_fetched = 0
    for quarter in every_quarter:
        listed, fetched = _quarter_filings(sources_dir, quarter, quarter == every_quarter[-1], get)
        by_quarter.append(listed)
        indexes_fetched += fetched
        step()

    body = get(TICKER_LIST_ADDRESS)
    ticker_list = read_ticker_list(unpacked(body), TICKER_LIST_ADDRESS)
    save_packed(body, ticker_list_file(sources_dir))
    step()

    for batch in questions:
        answer = openfigi_pace.run(partial(ask, openfigi.jobs_body(batch, MARKET)))
        for isin, each in zip(batch, openfigi.split_answers(answer, batch), strict=True):
            openfigi.save_answer(sources_dir, MARKET, isin, each)
        step()

    tickers_of = {
        isin: openfigi.saved_tickers(sources_dir, MARKET, isin) or frozenset() for isin in isins
    }
    return Lists(
        filings=_once(by_quarter),
        ticker_list=ticker_list,
        tickers_of=tickers_of,
        indexes=len(every_quarter),
        indexes_fetched=indexes_fetched,
        asked_of_openfigi=len(unanswered),
    )


def _once(by_quarter: Iterable[Iterable[Filing]]) -> tuple[Filing, ...]:
    """List each company's filing once. Should two quarters name it, the earlier one stands."""
    filings: dict[tuple[str, str], Filing] = {}
    for listed in by_quarter:
        for filing in listed:
            filings.setdefault((filing.cik, filing.accession), filing)
    return tuple(filings.values())


def _not_saved(path: Path) -> SourceError:
    """The error for a list the download has not saved."""
    return SourceError(f"{path} is not saved; run `pyvalue sources download` first")


def read_saved_lists(sources_dir: Path, isins: Sequence[str], today: date) -> Lists:
    """Read what the saved lists say, without asking anyone.

    Args:
        sources_dir: The folder of everything downloaded.
        isins: The securities of the universe.
        today: The day of the run. It decides which quarters exist.

    Raises:
        SourceError: If a list is not saved, or cannot be read. The index of
            the newest quarter may be missing: the SEC does not serve it in
            the first days of a quarter.
    """
    every_quarter = quarters(today)
    by_quarter: list[tuple[Filing, ...]] = []
    for quarter in every_quarter:
        path = index_file(sources_dir, quarter)
        if path.is_file():
            by_quarter.append(read_index(read_packed(path), str(path)).filings)
        elif quarter != every_quarter[-1]:
            raise _not_saved(path)

    path = ticker_list_file(sources_dir)
    if not path.is_file():
        raise _not_saved(path)
    ticker_list = read_ticker_list(read_packed(path), str(path))

    tickers_of: dict[str, frozenset[str]] = {}
    for isin in isins:
        saved = openfigi.saved_tickers(sources_dir, MARKET, isin)
        if saved is None:
            raise _not_saved(openfigi.answer_file(sources_dir, MARKET, isin))
        tickers_of[isin] = saved
    return Lists(
        filings=_once(by_quarter),
        ticker_list=ticker_list,
        tickers_of=tickers_of,
        indexes=len(every_quarter),
        indexes_fetched=0,
        asked_of_openfigi=0,
    )
