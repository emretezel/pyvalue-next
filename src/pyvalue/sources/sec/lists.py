"""Bring the lists the SEC download decides on up to date (ADR 0045).

Three lists say which filings to fetch: the SEC's quarterly indexes (who filed
what), the SEC's list of tickers (which number a ticker stands for), and
OpenFIGI's answers (which ticker a security has). Each is saved as a file, and
a run fetches only what it lacks:

- an index of a finished quarter once, of the current quarter every time;
- the list of tickers every time, because it changes without notice;
- an answer of OpenFIGI once per security.

A failure here stops the run: without the lists nothing can be decided.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from functools import partial
from pathlib import Path

from pyvalue.sources import openfigi
from pyvalue.sources.errors import NotAtSourceError
from pyvalue.sources.pace import Pace
from pyvalue.sources.sec.companies import read_ticker_list
from pyvalue.sources.sec.index import Quarter, YearlyFiling, is_final, quarters, read_index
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
        filings: Every yearly report the indexes list, each company's
            filing once.
        ticker_list: The SEC's numbers under each ticker.
        tickers_of: The US tickers OpenFIGI names for each ISIN.
        indexes: How many quarterly indexes there are.
        indexes_fetched: How many of them this run fetched.
        asked_of_openfigi: How many securities this run asked OpenFIGI about.
    """

    filings: tuple[YearlyFiling, ...]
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
) -> tuple[tuple[YearlyFiling, ...], bool]:
    """Return the yearly reports of one quarter, fetching its index if needed.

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

    filings: dict[tuple[str, str], YearlyFiling] = {}
    indexes_fetched = 0
    for quarter in every_quarter:
        listed, fetched = _quarter_filings(sources_dir, quarter, quarter == every_quarter[-1], get)
        indexes_fetched += fetched
        for filing in listed:
            # A filing is listed once. Should two quarters name it, the
            # earlier one stands.
            filings.setdefault((filing.cik, filing.accession), filing)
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
        filings=tuple(filings.values()),
        ticker_list=ticker_list,
        tickers_of=tickers_of,
        indexes=len(every_quarter),
        indexes_fetched=indexes_fetched,
        asked_of_openfigi=len(unanswered),
    )
