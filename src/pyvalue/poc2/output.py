"""The files of a run of the second trial (ADR 0139, 0141).

Five files a run and one more for each figure asked for, each one thing,
written for a person and for the score:

- ``kinds.csv``: the kind of each company, and whether it is left out; no
  row where the run did not ask for it.
- ``lines.csv``: the lines each figure is read from.
- ``page_amounts.csv``: the numbers quoted from a page.
- ``<figure>.csv``, such as ``total_debt.csv``: one figure on every
  wanted day, as code read it.
  For a figure of a period, every wanted quarter and fiscal year and the
  newest twelve months, each printed or worked out (ADR 0145).
- ``doubts.csv``: what code doubted, and the agent's reason.
- ``outcomes.csv``: how each conversation ended, and what it took.

The lines, the quoted numbers and the doubts say which figure they are of.

A figure's file is also read back here (``read_figure``), by the score and
by what code works out of saved runs, such as the tax rate (ADR 0149): what
writes a file and what reads it stand together.

**What code works out reads kept answers only** (ADR 0162, the author's word
of 2027-01-01). A refused answer's amounts are in the figure's file all the
same, for the score to hold against the blind readings; so the reader of
what is worked out (``read_figure_with``) looks up how each company's
conversation ended, and hands out no amount of an answer that was not kept.

Amounts are in whole units of the report's currency, as the load holds them.
The rows follow the order of the companies, so the files are the same bytes
however many agents worked.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from pyvalue.csv_file import read_csv, write_csv
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.overrides import RowKind, tags_text
from pyvalue.poc.page_amounts import numbers_text
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.flow_views import times_text
from pyvalue.poc2.flows import PeriodsRead
from pyvalue.poc2.reading import DayRead, written_lines
from pyvalue.poc2.run import CompanyWorked
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.work import KIND, FigureOutcome, KindOutcome, Spent

KINDS_FILE: str = "kinds.csv"
LINES_FILE: str = "lines.csv"
AMOUNTS_FILE: str = "page_amounts.csv"
DOUBTS_FILE: str = "doubts.csv"
OUTCOMES_FILE: str = "outcomes.csv"

# Where what code works out of several saved runs is kept, beside the runs:
# the tax rates (ADR 0149), the returns on capital and the gates (ADR 0150).
# It is here because more than one module writes there.
WORKED_FOLDER: str = "worked"

# The file, in such a folder, of the figures left unread because their
# answer was not kept (ADR 0162): a gate's "missing" has its cause beside it.
UNREAD_FILE: str = "refused.csv"
UNREAD_HEADER: tuple[str, ...] = ("company", "number", "figure", "run", "verdict")
# What the state of a row says where its answer was not kept. No run writes
# it: the reader of what code works out gives it, with the amount taken away.
UNREAD: str = "unread"

KINDS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "verdict",
    "kind",
    "left_out",
    "reason",
    "evidence_tag",
    "evidence_filing",
    "evidence_page",
    "evidence_line",
    "evidence_words",
)
LINES_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "figure",
    "read",
    "tags",
    "since",
    "until",
)
AMOUNTS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "figure",
    "filing",
    "day",
    "scale",
    "numbers",
    "amount",
)
# The columns of the file of a figure of a day: one row a wanted day.
DAYS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "day",
    "state",
    "amount",
    "lines",
    "filing",
    "reason",
)
# The columns of the file of a figure of a period (ADR 0145): one row a
# quarter, one a fiscal year, and one for the newest twelve months.
PERIODS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "period",
    "first_day",
    "last_day",
    "state",
    "made",
    "amount",
    "lines",
    "filing",
    "reason",
)
# What the column of reasons says of an amount worked out of a restated
# stretch and one that was never restated (ADR 0147).
_AS_FIRST_REPORTED: str = (
    "as first reported: a later report restated one of the two amounts it is worked out of, "
    "and no report the other"
)
# What a period is called there, and in a file of blind readings. A balance
# has no period: it is of a day.
DAY: str = "day"
QUARTER: str = "quarter"
FISCAL_YEAR: str = "fiscal_year"
TWELVE_MONTHS: str = "twelve_months"

DOUBTS_HEADER: tuple[str, ...] = ("company", "number", "figure", "doubt", "words", "reason")
OUTCOMES_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "conversation",
    "verdict",
    "note",
    "refusals",
    "requests",
    "input",
    "output",
    "cache_read",
    "cache_write",
    "cost_usd",
    "replayed",
)

# How a row is read, in the words of the answer's form.
_READ: Mapping[RowKind, str] = {
    RowKind.READ_ANY: "sum",
    RowKind.READ_ALL: "all",
    RowKind.NOT_PRINTED: "none",
}


@dataclass(frozen=True, slots=True)
class RunFiles:
    """Where the files of a run are.

    Attributes:
        kinds: The kind of each company.
        lines: The lines each figure is read from.
        amounts: The numbers quoted from a page.
        days: Each figure on every wanted day, by what names the figure.
        doubts: The doubts and the agent's reasons.
        outcomes: How each conversation ended.
    """

    kinds: Path
    lines: Path
    amounts: Path
    days: Mapping[str, Path]
    doubts: Path
    outcomes: Path


def days_file(run_dir: Path, figure: str) -> Path:
    """Name the file of one figure on every wanted day.

    Args:
        run_dir: The run's folder.
        figure: What names the figure: `total_debt`.
    """
    return run_dir / f"{figure}.csv"


@dataclass(frozen=True, slots=True)
class FigureRow:
    """One row of a figure's file, read back.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        period: The kind of period: `day` for a balance, `quarter`,
            `fiscal_year` or `twelve_months`.
        first_day: The period's first day; None for a balance, and where
            the file gives none.
        last_day: The day, or the period's last day.
        state: What the day or the period came to, as the file says it;
            `unread` where the row is of an answer that was not kept and is
            read for something code works out (ADR 0162).
        amount: The amount, in whole units; None where there is none, and
            for a row that is `unread`. A figure the company does not have
            is zero.
        filing: The report the amount was read from; empty where there is
            none.
    """

    company: str
    number: str
    period: str
    first_day: date | None
    last_day: date
    state: str
    amount: int | None
    filing: str


def whole_amount(text: str, where: str) -> int | None:
    """Read an amount in whole units; None for an empty cell.

    Args:
        text: The cell.
        where: What locates the cell, for the error.

    Raises:
        Poc2Error: If the cell is not an amount.
    """
    if not text.strip():
        return None
    try:
        return int(Decimal(text.strip()))
    except InvalidOperation:
        raise Poc2Error(f"{where}: '{text}' is not an amount") from None


def _a_day(text: str, where: str) -> date:
    """Read a day as a file writes it."""
    try:
        return date.fromisoformat(text.strip())
    except ValueError:
        raise Poc2Error(f"{where}: '{text}' is not a day") from None


def _is_of_periods(path: Path) -> bool:
    """Say whether a figure's file is one of periods; False where it cannot be read."""
    try:
        with path.open(encoding="utf-8") as file:
            return file.readline().strip() == ",".join(PERIODS_HEADER)
    except OSError:
        # Reading it as one of days says what is wrong with it.
        return False


def read_figure(run_dir: Path, figure: str) -> tuple[FigureRow, ...]:
    """Read one figure of a run back from its file, in the order of the file.

    Which of the two forms the file has, one of days or one of periods, is
    told by its first line.

    Args:
        run_dir: The run's folder.
        figure: What names the figure: `total_debt`.

    Raises:
        Poc2Error: If the file cannot be read, or a cell is not what its
            column holds.
    """
    path = days_file(run_dir, figure)
    what = "the run's figures"
    if not _is_of_periods(path):
        return tuple(
            FigureRow(
                row[0],
                row[1],
                DAY,
                None,
                _a_day(row[2], where),
                row[3],
                whole_amount(row[4], where),
                row[6],
            )
            for where, row in read_csv(path, DAYS_HEADER, Poc2Error, what)
        )
    found: list[FigureRow] = []
    for where, row in read_csv(path, PERIODS_HEADER, Poc2Error, what):
        company, number, period, first_day, last_day, state, _, amount, _, filing, _ = row
        found.append(
            FigureRow(
                company,
                number,
                period,
                _a_day(first_day, where) if first_day.strip() else None,
                _a_day(last_day, where),
                state,
                whole_amount(amount, where),
                filing,
            )
        )
    return tuple(found)


# What a row of each kind is called in a refusal.
_KIND_WORDS: dict[str, str] = {
    DAY: "day",
    QUARTER: "quarter",
    FISCAL_YEAR: "fiscal year",
    TWELVE_MONTHS: "twelve months",
}


@dataclass(frozen=True, slots=True)
class Unread:
    """One company's figure that nothing is worked out of: its answer was not kept (ADR 0162).

    Attributes:
        company: The company's name.
        number: Its SEC number.
        figure: What names the figure: `interest_expense`.
        run: The name of the run the figure is taken from.
        verdict: How the conversation ended, as the run's file says it:
            `refused`, `cannot_tell` or `not_settled`.
    """

    company: str
    number: str
    figure: str
    run: str
    verdict: str


def _not_kept(
    run_dir: Path, figure: str, name: str, rows: Sequence[FigureRow]
) -> tuple[Unread, ...]:
    """Say whose answer on a figure a run did not keep, from how its conversations ended.

    Args:
        run_dir: The run's folder.
        figure: What names the figure.
        name: The figure in plain words, for the error.
        rows: The rows of the figure's file: every company in them must
            have a conversation on the figure.

    Raises:
        Poc2Error: If the run's file of conversations cannot be read, or
            says nothing of a company the figure's file holds. Whether its
            answer was kept can then not be told, and a guess either way
            would read a refused figure or drop a kept one.
    """
    # The last word on a company stands, should a file ever hold two.
    ended: dict[str, tuple[str, str]] = {}
    what = "how the run's conversations ended"
    for _, cells in read_csv(run_dir / OUTCOMES_FILE, OUTCOMES_HEADER, Poc2Error, what):
        company, number, conversation, verdict = cells[:4]
        if conversation == figure:
            ended[number] = (company, verdict)
    for row in rows:
        if row.number not in ended:
            raise Poc2Error(
                f"the run in {run_dir} does not say how the conversation on {name} "
                f"with {row.company} ended"
            )
    # A conversation that gave no answer has no row in the figure's file,
    # and is said here all the same: the figure is not read for the company.
    return tuple(
        Unread(company, number, figure, run_dir.name, verdict)
        for number, (company, verdict) in ended.items()
        if verdict != Verdict.KEPT.value
    )


def unread_of(run_dir: Path, figure: str, name: str) -> tuple[Unread, ...]:
    """Say which companies' answers on a figure a run did not keep (ADR 0162).

    These are the companies ``read_figure_with`` hands out no amount for.

    Args:
        run_dir: The run's folder.
        figure: What names the figure: `interest_expense`.
        name: The figure in plain words, for the error.

    Returns:
        One for each conversation on the figure that did not end in a kept
        answer, in the order of the run's file of conversations.

    Raises:
        Poc2Error: If a file cannot be read, or the run does not say how
            the conversation with a company of the figure's file ended.
    """
    return _not_kept(run_dir, figure, name, read_figure(run_dir, figure))


def read_figure_with(run_dir: Path, figure: str, kind: str, name: str) -> tuple[FigureRow, ...]:
    """Read one figure of a run that code works something out of, and refuse a run without it.

    What code works out of saved runs (the tax rate, the returns, the
    margins, the gates) reads rows of one kind: the fiscal years of a flow,
    or the days of a balance. A run that did not ask for the figure, or
    whose file is of the other form, has none, and is refused here in one
    place and in one wording.

    It reads kept answers only (ADR 0162): the rows of a company whose
    answer on the figure was refused, or never came, are handed out with no
    amount and the state `unread`. They are not dropped, so the company
    stays in what is worked out, with the figure missing.

    Args:
        run_dir: The run's folder.
        figure: What names the figure: `net_income`.
        kind: The kind of row the caller reads: `fiscal_year` or `day`.
        name: The figure in plain words, for the error.

    Returns:
        Every row of the file, in its order: those of other kinds too.

    Raises:
        Poc2Error: If a file cannot be read, the figure's holds no row of
            the kind, or the run does not say how the conversation with a
            company of the figure's file ended.
    """
    rows = read_figure(run_dir, figure)
    if not any(row.period == kind for row in rows):
        raise Poc2Error(f"the run in {run_dir} has no {_KIND_WORDS[kind]} of {name}")
    left = {each.number for each in _not_kept(run_dir, figure, name, rows)}
    return tuple(
        replace(row, state=UNREAD, amount=None) if row.number in left else row for row in rows
    )


def write_unread(folder: Path, unread: Sequence[Unread]) -> Path:
    """Write the figures left unread into a folder of what code worked out (ADR 0162).

    Args:
        folder: The folder; it is made where it is missing.
        unread: The figures, in the order they are written. None gives a
            file with its header alone: nothing was left unread.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / UNREAD_FILE
    write_csv(
        path,
        UNREAD_HEADER,
        [[each.company, each.number, each.figure, each.run, each.verdict] for each in unread],
        Poc2Error,
    )
    return path


def periods_of(
    rows: Sequence[FigureRow], kind: str, what: str
) -> dict[tuple[str, date], FigureRow]:
    """Return a figure's periods of one kind, by company and last day, in the order of the file.

    What code works out of two figures joins them by these keys: the fiscal
    years for a margin or a tax rate, and the twelve months beside them for
    the cash conversion (ADR 0158).

    Args:
        rows: The rows of the figure, as a run's file gives them.
        kind: The kind of period wanted: `fiscal_year` or `twelve_months`.
        what: The figure in plain words, for the error.

    Raises:
        Poc2Error: If the figure has one such period of a company twice.
    """
    periods: dict[tuple[str, date], FigureRow] = {}
    for row in rows:
        if row.period != kind:
            continue
        key = (row.number, row.last_day)
        if key in periods:
            # Two amounts for one period: which is the period's cannot be told.
            raise Poc2Error(
                f"the {what} of {row.company} has the {_KIND_WORDS[kind]} to "
                f"{row.last_day.isoformat()} twice"
            )
        periods[key] = row
    return periods


def days_of(rows: Sequence[FigureRow], what: str) -> dict[tuple[str, date], int | None]:
    """Return the amounts of a balance, by company and day, in the order of the file.

    What code works out of a balance reads it on one day: the invested
    capital at the two ends of a fiscal year (ADR 0150), and the net debt on
    the last day of the twelve months (ADR 0160).

    Args:
        rows: The rows of the figure, as a run's file gives them. Rows that
            are of a period are passed over.
        what: The figure in plain words, for the error.

    Returns:
        The amount of each day; None where the day has none.

    Raises:
        Poc2Error: If the figure has one day of a company twice.
    """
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


def two_decimals(value: Fraction) -> str:
    """Write a fraction with two decimals: a quarter is `0.25`.

    The rounding is done on the fraction, half to even, so no binary
    fraction comes in and the same value is the same text everywhere. The
    sign is written apart, so that -1.2 is `-1.20` and not the `-2.80` that
    whole division of a negative number gives.
    """
    hundredths = round(value * 100)
    whole, rest = divmod(abs(hundredths), 100)
    return f"{'-' if hundredths < 0 else ''}{whole}.{rest:02d}"


def _day(value: object) -> str:
    """Write a day, or nothing where there is none."""
    return "" if value is None else str(value)


def _kind_row(worked: CompanyWorked, kind: KindOutcome) -> list[str]:
    """Write one company's kind."""
    head = [worked.company.name, worked.company.number, kind.verdict.value]
    answer = kind.answer
    if answer is None:
        return [*head, "", "", kind.note, "", "", "", "", ""]
    quote = answer.quote
    return [
        *head,
        answer.kind.value,
        "yes" if answer.left_out else "no",
        answer.reason,
        answer.tag,
        "" if quote is None else quote.filing,
        "" if quote is None else quote.page,
        "" if quote is None else str(quote.line),
        "" if quote is None else quote.words,
    ]


def _spent(spent: Spent) -> list[str]:
    """Write what a conversation took."""
    return [
        str(spent.turns),
        str(spent.usage.input),
        str(spent.usage.output),
        str(spent.usage.cache_read),
        str(spent.usage.cache_write),
        f"{spent.cost:.4f}",
        "yes" if spent.replayed else "no",
    ]


def _outcome_rows(worked: CompanyWorked) -> list[list[str]]:
    """Write how one company's conversations ended: the kind first, then each figure."""
    head = [worked.company.name, worked.company.number]
    rows: list[list[str]] = []
    kind = worked.kind
    if kind is not None:
        rows.append(
            [
                *head,
                KIND,
                kind.verdict.value,
                kind.note,
                " | ".join(kind.refusals),
                *_spent(kind.spent),
            ]
        )
    for figure in worked.figures:
        refused = () if figure.judgement is None else figure.judgement.refusals
        rows.append(
            [
                *head,
                figure.spec.key,
                figure.verdict.value,
                figure.note,
                " | ".join(refused),
                *_spent(figure.spent),
            ]
        )
    return rows


@dataclass(slots=True)
class _Rows:
    """The rows of the files that hold what the figures' answers gave."""

    lines: list[list[str]]
    amounts: list[list[str]]
    doubts: list[list[str]]
    days: dict[str, list[list[str]]]


def _times(each: DayRead) -> str:
    """Say what a share count was multiplied by to stand on one basis; nothing where by nothing."""
    if each.times is None:
        return ""
    return f"{times_text(each.times)} times what the report states, on the newest report's basis"


def _period_row(head: list[str], period: str, each: DayRead, why: str) -> list[str]:
    """Write what one period came to: its lines with a minus before one taken away."""
    return [
        *head,
        period,
        _day(each.first_day),
        each.day.isoformat(),
        each.state.value,
        "" if each.made is None else each.made.value,
        "" if each.value is None else str(each.value),
        written_lines(each.parts),
        each.filing,
        why or (_AS_FIRST_REPORTED if each.first_reported else "") or _times(each),
    ]


def _period_rows(head: list[str], read: PeriodsRead, why: Mapping[date, str]) -> list[list[str]]:
    """Write a figure of a period: the quarters, the fiscal years, the newest twelve months."""
    newest = () if read.twelve_months is None else (read.twelve_months,)
    return [
        _period_row(head, period, each, why.get(each.day, "") if each.value is None else "")
        for period, periods in (
            (QUARTER, read.quarters),
            (FISCAL_YEAR, read.years),
            (TWELVE_MONTHS, newest),
        )
        for each in periods
    ]


def _figure_rows(head: list[str], outcome: FigureOutcome, rows: _Rows) -> None:
    """Add what one company's answer on one figure gave to the rows of the files."""
    answer, judgement = outcome.answer, outcome.judgement
    # An answer and code's reading of it come together: a conversation that
    # gave no lines has neither.
    if answer is None or judgement is None:
        return
    figure = outcome.spec.key
    for row in answer.rows:
        rows.lines.append(
            [*head, figure, _READ[row.kind], tags_text(row.terms), _day(row.since), _day(row.until)]
        )
    for amount in answer.amounts:
        rows.amounts.append(
            [
                *head,
                figure,
                amount.filing,
                amount.last_day.isoformat(),
                amount.scale.value,
                numbers_text(amount.numbers),
                str(amount.value),
            ]
        )
    why = {each.day: each.reason for each in answer.not_stated}
    if judgement.periods is not None:
        rows.days[figure].extend(_period_rows(head, judgement.periods, why))
    for each in judgement.days if judgement.periods is None else ():
        rows.days[figure].append(
            [
                *head,
                each.day.isoformat(),
                each.state.value,
                "" if each.value is None else str(each.value),
                # A day's line that the answer takes away is written with
                # its minus, as a period's is (ADR 0152).
                written_lines(each.parts),
                each.filing,
                why.get(each.day, ""),
            ]
        )
    for doubt in judgement.doubts:
        rows.doubts.append(
            [*head, figure, doubt.key, doubt.words, outcome.reasons.get(doubt.key, "")]
        )


def write_run(
    run_dir: Path, figures: Sequence[FigureSpec], companies: Sequence[CompanyWorked]
) -> RunFiles:
    """Write the files of a run, replacing those that were there.

    Args:
        run_dir: The run's folder.
        figures: The figures the run asked for. Each gets its file, also
            where no company gave an answer on it.
        companies: The companies worked, in the order they were given.

    Raises:
        Poc2Error: If a file cannot be written.
    """
    kinds: list[list[str]] = []
    outcomes: list[list[str]] = []
    rows = _Rows([], [], [], {spec.key: [] for spec in figures})
    for worked in companies:
        if worked.kind is not None:
            kinds.append(_kind_row(worked, worked.kind))
        outcomes.extend(_outcome_rows(worked))
        for outcome in worked.figures:
            _figure_rows([worked.company.name, worked.company.number], outcome, rows)
    files = RunFiles(
        kinds=run_dir / KINDS_FILE,
        lines=run_dir / LINES_FILE,
        amounts=run_dir / AMOUNTS_FILE,
        days={figure: days_file(run_dir, figure) for figure in rows.days},
        doubts=run_dir / DOUBTS_FILE,
        outcomes=run_dir / OUTCOMES_FILE,
    )
    of_a_period = {spec.key for spec in figures if spec.of_a_period}
    write_csv(files.kinds, KINDS_HEADER, kinds, Poc2Error)
    write_csv(files.lines, LINES_HEADER, rows.lines, Poc2Error)
    write_csv(files.amounts, AMOUNTS_HEADER, rows.amounts, Poc2Error)
    for figure, path in files.days.items():
        header = PERIODS_HEADER if figure in of_a_period else DAYS_HEADER
        write_csv(path, header, rows.days[figure], Poc2Error)
    write_csv(files.doubts, DOUBTS_HEADER, rows.doubts, Poc2Error)
    write_csv(files.outcomes, OUTCOMES_HEADER, outcomes, Poc2Error)
    return files
