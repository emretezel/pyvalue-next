"""One company of a run of the fixer, from its saved reports to what the run keeps of it.

A company is the unit a run works (ADR 0089). Nothing a company's work reads
or writes belongs to another company: a row holds for one company, and code
accepts an answer by checking that company again. So several companies can be
worked at the same time, each by one agent, and all they share is the ledger
and the model.

Code owns the order of work within a company (ADR 0068):

1. The company's saved reports are read, and it is loaded and checked with
   the rows kept so far.
2. Its first case not yet worked in this run is given to the fixer, or its
   saved answer is read.
3. The rows and the page amounts code kept are applied, the company is
   checked again, and the next case is taken. A row often settles more than
   its own case: a debt total follows its parts. That is why the cases of one
   company go one after another and never side by side.

What comes back is small: counts, the cases without their conversations, the
rows and amounts that were kept, and the lines of the check's files. The
reports and the figures are let go with the company, so a run over hundreds
of companies holds no more than the companies it is working.

Two things end a company's work before its last case. The ledger at its
limit: no case is started, and a case the limit cut short in the middle of
its conversation is no answer. It is not saved, so the next run asks it
again from its start. And the run's sign that it is being left: the case
under way ends and is saved, and no further one is taken.

Author: Emre Tezel
"""

import threading
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path

from pyvalue.poc.agent.answers import answer_file, load_answer, save_answer
from pyvalue.poc.agent.conversation import Model
from pyvalue.poc.agent.fixer import Verdict, fix
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.agent.loop import Stopped
from pyvalue.poc.agent.output import Worked
from pyvalue.poc.agent.tools import Desk
from pyvalue.poc.cases import cases
from pyvalue.poc.companies import Company
from pyvalue.poc.filings import read_filings
from pyvalue.poc.mapping import PlainMapping
from pyvalue.poc.output import Checked, CheckLines, check_lines
from pyvalue.poc.overrides import StoredRow, rows_of
from pyvalue.poc.page_amounts import StoredAmount, amounts_of
from pyvalue.poc.pipeline import checked


@dataclass(frozen=True, slots=True)
class Run:
    """What every company of one run is worked with.

    Attributes:
        sources_dir: The folder of everything downloaded.
        folder: The run's own folder, where its answers are kept.
        name: The run's name, for the ledger.
        mapping: The plain mapping.
        model: The model to ask. Agents that work side by side share it.
        ledger: Where every request is written, and which says when to stop.
            Agents that work side by side share it.
        today: The day written on the rows code keeps.
        settings: The run's settings that change an answer, such as the
            effort, for the saved answers' names.
        stop: Set when the run is being left, by an error or because the
            person running it interrupted it. A company under way then takes
            no further case. What comes back of it is not used: the run keeps
            nothing of a company it did not see to its end, but the answers
            given so far are in their files.
    """

    sources_dir: Path
    folder: Path
    name: str
    mapping: PlainMapping
    model: Model
    ledger: Ledger
    today: date
    settings: str
    stop: threading.Event = field(default_factory=threading.Event)


@dataclass(frozen=True, slots=True)
class State:
    """How much of one company the screen can read, at one moment of a run.

    Attributes:
        gates_ready: How many gates can be worked out.
        gates: How many gates there are.
        cases: How many cases there are for the agent.
    """

    gates_ready: int
    gates: int
    cases: int


@dataclass(frozen=True, slots=True)
class CompanyWorked:
    """What a run keeps of one company it has worked.

    Attributes:
        company: The company.
        worked: Its cases that were worked, in order, without their
            conversations: those are in the answers' files.
        rows: The rows code kept in this run, in the order they were kept.
            The rows the run's file held before are not among them.
        amounts: The amounts read from a page that code kept in this run.
        before: The company as the plain load and the check leave it,
            without any row.
        after: The company with every row the run has for it.
        lines: Its lines of the check's files, with those rows.
        stopped_for_money: Whether cases were left because the ledger
            reached its limit.
    """

    company: Company
    worked: tuple[Worked, ...]
    rows: tuple[StoredRow, ...]
    amounts: tuple[StoredAmount, ...]
    before: State
    after: State
    lines: CheckLines
    stopped_for_money: bool


def _state(company: Company, state: Checked) -> State:
    """Count what a run reports of one company after a check."""
    return State(
        sum(1 for gate in state.gates if gate.ready),
        len(state.gates),
        len(cases(company, state.problems)),
    )


def work_company(
    run: Run,
    company: Company,
    rows: Sequence[StoredRow] = (),
    amounts: Sequence[StoredAmount] = (),
) -> CompanyWorked:
    """Work the cases of one company with the run's model, one after another.

    Args:
        run: What the run works every company with.
        company: The company.
        rows: The company's rows the run's file held at its start. They are
            applied before the first case, so a case they settled is no case.
        amounts: The company's page amounts the run's file held at its start.

    Raises:
        PocError: If the model cannot be asked, or a file cannot be read or
            written.
        SourceError: If a saved filing cannot be read.
    """
    filings = read_filings(run.sources_dir, company)
    before = _state(company, checked(filings, run.mapping))
    stored = list(rows)
    quoted = list(amounts)
    worked: list[Worked] = []
    tried: set[str] = set()
    stopped_for_money = False
    while True:
        kept = rows_of(stored, company.number)
        kept_amounts = amounts_of(quoted, company.number)
        state = checked(filings, run.mapping, kept, kept_amounts)
        waiting = [each for each in cases(company, state.problems) if each.key not in tried]
        if not waiting or run.stop.is_set():
            break
        case = waiting[0]
        tried.add(case.key)
        desk = Desk(filings, run.mapping, kept, case, state, kept_amounts)
        path = answer_file(run.folder, desk, run.model.name, run.settings)
        outcome = load_answer(path)
        if outcome is None:
            if not run.ledger.open:
                stopped_for_money = True
                break
            outcome = fix(desk, run.model, run.ledger, run.name)
            if outcome.talk is not None and outcome.talk.stopped is Stopped.MONEY:
                # The limit was reached in the middle of the conversation,
                # by this agent's requests or by those of the agents beside
                # it (ADR 0089). That is no answer: saved, it would be read
                # back as "not settled" by every later run and never asked
                # again. The case is left like those after it.
                stopped_for_money = True
                break
            save_answer(path, outcome)
            # The conversation is in the answer's file now. It holds every
            # page the model was shown, so a run over hundreds of companies
            # does not keep it in memory as well.
            outcome = replace(outcome, talk=None)
        if outcome.verdict is Verdict.KEPT:
            stored.extend(
                StoredRow(
                    company.name,
                    company.number,
                    row,
                    case.key,
                    outcome.model,
                    run.today,
                    outcome.label,
                    outcome.filing,
                    outcome.reason,
                )
                for row in outcome.rows
            )
            quoted.extend(
                StoredAmount(
                    company.name,
                    company.number,
                    amount,
                    case.key,
                    outcome.model,
                    run.today,
                    outcome.reason,
                )
                for amount in outcome.amounts
            )
        worked.append(Worked(company, outcome, path))
    # `state` is the company with every row there is: it was checked after the
    # last row was kept, and nothing was kept since.
    return CompanyWorked(
        company=company,
        worked=tuple(worked),
        rows=tuple(stored[len(rows) :]),
        amounts=tuple(quoted[len(amounts) :]),
        before=before,
        after=_state(company, state),
        lines=check_lines(state),
        stopped_for_money=stopped_for_money,
    )
