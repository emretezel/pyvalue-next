"""Decisions on the identifier a source knows a company by (ADR 0041, ADR 0045).

A company is found at a source by code: at the SEC through its US ticker.
Where code cannot find it, the answer is one row of a committed file,
``pyvalue/sources/decisions/identifier.csv``. A company whose ISIN OpenFIGI no
longer knows needs one, and so does a company that re-registered under a new
holding company and keeps its older reports under its former number.

A row adds an identifier and never takes one away: what code finds still
counts beside it. The file is shipped inside the package, so an installed
copy finds the same companies.

Author: Emre Tezel
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pyvalue.decision_file import read_decisions, read_packaged, valid_day, valid_isin
from pyvalue.sources.errors import SourceError

# The component whose `decisions` folder holds the file.
_PACKAGE: str = "pyvalue.sources"

# The columns of the file, in order.
_HEADER: tuple[str, ...] = ("isin", "company", "source", "identifier", "decided_on", "evidence")

# The sources a row may name, each with the shape of its identifier. The SEC's
# company number is written with ten digits, as the downloaded files are
# named (ADR 0045).
_SHAPES: Mapping[str, re.Pattern[str]] = {"SEC": re.compile(r"[0-9]{10}")}


@dataclass(frozen=True, slots=True)
class IdentifierDecision:
    """One decision: this source knows the company of this security by this identifier.

    Attributes:
        isin: The security the decision is about.
        company: The company's name, for the reader of the file. Nothing
            else uses it.
        source: The source's code, such as ``SEC``.
        identifier: The source's own identifier for the company.
        decided_on: The day the decision was taken.
        evidence: Why: where the source itself ties the identifier to the
            company.
    """

    isin: str
    company: str
    source: str
    identifier: str
    decided_on: date
    evidence: str


def _decision(row: list[str], where: str) -> IdentifierDecision:
    """Turn one row of the file into a decision, or say what is wrong with it."""
    isin, company, source, identifier, decided_on, evidence = row
    valid_isin(isin, where, SourceError)
    shape = _SHAPES.get(source)
    if shape is None:
        raise SourceError(f"{where}: '{source}' is not a source ({', '.join(sorted(_SHAPES))})")
    if shape.fullmatch(identifier) is None:
        raise SourceError(f"{where}: '{identifier}' is not an identifier of {source}")
    # A decision nobody can retrace is worth little, so the two columns that
    # only people read are required as well.
    if not company.strip() or not evidence.strip():
        raise SourceError(f"{where}: the company and the evidence must both be filled in")
    return IdentifierDecision(
        isin=isin,
        company=company,
        source=source,
        identifier=identifier,
        decided_on=valid_day(decided_on, where, SourceError),
        evidence=evidence,
    )


def read_identifier_decisions(path: Path) -> tuple[IdentifierDecision, ...]:
    """Read a file of decisions on identifiers.

    Args:
        path: A comma-separated file with the header
            ``isin,company,source,identifier,decided_on,evidence``.

    Returns:
        The decisions, in the order of the file.

    Raises:
        SourceError: If the file cannot be read, its header is wrong, a row
            is invalid, or two rows are about the same security. The message
            names the row, counting the header as row 1.
    """
    return read_decisions(path, _HEADER, _decision, SourceError)


def packaged_identifier_decisions() -> tuple[IdentifierDecision, ...]:
    """Read the decisions shipped inside the installed package."""
    return read_packaged(_PACKAGE, "identifier.csv", read_identifier_decisions)
