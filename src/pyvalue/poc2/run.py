"""A run of the second trial: some companies, their conversations, and the files (ADR 0139, 0141).

A company is read from its saved reports, laid out, and asked what kind of
company it is, and for each figure the run names, which lines the figure is
read from. A conversation that a run of the same name already held is not
held again: its saved answer is judged again by code, with no request.

Companies are worked side by side, each by one agent, as in the first trial
(ADR 0089). The files are written in the order the companies were given, so
they are the same however many agents worked.

Author: Emre Tezel
"""

import time
from collections.abc import Callable, Sequence
from concurrent.futures import Future
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from pathlib import Path

from pyvalue.errors import PyvalueError
from pyvalue.poc.agent.conversation import Model
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc.companies import Company
from pyvalue.poc.filings import read_filings
from pyvalue.poc.pages import Pages
from pyvalue.poc2.answers import Saved, answer_file, load_answer, save_answer
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.prompt import KIND_VERSION
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.tools import Desk, desk_of
from pyvalue.poc2.work import (
    KIND,
    MAX_TURNS,
    FigureOutcome,
    KindOutcome,
    Spent,
    replay_figure,
    replay_kind,
    work_figure,
    work_kind,
)
from pyvalue.side_by_side import work_side_by_side

# Where the second trial keeps its files, its runs and its ledger.
DEFAULT_POC2_DIR: Path = Path("data/poc2")
RUNS_FOLDER: str = "runs"
LEDGER_FILE: str = "ledger.csv"

# The most the second trial's ledger may reach: the author's word of
# 2026-12-25 (ADR 0138, decision 5).
DEFAULT_LIMIT: Decimal = Decimal(55)

# How many companies are worked at the same time when a run is not told.
AGENTS_SIDE_BY_SIDE: int = 4

# Told after each company how many have ended, and how many there are.
type Progress = Callable[[int, int], None]


@dataclass(frozen=True, slots=True)
class Run:
    """What every company of a run is worked with.

    Attributes:
        sources_dir: The folder of everything downloaded.
        folder: The run's folder.
        name: The run's name, for the ledger.
        model: The model to ask.
        ledger: Where every request is written, and which says when to stop.
        figures: The figures every company is asked for, in the order they
            are asked.
        settings: The settings that change an answer, for the saved
            answers' names.
        max_turns: The most requests a conversation may take.
        asks_kind: Whether the conversation on the kind of company is held.
    """

    sources_dir: Path
    folder: Path
    name: str
    model: Model
    ledger: Ledger
    figures: tuple[FigureSpec, ...]
    settings: str = ""
    max_turns: int = MAX_TURNS
    asks_kind: bool = True


@dataclass(frozen=True, slots=True)
class CompanyWorked:
    """One company, and how its conversations ended.

    Attributes:
        company: The company.
        days: The days a balance is wanted on.
        kind: How the conversation on its kind ended; None where the run
            holds none (ADR 0143).
        figures: How the conversation on each figure ended, in the order the
            figures were asked for.
    """

    company: Company
    days: tuple[date, ...]
    kind: KindOutcome | None
    figures: tuple[FigureOutcome, ...]

    @property
    def _all_spent(self) -> tuple[Spent, ...]:
        """What each of its conversations took."""
        kind = () if self.kind is None else (self.kind.spent,)
        return (*kind, *(each.spent for each in self.figures))

    @property
    def stopped_for_money(self) -> bool:
        """Whether the money limit ended one of its conversations."""
        return any(each.stopped_for_money for each in self._all_spent)

    @property
    def spent(self) -> Decimal:
        """What its conversations cost in this run: nothing for an answer replayed."""
        return sum((each.cost for each in self._all_spent if not each.replayed), Decimal(0))


@dataclass(frozen=True, slots=True)
class Failed:
    """A company whose work failed.

    Attributes:
        company: The company.
        reason: Why, in words.
    """

    company: Company
    reason: str


@dataclass(frozen=True, slots=True)
class RunOutcome:
    """What a run came to.

    Attributes:
        run_dir: The run's folder.
        companies: The companies worked, in the order they were given.
        failed: The companies whose work failed.
        seconds: How long the run took.
    """

    run_dir: Path
    companies: tuple[CompanyWorked, ...]
    failed: tuple[Failed, ...]
    seconds: float

    @property
    def spent(self) -> Decimal:
        """What the run cost, in US dollars."""
        return sum((each.spent for each in self.companies), Decimal(0))

    @property
    def stopped_for_money(self) -> bool:
        """Whether the money limit ended a conversation of the run."""
        return any(each.stopped_for_money for each in self.companies)


def _kind(run: Run, desk: Desk, pages: Pages) -> KindOutcome:
    """Give the kind of one company: from its saved answer, else by asking."""
    path = answer_file(run.folder, desk.filings, KIND, KIND_VERSION, run.model.name, run.settings)
    saved = load_answer(path)
    if saved is not None:
        replayed = _kind_again(desk, saved, pages)
        if replayed is not None:
            return replayed
    outcome = work_kind(desk, run.model, run.ledger, run.name, max_turns=run.max_turns, pages=pages)
    if not outcome.spent.stopped_for_money:
        save_answer(
            path,
            desk.filings,
            KIND,
            KIND_VERSION,
            run.model.name,
            run.settings,
            outcome.verdict,
            outcome.note,
            outcome.arguments,
            outcome.spent,
        )
    return outcome


def _kind_again(desk: Desk, saved: Saved, pages: Pages) -> KindOutcome | None:
    """Judge a saved answer on the kind again; None where it is no answer in today's form."""
    if saved.arguments is None:
        return KindOutcome(saved.verdict, note=saved.note, spent=saved.spent)
    try:
        return replace(replay_kind(desk, saved.arguments, pages), spent=saved.spent)
    except ToolError:
        return None


def _figure(run: Run, spec: FigureSpec, desk: Desk, pages: Pages) -> FigureOutcome:
    """Give one figure of one company: from its saved answer, else by asking."""
    path = answer_file(
        run.folder, desk.filings, spec.key, spec.version, run.model.name, run.settings
    )
    saved = load_answer(path)
    if saved is not None:
        replayed = _figure_again(spec, desk, saved, pages)
        if replayed is not None:
            return replayed
    outcome = work_figure(
        spec, desk, run.model, run.ledger, run.name, max_turns=run.max_turns, pages=pages
    )
    if not outcome.spent.stopped_for_money:
        save_answer(
            path,
            desk.filings,
            spec.key,
            spec.version,
            run.model.name,
            run.settings,
            outcome.verdict,
            outcome.note,
            outcome.arguments,
            outcome.spent,
        )
    return outcome


def _figure_again(spec: FigureSpec, desk: Desk, saved: Saved, pages: Pages) -> FigureOutcome | None:
    """Judge a saved answer on a figure again; None where it is no answer in today's form."""
    if saved.arguments is None:
        return FigureOutcome(spec, saved.verdict, note=saved.note, spent=saved.spent)
    try:
        return replace(replay_figure(spec, desk, saved.arguments, pages), spent=saved.spent)
    except ToolError:
        return None


def work_company(run: Run, company: Company) -> CompanyWorked:
    """Work one company: read its reports, and hold or replay its conversations.

    Args:
        run: What the run works every company with.
        company: The company.

    Raises:
        Poc2Error: If no report of the company is saved, or a file of the
            run cannot be read or written.
        PocError: If the model cannot be asked, or the ledger not written.
        SourceError: If a saved filing cannot be read.
    """
    filings = read_filings(run.sources_dir, company)
    if not filings.reports:
        raise Poc2Error(f"no yearly or quarterly report of {company.name} is saved")
    desk = desk_of(filings, run.figures)
    # One reading of a page serves every conversation.
    pages = Pages()
    kind = _kind(run, desk, pages) if run.asks_kind else None
    # A share count is asked on the reports read in shares (ADR 0168).
    figures = tuple(_figure(run, spec, desk.for_figure(spec), pages) for spec in run.figures)
    return CompanyWorked(company, desk.days, kind, figures)


def run_companies(
    sources_dir: Path,
    out_dir: Path,
    model: Model,
    ledger: Ledger,
    *,
    run: str,
    companies: Sequence[Company],
    figures: Sequence[FigureSpec],
    settings: str = "",
    agents: int = AGENTS_SIDE_BY_SIDE,
    max_turns: int = MAX_TURNS,
    asks_kind: bool = True,
    progress: Progress | None = None,
) -> RunOutcome:
    """Work some companies with a model, several at a time.

    Args:
        sources_dir: The folder of everything downloaded.
        out_dir: The second trial's folder; the run is under ``runs/<run>``.
        model: The model to ask.
        ledger: Where every request is written, and which says when to stop.
        run: The run's name.
        companies: The companies, each once.
        figures: The figures every company is asked for, each once.
        settings: The settings that change an answer, such as the effort.
        agents: How many companies are worked at the same time.
        max_turns: The most requests a conversation may take.
        asks_kind: Whether the conversation on the kind of company is held.
        progress: Told after each company how many have ended.

    Returns:
        The companies worked, in the order given, and those that failed. An
        error in the work of one company is not raised: the company is among
        the failed, and the others are worked all the same.
    """
    started = time.monotonic()
    run_dir = out_dir / RUNS_FOLDER / run
    setup = Run(
        sources_dir, run_dir, run, model, ledger, tuple(figures), settings, max_turns, asks_kind
    )
    done: dict[str, CompanyWorked] = {}
    failed: dict[str, Failed] = {}

    def keep(company: Company, ended: Future[CompanyWorked]) -> bool:
        try:
            done[company.number] = ended.result()
        except PyvalueError as failure:
            failed[company.number] = Failed(company, str(failure))
        if progress is not None:
            progress(len(done) + len(failed), len(companies))
        # Once the money is spent no further company is started: each would
        # end at its first request.
        return ledger.open

    work_side_by_side(
        companies, lambda company: work_company(setup, company), agents, keep, threads="agent2"
    )
    return RunOutcome(
        run_dir=run_dir,
        companies=tuple(done[each.number] for each in companies if each.number in done),
        failed=tuple(failed[each.number] for each in companies if each.number in failed),
        seconds=time.monotonic() - started,
    )
