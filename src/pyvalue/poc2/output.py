"""The files of a run of the second trial (ADR 0139, 0141).

Five files a run and one more for each figure asked for, each one thing,
written for a person and for the score:

- ``kinds.csv``: the kind of each company, and whether it is left out; no
  row where the run did not ask for it.
- ``lines.csv``: the lines each figure is read from.
- ``page_amounts.csv``: the numbers quoted from a page.
- ``<figure>.csv``, such as ``short_term_debt.csv``: one figure on every
  wanted day, as code read it.
- ``doubts.csv``: what code doubted, and the agent's reason.
- ``outcomes.csv``: how each conversation ended, and what it took.

The lines, the quoted numbers and the doubts say which figure they are of.

Amounts are in whole units of the report's currency, as the load holds them.
The rows follow the order of the companies, so the files are the same bytes
however many agents worked.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from pyvalue.csv_file import write_csv
from pyvalue.poc.overrides import RowKind, tags_text
from pyvalue.poc.page_amounts import numbers_text
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.run import CompanyWorked
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.work import KIND, FigureOutcome, KindOutcome, Spent

KINDS_FILE: str = "kinds.csv"
LINES_FILE: str = "lines.csv"
AMOUNTS_FILE: str = "page_amounts.csv"
DOUBTS_FILE: str = "doubts.csv"
OUTCOMES_FILE: str = "outcomes.csv"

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
# The columns of a figure's own file. They are those of the first runs'
# ``short_term_debt.csv``, so that a run of then can still be scored.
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
        figure: What names the figure: `short_term_debt`.
    """
    return run_dir / f"{figure}.csv"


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
    for each in judgement.days:
        rows.days[figure].append(
            [
                *head,
                each.day.isoformat(),
                each.state.value,
                "" if each.value is None else str(each.value),
                " + ".join(part.written for part in each.parts),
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
    write_csv(files.kinds, KINDS_HEADER, kinds, Poc2Error)
    write_csv(files.lines, LINES_HEADER, rows.lines, Poc2Error)
    write_csv(files.amounts, AMOUNTS_HEADER, rows.amounts, Poc2Error)
    for figure, path in files.days.items():
        write_csv(path, DAYS_HEADER, rows.days[figure], Poc2Error)
    write_csv(files.doubts, DOUBTS_HEADER, rows.doubts, Poc2Error)
    write_csv(files.outcomes, OUTCOMES_HEADER, outcomes, Poc2Error)
    return files
