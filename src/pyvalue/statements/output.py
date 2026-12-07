"""The file the statements load writes for a person or an agent to read (ADR 0053, ADR 0055).

``findings.csv`` lists every finding of the run, one per row, under the name
ADR 0053 gives its kind. It is rewritten by every run. Its form for the
agents' work lists is decided with them (ADR 0053); until then it is one
plain file, sorted so that two runs on the same files write the same bytes.

A row names a company by its name and a report by the SEC's numbers, never
by an id of the database: those change on every rebuild.

Author: Emre Tezel
"""

from collections.abc import Iterable
from datetime import date
from pathlib import Path

from pyvalue.csv_file import write_csv
from pyvalue.statements.errors import StatementsError
from pyvalue.statements.load.result import Finding

# Where the statements load writes its file.
DEFAULT_REPORTS_DIR: Path = Path("data") / "reports" / "statements"

_FINDINGS_FILE: str = "findings.csv"

_HEADER: tuple[str, ...] = (
    "finding",
    "company",
    "filer",
    "filing",
    "figure",
    "first_day",
    "last_day",
    "amount",
    "other_amount",
    "detail",
)


def _day(day: date | None) -> str:
    """A day as the file writes it; empty for none."""
    return "" if day is None else day.isoformat()


def _amount(amount: int | None) -> str:
    """An amount as the file writes it; empty for none."""
    return "" if amount is None else str(amount)


def write_findings(reports_dir: Path, findings: Iterable[Finding]) -> Path:
    """Write the findings, replacing the file of the run before.

    Args:
        reports_dir: The folder of the statements load's files.
        findings: The findings of the run.

    Returns:
        Where the file is.

    Raises:
        StatementsError: If the file cannot be written.
    """
    path = reports_dir / _FINDINGS_FILE
    rows = [
        (
            each.kind.value,
            each.company,
            each.filer,
            each.filing,
            each.figure,
            _day(each.first_day),
            _day(each.last_day),
            _amount(each.amount),
            _amount(each.other),
            each.detail,
        )
        for each in findings
    ]
    write_csv(path, _HEADER, sorted(rows), StatementsError)
    return path
