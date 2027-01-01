"""The interest cover of a company's newest twelve months, worked out by code (ADR 0163).

Gate 9 of the screen reads it: whether a company can pay its interest with
room to spare. It is made of two figures the agent has named the lines of,
each in a run of its own, so no conversation is held here: code joins the
two by company and period, and divides.

- **The cover** is the operating profit of the twelve months (ADR 0145)
  over their interest expense (ADR 0161): how many times what the business
  earned pays what its borrowings cost. The interest is the company's
  whole, a lending arm's with it, and no interest income is taken off.
- **A company whose interest expense is zero has no cover**: it has no debt
  service, and nothing is divided by zero. It is said before a missing
  operating profit, which is not needed to say it. The figure is never
  below zero (ADR 0161); an amount below zero would be no debt service
  either, and is told the same.
- **An operating profit of zero or below is divided as any other**: the
  cover is then zero or below, which says plainly that nothing was earned
  to pay the interest with.
- **The periods are the twelve months of operating profit.** The interest
  of a stretch of other days that ends on the same day is not the period's,
  and is then missing.
- **The arithmetic is exact**: fractions of whole amounts, so that a company
  exactly on a limit is told the same on every machine.

Whether a company's interest is read at all is the gate's
(``pyvalue.poc2.gates``): one with little or no net debt passes without it.
The cover is worked out for such a company all the same, and written.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from fractions import Fraction
from pathlib import Path

from pyvalue.csv_file import write_csv
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import (
    FISCAL_YEAR,
    TWELVE_MONTHS,
    FigureRow,
    periods_of,
    read_figure_with,
    two_decimals,
)
from pyvalue.statements.figures import Figure

# The file of the interest cover, in the folder of what code works out of
# several runs (``output.WORKED_FOLDER``).
COVER_FILE: str = "interest_cover.csv"

COVER_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "first_day",
    "last_day",
    "operating_profit",
    "interest_expense",
    "cover",
    "reason",
)


class NoCover(StrEnum):
    """Why a company's twelve months have no interest cover. Where two hold, the first is said."""

    # The interest expense is zero: there is no debt service to cover.
    NO_INTEREST = "no_interest"
    # An amount the ratio needs is not there.
    MISSING = "missing"


@dataclass(frozen=True, slots=True)
class InterestCover:
    """The twelve months of one company: its interest cover, and what it is made of.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        first_day: The first day of the twelve months; None where the file
            gives none.
        last_day: Their last day.
        operating_profit: The operating profit of the twelve months; None
            where it has no amount.
        interest: Their interest expense, never below zero; None where it
            has no amount, where its answer was not kept (ADR 0162), or
            where none covers the same days as the operating profit.
    """

    company: str
    number: str
    first_day: date | None
    last_day: date
    operating_profit: int | None
    interest: int | None

    @property
    def verdict(self) -> Fraction | NoCover:
        """The interest cover of the twelve months, or the reason they have none."""
        if self.interest is not None and self.interest <= 0:
            # ADR 0163, decision 3. Said whether the operating profit is
            # read or not: a company that is charged no interest has no
            # debt service, whatever it earned.
            return NoCover.NO_INTEREST
        if self.operating_profit is None or self.interest is None:
            return NoCover.MISSING
        # Decision 4: a loss is divided too, and comes out below zero.
        return Fraction(self.operating_profit, self.interest)

    @property
    def lacking(self) -> tuple[str, ...]:
        """Name each of the two figures that has no amount."""
        parts = (
            ("operating profit", self.operating_profit),
            ("interest expense", self.interest),
        )
        return tuple(name for name, amount in parts if amount is None)


def interest_covers(
    operating: Sequence[FigureRow], interest: Sequence[FigureRow]
) -> tuple[InterestCover, ...]:
    """Join the two figures by company, twelve months and last day.

    The periods are the twelve months of operating profit, as for the
    leverage (ADR 0160): gate 9 is spared by gate 8, so the two are of the
    same periods. An interest expense that lacks the period is left without
    an amount: it is said, not dropped.

    Args:
        operating: The rows of operating profit, as a run's file gives them.
        interest: The rows of interest expense.

    Returns:
        One row for each twelve months of operating profit: the companies
        in the order they first come in, and a company's twelve months the
        oldest first. A run's file holds one a company, the newest.

    Raises:
        Poc2Error: If a figure has one twelve months of a company twice.
    """
    earned = periods_of(operating, TWELVE_MONTHS, "operating profit")
    charged = periods_of(interest, TWELVE_MONTHS, "interest expense")

    # A dict keeps the order things were put in, so the companies stay in
    # the order of the file and the output is the same bytes every time.
    found: dict[str, list[InterestCover]] = {}
    for (number, last_day), row in earned.items():
        beside = charged.get((number, last_day))
        if beside is not None and beside.first_day != row.first_day:
            # A period is told by its last day, but two stretches can end on
            # the same day: only an interest of the same days is held
            # against the operating profit.
            beside = None
        found.setdefault(number, []).append(
            InterestCover(
                row.company,
                number,
                row.first_day,
                last_day,
                row.amount,
                None if beside is None else beside.amount,
            )
        )
    return tuple(
        each
        for periods in found.values()
        for each in sorted(periods, key=lambda each: each.last_day)
    )


def interest_covers_of_runs(operating_run: Path, interest_run: Path) -> tuple[InterestCover, ...]:
    """Work out the interest cover of every company from the files of two saved runs.

    Args:
        operating_run: The folder of the run operating profit is taken from.
        interest_run: The folder of the run interest expense is taken from.
            The two may be the same folder.

    Raises:
        Poc2Error: If a file cannot be read, or holds nothing of the kind it
            should: a run that did not ask for the figure, or a file of days
            where one of periods is meant.
    """
    # Each file is read whole and judged before the next, so that the same
    # fault gives the same message every time. A file of periods is told by
    # its fiscal years: a run may hold companies whose twelve months could
    # not be made, and is still a run of the figure.
    operating = read_figure_with(
        operating_run, Figure.OPERATING_INCOME.value, FISCAL_YEAR, "operating profit"
    )
    interest = read_figure_with(
        interest_run, Figure.INTEREST_EXPENSE.value, FISCAL_YEAR, "interest expense"
    )
    return interest_covers(operating, interest)


def _whole(value: int | None) -> str:
    """Write an amount, or nothing where there is none."""
    return "" if value is None else str(value)


def _reason(period: InterestCover) -> str:
    """Say why the twelve months have no cover, with what is missing; nothing where they do."""
    found = period.verdict
    if isinstance(found, Fraction):
        return ""
    if found is NoCover.MISSING:
        return f"{found.value}: {', '.join(period.lacking)}"
    return found.value


def write_interest_covers(folder: Path, periods: Sequence[InterestCover]) -> Path:
    """Write the interest cover into a folder, one row a company's twelve months.

    Args:
        folder: The folder; it is made where it is missing.
        periods: The twelve months, in the order they are written.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / COVER_FILE
    rows: list[list[str]] = []
    for period in periods:
        found = period.verdict
        rows.append(
            [
                period.company,
                period.number,
                "" if period.first_day is None else period.first_day.isoformat(),
                period.last_day.isoformat(),
                _whole(period.operating_profit),
                _whole(period.interest),
                two_decimals(found) if isinstance(found, Fraction) else "",
                _reason(period),
            ]
        )
    write_csv(path, COVER_HEADER, rows, Poc2Error)
    return path
