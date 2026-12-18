"""Read one saved report of the SEC: its description, its figures, its statements (ADR 0055).

The download keeps each report as a zip (``package``); this module is its
reader. It checks every tagged file against the checksum the download wrote,
reads the data file and the companion files with ``pyvalue.sources.xbrl``,
and says which sections are the three main statements. The pages a zip may
hold beside them are not opened here (ADR 0069).

Which section is which statement is the SEC's own convention: its rules make
a company describe every section as "<number> - <type> - <title>", with the
type "Statement" for a statement, and the title says which one. A report
whose income statement is titled "comprehensive income" only has that
section read as its income statement.

A report without tagged statements is not read here: its pages wait for the
agent that reads them (ADR 0046).

A report can also be read with what a reader of its pages would see
(``read_printed_report``): the order of each statement's lines and the words
the company prints for them. The load does not need them and does not pay
for them; the proof of concept of ADR 0068 shows them to its agent.

Author: Emre Tezel
"""

import hashlib
import re
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

from pyvalue.sources.errors import SavedFileChangedError, SourceError
from pyvalue.sources.sec.folder import TAGGED_KINDS, Kind
from pyvalue.sources.sec.index import YEARLY_FORMS
from pyvalue.sources.sec.package import Manifest, read_manifest
from pyvalue.sources.xbrl import (
    Instance,
    PrintedLine,
    Section,
    read_instance,
    read_labels,
    read_outlines,
    read_sections,
)

# What reads a tagged report of the SEC, and its version: written into
# `document.read_by` (ADR 0041).
READER: str = "xbrl-instance/1"

# The cover page's tag for the SEC's number of the company that files.
_FILER_TAG: str = "dei:EntityCentralIndexKey"

# The companion files the reader needs: where a line stands, and what adds up.
_LINKBASES: frozenset[Kind] = frozenset({Kind.PRESENTATION, Kind.CALCULATION})

# The words of a title, in capitals, that say which statement a section is.
# Tried in this order: a parenthetical section is never a statement of its
# own, and "cash flows" must be found before "income" in "... and income".
_PARENTHETICAL: re.Pattern[str] = re.compile(r"PARENTHETICAL")
_CASH_FLOW: re.Pattern[str] = re.compile(r"CASH FLOW")
_BALANCE_SHEET: re.Pattern[str] = re.compile(
    r"BALANCE SHEET|FINANCIAL POSITION|FINANCIAL CONDITION|STATEMENTS? OF CONDITION"
    r"|ASSETS AND LIABILITIES|ASSETS, LIABILITIES"
)
_EQUITY: re.Pattern[str] = re.compile(
    r"EQUITY|STOCKHOLDER|SHAREHOLDER|SHAREOWNER|CAPITAL|DEFICIT|RETAINED EARNINGS|PARTNERS"
)
_COMPREHENSIVE: re.Pattern[str] = re.compile(r"COMPREHENSIVE")
# A title that joins the income statement and comprehensive income.
_WITH_INCOME: re.Pattern[str] = re.compile(
    r"OPERATIONS|EARNINGS|PROFIT OR LOSS|INCOME AND|INCOME \(LOSS\) AND|LOSS AND|INCOME STATEMENT"
)
_INCOME: re.Pattern[str] = re.compile(r"INCOME|OPERATIONS|EARNINGS|PROFIT|LOSS")


class StatementKind(StrEnum):
    """Which of the three main statements a section is."""

    INCOME = "income"
    BALANCE_SHEET = "balance_sheet"
    CASH_FLOW = "cash_flow"


@dataclass(frozen=True, slots=True)
class Statement:
    """A section of a report that is one of its main statements.

    Attributes:
        kind: Which statement.
        section: The section: its lines and its sums.
    """

    kind: StatementKind
    section: Section


@dataclass(frozen=True, slots=True)
class SavedReport:
    """What one saved report of the SEC holds.

    Attributes:
        filer: The SEC's number of the company it is saved under.
        filing: The SEC's number for the filing.
        form: Its form, such as `10-K` or `10-Q/A`.
        filed_on: The day it was filed.
        fetched_on: The day it was downloaded.
        address: Where its data file was fetched from.
        checksum: The SHA-256 checksum of its data file.
        instance: What its data file states.
        statements: Its main statements, in the order of the report.
    """

    filer: str
    filing: str
    form: str
    filed_on: date
    fetched_on: date
    address: str
    checksum: str
    instance: Instance
    statements: tuple[Statement, ...]

    @property
    def yearly(self) -> bool:
        """Whether it is a yearly report, amended or not; otherwise a quarterly one."""
        return self.form.removesuffix("/A") in YEARLY_FORMS

    @property
    def named_filer(self) -> str | None:
        """The SEC's number the report names for the company that files it.

        A report two companies file together, such as Rio Tinto's, names
        one; it is read for that company only (ADR 0055). The cover page
        names it in the reports since 2019; before, only the contexts do,
        and in every saved report they give one number.
        """
        for number in (self.instance.cover.get(_FILER_TAG, ""), self.instance.entity or ""):
            if number.strip().isdigit():
                return number.strip().zfill(10)
        return None


def _title_kind(definition: str) -> StatementKind | str | None:
    """Say what a section is from its description.

    Returns:
        The statement it is; `comprehensive` for a section of comprehensive
        income alone; None for a section that is no main statement.
    """
    parts = [part.strip() for part in definition.split(" - ")]
    if len(parts) < 3 or parts[1].lower() != "statement":
        return None
    title = " - ".join(parts[2:]).upper()
    if _PARENTHETICAL.search(title):
        return None
    if _CASH_FLOW.search(title):
        return StatementKind.CASH_FLOW
    if _BALANCE_SHEET.search(title):
        return StatementKind.BALANCE_SHEET
    if _EQUITY.search(title):
        return None
    if _COMPREHENSIVE.search(title):
        return StatementKind.INCOME if _WITH_INCOME.search(title) else "comprehensive"
    return StatementKind.INCOME if _INCOME.search(title) else None


def statements(sections: tuple[Section, ...]) -> tuple[Statement, ...]:
    """Pick the main statements out of a report's sections.

    A section of comprehensive income alone is the income statement only in
    a report that has no other: 224 yearly reports print their income
    statement under that title (``docs/sec-tags.md``).
    """
    kinds = [(section, _title_kind(section.definition)) for section in sections]
    has_income = any(kind is StatementKind.INCOME for _, kind in kinds)
    chosen: list[Statement] = []
    for section, kind in kinds:
        if isinstance(kind, StatementKind):
            chosen.append(Statement(kind, section))
        elif kind == "comprehensive" and not has_income:
            chosen.append(Statement(StatementKind.INCOME, section))
    return tuple(chosen)


@dataclass(frozen=True, slots=True)
class PrintedReport:
    """A saved report, with what a reader of its pages would see.

    Attributes:
        report: What the report holds.
        outlines: For each section's address (``Section.role``), its lines
            in the order the report prints them.
        labels: For each tag, the words the company prints for it, by the
            kind of label.
    """

    report: SavedReport
    outlines: Mapping[str, tuple[PrintedLine, ...]]
    labels: Mapping[str, Mapping[str, str]]


def _bodies(path: Path, manifest: Manifest) -> dict[str, bytes]:
    """Read the tagged files of a saved filing, and check each against its checksum.

    The pages a zip may hold are left alone: a report's pages are several
    times the size of its tagged data, and a reader of figures never looks
    at them (ADR 0069). Whoever reads a page checks that page.

    Raises:
        SavedFileChangedError: If a tagged file is not the one the download
            saved.
        SourceError: If the zip or one of its tagged files cannot be read.
    """
    where = str(path)
    tagged = [each for each in manifest.files if each.kind in TAGGED_KINDS]
    try:
        with zipfile.ZipFile(path) as archive:
            bodies = {each.name: archive.read(each.name) for each in tagged}
    except (OSError, KeyError, zipfile.BadZipFile) as failure:
        raise SourceError(f"cannot read the saved filing {where}: {failure}") from failure
    for each in tagged:
        if hashlib.sha256(bodies[each.name]).hexdigest() != each.sha256:
            raise SavedFileChangedError(
                f"{where}: {each.name} is not the file the download saved; delete the zip and "
                "run `pyvalue sources download` to fetch it again"
            )
    return bodies


def _report(path: Path, manifest: Manifest, bodies: Mapping[str, bytes]) -> SavedReport:
    """Read a saved filing's figures and statements from its files."""
    where = str(path)
    data_files = [each for each in manifest.files if each.kind is Kind.INSTANCE]
    if len(data_files) != 1:
        raise SourceError(f"{where}: {len(data_files)} data files; a report is read from one")
    data_file = data_files[0]
    instance = read_instance(bodies[data_file.name], f"{where}:{data_file.name}")
    sections = read_sections(
        [(each.name, bodies[each.name]) for each in manifest.files if each.kind is Kind.SCHEMA],
        [(each.name, bodies[each.name]) for each in manifest.files if each.kind in _LINKBASES],
        instance.prefixes,
    )
    return SavedReport(
        filer=manifest.filer,
        filing=manifest.filing,
        form=manifest.form,
        filed_on=manifest.filed_on,
        fetched_on=manifest.fetched_on,
        address=manifest.folder + data_file.name,
        checksum=data_file.sha256,
        instance=instance,
        statements=statements(sections),
    )


def read_saved_report(path: Path) -> SavedReport | None:
    """Read one saved report.

    Args:
        path: The zip of one filing.

    Returns:
        What it holds; None for a report without tagged statements, whose
        pages an agent reads.

    Raises:
        SavedFileChangedError: If a file's checksum is not the one the
            download wrote. It stops a load.
        SourceError: If the zip, its description or a tagged file cannot be
            read, or the report has more than one data file.
    """
    manifest = read_manifest(path)
    if not manifest.with_statements:
        return None
    return _report(path, manifest, _bodies(path, manifest))


def read_printed_report(path: Path) -> PrintedReport | None:
    """Read one saved report, with the order of its lines and the words printed for them.

    Args:
        path: The zip of one filing.

    Returns:
        The report as ``read_saved_report`` gives it, its sections' lines in
        the order they are printed, and the labels of its tags; None for a
        report without tagged statements.

    Raises:
        SavedFileChangedError: If a file's checksum is not the one the
            download wrote.
        SourceError: If the zip, its description or a tagged file cannot be
            read, or the report has more than one data file.
    """
    manifest = read_manifest(path)
    if not manifest.with_statements:
        return None
    bodies = _bodies(path, manifest)
    report = _report(path, manifest, bodies)
    schemas = [
        (each.name, bodies[each.name]) for each in manifest.files if each.kind is Kind.SCHEMA
    ]
    prefixes = report.instance.prefixes

    def of(kind: Kind) -> list[tuple[str, bytes]]:
        return [(each.name, bodies[each.name]) for each in manifest.files if each.kind is kind]

    return PrintedReport(
        report=report,
        outlines=read_outlines(schemas, of(Kind.PRESENTATION), prefixes),
        labels=read_labels(schemas, of(Kind.LABEL), prefixes),
    )
