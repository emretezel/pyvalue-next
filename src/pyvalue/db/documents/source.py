"""The ``source`` table: its record and its repository.

Author: Emre Tezel
"""

from dataclasses import dataclass
from typing import ClassVar

from pyvalue.db.repository import Repository


@dataclass(frozen=True, slots=True)
class Source:
    """One row of ``source``: a place statements are read from (ADR 0041).

    Attributes:
        source_code: Our short code for it, such as `SEC`.
        name: What it is called.
    """

    source_code: str
    name: str


class SourceRepository(Repository):
    """Every statement that reads or changes ``source``."""

    table: ClassVar[str] = "source"

    def add(self, source: Source) -> None:
        """Add one source.

        Raises:
            ConstraintError: If the code or the name is taken, or not allowed.
        """
        self._execute(
            "INSERT INTO source (source_code, name) VALUES (?, ?)",
            (source.source_code, source.name),
        )

    def remove_all(self) -> None:
        """Remove every source. The load writes them again from the code (ADR 0055).

        Raises:
            ConstraintError: If an identifier of a company still names one.
        """
        self._execute("DELETE FROM source")
