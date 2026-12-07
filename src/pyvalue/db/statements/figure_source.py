"""The ``figure_source`` table: its record and its repository.

Author: Emre Tezel
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import ClassVar

from pyvalue.db.repository import Repository


@dataclass(frozen=True, slots=True)
class FigureSource:
    """One row of ``figure_source``: that one figure rests on one reported fact (ADR 0052).

    Attributes:
        company_id: The company whose figure it is.
        figure: The figure's name.
        last_day: The last day of the figure's period, or its day.
        fact_id: A fact it rests on.
    """

    company_id: int
    figure: str
    last_day: date
    fact_id: int


class FigureSourceRepository(Repository):
    """Every statement that reads or changes ``figure_source``."""

    table: ClassVar[str] = "figure_source"

    def add_many(self, sources: Iterable[FigureSource]) -> None:
        """Add the facts figures rest on.

        Raises:
            ConstraintError: If a fact is named twice for one figure, or the
                figure or the fact does not exist.
        """
        self._execute_many(
            "INSERT INTO figure_source (company_id, figure, last_day, fact_id) VALUES (?, ?, ?, ?)",
            (
                (each.company_id, each.figure, each.last_day.isoformat(), each.fact_id)
                for each in sources
            ),
        )

    def remove_all(self) -> None:
        """Remove every trace. The load works the figures out again (ADR 0055)."""
        self._execute("DELETE FROM figure_source")
