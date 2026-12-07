"""The ``statement_figure`` table: its record and its repository.

Author: Emre Tezel
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import ClassVar

from pyvalue.db.repository import Repository


class FoundAs(StrEnum):
    """How a figure was found (ADR 0052)."""

    # A report states it under a mapped tag, for this period.
    STATED = "stated"
    # Stated, with its sign turned by a sign row of the mapping file.
    SIGN_CORRECTED = "sign_corrected"
    # The sum of the parts of a line a report shows only split up.
    SUM_OF_PARTS = "sum_of_parts"
    # A rule of the second pass, from other figures of the same period.
    WORKED_OUT = "worked_out"
    # The difference of two years to date.
    SUBTRACTED = "subtracted"


@dataclass(frozen=True, slots=True)
class StatementFigure:
    """One row of ``statement_figure``: one figure of a company for one period or day.

    Decided in ADR 0052. The names of the figures are pyvalue's (ADR 0048);
    ``pyvalue.statements.figures`` holds them, and a test holds the two lists
    together.

    Attributes:
        company_id: The company.
        figure: The figure's name, such as `revenue`.
        first_day: The first day of the period; None for a balance-sheet
            figure.
        last_day: The last day of the period, or the day of the balance.
        amount: The amount in whole units of the currency.
        currency: The currency's ISO 4217 code.
        found_as: How the amount was found.
    """

    company_id: int
    figure: str
    first_day: date | None
    last_day: date
    amount: int
    currency: str
    found_as: FoundAs


class StatementFigureRepository(Repository):
    """Every statement that reads or changes ``statement_figure``."""

    table: ClassVar[str] = "statement_figure"

    def add_many(self, figures: Iterable[StatementFigure]) -> None:
        """Add figures.

        Raises:
            ConstraintError: If a company has a figure twice for one day, a
                figure pyvalue does not have, an impossible amount, or a
                period that does not fit the figure.
        """
        self._execute_many(
            "INSERT INTO statement_figure (company_id, figure, first_day, last_day, amount, "
            "currency, found_as) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                (
                    each.company_id,
                    each.figure,
                    None if each.first_day is None else each.first_day.isoformat(),
                    each.last_day.isoformat(),
                    each.amount,
                    each.currency,
                    each.found_as.value,
                )
                for each in figures
            ),
        )

    def remove_all(self) -> None:
        """Remove every figure. The load works them out again (ADR 0055).

        Raises:
            ConstraintError: If a trace still names one.
        """
        self._execute("DELETE FROM statement_figure")
