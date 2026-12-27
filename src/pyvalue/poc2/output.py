"""The files of a run of the second trial (ADR 0139).

Six files a run, each one thing, written for a person and for the score:

- ``kinds.csv``: the kind of each company, and whether it is left out.
- ``lines.csv``: the lines short-term debt is read from.
- ``page_amounts.csv``: the numbers quoted from a page.
- ``short_term_debt.csv``: the figure on every wanted day, as code read it.
- ``doubts.csv``: what code doubted, and the agent's reason.
- ``outcomes.csv``: how each conversation ended, and what it took.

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
from pyvalue.poc2.work import DEBT, KIND, DebtOutcome, KindOutcome, Spent

KINDS_FILE: str = "kinds.csv"
LINES_FILE: str = "lines.csv"
AMOUNTS_FILE: str = "page_amounts.csv"
DEBT_FILE: str = "short_term_debt.csv"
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
LINES_HEADER: tuple[str, ...] = ("company", "number", "read", "tags", "since", "until")
AMOUNTS_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "filing",
    "day",
    "scale",
    "numbers",
    "amount",
)
DEBT_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "day",
    "state",
    "amount",
    "lines",
    "filing",
    "reason",
)
DOUBTS_HEADER: tuple[str, ...] = ("company", "number", "doubt", "words", "reason")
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
        lines: The lines short-term debt is read from.
        amounts: The numbers quoted from a page.
        debt: Short-term debt on every wanted day.
        doubts: The doubts and the agent's reasons.
        outcomes: How each conversation ended.
    """

    kinds: Path
    lines: Path
    amounts: Path
    debt: Path
    doubts: Path
    outcomes: Path


def _day(value: object) -> str:
    """Write a day, or nothing where there is none."""
    return "" if value is None else str(value)


def _kind_row(worked: CompanyWorked) -> list[str]:
    """Write one company's kind."""
    head = [worked.company.name, worked.company.number, worked.kind.verdict.value]
    answer = worked.kind.answer
    if answer is None:
        return [*head, "", "", worked.kind.note, "", "", "", "", ""]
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
    """Write how one company's two conversations ended."""
    head = [worked.company.name, worked.company.number]
    kind: KindOutcome = worked.kind
    debt: DebtOutcome = worked.debt
    refused = () if debt.judgement is None else debt.judgement.refusals
    return [
        [
            *head,
            KIND,
            kind.verdict.value,
            kind.note,
            " | ".join(kind.refusals),
            *_spent(kind.spent),
        ],
        [*head, DEBT, debt.verdict.value, debt.note, " | ".join(refused), *_spent(debt.spent)],
    ]


def write_run(run_dir: Path, companies: Sequence[CompanyWorked]) -> RunFiles:
    """Write the files of a run, replacing those that were there.

    Args:
        run_dir: The run's folder.
        companies: The companies worked, in the order they were given.

    Raises:
        Poc2Error: If a file cannot be written.
    """
    kinds: list[list[str]] = []
    lines: list[list[str]] = []
    amounts: list[list[str]] = []
    debt: list[list[str]] = []
    doubts: list[list[str]] = []
    outcomes: list[list[str]] = []
    for worked in companies:
        head = [worked.company.name, worked.company.number]
        kinds.append(_kind_row(worked))
        outcomes.extend(_outcome_rows(worked))
        answer = worked.debt.answer
        for row in answer.rows:
            lines.append(
                [*head, _READ[row.kind], tags_text(row.terms), _day(row.since), _day(row.until)]
            )
        for amount in answer.amounts:
            amounts.append(
                [
                    *head,
                    amount.filing,
                    amount.last_day.isoformat(),
                    amount.scale.value,
                    numbers_text(amount.numbers),
                    str(amount.value),
                ]
            )
        judgement = worked.debt.judgement
        if judgement is None:
            continue
        why = {each.day: each.reason for each in answer.not_stated}
        for each in judgement.days:
            debt.append(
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
            doubts.append([*head, doubt.key, doubt.words, worked.debt.reasons.get(doubt.key, "")])
    files = RunFiles(
        kinds=run_dir / KINDS_FILE,
        lines=run_dir / LINES_FILE,
        amounts=run_dir / AMOUNTS_FILE,
        debt=run_dir / DEBT_FILE,
        doubts=run_dir / DOUBTS_FILE,
        outcomes=run_dir / OUTCOMES_FILE,
    )
    write_csv(files.kinds, KINDS_HEADER, kinds, Poc2Error)
    write_csv(files.lines, LINES_HEADER, lines, Poc2Error)
    write_csv(files.amounts, AMOUNTS_HEADER, amounts, Poc2Error)
    write_csv(files.debt, DEBT_HEADER, debt, Poc2Error)
    write_csv(files.doubts, DOUBTS_HEADER, doubts, Poc2Error)
    write_csv(files.outcomes, OUTCOMES_HEADER, outcomes, Poc2Error)
    return files
