"""A figure read from the page of a report, where no tag gives it (ADR 0070).

The agent's rows (``overrides``) say how a company's figure is read from the
tagged data. Where the tagged data gives a figure no amount at all, neither
for the company as a whole nor by a part, the agent may answer with what the
report's page prints. That answer is a **page amount**: one figure of one
report for one period, made of numbers the page prints.

- **The agent names where each number is and quotes it as printed**: the
  page, the line, and the number with its brackets, `(6,804)`. It says the
  scale the page prints its numbers in, which the head of a table states,
  and whether each number is added or taken away.
- **Code works the amount out**: the numbers as printed, brackets for a
  negative, each with its sign, added up and brought to whole units by the
  scale. The agent types no amount of its own.
- **Code checks the quote** before the amount is kept: the number has to
  stand in the line named (``stands_in``). That, and the other conditions,
  are the acceptance's (``accept``).

A page amount stands where a tagged amount of that report would stand: the
load takes it as what the report states for the period, and makes quarters
from years to date as from any other amount. It is another thing than a row:
a row is a rule for many periods, a page amount is one figure as one
document states it, which is what ``reported_fact`` is in the design of ADR
0041. So the amounts code kept have a file of their own,
``page_amounts.csv``, beside ``rows.csv``. The amount code worked out is
written there for a person to read, and checked when the file is read.

Author: Emre Tezel
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from pathlib import Path

from pyvalue.csv_file import read_csv, write_csv
from pyvalue.poc.errors import PocError
from pyvalue.sources.pages import CELL_SEPARATOR
from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, STATEMENT_FIGURES, Figure

# The figures an answer of the agent may read: the amounts of money of the
# three statements, and the one share count the second trial reads, the
# average diluted count (ADR 0168). The first trial's files name no share
# count (``mapping``, ``answer_key``, ``overrides``).
READ_BY_AN_ANSWER: frozenset[Figure] = STATEMENT_FIGURES | {Figure.DILUTED_SHARES_AVERAGE}

# The file of the page amounts code kept, under the trial's folder.
AMOUNTS_FILE: str = "page_amounts.csv"

_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "figure",
    "filing",
    "first_day",
    "last_day",
    "numbers",
    "scale",
    "amount",
    "case",
    "decided_by",
    "decided_on",
    "reason",
)

# A number as a page prints one: an optional minus or opening bracket, an
# optional currency sign on either side of it, digits with or without commas
# between the thousands, an optional fraction, and the closing bracket.
_PRINTED: re.Pattern[str] = re.compile(
    r"(?P<minus>[-\u2212\u2013])?[$€£¥]?(?P<open>\()?[$€£¥]?"
    r"(?P<digits>[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?P<fraction>\.[0-9]+)?(?P<close>\))?"
)

# One number of a page amount as the file writes it: its sign, the page, the
# line, and the number as printed.
_WRITTEN: re.Pattern[str] = re.compile(r"([+-])([^\s#=]+)#([0-9]+)=(\S+)")

_DIGITS: str = "0123456789"

# What a table prints in a cell for nothing: a dash, long or short. A company
# with no borrowings at a year's end prints one under that year, and that is
# its statement that the amount is none (ADR 0097).
DASHES: frozenset[str] = frozenset({"-", "\u2012", "\u2013", "\u2014", "\u2212"})


class Scale(StrEnum):
    """What a page prints its numbers in."""

    UNITS = "units"
    THOUSANDS = "thousands"
    MILLIONS = "millions"
    BILLIONS = "billions"


FACTORS: dict[Scale, int] = {
    Scale.UNITS: 1,
    Scale.THOUSANDS: 1_000,
    Scale.MILLIONS: 1_000_000,
    Scale.BILLIONS: 1_000_000_000,
}


def printed_value(text: str) -> Decimal:
    """Read a number as a page prints it: `25,424`, `$1,350`, `(6,804)`, `1,423.5`.

    Brackets, or a minus, make it negative. A currency sign is passed over.
    A dash by itself is nothing: what a table prints for an amount of none.

    Raises:
        PocError: If the text is not one number so printed: a percentage, a
            number with a space in it, a bracket left open.
    """
    if text in DASHES:
        return Decimal(0)
    read = _PRINTED.fullmatch(text)
    if read is None or (read["open"] is None) != (read["close"] is None):
        raise PocError(
            f"'{text}' is not a number as a page prints one, such as 25,424 or (6,804), "
            "without a space"
        )
    try:
        value = Decimal(read["digits"].replace(",", "") + (read["fraction"] or ""))
    except InvalidOperation:
        raise PocError(f"'{text}' is not a number") from None
    return -value if read["open"] or read["minus"] else value


def stands_in(line: str, printed: str) -> str | None:
    """Say why a quoted number does not stand in a line of a page; None where it does.

    The quote has to be in the line as a whole number, not as a part of a
    longer one: `5,782` is not in a line that prints `35,782`. And it has to
    carry its brackets: a line that prints `(41)` is not quoted as `41`,
    because the brackets are the number's sign.

    A dash, which is nothing, has to be a cell of a table's row by itself,
    with or without a currency sign: a hyphen inside a label is no amount.

    Args:
        line: The line's text.
        printed: The number as the agent quotes it.
    """
    if printed in DASHES:
        cells = [cell.strip().strip("$€£¥").strip() for cell in line.split(CELL_SEPARATOR)[1:]]
        if printed in cells:
            return None
        return f"'{printed}' is not a cell of this line by itself, as a table prints nothing"
    start = line.find(printed)
    in_brackets = False
    while start >= 0:
        end = start + len(printed)
        before = line[start - 1] if start else ""
        after = line[end] if end < len(line) else ""
        # A digit beside the quote, or a comma or point with a digit behind
        # it, makes the quote a piece of a longer number.
        longer_before = before in _DIGITS and before != ""
        if before in (",", ".") and start >= 2 and line[start - 2] in _DIGITS:
            longer_before = True
        longer_after = after in _DIGITS and after != ""
        if after in (",", ".") and end + 1 < len(line) and line[end + 1] in _DIGITS:
            longer_after = True
        if not longer_before and not longer_after:
            if before == "(" and after == ")":
                in_brackets = True
            else:
                return None
        start = line.find(printed, start + 1)
    if in_brackets:
        return f"the line prints ({printed}): quote the number with its brackets"
    return f"'{printed}' does not stand in the line as a number of its own"


@dataclass(frozen=True, slots=True)
class PrintedNumber:
    """One number a page amount is made of, by where a page prints it.

    Attributes:
        page: The page's name in the report's zip.
        line: The line of the page, from 1 (``sources.pages.PageLine``).
        printed: The number as the page prints it, with its brackets.
        weight: 1 where it is added, -1 where it is taken away.
    """

    page: str
    line: int
    printed: str
    weight: int

    @property
    def written(self) -> str:
        """Where the number is, as a file and a message write it: `page:ex13.htm#52`."""
        return f"page:{self.page}#{self.line}"


@dataclass(frozen=True, slots=True)
class PageAmount:
    """One figure of one report for one period, read from the report's pages.

    Attributes:
        figure: The figure.
        filing: The SEC's number of the report the pages belong to.
        first_day: The first day of the period; None for a balance, which is
            the state on one day.
        last_day: The last day of the period, or the day of the balance.
        numbers: The numbers it is made of, each where a page prints it.
        scale: What the page prints its numbers in.
    """

    figure: Figure
    filing: str
    first_day: date | None
    last_day: date
    numbers: tuple[PrintedNumber, ...]
    scale: Scale

    def __post_init__(self) -> None:
        """Refuse an amount that names no number, a period that is none, or a fraction of a unit."""
        where = f"a page amount of {self.figure.value}"
        if self.figure not in READ_BY_AN_ANSWER:
            raise PocError(f"{where}: a share count is not read by the trial")
        if not self.numbers:
            raise PocError(f"{where}: it names no number of a page")
        if (self.first_day is None) != (self.figure in BALANCE_SHEET_FIGURES):
            raise PocError(
                f"{where}: a balance-sheet figure is for a day and has no first day; any other "
                "figure is for a period and has one"
            )
        if self.first_day is not None and self.first_day >= self.last_day:
            raise PocError(f"{where}: its first day is not before its last")
        for number in self.numbers:
            if number.line < 1 or number.weight not in (1, -1) or not number.page:
                raise PocError(f"{where}: a number names a page, a line from 1 and a sign")
            printed_value(number.printed)
        if self.amount != self.amount.to_integral_value():
            raise PocError(
                f"{where}: {self.amount} is not a whole number of units; the scale is "
                f"{self.scale.value}"
            )

    @property
    def amount(self) -> Decimal:
        """The numbers as printed, each with its sign, added up and brought to units."""
        added = sum(
            (number.weight * printed_value(number.printed) for number in self.numbers), Decimal(0)
        )
        return added * FACTORS[self.scale]

    @property
    def value(self) -> int:
        """The amount in whole units, as the load stores an amount."""
        return int(self.amount)

    @property
    def period(self) -> tuple[date | None, date]:
        """The period the amount is for, as a report's periods are written."""
        return (self.first_day, self.last_day)

    @property
    def place(self) -> tuple[str, Figure, date | None, date]:
        """What the amount stands for: one report, one figure, one period."""
        return (self.filing, self.figure, self.first_day, self.last_day)


@dataclass(frozen=True, slots=True)
class StoredAmount:
    """A page amount as the file keeps it: the amount, and who decided it on what.

    Attributes:
        company: The company's name.
        number: The SEC's number of the company.
        amount: The page amount.
        case: The case it answers (``Case.key``).
        decided_by: Who gave it: the model's name, or `author` for a person.
        decided_on: The day it was kept.
        reason: Why, in the writer's words.
    """

    company: str
    number: str
    amount: PageAmount
    case: str
    decided_by: str
    decided_on: date
    reason: str


def numbers_text(numbers: Sequence[PrintedNumber]) -> str:
    """Write the numbers of a page amount: `+ex13.htm#53=19,268 +ex13.htm#55=35,782`."""
    return " ".join(
        f"{'+' if number.weight > 0 else '-'}{number.page}#{number.line}={number.printed}"
        for number in numbers
    )


def numbers_read(text: str, where: str) -> tuple[PrintedNumber, ...]:
    """Read the numbers of a page amount back from their text.

    Raises:
        PocError: If a number has no sign, no page, no line or no quote.
    """
    numbers: list[PrintedNumber] = []
    for word in text.split():
        read = _WRITTEN.fullmatch(word)
        if read is None:
            raise PocError(
                f"{where}: '{word}' is not a number of a page with its sign, as in "
                "+report.htm#52=19,268"
            )
        sign, page, line, printed = read.groups()
        numbers.append(PrintedNumber(page, int(line), printed, 1 if sign == "+" else -1))
    return tuple(numbers)


def _day(text: str, where: str, column: str) -> date | None:
    """Read a day of a cell; None for an empty one."""
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise PocError(f"{where}: {column} must be a day written as 2026-12-18") from None


def read_amounts(path: Path) -> tuple[StoredAmount, ...]:
    """Read the file of the page amounts; none where there is no file yet.

    Raises:
        PocError: If the file cannot be read, a row of it is not valid, or
            the amount it states is not the one its numbers give.
    """
    if not path.is_file():
        return ()
    stored: list[StoredAmount] = []
    for where, cells in read_csv(path, _HEADER, PocError, "the page amounts"):
        (
            company,
            number,
            figure,
            filing,
            first_day,
            last_day,
            numbers,
            scale,
            stated,
            case,
            by,
            on,
            reason,
        ) = (cell.strip() for cell in cells)
        last = _day(last_day, where, "last_day")
        decided_on = _day(on, where, "decided_on")
        if last is None or decided_on is None or not number or not filing or not case or not by:
            raise PocError(
                f"{where}: a page amount names its company, its report, its last day, its case, "
                "who decided it and when"
            )
        try:
            amount = PageAmount(
                Figure(figure),
                filing,
                _day(first_day, where, "first_day"),
                last,
                numbers_read(numbers, where),
                Scale(scale),
            )
        except ValueError:
            raise PocError(f"{where}: '{figure}' or '{scale}' is not a figure or a scale") from None
        except PocError as failure:
            raise PocError(f"{where}: {failure}") from None
        # The amount is written for a person to read. A file edited by hand
        # whose numbers no longer give it is refused, not read either way.
        if stated != str(amount.value):
            raise PocError(f"{where}: the numbers give {amount.value}, and the row states {stated}")
        stored.append(StoredAmount(company, number, amount, case, by, decided_on, reason))
    return tuple(stored)


def write_amounts(path: Path, stored: Iterable[StoredAmount]) -> None:
    """Write the file of the page amounts, replacing what was there.

    Raises:
        PocError: If the file cannot be written.
    """
    write_csv(
        path,
        _HEADER,
        [
            (
                each.company,
                each.number,
                each.amount.figure.value,
                each.amount.filing,
                "" if each.amount.first_day is None else each.amount.first_day.isoformat(),
                each.amount.last_day.isoformat(),
                numbers_text(each.amount.numbers),
                each.amount.scale.value,
                str(each.amount.value),
                each.case,
                each.decided_by,
                each.decided_on.isoformat(),
                each.reason,
            )
            for each in stored
        ],
        PocError,
    )


def amounts_of(stored: Iterable[StoredAmount], number: str) -> tuple[PageAmount, ...]:
    """Return the page amounts of one company, by the SEC's number, in the order of the file."""
    return tuple(each.amount for each in stored if each.number == number)
