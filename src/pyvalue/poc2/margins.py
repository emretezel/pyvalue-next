"""The operating margin of a fiscal year, worked out by code (ADR 0154).

Gate 5 of the screen reads it: the lowest margin of seven fiscal years. It is
made of two figures the agent has named the lines of, each in a run of its
own, so no conversation is held here: code joins the two by company and
fiscal year and divides.

- **The margin of a year** is its operating profit over its revenue, each as
  the trial reads it: the operating line a company prints, or its pretax
  income with the interest taken back out (ADR 0145), over the total its
  income statement takes its costs off (ADR 0153). A lending arm's income is
  in both, so the two are of one basis.
- **A year without revenue has no margin**: nothing can be divided by a
  revenue of zero, and below zero the ratio would turn a loss into a margin
  above zero. What a gate makes of such a year is the gate's
  (``pyvalue.poc2.margin_gates``).
- **The two figures of a year cover the same days.** A revenue of another
  stretch that ends on the same day is not the year's, and the year's
  revenue is then missing.
- **The arithmetic is exact**: fractions of whole amounts, so that a year
  exactly on a limit is told the same on every machine.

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
from pyvalue.poc2.output import FISCAL_YEAR, FigureRow, read_figure_with
from pyvalue.poc2.tax_rate import fiscal_years, percent
from pyvalue.statements.figures import Figure

# The file of the margins, in the folder of what code works out of several
# runs (``output.WORKED_FOLDER``).
MARGINS_FILE: str = "margins.csv"

MARGINS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "first_day",
    "last_day",
    "operating_profit",
    "revenue",
    "margin_percent",
    "reason",
)


class NoMargin(StrEnum):
    """Why a period has no margin. Where both hold, the first is said."""

    # One of the two figures has no amount.
    MISSING = "missing"
    # The revenue is zero or below.
    NO_REVENUE = "no_revenue"


def margin_of(kept: int | None, revenue: int | None) -> Fraction | NoMargin:
    """Divide what a period kept of its revenue by that revenue, or say why it cannot be.

    The one rule of every margin the gates read: the operating margin of
    gate 5, and the gross margin of gates 3 and 4 with the operating margin
    in its place (``pyvalue.poc2.gross_margin``).

    Args:
        kept: What is held against the revenue: the operating profit, or the
            revenue less the cost of revenue; None where it has no amount.
        revenue: The period's revenue; None where it has no amount.

    Returns:
        The margin as an exact fraction, or the reason there is none.
    """
    if kept is None or revenue is None:
        return NoMargin.MISSING
    if revenue <= 0:
        # Zero is here too: nothing is divided by it. Below zero a loss
        # over the revenue would come out as a margin above zero.
        return NoMargin.NO_REVENUE
    return Fraction(kept, revenue)


@dataclass(frozen=True, slots=True)
class YearMargin:
    """One fiscal year of one company: its operating margin, and what it is made of.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        first_day: The year's first day; None where the file gives none.
        last_day: The year's last day.
        operating_profit: The year's operating profit; None where it has no
            amount.
        revenue: The year's revenue; None where it has no amount, or where
            no revenue covers the same days as the profit.
    """

    company: str
    number: str
    first_day: date | None
    last_day: date
    operating_profit: int | None
    revenue: int | None

    @property
    def verdict(self) -> Fraction | NoMargin:
        """The year's operating margin, or the reason it has none."""
        return margin_of(self.operating_profit, self.revenue)

    @property
    def lacking(self) -> tuple[str, ...]:
        """Name each of the two figures that has no amount."""
        parts = (("operating profit", self.operating_profit), ("revenue", self.revenue))
        return tuple(name for name, amount in parts if amount is None)


def year_margins(
    operating: Sequence[FigureRow], revenue: Sequence[FigureRow]
) -> tuple[YearMargin, ...]:
    """Join the two figures by company and fiscal year.

    The years are those of operating profit, as for the return on capital
    (``returns.year_returns``): a gate reads a year for its profit, and one
    run of operating profit then gives every gate the same companies and
    years. A year revenue lacks is left without an amount: it is said, not
    dropped.

    Args:
        operating: The rows of operating profit, as a run's file gives them.
        revenue: The rows of revenue.

    Returns:
        One row a fiscal year: the companies in the order they first come
        in, and a company's years the oldest first.

    Raises:
        Poc2Error: If a figure has one fiscal year of a company twice.
    """
    years = fiscal_years(operating, "operating profit")
    sold = fiscal_years(revenue, "revenue")

    # A dict keeps the order things were put in, so the companies stay in
    # the order of the file and the output is the same bytes every time.
    of_company: dict[str, list[FigureRow]] = {}
    for row in years.values():
        of_company.setdefault(row.number, []).append(row)

    found: list[YearMargin] = []
    for number, rows in of_company.items():
        for row in sorted(rows, key=lambda each: each.last_day):
            beside = sold.get((number, row.last_day))
            if beside is not None and beside.first_day != row.first_day:
                # A year is told by its last day, but a stub year and a full
                # one can end on the same day: only a revenue of the same
                # days is held against the profit.
                beside = None
            found.append(
                YearMargin(
                    row.company,
                    number,
                    row.first_day,
                    row.last_day,
                    row.amount,
                    None if beside is None else beside.amount,
                )
            )
    return tuple(found)


def margins_of_runs(operating_run: Path, revenue_run: Path) -> tuple[YearMargin, ...]:
    """Work out the margin of every fiscal year from the files of two saved runs.

    Args:
        operating_run: The folder of the run operating profit is taken from.
        revenue_run: The folder of the run revenue is taken from. It may be
            the same folder.

    Raises:
        Poc2Error: If a file cannot be read, or holds no fiscal year: a run
            that did not ask for the figure.
    """
    # Each file is read whole and judged before the next, in this order, so
    # that the same fault gives the same message every time.
    operating = read_figure_with(
        operating_run, Figure.OPERATING_INCOME.value, FISCAL_YEAR, "operating profit"
    )
    revenue = read_figure_with(revenue_run, Figure.REVENUE.value, FISCAL_YEAR, "revenue")
    return year_margins(operating, revenue)


def _whole(value: int | None) -> str:
    """Write an amount, or nothing where there is none."""
    return "" if value is None else str(value)


def _reason(year: YearMargin) -> str:
    """Say why a year has no margin, with what is missing; nothing where it has one."""
    found = year.verdict
    if isinstance(found, Fraction):
        return ""
    if found is NoMargin.MISSING:
        return f"{found.value}: {', '.join(year.lacking)}"
    return found.value


def write_margins(folder: Path, years: Sequence[YearMargin]) -> Path:
    """Write the margins into a folder, one row a fiscal year.

    Args:
        folder: The folder; it is made where it is missing.
        years: The years, in the order they are written.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / MARGINS_FILE
    rows: list[list[str]] = []
    for year in years:
        found = year.verdict
        rows.append(
            [
                year.company,
                year.number,
                "" if year.first_day is None else year.first_day.isoformat(),
                year.last_day.isoformat(),
                _whole(year.operating_profit),
                _whole(year.revenue),
                percent(found) if isinstance(found, Fraction) else "",
                _reason(year),
            ]
        )
    write_csv(path, MARGINS_HEADER, rows, Poc2Error)
    return path
