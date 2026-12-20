"""A run of the fixer over the trial's companies: what ``pyvalue poc fix`` calls (ADR 0068).

Code owns the order of work. For each company:

1. The company is loaded and checked with the rows kept so far.
2. Its first case not yet worked in this run is given to the fixer, or its
   saved answer is read.
3. Rows that code kept are written to the run's file at once, so that a run
   that stops keeps what it has. So are the amounts an answer read from a
   page, to a file of their own (ADR 0070).
4. The company is checked again, and the next case is taken. A row often
   settles more than its own case: a debt total follows its parts.

A run stops making requests when the ledger reaches its limit; what is left
is not worked, and the outcome says so. Everything a run writes is under its
own folder, ``runs/<name>`` in the trial's folder, so that the same cases can
be run on several models and compared. Running it again with the same name
continues it: kept rows are applied, saved answers are read, and only what
is new is asked.

Author: Emre Tezel
"""

import time
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from pyvalue.poc.agent.answers import answer_file, load_answer, save_answer
from pyvalue.poc.agent.conversation import Model
from pyvalue.poc.agent.fixer import Verdict, fix
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.agent.output import Worked, write_outcomes
from pyvalue.poc.agent.tools import Desk
from pyvalue.poc.cases import cases
from pyvalue.poc.filings import COMPANIES, Company, Progress
from pyvalue.poc.mapping import PlainMapping, packaged_plain_mapping
from pyvalue.poc.output import Checked, CheckFiles, write_check
from pyvalue.poc.overrides import ROWS_FILE, StoredRow, read_rows, rows_of, write_rows
from pyvalue.poc.page_amounts import (
    AMOUNTS_FILE,
    StoredAmount,
    amounts_of,
    read_amounts,
    write_amounts,
)
from pyvalue.poc.pipeline import checked, read_companies

RUNS_FOLDER: str = "runs"


@dataclass(frozen=True, slots=True)
class FixOutcome:
    """What a run of the fixer gave.

    Attributes:
        run_dir: The run's folder.
        worked: Every case that was worked, in order.
        before: Each company as the plain load and the check leave it,
            without any row.
        after: Each company with the rows the run's file holds.
        files: Where the check's files of the state after are.
        outcomes: Where every case is listed.
        review: Where the cases for a person are listed.
        spent: What the run's requests cost, in US dollars.
        stopped_for_money: Whether cases were left because the ledger
            reached its limit.
        seconds: How long the run took.
    """

    run_dir: Path
    worked: tuple[Worked, ...]
    before: tuple[Checked, ...]
    after: tuple[Checked, ...]
    files: CheckFiles
    outcomes: Path
    review: Path
    spent: Decimal
    stopped_for_money: bool
    seconds: float

    @property
    def verdicts(self) -> Counter[Verdict]:
        """How many cases ended each way."""
        return Counter(each.outcome.verdict for each in self.worked)

    @property
    def asked(self) -> int:
        """How many cases a model was asked about; the others were read from saved answers."""
        return sum(1 for each in self.worked if not each.outcome.saved)

    @property
    def rows_kept(self) -> int:
        """How many rows code kept in this run."""
        return sum(
            len(each.outcome.rows) for each in self.worked if each.outcome.verdict is Verdict.KEPT
        )

    @property
    def amounts_kept(self) -> int:
        """How many amounts read from a page code kept in this run."""
        return sum(
            len(each.outcome.amounts)
            for each in self.worked
            if each.outcome.verdict is Verdict.KEPT
        )

    @staticmethod
    def _ready(states: Sequence[Checked]) -> tuple[int, int]:
        gates = [state for each in states for state in each.gates]
        return sum(1 for state in gates if state.ready), len(gates)

    @property
    def gates_before(self) -> tuple[int, int]:
        """How many gates could be worked out before the run, and how many there are."""
        return self._ready(self.before)

    @property
    def gates_after(self) -> tuple[int, int]:
        """How many gates can be worked out with the run's rows."""
        return self._ready(self.after)

    @staticmethod
    def _open(states: Sequence[Checked]) -> int:
        return sum(len(cases(each.filings.company, each.problems)) for each in states)

    @property
    def cases_before(self) -> int:
        """How many cases there were without any row."""
        return self._open(self.before)

    @property
    def cases_after(self) -> int:
        """How many cases are left with the run's rows."""
        return self._open(self.after)


def fix_companies(
    sources_dir: Path,
    out_dir: Path,
    model: Model,
    ledger: Ledger,
    *,
    run: str,
    today: date,
    settings: str = "",
    companies: Sequence[Company] = COMPANIES,
    mapping: PlainMapping | None = None,
    reports_progress: Progress | None = None,
    cases_progress: Progress | None = None,
) -> FixOutcome:
    """Work the cases of the trial's companies with a model, and write what came of it.

    Args:
        sources_dir: The folder of everything downloaded.
        out_dir: The trial's folder; the run writes under ``runs/<run>``.
        model: The model to ask.
        ledger: Where every request is written, and which says when to stop.
        run: The run's name.
        today: The day written on the rows code keeps.
        settings: The run's settings that change an answer, such as the
            effort, for the saved answers' names.
        companies: The companies; every company of the trial when not given.
        mapping: The plain mapping; the shipped one when not given.
        reports_progress: Told after each saved filing how far the reading is.
        cases_progress: Told after each case how far the work is, against
            the number of cases there were at the start.

    Raises:
        PocError: If nothing is saved for a company, the model cannot be
            asked, or a file cannot be read or written.
        SourceError: If a saved filing cannot be read.
    """
    started = time.monotonic()
    plain = packaged_plain_mapping() if mapping is None else mapping
    run_dir = out_dir / RUNS_FOLDER / run
    stored = list(read_rows(run_dir / ROWS_FILE))
    quoted = list(read_amounts(run_dir / AMOUNTS_FILE))
    every = read_companies(sources_dir, companies, reports_progress)
    before = tuple(checked(filings, plain) for filings in every)
    total = sum(len(cases(each.filings.company, each.problems)) for each in before)

    worked: list[Worked] = []
    spent_at_start = ledger.spent
    stopped_for_money = False
    for filings in every:
        company = filings.company
        tried: set[str] = set()
        while True:
            kept = rows_of(stored, company.number)
            kept_amounts = amounts_of(quoted, company.number)
            state = checked(filings, plain, kept, kept_amounts)
            waiting = [each for each in cases(company, state.problems) if each.key not in tried]
            if not waiting:
                break
            case = waiting[0]
            tried.add(case.key)
            desk = Desk(filings, plain, kept, case, state, kept_amounts)
            path = answer_file(run_dir, desk, model.name, settings)
            outcome = load_answer(path)
            if outcome is None:
                if not ledger.open:
                    stopped_for_money = True
                    break
                outcome = fix(desk, model, ledger, run)
                save_answer(path, outcome)
            if outcome.verdict is Verdict.KEPT:
                stored.extend(
                    StoredRow(
                        company.name,
                        company.number,
                        row,
                        case.key,
                        outcome.model,
                        today,
                        outcome.label,
                        outcome.filing,
                        outcome.reason,
                    )
                    for row in outcome.rows
                )
                write_rows(run_dir / ROWS_FILE, stored)
                if outcome.amounts:
                    quoted.extend(
                        StoredAmount(
                            company.name,
                            company.number,
                            amount,
                            case.key,
                            outcome.model,
                            today,
                            outcome.reason,
                        )
                        for amount in outcome.amounts
                    )
                    write_amounts(run_dir / AMOUNTS_FILE, quoted)
            worked.append(Worked(company, outcome, path))
            if cases_progress is not None:
                cases_progress(min(len(worked), total), total)

    after = tuple(
        checked(
            filings,
            plain,
            rows_of(stored, filings.company.number),
            amounts_of(quoted, filings.company.number),
        )
        for filings in every
    )
    outcomes, review = write_outcomes(run_dir, worked)
    return FixOutcome(
        run_dir=run_dir,
        worked=tuple(worked),
        before=before,
        after=after,
        files=write_check(run_dir, after),
        outcomes=outcomes,
        review=review,
        spent=ledger.spent - spent_at_start,
        stopped_for_money=stopped_for_money,
        seconds=time.monotonic() - started,
    )
