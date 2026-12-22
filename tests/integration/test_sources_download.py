"""The SEC download from end to end, against a made-up SEC.

The decisions are in ADR 0045, ADR 0046, ADR 0069 and ADR 0088.

No test here reaches the network. A stand-in serves a small world of made-up
companies and filings, built in this file, and records every request. Every
company, number and file is invented; the ISINs carry correct check digits.

The world, on its "today" of 10 August 2016 (so there are three quarters, the
third still under way):

- Alpha Corp: found by ticker. A report in the older shape (a data file named
  like its schema, four companion files), and an amended report with no tagged
  data: its pages are saved, its image is not.
- Beta Plc: found by ticker. A report tagged inside its page, with a schema
  that holds the companion files. It also files Zeta's report together with
  Zeta. The page is served only in the tests of ADR 0069 and ADR 0088, where
  the download is told to keep Beta's pages.
- Gamma Inc: a ticker and a number, but only a notice of a late filing. Not
  found.
- Delta Ltd: OpenFIGI knows no ticker; a decision row gives the number. Its
  report is in the quarter under way.
- Epsilon Co: a class ticker, written ``EPS/B`` by OpenFIGI and ``EPS-B`` by
  the SEC. One of its files fails in the first run.
- Zeta Inc: two securities, one number. It also files an amended report whose
  data file holds the cover page and no statement: its pages are saved too.
- Eta Holdings: its ticker leads to a new number without a report; a decision
  row gives the former one.
- Theta SA: a ticker the SEC's list does not have. Not found.

Author: Emre Tezel
"""

import gzip
import json
import threading
import zipfile
from collections.abc import Callable, Collection
from datetime import date
from pathlib import Path

import pytest

from pyvalue.db import Database
from pyvalue.identifiers import is_valid_isin
from pyvalue.poc.companies import Company, us_companies
from pyvalue.sources import (
    FilingStatus,
    IdentifierDecision,
    NotAtSourceError,
    SecDownload,
    SourceError,
    download_sec,
    report_of_a_us_company,
)
from pyvalue.sources.sec import Filing, FoundBy, read_saved_report, saved_at_sec
from pyvalue.sources.sec import download as download_module
from pyvalue.sources.sec.index import Quarter
from pyvalue.sources.sec.lists import index_file, read_saved_lists, ticker_list_file

pytestmark = pytest.mark.integration

_CONTACT: str = "Sample Person sample@example.org"
_TODAY: date = date(2016, 8, 10)
_ARCHIVES: str = "https://www.sec.gov/Archives/"
_TICKERS_URL: str = "https://www.sec.gov/files/company_tickers.json"


def _isin(stem: str) -> str:
    """Return a made-up ISIN: the eleven characters given, plus their check digit."""
    for digit in "0123456789":
        if is_valid_isin(stem + digit):
            return stem + digit
    raise AssertionError(f"no check digit fits {stem}")


_A: str = _isin("US00000A000")
_B: str = _isin("US00000B000")
_C: str = _isin("US00000C000")
_D: str = _isin("US00000D000")
_E: str = _isin("US00000E000")
_F1: str = _isin("US00000F100")
_F2: str = _isin("US00000F200")
_G: str = _isin("US00000G000")
_H: str = _isin("US00000H000")

# The universe: each company with its securities.
_UNIVERSE: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Alpha Corp", (_A,)),
    ("Beta Plc", (_B,)),
    ("Gamma Inc", (_C,)),
    ("Delta Ltd", (_D,)),
    ("Epsilon Co", (_E,)),
    ("Zeta Inc", (_F1, _F2)),
    ("Eta Holdings", (_G,)),
    ("Theta SA", (_H,)),
)

# What OpenFIGI answers for each security.
_FIGI: dict[str, dict[str, object]] = {
    _A: {"data": [{"ticker": "ALPH", "exchCode": "US"}]},
    _B: {"data": [{"ticker": "BETA", "exchCode": "US"}]},
    _C: {"data": [{"ticker": "GAMM", "exchCode": "US"}]},
    _D: {"warning": "No identifier found."},
    _E: {"data": [{"ticker": "EPS/B", "exchCode": "US"}]},
    _F1: {"data": [{"ticker": "ZETA", "exchCode": "US"}]},
    _F2: {"data": [{"ticker": "ZETAP", "exchCode": "US"}]},
    _G: {"data": [{"ticker": "ETA", "exchCode": "US"}]},
    _H: {"data": [{"ticker": "THET", "exchCode": "US"}]},
}

# The SEC's list of tickers. Eta's ticker leads to its new number, 1008.
_TICKERS: dict[str, dict[str, object]] = {
    "0": {"cik_str": 1001, "ticker": "ALPH", "title": "Alpha Corp"},
    "1": {"cik_str": 1002, "ticker": "BETA", "title": "Beta Plc"},
    "2": {"cik_str": 1003, "ticker": "GAMM", "title": "Gamma Inc"},
    "3": {"cik_str": 1005, "ticker": "EPS-B", "title": "Epsilon Co"},
    "4": {"cik_str": 1006, "ticker": "ZETA", "title": "Zeta Inc"},
    "5": {"cik_str": 1006, "ticker": "ZETAP", "title": "Zeta Inc"},
    "6": {"cik_str": 1008, "ticker": "ETA", "title": "Eta Holdings"},
}

_DECISIONS: tuple[IdentifierDecision, ...] = (
    IdentifierDecision(_D, "Delta Ltd", "SEC", "0000001004", date(2026, 12, 6), "Made up"),
    IdentifierDecision(_G, "Eta Holdings", "SEC", "0000001007", date(2026, 12, 6), "Made up"),
)

_INDEX_HEADER: str = (
    "Description:           Master Index of EDGAR Dissemination Feed\n"
    "Last Data Received:    {last}\n"
    "Comments:              webmaster@sec.gov\n"
    "Anonymous FTP:         ftp://ftp.sec.gov/edgar/\n"
    "Cloud HTTP:            https://www.sec.gov/Archives/\n"
    "\n\n\n\n"
    "CIK|Company Name|Form Type|Date Filed|Filename\n"
    "--------------------------------------------------------------------------------\n"
)

# The rows of the three quarterly indexes. Other forms stand among them.
_QUARTERS: dict[int, tuple[str, tuple[str, ...]]] = {
    1: (
        "March 31, 2016",
        (
            "1001|ALPHA | CORP|10-K|2016-02-01|edgar/data/1001/0001001001-16-000001.txt",
            "1001|ALPHA | CORP|8-K|2016-02-02|edgar/data/1001/0001001001-16-000090.txt",
            "1003|GAMMA INC|NT 10-K|2016-03-30|edgar/data/1003/0001003003-16-000091.txt",
            "1003|GAMMA INC|8-K|2016-03-31|edgar/data/1003/0001003003-16-000092.txt",
            "1005|EPSILON CO|40-F|2016-03-10|edgar/data/1005/0001005005-16-000005.txt",
            "1007|ETA HOLDINGS OLD|10-K|2016-01-15|edgar/data/1007/0001007007-16-000007.txt",
            "1008|ETA HOLDINGS|8-K|2016-03-01|edgar/data/1008/0001008008-16-000093.txt",
        ),
    ),
    2: (
        "June 30, 2016",
        (
            "1001|ALPHA CORP /DE/|10-K/A|2016-05-02|edgar/data/1001/0001001001-16-000002.txt",
            "1002|BETA, PLC|20-F|2016-04-15|edgar/data/1002/0001002002-16-000003.txt",
            # Zeta's report, which Beta files together with it.
            "1002|BETA, PLC|10-K|2016-05-20|edgar/data/1002/0001006006-16-000006.txt",
            "1006|ZETA INC|10-K|2016-05-20|edgar/data/1006/0001006006-16-000006.txt",
            "1006|ZETA INC|10-K/A|2016-06-10|edgar/data/1006/0001006006-16-000009.txt",
        ),
    ),
    3: (
        # The quarter is under way: the index reaches the day before the run.
        "August 9, 2016",
        ("1004|DELTA LTD|10-K|2016-07-20|edgar/data/1004/0001004004-16-000004.txt",),
    ),
}

# A data file with one figure of a statement, tagged under US accounting rules.
_INSTANCE: bytes = (
    b'<xbrl xmlns="http://www.xbrl.org/2003/instance">'
    b'<us-gaap:Revenues xmlns:us-gaap="http://fasb.org/us-gaap/2016-01-31">1</us-gaap:Revenues>'
    b"</xbrl>"
)
# A data file that tags the cover page and nothing else.
_COVER: bytes = (
    b'<xbrl xmlns="http://www.xbrl.org/2003/instance">'
    b'<dei:AmendmentFlag xmlns:dei="http://xbrl.sec.gov/dei/2014-01-31">true</dei:AmendmentFlag>'
    b"</xbrl>"
)
_SCHEMA: bytes = b'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"/>'
_LINKBASE: bytes = b'<link:linkbase xmlns:link="http://www.xbrl.org/2003/linkbase"/>'
# Pages a company files, and the SEC's page that says which is which.
_REPORT_PAGE: bytes = b"<html><body>The amended report</body></html>"
_EXHIBIT_PAGE: bytes = b"<html><body>An exhibit</body></html>"
_PDF: bytes = b"%PDF-1.4 the same report, to print"
_DOCUMENTS_PAGE: bytes = b"<html><pre>&lt;TYPE&gt;10-K/A &lt;TYPE&gt;EX-99</pre></html>"

# The folder of each filing: the files the SEC lists in it, each with its
# content, or ``None`` for a file the download has no business asking for.
_FOLDERS: dict[tuple[int, str], dict[str, bytes | None]] = {
    (1001, "0001001001-16-000001"): {
        "alph-20151231.xml": _INSTANCE,
        "alph-20151231.xsd": _SCHEMA,
        "alph-20151231_cal.xml": _LINKBASE,
        "alph-20151231_def.xml": _LINKBASE,
        "alph-20151231_lab.xml": _LINKBASE,
        "alph-20151231_pre.xml": _LINKBASE,
        "FilingSummary.xml": None,
        "R1.htm": None,
        "0001001001-16-000001-xbrl.zip": None,
    },
    # No tagged data: the pages are kept, and nothing else of the folder.
    (1001, "0001001001-16-000002"): {
        "0001001001-16-000002-index-headers.html": _DOCUMENTS_PAGE,
        "0001001001-16-000002-index.html": None,
        "0001001001-16-000002.txt": None,
        "alph10ka.htm": _REPORT_PAGE,
        "alph10ka_ex99.htm": _EXHIBIT_PAGE,
        "annual-report.pdf": _PDF,
        "logo.jpg": None,
    },
    (1002, "0001002002-16-000003"): {
        "d123d20f_htm.xml": _INSTANCE,
        "beta-20151231.xsd": _SCHEMA,
        "d123d20f.htm": None,
    },
    (1002, "0001006006-16-000006"): {
        "zeta-20160331_htm.xml": _INSTANCE,
        "zeta-20160331.xsd": _SCHEMA,
        "zeta-20160331_lab.xml": _LINKBASE,
    },
    (1006, "0001006006-16-000006"): {
        "zeta-20160331_htm.xml": _INSTANCE,
        "zeta-20160331.xsd": _SCHEMA,
        "zeta-20160331_lab.xml": _LINKBASE,
    },
    # A data file with the cover page only: the tagged files and the pages.
    (1006, "0001006006-16-000009"): {
        "0001006006-16-000009-index-headers.html": _DOCUMENTS_PAGE,
        "0001006006-16-000009-index.html": None,
        "FilingSummary.xml": None,
        "R1.htm": None,
        "chart.gif": None,
        "zeta-20160331.xsd": _SCHEMA,
        "zeta10ka.htm": _REPORT_PAGE,
        "zeta10ka_ex31.htm": _EXHIBIT_PAGE,
        "zeta10ka_htm.xml": _COVER,
    },
    (1004, "0001004004-16-000004"): {"delt_htm.xml": _INSTANCE, "delt.xsd": _SCHEMA},
    (1005, "0001005005-16-000005"): {
        "eps-20151231_htm.xml": _INSTANCE,
        "eps-20151231.xsd": _SCHEMA,
        "eps-20151231_lab.xml": _LINKBASE,
    },
    (1007, "0001007007-16-000007"): {"eta-20150930.xml": _INSTANCE, "eta-20150930.xsd": _SCHEMA},
}

# Quarterly reports (ADR 0054), added to the made-up SEC only where a test asks
# for them: Alpha's report and its amendment, and Gamma's, whose number files
# no yearly report and so is never one of the companies found.
_QUARTERLY_ROWS: dict[int, tuple[str, ...]] = {
    2: (
        "1001|ALPHA CORP /DE/|10-Q|2016-05-10|edgar/data/1001/0001001001-16-000010.txt",
        "1003|GAMMA INC|10-Q|2016-05-11|edgar/data/1003/0001003003-16-000011.txt",
        "1003|GAMMA INC|NT 10-Q|2016-05-12|edgar/data/1003/0001003003-16-000012.txt",
    ),
    3: ("1001|ALPHA CORP /DE/|10-Q/A|2016-08-01|edgar/data/1001/0001001001-16-000013.txt",),
}
_QUARTERLY_FOLDERS: dict[tuple[int, str], dict[str, bytes | None]] = {
    (1001, "0001001001-16-000010"): {
        "alph-20160331_htm.xml": _INSTANCE,
        "alph-20160331.xsd": _SCHEMA,
        "alph-20160331_pre.xml": _LINKBASE,
    },
    (1003, "0001003003-16-000011"): {
        "gamm-20160331_htm.xml": _INSTANCE,
        "gamm-20160331.xsd": _SCHEMA,
    },
    # An amended quarterly report without tagged data: its pages are kept.
    (1001, "0001001001-16-000013"): {
        "0001001001-16-000013-index-headers.html": _DOCUMENTS_PAGE,
        "alph10qa.htm": _REPORT_PAGE,
    },
}

# The folders of the two filings without tagged statements.
_ALPHA_AMENDED: str = f"{_ARCHIVES}edgar/data/1001/000100100116000002/"
_ZETA_AMENDED: str = f"{_ARCHIVES}edgar/data/1006/000100600616000009/"

# Beta, whose report has tagged statements, and the folder of that report.
# Delta's is another such report, of a company the download is told nothing of.
_BETA: str = "0000001002"
_BETA_FOLDER: str = f"{_ARCHIVES}edgar/data/1002/000100200216000003/"
_DELTA_FOLDER: str = f"{_ARCHIVES}edgar/data/1004/000100400416000004/"

# The file of Epsilon's report that the server fails to give in the first run.
_EPSILON_FOLDER: str = f"{_ARCHIVES}edgar/data/1005/000100500516000005/"
_FAILING: str = f"{_EPSILON_FOLDER}eps-20151231_lab.xml"


def _of_beta(filing: Filing, isins: frozenset[str]) -> bool:
    """Keep the pages of Beta's reports alone, though their statements are tagged."""
    return filing.cik == _BETA


def _of_no_company(filing: Filing, isins: frozenset[str]) -> bool:
    """Keep the pages of no report with tagged statements."""
    return False


def _index_url(quarter: int) -> str:
    """Return the address of the index of one quarter of 2016."""
    return f"{_ARCHIVES}edgar/full-index/2016/QTR{quarter}/master.gz"


def _folder_url(cik: int, accession: str) -> str:
    """Return the address of a filing's folder."""
    return f"{_ARCHIVES}edgar/data/{cik}/{accession.replace('-', '')}/"


class _FakeSec:
    """Stands in for ``www.sec.gov``: serves the made-up world and records every request."""

    def __init__(self, quarterly: bool = False) -> None:
        """Serve the made-up world, with its quarterly reports when ``quarterly`` is true."""
        self.pages: dict[str, bytes] = {_TICKERS_URL: json.dumps(_TICKERS).encode()}
        folders = {**_FOLDERS, **(_QUARTERLY_FOLDERS if quarterly else {})}
        for quarter, (last, rows) in _QUARTERS.items():
            if quarterly:
                rows = (*rows, *_QUARTERLY_ROWS.get(quarter, ()))
            text = (_INDEX_HEADER.format(last=last) + "".join(f"{row}\n" for row in rows)).encode()
            # The first quarter arrives as the gzip file it is; the others as
            # text, as if only the journey had been compressed. Both are kept.
            self.pages[_index_url(quarter)] = gzip.compress(text) if quarter == 1 else text
        for (cik, accession), files in folders.items():
            folder = _folder_url(cik, accession)
            listing = {"directory": {"item": [{"name": name, "size": ""} for name in files]}}
            self.pages[folder + "index.json"] = json.dumps(listing).encode()
            for name, body in files.items():
                if body is not None:
                    self.pages[folder + name] = body
        # How many more times an address fails before it answers.
        self.failing: dict[str, int] = {}
        self.calls: list[tuple[str, str]] = []

    def fetch(self, url: str, user_agent: str) -> bytes:
        """Answer one request as the SEC's fetch does."""
        self.calls.append((url, user_agent))
        if self.failing.get(url, 0) > 0:
            self.failing[url] -= 1
            raise SourceError(f"cannot download {url}: the server is busy")
        if url not in self.pages:
            raise NotAtSourceError(f"cannot download {url}: HTTP Error 404: Not Found")
        return self.pages[url]

    @property
    def urls(self) -> list[str]:
        """The addresses asked for, in order."""
        return [url for url, _ in self.calls]


class _FakeOpenFigi:
    """Stands in for OpenFIGI: answers from the made-up world and records the questions."""

    def __init__(self) -> None:
        self.bodies: list[bytes] = []

    def ask(self, body: bytes) -> bytes:
        """Answer one request of questions."""
        self.bodies.append(body)
        jobs = json.loads(body)
        assert all(job["idType"] == "ID_ISIN" and job["exchCode"] == "US" for job in jobs)
        return json.dumps([_FIGI[job["idValue"]] for job in jobs]).encode()

    @property
    def asked(self) -> list[str]:
        """The securities asked about, in order."""
        return [job["idValue"] for body in self.bodies for job in json.loads(body)]


@pytest.fixture
def universe(database: Database) -> Database:
    """Return a database that holds the made-up universe."""
    with database.unit_of_work() as work:
        for name, isins in _UNIVERSE:
            company = work.companies.add(name=name, lei=None)
            for isin in isins:
                work.instruments.add(company_id=company.company_id, isin=isin)
    return database


@pytest.fixture
def sec() -> _FakeSec:
    """Return the made-up SEC, with one file of Epsilon's report failing at first."""
    fake = _FakeSec()
    # The first try and the two further ones of the first run all fail.
    fake.failing[_FAILING] = 3
    return fake


def _run(
    database: Database,
    tmp_path: Path,
    sec: _FakeSec,
    figi: _FakeOpenFigi,
    limit: int | None = None,
    today: date = _TODAY,
    keep_pages: Callable[[Filing, frozenset[str]], bool] = _of_no_company,
    only: Collection[str] | None = None,
    side_by_side: int = 8,
) -> SecDownload:
    """Run the download on the made-up world, without waiting."""
    return download_sec(
        database,
        tmp_path / "sources",
        tmp_path / "reports",
        lambda: _CONTACT,
        limit=limit,
        only=only,
        keep_pages=keep_pages,
        side_by_side=side_by_side,
        today=today,
        fetch=sec.fetch,
        ask=figi.ask,
        decisions=_DECISIONS,
        clock=lambda: 0.0,
        sleep=lambda seconds: None,
    )


def _tree(folder: Path) -> list[str]:
    """Return every file under a folder, as paths from it."""
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file())


_SECURITIES_REPORT: str = (
    "isin,company,us_tickers,sec_number,found_by,sec_name,"
    "first_yearly_filing,last_yearly_filing,yearly_filings,quarterly_filings,note\n"
    f"{_A},Alpha Corp,ALPH,0000001001,ticker,ALPHA CORP /DE/,2016-02-01,2016-05-02,2,0,\n"
    f'{_B},Beta Plc,BETA,0000001002,ticker,"BETA, PLC",2016-04-15,2016-05-20,2,0,\n'
    f"{_C},Gamma Inc,GAMM,,,,,,0,0,no yearly report is filed under the ticker's number\n"
    f"{_D},Delta Ltd,,0000001004,decision,DELTA LTD,2016-07-20,2016-07-20,1,0,"
    "OpenFIGI names no US ticker\n"
    f"{_E},Epsilon Co,EPS/B,0000001005,ticker,EPSILON CO,2016-03-10,2016-03-10,1,0,\n"
    f"{_F1},Zeta Inc,ZETA,0000001006,ticker,ZETA INC,2016-05-20,2016-06-10,2,0,\n"
    f"{_F2},Zeta Inc,ZETAP,0000001006,ticker,ZETA INC,2016-05-20,2016-06-10,2,0,\n"
    f"{_G},Eta Holdings,ETA,0000001007,decision,ETA HOLDINGS OLD,2016-01-15,2016-01-15,1,0,"
    "no yearly report is filed under the ticker's number\n"
    f"{_H},Theta SA,THET,,,,,,0,0,the ticker is not in the SEC's list\n"
)

_FILINGS_HEADER: str = (
    "sec_number,sec_name,filing,form,filed_on,status,tagged_files,documents,detail\n"
)

# The rows of filings.csv after the first run, but for Epsilon's. A filing
# with tagged statements has no pages; the two without have theirs.
_FILINGS_BEFORE_EPSILON: str = (
    "0000001001,ALPHA | CORP,0001001001-16-000001,10-K,2016-02-01,saved,6,0,\n"
    "0000001001,ALPHA CORP /DE/,0001001001-16-000002,10-K/A,2016-05-02,no_tagged_data,0,3,\n"
    '0000001002,"BETA, PLC",0001002002-16-000003,20-F,2016-04-15,saved,2,0,\n'
    '0000001002,"BETA, PLC",0001006006-16-000006,10-K,2016-05-20,saved,3,0,\n'
    "0000001004,DELTA LTD,0001004004-16-000004,10-K,2016-07-20,saved,2,0,\n"
)
_FILINGS_AFTER_EPSILON: str = (
    "0000001006,ZETA INC,0001006006-16-000006,10-K,2016-05-20,saved,3,0,\n"
    "0000001006,ZETA INC,0001006006-16-000009,10-K/A,2016-06-10,no_tagged_statements,2,2,\n"
    "0000001007,ETA HOLDINGS OLD,0001007007-16-000007,10-K,2016-01-15,saved,2,0,\n"
)

# Everything under `sources` after the first run. Epsilon's zip is missing.
_SAVED_AFTER_THE_FIRST_RUN: list[str] = sorted(
    [
        *(f"openfigi/tickers/US/{isin}.json.gz" for isin in _FIGI),
        "sec/lists/company_tickers.json.gz",
        "sec/lists/full-index/2016-QTR1.gz",
        "sec/lists/full-index/2016-QTR2.gz",
        "sec/lists/full-index/2016-QTR3.gz",
        "sec/filings/0000001001/0001001001-16-000001.zip",
        "sec/filings/0000001001/0001001001-16-000002.zip",
        "sec/filings/0000001002/0001002002-16-000003.zip",
        "sec/filings/0000001002/0001006006-16-000006.zip",
        "sec/filings/0000001004/0001004004-16-000004.zip",
        "sec/filings/0000001006/0001006006-16-000006.zip",
        "sec/filings/0000001006/0001006006-16-000009.zip",
        "sec/filings/0000001007/0001007007-16-000007.zip",
    ]
)


def test_the_first_run_finds_the_companies_and_saves_their_yearly_reports(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The whole download, with every count it reports."""
    figi = _FakeOpenFigi()

    outcome = _run(universe, tmp_path, sec, figi)

    assert (outcome.securities, outcome.companies) == (9, 8)
    assert (outcome.indexes, outcome.indexes_fetched) == (3, 3)
    assert outcome.asked_of_openfigi == 9
    assert (outcome.securities_found, outcome.securities_found_by_decision) == (7, 2)
    assert (outcome.companies_found, outcome.numbers) == (6, 6)
    assert (len(outcome.outcomes), outcome.chosen, outcome.downloaded) == (9, 9, 8)
    assert outcome.count(FilingStatus.SAVED) == 6
    assert outcome.count(FilingStatus.NO_TAGGED_STATEMENTS) == 1
    assert outcome.count(FilingStatus.NO_TAGGED_DATA) == 1
    # Three pages of Alpha's amended report and two of Zeta's.
    assert outcome.documents == 5
    assert outcome.count(FilingStatus.FAILED) == 1
    assert outcome.count(FilingStatus.NO_DATA_FILE) == 0
    assert outcome.count(FilingStatus.NOT_DOWNLOADED) == 0
    assert not outcome.stopped_early


def test_the_files_are_kept_under_the_secs_own_numbers(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0045: who served it, then the source's names; one zip per filing."""
    _run(universe, tmp_path, sec, _FakeOpenFigi())

    assert _tree(tmp_path / "sources") == _SAVED_AFTER_THE_FIRST_RUN
    # Nothing half written is left behind, also not of the filing that failed.
    assert not list(tmp_path.rglob("*.part"))


def test_a_zip_holds_the_tagged_files_and_nothing_else_of_the_folder(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The summary, the rendered page and the SEC's own zip are not asked for."""
    _run(universe, tmp_path, sec, _FakeOpenFigi())
    filings = tmp_path / "sources" / "sec" / "filings"

    with zipfile.ZipFile(filings / "0000001001" / "0001001001-16-000001.zip") as archive:
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "alph-20151231.xml",
            "alph-20151231.xsd",
            "alph-20151231_cal.xml",
            "alph-20151231_def.xml",
            "alph-20151231_lab.xml",
            "alph-20151231_pre.xml",
        ]
        assert archive.read("alph-20151231.xml") == _INSTANCE
        manifest = json.loads(archive.read("manifest.json"))
    assert manifest["filer"] == "0000001001"
    assert manifest["form"] == "10-K"
    assert manifest["filed_on"] == "2016-02-01"
    assert manifest["fetched_on"] == "2016-08-10"

    # Beta's report is tagged inside its page. The statements are in the
    # data file, so the page is not asked for (ADR 0046).
    asked = set(sec.urls)
    assert not any(
        url.endswith(("FilingSummary.xml", "R1.htm", "-xbrl.zip", "d123d20f.htm")) for url in asked
    )


def test_a_filing_without_tagged_data_is_saved_with_its_pages(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0046: the statements are in the pages, which an agent will read."""
    _run(universe, tmp_path, sec, _FakeOpenFigi())
    path = tmp_path / "sources" / "sec" / "filings" / "0000001001" / "0001001001-16-000002.zip"

    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "0001001001-16-000002-index-headers.html",
            "alph10ka.htm",
            "alph10ka_ex99.htm",
            "annual-report.pdf",
        ]
        assert archive.read("alph10ka.htm") == _REPORT_PAGE
        assert archive.read("annual-report.pdf") == _PDF
        manifest = json.loads(archive.read("manifest.json"))
    assert [each["kind"] for each in manifest["files"]] == [
        "listing",
        "header",
        "document",
        "document",
        "document",
    ]
    # The image, the SEC's index page and its copy of the whole filing are
    # not asked for.
    asked = {url for url in sec.urls if url.startswith(_ALPHA_AMENDED)}
    assert asked == {
        f"{_ALPHA_AMENDED}{name}"
        for name in (
            "index.json",
            "0001001001-16-000002-index-headers.html",
            "alph10ka.htm",
            "alph10ka_ex99.htm",
            "annual-report.pdf",
        )
    }


def test_a_filing_with_a_cover_page_only_is_saved_with_its_tagged_files_and_its_pages(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0046: a data file that tags no statement does not make the pages needless."""
    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())
    path = tmp_path / "sources" / "sec" / "filings" / "0000001006" / "0001006006-16-000009.zip"

    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "zeta10ka_htm.xml",
            "zeta-20160331.xsd",
            "0001006006-16-000009-index-headers.html",
            "zeta10ka.htm",
            "zeta10ka_ex31.htm",
        ]
        assert archive.read("zeta10ka_htm.xml") == _COVER
    (amended,) = [each for each in outcome.outcomes if each.filing.accession.endswith("000009")]
    assert amended.status is FilingStatus.NO_TAGGED_STATEMENTS
    assert (amended.tagged_files, amended.documents) == (2, 2)
    # The SEC's rendered view, its summary and the image are not asked for.
    asked = {url.removeprefix(_ZETA_AMENDED) for url in sec.urls if url.startswith(_ZETA_AMENDED)}
    assert asked.isdisjoint({"R1.htm", "FilingSummary.xml", "chart.gif"})
    assert "0001006006-16-000009-index.html" not in asked


def _list_in_folder(sec: _FakeSec, folder: str, files: dict[str, bytes | None]) -> None:
    """List more files in a folder of the made-up SEC, and serve those that have a content."""
    listing = json.loads(sec.pages[folder + "index.json"])
    listed = {item["name"] for item in listing["directory"]["item"]}
    listing["directory"]["item"] += [
        {"name": name, "size": ""} for name in files if name not in listed
    ]
    sec.pages[folder + "index.json"] = json.dumps(listing).encode()
    for name, body in files.items():
        if body is not None:
            sec.pages[folder + name] = body


def test_a_report_the_download_is_told_gets_its_pages_though_its_statements_are_tagged(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0069: every page the company filed, in the report's own zip, for a person to read."""
    _list_in_folder(
        sec,
        _BETA_FOLDER,
        {
            "0001002002-16-000003-index-headers.html": _DOCUMENTS_PAGE,
            "0001002002-16-000003-index.html": None,
            "d123d20f.htm": _REPORT_PAGE,
            "d123d20f_ex13.htm": _EXHIBIT_PAGE,
            "R2.htm": None,
            "chart.jpg": None,
        },
    )
    # Delta's report has a page too, and Delta is not told: never asked for.
    _list_in_folder(sec, _DELTA_FOLDER, {"delt10k.htm": None})

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi(), keep_pages=_of_beta)

    path = tmp_path / "sources" / "sec" / "filings" / _BETA / "0001002002-16-000003.zip"
    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "d123d20f_htm.xml",
            "beta-20151231.xsd",
            "0001002002-16-000003-index-headers.html",
            "d123d20f.htm",
            "d123d20f_ex13.htm",
        ]
        assert archive.read("d123d20f.htm") == _REPORT_PAGE
        assert archive.read("d123d20f_htm.xml") == _INSTANCE
        manifest = json.loads(archive.read("manifest.json"))
    # The description says the statements are tagged: the pages no longer
    # say that they are not.
    assert (manifest["format"], manifest["tagged_statements"]) == (2, True)
    assert [each["kind"] for each in manifest["files"]] == [
        "listing",
        "instance",
        "schema",
        "header",
        "document",
        "document",
    ]
    (beta,) = [each for each in outcome.outcomes if each.filing.accession.endswith("000003")]
    assert beta.status is FilingStatus.SAVED
    assert (beta.tagged_files, beta.documents) == (2, 2)
    # Counted apart from the five pages of the filings without tagged statements.
    assert (outcome.documents, outcome.documents_beside_statements) == (5, 2)
    assert '"BETA, PLC",0001002002-16-000003,20-F,2016-04-15,saved,2,2,\n' in (
        outcome.reports.filings.read_text(encoding="utf-8")
    )
    # Neither the SEC's own pages of the folder nor an image is asked for.
    asked = {url.removeprefix(_BETA_FOLDER) for url in sec.urls if url.startswith(_BETA_FOLDER)}
    assert asked == {
        "index.json",
        "d123d20f_htm.xml",
        "beta-20151231.xsd",
        "0001002002-16-000003-index-headers.html",
        "d123d20f.htm",
        "d123d20f_ex13.htm",
    }
    (delta,) = [each for each in outcome.outcomes if each.filing.cik == "0000001004"]
    assert (delta.status, delta.documents) == (FilingStatus.SAVED, 0)
    assert f"{_DELTA_FOLDER}delt10k.htm" not in sec.urls


def test_a_filing_saved_under_the_new_layout_says_what_its_data_file_holds(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0069: for every company, told or not: tagged statements, a cover page, no data file."""
    _run(universe, tmp_path, sec, _FakeOpenFigi())
    filings = tmp_path / "sources" / "sec" / "filings"

    def said(filer: str, filing: str) -> tuple[object, object]:
        with zipfile.ZipFile(filings / filer / f"{filing}.zip") as archive:
            manifest = json.loads(archive.read("manifest.json"))
        return manifest["format"], manifest["tagged_statements"]

    assert said("0000001001", "0001001001-16-000001") == (2, True)
    assert said("0000001001", "0001001001-16-000002") == (2, False)
    assert said("0000001006", "0001006006-16-000009") == (2, False)


def test_a_page_of_a_told_company_that_cannot_be_fetched_fails_its_filing(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """Whole or absent: the tagged data is not kept without the pages it is kept with."""
    figi = _FakeOpenFigi()
    _list_in_folder(sec, _BETA_FOLDER, {"d123d20f.htm": _REPORT_PAGE})
    sec.failing[f"{_BETA_FOLDER}d123d20f.htm"] = 3
    path = tmp_path / "sources" / "sec" / "filings" / _BETA / "0001002002-16-000003.zip"

    first = _run(universe, tmp_path, sec, figi, keep_pages=_of_beta)

    (beta,) = [each for each in first.outcomes if each.filing.accession.endswith("000003")]
    assert beta.status is FilingStatus.FAILED
    assert not path.exists()

    second = _run(universe, tmp_path, sec, figi, keep_pages=_of_beta)

    (beta,) = [each for each in second.outcomes if each.filing.accession.endswith("000003")]
    assert (beta.status, beta.documents) == (FilingStatus.SAVED, 1)


# The pages of Beta's report in the tests of ADR 0088.
_BETA_PAGES: dict[str, bytes | None] = {
    "0001002002-16-000003-index-headers.html": _DOCUMENTS_PAGE,
    "0001002002-16-000003-index.html": None,
    "d123d20f.htm": _REPORT_PAGE,
    "d123d20f_ex13.htm": _EXHIBIT_PAGE,
    "chart.jpg": None,
}


def _beta_zip(tmp_path: Path) -> Path:
    """Return where Beta's own report is saved."""
    return tmp_path / "sources" / "sec" / "filings" / _BETA / "0001002002-16-000003.zip"


def test_a_report_saved_without_its_pages_gets_them_and_nothing_else_is_asked_for(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0088: the listing and the tagged files are in the zip already."""
    figi = _FakeOpenFigi()
    _list_in_folder(sec, _BETA_FOLDER, _BETA_PAGES)
    path = _beta_zip(tmp_path)
    _run(universe, tmp_path, sec, figi)
    before, calls = read_saved_report(path), len(sec.calls)

    # Four days later, so that the day of the tagged files can be told apart.
    told = _run(universe, tmp_path, sec, figi, today=date(2016, 8, 14), keep_pages=_of_beta)

    assert [url for url in sec.urls[calls:] if url.startswith(_BETA_FOLDER)] == [
        f"{_BETA_FOLDER}0001002002-16-000003-index-headers.html",
        f"{_BETA_FOLDER}d123d20f.htm",
        f"{_BETA_FOLDER}d123d20f_ex13.htm",
    ]
    # Beta's other report has no page in its folder: nothing to add.
    assert (told.pages_added, told.documents_beside_statements) == (1, 2)
    with zipfile.ZipFile(path) as archive:
        assert archive.read("d123d20f_htm.xml") == _INSTANCE
        assert archive.read("d123d20f_ex13.htm") == _EXHIBIT_PAGE
        manifest = json.loads(archive.read("manifest.json"))
    assert (manifest["fetched_on"], manifest["tagged_statements"]) == ("2016-08-10", True)
    # What the load reads of the report is what it read before.
    assert read_saved_report(path) == before

    # And a further run finds nothing to do.
    calls = len(sec.calls)
    again = _run(universe, tmp_path, sec, figi, keep_pages=_of_beta)

    assert (again.pages_added, again.documents_beside_statements) == (0, 2)
    assert not any(url.startswith(_BETA_FOLDER) for url in sec.urls[calls:])


def test_pages_added_later_give_the_zip_a_download_with_pages_would_have_saved(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0088: byte for byte, so nobody has to ask which way a zip was made."""
    _list_in_folder(sec, _BETA_FOLDER, _BETA_PAGES)
    at_once, later = tmp_path / "at_once", tmp_path / "later"

    _run(universe, at_once, sec, _FakeOpenFigi(), keep_pages=_of_beta)
    _run(universe, later, sec, _FakeOpenFigi())
    assert _beta_zip(later).read_bytes() != _beta_zip(at_once).read_bytes()
    _run(universe, later, sec, _FakeOpenFigi(), today=date(2016, 8, 14), keep_pages=_of_beta)

    assert _beta_zip(later).read_bytes() == _beta_zip(at_once).read_bytes()


def test_a_page_that_cannot_be_added_leaves_the_saved_zip_as_it_was(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0088: the tagged data is not lost for a page, and the next run tries again."""
    figi = _FakeOpenFigi()
    _list_in_folder(sec, _BETA_FOLDER, _BETA_PAGES)
    path = _beta_zip(tmp_path)
    _run(universe, tmp_path, sec, figi)
    before = path.read_bytes()
    failing = f"{_BETA_FOLDER}d123d20f_ex13.htm"
    sec.failing[failing] = 3

    first = _run(universe, tmp_path, sec, figi, keep_pages=_of_beta)

    assert path.read_bytes() == before
    assert first.pages_added == 0
    (beta,) = [each for each in first.outcomes if each.filing.accession.endswith("000003")]
    assert beta.status is FilingStatus.FAILED
    assert beta.detail == (
        f"saved, but its pages were not added: cannot download {failing}: the server is busy"
    )

    second = _run(universe, tmp_path, sec, figi, keep_pages=_of_beta)

    assert second.pages_added == 1
    (beta,) = [each for each in second.outcomes if each.filing.accession.endswith("000003")]
    assert (beta.status, beta.documents) == (FilingStatus.SAVED, 2)


def test_a_saved_file_that_was_changed_is_not_taken_into_a_new_zip(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """A changed file with a new checksum would pass for the one the SEC served."""
    figi = _FakeOpenFigi()
    _list_in_folder(sec, _BETA_FOLDER, _BETA_PAGES)
    path = _beta_zip(tmp_path)
    _run(universe, tmp_path, sec, figi)
    with zipfile.ZipFile(path) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    files["d123d20f_htm.xml"] = _COVER
    with zipfile.ZipFile(path, "w") as archive:
        for name, body in files.items():
            archive.writestr(name, body)
    before, calls = path.read_bytes(), len(sec.calls)

    outcome = _run(universe, tmp_path, sec, figi, keep_pages=_of_beta)

    (beta,) = [each for each in outcome.outcomes if each.filing.accession.endswith("000003")]
    assert beta.status is FilingStatus.FAILED
    assert "is not the file the download saved" in beta.detail
    assert path.read_bytes() == before
    assert not any(url.startswith(_BETA_FOLDER) for url in sec.urls[calls:])


def test_the_rule_of_us_companies_picks_the_reports_that_get_their_pages(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0088: Delta's 10-K gets its page; Beta's 20-F, of a US ISIN too, does not."""
    _list_in_folder(sec, _BETA_FOLDER, {"d123d20f.htm": None})
    _list_in_folder(sec, _DELTA_FOLDER, {"delt10k.htm": _REPORT_PAGE})
    figi = _FakeOpenFigi()
    _run(universe, tmp_path, sec, figi)

    outcome = _run(universe, tmp_path, sec, figi, keep_pages=report_of_a_us_company)

    assert outcome.pages_added == 1
    documents = {each.filing.accession: each.documents for each in outcome.outcomes}
    assert documents["0001004004-16-000004"] == 1
    assert documents["0001002002-16-000003"] == 0
    assert f"{_BETA_FOLDER}d123d20f.htm" not in sec.urls


def test_a_page_that_cannot_be_fetched_fails_its_filing_until_a_later_run(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """A filing is whole or absent, with its pages as with its tagged files."""
    figi = _FakeOpenFigi()
    sec.failing[f"{_ZETA_AMENDED}zeta10ka_ex31.htm"] = 3
    path = tmp_path / "sources" / "sec" / "filings" / "0000001006" / "0001006006-16-000009.zip"

    first = _run(universe, tmp_path, sec, figi)

    assert first.count(FilingStatus.FAILED) == 2
    assert not path.exists()

    second = _run(universe, tmp_path, sec, figi)

    assert second.count(FilingStatus.NO_TAGGED_STATEMENTS) == 1
    assert path.is_file()


def test_an_empty_page_fails_its_filing(universe: Database, tmp_path: Path, sec: _FakeSec) -> None:
    """Nothing is saved for a filing one of whose pages came back empty."""
    sec.pages[f"{_ALPHA_AMENDED}alph10ka.htm"] = b""

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    (amended,) = [each for each in outcome.outcomes if each.filing.accession.endswith("000002")]
    assert amended.status is FilingStatus.FAILED
    assert amended.detail == f"{_ALPHA_AMENDED}alph10ka.htm is not the page its name says it is"


def test_a_cover_page_that_was_cut_off_fails_its_filing(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """It must not be taken for a data file without statements."""
    sec.pages[f"{_ZETA_AMENDED}zeta10ka_htm.xml"] = _COVER[: len(_COVER) - 8]

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    (amended,) = [each for each in outcome.outcomes if each.filing.accession.endswith("000009")]
    assert amended.status is FilingStatus.FAILED
    assert amended.detail.startswith(
        f"{_ZETA_AMENDED}zeta10ka_htm.xml cannot be read as a data file"
    )


def test_the_lists_are_kept_as_served_or_gzipped(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """An index that arrives as a gzip file is kept byte for byte."""
    _run(universe, tmp_path, sec, _FakeOpenFigi())
    lists = tmp_path / "sources" / "sec" / "lists"

    assert (lists / "full-index" / "2016-QTR1.gz").read_bytes() == sec.pages[_index_url(1)]
    assert (
        gzip.decompress((lists / "full-index" / "2016-QTR2.gz").read_bytes())
        == sec.pages[_index_url(2)]
    )
    assert json.loads(gzip.decompress((lists / "company_tickers.json.gz").read_bytes())) == _TICKERS


def test_the_two_reports_say_how_each_security_was_found_and_what_is_saved(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """Both files, byte for byte."""
    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    assert outcome.reports.securities == tmp_path / "reports" / "sec" / "securities.csv"
    assert outcome.reports.filings == tmp_path / "reports" / "sec" / "filings.csv"
    assert outcome.reports.securities.read_text(encoding="utf-8") == _SECURITIES_REPORT
    assert outcome.reports.filings.read_text(encoding="utf-8") == (
        _FILINGS_HEADER
        + _FILINGS_BEFORE_EPSILON
        + "0000001005,EPSILON CO,0001005005-16-000005,40-F,2016-03-10,failed,0,0,"
        + f"cannot download {_FAILING}: the server is busy\n"
        + _FILINGS_AFTER_EPSILON
    )


def test_a_found_companys_quarterly_reports_are_saved_and_listed_with_its_yearly_ones(
    universe: Database, tmp_path: Path
) -> None:
    """ADR 0054: 10-Q and 10-Q/A, saved as a yearly report is; never NT 10-Q."""
    sec = _FakeSec(quarterly=True)

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    # Alpha's two quarterly reports join the nine reports of the companies
    # found. Gamma files a quarterly report but no yearly one: still not found.
    assert (len(outcome.outcomes), outcome.yearly, outcome.quarterly) == (11, 9, 2)
    assert (outcome.companies_found, outcome.numbers) == (6, 6)
    assert not any(each.filing.cik == "0000001003" for each in outcome.outcomes)
    assert not any("/edgar/data/1003/" in url for url in sec.urls)

    filings = tmp_path / "sources" / "sec" / "filings" / "0000001001"
    with zipfile.ZipFile(filings / "0001001001-16-000010.zip") as archive:
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "alph-20160331_htm.xml",
            "alph-20160331.xsd",
            "alph-20160331_pre.xml",
        ]
        manifest = json.loads(archive.read("manifest.json"))
    assert (manifest["form"], manifest["filed_on"]) == ("10-Q", "2016-05-10")
    # ADR 0046 holds for a quarterly report too: no tagged data, so its pages.
    with zipfile.ZipFile(filings / "0001001001-16-000013.zip") as archive:
        assert archive.namelist() == [
            "manifest.json",
            "index.json",
            "0001001001-16-000013-index-headers.html",
            "alph10qa.htm",
        ]

    rows = outcome.reports.filings.read_text(encoding="utf-8").splitlines()
    assert [row for row in rows if ",10-Q" in row] == [
        "0000001001,ALPHA CORP /DE/,0001001001-16-000010,10-Q,2016-05-10,saved,3,0,",
        "0000001001,ALPHA CORP /DE/,0001001001-16-000013,10-Q/A,2016-08-01,no_tagged_data,0,1,",
    ]
    securities = outcome.reports.securities.read_text(encoding="utf-8").splitlines()
    # The days and the count of yearly reports are as before; the quarterly
    # ones are counted apart.
    assert f"{_A},Alpha Corp,ALPH,0000001001,ticker,ALPHA CORP /DE/,2016-02-01,2016-05-02,2,2," in (
        securities
    )


def test_the_contact_string_goes_to_the_sec_and_nowhere_else(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """OpenFIGI is sent ISINs and the market. No file and no report carries the string."""
    figi = _FakeOpenFigi()

    _run(universe, tmp_path, sec, figi)

    assert sec.calls
    assert all(url.startswith("https://www.sec.gov/") for url in sec.urls)
    assert {user_agent for _, user_agent in sec.calls} == {_CONTACT}
    assert figi.asked == sorted(_FIGI)
    assert all(_CONTACT.encode() not in body for body in figi.bodies)
    for path in tmp_path.rglob("*"):
        if path.is_file() and path.suffix != ".db":
            assert _CONTACT.encode() not in path.read_bytes()


def test_a_second_run_fetches_only_what_is_missing(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The unfinished quarter, the list of tickers, and the filing that failed."""
    figi = _FakeOpenFigi()
    _run(universe, tmp_path, sec, figi)
    first_calls, first_questions = len(sec.calls), len(figi.bodies)

    outcome = _run(universe, tmp_path, sec, figi)

    assert sec.urls[first_calls:] == [
        _index_url(3),
        _TICKERS_URL,
        f"{_EPSILON_FOLDER}index.json",
        f"{_EPSILON_FOLDER}eps-20151231_htm.xml",
        f"{_EPSILON_FOLDER}eps-20151231.xsd",
        _FAILING,
    ]
    assert len(figi.bodies) == first_questions
    assert (outcome.indexes_fetched, outcome.asked_of_openfigi, outcome.downloaded) == (1, 0, 1)
    assert outcome.count(FilingStatus.SAVED) == 7
    assert outcome.count(FilingStatus.NO_TAGGED_STATEMENTS) == 1
    assert outcome.count(FilingStatus.FAILED) == 0
    assert outcome.reports.securities.read_text(encoding="utf-8") == _SECURITIES_REPORT
    assert outcome.reports.filings.read_text(encoding="utf-8") == (
        _FILINGS_HEADER
        + _FILINGS_BEFORE_EPSILON
        + "0000001005,EPSILON CO,0001005005-16-000005,40-F,2016-03-10,saved,3,0,\n"
        + _FILINGS_AFTER_EPSILON
    )
    assert _tree(tmp_path / "sources") == sorted(
        [*_SAVED_AFTER_THE_FIRST_RUN, "sec/filings/0000001005/0001005005-16-000005.zip"]
    )


def test_a_third_run_changes_no_saved_filing(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """A filing that is saved is never fetched or written again."""
    figi = _FakeOpenFigi()
    _run(universe, tmp_path, sec, figi)
    _run(universe, tmp_path, sec, figi)
    filings = tmp_path / "sources" / "sec" / "filings"
    before = {path: path.read_bytes() for path in filings.rglob("*.zip")}
    calls = len(sec.calls)

    outcome = _run(universe, tmp_path, sec, figi)

    assert sec.urls[calls:] == [_index_url(3), _TICKERS_URL]
    assert outcome.downloaded == 0
    assert {path: path.read_bytes() for path in filings.rglob("*.zip")} == before


def test_the_download_writes_nothing_to_the_database(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0041: a download saves files and never the database."""
    with universe.unit_of_work() as work:
        before = (work.companies.all(), work.instruments.all(), work.funds.all())
    content = universe.path.read_bytes()

    _run(universe, tmp_path, sec, _FakeOpenFigi())

    with universe.unit_of_work() as work:
        assert (work.companies.all(), work.instruments.all(), work.funds.all()) == before
    assert universe.path.read_bytes() == content


def test_a_trial_run_takes_the_same_few_companies_every_time(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """--limit: companies spread evenly over those found, by the SEC's numbers."""
    figi = _FakeOpenFigi()

    outcome = _run(universe, tmp_path, sec, figi, limit=2)

    # Of the six numbers in order, the first and the fourth: 1001 and 1005.
    assert (outcome.chosen, outcome.downloaded) == (3, 2)
    assert outcome.count(FilingStatus.NOT_DOWNLOADED) == 6
    assert outcome.count(FilingStatus.FAILED) == 1
    assert [
        path.parent.name for path in (tmp_path / "sources" / "sec" / "filings").rglob("*.zip")
    ] == [
        "0000001001",
        "0000001001",
    ]
    # The lists are brought up to date in full all the same.
    assert (outcome.indexes_fetched, outcome.asked_of_openfigi) == (3, 9)
    assert len(outcome.outcomes) == 9

    again = _run(universe, tmp_path, sec, figi, limit=2)
    assert (again.chosen, again.downloaded) == (3, 1)


def test_a_run_for_named_companies_downloads_theirs_alone(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0069: the author wants nothing of the other companies fetched while the trial runs."""
    figi = _FakeOpenFigi()

    outcome = _run(universe, tmp_path, sec, figi, only={_BETA})

    # Beta's own report, and Zeta's, which Beta files together with Zeta.
    assert _tree(tmp_path / "sources" / "sec" / "filings") == [
        f"{_BETA}/0001002002-16-000003.zip",
        f"{_BETA}/0001006006-16-000006.zip",
    ]
    assert (outcome.chosen, outcome.downloaded) == (2, 2)
    # The lists are brought up to date in full, and every report is listed
    # with what is on disk for it.
    assert (outcome.indexes_fetched, outcome.asked_of_openfigi) == (3, 9)
    assert len(outcome.outcomes) == 9
    assert outcome.count(FilingStatus.SAVED) == 2
    assert outcome.count(FilingStatus.NOT_DOWNLOADED) == 7
    assert outcome.count(FilingStatus.FAILED) == 0
    # No folder of another company was asked for.
    folders = {url.rsplit("/", 2)[0] for url in sec.urls if "/edgar/data/" in url}
    assert folders == {f"{_ARCHIVES}edgar/data/1002"}

    # A run without the names fetches what was left.
    later = _run(universe, tmp_path, sec, figi)

    assert later.count(FilingStatus.NOT_DOWNLOADED) == 0
    assert later.downloaded == 6


def test_a_number_named_that_no_company_files_under_downloads_nothing(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """Naming adds no company: only numbers the universe's companies were found under count."""
    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi(), only={"0000009999"})

    assert (outcome.chosen, outcome.downloaded) == (0, 0)
    assert not (tmp_path / "sources" / "sec" / "filings").exists()


def test_a_limit_as_large_as_the_universe_takes_everything(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """A limit never adds a company."""
    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi(), limit=50)

    assert outcome.chosen == 9


def test_progress_is_reported_for_the_lists_and_then_for_the_filings(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """Two phases: the size of the second is known only after the first."""
    lists: list[tuple[int, int]] = []
    filings: list[tuple[int, int]] = []

    download_sec(
        universe,
        tmp_path / "sources",
        tmp_path / "reports",
        lambda: _CONTACT,
        today=_TODAY,
        fetch=sec.fetch,
        ask=_FakeOpenFigi().ask,
        decisions=_DECISIONS,
        clock=lambda: 0.0,
        sleep=lambda seconds: None,
        lists_progress=lambda done, total: lists.append((done, total)),
        filings_progress=lambda done, total: filings.append((done, total)),
    )

    # Three indexes, the list of tickers, and one request for nine securities.
    assert lists == [(step, 5) for step in range(1, 6)]
    assert filings == [(step, 9) for step in range(1, 10)]


def test_a_file_that_is_not_what_its_name_says_fails_its_filing(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """A page of text under a data file's name is never saved as a filing."""
    folder = _folder_url(1004, "0001004004-16-000004")
    sec.pages[folder + "delt_htm.xml"] = (
        b"<html><body>Request rate threshold exceeded</body></html>"
    )

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    (delta,) = [each for each in outcome.outcomes if each.filing.cik == "0000001004"]
    assert delta.status is FilingStatus.FAILED
    assert delta.detail == f"{folder}delt_htm.xml is not the instance file its name says it is"
    assert not (tmp_path / "sources" / "sec" / "filings" / "0000001004").exists()


def test_a_folder_with_a_schema_and_no_data_file_is_saved_and_told_apart(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """Tagged files without the one that holds the figures: saved, and counted on its own."""
    folder = _folder_url(1004, "0001004004-16-000004")
    listing = {"directory": {"item": [{"name": "delt.xsd", "size": ""}]}}
    sec.pages[folder + "index.json"] = json.dumps(listing).encode()

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    (delta,) = [each for each in outcome.outcomes if each.filing.cik == "0000001004"]
    assert (delta.status, delta.tagged_files, delta.documents) == (FilingStatus.NO_DATA_FILE, 1, 0)
    assert outcome.count(FilingStatus.NO_DATA_FILE) == 1


def test_a_filing_whose_folder_cannot_be_listed_fails(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """Also when the SEC says the listing is not there."""
    del sec.pages[_folder_url(1007, "0001007007-16-000007") + "index.json"]

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    (eta,) = [each for each in outcome.outcomes if each.filing.cik == "0000001007"]
    assert eta.status is FilingStatus.FAILED
    assert "404" in eta.detail


def test_too_many_failures_in_a_row_stop_the_run(
    universe: Database, tmp_path: Path, sec: _FakeSec, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0045: a client the SEC has blocked must not keep asking."""
    monkeypatch.setattr(download_module, "FAILURES_IN_A_ROW_THAT_STOP_A_RUN", 2)
    for url in list(sec.pages):
        if url.endswith("/index.json"):
            sec.failing[url] = 99

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi(), side_by_side=1)

    assert outcome.stopped_early
    assert (outcome.downloaded, outcome.count(FilingStatus.FAILED)) == (0, 2)
    assert outcome.count(FilingStatus.NOT_DOWNLOADED) == 7
    # The reports are written all the same: they say how far the run came.
    assert outcome.reports.filings.is_file()
    asked_for_listings = [url for url in sec.urls if url.endswith("/index.json")]
    # Two filings, each tried three times, and not one more.
    assert len(asked_for_listings) == 6


def test_a_run_that_stops_side_by_side_starts_no_further_filing(
    universe: Database, tmp_path: Path, sec: _FakeSec, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0088: what was under way ends and is counted, and nothing new begins."""
    monkeypatch.setattr(download_module, "FAILURES_IN_A_ROW_THAT_STOP_A_RUN", 2)
    for url in list(sec.pages):
        if url.endswith("/index.json"):
            sec.failing[url] = 99

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi(), side_by_side=3)

    assert outcome.stopped_early
    failed = outcome.count(FilingStatus.FAILED)
    # Three were started. One more takes the place of each that ended before
    # the second failure: at most one of them.
    assert 3 <= failed <= 4
    assert outcome.count(FilingStatus.NOT_DOWNLOADED) == 9 - failed
    # Every filing that was started is counted: three tries each, no stray one.
    assert len([url for url in sec.urls if url.endswith("/index.json")]) == 3 * failed


def test_filings_are_downloaded_side_by_side(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0088: three are under way at once, and never more."""
    meeting = threading.Barrier(3, timeout=10)
    lock = threading.Lock()
    under_way: set[str] = set()
    most = 0
    met = 0

    def fetch(url: str, user_agent: str) -> bytes:
        nonlocal most, met
        if not url.endswith("/index.json"):
            return sec.fetch(url, user_agent)
        with lock:
            under_way.add(url)
            most = max(most, len(under_way))
            met += 1
            first_three = met <= 3
        # The first three wait for each other: one at a time, they would
        # wait in vain and the barrier would break.
        if first_three:
            meeting.wait()
        with lock:
            under_way.remove(url)
        return sec.fetch(url, user_agent)

    outcome = download_sec(
        universe,
        tmp_path / "sources",
        tmp_path / "reports",
        lambda: _CONTACT,
        side_by_side=3,
        today=_TODAY,
        fetch=fetch,
        ask=_FakeOpenFigi().ask,
        decisions=_DECISIONS,
        clock=lambda: 0.0,
        sleep=lambda seconds: None,
    )

    assert most == 3
    assert outcome.downloaded == 8


def test_side_by_side_saves_what_one_at_a_time_saves(universe: Database, tmp_path: Path) -> None:
    """ADR 0088: the same zips and the same two files, whichever filing ended first."""
    saved: list[dict[str, bytes]] = []
    for workers in (1, 8):
        folder = tmp_path / str(workers)
        served = _FakeSec(quarterly=True)
        _list_in_folder(served, _BETA_FOLDER, _BETA_PAGES)
        served.failing[_FAILING] = 3
        _run(universe, folder, served, _FakeOpenFigi(), keep_pages=_of_beta, side_by_side=workers)
        saved.append({name: (folder / name).read_bytes() for name in _tree(folder)})

    assert "reports/sec/filings.csv" in saved[0]
    assert saved[0] == saved[1]


def test_a_fault_of_the_code_ends_the_run(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """It is no failed filing, and must not be counted as one."""

    def broken(filing: Filing, isins: frozenset[str]) -> bool:
        raise RuntimeError("a fault")

    with pytest.raises(RuntimeError, match="a fault"):
        _run(universe, tmp_path, sec, _FakeOpenFigi(), keep_pages=broken)


def test_one_failure_among_successes_does_not_stop_the_run(
    universe: Database, tmp_path: Path, sec: _FakeSec, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only failures in a row count: a success starts the count again."""
    monkeypatch.setattr(download_module, "FAILURES_IN_A_ROW_THAT_STOP_A_RUN", 2)
    # A second filing fails, but not next to Epsilon's.
    sec.failing[_folder_url(1001, "0001001001-16-000001") + "index.json"] = 3

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi(), side_by_side=1)

    assert not outcome.stopped_early
    assert outcome.count(FilingStatus.FAILED) == 2


def test_a_list_that_cannot_be_fetched_stops_the_run_before_any_filing(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """Without the lists nothing can be decided."""
    sec.failing[_TICKERS_URL] = 3

    with pytest.raises(SourceError, match="company_tickers.json"):
        _run(universe, tmp_path, sec, _FakeOpenFigi())

    assert not any("/edgar/data/" in url for url in sec.urls)
    assert not (tmp_path / "reports").exists()


def test_a_list_that_fails_once_is_asked_for_again(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """A busy server is not the end of a run."""
    sec.failing[_TICKERS_URL] = 1

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    assert sec.urls.count(_TICKERS_URL) == 2
    assert outcome.companies_found == 6


def test_an_error_page_is_never_saved_as_an_index(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The file is read before it gets its name."""
    sec.pages[_index_url(2)] = b"<html><body>Request rate threshold exceeded</body></html>"

    with pytest.raises(SourceError, match="is not a quarterly index"):
        _run(universe, tmp_path, sec, _FakeOpenFigi())

    assert not (tmp_path / "sources" / "sec" / "lists" / "full-index" / "2016-QTR2.gz").exists()


def test_the_newest_quarter_may_not_be_served_yet(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """In the first days of a quarter the SEC has no index for it."""
    del sec.pages[_index_url(3)]

    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())

    # Delta's report is in that quarter, so its number has no filing yet.
    assert (outcome.indexes, outcome.indexes_fetched) == (3, 2)
    assert len(outcome.outcomes) == 8


def test_an_earlier_quarter_that_is_missing_is_an_error(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """Only the newest quarter may be absent."""
    del sec.pages[_index_url(1)]

    with pytest.raises(NotAtSourceError):
        _run(universe, tmp_path, sec, _FakeOpenFigi())


def test_an_index_saved_while_its_quarter_was_under_way_is_fetched_until_it_is_final(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The file says of itself how far it reaches."""
    figi = _FakeOpenFigi()
    _run(universe, tmp_path, sec, figi)
    # The quarter ends, and the SEC's index now states its last day.
    finished = _INDEX_HEADER.format(last="September 30, 2016") + "".join(
        f"{row}\n" for row in _QUARTERS[3][1]
    )
    sec.pages[_index_url(3)] = finished.encode()
    later = date(2016, 10, 3)
    sec.pages[f"{_ARCHIVES}edgar/full-index/2016/QTR4/master.gz"] = (
        _INDEX_HEADER.format(last="September 30, 2016").replace(
            "September 30, 2016", "October 2, 2016"
        )
    ).encode()

    first = _run(universe, tmp_path, sec, figi, today=later)
    calls = len(sec.calls)
    second = _run(universe, tmp_path, sec, figi, today=later)

    # The run after the quarter's end fetches the third index once more, and
    # the new fourth one. From then on the third is final.
    assert (first.indexes, first.indexes_fetched) == (4, 2)
    assert (second.indexes, second.indexes_fetched) == (4, 1)
    assert _index_url(3) not in sec.urls[calls:]


def test_a_security_that_joins_the_universe_is_asked_about_once(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """A saved answer is not asked for again; a new security is."""
    figi = _FakeOpenFigi()
    _run(universe, tmp_path, sec, figi)
    newcomer = _isin("US00000J000")
    _FIGI[newcomer] = {"warning": "No identifier found."}
    try:
        with universe.unit_of_work() as work:
            company = work.companies.add(name="Iota AG", lei=None)
            work.instruments.add(company_id=company.company_id, isin=newcomer)

        outcome = _run(universe, tmp_path, sec, figi)
    finally:
        del _FIGI[newcomer]

    assert outcome.asked_of_openfigi == 1
    assert figi.asked[-1:] == [newcomer]
    assert outcome.securities == 10


def test_an_answer_of_openfigi_that_reports_an_error_stops_the_run(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """A passing fault of the service is never saved as an answer."""

    def ask(body: bytes) -> bytes:
        return json.dumps([{"error": "Too many requests"} for _ in json.loads(body)]).encode()

    with pytest.raises(SourceError, match="OpenFIGI gave no usable answer"):
        download_sec(
            universe,
            tmp_path / "sources",
            tmp_path / "reports",
            lambda: _CONTACT,
            today=_TODAY,
            fetch=sec.fetch,
            ask=ask,
            decisions=_DECISIONS,
            clock=lambda: 0.0,
            sleep=lambda seconds: None,
        )

    assert not (tmp_path / "sources" / "openfigi").exists()


def test_an_empty_universe_is_refused_before_anything_is_asked(
    database: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The message says what to run first."""

    def never_asked() -> str:
        pytest.fail("the contact string was requested although there is nothing to download")

    with pytest.raises(SourceError, match="the universe is empty; run `pyvalue universe load`"):
        download_sec(
            database,
            tmp_path / "sources",
            tmp_path / "reports",
            never_asked,
            today=_TODAY,
            fetch=sec.fetch,
            ask=_FakeOpenFigi().ask,
            decisions=(),
        )

    assert sec.calls == []


def test_without_decisions_only_what_code_finds_is_downloaded(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The two companies a decision row found are then not found."""
    outcome = download_sec(
        universe,
        tmp_path / "sources",
        tmp_path / "reports",
        lambda: _CONTACT,
        today=_TODAY,
        fetch=sec.fetch,
        ask=_FakeOpenFigi().ask,
        decisions=(),
        clock=lambda: 0.0,
        sleep=lambda seconds: None,
    )

    assert (outcome.securities_found, outcome.securities_found_by_decision) == (5, 0)
    assert (outcome.companies_found, outcome.numbers) == (4, 4)


def test_the_load_finds_the_companies_and_their_saved_filings_without_a_request(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0055: from the saved lists alone, the companies the download found."""
    _run(universe, tmp_path, sec, _FakeOpenFigi())
    calls = len(sec.calls)

    saved = saved_at_sec(universe, tmp_path / "sources", today=_TODAY, decisions=_DECISIONS)

    assert len(sec.calls) == calls
    with universe.unit_of_work() as work:
        ids = {company.name: company.company_id for company in work.companies.all()}
    assert [(each.company_id, each.numbers) for each in saved.companies] == list(
        sorted(
            (
                (ids["Alpha Corp"], (("0000001001", FoundBy.TICKER),)),
                (ids["Beta Plc"], (("0000001002", FoundBy.TICKER),)),
                (ids["Delta Ltd"], (("0000001004", FoundBy.DECISION),)),
                (ids["Epsilon Co"], (("0000001005", FoundBy.TICKER),)),
                (ids["Zeta Inc"], (("0000001006", FoundBy.TICKER),)),
                (ids["Eta Holdings"], (("0000001007", FoundBy.DECISION),)),
            )
        )
    )
    # Each with its name and every one of its ISINs, also Zeta's second
    # security, which leads to the same number.
    named = {each.name: each.isins for each in saved.companies}
    assert named["Zeta Inc"] == frozenset({_F1, _F2})
    assert named["Delta Ltd"] == frozenset({_D})
    # Every saved filing once, oldest first. Epsilon's failed and is not
    # saved. The report Beta and Zeta file together knows both numbers.
    assert [(each.filing.accession, each.numbers) for each in saved.filings] == [
        ("0001007007-16-000007", ("0000001007",)),
        ("0001001001-16-000001", ("0000001001",)),
        ("0001002002-16-000003", ("0000001002",)),
        ("0001001001-16-000002", ("0000001001",)),
        ("0001006006-16-000006", ("0000001002", "0000001006")),
        ("0001006006-16-000009", ("0000001006",)),
        ("0001004004-16-000004", ("0000001004",)),
    ]
    assert all(each.path.is_file() for each in saved.filings)


def test_the_us_companies_of_the_universe_are_listed_without_a_request(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """ADR 0091: from the universe and the saved files, each company a 10-K is saved for.

    Gamma and Theta are not found at the SEC, and Epsilon files a 40-F. Beta
    files a 20-F, and a 10-K together with Zeta, which counts for both. Eta
    is named by the one number it has, a decision's.
    """
    _run(universe, tmp_path, sec, _FakeOpenFigi())
    calls = len(sec.calls)

    listed = us_companies(universe, tmp_path / "sources", today=_TODAY, decisions=_DECISIONS)

    assert len(sec.calls) == calls
    assert listed == (
        Company("Alpha Corp", "0000001001"),
        Company("Beta Plc", "0000001002"),
        Company("Delta Ltd", "0000001004"),
        Company("Zeta Inc", "0000001006"),
        Company("Eta Holdings", "0000001007"),
    )


def test_the_saved_lists_read_as_the_download_found_them(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The same filings and tickers; nothing fetched and nothing asked."""
    outcome = _run(universe, tmp_path, sec, _FakeOpenFigi())
    isins = sorted(_FIGI)

    lists = read_saved_lists(tmp_path / "sources", isins, _TODAY)

    assert (lists.indexes, lists.indexes_fetched, lists.asked_of_openfigi) == (3, 0, 0)
    assert {(each.cik, each.accession) for each in lists.filings} >= {
        (each.filing.cik, each.filing.accession) for each in outcome.outcomes
    }
    assert lists.tickers_of[_E] == frozenset({"EPS/B"})


def test_a_list_that_is_not_saved_stops_the_load_before_anything_is_read(
    universe: Database, tmp_path: Path, sec: _FakeSec
) -> None:
    """The message says to run the download first. The newest quarter may be missing."""
    _run(universe, tmp_path, sec, _FakeOpenFigi())
    sources = tmp_path / "sources"
    index_file(sources, Quarter(2016, 3)).unlink()
    read_saved_lists(sources, sorted(_FIGI), _TODAY)

    index_file(sources, Quarter(2016, 2)).unlink()
    with pytest.raises(SourceError, match="2016-QTR2.*pyvalue sources download"):
        read_saved_lists(sources, sorted(_FIGI), _TODAY)

    ticker_list_file(sources).unlink()
    with pytest.raises(SourceError, match="company_tickers"):
        saved_at_sec(universe, sources, today=date(2016, 6, 1), decisions=_DECISIONS)
