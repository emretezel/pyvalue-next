"""The return on capital of a fiscal year, worked out by code (ADR 0150).

Three gates of the screen read it: how many years it is above 12%, its worst
year, and the return on the capital added in five years. It is made of six
figures the agent has named the lines of, each in a run of its own, so no
conversation is held here: code joins the six by company and fiscal year and
divides.

- **The return of a year** is its operating profit after tax over the
  average of the invested capital at its two ends: on its last day, and on
  the day before its first.
- **Invested capital** is debt plus equity less cash, read as it is, also
  where equity is negative: a company that bought back more than it ever
  earned has less capital in the business, and the figure says so.
- **A year always gets a tax rate where its two figures have an amount**
  (the author's rule of 2026-12-29). Its own where it has one (ADR 0149). A
  loss before tax or a tax benefit is read at 0%: no tax was paid on the
  operating profit. A tax above half the pretax income is read at 50%, the
  highest rate a year's own can be: it is a one-off charge, and the cap
  keeps it from reading higher than any rate a business pays.
- **A year on no capital has no return**: nothing can be divided by an
  average of zero or below. What a gate makes of such a year is the gate's
  (``pyvalue.poc2.gates``).
- **The arithmetic is exact**: fractions of whole amounts, so that a year
  exactly on a limit is told the same on every machine.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from fractions import Fraction
from pathlib import Path

from pyvalue.csv_file import write_csv
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import DAY, FISCAL_YEAR, FigureRow, read_figure
from pyvalue.poc2.tax_rate import MOST, NoRate, fiscal_years, percent, tax_rate
from pyvalue.statements.figures import Figure

# The rate a gate reads for a year that has none of its own, by the reason
# it has none (ADR 0150, decision 1). A year whose figures are missing is not
# here: it has no rate to read.
_RATE_WITHOUT_ITS_OWN: dict[NoRate, Fraction] = {
    NoRate.LOSS: Fraction(0),
    NoRate.BENEFIT: Fraction(0),
    NoRate.ABOVE: MOST,
}

# The file of the returns, in the folder of what code works out of several
# runs (``output.WORKED_FOLDER``).
RETURNS_FILE: str = "returns.csv"

RETURNS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "first_day",
    "last_day",
    "operating_profit",
    "tax_rate_percent",
    "no_rate",
    "rate_read_percent",
    "after_tax_profit",
    "opening_day",
    "opening_debt",
    "opening_equity",
    "opening_cash",
    "opening_capital",
    "closing_debt",
    "closing_equity",
    "closing_cash",
    "closing_capital",
    "return_percent",
    "reason",
)


class NoReturn(StrEnum):
    """Why a fiscal year has no return on capital. Where both hold, the first is said."""

    # A figure the return is made of has no amount.
    MISSING = "missing"
    # The average invested capital is zero or below.
    NO_CAPITAL = "no_capital"


def rate_read(own: Fraction | NoRate) -> Fraction | None:
    """Give the tax rate a gate reads for a year (ADR 0150, decision 1).

    Args:
        own: The year's own tax rate, or the reason it has none
            (``tax_rate.tax_rate``).

    Returns:
        The year's own rate; 0 for a loss before tax or a tax benefit; a
        half for a tax above half the pretax income; None where one of the
        two figures has no amount.
    """
    if isinstance(own, NoRate):
        return _RATE_WITHOUT_ITS_OWN.get(own)
    return own


@dataclass(frozen=True, slots=True)
class Capital:
    """What is invested in a company on one day, and what it is made of.

    Attributes:
        day: The day: the last day of a fiscal year.
        debt: The total debt on the day; None where it has no amount.
        equity: The total equity on the day.
        cash: The cash on the day, as the trial reads it (ADR 0143).
    """

    day: date
    debt: int | None
    equity: int | None
    cash: int | None

    @property
    def invested(self) -> int | None:
        """Debt plus equity less cash; None where one of the three has no amount."""
        if self.debt is None or self.equity is None or self.cash is None:
            return None
        return self.debt + self.equity - self.cash

    @property
    def lacking(self) -> tuple[str, ...]:
        """Name each of the three that has no amount, with the day."""
        parts = (("total debt", self.debt), ("equity", self.equity), ("cash", self.cash))
        return tuple(
            f"{name} on {self.day.isoformat()}" for name, amount in parts if amount is None
        )


@dataclass(frozen=True, slots=True)
class YearReturn:
    """One fiscal year of one company: its return on capital, and what it is made of.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        first_day: The year's first day; None where the file gives none.
        last_day: The year's last day.
        operating_profit: The year's operating profit; None where it has no
            amount.
        pretax_income: The year's pretax income.
        income_tax: The year's income tax.
        opening: The capital on the day before the year's first; None where
            the year's first day is not known.
        closing: The capital on the year's last day.
    """

    company: str
    number: str
    first_day: date | None
    last_day: date
    operating_profit: int | None
    pretax_income: int | None
    income_tax: int | None
    opening: Capital | None
    closing: Capital

    @property
    def tax(self) -> Fraction | NoRate:
        """The year's own tax rate, or the reason it has none (ADR 0149)."""
        return tax_rate(self.income_tax, self.pretax_income)

    @property
    def rate(self) -> Fraction | None:
        """The tax rate a gate reads for the year; None where a figure of it is missing."""
        return rate_read(self.tax)

    @property
    def after_tax(self) -> Fraction | None:
        """The operating profit less the tax on it; None where it cannot be worked out."""
        rate = self.rate
        if self.operating_profit is None or rate is None:
            return None
        return self.operating_profit * (1 - rate)

    @property
    def average_capital(self) -> Fraction | None:
        """The average of the invested capital at the year's two ends."""
        opening = None if self.opening is None else self.opening.invested
        closing = self.closing.invested
        if opening is None or closing is None:
            return None
        return Fraction(opening + closing, 2)

    @property
    def verdict(self) -> Fraction | NoReturn:
        """The year's return on capital, or the reason it has none."""
        after_tax, capital = self.after_tax, self.average_capital
        if after_tax is None or capital is None:
            return NoReturn.MISSING
        if capital <= 0:
            # Zero is here too: nothing is divided by it. Below zero the
            # ratio would turn a profit into a negative return.
            return NoReturn.NO_CAPITAL
        return after_tax / capital

    @property
    def lacking_profit(self) -> tuple[str, ...]:
        """Name each figure of the after-tax operating profit that has no amount."""
        parts = (
            ("operating profit", self.operating_profit),
            ("pretax income", self.pretax_income),
            ("income tax", self.income_tax),
        )
        return tuple(name for name, amount in parts if amount is None)

    @property
    def lacking(self) -> tuple[str, ...]:
        """Name everything the return is made of that has no amount."""
        opening = ("the year's first day",) if self.opening is None else self.opening.lacking
        return self.lacking_profit + opening + self.closing.lacking


def _days(rows: Sequence[FigureRow], what: str) -> dict[tuple[str, date], int | None]:
    """Return the amounts of a balance, by company and day."""
    days: dict[tuple[str, date], int | None] = {}
    for row in rows:
        if row.period != DAY:
            continue
        key = (row.number, row.last_day)
        if key in days:
            # Two amounts for one day: which is the day's cannot be told.
            raise Poc2Error(f"the {what} of {row.company} has {row.last_day.isoformat()} twice")
        days[key] = row.amount
    return days


def year_returns(
    operating: Sequence[FigureRow],
    pretax: Sequence[FigureRow],
    tax: Sequence[FigureRow],
    debt: Sequence[FigureRow],
    cash: Sequence[FigureRow],
    equity: Sequence[FigureRow],
) -> tuple[YearReturn, ...]:
    """Join the six figures by company and fiscal year.

    The years are those of operating profit: a gate reads a year for its
    profit, and a year no report gives a profit for is no year of the
    company. A figure that lacks the year, or the day, is left without an
    amount: it is said, not dropped.

    Args:
        operating: The rows of operating profit, as a run's file gives them.
        pretax: The rows of pretax income.
        tax: The rows of income tax.
        debt: The rows of total debt, a balance on every wanted day.
        cash: The rows of cash.
        equity: The rows of equity.

    Returns:
        One row a fiscal year: the companies in the order they first come
        in, and a company's years the oldest first.

    Raises:
        Poc2Error: If a figure has one fiscal year, or one day, of a company
            twice.
    """
    years = fiscal_years(operating, "operating profit")
    before_tax = fiscal_years(pretax, "pretax income")
    taken = fiscal_years(tax, "income tax")
    owed = _days(debt, "total debt")
    held = _days(cash, "cash")
    owned = _days(equity, "equity")

    def capital(number: str, day: date) -> Capital:
        key = (number, day)
        return Capital(day, owed.get(key), owned.get(key), held.get(key))

    def amount(of: dict[tuple[str, date], FigureRow], key: tuple[str, date]) -> int | None:
        row = of.get(key)
        return None if row is None else row.amount

    # A dict keeps the order things were put in, so the companies stay in
    # the order of the file and the output is the same bytes every time.
    of_company: dict[str, list[FigureRow]] = {}
    for row in years.values():
        of_company.setdefault(row.number, []).append(row)

    found: list[YearReturn] = []
    for number, rows in of_company.items():
        for row in sorted(rows, key=lambda each: each.last_day):
            key = (number, row.last_day)
            # The balance a year opens with is the one the year before
            # closed with: a balance sheet is of the end of a day.
            opening = (
                None
                if row.first_day is None
                else capital(number, row.first_day - timedelta(days=1))
            )
            found.append(
                YearReturn(
                    row.company,
                    number,
                    row.first_day,
                    row.last_day,
                    row.amount,
                    amount(before_tax, key),
                    amount(taken, key),
                    opening,
                    capital(number, row.last_day),
                )
            )
    return tuple(found)


@dataclass(frozen=True, slots=True)
class SixRuns:
    """The folders of the runs the six figures are taken from.

    Each figure is asked in a conversation of its own, and often in a run of
    its own, so each is named apart. Two may be the same folder.

    Attributes:
        operating: The run operating profit is taken from.
        pretax: The run pretax income is taken from.
        tax: The run income tax is taken from.
        debt: The run total debt is taken from.
        cash: The run cash is taken from.
        equity: The run equity is taken from.
    """

    operating: Path
    pretax: Path
    tax: Path
    debt: Path
    cash: Path
    equity: Path


def returns_of_runs(runs: SixRuns) -> tuple[YearReturn, ...]:
    """Work out the return of every fiscal year from the files of six saved runs.

    Args:
        runs: The folders of the runs.

    Raises:
        Poc2Error: If a file cannot be read, or holds nothing of the kind it
            should: a run that did not ask for the figure, a file of days
            where one of periods is meant, or the other way round.
    """
    # Each file is read whole and judged before the next, in this order, so
    # that the same fault gives the same message every time.
    periods = (
        (runs.operating, Figure.OPERATING_INCOME, "operating profit"),
        (runs.pretax, Figure.PRETAX_INCOME, "pretax income"),
        (runs.tax, Figure.INCOME_TAX, "income tax"),
    )
    balances = (
        (runs.debt, Figure.TOTAL_DEBT, "total debt"),
        (runs.cash, Figure.CASH, "cash"),
        (runs.equity, Figure.TOTAL_EQUITY, "equity"),
    )
    read: list[tuple[FigureRow, ...]] = []
    for kind, wanted in ((FISCAL_YEAR, periods), (DAY, balances)):
        for folder, figure, name in wanted:
            rows = read_figure(folder, figure.value)
            if not any(row.period == kind for row in rows):
                what = "fiscal year" if kind == FISCAL_YEAR else "day"
                raise Poc2Error(f"the run in {folder} has no {what} of {name}")
            read.append(rows)
    operating, pretax, tax, debt, cash, equity = read
    return year_returns(operating, pretax, tax, debt, cash, equity)


def _whole(value: int | None) -> str:
    """Write an amount, or nothing where there is none."""
    return "" if value is None else str(value)


def _capital_cells(capital: Capital | None) -> list[str]:
    """Write what a capital is made of, and the capital."""
    if capital is None:
        return ["", "", "", ""]
    return [
        _whole(capital.debt),
        _whole(capital.equity),
        _whole(capital.cash),
        _whole(capital.invested),
    ]


def _reason(year: YearReturn) -> str:
    """Say why a year has no return, with what is missing; nothing where it has one."""
    found = year.verdict
    if isinstance(found, Fraction):
        return ""
    if found is NoReturn.MISSING:
        return f"{found.value}: {', '.join(year.lacking)}"
    return found.value


def write_returns(folder: Path, years: Sequence[YearReturn]) -> Path:
    """Write the returns into a folder, one row a fiscal year.

    Args:
        folder: The folder; it is made where it is missing.
        years: The years, in the order they are written.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / RETURNS_FILE
    rows: list[list[str]] = []
    for year in years:
        own, rate, after_tax, found = year.tax, year.rate, year.after_tax, year.verdict
        rows.append(
            [
                year.company,
                year.number,
                "" if year.first_day is None else year.first_day.isoformat(),
                year.last_day.isoformat(),
                _whole(year.operating_profit),
                "" if isinstance(own, NoRate) else percent(own),
                own.value if isinstance(own, NoRate) else "",
                "" if rate is None else percent(rate),
                # To the whole unit, half to even: the profit is an amount of
                # money, and the exact fraction says nothing more to a reader.
                "" if after_tax is None else str(round(after_tax)),
                "" if year.opening is None else year.opening.day.isoformat(),
                *_capital_cells(year.opening),
                *_capital_cells(year.closing),
                percent(found) if isinstance(found, Fraction) else "",
                _reason(year),
            ]
        )
    write_csv(path, RETURNS_HEADER, rows, Poc2Error)
    return path
