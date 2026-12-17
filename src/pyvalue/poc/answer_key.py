"""The answer key: figures read in the pages companies filed, and a state against them (ADR 0068).

Code can show that a row of the agent is wrong more often than that it is
right, so the trial's main measure is a key of known answers. Each row of
``answer_key.csv`` beside this reader is one figure of one company for one
period, as the company's own report prints it: read on a page of the filing
at the SEC, not in the tagged data, and never by the model being measured.
Its columns:

- company, number: the company and the SEC's number it files under.
- figure: one of pyvalue's figures.
- period: `fiscal_year`; `trailing_twelve_months`, which for a balance is the
  newest balance sheet; or `quarter`, one row of a flow.
- first_day: for a quarter, its first day; empty otherwise.
- last_day: the last day of the period.
- expected: `amount`, or `not_printed` where the report prints no line with
  the figure's meaning.
- amount: the amount in whole units of the currency; empty for `not_printed`.
- label: the words the report prints for the line, or lines.
- filing: the SEC's number of the report it was read in.
- read_on, note: when it was read, and how the amount is made where it is
  more than one line.

A state is marked against a row as `right`, `wrong`, `absent` or
`said_not_printed`. `absent` is no amount where the report prints one, with
the question still open: a safe miss, since a gate that cannot be worked out
misleads nobody, and the case is still on a list. `said_not_printed` is the
same gap closed by a row of the agent that says the company prints no such
line: a wrong answer, because nobody is asked again. `wrong` and
`said_not_printed` are the ones that matter.

An amount agrees within a thousandth, or a million units, whichever is more:
reports are rounded to millions, and a quarter made as the difference of two
years to date can differ from the printed quarter by that rounding.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from importlib import resources
from pathlib import Path

from pyvalue.csv_file import read_csv
from pyvalue.poc.errors import PocError
from pyvalue.poc.load import Loaded
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.statements.figures import STATEMENT_FIGURES, Figure

_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "figure",
    "period",
    "first_day",
    "last_day",
    "expected",
    "amount",
    "label",
    "filing",
    "read_on",
    "note",
)

# How far an amount may be from the key's and still agree: a thousandth, and
# at least the rounding of a report in millions.
_TOLERANCE_PER_THOUSAND: int = 1
_TOLERANCE_FLOOR: int = 1_000_000


class Period(StrEnum):
    """What period a row of the key is about."""

    FISCAL_YEAR = "fiscal_year"
    TRAILING = "trailing_twelve_months"
    QUARTER = "quarter"


class Mark(StrEnum):
    """How a state stands against a row of the key."""

    RIGHT = "right"
    WRONG = "wrong"
    ABSENT = "absent"
    SAID_NOT_PRINTED = "said_not_printed"


@dataclass(frozen=True, slots=True)
class KeyRow:
    """One known answer.

    Attributes:
        company: The company's name.
        number: The SEC's number of the company.
        figure: The figure.
        period: What period it is for.
        first_day: A quarter's first day; None otherwise.
        last_day: The period's last day.
        amount: The amount the report prints; None where it prints no such
            line.
        label: The words the report prints for the line.
        filing: The report it was read in.
        note: How the amount is made, where it is more than one line.
    """

    company: str
    number: str
    figure: Figure
    period: Period
    first_day: date | None
    last_day: date
    amount: int | None
    label: str
    filing: str
    note: str


@dataclass(frozen=True, slots=True)
class Scored:
    """A row of the key, with what a state has for it.

    Attributes:
        row: The known answer.
        actual: The state's amount; None where it has none.
        mark: How the two stand.
    """

    row: KeyRow
    actual: int | None
    mark: Mark


def _day(text: str, where: str, column: str) -> date:
    """Read a day of the key."""
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise PocError(f"{where}: {column} must be a day written as 2026-12-17") from None


def read_answer_key(path: Path) -> tuple[KeyRow, ...]:
    """Read an answer key.

    Raises:
        PocError: If the file cannot be read, or a row of it is not valid.
    """
    rows: list[KeyRow] = []
    for where, cells in read_csv(path, _HEADER, PocError, "the answer key"):
        (
            company,
            number,
            figure,
            period,
            first,
            last,
            expected,
            amount,
            label,
            filing,
            read,
            note,
        ) = (cell.strip() for cell in cells)
        try:
            row_figure, row_period = Figure(figure), Period(period)
        except ValueError:
            raise PocError(
                f"{where}: '{figure}' or '{period}' is not a figure or a period"
            ) from None
        if row_figure not in STATEMENT_FIGURES:
            raise PocError(f"{where}: a share count is not read by the trial")
        if expected not in ("amount", "not_printed") or (expected == "amount") != bool(amount):
            raise PocError(f"{where}: expected is amount, with one, or not_printed, with none")
        if (row_period is Period.QUARTER) != bool(first):
            raise PocError(f"{where}: a quarter has a first day, and nothing else has")
        _day(read, where, "read_on")
        try:
            whole = int(amount) if amount else None
        except ValueError:
            raise PocError(f"{where}: the amount must be in whole units") from None
        rows.append(
            KeyRow(
                company,
                number,
                row_figure,
                row_period,
                _day(first, where, "first_day") if first else None,
                _day(last, where, "last_day"),
                whole,
                label,
                filing,
                note,
            )
        )
    return tuple(rows)


def packaged_answer_key() -> tuple[KeyRow, ...]:
    """Read the answer key shipped beside this reader."""
    packaged = resources.files(__name__).joinpath("answer_key.csv")
    with resources.as_file(packaged) as path:
        return read_answer_key(path)


def _actual(loaded: Loaded, row: KeyRow) -> int | None:
    """Return what a company's figures have for a row of the key."""
    if row.period is Period.QUARTER:
        for each in loaded.rows.get(row.figure, ()):
            if (each.first_day, each.last_day) == (row.first_day, row.last_day):
                return each.value
        return None
    if row.period is Period.TRAILING:
        newest = loaded.trailing(row.figure)
        # The key's twelve months end on a day: a state whose newest period
        # is another one has no answer for it.
        if newest is None or newest.rows[-1].last_day != row.last_day:
            return None
        return newest.value
    for year in loaded.closed:
        if year.last_day == row.last_day:
            amount = loaded.in_year(row.figure, year)
            return None if amount is None else amount.value
    return None


def agrees(actual: int, expected: int) -> bool:
    """Say whether an amount agrees with the key's, within a thousandth or a million units."""
    allowed = max(abs(expected) * _TOLERANCE_PER_THOUSAND // 1000, _TOLERANCE_FLOOR)
    return abs(actual - expected) <= allowed


def score(
    loaded: Loaded, rows: tuple[KeyRow, ...], agent_rows: Sequence[AgentRow] = ()
) -> tuple[Scored, ...]:
    """Hold one company's figures against its rows of the key.

    Args:
        loaded: The company's figures.
        rows: The key's rows for that company.
        agent_rows: The agent's rows the figures were made with. They tell
            an amount that is merely absent from one the agent settled as
            not printed.
    """
    scored: list[Scored] = []
    for row in rows:
        actual = _actual(loaded, row)
        if row.amount is None:
            # The report prints no such line: an amount is one too many.
            mark = Mark.RIGHT if actual is None else Mark.WRONG
        elif actual is None:
            settled = any(
                each.figure is row.figure
                and each.kind is RowKind.NOT_PRINTED
                and each.covers(row.last_day)
                for each in agent_rows
            )
            mark = Mark.SAID_NOT_PRINTED if settled else Mark.ABSENT
        else:
            mark = Mark.RIGHT if agrees(actual, row.amount) else Mark.WRONG
        scored.append(Scored(row, actual, mark))
    return tuple(scored)
