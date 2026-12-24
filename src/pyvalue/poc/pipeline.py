"""The trial's runs, from start to finish: what the ``pyvalue poc`` commands call (ADR 0068).

``check_companies`` reads the saved reports of the trial's companies, makes
their figures with the plain load, checks them against what the screen reads,
and writes the files of ``output``. It makes no request and asks no model,
and running it again writes the same files. The rows the agent wrote and code
kept are read from their file and applied by the load: a check after the
agent's run shows the figures with them.

Author: Emre Tezel
"""

import time
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pyvalue.poc.answer_key import KeyRow, Mark, Scored, packaged_answer_key, score
from pyvalue.poc.basis import on_one_basis
from pyvalue.poc.cases import cases, scorecard
from pyvalue.poc.checks import ProblemKind, check
from pyvalue.poc.companies import COMPANIES, Company
from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import CompanyFilings, Progress, read_filings, saved_reports
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping, packaged_plain_mapping
from pyvalue.poc.output import Checked, CheckFiles, write_check, write_score
from pyvalue.poc.overrides import ROWS_FILE, AgentRow, StoredRow, read_rows, rows_of
from pyvalue.poc.page_amounts import (
    AMOUNTS_FILE,
    PageAmount,
    StoredAmount,
    amounts_of,
    read_amounts,
)


@dataclass(frozen=True, slots=True)
class CheckOutcome:
    """What a check of the trial's companies gave.

    Attributes:
        companies: Each company after the load and the check.
        files: Where the files are.
        seconds: How long the run took.
        agent_rows: How many rows of the agent were read and applied.
        page_amounts: How many amounts the agent read from pages were read
            and applied (ADR 0070).
    """

    companies: tuple[Checked, ...]
    files: CheckFiles
    seconds: float
    agent_rows: int = 0
    page_amounts: int = 0

    @property
    def reports(self) -> int:
        """How many reports were read."""
        return sum(len(each.filings.reports) for each in self.companies)

    @property
    def rows(self) -> int:
        """How many rows of figures were made."""
        return sum(len(rows) for each in self.companies for rows in each.loaded.rows.values())

    @property
    def problems(self) -> Counter[ProblemKind]:
        """How many problems the agent is asked about, by kind."""
        return Counter(
            problem.kind for each in self.companies for problem in each.problems if problem.asked
        )

    @property
    def not_asked(self) -> int:
        """How many problems are in older quarters, counted and not asked."""
        return sum(1 for each in self.companies for problem in each.problems if not problem.asked)

    @property
    def cases(self) -> int:
        """How many cases there are for the agent: a company and a figure."""
        return sum(len(cases(each.filings.company, each.problems)) for each in self.companies)

    @property
    def other_basis(self) -> tuple[Checked, ...]:
        """The companies read without their newest reports, which are on another basis."""
        return tuple(each for each in self.companies if each.other_basis)

    @property
    def gates_ready(self) -> tuple[int, int]:
        """How many gates can be worked out, and how many there are, over the companies."""
        states = [state for each in self.companies for state in each.gates]
        return sum(1 for state in states if state.ready), len(states)


def checked(
    filings: CompanyFilings,
    mapping: PlainMapping,
    rows: Sequence[AgentRow] = (),
    amounts: Sequence[PageAmount] = (),
) -> Checked:
    """Load and check one company, in memory.

    This is the one function behind the starting state, the agent's trying
    of a row, and the decision whether a row is kept.

    Args:
        filings: The company and its reports.
        mapping: The plain mapping.
        rows: The agent's rows for the company.
        amounts: The amounts the agent read from the pages of its reports.
    """
    # A company's figures are made from its reports up to the newest one on
    # the basis of its newest yearly report (ADR 0112): the load, the check
    # and the agent see the same reports, the ones kept, and no figure mixes
    # two bases. Where reports were left out for it, no gate is worked out
    # until the next yearly report (ADR 0114).
    kept, other_basis = on_one_basis(filings, mapping, rows)
    loaded = load(kept, mapping, rows, amounts)
    problems = check(kept, loaded, mapping, rows)
    gates = scorecard(loaded, problems, rows, on_two_bases=bool(other_basis))
    return Checked(kept, loaded, problems, gates, other_basis)


def reports_saved(sources_dir: Path, companies: Sequence[Company]) -> dict[str, int]:
    """Count the saved filings of several companies, by the SEC's number of each.

    Nothing is opened: the files are listed. So a run can ask it of every
    company before it reads the first, and a company whose reports were never
    downloaded is told before any work is done or any money spent.

    Raises:
        PocError: If nothing is saved for a company.
    """
    # Under every number a company files under (ADR 0090).
    counts = {company.number: len(saved_reports(sources_dir, company)) for company in companies}
    for company in companies:
        if not counts[company.number]:
            raise PocError(
                f"no report of {company.name} is saved under {sources_dir}; run "
                "`pyvalue sources download` first"
            )
    return counts


def read_companies(
    sources_dir: Path, companies: Sequence[Company], progress: Progress | None = None
) -> tuple[CompanyFilings, ...]:
    """Read the saved reports of several companies, with one progress over all of them.

    Raises:
        PocError: If nothing is saved for a company.
        SourceError: If a saved filing cannot be read.
    """
    counts = reports_saved(sources_dir, companies)
    total = sum(counts.values())
    done = 0
    read: list[CompanyFilings] = []
    for company in companies:
        before = done

        def within(finished: int, _: int, before: int = before) -> None:
            if progress is not None:
                progress(before + finished, total)

        read.append(read_filings(sources_dir, company, within))
        done += counts[company.number]
    return tuple(read)


def check_companies(
    sources_dir: Path,
    out_dir: Path,
    *,
    companies: Sequence[Company] = COMPANIES,
    mapping: PlainMapping | None = None,
    rows: Sequence[StoredRow] | None = None,
    amounts: Sequence[StoredAmount] | None = None,
    progress: Progress | None = None,
) -> CheckOutcome:
    """Load and check the trial's companies, and write the files.

    Args:
        sources_dir: The folder of everything downloaded.
        out_dir: Where the trial's files are written.
        companies: The companies; every company of the trial when not given.
        mapping: The plain mapping; the shipped one when not given.
        rows: The agent's rows; those of the file under ``out_dir`` when
            not given, and none where there is no file yet.
        amounts: The amounts the agent read from pages; those of the file
            under ``out_dir`` when not given, and none where there is none.
        progress: Told after each saved filing how far the reading is.

    Raises:
        PocError: If nothing is saved for a company, or a file cannot be
            read or written.
        SourceError: If a saved filing cannot be read.
    """
    started = time.monotonic()
    plain = packaged_plain_mapping() if mapping is None else mapping
    stored = read_rows(out_dir / ROWS_FILE) if rows is None else rows
    quoted = read_amounts(out_dir / AMOUNTS_FILE) if amounts is None else amounts
    numbers = {company.number for company in companies}
    done = tuple(
        checked(
            filings,
            plain,
            rows_of(stored, filings.company.number),
            amounts_of(quoted, filings.company.number),
        )
        for filings in read_companies(sources_dir, companies, progress)
    )
    return CheckOutcome(
        done,
        write_check(out_dir, done),
        time.monotonic() - started,
        sum(1 for each in stored if each.number in numbers),
        sum(1 for each in quoted if each.number in numbers),
    )


@dataclass(frozen=True, slots=True)
class ScoreOutcome:
    """What holding a state against the answer key gave.

    Attributes:
        scored: Every row of the key, with what the state has for it.
        file: Where the rows are written.
        agent_rows: How many rows of the agent the state was made with.
        page_amounts: How many amounts the agent read from pages it was
            made with.
    """

    scored: tuple[Scored, ...]
    file: Path
    agent_rows: int
    page_amounts: int = 0

    @property
    def marks(self) -> Counter[Mark]:
        """How many rows of the key the state has right, wrong and absent."""
        return Counter(each.mark for each in self.scored)


def score_companies(
    sources_dir: Path,
    out_dir: Path,
    *,
    companies: Sequence[Company] = COMPANIES,
    mapping: PlainMapping | None = None,
    key: Sequence[KeyRow] | None = None,
    progress: Progress | None = None,
) -> ScoreOutcome:
    """Hold the trial's companies, with the agent's rows of a folder, against the answer key.

    Only a company the key has a row for is read: the key is about the seven
    companies the trial was built on, and the reports of the others would be
    read for nothing (ADR 0077).

    Args:
        sources_dir: The folder of everything downloaded.
        out_dir: The folder whose rows are applied, and where the score is
            written: the trial's own for the plain load, or a run's.
        companies: The companies; every company of the trial when not given.
            Of them, those the key has a row for are read.
        mapping: The plain mapping; the shipped one when not given.
        key: The answer key; the shipped one when not given.
        progress: Told after each saved filing how far the reading is.

    Raises:
        PocError: If nothing is saved for a company, or a file cannot be
            read or written.
        SourceError: If a saved filing cannot be read.
    """
    plain = packaged_plain_mapping() if mapping is None else mapping
    known = packaged_answer_key() if key is None else tuple(key)
    stored = read_rows(out_dir / ROWS_FILE)
    quoted = read_amounts(out_dir / AMOUNTS_FILE)
    # Reading a company takes seconds and the key names few of them, so a
    # company without an answer is not read at all.
    in_key = {row.number for row in known}
    held = [company for company in companies if company.number in in_key]
    scored: list[Scored] = []
    for filings in read_companies(sources_dir, held, progress):
        number = filings.company.number
        applied = rows_of(stored, number)
        state = checked(filings, plain, applied, amounts_of(quoted, number))
        of_company = tuple(row for row in known if row.number == number)
        scored.extend(score(state.loaded, of_company, applied))
    # The rows counted are those of the companies that were held against the
    # key: the state that was scored was made with these and no others.
    numbers = {company.number for company in held}
    return ScoreOutcome(
        tuple(scored),
        write_score(out_dir, scored),
        sum(1 for each in stored if each.number in numbers),
        sum(1 for each in quoted if each.number in numbers),
    )
