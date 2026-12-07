"""The ``share_count`` table: its record and its repository.

Author: Emre Tezel
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import ClassVar

from pyvalue.db.repository import Repository


@dataclass(frozen=True, slots=True)
class ShareCount:
    """One row of ``share_count``: one share count, as a report states it (ADR 0052).

    Attributes:
        company_id: The company.
        figure: `shares_outstanding`, `shares_outstanding_cover` or
            `diluted_shares_average` (ADR 0048).
        first_day: The first day of the period an average covers; None for
            a count on one day.
        last_day: The day of the count, or the last day of the average's
            period.
        share_class: The source's name for one class of share; None for all
            classes together.
        shares: The number of shares.
        fact_id: The fact the count is.
    """

    company_id: int
    figure: str
    first_day: date | None
    last_day: date
    share_class: str | None
    shares: int
    fact_id: int


class ShareCountRepository(Repository):
    """Every statement that reads or changes ``share_count``."""

    table: ClassVar[str] = "share_count"

    def add_many(self, counts: Iterable[ShareCount]) -> None:
        """Add share counts.

        Raises:
            ConstraintError: If a count is there already, its fact does not
                exist, or a value is not allowed.
        """
        self._execute_many(
            "INSERT INTO share_count (company_id, figure, first_day, last_day, share_class, "
            "shares, fact_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                (
                    each.company_id,
                    each.figure,
                    None if each.first_day is None else each.first_day.isoformat(),
                    each.last_day.isoformat(),
                    each.share_class,
                    each.shares,
                    each.fact_id,
                )
                for each in counts
            ),
        )

    def remove_all(self) -> None:
        """Remove every share count. The load reads them again (ADR 0055)."""
        self._execute("DELETE FROM share_count")
