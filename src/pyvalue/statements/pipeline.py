"""The statements load, from start to finish: what ``pyvalue statements load`` calls (ADR 0055).

It finds the universe's companies at the SEC and their saved reports without
a request (``pyvalue.sources``), reads the reports in parallel processes,
writes every company's documents, facts and figures in one transaction
(``load.run``), and writes the findings file (``output``).

The load reads the saved files every time (ADR 0055, rule 23): which lines a
statement shows and its sums are in the files, not in the tables. So
running it again gives the same tables and the same findings file.

A report two companies file together is read for the one it names
(ADR 0055, rule 5): Rio Tinto's combined report for Rio Tinto plc.

Author: Emre Tezel
"""

import os
import time
from collections.abc import Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

from pyvalue.db import Database
from pyvalue.sources import IdentifierDecision, SourceError
from pyvalue.sources.errors import SavedFileChangedError
from pyvalue.sources.sec import SavedAtSec, SavedFiling, read_saved_report, saved_at_sec
from pyvalue.statements.decisions.mapping import MappingRow, packaged_mapping
from pyvalue.statements.load.result import Finding, FindingKind, StatementsLoad
from pyvalue.statements.load.run import Job, Progress, ReadOutcome, write_statements
from pyvalue.statements.output import write_findings

# How many reports wait, read, for the load at most: enough to keep every
# process busy, few enough to keep the memory small.
_WAITING_PER_PROCESS: int = 8


def _read(path: Path) -> ReadOutcome:
    """Read one saved report, in a process of its own.

    A file changed since the download stops the load (ADR 0041): its error
    passes. Any other failure is the reason the report was not read.
    """
    try:
        return read_saved_report(path)
    except SavedFileChangedError:
        raise
    except SourceError as failure:
        return str(failure)


def _jobs(saved: SavedAtSec, names: dict[int, str]) -> tuple[list[Job], list[Finding]]:
    """Give each saved report to its company, grouped by company.

    A report saved under the numbers of two companies is read for the one it
    names. Such reports are few (Rio Tinto's), and are read once here.
    """
    company_of = {
        number: company.company_id for company in saved.companies for number, _ in company.numbers
    }
    jobs: list[Job] = []
    findings: list[Finding] = []
    for filing in saved.filings:
        owners = sorted({company_of[number] for number in filing.numbers if number in company_of})
        if len(owners) == 1:
            jobs.append(Job(owners[0], filing))
            continue
        try:
            report = read_saved_report(filing.path)
        except SavedFileChangedError:
            raise
        except SourceError as failure:
            findings.append(_not_read(owners, names, filing, str(failure)))
            continue
        owner = company_of.get(report.named_filer or "") if report is not None else owners[0]
        if owner in owners:
            jobs.append(Job(owner, filing))
        else:
            why = "filed by two companies of the universe, and names neither"
            findings.append(_not_read(owners, names, filing, why))
    jobs.sort(
        key=lambda job: (job.company_id, job.filing.filing.filed_on, job.filing.filing.accession)
    )
    return jobs, findings


def _not_read(
    owners: Sequence[int], names: dict[int, str], filing: SavedFiling, why: str
) -> Finding:
    """The finding of a report two companies file that is read for neither."""
    return Finding(
        FindingKind.REPORT_NOT_READ,
        " / ".join(names.get(each, str(each)) for each in owners),
        filing.filing.cik,
        filing.filing.accession,
        "",
        None,
        None,
        None,
        None,
        why,
    )


def load_statements(
    database: Database,
    sources_dir: Path,
    reports_dir: Path,
    *,
    mapping: Sequence[MappingRow] | None = None,
    processes: int | None = None,
    today: date | None = None,
    decisions: Sequence[IdentifierDecision] | None = None,
    progress: Progress | None = None,
) -> StatementsLoad:
    """Load the SEC's saved reports into the documents, facts and figures.

    Args:
        database: The database; the universe must be loaded.
        sources_dir: The folder of everything downloaded.
        reports_dir: Where the findings file is written.
        mapping: The rows of the mapping file. Defaults to the shipped
            file; tests pass their own.
        processes: How many processes read the reports; as many as the
            machine has cores when not given. With 1 they are read here.
        today: The day of the run, which says which quarterly indexes
            exist; today when not given.
        decisions: The decisions on identifiers. Defaults to the shipped
            ones.
        progress: Told after each report how far the load is.

    Raises:
        SavedFileChangedError: If a saved file is not the file the download
            saved. Nothing is written.
        SourceError: If the universe is empty or a list is not saved.
        StatementsError: If the mapping file or the findings file cannot be
            read or written.
        DatabaseError: If the database is not ready, or refuses a row.
    """
    started = time.monotonic()
    rows = packaged_mapping() if mapping is None else mapping
    saved = saved_at_sec(database, sources_dir, today=today, decisions=decisions)
    with database.unit_of_work() as work:
        names = {company.company_id: company.name for company in work.companies.all()}
    jobs, findings = _jobs(saved, names)
    paths = [job.filing.path for job in jobs]

    workers = processes if processes is not None else (os.process_cpu_count() or 1)
    if workers <= 1:
        counts, found = write_statements(
            database, saved, names, jobs, map(_read, paths), rows, progress
        )
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            outcomes: Iterator[ReadOutcome] = pool.map(
                _read, paths, buffersize=workers * _WAITING_PER_PROCESS
            )
            counts, found = write_statements(database, saved, names, jobs, outcomes, rows, progress)
    findings.extend(found)
    counted = StatementsLoad(counts=counts)
    for finding in findings:
        counted.findings[finding.kind] += 1
    return StatementsLoad(
        counts=counts,
        findings=counted.findings,
        findings_file=write_findings(reports_dir, findings),
        seconds=time.monotonic() - started,
    )
