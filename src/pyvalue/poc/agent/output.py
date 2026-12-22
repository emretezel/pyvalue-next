"""The files a run of the fixer writes for a person to read (ADR 0068).

Under the run's folder, beside the rows code kept (``overrides``) and the
saved answers (``answers``):

- ``outcomes.csv``: every case, with how it ended, the rows and the amounts
  read from a page, the label and the report the answer rests on, the
  reason, and what it cost. The answers
  code cannot check, "not printed" and "right as loaded", are read here.
- ``review.csv``: the cases that are not settled, for a person: the model
  could not tell, code refused its rows, or no answer came.

The figures, the problems and the gates after the run are written beside
them by the check's own writer (``pyvalue.poc.output``).

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pyvalue.csv_file import write_csv
from pyvalue.poc.agent.fixer import Outcome, Verdict
from pyvalue.poc.companies import Company
from pyvalue.poc.errors import PocError
from pyvalue.poc.overrides import AgentRow, tags_text
from pyvalue.poc.page_amounts import PageAmount, numbers_text

OUTCOMES_FILE: str = "outcomes.csv"
REVIEW_FILE: str = "review.csv"


@dataclass(frozen=True, slots=True)
class Worked:
    """One case that was worked: the company, and how the case ended.

    Attributes:
        company: The company.
        outcome: How the case ended.
        answer: Where the answer, with its conversation, is kept.
    """

    company: Company
    outcome: Outcome
    answer: Path


def rows_text(rows: Sequence[AgentRow]) -> str:
    """Write rows for a person: each with its figure, its kind, its tags and its days."""
    written: list[str] = []
    for row in rows:
        days = ""
        if row.since is not None or row.until is not None:
            days = f" [{row.since or ''}..{row.until or ''}]"
        tags = f" {tags_text(row.terms)}" if row.terms else ""
        written.append(f"{row.figure.value} {row.kind.value}{tags}{days}")
    return "; ".join(written)


def amounts_text(amounts: Sequence[PageAmount]) -> str:
    """Write page amounts for a person: each with its figure, report, period and numbers."""
    return "; ".join(
        f"{each.figure.value} from_page {each.filing} "
        f"[{each.first_day or ''}..{each.last_day}] {numbers_text(each.numbers)} "
        f"in {each.scale.value}"
        for each in amounts
    )


def answer_text(outcome: Outcome) -> str:
    """Write an answer for a person: its rows, then the amounts it read from pages."""
    return "; ".join(
        text for text in (rows_text(outcome.rows), amounts_text(outcome.amounts)) if text
    )


def write_outcomes(run_dir: Path, worked: Sequence[Worked]) -> tuple[Path, Path]:
    """Write every case of a run, and the cases for a person.

    Returns:
        Where the two files are: every case, and the review list.

    Raises:
        PocError: If a file cannot be written.
    """
    outcomes = run_dir / OUTCOMES_FILE
    review = run_dir / REVIEW_FILE
    write_csv(
        outcomes,
        (
            "company",
            "number",
            "figure",
            "verdict",
            "model",
            "rows",
            "label",
            "filing",
            "reason",
            "refused_because",
            "turns",
            "input",
            "output",
            "cache_read",
            "cache_write",
            "cost_usd",
            "saved",
            "answer",
        ),
        [
            (
                each.company.name,
                each.company.number,
                each.outcome.case.partition("-")[2],
                each.outcome.verdict.value,
                each.outcome.model,
                answer_text(each.outcome),
                each.outcome.label,
                each.outcome.filing,
                each.outcome.reason,
                " | ".join(each.outcome.refusals),
                str(each.outcome.turns),
                str(each.outcome.usage.input),
                str(each.outcome.usage.output),
                str(each.outcome.usage.cache_read),
                str(each.outcome.usage.cache_write),
                f"{each.outcome.cost:.4f}",
                "yes" if each.outcome.saved else "no",
                str(each.answer),
            )
            for each in worked
        ],
        PocError,
    )
    write_csv(
        review,
        (
            "company",
            "number",
            "figure",
            "verdict",
            "reason",
            "refused_because",
            "rows_answered",
            "label",
            "filing",
            "answer",
        ),
        [
            (
                each.company.name,
                each.company.number,
                each.outcome.case.partition("-")[2],
                each.outcome.verdict.value,
                each.outcome.reason,
                " | ".join(each.outcome.refusals),
                answer_text(each.outcome),
                each.outcome.label,
                each.outcome.filing,
                str(each.answer),
            )
            for each in worked
            if each.outcome.verdict is not Verdict.KEPT
        ],
        PocError,
    )
    return outcomes, review
