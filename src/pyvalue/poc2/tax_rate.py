"""The tax rate of a fiscal year, worked out by code (ADR 0149).

The screen's first gate takes the tax off a company's operating profit with
a rate: the year's income tax divided by its pretax income. Both are figures
the agent has named the lines of (ADR 0146, 0148), so no conversation is
held on the rate: code divides the two.

- **A year may have no rate.** A loss before tax, a tax benefit on a profit
  and a tax of more than half the profit give no rate a business pays year
  after year: one year in five of the trial's companies is such a year.
  Nothing stands in for it (the author's choice of 2026-12-29): the year has
  no rate, and one reason. What a gate does with such a year is the gate's
  to decide.
- **The arithmetic is exact.** A rate is a fraction of two whole amounts,
  and is held against the limit as a fraction, so that a year exactly on the
  limit is told the same on every machine.
- **By fiscal year only**: every gate that reads the rate reads fiscal
  years.

The two figures are read back from the files of saved runs, which may be two
different runs: a figure is asked in a conversation of its own, and often in
a run of its own.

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
from pyvalue.poc2.output import FISCAL_YEAR, FigureRow, read_figure
from pyvalue.statements.figures import Figure

# The highest rate a year's own tax rate is taken at: the author's choice of
# 2026-12-29, asked between this, 100% and no limit. No large market taxes
# profits above it, so a rate above it is a one-off charge or a small profit.
MOST: Fraction = Fraction(1, 2)

# The file of the tax rates, in the folder of what code works out of
# several runs (``output.WORKED_FOLDER``).
RATE_FILE: str = "tax_rate.csv"

RATE_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "first_day",
    "last_day",
    "pretax_income",
    "income_tax",
    "rate_percent",
    "reason",
    "pretax_filing",
    "tax_filing",
)


class NoRate(StrEnum):
    """Why a fiscal year has no tax rate. Where two hold, the first here is said."""

    # The pretax income or the income tax of the year has no amount.
    MISSING = "missing"
    # The pretax income is zero or below.
    LOSS = "loss"
    # A profit before tax, and a tax below zero.
    BENEFIT = "benefit"
    # The tax is more than the limit's share of the pretax income.
    ABOVE = "above"


def tax_rate(income_tax: int | None, pretax_income: int | None) -> Fraction | NoRate:
    """Work out the tax rate of one period, or say why it has none.

    Args:
        income_tax: The income tax of the period, an expense above zero and
            a benefit below; None where it has no amount.
        pretax_income: The pretax income of the same period; None where it
            has no amount.

    Returns:
        The income tax divided by the pretax income, from zero to the limit;
        or the reason there is no rate.
    """
    if income_tax is None or pretax_income is None:
        return NoRate.MISSING
    if pretax_income <= 0:
        # Zero is here too: nothing can be divided by it, and a year without
        # a profit before tax has no rate on its profit.
        return NoRate.LOSS
    if income_tax < 0:
        return NoRate.BENEFIT
    rate = Fraction(income_tax, pretax_income)
    return NoRate.ABOVE if rate > MOST else rate


@dataclass(frozen=True, slots=True)
class YearRate:
    """The tax rate of one fiscal year of one company, and what it is made of.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        first_day: The year's first day; None where neither file gives it.
        last_day: The year's last day.
        pretax_income: The year's pretax income; None where it has no amount.
        income_tax: The year's income tax; None where it has no amount.
        verdict: The rate, or the reason the year has none.
        pretax_filing: The report the pretax income was read from.
        tax_filing: The report the income tax was read from. The two may
            differ: each figure is read from the newest report that states
            it.
    """

    company: str
    number: str
    first_day: date | None
    last_day: date
    pretax_income: int | None
    income_tax: int | None
    verdict: Fraction | NoRate
    pretax_filing: str
    tax_filing: str

    @property
    def rate(self) -> Fraction | None:
        """The rate; None where the year has none."""
        return None if isinstance(self.verdict, NoRate) else self.verdict

    @property
    def reason(self) -> NoRate | None:
        """Why the year has no rate; None where it has one."""
        return self.verdict if isinstance(self.verdict, NoRate) else None


def fiscal_years(rows: Sequence[FigureRow], what: str) -> dict[tuple[str, date], FigureRow]:
    """Return the fiscal years of a figure, by company and last day, in the order of the file.

    Args:
        rows: The rows of the figure, as a run's file gives them.
        what: The figure in plain words, for the error.

    Raises:
        Poc2Error: If the figure has one fiscal year of a company twice.
    """
    years: dict[tuple[str, date], FigureRow] = {}
    for row in rows:
        if row.period != FISCAL_YEAR:
            continue
        key = (row.number, row.last_day)
        if key in years:
            # Two amounts for one year: which is the year's cannot be told.
            raise Poc2Error(
                f"the {what} of {row.company} has the fiscal year to "
                f"{row.last_day.isoformat()} twice"
            )
        years[key] = row
    return years


def year_rates(pretax: Sequence[FigureRow], tax: Sequence[FigureRow]) -> tuple[YearRate, ...]:
    """Work out the tax rate of every fiscal year either figure has.

    A year is paired by the company's number and the year's last day. A year
    only one of the two figures has is kept, without a rate: it is said, not
    dropped.

    Args:
        pretax: The rows of pretax income, as a run's file gives them.
        tax: The rows of income tax.

    Returns:
        One row a fiscal year: the companies in the order they first come
        in, those of pretax income first, and a company's years the oldest
        first.

    Raises:
        Poc2Error: If a figure has one fiscal year of a company twice.
    """
    pretax_years = fiscal_years(pretax, "pretax income")
    tax_years = fiscal_years(tax, "income tax")
    # A dict keeps the order things were put in, so the companies stay in
    # the order of the files and the output is the same bytes every time.
    days: dict[str, set[date]] = {}
    for number, last_day in (*pretax_years, *tax_years):
        days.setdefault(number, set()).add(last_day)

    rates: list[YearRate] = []
    for number, last_days in days.items():
        for last_day in sorted(last_days):
            before = pretax_years.get((number, last_day))
            taken = tax_years.get((number, last_day))
            # One of the two has the year: its key came from one of them.
            stated = [row for row in (before, taken) if row is not None]
            pretax_income = None if before is None else before.amount
            income_tax = None if taken is None else taken.amount
            rates.append(
                YearRate(
                    stated[0].company,
                    number,
                    next((row.first_day for row in stated if row.first_day is not None), None),
                    last_day,
                    pretax_income,
                    income_tax,
                    tax_rate(income_tax, pretax_income),
                    "" if before is None else before.filing,
                    "" if taken is None else taken.filing,
                )
            )
    return tuple(rates)


def rates_of_runs(pretax_run: Path, tax_run: Path) -> tuple[YearRate, ...]:
    """Work out the tax rates from the files of two saved runs.

    Args:
        pretax_run: The folder of the run pretax income is taken from.
        tax_run: The folder of the run income tax is taken from; it may be
            the same.

    Raises:
        Poc2Error: If a file cannot be read, or holds no fiscal year: a run
            that did not ask for the figure, or a file of another form.
    """
    pretax = read_figure(pretax_run, Figure.PRETAX_INCOME.value)
    tax = read_figure(tax_run, Figure.INCOME_TAX.value)
    for rows, name, folder in ((pretax, "pretax income", pretax_run), (tax, "income tax", tax_run)):
        if not any(row.period == FISCAL_YEAR for row in rows):
            raise Poc2Error(f"the run in {folder} has no fiscal year of {name}")
    return year_rates(pretax, tax)


def percent(rate: Fraction) -> str:
    """Write a rate as a percentage with two decimals: a quarter is `25.00`.

    The rounding is done on the fraction, half to even, so no binary
    fraction comes in and the same rate is the same text everywhere. A tax
    rate is never below zero, but a return on capital can be (ADR 0150): the
    sign is written apart, so that -1.2% is `-1.20` and not the `-2.80` that
    whole division of a negative number gives.
    """
    hundredths = round(rate * 10_000)
    whole, rest = divmod(abs(hundredths), 100)
    return f"{'-' if hundredths < 0 else ''}{whole}.{rest:02d}"


def _whole(value: int | None) -> str:
    """Write an amount, or nothing where there is none."""
    return "" if value is None else str(value)


def write_rates(folder: Path, rates: Sequence[YearRate]) -> Path:
    """Write the tax rates into a folder, one row a fiscal year.

    Args:
        folder: The folder; it is made where it is missing.
        rates: The rates, in the order they are written.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / RATE_FILE
    write_csv(
        path,
        RATE_HEADER,
        [
            [
                each.company,
                each.number,
                "" if each.first_day is None else each.first_day.isoformat(),
                each.last_day.isoformat(),
                _whole(each.pretax_income),
                _whole(each.income_tax),
                "" if each.rate is None else percent(each.rate),
                "" if each.reason is None else each.reason.value,
                each.pretax_filing,
                each.tax_filing,
            ]
            for each in rates
        ],
        Poc2Error,
    )
    return path
