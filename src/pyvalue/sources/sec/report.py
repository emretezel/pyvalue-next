"""The two files the SEC download writes for a person to read.

The decisions are in ADR 0045, ADR 0046, ADR 0054 and ADR 0069.

``securities.csv`` says how each security of the universe was found at the
SEC, or why it was not. ``filings.csv`` lists every yearly and quarterly report
of the companies that were found, with what is saved for it. Both are rewritten by
every run and describe what is on disk after it, not only what that run did.

A row names a security by its ISIN and a company by the SEC's number, never by
an id of the database: those change on every rebuild.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from pyvalue.csv_file import write_csv
from pyvalue.sources.errors import SourceError
from pyvalue.sources.sec.companies import Finding
from pyvalue.sources.sec.index import Filing

_SECURITIES_FILE: str = "securities.csv"
_FILINGS_FILE: str = "filings.csv"

_SECURITIES_HEADER: tuple[str, ...] = (
    "isin",
    "company",
    "us_tickers",
    "sec_number",
    "found_by",
    "sec_name",
    "first_yearly_filing",
    "last_yearly_filing",
    "yearly_filings",
    "quarterly_filings",
    "note",
)

_FILINGS_HEADER: tuple[str, ...] = (
    "sec_number",
    "sec_name",
    "filing",
    "form",
    "filed_on",
    "status",
    "tagged_files",
    "documents",
    "detail",
)


class FilingStatus(StrEnum):
    """What is on disk for one report after a run."""

    # A zip with a data file that tags statements: the report's facts are
    # saved. The company's pages are saved with it only for a report the
    # download was told to keep them of (ADR 0069, ADR 0088).
    SAVED = "saved"
    # A zip with a data file that tags the cover page and no statement. The
    # company's pages are saved with it.
    NO_TAGGED_STATEMENTS = "no_tagged_statements"
    # A zip with tagged files but none that is a data file. The company's
    # pages are saved with it.
    NO_DATA_FILE = "no_data_file"
    # A zip without any tagged file. The company's pages are saved in it.
    NO_TAGGED_DATA = "no_tagged_data"
    # The download was tried in this run and failed. The next run tries again.
    # A report whose tagged data was saved before, and whose pages could not
    # be added, is one of these too: its zip stays as it was (ADR 0088).
    FAILED = "failed"
    # No zip, and this run did not try: a trial run leaves most filings so.
    NOT_DOWNLOADED = "not_downloaded"


@dataclass(frozen=True, slots=True)
class FilingOutcome:
    """One yearly or quarterly report and what is saved for it.

    Attributes:
        filing: The report, as the index names it.
        status: What is on disk for it.
        tagged_files: How many tagged files its zip holds.
        documents: How many pages of the company its zip holds. None for a
            filing with tagged statements, unless the download was told to
            keep them (ADR 0069, ADR 0088).
        detail: Why a download failed; empty otherwise.
    """

    filing: Filing
    status: FilingStatus
    tagged_files: int
    documents: int
    detail: str


@dataclass(frozen=True, slots=True)
class ReportFiles:
    """Where the two files were written.

    Attributes:
        securities: One row per security: how it was found at the SEC.
        filings: One row per report: what is saved for it.
    """

    securities: Path
    filings: Path


def _security_rows(
    findings: Sequence[Finding], filings_of: Mapping[str, Sequence[Filing]]
) -> list[tuple[str, ...]]:
    """Build the rows of ``securities.csv``: one per security and number."""
    rows: list[tuple[str, ...]] = []
    for finding in findings:
        security = finding.security
        start = (security.isin, security.company, " ".join(finding.tickers))
        if not finding.numbers:
            rows.append((*start, "", "", "", "", "", "0", "0", finding.note))
            continue
        for number, found_by in finding.numbers:
            reports = filings_of.get(number, ())
            # The days and the count of the yearly reports say when a number
            # filed: a quarterly report is never taken without them (ADR 0054).
            yearly = [each for each in reports if each.is_yearly]
            days = sorted(each.filed_on for each in yearly)
            # The SEC's own name, from the newest report. Beside ours it
            # shows at a glance a ticker that led to another company.
            name = max(reports, key=lambda each: each.filed_on).company if reports else ""
            rows.append(
                (
                    *start,
                    number,
                    found_by.value,
                    name,
                    # A company whose first report is late in the window
                    # probably filed the earlier ones under a former number.
                    days[0].isoformat() if days else "",
                    days[-1].isoformat() if days else "",
                    str(len(yearly)),
                    str(len(reports) - len(yearly)),
                    finding.note,
                )
            )
    return rows


def _filing_rows(outcomes: Sequence[FilingOutcome]) -> list[tuple[str, ...]]:
    """Build the rows of ``filings.csv``: one per report."""
    ordered = sorted(
        outcomes, key=lambda each: (each.filing.cik, each.filing.filed_on, each.filing.accession)
    )
    return [
        (
            each.filing.cik,
            each.filing.company,
            each.filing.accession,
            each.filing.form,
            each.filing.filed_on.isoformat(),
            each.status.value,
            str(each.tagged_files),
            str(each.documents),
            each.detail,
        )
        for each in ordered
    ]


def write_reports(
    reports_dir: Path,
    findings: Sequence[Finding],
    filings_of: Mapping[str, Sequence[Filing]],
    outcomes: Sequence[FilingOutcome],
) -> ReportFiles:
    """Write the two report files, replacing those of the run before.

    Args:
        reports_dir: The folder of the SEC's reports.
        findings: What was found for each security, in the order of the
            ISINs.
        filings_of: The yearly and quarterly reports under each SEC number.
        outcomes: Every yearly and quarterly report of the companies found,
            with what is saved for it.

    Raises:
        SourceError: If a file cannot be written.
    """
    files = ReportFiles(
        securities=reports_dir / _SECURITIES_FILE, filings=reports_dir / _FILINGS_FILE
    )
    write_csv(
        files.securities, _SECURITIES_HEADER, _security_rows(findings, filings_of), SourceError
    )
    write_csv(files.filings, _FILINGS_HEADER, _filing_rows(outcomes), SourceError)
    return files
