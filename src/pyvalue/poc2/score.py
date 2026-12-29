"""A run held against the blind readings (ADR 0139, 0141).

The blind readings are made before the first run, from the printed pages,
by readers who see no tag and no amount of a run. This module holds a run's
figures against them and says, reading by reading, whether the two agree.

- **A figure**: a reading is an amount on a day, or that the company has
  none, or that no report states it. Two amounts agree within 5%, the
  author's tolerance of 2026-12-20. A file of readings may hold several
  figures; one is scored at a time.
- **A figure of a period** (ADR 0145) is matched by its kind of period as
  well as its last day: a fiscal year and its fourth quarter end together.
- **The kind of company**: a reading is the kind and whether the company is
  left out. Whether it is left out is what counts: two readers may call a
  company ordinary or a small lending arm, and both keep it.

A difference is not a fault of the run: it is a row for Claude Code to read
against the page, and to say which side is right.

Author: Emre Tezel
"""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from pathlib import Path

from pyvalue.csv_file import read_csv, write_csv
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import DAYS_HEADER, KINDS_FILE, KINDS_HEADER, PERIODS_HEADER, days_file
from pyvalue.poc2.reading import DayState

# The blind readings, as the first trial's are laid out (`docs/readings/`).
READINGS_HEADER: tuple[str, ...] = (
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
KIND_READINGS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "kind",
    "left_out",
    "reason",
    "read_on",
)

# The kind of period of a balance, as a file of readings calls it.
DAY: str = "day"

# What a reading of a figure expects.
AMOUNT: str = "amount"
NONE: str = "none"
NOT_STATED: str = "not_stated"

# How far two amounts may be apart and agree (the author, 2026-12-20).
TOLERANCE: Decimal = Decimal("0.05")

KIND_SCORE_FILE: str = "score_kinds.csv"

_SCORE_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "period",
    "day",
    "expected",
    "read",
    "run_state",
    "run",
    "verdict",
    "label",
    "filing",
)
_KIND_SCORE_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "read_kind",
    "read_left_out",
    "run_kind",
    "run_left_out",
    "verdict",
)


class Agreement(StrEnum):
    """What holding a run against one reading gave."""

    AGREES = "agrees"
    DIFFERS = "differs"
    # The run has nothing for the reading: the company or the day is not in it.
    NOT_IN_RUN = "not_in_run"
    # The run has the quarter inside a longer row, which a later report
    # restated without its quarters: neither right nor wrong (ADR 0145).
    INSIDE_LONGER = "inside_longer"


@dataclass(frozen=True, slots=True)
class ScoredDay:
    """One reading of a figure, and the run beside it.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        period: The kind of period: `day` for a balance, `quarter` or
            `fiscal_year`.
        day: The day, or the period's last day.
        expected: What the reading expects: an amount, none, or not stated.
        read: The amount read from the page; None where it expects none.
        run_state: What the day came to in the run; empty where it is not
            in the run.
        run: The run's amount; None where it has none.
        verdict: Whether the two agree.
        label: The words the page prints, as the reader wrote them.
        filing: The report the reader read.
    """

    company: str
    number: str
    period: str
    day: str
    expected: str
    read: int | None
    run_state: str
    run: int | None
    verdict: Agreement
    label: str
    filing: str


@dataclass(frozen=True, slots=True)
class ScoredKind:
    """One reading of the kind of a company, and the run beside it.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        read_kind: The kind the reader gave.
        read_left_out: Whether the reader leaves the company out.
        run_kind: The run's kind; empty where the company is not in it.
        run_left_out: Whether the run leaves it out; None where it is not
            in the run or gave no answer.
        verdict: Whether the two agree on leaving the company out.
    """

    company: str
    number: str
    read_kind: str
    read_left_out: bool
    run_kind: str
    run_left_out: bool | None
    verdict: Agreement


def _whole(text: str, where: str) -> int | None:
    """Read an amount in whole units; None for an empty cell."""
    if not text.strip():
        return None
    try:
        return int(Decimal(text.strip()))
    except InvalidOperation:
        raise Poc2Error(f"{where}: '{text}' is not an amount") from None


def _yes(text: str, where: str) -> bool:
    """Read a yes or a no."""
    if text.strip() not in ("yes", "no"):
        raise Poc2Error(f"{where}: '{text}' is neither yes nor no")
    return text.strip() == "yes"


def agrees(expected: str, read: int | None, state: str, run: int | None) -> bool:
    """Say whether a run's day agrees with a reading of it.

    Args:
        expected: What the reading expects: an amount, none or not stated.
        read: The amount read; None where none is expected.
        state: What the day came to in the run.
        run: The run's amount; None where it has none.
    """
    if expected == NOT_STATED:
        return state == DayState.NOT_STATED.value
    if run is None:
        return False
    if expected == NONE or not read:
        return run == 0
    return abs(run - read) <= TOLERANCE * abs(read)


def score_file(run_dir: Path, figure: str) -> Path:
    """Name the file of one figure's score.

    Args:
        run_dir: The run's folder.
        figure: What names the figure: `short_term_debt`.
    """
    return run_dir / f"score_{figure}.csv"


def _in_run(figure: str, run_dir: Path) -> dict[tuple[str, str, str], tuple[str, int | None]]:
    """Read a run's figure: its state and amount, by company, kind of period and last day.

    Which of the two forms the file has is told by its first line.
    """
    path = days_file(run_dir, figure)
    found: dict[tuple[str, str, str], tuple[str, int | None]] = {}
    if _is_of_periods(path):
        for where, row in read_csv(path, PERIODS_HEADER, Poc2Error, "the run's figures"):
            _, number, period, _, last_day, state, _, amount, _, _, _ = row
            found[(number, period, last_day)] = (state, _whole(amount, where))
        return found
    for where, row in read_csv(path, DAYS_HEADER, Poc2Error, "the run's figures"):
        found[(row[1], DAY, row[2])] = (row[3], _whole(row[4], where))
    return found


def _is_of_periods(path: Path) -> bool:
    """Say whether a figure's file is one of periods; False where it cannot be read."""
    try:
        with path.open(encoding="utf-8") as file:
            return file.readline().strip() == ",".join(PERIODS_HEADER)
    except OSError:
        # Reading it as one of days says what is wrong with it.
        return False


def score_figure(figure: str, readings: Path, run_dir: Path) -> tuple[ScoredDay, ...]:
    """Hold one figure of a run against the blind readings of it.

    Args:
        figure: What names the figure: `short_term_debt`.
        readings: The file of the readings. Its readings of other figures
            are passed over.
        run_dir: The run's folder.

    Returns:
        One row a reading of the figure, in the order of the file.

    Raises:
        Poc2Error: If a file cannot be read, or a reading is not one.
    """
    in_run = _in_run(figure, run_dir)
    scored: list[ScoredDay] = []
    for where, row in read_csv(readings, READINGS_HEADER, Poc2Error, "the blind readings"):
        company, number, read_figure, period, _, day, expected, amount, label, filing, _, _ = row
        if read_figure != figure:
            continue
        if expected not in (AMOUNT, NONE, NOT_STATED):
            raise Poc2Error(f"{where}: '{expected}' is not amount, none or not_stated")
        read = _whole(amount, where)
        if (expected == AMOUNT) != (read is not None):
            raise Poc2Error(f"{where}: a reading gives an amount exactly where it expects one")
        found = in_run.get((number, period, day))
        if found is None:
            verdict = Agreement.NOT_IN_RUN
            state, run = "", None
        else:
            state, run = found
            if state == DayState.JOINED.value:
                verdict = Agreement.INSIDE_LONGER
            else:
                same = agrees(expected, read, state, run)
                verdict = Agreement.AGREES if same else Agreement.DIFFERS
        scored.append(
            ScoredDay(
                company, number, period, day, expected, read, state, run, verdict, label, filing
            )
        )
    return tuple(scored)


def score_kinds(readings: Path, run_dir: Path) -> tuple[ScoredKind, ...]:
    """Hold a run's kinds of company against the blind readings.

    Args:
        readings: The file of the readings.
        run_dir: The run's folder.

    Returns:
        One row a reading, in the order of the file.

    Raises:
        Poc2Error: If a file cannot be read, or a reading is not one.
    """
    in_run: dict[str, tuple[str, bool | None]] = {}
    for where, row in read_csv(run_dir / KINDS_FILE, KINDS_HEADER, Poc2Error, "the run's kinds"):
        in_run[row[1]] = (row[3], _yes(row[4], where) if row[4] else None)
    scored: list[ScoredKind] = []
    rows = read_csv(readings, KIND_READINGS_HEADER, Poc2Error, "the blind readings of the kinds")
    for where, row in rows:
        company, number, kind, left_out, _, _ = row
        read_out = _yes(left_out, where)
        run_kind, run_out = in_run.get(number, ("", None))
        if number not in in_run:
            verdict = Agreement.NOT_IN_RUN
        else:
            verdict = Agreement.AGREES if run_out == read_out else Agreement.DIFFERS
        scored.append(ScoredKind(company, number, kind, read_out, run_kind, run_out, verdict))
    return tuple(scored)


def _amount(value: int | None) -> str:
    """Write an amount, or nothing where there is none."""
    return "" if value is None else str(value)


def _yes_no(value: bool | None) -> str:
    """Write a yes or a no, or nothing where it is not known."""
    return "" if value is None else "yes" if value else "no"


def write_score(
    run_dir: Path, figure: str, days: tuple[ScoredDay, ...], kinds: tuple[ScoredKind, ...]
) -> tuple[Path, Path]:
    """Write the two files of a score into the run's folder.

    Args:
        run_dir: The run's folder.
        figure: What names the figure the days are of.
        days: The figure's readings, scored.
        kinds: The readings of the kind of company, scored.

    Returns:
        The file of the figure, and the file of the kinds.

    Raises:
        Poc2Error: If a file cannot be written.
    """
    figure_file = score_file(run_dir, figure)
    kind_file = run_dir / KIND_SCORE_FILE
    write_csv(
        figure_file,
        _SCORE_HEADER,
        [
            [
                each.company,
                each.number,
                each.period,
                each.day,
                each.expected,
                _amount(each.read),
                each.run_state,
                _amount(each.run),
                each.verdict.value,
                each.label,
                each.filing,
            ]
            for each in days
        ],
        Poc2Error,
    )
    write_csv(
        kind_file,
        _KIND_SCORE_HEADER,
        [
            [
                each.company,
                each.number,
                each.read_kind,
                _yes_no(each.read_left_out),
                each.run_kind,
                _yes_no(each.run_left_out),
                each.verdict.value,
            ]
            for each in kinds
        ],
        Poc2Error,
    )
    return figure_file, kind_file
