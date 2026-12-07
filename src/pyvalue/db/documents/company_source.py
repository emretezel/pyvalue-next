"""The ``company_source`` table: its record and its repository.

Author: Emre Tezel
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import ClassVar

from pyvalue.db.repository import Repository


@dataclass(frozen=True, slots=True)
class CompanySource:
    """One row of ``company_source``: the identifier one source knows one company by.

    Decided in ADR 0041. At the SEC the identifier is the company's number,
    with ten digits; a company may have several, such as a former number.

    Attributes:
        source_code: The source.
        source_identifier: The identifier, as the source writes it.
        company_id: The company it stands for.
    """

    source_code: str
    source_identifier: str
    company_id: int


class CompanySourceRepository(Repository):
    """Every statement that reads or changes ``company_source``."""

    table: ClassVar[str] = "company_source"

    def add_many(self, rows: Iterable[CompanySource]) -> None:
        """Add identifiers of companies.

        Raises:
            ConstraintError: If an identifier is given twice at one source,
                or its source or company does not exist.
        """
        self._execute_many(
            "INSERT INTO company_source (source_code, source_identifier, company_id) "
            "VALUES (?, ?, ?)",
            ((row.source_code, row.source_identifier, row.company_id) for row in rows),
        )

    def remove_all(self) -> None:
        """Remove every identifier. The load finds them again from the saved lists (ADR 0055).

        Raises:
            ConstraintError: If a document still names one.
        """
        self._execute("DELETE FROM company_source")
