"""The leverage of a company's newest twelve months, worked out by code (ADR 0160).

Gate 8 of the screen reads it: whether the debt is small against what the
business earns. It is made of four figures the agent has named the lines of,
each in a run of its own, so no conversation is held here: code joins the
four by company, period and day, and divides.

- **The leverage** is the net debt over the earnings. The net debt is total
  debt less cash on the last day of the twelve months, each as the trial
  reads it: financing obligations in the debt and leases out (ADR 0141,
  ADR 0142), cash with short-term investments and long-term marketable
  securities (ADR 0143). The earnings are the operating profit of the
  twelve months (ADR 0145) plus their depreciation and amortisation, of
  property and of intangible assets (ADR 0159).
- **A company whose cash is at or above its debt has no leverage**, whatever
  it earns (the author's choice of 2026-12-31): there is no net debt to
  hold against anything, and nothing is divided. With earnings below zero
  the ratio would come out above zero, as if such a company owed something.
  It is said before a missing operating profit or depreciation: neither is
  needed to say it.
- **A company with net debt and earnings of zero or below has none
  either**: nothing can be divided by zero, and below zero the ratio would
  turn a debt into a leverage below zero. What a gate makes of the two is
  the gate's (``pyvalue.poc2.gates``).
- **The periods are the twelve months of operating profit.** The
  depreciation of a stretch of other days that ends on the same day is not
  the period's, and is then missing; the balances are those of the period's
  last day.
- **The arithmetic is exact**: fractions of whole amounts, so that a company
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
    DAY,
    FISCAL_YEAR,
    TWELVE_MONTHS,
    FigureRow,
    days_of,
    periods_of,
    read_figure_with,
    two_decimals,
)
from pyvalue.statements.figures import Figure

# The file of the leverage, in the folder of what code works out of several
# runs (``output.WORKED_FOLDER``).
LEVERAGE_FILE: str = "leverage.csv"

LEVERAGE_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "first_day",
    "last_day",
    "total_debt",
    "cash",
    "net_debt",
    "operating_profit",
    "depreciation_amortization",
    "earnings",
    "leverage",
    "reason",
)


class NoLeverage(StrEnum):
    """Why a company's twelve months have no leverage. Where two hold, the first is said."""

    # The cash is at or above the debt.
    NO_NET_DEBT = "no_net_debt"
    # An amount the ratio needs is not there.
    MISSING = "missing"
    # The net debt is above zero, and the earnings are zero or below.
    NO_EARNINGS = "no_earnings"


@dataclass(frozen=True, slots=True)
class Leverage:
    """The twelve months of one company: its leverage, and what it is made of.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        first_day: The first day of the twelve months; None where the file
            gives none.
        last_day: Their last day, which is the day of the two balances.
        debt: The total debt on the last day; None where it has no amount.
        cash: The cash on the last day, as the trial reads it (ADR 0143).
        operating_profit: The operating profit of the twelve months.
        depreciation: Their depreciation and amortisation; None where it
            has no amount, or where none covers the same days as the
            operating profit.
    """

    company: str
    number: str
    first_day: date | None
    last_day: date
    debt: int | None
    cash: int | None
    operating_profit: int | None
    depreciation: int | None

    @property
    def net_debt(self) -> int | None:
        """Debt less cash; None where one of the two has no amount."""
        if self.debt is None or self.cash is None:
            return None
        return self.debt - self.cash

    @property
    def earnings(self) -> int | None:
        """Operating profit plus depreciation and amortisation; None where one has no amount."""
        if self.operating_profit is None or self.depreciation is None:
            return None
        return self.operating_profit + self.depreciation

    @property
    def verdict(self) -> Fraction | NoLeverage:
        """The leverage of the twelve months, or the reason they have none."""
        owed, earned = self.net_debt, self.earnings
        if owed is not None and owed <= 0:
            # ADR 0160, decision 2. Zero is here too: a company that owes
            # exactly its cash has nothing to hold against its earnings.
            # Said whether the earnings are read or not (decision 6).
            return NoLeverage.NO_NET_DEBT
        if owed is None or earned is None:
            return NoLeverage.MISSING
        if earned <= 0:
            # Zero is here too: nothing is divided by it.
            return NoLeverage.NO_EARNINGS
        return Fraction(owed, earned)

    @property
    def lacking(self) -> tuple[str, ...]:
        """Name each of the four figures that has no amount, a balance with its day."""
        day = self.last_day.isoformat()
        parts = (
            (f"total debt on {day}", self.debt),
            (f"cash on {day}", self.cash),
            ("operating profit", self.operating_profit),
            ("depreciation and amortisation", self.depreciation),
        )
        return tuple(name for name, amount in parts if amount is None)


def leverages(
    operating: Sequence[FigureRow],
    depreciation: Sequence[FigureRow],
    debt: Sequence[FigureRow],
    cash: Sequence[FigureRow],
) -> tuple[Leverage, ...]:
    """Join the four figures by company, twelve months and last day.

    The periods are the twelve months of operating profit: the gate asks
    what the debt stands against, and the same run gives gates 1, 2, 5 and
    13 their companies. A figure that lacks the period, or the day, is left
    without an amount: it is said, not dropped.

    Args:
        operating: The rows of operating profit, as a run's file gives them.
        depreciation: The rows of depreciation and amortisation.
        debt: The rows of total debt, a balance on every wanted day.
        cash: The rows of cash.

    Returns:
        One row for each twelve months of operating profit: the companies
        in the order they first come in, and a company's twelve months the
        oldest first. A run's file holds one a company, the newest.

    Raises:
        Poc2Error: If a figure has one twelve months, or one day, of a
            company twice.
    """
    earned = periods_of(operating, TWELVE_MONTHS, "operating profit")
    added_back = periods_of(depreciation, TWELVE_MONTHS, "depreciation and amortisation")
    owed = days_of(debt, "total debt")
    held = days_of(cash, "cash")

    # A dict keeps the order things were put in, so the companies stay in
    # the order of the file and the output is the same bytes every time.
    found: dict[str, list[Leverage]] = {}
    for (number, last_day), row in earned.items():
        beside = added_back.get((number, last_day))
        if beside is not None and beside.first_day != row.first_day:
            # A period is told by its last day, but two stretches can end on
            # the same day: only a depreciation of the same days is added to
            # the operating profit.
            beside = None
        found.setdefault(number, []).append(
            Leverage(
                row.company,
                number,
                row.first_day,
                last_day,
                owed.get((number, last_day)),
                held.get((number, last_day)),
                row.amount,
                None if beside is None else beside.amount,
            )
        )
    return tuple(
        each
        for periods in found.values()
        for each in sorted(periods, key=lambda each: each.last_day)
    )


def leverages_of_runs(
    operating_run: Path, depreciation_run: Path, debt_run: Path, cash_run: Path
) -> tuple[Leverage, ...]:
    """Work out the leverage of every company from the files of four saved runs.

    Args:
        operating_run: The folder of the run operating profit is taken from.
        depreciation_run: The folder of the run depreciation and
            amortisation is taken from.
        debt_run: The folder of the run total debt is taken from.
        cash_run: The folder of the run cash is taken from. Any two may be
            the same folder.

    Raises:
        Poc2Error: If a file cannot be read, or holds nothing of the kind it
            should: a run that did not ask for the figure, a file of days
            where one of periods is meant, or the other way round.
    """
    # Each file is read whole and judged before the next, in this order, so
    # that the same fault gives the same message every time. A file of
    # periods is told by its fiscal years: a run may hold companies whose
    # twelve months could not be made, and is still a run of the figure.
    wanted = (
        (operating_run, Figure.OPERATING_INCOME, FISCAL_YEAR, "operating profit"),
        (
            depreciation_run,
            Figure.DEPRECIATION_AMORTIZATION,
            FISCAL_YEAR,
            "depreciation and amortisation",
        ),
        (debt_run, Figure.TOTAL_DEBT, DAY, "total debt"),
        (cash_run, Figure.CASH, DAY, "cash"),
    )
    operating, depreciation, debt, cash = (
        read_figure_with(folder, figure.value, kind, name) for folder, figure, kind, name in wanted
    )
    return leverages(operating, depreciation, debt, cash)


def _whole(value: int | None) -> str:
    """Write an amount, or nothing where there is none."""
    return "" if value is None else str(value)


def _reason(period: Leverage) -> str:
    """Say why the twelve months have no leverage, with what is missing; nothing where they do."""
    found = period.verdict
    if isinstance(found, Fraction):
        return ""
    if found is NoLeverage.MISSING:
        return f"{found.value}: {', '.join(period.lacking)}"
    return found.value


def write_leverages(folder: Path, periods: Sequence[Leverage]) -> Path:
    """Write the leverage into a folder, one row a company's twelve months.

    Args:
        folder: The folder; it is made where it is missing.
        periods: The twelve months, in the order they are written.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / LEVERAGE_FILE
    rows: list[list[str]] = []
    for period in periods:
        found = period.verdict
        rows.append(
            [
                period.company,
                period.number,
                "" if period.first_day is None else period.first_day.isoformat(),
                period.last_day.isoformat(),
                _whole(period.debt),
                _whole(period.cash),
                _whole(period.net_debt),
                _whole(period.operating_profit),
                _whole(period.depreciation),
                _whole(period.earnings),
                two_decimals(found) if isinstance(found, Fraction) else "",
                _reason(period),
            ]
        )
    write_csv(path, LEVERAGE_HEADER, rows, Poc2Error)
    return path
