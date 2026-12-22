"""Tests for the agent's ``run``, ``company`` and ``output``: the fixer over a company, its files.

The model is a stand-in, and the company is Alpha Corp, made up by hand: its
capital expenditure is under a tag of its own in 2025. The stand-in knows
that one answer and cannot tell any other.

Author: Emre Tezel
"""

import json
import threading
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Protocol

import pytest

from pyvalue.poc.agent.answers import ANSWERS_FOLDER
from pyvalue.poc.agent.company import CompanyWorked, Run, work_company
from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import LEDGER_FILE, Ledger
from pyvalue.poc.agent.model import OPUS, cost
from pyvalue.poc.agent.output import OUTCOMES_FILE, REVIEW_FILE, amounts_text, rows_text
from pyvalue.poc.agent.run import (
    AGENTS_SIDE_BY_SIDE,
    FAILURES_IN_A_ROW_THAT_STOP_A_RUN,
    RUNS_FOLDER,
    FixOutcome,
    fix_companies,
)
from pyvalue.poc.companies import Company
from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import PlainMapping, Term
from pyvalue.poc.overrides import ROWS_FILE, AgentRow, RowKind, read_rows
from pyvalue.poc.page_amounts import (
    AMOUNTS_FILE,
    PageAmount,
    PrintedNumber,
    Scale,
    read_amounts,
)
from pyvalue.statements.figures import Figure

type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_REVENUE: str = "us-gaap:Revenues"
_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
_OWN_CAPEX: str = "alph:PurchasesOfEquipment"
_USAGE = Usage(input=1_000, output=100)
_TODAY = date(2026, 12, 17)

# The company every test of a run works, unless it names others.
_ALPHA = Company("Alpha", "0000001001")
_BETA = Company("Beta", "0000002002")


def _in_place_of_the_disk(monkeypatch: pytest.MonkeyPatch, filings: CompanyFilings) -> None:
    """Make a run read made-up reports, for whichever company it asks.

    Each company gets the same reports under its own name and number, so a
    test with several companies has several of Alpha.
    """
    monkeypatch.setattr(
        "pyvalue.poc.agent.company.read_filings",
        lambda sources, company: replace(filings, company=company),
    )
    # Nothing is saved under the test's folder; the made-up reports stand for it.
    monkeypatch.setattr("pyvalue.poc.agent.run.reports_saved", lambda sources, companies: {})


class _Scripted(Model, Protocol):
    """What the ``scripted`` fixture makes: a model that also keeps what it was sent."""

    sent: list[str | tuple[ToolResult, ...]]


def _play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
    """Answer the case of capital expenditure with its row, and no other case."""
    capex = "Figure: capital_expenditure." in opening
    arguments: dict[str, object] = {
        "answer": "rows" if capex else "cannot_tell",
        "rows": [
            {
                "figure": "capital_expenditure",
                "kind": "read_as",
                "tags": [{"tag": _OWN_CAPEX, "sign": "+"}],
                "since": "2025-01-01",
                "until": "",
            }
        ]
        if capex
        else [],
        "label": "Purchases of equipment" if capex else "",
        "filing": "0001001001-26-010100" if capex else "",
        "reason": "its own line from 2025" if capex else "the report prints no such line I can see",
    }
    return Reply("", (ToolCall("call", "submit", arguments),), "tool_use", _USAGE)


@pytest.fixture
def alpha(
    poc_year: PocYear, poc_filings: PocFilings, monkeypatch: pytest.MonkeyPatch
) -> CompanyFilings:
    """Put Alpha's made-up reports in place of what a run reads from disk."""
    filings = poc_filings(
        [
            *poc_year(2024, {_REVENUE: (100, 200, 300, 400), _CAPEX: (5, 10, 15, 20)}),
            *poc_year(2025, {_REVENUE: (100, 200, 300, 400), _OWN_CAPEX: (6, 12, 18, 24)}),
        ]
    )
    _in_place_of_the_disk(monkeypatch, filings)
    return filings


def _run(
    tmp_path: Path,
    model: Model,
    poc_mapping: PlainMapping,
    *,
    run: str = "trial",
    limit: Decimal = Decimal(60),
    progress: Callable[[int, int], None] | None = None,
    companies: Sequence[Company] = (_ALPHA,),
    agents: int = AGENTS_SIDE_BY_SIDE,
) -> tuple[FixOutcome, Ledger]:
    """Run the fixer over Alpha with a model."""
    ledger = Ledger(tmp_path / LEDGER_FILE, limit)
    outcome = fix_companies(
        tmp_path / "sources",
        tmp_path,
        model,
        ledger,
        run=run,
        today=_TODAY,
        settings="effort=medium",
        mapping=poc_mapping,
        companies=companies,
        agents=agents,
        progress=progress,
    )
    return outcome, ledger


def test_every_case_is_worked_and_the_rows_code_keeps_are_written(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """One case has an answer code keeps; the others go to a person."""
    progress: list[tuple[int, int]] = []

    outcome, ledger = _run(
        tmp_path,
        scripted(_play),
        poc_mapping,
        progress=lambda done, of: progress.append((done, of)),
    )

    worked = len(outcome.worked)
    assert worked == outcome.cases_before > 1
    assert outcome.verdicts == {Verdict.KEPT: 1, Verdict.CANNOT_TELL: worked - 1}
    assert outcome.rows_kept == 1
    assert outcome.cases_after == outcome.cases_before - 1
    assert outcome.asked == worked
    assert not outcome.stopped_for_money
    # The bar counts companies (ADR 0089).
    assert progress == [(1, 1)]
    # One request a case, each in the ledger.
    assert outcome.spent == ledger.spent == worked * cost(OPUS, _USAGE)
    # The row is in the run's file, with who decided it, when and on what.
    (stored,) = read_rows(outcome.run_dir / ROWS_FILE)
    assert outcome.run_dir == tmp_path / RUNS_FOLDER / "trial"
    assert stored.row == AgentRow(
        Figure.CAPITAL_EXPENDITURE, RowKind.READ_AS, (Term(_OWN_CAPEX, 1),), date(2025, 1, 1)
    )
    assert (stored.company, stored.number, stored.case) == (
        "Alpha",
        "0000001001",
        "0000001001-capital_expenditure",
    )
    assert (stored.decided_by, stored.decided_on, stored.label) == (
        OPUS,
        _TODAY,
        "Purchases of equipment",
    )


def test_a_run_writes_every_case_the_cases_for_a_person_and_the_figures_after(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """Under the run's own folder, so that runs on several models can be compared."""
    outcome, _ = _run(tmp_path, scripted(_play), poc_mapping)

    every = (outcome.run_dir / OUTCOMES_FILE).read_text(encoding="utf-8").splitlines()
    review = (outcome.run_dir / REVIEW_FILE).read_text(encoding="utf-8").splitlines()
    assert (outcome.outcomes, outcome.review) == (
        outcome.run_dir / OUTCOMES_FILE,
        outcome.run_dir / REVIEW_FILE,
    )
    assert len(every) == 1 + len(outcome.worked)
    assert len(review) == len(outcome.worked)
    kept = next(line for line in every if ",kept," in line)
    assert kept.startswith(
        "Alpha,0000001001,capital_expenditure,kept,claude-opus-5-5,"
        "capital_expenditure read_as +alph:PurchasesOfEquipment [2025-01-01..],"
        "Purchases of equipment,0001001001-26-010100,its own line from 2025,,1,1000,100,0,0,"
    )
    assert not any(",kept," in line for line in review)
    assert all(
        ",cannot_tell,the report prints no such line I can see," in line for line in review[1:]
    )
    # The figures with the row: capital expenditure of 2025 is there.
    years = outcome.files.years.read_text(encoding="utf-8")
    assert "Alpha,0000001001,capital_expenditure,fiscal_year,2025-12-31,24000000,USD,4," in years
    assert outcome.files.years.parent == outcome.run_dir


def test_a_second_run_of_the_same_name_asks_nothing_and_spends_nothing(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """The kept row is applied, and every other case is read from its saved answer."""
    first, _ = _run(tmp_path, scripted(_play), poc_mapping)
    written = (first.run_dir / ROWS_FILE).read_bytes()
    again = scripted(_play)

    second, ledger = _run(tmp_path, again, poc_mapping)

    assert again.sent == []
    assert (second.asked, second.spent) == (0, Decimal(0))
    assert ledger.spent == first.spent
    # The case that was mended is no case any more; the others end as before.
    assert second.verdicts == {Verdict.CANNOT_TELL: len(first.worked) - 1}
    assert all(each.outcome.saved for each in second.worked)
    assert (second.run_dir / ROWS_FILE).read_bytes() == written
    assert second.cases_after == first.cases_after


def test_a_run_of_another_name_starts_from_no_row(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """Another model's run does not see this one's rows or answers."""
    _run(tmp_path, scripted(_play), poc_mapping, run="first")

    other, _ = _run(tmp_path, scripted(_play), poc_mapping, run="second")

    assert other.asked == len(other.worked)
    assert other.verdicts[Verdict.KEPT] == 1


def test_a_run_stops_asking_when_the_ledger_is_at_its_limit(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """One request fits below the limit; the cases after it are left, and the run says so."""
    outcome, ledger = _run(tmp_path, scripted(_play), poc_mapping, limit=Decimal("0.001"))

    assert outcome.stopped_for_money
    assert len(outcome.worked) == 1
    assert ledger.spent == cost(OPUS, _USAGE)
    assert outcome.cases_after >= outcome.cases_before - 1


def test_a_run_keeps_of_a_company_its_counts_its_cases_and_its_lines(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """The reports are let go with the company, and so is every conversation (ADR 0089)."""
    outcome, _ = _run(tmp_path, scripted(_play), poc_mapping)

    (company,) = outcome.companies
    assert company.company == _ALPHA
    assert (company.before.cases, company.after.cases) == (
        len(company.worked),
        len(company.worked) - 1,
    )
    assert company.before.gates == company.after.gates > 0
    assert (len(company.rows), company.amounts, company.stopped_for_money) == (1, (), False)
    assert {line[:2] for line in company.lines.scorecard} == {("Alpha", "0000001001")}
    assert len(company.lines.scorecard) == company.after.gates
    # A conversation holds every page the model was shown. It is in the
    # answer's file, and not kept in memory beside it.
    assert all(each.outcome.talk is None for each in company.worked)
    saved = json.loads(company.worked[0].answer.read_text(encoding="utf-8"))
    assert saved["conversation"]


def test_the_rows_of_several_companies_are_written_in_the_order_of_the_companies(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """Each company is read when its turn comes, and the files follow the companies."""
    progress: list[tuple[int, int]] = []

    outcome, _ = _run(
        tmp_path,
        scripted(_play),
        poc_mapping,
        companies=(_BETA, _ALPHA),
        progress=lambda done, of: progress.append((done, of)),
    )

    assert [each.company for each in outcome.companies] == [_BETA, _ALPHA]
    assert progress == [(1, 2), (2, 2)]
    assert [each.number for each in read_rows(outcome.run_dir / ROWS_FILE)] == [
        _BETA.number,
        _ALPHA.number,
    ]
    assert outcome.rows_kept == 2
    assert outcome.cases_before == 2 * outcome.companies[0].before.cases
    every = (outcome.run_dir / OUTCOMES_FILE).read_text(encoding="utf-8").splitlines()[1:]
    assert [line.split(",")[0] for line in every] == ["Beta"] * (len(every) // 2) + ["Alpha"] * (
        len(every) // 2
    )


def test_a_company_with_nothing_saved_is_told_before_any_company_is_worked(
    tmp_path: Path, poc_mapping: PlainMapping, scripted: Callable[..., _Scripted]
) -> None:
    """The files are only listed, so it costs nothing to ask before the first request."""
    model = scripted(_play)

    with pytest.raises(PocError, match="no report of Alpha is saved"):
        _run(tmp_path, model, poc_mapping)

    assert model.sent == []


def test_rows_are_written_for_a_person_with_their_tags_and_days() -> None:
    """One line per answer in the files of a run."""
    rows = [
        AgentRow(
            Figure.INTEREST_EXPENSE,
            RowKind.READ_AS,
            (Term("alph:InterestCost", -1), Term("us-gaap:InterestExpense", 1)),
            date(2022, 1, 1),
            date(2024, 12, 31),
        ),
        AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED),
        AgentRow(Figure.CASH, RowKind.AS_LOADED, until=date(2019, 12, 31)),
    ]

    assert rows_text(rows) == (
        "interest_expense read_as -alph:InterestCost +us-gaap:InterestExpense "
        "[2022-01-01..2024-12-31]; gross_profit not_printed; cash as_loaded [..2019-12-31]"
    )
    assert rows_text([]) == ""


# --- A run whose answer quotes a page (ADR 0070) ------------------------------------------------

_YEARLY: str = "0001001001-26-010100"
_FROM_THE_PAGE = PageAmount(
    Figure.COST_OF_REVENUE,
    _YEARLY,
    date(2025, 1, 1),
    date(2025, 12, 31),
    (
        PrintedNumber("annual-report-2015.htm", 7, "190", 1),
        PrintedNumber("annual-report-2015.htm", 8, "350", 1),
    ),
    Scale.MILLIONS,
)


def _quotes_the_page(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
    """Answer the case of gross profit with two lines of the page, and no other case."""
    gross = "Figure: gross_profit." in opening
    arguments: dict[str, object] = {
        "answer": "rows" if gross else "cannot_tell",
        "rows": [],
        "page_amounts": [
            {
                "figure": "cost_of_revenue",
                "filing": _YEARLY,
                "first_day": "2025-01-01",
                "last_day": "2025-12-31",
                "scale": "millions",
                "numbers": [
                    {"page": "annual-report-2015.htm", "line": 7, "printed": "190", "sign": "+"},
                    {"page": "annual-report-2015.htm", "line": 8, "printed": "350", "sign": "+"},
                ],
            }
        ]
        if gross
        else [],
        "label": "Equipment; Other cost of services" if gross else "",
        "filing": _YEARLY if gross else "",
        "reason": "only the page prints the cost lines" if gross else "nothing to see",
    }
    return Reply("", (ToolCall("call", "submit", arguments),), "tool_use", _USAGE)


@pytest.fixture
def unprinted(
    poc_year: PocYear,
    poc_filings: PocFilings,
    saved_pages: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> CompanyFilings:
    """Put in place of what a run reads: Alpha without a tagged cost of revenue, with pages."""
    reports = poc_year(2025, {_REVENUE: (250, 500, 750, 1000)})
    reports[-1] = replace(reports[-1], path=saved_pages)
    filings = poc_filings(reports)
    _in_place_of_the_disk(monkeypatch, filings)
    return filings


def test_a_page_amount_code_keeps_is_written_to_its_own_file(
    tmp_path: Path,
    unprinted: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """Beside the rows, with who decided it, when and why, and the amount code worked out."""
    outcome, _ = _run(tmp_path, scripted(_quotes_the_page), poc_mapping)

    assert outcome.amounts_kept == 1
    assert outcome.rows_kept == 0
    (stored,) = read_amounts(outcome.run_dir / AMOUNTS_FILE)
    assert stored.amount == _FROM_THE_PAGE
    assert (stored.company, stored.number, stored.case) == (
        "Alpha",
        "0000001001",
        "0000001001-gross_profit",
    )
    assert (stored.decided_by, stored.decided_on, stored.reason) == (
        OPUS,
        _TODAY,
        "only the page prints the cost lines",
    )
    # The figures after the run rest on the page, and say where.
    years = outcome.files.years.read_text(encoding="utf-8")
    assert (
        "Alpha,0000001001,cost_of_revenue,fiscal_year,2025-12-31,540000000,USD,1,"
        "page:annual-report-2015.htm#7 page:annual-report-2015.htm#8,0001001001-26-010100"
    ) in years
    assert "Alpha,0000001001,gross_profit,fiscal_year,2025-12-31,460000000,USD," in years
    every = (outcome.run_dir / OUTCOMES_FILE).read_text(encoding="utf-8")
    assert (
        "cost_of_revenue from_page 0001001001-26-010100 [2025-01-01..2025-12-31] "
        "+annual-report-2015.htm#7=190 +annual-report-2015.htm#8=350 in millions"
    ) in every


def test_a_second_run_applies_the_page_amounts_of_the_first(
    tmp_path: Path,
    unprinted: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """The file is read at the start, so the case it settled is not there to ask again."""
    first, _ = _run(tmp_path, scripted(_quotes_the_page), poc_mapping)
    written = (first.run_dir / AMOUNTS_FILE).read_bytes()
    again = scripted(_quotes_the_page)

    second, _ = _run(tmp_path, again, poc_mapping)

    asked = [sent for sent in again.sent if isinstance(sent, str)]
    assert not any("Figure: gross_profit." in opening for opening in asked)
    assert (first.run_dir / AMOUNTS_FILE).read_bytes() == written
    assert second.gates_after == first.gates_after
    assert second.cases_after == first.cases_after
    # Nothing new was kept: the amount of the first run is applied, not kept again.
    assert second.amounts_kept == 0


def test_page_amounts_are_written_for_a_person_with_their_report_period_and_numbers() -> None:
    """As ``outcomes.csv`` shows an answer that quotes a page."""
    cash = PageAmount(
        Figure.CASH,
        _YEARLY,
        None,
        date(2025, 12, 31),
        (PrintedNumber("r.htm", 3, "(5)", -1),),
        Scale.THOUSANDS,
    )

    assert amounts_text([_FROM_THE_PAGE, cash]) == (
        "cost_of_revenue from_page 0001001001-26-010100 [2025-01-01..2025-12-31] "
        "+annual-report-2015.htm#7=190 +annual-report-2015.htm#8=350 in millions; "
        "cash from_page 0001001001-26-010100 [..2025-12-31] -r.htm#3=(5) in thousands"
    )
    assert amounts_text([]) == ""


# --- Several companies side by side (ADR 0089) --------------------------------------------------

# Twelve made-up companies: each is Alpha's reports under a name and a number of its own.
_TWELVE: tuple[Company, ...] = tuple(
    Company(f"Company {index:02d}", f"{index:010d}") for index in range(1, 13)
)

# Every file a run writes for a person or for the next run.
_FILES_OF_A_RUN: tuple[str, ...] = (
    ROWS_FILE,
    OUTCOMES_FILE,
    REVIEW_FILE,
    "figures.csv",
    "years.csv",
    "problems.csv",
    "scorecard.csv",
)


def test_a_run_writes_the_same_bytes_with_one_agent_and_with_four(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Side by side changes when a company is worked, and nothing a run writes.

    Each run is made in a folder of its own and from inside it, so that the
    paths its files name are the same words.
    """
    written: dict[int, dict[str, bytes]] = {}
    for agents in (1, 4):
        folder = tmp_path / str(agents)
        folder.mkdir()
        monkeypatch.chdir(folder)
        outcome = fix_companies(
            Path("sources"),
            Path("poc"),
            scripted(_play),
            Ledger(Path("poc") / LEDGER_FILE),
            run="trial",
            today=_TODAY,
            settings="effort=medium",
            mapping=poc_mapping,
            companies=_TWELVE,
            agents=agents,
        )
        assert [each.company for each in outcome.companies] == list(_TWELVE)
        assert outcome.rows_kept == len(_TWELVE)
        written[agents] = {name: (outcome.run_dir / name).read_bytes() for name in _FILES_OF_A_RUN}

    assert written[4] == written[1]
    assert all(written[1].values())


def test_as_many_companies_as_agents_are_under_way_and_each_is_worked_once(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A company has one agent: its cases go one after another, never two at a time."""
    lock = threading.Lock()
    inside = 0
    most = 0
    started: list[Company] = []

    def watched(
        run: Run, company: Company, rows: Sequence[object], amounts: Sequence[object]
    ) -> CompanyWorked:
        nonlocal inside, most
        with lock:
            inside += 1
            most = max(most, inside)
            started.append(company)
        try:
            # Long enough for the other agents to be started beside it.
            threading.Event().wait(0.02)
            return work_company(run, company)
        finally:
            with lock:
                inside -= 1

    monkeypatch.setattr("pyvalue.poc.agent.run.work_company", watched)
    progress: list[tuple[int, int]] = []

    outcome, _ = _run(
        tmp_path,
        scripted(_play),
        poc_mapping,
        companies=_TWELVE,
        agents=4,
        progress=lambda done, of: progress.append((done, of)),
    )

    assert most == 4
    assert sorted(started, key=lambda each: each.number) == list(_TWELVE)
    assert progress == [(done, 12) for done in range(1, 13)]
    assert (len(outcome.companies), outcome.failed, outcome.stopped_early) == (12, (), False)


def _fails_for(
    monkeypatch: pytest.MonkeyPatch, filings: CompanyFilings, failing: Sequence[Company]
) -> list[Company]:
    """Make the reports of some companies unreadable, and return a list of every company read."""
    read: list[Company] = []

    def read_filings(sources: Path, company: Company) -> CompanyFilings:
        read.append(company)
        if company in failing:
            raise PocError(f"the reports of {company.name} cannot be read")
        return replace(filings, company=company)

    monkeypatch.setattr("pyvalue.poc.agent.company.read_filings", read_filings)
    return read


def test_a_company_that_fails_is_listed_and_the_others_are_worked(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failure is a company's, not the run's; the next run works that company."""
    first, second, third = _TWELVE[:3]
    _fails_for(monkeypatch, alpha, [second])

    outcome, _ = _run(
        tmp_path, scripted(_play), poc_mapping, companies=(first, second, third), agents=2
    )

    assert [each.company for each in outcome.companies] == [first, third]
    (failed,) = outcome.failed
    assert (failed.company, failed.reason) == (second, "the reports of Company 02 cannot be read")
    assert not outcome.stopped_early
    # Nothing of the company that failed is in the run's files.
    assert [each.number for each in read_rows(outcome.run_dir / ROWS_FILE)] == [
        first.number,
        third.number,
    ]
    assert second.name not in outcome.files.scorecard.read_text(encoding="utf-8")

    # The next run reads the others' answers from their files and works the one that failed.
    _in_place_of_the_disk(monkeypatch, alpha)
    again = scripted(_play)
    mended, _ = _run(tmp_path, again, poc_mapping, companies=(first, second, third), agents=2)

    assert mended.failed == ()
    assert [each.company for each in mended.companies] == [first, second, third]
    assert all("Company 02" in opening for opening in again.sent if isinstance(opening, str))
    assert [each.number for each in read_rows(mended.run_dir / ROWS_FILE)] == [
        first.number,
        third.number,
        second.number,
    ]


def test_five_failures_in_a_row_stop_a_run_and_no_further_company_is_started(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The fault is then not a company's: the sign-in, the network or the API."""
    assert FAILURES_IN_A_ROW_THAT_STOP_A_RUN == 5
    worked, failing, never = _TWELVE[:1], _TWELVE[1:6], _TWELVE[6:]
    read = _fails_for(monkeypatch, alpha, failing)

    outcome, _ = _run(tmp_path, scripted(_play), poc_mapping, companies=_TWELVE, agents=1)

    assert outcome.stopped_early
    assert [each.company for each in outcome.failed] == list(failing)
    assert [each.company for each in outcome.companies] == list(worked)
    assert not set(read) & set(never)


def test_four_failures_then_a_company_that_was_asked_about_do_not_stop_a_run(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """In a row means in a row: a company the model answered for starts the count again."""
    failing = [*_TWELVE[0:4], *_TWELVE[5:9]]
    _fails_for(monkeypatch, alpha, failing)

    outcome, _ = _run(tmp_path, scripted(_play), poc_mapping, companies=_TWELVE, agents=1)

    assert not outcome.stopped_early
    assert len(outcome.failed) == 8
    assert [each.company for each in outcome.companies] == [_TWELVE[4], *_TWELVE[9:]]


def test_a_company_read_from_its_saved_answers_does_not_start_the_count_again(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """It made no request, so it says nothing about whether the API can be asked."""
    saved = _TWELVE[4]
    _run(tmp_path, scripted(_play), poc_mapping, companies=(saved,))
    failing = [*_TWELVE[0:4], *_TWELVE[5:9]]
    read = _fails_for(monkeypatch, alpha, failing)
    again = scripted(_play)

    outcome, _ = _run(tmp_path, again, poc_mapping, companies=_TWELVE, agents=1)

    assert again.sent == []
    assert outcome.stopped_early
    assert [each.company for each in outcome.companies] == [saved]
    # Four failed, the saved company was read, and the fifth failure in a row ended it.
    assert read == list(_TWELVE[:6])


def test_an_error_that_is_not_pyvalues_own_ends_the_run(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A fault of the code is not hidden in a list of failed companies."""
    started: list[Company] = []

    def faulty(
        run: Run, company: Company, rows: Sequence[object], amounts: Sequence[object]
    ) -> CompanyWorked:
        started.append(company)
        raise RuntimeError("a fault of the code")

    monkeypatch.setattr("pyvalue.poc.agent.run.work_company", faulty)

    with pytest.raises(RuntimeError, match="a fault of the code"):
        _run(tmp_path, scripted(_play), poc_mapping, companies=_TWELVE, agents=1)

    assert started == [_TWELVE[0]]


def _in_two_requests(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
    """End the first turn without an answer, and answer when reminded."""
    if turn == 1:
        return Reply("Let me think.", (), "end_turn", _USAGE)
    return _play(opening, turn, sent)


def test_a_case_the_limit_cut_short_is_not_saved_and_is_asked_again(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """Half a conversation is no answer (ADR 0089).

    Agents side by side reach the limit in the middle of their cases. Saved
    as "not settled", such a case would be read from its file by every later
    run and never asked again.
    """
    # One request fits below the limit; the case needs two.
    cut, ledger = _run(tmp_path, scripted(_in_two_requests), poc_mapping, limit=Decimal("0.001"))

    assert cut.stopped_for_money
    assert (len(cut.worked), ledger.spent) == (0, cost(OPUS, _USAGE))
    assert not (cut.run_dir / ANSWERS_FOLDER).exists()

    again = scripted(_in_two_requests)
    whole, _ = _run(tmp_path, again, poc_mapping)

    assert not whole.stopped_for_money
    assert whole.asked == len(whole.worked) == whole.cases_before
    # Every case from its start: the opening words, then the reminder.
    assert len(again.sent) == 2 * len(whole.worked)


def test_a_company_takes_no_further_case_once_the_run_is_being_left(
    tmp_path: Path,
    alpha: CompanyFilings,
    poc_mapping: PlainMapping,
    scripted: Callable[..., _Scripted],
) -> None:
    """The case under way ends and is saved; a person who interrupts a run waits for no more."""
    stop = threading.Event()

    def play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
        # The run is left while the first case is being answered.
        stop.set()
        return _play(opening, turn, sent)

    model = scripted(play)
    run = Run(
        sources_dir=tmp_path / "sources",
        folder=tmp_path / "run",
        name="trial",
        mapping=poc_mapping,
        model=model,
        ledger=Ledger(tmp_path / LEDGER_FILE),
        today=_TODAY,
        settings="effort=medium",
        stop=stop,
    )

    worked = work_company(run, _ALPHA)

    assert len(worked.worked) == 1 < worked.before.cases
    assert len(list((run.folder / ANSWERS_FOLDER).iterdir())) == 1
    assert len(model.sent) == 1
