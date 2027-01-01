"""Fixtures shared by the whole pyvalue test suite.

No test touches the real database (``data/pyvalue.db``): every database a test
uses is built here, in pytest's temporary folder. And no test reaches the
network: a fixture that applies to every test makes any real request fail.

Author: Emre Tezel
"""

import hashlib
import shutil
import sqlite3
import urllib.request
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

import pytest

from pyvalue.csv_file import write_csv
from pyvalue.db import Database, migrate
from pyvalue.db.connection import connect
from pyvalue.poc.agent.conversation import Conversation, Reply, ToolResult, ToolSpec
from pyvalue.poc.companies import Company
from pyvalue.poc.filings import CompanyFilings, Report, as_read
from pyvalue.poc.mapping import PlainMapping, Reading, Term
from pyvalue.poc2.borrowing import speaks_of_borrowing, speaks_of_something_else
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import (
    AMOUNTS_FILE,
    DOUBTS_FILE,
    KINDS_FILE,
    LINES_FILE,
    OUTCOMES_FILE,
    OUTCOMES_HEADER,
    read_figure,
)
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import PrintedReport, SavedReport, Statement, StatementKind
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import Member, build_package
from pyvalue.sources.xbrl import SHARES, Fact, Instance, PrintedLine, Section, Sum
from pyvalue.statements.figures import Figure
from pyvalue.universe import FUNDS

# The checked-in sample data: tests/fixtures.
_FIXTURES: Path = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every real request fail, in every test.

    Every download of pyvalue goes through one opener built by urllib. A test
    of a download installs its own stand-in over this one; any other test
    that would reach the network fails here instead of quietly fetching.
    """

    def build_opener(*handlers: type[urllib.request.BaseHandler]) -> urllib.request.OpenerDirector:
        pytest.fail("a test tried to reach the network")

    monkeypatch.setattr(urllib.request, "build_opener", build_opener)


@pytest.fixture
def database_path(tmp_path: Path) -> Path:
    """Return a path for a temporary database that does not exist yet."""
    return tmp_path / "pyvalue.db"


@pytest.fixture
def migrated_path(database_path: Path) -> Path:
    """Return the path of a temporary database at the latest schema version."""
    migrate(database_path)
    return database_path


@pytest.fixture
def database(migrated_path: Path) -> Database:
    """Return a ``Database`` on a temporary file at the latest schema version.

    This is the door every component uses, so it is the door the tests of the
    components use too (ADR 0008).
    """
    return Database(migrated_path)


@pytest.fixture
def migrated_db(migrated_path: Path) -> Iterator[sqlite3.Connection]:
    """Yield a connection to a temporary database at the latest schema version.

    Only for the tests of ``pyvalue.db`` itself and of the schema. The
    connection is opened the way pyvalue opens every connection: foreign keys
    enforced, no implicit transactions.
    """
    connection = connect(migrated_path)
    try:
        yield connection
    finally:
        connection.close()


@pytest.fixture
def nport_samples() -> Path:
    """Return the folder of the sample holdings filing, ``tests/fixtures/nport``.

    The file is named by the fund's code and described in the folder's README.
    """
    return _FIXTURES / "nport"


@pytest.fixture
def xbrl_samples() -> Path:
    """Return the folder of the sample tagged report, ``tests/fixtures/xbrl``.

    Its files, and the case each of its figures stands for, are described in
    the folder's README.
    """
    return _FIXTURES / "xbrl"


@pytest.fixture
def pages_samples() -> Path:
    """Return the folder of the sample pages of a filing, ``tests/fixtures/pages``.

    The pages, and the cases each holds, are described in the folder's README.
    """
    return _FIXTURES / "pages"


# Builds a small PDF of one page: its lines of text -> the PDF's bytes.
type MakePdf = Callable[[Sequence[str]], bytes]


@pytest.fixture
def make_pdf() -> MakePdf:
    """Return a function that builds a one-page PDF out of lines of text.

    The PDF is written by hand, so that a test says in its own words what
    the page holds: a catalogue, one page, its text and a standard font,
    then the table of where each object starts, which a reader needs.
    """

    def make(lines: Sequence[str]) -> bytes:
        escaped = (
            line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines
        )
        text = "BT /F1 12 Tf 72 720 Td 14 TL " + " ".join(f"({line}) Tj T*" for line in escaped)
        content = (text + " ET").encode("latin-1")
        objects: tuple[bytes, ...] = (
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n%b\nendstream" % (len(content), content),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        )
        out = bytearray(b"%PDF-1.4\n")
        starts: list[int] = []
        for number, body in enumerate(objects, start=1):
            starts.append(len(out))
            out += b"%d 0 obj\n%b\nendobj\n" % (number, body)
        table = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
        out += b"".join(b"%010d 00000 n \n" % start for start in starts)
        out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
            len(objects) + 1,
            table,
        )
        return bytes(out)

    return make


# The filing number of the sample pages, and the names of its pages.
PAGES_FILING: str = "0001001001-26-000001"
PAGES_HEADER: str = f"{PAGES_FILING}-index-headers.html"
PAGES_REPORT: str = "alph-20251231.htm"
PAGES_ANNUAL_REPORT: str = "annual-report-2015.htm"
PAGES_CERTIFICATION: str = "ex31.htm"
PAGES_PDF: str = "alph10k.pdf"


@pytest.fixture
def saved_pages(tmp_path: Path, pages_samples: Path, make_pdf: MakePdf) -> Path:
    """Return the sample pages saved as the download saves a filing's zip.

    The zip holds the SEC's page of the filing's documents, the report as a
    web page tagged inside, an annual report of the old kind filed as
    exhibit 13, a certification, and the report a second time as a PDF. It
    holds no tagged file: the readers of pages need none.
    """
    members = [
        Member(PAGES_HEADER, Kind.HEADER, (pages_samples / PAGES_HEADER).read_bytes()),
        # In the order of their names, as the download keeps them.
        Member(PAGES_PDF, Kind.DOCUMENT, make_pdf(["Alpha Corp", "Net sales $ 1,000 $ 900"])),
        Member(PAGES_REPORT, Kind.DOCUMENT, (pages_samples / PAGES_REPORT).read_bytes()),
        Member(
            PAGES_ANNUAL_REPORT,
            Kind.DOCUMENT,
            (pages_samples / PAGES_ANNUAL_REPORT).read_bytes(),
        ),
        Member(PAGES_CERTIFICATION, Kind.DOCUMENT, b"<p>I, the chief executive, certify.</p>"),
    ]
    filing = Filing("0000001001", "ALPHA CORP", "10-K", date(2026, 2, 1), PAGES_FILING)
    path = tmp_path / "pages" / f"{PAGES_FILING}.zip"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        build_package(filing, date(2026, 12, 18), b"{}", members, with_statements=True)
    )
    return path


# The filing number of a yearly report saved without tagged statements.
PAGES_ONLY_FILING: str = "0001001001-25-000001"

# Saves a filing that carries no tagged statements, its pages alone, under a
# folder: (folder, form) -> the zip.
type SavePagesOnly = Callable[[Path, str], Path]


@pytest.fixture
def save_pages_only(pages_samples: Path) -> SavePagesOnly:
    """Return a function that saves a report without tagged statements, as the download does.

    A company's first yearly report after it went public is often such a
    one (ADR 0120). The zip holds the SEC's page of the filing's documents
    and the report as a web page without tags, filed on 2025-02-01.
    """

    def save(folder: Path, form: str = "10-K") -> Path:
        header = f"{PAGES_ONLY_FILING}-index-headers.html"
        members = [
            Member(header, Kind.HEADER, (pages_samples / PAGES_HEADER).read_bytes()),
            Member(
                PAGES_ANNUAL_REPORT,
                Kind.DOCUMENT,
                (pages_samples / PAGES_ANNUAL_REPORT).read_bytes(),
            ),
        ]
        filing = Filing("0000001001", "ALPHA CORP", form, date(2025, 2, 1), PAGES_ONLY_FILING)
        path = folder / f"{PAGES_ONLY_FILING}.zip"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            build_package(filing, date(2026, 12, 24), b"{}", members, with_statements=False)
        )
        return path

    return save


# Packs the sample tagged report into a saved zip: (folder, form, filed on,
# filing number, replacements in the data file) -> the zip.
type SaveSample = Callable[[Path, str, date, str, Mapping[bytes, bytes]], Path]

# The sample's files, by the kind the download gives each.
_SAMPLE_FILES: tuple[tuple[str, Kind], ...] = (
    ("alph-20251231_htm.xml", Kind.INSTANCE),
    ("alph-20251231.xsd", Kind.SCHEMA),
    ("alph-20251231_cal.xml", Kind.CALCULATION),
    ("alph-20251231_pre.xml", Kind.PRESENTATION),
)


@pytest.fixture
def save_sample(xbrl_samples: Path) -> SaveSample:
    """Return a function that saves the sample report as the download saves a filing.

    The report is Alpha Corp's, SEC number 0000001001. A test may change its
    data file by replacing bytes, to make a later report that restates it.
    """

    def save(
        folder: Path, form: str, filed_on: date, accession: str, change: Mapping[bytes, bytes]
    ) -> Path:
        members: list[Member] = []
        for name, kind in _SAMPLE_FILES:
            body = (xbrl_samples / name).read_bytes()
            if kind is Kind.INSTANCE:
                for old, new in change.items():
                    body = body.replace(old, new)
            members.append(Member(name, kind, body))
        filing = Filing("0000001001", "ALPHA CORP", form, filed_on, accession)
        path = folder / f"{accession}.zip"
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            build_package(filing, date(2026, 12, 7), b"{}", members, with_statements=True)
        )
        return path

    return save


# Builds a small yearly report by hand: (filing number, filed on, each year's
# amounts by tag in millions, each income-statement section's sums as
# total -> part -> weight) -> the report.
type MadeUpReport = Callable[
    [str, date, Mapping[int, Mapping[str, int]], Sequence[Mapping[str, Mapping[str, int]]]],
    SavedReport,
]

# What the made-up amounts are rounded to.
_MILLION: int = 1_000_000


@pytest.fixture
def made_up_report() -> MadeUpReport:
    """Return a function that builds a small yearly report by hand, with no file.

    The report is Alpha Corp's, SEC number 0000001001, in dollars rounded to
    millions. It has an income statement only, in one section for each set
    of sums, named "Income statement 1" and so on; every tag with an amount
    or in a sum is a line of each section. The sample report has one sum; a
    test of a report's own sums says the sums it needs here, in a few lines.
    """

    def build(
        filing: str,
        filed_on: date,
        columns: Mapping[int, Mapping[str, int]],
        sections: Sequence[Mapping[str, Mapping[str, int]]],
    ) -> SavedReport:
        facts = tuple(
            Fact(
                tag, date(year, 1, 1), date(year, 12, 31), "USD", amount * _MILLION, _MILLION, None
            )
            for year, amounts in columns.items()
            for tag, amount in amounts.items()
        )
        lines = frozenset(fact.tag for fact in facts) | frozenset(
            tag for sums in sections for total, parts in sums.items() for tag in (total, *parts)
        )
        statements = tuple(
            Statement(
                StatementKind.INCOME,
                Section(
                    role=f"http://www.alpha.example/role/Income{number}",
                    definition=f"Income statement {number}",
                    lines=lines,
                    tree=(),
                    sums=tuple(
                        Sum(total, part, weight)
                        for total, parts in sums.items()
                        for part, weight in parts.items()
                    ),
                ),
            )
            for number, sums in enumerate(sections, start=1)
        )
        return SavedReport(
            filer="0000001001",
            filing=filing,
            form="10-K",
            filed_on=filed_on,
            fetched_on=date(2026, 12, 7),
            address=f"https://www.sec.gov/Archives/edgar/data/1001/{filing}.xml",
            checksum=hashlib.sha256(filing.encode()).hexdigest(),
            instance=Instance(facts, {}, "0000001001", {}, 0, 0, ()),
            statements=statements,
        )

    return build


@pytest.fixture
def filings_dir(tmp_path: Path, nport_samples: Path) -> Path:
    """Return a temporary folder holding the sample filing as the load expects it.

    The sample is copied under the file name of the pinned filing it stands
    in for, so a load that reads this folder downloads nothing.
    """
    folder = tmp_path / "sec"
    folder.mkdir()
    for fund in FUNDS:
        shutil.copyfile(nport_samples / f"{fund.code}.xml", folder / fund.filing_file_name)
    return folder


# --- The proof of concept (ADR 0068): reports made up by hand, with no file -------------------
#
# The company is Alpha Corp, SEC number 0000001001, reporting in dollars
# rounded to millions. A test says what each report prints, column by column,
# in a few lines; the amounts are in millions.

POC_COMPANY: Company = Company("Alpha", "0000001001")

# The tags the made-up reports use.
_POC_REVENUE: str = "us-gaap:Revenues"
_POC_COST: str = "us-gaap:CostOfRevenue"
_POC_GROSS: str = "us-gaap:GrossProfit"
_POC_OPERATING: str = "us-gaap:OperatingIncomeLoss"
_POC_INTEREST: str = "us-gaap:InterestExpense"
_POC_NONOPERATING: str = "us-gaap:NonoperatingIncomeExpense"
_POC_PRETAX: str = "us-gaap:PretaxIncome"
_POC_TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
_POC_NET: str = "us-gaap:ProfitLoss"
_POC_CASH_FLOW: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_POC_DEPRECIATION: str = "us-gaap:Depreciation"
_POC_AMORTIZATION: str = "us-gaap:AmortizationOfIntangibleAssets"
_POC_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
_POC_WORKING_CAPITAL: str = "us-gaap:IncreaseDecreaseInOperatingCapital"
_POC_ASSETS: str = "us-gaap:Assets"
_POC_CURRENT_ASSETS: str = "us-gaap:AssetsCurrent"
_POC_CASH: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
_POC_BOTH_SIDES: str = "us-gaap:LiabilitiesAndStockholdersEquity"
_POC_SHORT_DEBT: str = "us-gaap:DebtCurrent"
_POC_COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
_POC_LONG_DEBT: str = "us-gaap:LongTermDebtNoncurrent"
_POC_EQUITY: str = "us-gaap:StockholdersEquity"
_POC_CURRENT_LIABILITIES: str = "us-gaap:LiabilitiesCurrent"

# The tags of a made-up report that stand on its cash-flow statement.
_ON_CASH_FLOW: frozenset[str] = frozenset(
    {_POC_CASH_FLOW, _POC_DEPRECIATION, _POC_AMORTIZATION, _POC_CAPEX, _POC_WORKING_CAPITAL}
)

# What a report prints: for each period, or day, the amount of each tag in millions.
type Columns = Mapping[tuple[date | None, date], Mapping[str, int]]

# What a report prints only by a breakdown: for each period, or day, and each
# tag, the amount of each part of the company in millions.
type PartColumns = Mapping[tuple[date | None, date], Mapping[str, Mapping[str, int]]]

# Builds one report: (form, filed on, what its statements print) and, by
# name, what only a note states and the label of each tag.
type PocReport = Callable[..., Report]


@pytest.fixture
def poc_mapping() -> PlainMapping:
    """Return a small plain mapping: each figure from one tag, two from several."""

    def one(tag: str) -> tuple[Reading, ...]:
        return (Reading((Term(tag, 1),)),)

    return {
        Figure.REVENUE: one(_POC_REVENUE),
        Figure.COST_OF_REVENUE: one(_POC_COST),
        Figure.GROSS_PROFIT: one(_POC_GROSS),
        Figure.OPERATING_INCOME: one(_POC_OPERATING),
        Figure.INTEREST_EXPENSE: one(_POC_INTEREST),
        Figure.NONOPERATING_INCOME: one(_POC_NONOPERATING),
        Figure.PRETAX_INCOME: one(_POC_PRETAX),
        Figure.INCOME_TAX: one(_POC_TAX),
        Figure.NET_INCOME: one(_POC_NET),
        Figure.OPERATING_CASH_FLOW: one(_POC_CASH_FLOW),
        # Depreciation and amortisation only together; then depreciation alone.
        Figure.DEPRECIATION_AMORTIZATION: (
            Reading((Term(_POC_DEPRECIATION, 1), Term(_POC_AMORTIZATION, 1)), 2),
            Reading((Term(_POC_DEPRECIATION, 1),)),
        ),
        Figure.CAPITAL_EXPENDITURE: one(_POC_CAPEX),
        Figure.WORKING_CAPITAL_ADDED: one(_POC_WORKING_CAPITAL),
        Figure.TOTAL_ASSETS: one(_POC_ASSETS),
        Figure.CURRENT_ASSETS: one(_POC_CURRENT_ASSETS),
        Figure.CASH: one(_POC_CASH),
        Figure.LIABILITIES_AND_EQUITY: one(_POC_BOTH_SIDES),
        Figure.CURRENT_LIABILITIES: one(_POC_CURRENT_LIABILITIES),
        # Either line of short-term debt, or both.
        Figure.SHORT_TERM_DEBT: (
            Reading((Term(_POC_SHORT_DEBT, 1), Term(_POC_COMMERCIAL_PAPER, 1)), 1),
        ),
        Figure.LONG_TERM_DEBT: one(_POC_LONG_DEBT),
        Figure.EQUITY: one(_POC_EQUITY),
    }


def _facts(columns: Columns) -> list[Fact]:
    """Turn what a report prints into its facts, in dollars rounded to millions."""
    return [
        Fact(tag, start, end, "USD", amount * _MILLION, _MILLION, None)
        for (start, end), amounts in columns.items()
        for tag, amount in amounts.items()
    ]


def _is_cash_flow(tag: str, on_cash_flow: Collection[str]) -> bool:
    """Say whether a made-up line of a period stands on the cash-flow statement.

    A change in an operating asset or liability, whatever its vocabulary,
    stands there, as in every report (ADR 0086).
    """
    change = tag.rpartition(":")[2].startswith("IncreaseDecrease")
    return tag in _ON_CASH_FLOW or tag in on_cash_flow or change


def _kind(fact: Fact, on_cash_flow: Collection[str]) -> StatementKind:
    """Say which statement a made-up line stands on."""
    if fact.start is None:
        return StatementKind.BALANCE_SHEET
    cash_flow = _is_cash_flow(fact.tag, on_cash_flow)
    return StatementKind.CASH_FLOW if cash_flow else StatementKind.INCOME


@pytest.fixture
def poc_report() -> PocReport:
    """Return a function that builds one report of Alpha Corp by hand.

    Every tag of ``columns`` is a line of a statement: a balance on the
    balance sheet, a cash-flow tag on the cash-flow statement, anything else
    on the income statement. What ``notes`` states is on no statement. A
    company's own tag stands on the cash-flow statement where ``on_cash_flow``
    names it. What ``parts`` states is a line of a statement that the report
    gives only by a breakdown: for each period and tag, the amount of each
    part of the company (ADR 0070). What ``sums`` states is the report's own
    sums: for each total, the lines its statement adds up to it, a line
    written with a minus before it taken away. A sum stands in the statement
    that shows its total. What ``under`` states is the outline of the
    cash-flow statement: for each heading, the lines printed under it. What
    ``counts`` states is the numbers of shares at the foot of the income
    statement, in whole shares and not in millions, so that a test can state
    one off in scale (ADR 0169).
    """

    def build(
        form: str,
        filed_on: date,
        columns: Columns,
        *,
        notes: Columns | None = None,
        labels: Mapping[str, str] | None = None,
        on_cash_flow: Collection[str] = (),
        parts: PartColumns | None = None,
        sums: Mapping[str, Sequence[str]] | None = None,
        under: Mapping[str, Sequence[str]] | None = None,
        counts: Columns | None = None,
    ) -> Report:
        shown = _facts(columns)
        counted = [
            Fact(tag, start, end, SHARES, shares, 1, None)
            for (start, end), by_tag in (counts or {}).items()
            for tag, shares in by_tag.items()
        ]
        split = [
            Fact(tag, start, end, "USD", amount * _MILLION, _MILLION, breakdown)
            for (start, end), by_tag in (parts or {}).items()
            for tag, by_part in by_tag.items()
            for breakdown, amount in by_part.items()
        ]
        tags: dict[StatementKind, dict[str, None]] = {}
        for fact in (*shown, *split):
            tags.setdefault(_kind(fact, on_cash_flow), {})[fact.tag] = None
        for fact in counted:
            tags.setdefault(StatementKind.INCOME, {})[fact.tag] = None
        statements = tuple(
            Statement(
                kind,
                Section(
                    role=f"http://www.alpha.example/role/{kind.value}",
                    definition=f"000000{number} - Statement - {kind.value.upper()}",
                    lines=frozenset(tags[kind]),
                    # The outline a test gives is the cash-flow statement's:
                    # each heading with the lines printed under it.
                    tree=tuple(
                        (heading, line)
                        for heading, lines in (under or {}).items()
                        for line in lines
                        if kind is StatementKind.CASH_FLOW and line in tags[kind]
                    ),
                    sums=tuple(
                        Sum(total, part.removeprefix("-"), -1 if part.startswith("-") else 1)
                        for total, added in (sums or {}).items()
                        if total in tags[kind]
                        for part in added
                    ),
                ),
            )
            for number, kind in enumerate(StatementKind, start=2)
            if kind in tags
        )
        filing = f"0001001001-{filed_on:%y}-{filed_on:%m%d}00"
        report = SavedReport(
            filer=POC_COMPANY.number,
            filing=filing,
            form=form,
            filed_on=filed_on,
            fetched_on=date(2026, 12, 7),
            address=f"https://www.sec.gov/Archives/edgar/data/1001/{filing}.xml",
            checksum=hashlib.sha256(filing.encode()).hexdigest(),
            instance=Instance(
                (*shown, *split, *counted, *_facts(notes or {})),
                {},
                POC_COMPANY.number,
                {},
                0,
                0,
                (),
            ),
            statements=statements,
        )
        printed = PrintedReport(
            report,
            outlines={
                each.section.role: tuple(PrintedLine(tag, 1, None) for tag in tags[each.kind])
                for each in statements
            },
            labels={tag: {"label": label} for tag, label in (labels or {}).items()},
        )
        return as_read(printed, POC_COMPANY.name)

    return build


@pytest.fixture
def poc_filings() -> Callable[[Sequence[Report]], CompanyFilings]:
    """Return a function that puts reports of Alpha Corp together, the oldest first."""

    def build(reports: Sequence[Report]) -> CompanyFilings:
        ordered = sorted(
            reports, key=lambda each: (each.printed.report.filed_on, each.printed.report.filing)
        )
        return CompanyFilings(POC_COMPANY, tuple(ordered), 0)

    return build


def _quarters(year: int) -> tuple[tuple[date, date], ...]:
    """Return a calendar year's three quarters to date and the year itself."""
    first = date(year, 1, 1)
    return (
        (first, date(year, 3, 31)),
        (first, date(year, 6, 30)),
        (first, date(year, 9, 30)),
        (first, date(year, 12, 31)),
    )


# Builds the four reports of one calendar year from the amounts each prints
# for the year to date: (year, tag -> the four amounts) and, by name, what
# the balance sheet of each report prints and what only a note states.
type PocYear = Callable[..., list[Report]]


@pytest.fixture
def poc_year(poc_report: PocReport) -> PocYear:
    """Return a function that builds a year's three quarterly reports and its yearly report.

    Each report prints its year to date, as a cash-flow statement does: the
    quarters have to be made by subtraction. A report is filed a month after
    its period ends. ``parts`` gives, for a tag and a part of the company,
    the four amounts of a line the reports state only by a breakdown, and
    ``sums`` the reports' own sums, as ``poc_report`` takes them.
    """

    def build(
        year: int,
        to_date: Mapping[str, Sequence[int]],
        *,
        balance: Mapping[str, Sequence[int]] | None = None,
        notes: Mapping[str, Sequence[int]] | None = None,
        parts: Mapping[tuple[str, str], Sequence[int]] | None = None,
        sums: Mapping[str, Sequence[str]] | None = None,
    ) -> list[Report]:
        reports: list[Report] = []
        for index, (first, last) in enumerate(_quarters(year)):
            columns: dict[tuple[date | None, date], dict[str, int]] = {
                (first, last): {tag: amounts[index] for tag, amounts in to_date.items()}
            }
            if balance:
                columns[(None, last)] = {tag: amounts[index] for tag, amounts in balance.items()}
            in_notes = {
                (first, last): {tag: amounts[index] for tag, amounts in (notes or {}).items()}
            }
            filed_on = date(year + (last.month == 12), last.month % 12 + 1, 1)
            form = "10-K" if index == 3 else "10-Q"
            split: dict[tuple[date | None, date], dict[str, dict[str, int]]] = {}
            for (tag, breakdown), amounts in (parts or {}).items():
                split.setdefault((first, last), {}).setdefault(tag, {})[breakdown] = amounts[index]
            reports.append(
                poc_report(form, filed_on, columns, notes=in_notes, parts=split, sums=sums)
            )
        return reports

    return build


# --- The second trial (ADR 0139): a company by what its balance sheets print --------------------

_POC2_CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
_POC2_PAYABLES: str = "us-gaap:AccountsPayableCurrent"

# What a balance sheet, or the notes, print on the four quarter ends of a
# year: year -> tag -> the four amounts in millions, None where a quarter's
# report does not print the line.
type Poc2Sheets = Mapping[int, Mapping[str, Sequence[int | None]]]

# What a balance sheet prints only by parts of the company on the four
# quarter ends of a year: year -> tag -> part -> the four amounts in
# millions, None where a quarter's report does not print the part.
type Poc2Parts = Mapping[int, Mapping[str, Mapping[str, Sequence[int | None]]]]

# Builds Alpha's quarterly and yearly reports of some years from what their
# balance sheets print, and by name what only a note states (``notes``), what
# a balance sheet prints only by parts (``parts``), the words printed for a
# tag (``labels``) and the balance sheet's own sums (``sums``).
type Poc2Company = Callable[..., CompanyFilings]


# What income statements print for the four quarters of a year by themselves:
# year -> tag -> the four amounts in millions, None where no report states the
# line for the quarter or for the year to date it ends.
type Poc2Flows = Mapping[int, Mapping[str, Sequence[int | None]]]

# Builds Alpha's quarterly and yearly reports of some years from what the
# company earned in each quarter, and by name what only a note states
# (``notes``), what a statement prints only by parts (``parts``), what is
# stated for the whole year alone (``yearly``: year -> tag -> amount), the
# words printed for a tag (``labels``), the statement's sums (``sums``), the
# company's own tags that stand on the cash-flow statement
# (``on_cash_flow``), and what its balance sheets print on the four quarter
# ends (``sheets``).
type Poc2Earner = Callable[..., CompanyFilings]


@pytest.fixture
def poc2_earner(poc_report: PocReport) -> Poc2Earner:
    """Return a function that builds Alpha's reports from what it earned in each quarter.

    A quarterly report states its quarter and the year to date, a yearly
    one the year alone, as companies do: no report states a fourth quarter.
    A line of the cash-flow statement is stated for the year to date alone
    (ADR 0157): no report states a quarter of it but the first.
    Every report prints a revenue of 100 a quarter, unless the year's lines
    name the revenue themselves: with no amounts, the statements of that
    year print no revenue line at all. A report has a balance sheet only
    where ``sheets`` gives its lines.
    """

    def stated(
        amounts: Mapping[str, Sequence[int | None]],
        quarters: Sequence[int],
        left_out: Collection[str] = (),
    ) -> dict[str, int]:
        """Add up some quarters of each line that every one of them has."""
        found: dict[str, int] = {}
        for tag, by_quarter in amounts.items():
            if tag in left_out:
                continue
            wanted = [by_quarter[place] for place in quarters]
            known = [amount for amount in wanted if amount is not None]
            if len(known) == len(wanted):
                found[tag] = sum(known)
        return found

    def build(
        earned: Poc2Flows,
        *,
        notes: Poc2Flows | None = None,
        parts: Poc2Parts | None = None,
        yearly: Mapping[int, Mapping[str, int]] | None = None,
        labels: Mapping[str, str] | None = None,
        sums: Mapping[str, Sequence[str]] | None = None,
        on_cash_flow: Collection[str] = (),
        sheets: Poc2Sheets | None = None,
    ) -> CompanyFilings:
        reports: list[Report] = []
        for year, lines in earned.items():
            starts = [date(year, month, 1) for month in (1, 4, 7, 10)]
            to_date_only = {tag for tag in lines if _is_cash_flow(tag, on_cash_flow)}
            for index, (first, last) in enumerate(_quarters(year)):
                periods = {(first, last): range(index + 1)}
                if index in (1, 2):
                    periods[(starts[index], last)] = range(index, index + 1)
                whole = dict((yearly or {}).get(year, {})) if index == 3 else {}
                columns: dict[tuple[date | None, date], dict[str, int]] = {}
                in_notes: dict[tuple[date | None, date], dict[str, int]] = {}
                by_part: dict[tuple[date | None, date], dict[str, dict[str, int]]] = {}
                for period, quarters in periods.items():
                    own = _POC_REVENUE in lines
                    revenue = {} if own else {_POC_REVENUE: 100 * len(quarters)}
                    # A quarter by itself is a column of the income
                    # statement alone.
                    alone = () if period[0] == starts[0] else to_date_only
                    columns[period] = {**revenue, **stated(lines, quarters, alone)}
                    in_notes[period] = {
                        **stated((notes or {}).get(year, {}), quarters),
                        **whole,
                    }
                    by_part[period] = {
                        tag: stated(of_tag, quarters)
                        for tag, of_tag in (parts or {}).get(year, {}).items()
                        if not (alone and _is_cash_flow(tag, on_cash_flow))
                    }
                # The balance sheet of the report's last day.
                balance = {
                    tag: amount
                    for tag, amounts in (sheets or {}).get(year, {}).items()
                    if (amount := amounts[index]) is not None
                }
                if balance:
                    columns[(None, last)] = balance
                reports.append(
                    poc_report(
                        "10-K" if index == 3 else "10-Q",
                        date(year + (last.month == 12), last.month % 12 + 1, 1),
                        columns,
                        notes=in_notes,
                        parts=by_part,
                        labels=labels,
                        sums=sums,
                        on_cash_flow=on_cash_flow,
                    )
                )
        ordered = sorted(reports, key=lambda each: each.printed.report.filed_on)
        return CompanyFilings(POC_COMPANY, tuple(ordered), 0)

    return build


@pytest.fixture
def poc2_company(poc_report: PocReport) -> Poc2Company:
    """Return a function that builds Alpha's reports from what its balance sheets print.

    Four reports a calendar year, three quarterly and one yearly, each with
    the balance sheet of its last day and a year to date of revenue, so that
    the yearly report closes a fiscal year. A report is filed a month after
    its period ends.
    """

    def build(
        sheets: Poc2Sheets,
        *,
        notes: Poc2Sheets | None = None,
        parts: Poc2Parts | None = None,
        labels: Mapping[str, str] | None = None,
        sums: Mapping[str, Sequence[str]] | None = None,
    ) -> CompanyFilings:
        reports: list[Report] = []
        for year, balance in sheets.items():
            for index, (first, last) in enumerate(_quarters(year)):
                columns: dict[tuple[date | None, date], dict[str, int]] = {
                    (first, last): {_POC_REVENUE: 100 * (index + 1)},
                    (None, last): {
                        tag: amount
                        for tag, amounts in balance.items()
                        if (amount := amounts[index]) is not None
                    },
                }
                in_notes = {
                    (None, last): {
                        tag: amount
                        for tag, amounts in (notes or {}).get(year, {}).items()
                        if (amount := amounts[index]) is not None
                    }
                }
                by_part = {
                    (None, last): {
                        tag: {
                            part: amount
                            for part, amounts in of_tag.items()
                            if (amount := amounts[index]) is not None
                        }
                        for tag, of_tag in (parts or {}).get(year, {}).items()
                    }
                }
                filed_on = date(year + (last.month == 12), last.month % 12 + 1, 1)
                reports.append(
                    poc_report(
                        "10-K" if index == 3 else "10-Q",
                        filed_on,
                        columns,
                        notes=in_notes,
                        parts=by_part,
                        labels=labels,
                        sums=sums,
                    )
                )
        ordered = sorted(
            reports, key=lambda each: (each.printed.report.filed_on, each.printed.report.filing)
        )
        return CompanyFilings(POC_COMPANY, tuple(ordered), 0)

    return build


@pytest.fixture
def poc2_alpha(poc2_company: Poc2Company) -> CompanyFilings:
    """Alpha over 2024 and 2025, with its current liabilities added up.

    Commercial paper of 30 in 2024 only, a current part of long-term debt of
    20 and then 25, payables of 50 and then 60, and long-term debt outside
    the current liabilities.
    """
    return poc2_company(
        {
            2024: {
                _POC_COMMERCIAL_PAPER: (30, 30, 30, 30),
                _POC2_CURRENT_PART: (20, 20, 20, 20),
                _POC2_PAYABLES: (50, 50, 50, 50),
                _POC_CURRENT_LIABILITIES: (100, 100, 100, 100),
                _POC_LONG_DEBT: (400, 400, 400, 400),
            },
            2025: {
                _POC2_CURRENT_PART: (25, 25, 25, 25),
                _POC2_PAYABLES: (60, 60, 60, 60),
                _POC_CURRENT_LIABILITIES: (85, 85, 85, 85),
                _POC_LONG_DEBT: (380, 380, 380, 380),
            },
        },
        sums={
            _POC_CURRENT_LIABILITIES: (
                _POC_COMMERCIAL_PAPER,
                _POC2_CURRENT_PART,
                _POC2_PAYABLES,
            )
        },
    )


# A maker with a bank arm (ADR 0140): the parts its debt due within a year is printed
# by, as its reports of 2024 spell them and as those of 2025 do.
_POC2_MAKER_2024: str = "us-gaap:StatementBusinessSegmentsAxis=alph:MakerMember"
_POC2_BANK_2024: str = "us-gaap:StatementBusinessSegmentsAxis=alph:BankMember"
_POC2_SEGMENTS: str = "srt:ConsolidationItemsAxis=us-gaap:OperatingSegmentsMember"
_POC2_MAKER_2025: str = f"{_POC2_SEGMENTS}|us-gaap:StatementBusinessSegmentsAxis=alph:MakerMember"
_POC2_BANK_2025: str = f"{_POC2_SEGMENTS}|us-gaap:StatementBusinessSegmentsAxis=alph:BankMember"
_POC2_OTHER_2025: str = (
    f"{_POC2_SEGMENTS}|us-gaap:StatementBusinessSegmentsAxis=us-gaap:AllOtherSegmentsMember"
)


@pytest.fixture
def poc2_by_parts(poc2_company: Poc2Company) -> CompanyFilings:
    """A maker with a bank arm, whose balance sheet prints its debt due within a year by parts only.

    The maker owes 100 and the bank 900 in 2024, then 110 and 950. The
    reports of 2025 spell the two parts otherwise, and print a third part of
    5 from the third quarter on. Ford prints its debt payable within one
    year so, and has spelled its parts five ways since 2015.
    """
    return poc2_company(
        {
            2024: {
                _POC2_PAYABLES: (50, 50, 50, 50),
                _POC_CURRENT_LIABILITIES: (1050, 1050, 1050, 1050),
            },
            2025: {
                _POC2_PAYABLES: (60, 60, 60, 60),
                _POC_CURRENT_LIABILITIES: (1120, 1120, 1125, 1125),
            },
        },
        parts={
            2024: {
                _POC_SHORT_DEBT: {
                    _POC2_MAKER_2024: (100, 100, 100, 100),
                    _POC2_BANK_2024: (900, 900, 900, 900),
                }
            },
            2025: {
                _POC_SHORT_DEBT: {
                    _POC2_MAKER_2025: (110, 110, 110, 110),
                    _POC2_BANK_2025: (950, 950, 950, 950),
                    _POC2_OTHER_2025: (None, None, 5, 5),
                }
            },
        },
        labels={_POC_SHORT_DEBT: "Debt payable within one year"},
        sums={_POC_CURRENT_LIABILITIES: (_POC_SHORT_DEBT, _POC2_PAYABLES)},
    )


@pytest.fixture
def poc2_second_figure() -> FigureSpec:
    """A figure made up for the tests, to put through the code a figure is handed to.

    Long-term debt, whose lines stand anywhere on a balance sheet. The
    trial asks for no such figure (ADR 0141); it is here so that the seam
    is tested by a figure whose words, place and listed lines are none of
    a figure the trial has.
    """
    sheet = Place(
        words="liabilities",
        opening_head="THE LINES OF THE BALANCE SHEETS.",
        shown="the lines of the balance sheets",
        lines=lambda lines: tuple(line for line in lines if line.on_sheet),
        holds=lambda line: line.on_sheet,
        is_total=lambda line: line.tag == "us-gaap:Liabilities",
    )
    return FigureSpec(
        figure=Figure.LONG_TERM_DEBT,
        name="long-term debt",
        version="1",
        meaning="Borrowed money the company has to repay after more than a year.",
        system="You work out the long-term debt of one company.",
        naming=Naming("borrowing", speaks_of_borrowing, speaks_of_something_else),
        place=sheet,
        # Only what a balance sheet prints: no line of a note.
        listed=lambda line: line.on_sheet,
        listed_words="every line a balance sheet prints",
        printed_apart="notes and bonds",
        tag_example="us-gaap:LongTermDebtNoncurrent",
    )


# --- A stand-in for a model (ADR 0068): no test makes a request --------------------------------

# What a scripted model says: (the opening words of the conversation, the
# turn from 1, what was sent in this turn) -> its reply.
# --- A company by the numbers of shares its reports state (ADR 0168) ---------------------------

_POC2_REVENUE: str = "us-gaap:Revenues"

# What the reports of a year state a share count to be, in whole shares:
# year -> tag -> the first, second and third quarter and the year, None
# where no report states the period.
type Poc2Counts = Mapping[int, Mapping[str, Sequence[int | None]]]

# Builds Alpha's quarterly and yearly reports of some years from the counts
# they state, and by name the words printed for a tag (``labels``), the
# ratio every report from a year on counts its shares at against the reports
# before it (``splits``: year -> ratio), and the reports that state their
# counts off in scale (``off``: (year, which of its four reports) -> what
# its counts are divided by).
type Poc2Counter = Callable[..., CompanyFilings]


@pytest.fixture
def poc2_counter(poc_report: PocReport) -> Poc2Counter:
    """Return a function that builds Alpha's reports from the share counts they state.

    As companies do: a quarterly report states its three months and, from
    the second quarter on, the year to date, each beside the same period of
    the year before; a yearly report states the year and the two before it.
    No report states a fourth quarter. A period of an earlier year is stated
    again as that year's reports stated it, times every split since. Every
    report prints a revenue of 100 for each period, so that it has a
    currency.
    """

    def build(
        years: Poc2Counts,
        *,
        labels: Mapping[str, str] | None = None,
        splits: Mapping[int, Fraction] | None = None,
        off: Mapping[tuple[int, int], int] | None = None,
    ) -> CompanyFilings:
        def since(earlier: int, year: int) -> Fraction:
            """What a count of an earlier year is multiplied by in a report of a later one."""
            ratio = Fraction(1)
            for split_in, by in (splits or {}).items():
                if earlier < split_in <= year:
                    ratio *= by
            return ratio

        def stated(of: int, which: int, in_year: int) -> dict[str, int]:
            """The counts of one period of a year, as a report of a later year states them."""
            found: dict[str, int] = {}
            for tag, counts in years.get(of, {}).items():
                count = counts[which]
                if count is not None:
                    found[tag] = round(count * since(of, in_year))
            return found

        reports: list[Report] = []
        for year in sorted(years):
            quarters = _quarters(year)
            for index in range(4):
                first, last = quarters[index]
                columns: dict[tuple[date | None, date], dict[str, int]] = {}
                if index == 3:
                    # The year, and the two before it.
                    for back in range(3):
                        period = (date(year - back, 1, 1), date(year - back, 12, 31))
                        columns[period] = stated(year - back, 3, year)
                else:
                    # The three months, beside those of the year before. The
                    # year to date states another count, seven shares more:
                    # an average of six months is not that of three.
                    begins = first if index == 0 else quarters[index - 1][1] + timedelta(days=1)
                    for back in range(2):
                        quarter = stated(year - back, index, year)
                        columns[
                            (begins.replace(year=year - back), last.replace(year=year - back))
                        ] = quarter
                        if index > 0:
                            columns[
                                (first.replace(year=year - back), last.replace(year=year - back))
                            ] = {tag: count + 7 for tag, count in quarter.items()}
                by = (off or {}).get((year, index), 1)
                counts = {
                    period: {tag: count // by for tag, count in by_tag.items()}
                    for period, by_tag in columns.items()
                    if by_tag
                }
                filed_on = date(year + (last.month == 12), last.month % 12 + 1, 1)
                reports.append(
                    poc_report(
                        "10-K" if index == 3 else "10-Q",
                        filed_on,
                        {period: {_POC2_REVENUE: 100} for period in counts},
                        labels=labels,
                        counts=counts,
                    )
                )
        ordered = sorted(reports, key=lambda each: each.printed.report.filed_on)
        return CompanyFilings(POC_COMPANY, tuple(ordered), 0)

    return build


type Play = Callable[[str, int, str | Sequence[ToolResult]], Reply]


class ScriptedModel:
    """A model that says what a test wrote for it, and keeps what it was sent.

    Attributes:
        opened: The system prompt and the tools of each conversation opened.
        sent: Everything sent, over all conversations, in order.
    """

    def __init__(self, play: Play, name: str = "claude-opus-5-5") -> None:
        self.play = play
        self._name = name
        self.opened: list[tuple[str, tuple[ToolSpec, ...]]] = []
        self.sent: list[str | tuple[ToolResult, ...]] = []

    @property
    def name(self) -> str:
        """The model's name: one with a price, so that a test can count money."""
        return self._name

    def open(self, system: str, tools: Sequence[ToolSpec]) -> Conversation:
        """Open a conversation that follows the script."""
        self.opened.append((system, tuple(tools)))
        return _ScriptedConversation(self)


class _ScriptedConversation:
    """One conversation with a scripted model."""

    def __init__(self, model: ScriptedModel) -> None:
        self._model = model
        self._opening = ""
        self._turn = 0

    def send(self, content: str | Sequence[ToolResult]) -> Reply:
        """Say what the script says for this turn."""
        if self._turn == 0 and isinstance(content, str):
            self._opening = content
        self._turn += 1
        self._model.sent.append(content if isinstance(content, str) else tuple(content))
        return self._model.play(self._opening, self._turn, content)


@pytest.fixture
def scripted() -> Callable[..., ScriptedModel]:
    """Return a function that makes a scripted model from what it is to say."""
    return ScriptedModel


# --- A saved run of the second trial, as what code works out reads it (ADR 0162) ----------------

# Writes a made-up run's file of how its conversations ended, from the files
# of figures the folder holds: the answer of every company in them kept, but
# for those ``not_kept`` names, by the figure and the company's number, with
# how each ended instead (`refused`, `cannot_tell`).
type KeepAnswers = Callable[..., None]

# The files of a run that are no figure's.
_POC2_NO_FIGURE: frozenset[str] = frozenset(
    {KINDS_FILE, LINES_FILE, AMOUNTS_FILE, DOUBTS_FILE, OUTCOMES_FILE}
)


@pytest.fixture
def keep_answers() -> KeepAnswers:
    """Return a function that says how the conversations of a made-up run ended.

    What code works out of saved runs reads kept answers only, and refuses
    a run that does not say how a conversation ended. A test that writes a
    figure's file by hand calls this after it, so that the run is whole.
    """

    def keep(run_dir: Path, not_kept: Mapping[tuple[str, str], str] | None = None) -> None:
        ended = not_kept or {}
        rows: list[list[str]] = []
        # Sorted, so that the file is the same bytes on every machine.
        for path in sorted(run_dir.glob("*.csv")):
            if path.name in _POC2_NO_FIGURE:
                continue
            figure = path.stem
            # A dict keeps the order the companies first come in.
            companies = {row.number: row.company for row in read_figure(run_dir, figure)}
            for number, company in companies.items():
                verdict = ended.get((figure, number), "kept")
                spent = ["", "", "0", "0", "0", "0", "0", "0.0000", "no"]
                rows.append([company, number, figure, verdict, *spent])
        write_csv(run_dir / OUTCOMES_FILE, OUTCOMES_HEADER, rows, Poc2Error)

    return keep
