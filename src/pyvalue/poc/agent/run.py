"""A run of the fixer over the trial's companies: what ``pyvalue poc fix`` calls (ADR 0068).

A run works several companies at the same time, each by one agent (ADR 0089),
and each as ``company`` describes: read, loaded, checked, and its cases given
to the fixer one after another. Nothing a company's work touches belongs to
another company, so the agents share only the ledger and the model, and the
run's files are the same bytes however many agents worked. What a run adds is
what the companies have in common:

- The run's own folder, ``runs/<name>`` in the trial's folder, so that the
  same cases can be run on several models and compared.
- The rows and the page amounts code kept (ADR 0070). They are written to the
  run's files each time a company is done, so that a run that stops keeps
  what its finished companies gave. The answers of a company under way are
  kept as well, each in its own file.
- The ledger. A run stops making requests when it reaches its limit; what is
  left is not worked, and the outcome says so.
- The files for a person: every case, the cases not settled, and the check's
  four files with the rows applied.

Running it again with the same name continues it: kept rows are applied,
saved answers are read, and only what is new is asked.

A company is read when its turn comes and let go when it is done: the run
keeps of it only what its files need (ADR 0089).

A company whose work fails does not stop the others. It is listed with the
reason, and the next run works it: what was answered is in its files. Only
several failures in a row stop a run, since then the fault is not a
company's: the sign-in is missing, the API cannot be reached, or the
organization's limit of the month is spent.

Author: Emre Tezel
"""

import time
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import Future
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

from pyvalue.errors import PyvalueError
from pyvalue.poc.agent.company import CompanyWorked, Run, work_company
from pyvalue.poc.agent.conversation import Model
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.agent.output import Worked, write_outcomes
from pyvalue.poc.companies import COMPANIES, Company
from pyvalue.poc.filings import Progress
from pyvalue.poc.mapping import PlainMapping, packaged_plain_mapping
from pyvalue.poc.output import CheckFiles, write_check_lines
from pyvalue.poc.overrides import ROWS_FILE, StoredRow, read_rows, write_rows
from pyvalue.poc.page_amounts import AMOUNTS_FILE, StoredAmount, read_amounts, write_amounts
from pyvalue.poc.pipeline import reports_saved
from pyvalue.side_by_side import work_side_by_side

RUNS_FOLDER: str = "runs"

# How many companies are worked at the same time where a run does not say
# (ADR 0089). An agent waits for the model 39 seconds in 40, and writes about
# 12,000 tokens a minute; eight of them stay at a quarter to a third of the
# lowest limits the API gives an organization for Claude Haiku 5.5.
AGENTS_SIDE_BY_SIDE: int = 8

# How many companies in a row may fail before the run starts no further one.
# One company can fail by itself: a saved report that cannot be read, a
# request that failed after all its tries. Five in a row do not: the fault is
# then with the sign-in, the network or the API, and every further company
# would only read its reports to fail the same way. In a row is in the order
# they end, which side by side is not quite the order they were started in.
FAILURES_IN_A_ROW_THAT_STOP_A_RUN: int = 5


@dataclass(frozen=True, slots=True)
class Failed:
    """A company a run could not work to its end.

    Attributes:
        company: The company.
        reason: Why, in the words of the error.
    """

    company: Company
    reason: str


@dataclass(frozen=True, slots=True)
class FixOutcome:
    """What a run of the fixer gave.

    Attributes:
        run_dir: The run's folder.
        companies: What the run keeps of each company it worked, in the
            order the companies were given.
        files: Where the check's files of the state after are.
        outcomes: Where every case is listed.
        review: Where the cases for a person are listed.
        spent: What the run's requests cost, in US dollars.
        seconds: How long the run took.
        failed: The companies whose work failed, in the order the companies
            were given. Nothing of them is in the run's files; their answers
            so far are kept, and the next run works them.
        stopped_early: Whether so many companies failed in a row that no
            further one was started.
    """

    run_dir: Path
    companies: tuple[CompanyWorked, ...]
    files: CheckFiles
    outcomes: Path
    review: Path
    spent: Decimal
    seconds: float
    failed: tuple[Failed, ...] = ()
    stopped_early: bool = False

    @property
    def worked(self) -> tuple[Worked, ...]:
        """Every case that was worked, in the order of the companies and of their cases."""
        return tuple(case for each in self.companies for case in each.worked)

    @property
    def stopped_for_money(self) -> bool:
        """Whether cases were left because the ledger reached its limit."""
        return any(each.stopped_for_money for each in self.companies)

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
        return sum(len(each.rows) for each in self.companies)

    @property
    def amounts_kept(self) -> int:
        """How many amounts read from a page code kept in this run."""
        return sum(len(each.amounts) for each in self.companies)

    @property
    def gates_before(self) -> tuple[int, int]:
        """How many gates could be worked out before the run, and how many there are."""
        return (
            sum(each.before.gates_ready for each in self.companies),
            sum(each.before.gates for each in self.companies),
        )

    @property
    def gates_after(self) -> tuple[int, int]:
        """How many gates can be worked out with the run's rows."""
        return (
            sum(each.after.gates_ready for each in self.companies),
            sum(each.after.gates for each in self.companies),
        )

    @property
    def cases_before(self) -> int:
        """How many cases there were without any row."""
        return sum(each.before.cases for each in self.companies)

    @property
    def cases_after(self) -> int:
        """How many cases are left with the run's rows."""
        return sum(each.after.cases for each in self.companies)


def _write_kept(
    run_dir: Path,
    rows_at_start: Sequence[StoredRow],
    amounts_at_start: Sequence[StoredAmount],
    done: Sequence[CompanyWorked],
) -> None:
    """Write the run's rows and page amounts: those it started with, then those it kept.

    The new ones follow in the order of the companies, each company's in the
    order they were kept. The file of the rows is written once an answer was
    kept, and that of the page amounts once one was: a run that keeps nothing
    leaves no empty file.
    """
    if any(case.outcome.verdict is Verdict.KEPT for each in done for case in each.worked):
        rows = [row for each in done for row in each.rows]
        write_rows(run_dir / ROWS_FILE, [*rows_at_start, *rows])
    amounts = [amount for each in done for amount in each.amounts]
    if amounts:
        write_amounts(run_dir / AMOUNTS_FILE, [*amounts_at_start, *amounts])


@dataclass(slots=True)
class _Tally:
    """What a run has of its companies so far. Only the thread that starts them writes it.

    Attributes:
        done: What the run keeps of each company that was worked, by the
            SEC's number.
        failed: Each company whose work failed, by the SEC's number.
        in_a_row: How many of the last companies failed, one after the other.
        stopped_early: Whether so many failed in a row that no further
            company was started.
    """

    done: dict[str, CompanyWorked] = field(default_factory=dict)
    failed: dict[str, Failed] = field(default_factory=dict)
    in_a_row: int = 0
    stopped_early: bool = False

    def note(self, company: Company, ended: Future[CompanyWorked]) -> None:
        """Take in one company whose work has ended.

        An error that is not pyvalue's own is raised here: it is a fault of
        the code, and no list of failed companies should hide it.
        """
        try:
            worked = ended.result()
        except PyvalueError as failure:
            self.failed[company.number] = Failed(company, str(failure))
            self.in_a_row += 1
            if self.in_a_row >= FAILURES_IN_A_ROW_THAT_STOP_A_RUN:
                self.stopped_early = True
            return
        self.done[company.number] = worked
        # A company whose every answer was read from its file made no
        # request, and says nothing about whether the API can be asked.
        if any(not case.outcome.saved for case in worked.worked):
            self.in_a_row = 0


def _in_order[Kept](companies: Sequence[Company], kept: dict[str, Kept]) -> list[Kept]:
    """Return what is kept by company, in the order the companies were given, not ended."""
    return [kept[company.number] for company in companies if company.number in kept]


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
    agents: int = AGENTS_SIDE_BY_SIDE,
    progress: Progress | None = None,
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
        companies: The companies, each once; every company of the trial
            when not given.
        mapping: The plain mapping; the shipped one when not given.
        agents: How many companies are worked at the same time. With one,
            they are worked in the order given. The files are the same
            whatever the number.
        progress: Told after each company how many have ended, and how many
            there are.

    Raises:
        PocError: If nothing is saved for a company, or a file of the run
            cannot be read or written. An error in the work of one company
            is not raised: the company is in the outcome's ``failed``.
    """
    started = time.monotonic()
    run_dir = out_dir / RUNS_FOLDER / run
    setup = Run(
        sources_dir=sources_dir,
        folder=run_dir,
        name=run,
        mapping=packaged_plain_mapping() if mapping is None else mapping,
        model=model,
        ledger=ledger,
        today=today,
        settings=settings,
    )
    rows_at_start = read_rows(run_dir / ROWS_FILE)
    amounts_at_start = read_amounts(run_dir / AMOUNTS_FILE)
    # Before the first company is read: a company whose reports were never
    # downloaded is told now, and not after an hour of work on the others.
    reports_saved(sources_dir, companies)

    spent_at_start = ledger.spent
    tally = _Tally()
    ended_so_far = 0

    def work(company: Company) -> CompanyWorked:
        # In a thread of its own. It reads what the run started with and
        # writes nothing the run holds: what it gives comes back as a whole.
        return work_company(
            setup,
            company,
            [each for each in rows_at_start if each.number == company.number],
            [each for each in amounts_at_start if each.number == company.number],
        )

    def keep(company: Company, ended: Future[CompanyWorked]) -> bool:
        nonlocal ended_so_far
        tally.note(company, ended)
        # The files follow the order of the companies, whichever ended first,
        # so they are the same bytes however many agents worked (ADR 0089).
        _write_kept(run_dir, rows_at_start, amounts_at_start, _in_order(companies, tally.done))
        ended_so_far += 1
        if progress is not None:
            progress(ended_so_far, len(companies))
        return not tally.stopped_early

    # Left by an error or an interruption, the agents under way are told, and
    # end with the case they are on in place of their whole company.
    work_side_by_side(companies, work, agents, keep, threads="agent", leaving=setup.stop)

    done = _in_order(companies, tally.done)
    outcomes, review = write_outcomes(run_dir, [case for each in done for case in each.worked])
    return FixOutcome(
        run_dir=run_dir,
        companies=tuple(done),
        files=write_check_lines(run_dir, [each.lines for each in done]),
        outcomes=outcomes,
        review=review,
        spent=ledger.spent - spent_at_start,
        seconds=time.monotonic() - started,
        failed=tuple(_in_order(companies, tally.failed)),
        stopped_early=tally.stopped_early,
    )
