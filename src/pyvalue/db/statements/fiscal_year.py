"""The ``fiscal_year`` table: its record and its repository.

Author: Emre Tezel
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import ClassVar

from pyvalue.db.repository import Repository


@dataclass(frozen=True, slots=True)
class FiscalYear:
    """One row of ``fiscal_year``: one fiscal year of a company (ADR 0052).

    Attributes:
        company_id: The company.
        first_day: The first day of the year.
        last_day: Its last day; None for the running year, until a yearly
            report states its end.
    """

    company_id: int
    first_day: date
    last_day: date | None


class FiscalYearRepository(Repository):
    """Every statement that reads or changes ``fiscal_year``."""

    table: ClassVar[str] = "fiscal_year"

    def add_many(self, years: Iterable[FiscalYear]) -> None:
        """Add fiscal years.

        Raises:
            ConstraintError: If a company has two years starting or ending on
                one day, two running years, or a year that ends before it
                starts.
        """
        self._execute_many(
            "INSERT INTO fiscal_year (company_id, first_day, last_day) VALUES (?, ?, ?)",
            (
                (
                    each.company_id,
                    each.first_day.isoformat(),
                    None if each.last_day is None else each.last_day.isoformat(),
                )
                for each in years
            ),
        )

    def remove_all(self) -> None:
        """Remove every fiscal year. The load works them out again (ADR 0055)."""
        self._execute("DELETE FROM fiscal_year")
