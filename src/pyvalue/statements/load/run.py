"""The statements load's writing: every company's rows in one unit of work (ADR 0055).

One run, all or nothing (ADR 0055, rule 24): the documents, facts and
figures are emptied and filled again in one transaction. A run that stops
half way leaves the tables as they were.

The reports arrive already read (``pyvalue.statements.pipeline`` reads them
in parallel), one company after the other. A company's rows are worked out
in memory (``company``) and written in a few calls.

Author: Emre Tezel
"""

from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import groupby

from pyvalue.db import CompanySource, Database, Source, UnitOfWork
from pyvalue.sources.sec import SOURCE_CODE, SOURCE_NAME, SavedAtSec, SavedFiling, SavedReport
from pyvalue.statements.decisions.mapping import MappingRow
from pyvalue.statements.load.company import CompanyReports, load_company
from pyvalue.statements.load.reports import company_mapping
from pyvalue.statements.load.result import Finding, FindingKind, LoadCounts

# Told how far the reading is: (reports done, reports in all).
type Progress = Callable[[int, int], None]


@dataclass(frozen=True, slots=True)
class Job:
    """One saved report to read, for the company it belongs to.

    Attributes:
        company_id: The company whose report it is.
        filing: The saved filing.
    """

    company_id: int
    filing: SavedFiling


# What reading a saved report gave: the report; None for one without tagged
# statements; or the reason it could not be read.
type ReadOutcome = SavedReport | None | str


def _empty(work: UnitOfWork) -> None:
    """Empty the tables the load fills, the ones that point at others first."""
    work.figure_sources.remove_all()
    work.share_counts.remove_all()
    work.statement_figures.remove_all()
    work.fiscal_years.remove_all()
    work.reported_facts.remove_all()
    work.documents.remove_all()
    work.company_sources.remove_all()
    work.sources.remove_all()


def write_statements(
    database: Database,
    saved: SavedAtSec,
    names: dict[int, str],
    jobs: Sequence[Job],
    outcomes: Iterator[ReadOutcome],
    mapping: Sequence[MappingRow],
    progress: Progress | None = None,
) -> tuple[LoadCounts, list[Finding]]:
    """Write every company's rows, in one unit of work.

    Args:
        database: The database.
        saved: The companies at the SEC and their saved filings.
        names: Each company's name, for the findings.
        jobs: The reports to read, grouped by company.
        outcomes: What reading each job's report gave, in the order of
            ``jobs``.
        mapping: The rows of the mapping file.
        progress: Told after each report how far the reading is.

    Returns:
        The counts and the findings of the run.

    Raises:
        ConstraintError: If the schema refuses a row; nothing is written.
    """
    counts = LoadCounts(companies=len(saved.companies))
    findings: list[Finding] = []
    numbers = {company.company_id: company.numbers for company in saved.companies}
    checksums: dict[str, str] = {}
    next_document = next_fact = 1
    done = 0
    loaded: set[int] = set()
    paired: Iterable[tuple[Job, ReadOutcome]] = zip(jobs, outcomes, strict=True)

    with database.unit_of_work() as work:
        _empty(work)
        work.sources.add(Source(SOURCE_CODE, SOURCE_NAME))
        work.company_sources.add_many(
            CompanySource(SOURCE_CODE, number, company.company_id)
            for company in saved.companies
            for number, _ in company.numbers
        )
        for company_id, group in groupby(paired, key=lambda pair: pair[0].company_id):
            name = names.get(company_id, str(company_id))
            reports: list[SavedReport] = []
            for job, outcome in group:
                done += 1
                if progress is not None:
                    progress(done, len(jobs))
                filing = job.filing.filing
                if outcome is None:
                    counts.without_statements += 1
                    continue
                if isinstance(outcome, str):
                    counts.not_read += 1
                    findings.append(_not_read(name, filing.cik, filing.accession, outcome))
                    continue
                if outcome.checksum in checksums:
                    counts.not_read += 1
                    findings.append(
                        _not_read(
                            name,
                            outcome.filer,
                            outcome.filing,
                            f"the same file as filing {checksums[outcome.checksum]}",
                        )
                    )
                    continue
                checksums[outcome.checksum] = outcome.filing
                reports.append(outcome)
            counts.reports += len(reports)
            rows = load_company(
                CompanyReports(company_id, name, numbers[company_id], tuple(reports)),
                company_mapping(mapping, (number for number, _ in numbers[company_id])),
                next_document,
                next_fact,
            )
            work.documents.add_many(rows.documents)
            work.reported_facts.add_many(rows.facts)
            work.fiscal_years.add_many(rows.years)
            work.statement_figures.add_many(rows.figures)
            work.figure_sources.add_many(rows.sources)
            work.share_counts.add_many(rows.counts)
            next_document += len(rows.documents)
            next_fact += len(rows.facts)
            counts.documents += len(rows.documents)
            counts.facts += len(rows.facts)
            counts.rounded += rows.rounded
            counts.fiscal_years += len(rows.years)
            counts.figures += len(rows.figures)
            counts.worked_out += rows.worked_out
            counts.share_counts += len(rows.counts)
            findings.extend(rows.findings)
            loaded.add(company_id)
    # A company none of whose reports is read here, such as Rio Tinto
    # Limited, whose report is read for Rio Tinto plc (ADR 0055), has no year.
    for company in saved.companies:
        if company.company_id not in loaded:
            findings.append(
                Finding(
                    FindingKind.SHORT_HISTORY,
                    names.get(company.company_id, str(company.company_id)),
                    "",
                    "",
                    "",
                    None,
                    None,
                    0,
                    None,
                    "no report with tagged statements is read for it",
                )
            )
    return counts, findings


def _not_read(company: str, filer: str, filing: str, why: str) -> Finding:
    """The finding of a saved report that was not read."""
    return Finding(
        FindingKind.REPORT_NOT_READ, company, filer, filing, "", None, None, None, None, why
    )
