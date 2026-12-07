"""The ``document`` table: its record and its repository.

Author: Emre Tezel
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import ClassVar

from pyvalue.db.repository import Repository


class DocumentKind(StrEnum):
    """Whether a document is a yearly report or an interim one."""

    YEARLY = "yearly"
    INTERIM = "interim"


@dataclass(frozen=True, slots=True)
class Document:
    """One row of ``document``: one downloaded file of one filing (ADR 0041).

    Attributes:
        document_id: Our number for it. The load numbers the documents
            itself, so that their facts can name them; the number changes
            when the documents are loaded again.
        source_code: The source it was fetched from.
        source_identifier: Who filed it, as the source knows the filer.
        source_document_id: The source's own number for the filing.
        tagged: True when a parser reads it, False when an agent does.
        kind: Whether it is a yearly report.
        period_end: The last day of the period the report is for.
        published_on: The day the source dates the filing.
        address: Where the file was fetched from.
        fetched_on: The day it was downloaded.
        checksum: The SHA-256 checksum of the file.
        read_by: What read it into ``reported_fact``; None while nothing has.
    """

    document_id: int
    source_code: str
    source_identifier: str
    source_document_id: str
    tagged: bool
    kind: DocumentKind
    period_end: date
    published_on: date
    address: str
    fetched_on: date
    checksum: str
    read_by: str | None


class DocumentRepository(Repository):
    """Every statement that reads or changes ``document``."""

    table: ClassVar[str] = "document"

    def add_many(self, documents: Iterable[Document]) -> None:
        """Add documents.

        Raises:
            ConstraintError: If a number, a file or a filing is there already,
                the filer is not an identifier of a company, or a value is
                not allowed.
        """
        self._execute_many(
            "INSERT INTO document (document_id, source_code, source_identifier, "
            "source_document_id, tagged, kind, period_end, published_on, address, fetched_on, "
            "checksum, read_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                (
                    each.document_id,
                    each.source_code,
                    each.source_identifier,
                    each.source_document_id,
                    int(each.tagged),
                    each.kind.value,
                    each.period_end.isoformat(),
                    each.published_on.isoformat(),
                    each.address,
                    each.fetched_on.isoformat(),
                    each.checksum,
                    each.read_by,
                )
                for each in documents
            ),
        )

    def remove_all(self) -> None:
        """Remove every document. The load reads the saved files again (ADR 0055).

        Raises:
            ConstraintError: If a fact still names one.
        """
        self._execute("DELETE FROM document")
