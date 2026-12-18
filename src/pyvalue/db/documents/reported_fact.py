"""The ``reported_fact`` table: its record and its repository.

Author: Emre Tezel
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import ClassVar

from pyvalue.db.repository import Repository


class Consolidation(StrEnum):
    """Whose fact it is: the group's, or the parent company's alone."""

    GROUP = "group"
    PARENT = "parent"


@dataclass(frozen=True, slots=True)
class ReportedFact:
    """One row of ``reported_fact``: one fact, a number exactly as a document states it.

    Decided in ADR 0041, with the breakdown of ADR 0051.

    Attributes:
        fact_id: Our number for it. The load numbers the facts itself, so
            that a figure and a share count can name them.
        document_id: The document that states it.
        tag: The document's tag for it, with its vocabulary: `us-gaap:Assets`.
        label: The words printed for its line, where the file gives them.
        period_start: The first day of the period; None for a balance.
        period_end: The last day of the period, or the day of the balance.
        unit: A currency's code, or `shares`.
        value: The amount in whole units of ``unit``.
        rounded_to: The rounding the document states; None where it does
            not say.
        consolidation: A fact of the group, or of the parent company alone.
        breakdown: The breakdown it is stated for; None for the company as
            a whole.
        page: The page an agent read it on; None for a tagged file.
    """

    fact_id: int
    document_id: int
    tag: str
    label: str | None
    period_start: date | None
    period_end: date
    unit: str
    value: int
    rounded_to: int | None
    consolidation: Consolidation
    breakdown: str | None
    page: int | None


class ReportedFactRepository(Repository):
    """Every statement that reads or changes ``reported_fact``."""

    table: ClassVar[str] = "reported_fact"

    def add_many(self, facts: Iterable[ReportedFact]) -> None:
        """Add facts.

        Raises:
            ConstraintError: If a document states a fact twice, its
                document does not exist, or a value is not allowed.
        """
        self._execute_many(
            "INSERT INTO reported_fact (fact_id, document_id, tag, label, period_start, "
            "period_end, unit, value, rounded_to, consolidation, breakdown, page) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                (
                    each.fact_id,
                    each.document_id,
                    each.tag,
                    each.label,
                    None if each.period_start is None else each.period_start.isoformat(),
                    each.period_end.isoformat(),
                    each.unit,
                    each.value,
                    each.rounded_to,
                    each.consolidation.value,
                    each.breakdown,
                    each.page,
                )
                for each in facts
            ),
        )

    def remove_all(self) -> None:
        """Remove every fact. The load reads the saved files again (ADR 0055).

        Raises:
            ConstraintError: If a figure or a share count still rests on one.
        """
        self._execute("DELETE FROM reported_fact")
