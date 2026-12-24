"""The files the trial's check writes for a person to read (ADR 0068).

Four comma-separated files under ``data/poc/``, rewritten by every run and
sorted, so that two runs on the same files write the same bytes:

- ``figures.csv``: every row of every figure, one per quarter for a flow,
  with the tags and the report it rests on.
- ``years.csv``: each figure by fiscal year and for the trailing twelve
  months, which is what the screen reads and what an answer key is held
  against.
- ``problems.csv``: what the check found.
- ``scorecard.csv``: for each gate, whether it can be worked out, and which
  of its inputs it reads from the newest fiscal year because their newest
  twelve months cannot be formed (ADR 0092).

A company is named by its name and the SEC's number, and a report by the
SEC's number for it.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pyvalue.csv_file import write_csv
from pyvalue.poc.answer_key import Scored
from pyvalue.poc.cases import GateState
from pyvalue.poc.checks import Problem
from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Amount, Loaded
from pyvalue.statements.periods import Row

# Where the trial writes everything.
DEFAULT_POC_DIR: Path = Path("data") / "poc"

# What a period is called in ``years.csv`` when it is not a fiscal year.
TRAILING: str = "trailing_twelve_months"
FISCAL_YEAR: str = "fiscal_year"


@dataclass(frozen=True, slots=True)
class Checked:
    """One company after the load and the check.

    Attributes:
        filings: The company and its reports.
        loaded: Its figures.
        problems: What the check found.
        gates: Whether each gate can be worked out.
        other_basis: The quarterly reports left out because they print the
            company on another basis than its newest yearly report, after a
            business left it or joined it (ADR 0112). ``filings`` is without
            them.
    """

    filings: CompanyFilings
    loaded: Loaded
    problems: tuple[Problem, ...]
    gates: tuple[GateState, ...]
    other_basis: tuple[Report, ...] = ()


@dataclass(frozen=True, slots=True)
class CheckFiles:
    """Where the check's files are."""

    figures: Path
    years: Path
    problems: Path
    scorecard: Path


def _day(day: date | None) -> str:
    """A day as the files write it; empty for none."""
    return "" if day is None else day.isoformat()


def rests_on(checked: Checked, rows: Sequence[Row]) -> tuple[str, str]:
    """Say which tags and which report an amount rests on.

    Returns:
        The tags, each once, joined by a space: a tag read for a part of the
        company with the part in square brackets, and a number read from a
        page as its page and line, `page:ex13.htm#52` (ADR 0070); and the
        SEC's number of the newest report among those the amount rests on.
    """
    sources = [checked.loaded.sources[fact] for row in rows for fact in row.facts]
    tags = " ".join(dict.fromkeys(source.written for source in sources))
    newest = max((source.report for source in sources), default=None)
    filing = "" if newest is None else checked.filings.reports[newest].printed.report.filing
    return tags, filing


def _amount_row(
    checked: Checked, figure: str, kind: str, last_day: date, amount: Amount
) -> tuple[str, ...]:
    """One row of ``years.csv``."""
    company = checked.filings.company
    tags, filing = rests_on(checked, amount.rows)
    return (
        company.name,
        company.number,
        figure,
        kind,
        _day(last_day),
        str(amount.value),
        amount.currency,
        str(len(amount.rows)),
        tags,
        filing,
    )


@dataclass(frozen=True, slots=True)
class CheckLines:
    """One company's lines of the check's four files.

    They are what a run keeps of a company once it is done (ADR 0089): the
    reports and the figures themselves are let go, so a run over hundreds of
    companies holds text and not their reports.

    Attributes:
        figures: Its lines of ``figures.csv``.
        years: Its lines of ``years.csv``.
        problems: Its lines of ``problems.csv``.
        scorecard: Its lines of ``scorecard.csv``, in the order of the gates.
    """

    figures: tuple[tuple[str, ...], ...]
    years: tuple[tuple[str, ...], ...]
    problems: tuple[tuple[str, ...], ...]
    scorecard: tuple[tuple[str, ...], ...]


def check_lines(checked: Checked) -> CheckLines:
    """Return one company's lines of the check's four files."""
    figures: list[tuple[str, ...]] = []
    years: list[tuple[str, ...]] = []
    company = checked.filings.company
    loaded = checked.loaded
    for figure, rows in loaded.rows.items():
        for row in rows:
            tags, filing = rests_on(checked, (row,))
            figures.append(
                (
                    company.name,
                    company.number,
                    figure.value,
                    _day(row.first_day),
                    _day(row.last_day),
                    str(row.value),
                    row.currency,
                    row.found_as.value,
                    tags,
                    filing,
                )
            )
        for year in loaded.closed:
            amount = loaded.in_year(figure, year)
            if amount is not None and year.last_day is not None:
                years.append(_amount_row(checked, figure.value, FISCAL_YEAR, year.last_day, amount))
        trailing = loaded.trailing(figure)
        if trailing is not None:
            last_day = trailing.rows[-1].last_day
            years.append(_amount_row(checked, figure.value, TRAILING, last_day, trailing))
    problems = tuple(
        (
            company.name,
            company.number,
            each.figure.value,
            each.kind.value,
            _day(each.first_day),
            _day(each.last_day),
            "" if each.amount is None else str(each.amount),
            "yes" if each.asked else "no",
            each.detail,
        )
        for each in checked.problems
    )
    scorecard = tuple(
        (
            company.name,
            company.number,
            state.gate.key,
            "yes" if state.ready else "no",
            state.why,
            "; ".join(state.from_fiscal_year),
        )
        for state in checked.gates
    )
    return CheckLines(tuple(figures), tuple(years), problems, scorecard)


def write_check_lines(out_dir: Path, companies: Sequence[CheckLines]) -> CheckFiles:
    """Write the four files of a check from the companies' lines, replacing those before.

    The lines of the figures, the years and the problems are sorted over all
    companies, so the files do not depend on the order the companies are
    given in; the scorecard keeps that order.

    Raises:
        PocError: If a file cannot be written.
    """
    files = CheckFiles(
        out_dir / "figures.csv",
        out_dir / "years.csv",
        out_dir / "problems.csv",
        out_dir / "scorecard.csv",
    )
    write_csv(
        files.figures,
        (
            "company",
            "number",
            "figure",
            "first_day",
            "last_day",
            "amount",
            "currency",
            "found_as",
            "tags",
            "filing",
        ),
        sorted(line for each in companies for line in each.figures),
        PocError,
    )
    write_csv(
        files.years,
        (
            "company",
            "number",
            "figure",
            "period",
            "last_day",
            "amount",
            "currency",
            "rows",
            "tags",
            "filing",
        ),
        sorted(line for each in companies for line in each.years),
        PocError,
    )
    write_csv(
        files.problems,
        (
            "company",
            "number",
            "figure",
            "problem",
            "first_day",
            "last_day",
            "amount",
            "asked",
            "detail",
        ),
        sorted(line for each in companies for line in each.problems),
        PocError,
    )
    write_csv(
        files.scorecard,
        ("company", "number", "gate", "ready", "why", "from_fiscal_year"),
        # In the order of the companies and the gates, which is the order of
        # the document.
        [line for each in companies for line in each.scorecard],
        PocError,
    )
    return files


def write_check(out_dir: Path, companies: Sequence[Checked]) -> CheckFiles:
    """Write the four files of a check, replacing those of the run before.

    Raises:
        PocError: If a file cannot be written.
    """
    return write_check_lines(out_dir, [check_lines(each) for each in companies])


SCORE_FILE: str = "score.csv"


def write_score(out_dir: Path, scored: Sequence[Scored]) -> Path:
    """Write a state held against the answer key, one row of the key per line.

    Raises:
        PocError: If the file cannot be written.
    """
    path = out_dir / SCORE_FILE
    write_csv(
        path,
        (
            "company",
            "number",
            "figure",
            "period",
            "first_day",
            "last_day",
            "mark",
            "expected",
            "actual",
            "label",
            "filing",
            "note",
        ),
        [
            (
                each.row.company,
                each.row.number,
                each.row.figure.value,
                each.row.period.value,
                _day(each.row.first_day),
                _day(each.row.last_day),
                each.mark.value,
                "not_printed" if each.row.amount is None else str(each.row.amount),
                "" if each.actual is None else str(each.actual),
                each.row.label,
                each.row.filing,
                each.row.note,
            )
            for each in scored
        ],
        PocError,
    )
    return path
