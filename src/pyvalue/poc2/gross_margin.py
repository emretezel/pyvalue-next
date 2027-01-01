"""The gross margin of a period, and the operating margin in its place (ADR 0167).

Gates 3 and 4 of the screen read it: the margin of the newest twelve months,
and the spread of the margins of ten fiscal years. It is made of three
figures the agent has named the lines of, each in a run of its own, so no
conversation is held here: code joins them by company and period and divides.

- **The gross margin of a period** is its revenue (ADR 0153) less its cost
  of revenue (ADR 0165), over its revenue.
- **A period answered 'none' has no gross margin**: the agent says that no
  gross profit can be read for it, as for a payment network, a utility or a
  carrier. It is read by its operating margin, operating profit (ADR 0145)
  over revenue, against the same limits (ADR 0083). A run's file writes
  such a period with the state `none` and the amount 0: the state is read
  here, and never that amount, which would make a margin of 100%.
- **The twelve months are 'none' where a quarter of the cost that ends
  inside them is.** Code makes no twelve months of quarters without an
  amount, so the file has no such row to say it.
- **The periods are those of revenue**: every margin is of a revenue, and a
  company needs no operating profit for its gross margin. A cost or a
  profit of other days that end on the same day is not the period's.
- **The arithmetic is exact**: fractions of whole amounts.

Which of the two margins a gate reads, where some of its years are 'none'
and others are not, is the gate's (``pyvalue.poc2.margin_gates``, ADR 0100).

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
from pyvalue.poc2.margins import NoMargin, margin_of
from pyvalue.poc2.output import (
    FISCAL_YEAR,
    QUARTER,
    TWELVE_MONTHS,
    FigureRow,
    periods_of,
    read_figure_with,
)
from pyvalue.poc2.reading import DayState
from pyvalue.poc2.tax_rate import percent
from pyvalue.statements.figures import Figure

# The file of the gross margins, in the folder of what code works out of
# several runs (``output.WORKED_FOLDER``).
GROSS_MARGINS_FILE: str = "gross_margins.csv"

GROSS_MARGINS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "period",
    "first_day",
    "last_day",
    "revenue",
    "cost_of_revenue",
    "gross_margin_percent",
    "operating_profit",
    "operating_margin_percent",
    "reads",
    "reason",
)

# The kinds of period a margin is worked out for, in the order a company's
# rows are written in: its fiscal years, then its twelve months.
_KINDS: tuple[str, ...] = (FISCAL_YEAR, TWELVE_MONTHS)


class Measure(StrEnum):
    """Which margin is read of a period."""

    # Revenue less cost of revenue, over revenue.
    GROSS = "gross"
    # Operating profit over revenue: no gross profit can be read.
    OPERATING = "operating"


@dataclass(frozen=True, slots=True)
class GrossMargin:
    """One period of one company: its two margins, and what they are made of.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        period: The kind of period: `fiscal_year` or `twelve_months`.
        first_day: The period's first day; None where the file gives none.
        last_day: The period's last day.
        revenue: The period's revenue; None where it has no amount.
        cost: The period's cost of revenue; None where it has no amount,
            where no cost covers the same days as the revenue, and where
            the answer is 'none'.
        no_cost: Whether the answer says that no cost of revenue can be
            read for the period, in whole or for a quarter of it.
        operating_profit: The period's operating profit; None where it has
            no amount, or where none covers the same days as the revenue.
    """

    company: str
    number: str
    period: str
    first_day: date | None
    last_day: date
    revenue: int | None
    cost: int | None
    no_cost: bool
    operating_profit: int | None

    @property
    def measure(self) -> Measure:
        """The margin that is read of the period by itself."""
        return Measure.OPERATING if self.no_cost else Measure.GROSS

    def margin(self, measure: Measure) -> Fraction | NoMargin:
        """Return one of the period's two margins, or the reason it has none.

        Args:
            measure: Which margin.
        """
        if measure is Measure.OPERATING:
            return margin_of(self.operating_profit, self.revenue)
        if self.revenue is None or self.cost is None:
            return NoMargin.MISSING
        return margin_of(self.revenue - self.cost, self.revenue)

    def lacking(self, measure: Measure) -> tuple[str, ...]:
        """Name each figure of one of the two margins that has no amount.

        Args:
            measure: Which margin.
        """
        beside = (
            ("operating profit", self.operating_profit)
            if measure is Measure.OPERATING
            else ("cost of revenue", self.cost)
        )
        return tuple(name for name, amount in (("revenue", self.revenue), beside) if amount is None)


def _of_the_same_days(sold: FigureRow, beside: FigureRow | None) -> FigureRow | None:
    """Return a row of another figure where it covers the days of a revenue's period.

    A period is told by its last day, but a stub year and a full one can
    end on the same day. A row without a first day says nothing of another
    stretch: a period answered 'none' is written so.
    """
    if beside is None or beside.first_day is None or beside.first_day == sold.first_day:
        return beside
    return None


def _said_none_inside(sold: FigureRow, quarters: Sequence[FigureRow]) -> bool:
    """Say whether a quarter of the cost that ends inside a revenue's period is 'none'.

    Args:
        sold: The period of revenue; its first day has to be known.
        quarters: The company's quarters of cost of revenue.
    """
    first = sold.first_day
    if first is None:
        return False
    return any(
        quarter.state == DayState.NONE.value and first < quarter.last_day <= sold.last_day
        for quarter in quarters
    )


def gross_margins(
    revenue: Sequence[FigureRow], cost: Sequence[FigureRow], operating: Sequence[FigureRow]
) -> tuple[GrossMargin, ...]:
    """Join the three figures by company, kind of period and last day.

    A period the cost or the operating profit lacks is left without that
    amount: it is said, not dropped.

    Args:
        revenue: The rows of revenue, as a run's file gives them.
        cost: The rows of cost of revenue.
        operating: The rows of operating profit.

    Returns:
        One row a fiscal year and one for the twelve months of revenue: the
        companies in the order they first come in, a company's fiscal years
        the oldest first, and its twelve months after them.

    Raises:
        Poc2Error: If a figure has one period of a company twice.
    """
    quarters: dict[str, list[FigureRow]] = {}
    for row in cost:
        if row.period == QUARTER:
            quarters.setdefault(row.number, []).append(row)

    found: dict[str, list[GrossMargin]] = {}
    for kind in _KINDS:
        sold = periods_of(revenue, kind, "revenue")
        taken_off = periods_of(cost, kind, "cost of revenue")
        earned = periods_of(operating, kind, "operating profit")
        for key, row in sold.items():
            number, _ = key
            costed = _of_the_same_days(row, taken_off.get(key))
            profit = _of_the_same_days(row, earned.get(key))
            if costed is not None:
                no_cost = costed.state == DayState.NONE.value
            else:
                # No row of the cost for the period: twelve months that
                # could not be made. They are 'none' where a quarter is.
                no_cost = kind == TWELVE_MONTHS and _said_none_inside(row, quarters.get(number, ()))
            # A dict keeps the order things were put in, so the companies
            # stay in the order of the file and the output is the same
            # bytes every time.
            found.setdefault(number, []).append(
                GrossMargin(
                    row.company,
                    number,
                    kind,
                    row.first_day,
                    row.last_day,
                    row.amount,
                    # The amount of a 'none' period is a 0 that stands for
                    # nothing: it is never read.
                    None if costed is None or no_cost else costed.amount,
                    no_cost,
                    None if profit is None else profit.amount,
                )
            )
    # The fiscal years were put in first, so a company that is first met in
    # its twelve months comes after those that have a year. Within a
    # company: the kinds in their order, and the periods the oldest first.
    return tuple(
        each
        for periods in found.values()
        for each in sorted(periods, key=lambda each: (_KINDS.index(each.period), each.last_day))
    )


def gross_margins_of_runs(
    revenue_run: Path, cost_run: Path, operating_run: Path
) -> tuple[GrossMargin, ...]:
    """Work out the two margins of every period from the files of three saved runs.

    Args:
        revenue_run: The folder of the run revenue is taken from.
        cost_run: The folder of the run cost of revenue is taken from.
        operating_run: The folder of the run operating profit is taken
            from. Any two may be the same folder.

    Raises:
        Poc2Error: If a file cannot be read, or holds no fiscal year: a run
            that did not ask for the figure.
    """
    # Each file is read whole and judged before the next, in this order, so
    # that the same fault gives the same message every time.
    revenue = read_figure_with(revenue_run, Figure.REVENUE.value, FISCAL_YEAR, "revenue")
    cost = read_figure_with(cost_run, Figure.COST_OF_REVENUE.value, FISCAL_YEAR, "cost of revenue")
    operating = read_figure_with(
        operating_run, Figure.OPERATING_INCOME.value, FISCAL_YEAR, "operating profit"
    )
    return gross_margins(revenue, cost, operating)


def _whole(value: int | None) -> str:
    """Write an amount, or nothing where there is none."""
    return "" if value is None else str(value)


def _percent(found: Fraction | NoMargin) -> str:
    """Write a margin as a percentage, or nothing where there is none."""
    return percent(found) if isinstance(found, Fraction) else ""


def _reason(period: GrossMargin) -> str:
    """Say why the margin read of a period has no value, with what is missing."""
    found = period.margin(period.measure)
    if isinstance(found, Fraction):
        return ""
    if found is NoMargin.MISSING:
        return f"{found.value}: {', '.join(period.lacking(period.measure))}"
    return found.value


def write_gross_margins(folder: Path, periods: Sequence[GrossMargin]) -> Path:
    """Write the gross margins into a folder, one row a period.

    The cost of a 'none' period is written as `none`, so that a reader of
    the file does not take an empty cell for a missing amount.

    Args:
        folder: The folder; it is made where it is missing.
        periods: The periods, in the order they are written.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / GROSS_MARGINS_FILE
    write_csv(
        path,
        GROSS_MARGINS_HEADER,
        [
            [
                each.company,
                each.number,
                each.period,
                "" if each.first_day is None else each.first_day.isoformat(),
                each.last_day.isoformat(),
                _whole(each.revenue),
                DayState.NONE.value if each.no_cost else _whole(each.cost),
                _percent(each.margin(Measure.GROSS)),
                _whole(each.operating_profit),
                _percent(each.margin(Measure.OPERATING)),
                each.measure.value,
                _reason(each),
            ]
            for each in periods
        ],
        Poc2Error,
    )
    return path
