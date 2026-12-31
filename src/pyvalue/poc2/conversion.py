"""The cash conversion of a period, worked out by code (ADR 0158).

Gates 6 and 7 of the screen read it: whether a company's profits arrive as
cash. It is made of two figures the agent has named the lines of, each in a
run of its own, so no conversation is held here: code joins the two by
company and period and divides.

- **The conversion of a period** is its operating cash flow over its net
  income, each as the trial reads it: the cash of the operating activities
  as printed, a sold business in it, with what a company collects on
  receivables it sold added (ADR 0157, ADR 0137), over the group's net
  income, as printed (ADR 0155). A sold business is in both, so the two are
  of one basis.
- **A period without a profit has no conversion**: nothing can be divided by
  a net income of zero, and below zero the ratio would turn cash that came
  in into a conversion below zero, and cash that went out into one above.
  What a gate makes of such a period is the gate's (``pyvalue.poc2.gates``).
  It holds on the net income alone: a loss that is read is a loss whether
  the cash beside it is read or not.
- **Two kinds of period**: the fiscal years, which gate 7 reads, and the
  newest twelve months, which gate 6 reads. They are the first twelve months
  code works anything out of, and stand in one file with the years.
- **The two figures of a period cover the same days.** A cash flow of
  another stretch that ends on the same day is not the period's, and the
  period's cash is then missing.
- **The arithmetic is exact**: fractions of whole amounts, so that a period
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
from pyvalue.poc2.output import (
    FISCAL_YEAR,
    TWELVE_MONTHS,
    FigureRow,
    periods_of,
    read_figure_with,
    two_decimals,
)
from pyvalue.statements.figures import Figure

# The file of the conversions, in the folder of what code works out of
# several runs (``output.WORKED_FOLDER``).
CONVERSIONS_FILE: str = "conversions.csv"

CONVERSIONS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "period",
    "first_day",
    "last_day",
    "operating_cash_flow",
    "net_income",
    "conversion",
    "reason",
)

# The kinds of period a conversion is worked out for, in the order a
# company's rows are written in: its fiscal years, then its twelve months,
# as a run's file of a figure has them.
_KINDS: tuple[str, ...] = (FISCAL_YEAR, TWELVE_MONTHS)


class NoConversion(StrEnum):
    """Why a period has no cash conversion."""

    # An amount the ratio needs is not there: the net income, or the cash
    # beside a net income above zero.
    MISSING = "missing"
    # The net income is zero or below.
    NO_PROFIT = "no_profit"


@dataclass(frozen=True, slots=True)
class Conversion:
    """One period of one company: its cash conversion, and what it is made of.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        period: The kind of period: `fiscal_year` or `twelve_months`.
        first_day: The period's first day; None where the file gives none.
        last_day: The period's last day.
        operating_cash_flow: The period's operating cash flow; None where it
            has no amount, or where no cash flow covers the same days as the
            net income.
        net_income: The period's net income; None where it has no amount.
    """

    company: str
    number: str
    period: str
    first_day: date | None
    last_day: date
    operating_cash_flow: int | None
    net_income: int | None

    @property
    def verdict(self) -> Fraction | NoConversion:
        """The period's cash conversion, or the reason it has none."""
        if self.net_income is None:
            return NoConversion.MISSING
        if self.net_income <= 0:
            # Zero is here too: nothing is divided by it. It is said before
            # a missing cash flow (ADR 0158, decision 7): the period has no
            # profit to arrive as cash, whatever its cash was.
            return NoConversion.NO_PROFIT
        if self.operating_cash_flow is None:
            return NoConversion.MISSING
        return Fraction(self.operating_cash_flow, self.net_income)

    @property
    def lacking(self) -> tuple[str, ...]:
        """Name each of the two figures that has no amount."""
        parts = (
            ("operating cash flow", self.operating_cash_flow),
            ("net income", self.net_income),
        )
        return tuple(name for name, amount in parts if amount is None)


def conversions(
    net_income: Sequence[FigureRow], cash: Sequence[FigureRow]
) -> tuple[Conversion, ...]:
    """Join the two figures by company, kind of period and last day.

    The periods are those of net income, as gate 10 reads its years
    (``gates.net_income_of_run``): the gates ask what became of a profit,
    and one run of net income then gives gates 6, 7 and 10 the same
    companies and years. A period the cash flow lacks is left without an
    amount: it is said, not dropped.

    Args:
        net_income: The rows of net income, as a run's file gives them.
        cash: The rows of operating cash flow.

    Returns:
        One row a fiscal year and one for the twelve months: the companies
        in the order they first come in, a company's fiscal years the
        oldest first, and its twelve months after them.

    Raises:
        Poc2Error: If a figure has one period of a company twice.
    """
    found: dict[str, list[Conversion]] = {}
    for kind in _KINDS:
        earned = periods_of(net_income, kind, "net income")
        beside = periods_of(cash, kind, "operating cash flow")
        for (number, last_day), row in earned.items():
            flow = beside.get((number, last_day))
            if flow is not None and flow.first_day != row.first_day:
                # A period is told by its last day, but a stub year and a
                # full one can end on the same day: only a cash flow of the
                # same days is held against the net income.
                flow = None
            # A dict keeps the order things were put in, so the companies
            # stay in the order of the file and the output is the same
            # bytes every time.
            found.setdefault(number, []).append(
                Conversion(
                    row.company,
                    number,
                    kind,
                    row.first_day,
                    row.last_day,
                    None if flow is None else flow.amount,
                    row.amount,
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


def conversions_of_runs(net_income_run: Path, cash_run: Path) -> tuple[Conversion, ...]:
    """Work out the cash conversion of every period from the files of two saved runs.

    Args:
        net_income_run: The folder of the run net income is taken from.
        cash_run: The folder of the run operating cash flow is taken from.
            It may be the same folder.

    Raises:
        Poc2Error: If a file cannot be read, or holds no fiscal year: a run
            that did not ask for the figure.
    """
    # Each file is read whole and judged before the next, in this order, so
    # that the same fault gives the same message every time.
    net_income = read_figure_with(
        net_income_run, Figure.NET_INCOME.value, FISCAL_YEAR, "net income"
    )
    cash = read_figure_with(
        cash_run, Figure.OPERATING_CASH_FLOW.value, FISCAL_YEAR, "operating cash flow"
    )
    return conversions(net_income, cash)


def _whole(value: int | None) -> str:
    """Write an amount, or nothing where there is none."""
    return "" if value is None else str(value)


def _reason(period: Conversion) -> str:
    """Say why a period has no conversion, with what is missing; nothing where it has one."""
    found = period.verdict
    if isinstance(found, Fraction):
        return ""
    if found is NoConversion.MISSING:
        return f"{found.value}: {', '.join(period.lacking)}"
    return found.value


def write_conversions(folder: Path, periods: Sequence[Conversion]) -> Path:
    """Write the conversions into a folder, one row a period.

    Args:
        folder: The folder; it is made where it is missing.
        periods: The periods, in the order they are written.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / CONVERSIONS_FILE
    rows: list[list[str]] = []
    for period in periods:
        found = period.verdict
        rows.append(
            [
                period.company,
                period.number,
                period.period,
                "" if period.first_day is None else period.first_day.isoformat(),
                period.last_day.isoformat(),
                _whole(period.operating_cash_flow),
                _whole(period.net_income),
                two_decimals(found) if isinstance(found, Fraction) else "",
                _reason(period),
            ]
        )
    write_csv(path, CONVERSIONS_HEADER, rows, Poc2Error)
    return path
