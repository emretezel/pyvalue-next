"""Tests for ``pyvalue.poc2.run``, ``answers`` and ``output``: a run, its saved answers, its files.

No test makes a request: a scripted model says what the test wrote for it, and
made-up reports stand in place of the disk.

Author: Emre Tezel
"""

import json
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Protocol

import pytest

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, ToolSpec, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.companies import Company
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.poc2.answers import answer_file, load_answer
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.figures import TOTAL_DEBT
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.output import write_run
from pyvalue.poc2.prompt import KIND_VERSION
from pyvalue.poc2.reading import Answer
from pyvalue.poc2.run import CompanyWorked, RunOutcome, run_companies
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.work import FigureOutcome, KindOutcome

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"
_USAGE: Usage = Usage(1_000, 100, 0, 0)
_ALPHA: Company = Company("Alpha", "0000001001")
_BETA: Company = Company("Beta", "0000002002")
_GAMMA: Company = Company("Gamma", "0000003003")


class _Scripted(Model, Protocol):
    """What the ``scripted`` fixture makes: a model that also keeps what it was sent."""

    opened: list[tuple[str, tuple[ToolSpec, ...]]]
    sent: list[str | tuple[ToolResult, ...]]


type Scripted = Callable[..., _Scripted]


def _play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
    """Answer both conversations at once: an ordinary company, and its three lines of debt."""
    if "Say what kind of business it is" in opening:
        kind: dict[str, object] = {
            "kind": "ordinary",
            "left_out": False,
            "reason": "it makes and sells machines",
            "tag": "",
            "filing": "",
            "page": "",
            "line": 0,
            "words": "",
        }
        return Reply("", (ToolCall("call", "submit_kind", kind),), "tool_use", _USAGE)
    debt: dict[str, object] = {
        "answer": "lines",
        "lines": [
            {
                "read": "sum",
                "tags": [
                    {"tag": COMMERCIAL_PAPER, "sign": "+", "part": ""},
                    {"tag": CURRENT_PART, "sign": "+", "part": ""},
                    {"tag": LONG_TERM, "sign": "+", "part": ""},
                ],
                "since": "",
                "until": "",
            }
        ],
        "page_amounts": [],
        "not_stated": [],
        "reasons": [],
        "reason": "the three borrowings of the balance sheet",
    }
    return Reply("", (ToolCall("call", "submit", debt),), "tool_use", _USAGE)


# The figures every run of these tests asks for.
_FIGURES: tuple[FigureSpec, ...] = (TOTAL_DEBT,)


def _never(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
    """A model that must not be asked."""
    raise AssertionError("a saved answer was asked for again")


@pytest.fixture
def on_disk(poc2_alpha: CompanyFilings, monkeypatch: pytest.MonkeyPatch) -> CompanyFilings:
    """Put Alpha's made-up reports in place of what a run reads, for whichever company it asks.

    Gamma has nothing saved.
    """

    def read(sources: Path, company: Company) -> CompanyFilings:
        reports = () if company == _GAMMA else poc2_alpha.reports
        return replace(poc2_alpha, company=company, reports=reports)

    monkeypatch.setattr("pyvalue.poc2.run.read_filings", read)
    return poc2_alpha


def _run(
    tmp_path: Path,
    model: Model,
    *,
    companies: Sequence[Company] = (_ALPHA,),
    limit: str = "55",
    settings: str = "effort=high",
    progress: Callable[[int, int], None] | None = None,
    asks_kind: bool = True,
) -> tuple[RunOutcome, Ledger]:
    ledger = Ledger(tmp_path / "ledger.csv", Decimal(limit))
    outcome = run_companies(
        tmp_path / "sources",
        tmp_path,
        model,
        ledger,
        run="trial",
        companies=companies,
        figures=_FIGURES,
        settings=settings,
        agents=2,
        progress=progress,
        asks_kind=asks_kind,
    )
    return outcome, ledger


def test_each_company_is_asked_twice_and_the_runs_files_are_written(
    tmp_path: Path, on_disk: CompanyFilings, scripted: Scripted
) -> None:
    """The kind first, then the lines of total debt; six files, in the companies' order."""
    progress: list[tuple[int, int]] = []

    outcome, ledger = _run(
        tmp_path,
        scripted(_play),
        companies=(_BETA, _ALPHA),
        progress=lambda done, of: progress.append((done, of)),
    )
    files = write_run(outcome.run_dir, _FIGURES, outcome.companies)

    assert outcome.run_dir == tmp_path / "runs" / "trial"
    assert [each.company for each in outcome.companies] == [_BETA, _ALPHA]
    assert outcome.failed == ()
    assert {each.kind.verdict for each in outcome.companies if each.kind} == {Verdict.KEPT}
    assert {each.figures[0].verdict for each in outcome.companies} == {Verdict.KEPT}
    assert sorted(progress) == [(1, 2), (2, 2)]
    # Four conversations of one request each.
    assert outcome.spent == ledger.spent > 0
    assert not outcome.stopped_for_money

    def rows(path: Path) -> list[str]:
        return path.read_text(encoding="utf-8").splitlines()

    assert rows(files.kinds)[1] == (
        "Beta,0000002002,kept,ordinary,no,it makes and sells machines,,,,,"
    )
    assert rows(files.lines) == [
        "company,number,figure,read,tags,since,until",
        f"Beta,0000002002,total_debt,sum,+{COMMERCIAL_PAPER} +{CURRENT_PART} +{LONG_TERM},,",
        f"Alpha,0000001001,total_debt,sum,+{COMMERCIAL_PAPER} +{CURRENT_PART} +{LONG_TERM},,",
    ]
    # One file a figure, named by the figure.
    assert files.days == {"total_debt": outcome.run_dir / "total_debt.csv"}
    debt = rows(files.days["total_debt"])
    assert debt[0] == "company,number,day,state,amount,lines,filing,reason"
    # Eight wanted days a company, each with the lines that gave it.
    assert len(debt) == 17
    assert debt[1].startswith(
        f"Beta,0000002002,2024-03-31,read,450000000,{COMMERCIAL_PAPER} + {CURRENT_PART} + "
        f"{LONG_TERM},"
    )
    assert debt[-1].startswith(
        f"Alpha,0000001001,2025-12-31,read,405000000,{CURRENT_PART} + {LONG_TERM},"
    )
    assert rows(files.amounts) == ["company,number,figure,filing,day,scale,numbers,amount"]
    assert rows(files.doubts) == ["company,number,figure,doubt,words,reason"]
    outcomes = rows(files.outcomes)
    assert outcomes[1].startswith("Beta,0000002002,kind,kept,,,1,1000,100,0,0,")
    assert outcomes[2].startswith(
        "Beta,0000002002,total_debt,kept,the three borrowings of the balance sheet,,1,"
    )
    assert outcomes[1].endswith(",no")


def test_a_run_holds_a_conversation_for_each_figure_and_writes_a_file_for_each(
    tmp_path: Path,
    on_disk: CompanyFilings,
    scripted: Scripted,
    poc2_second_figure: FigureSpec,
) -> None:
    """ADR 0141: the kind, then every figure asked for, each with its own words and its own file."""
    figures = (TOTAL_DEBT, poc2_second_figure)

    def play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
        if "its long-term debt is read from" not in opening:
            return _play(opening, turn, sent)
        long_term: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": LONG_TERM, "sign": "+", "part": ""}],
                    "since": "",
                    "until": "",
                }
            ],
            "page_amounts": [],
            "not_stated": [],
            # The two borrowings due within a year are not long-term debt.
            "reasons": [
                {"doubt": f"unnamed:{tag}", "reason": "due within a year"}
                for tag in (COMMERCIAL_PAPER, CURRENT_PART)
            ],
            "reason": "the long-term debt of the balance sheet",
        }
        return Reply("", (ToolCall("call", "submit", long_term),), "tool_use", _USAGE)

    model = scripted(play)
    ledger = Ledger(tmp_path / "ledger.csv", Decimal(55))
    outcome = run_companies(
        tmp_path / "sources",
        tmp_path,
        model,
        ledger,
        run="trial",
        companies=(_ALPHA,),
        figures=figures,
        agents=1,
    )
    files = write_run(outcome.run_dir, figures, outcome.companies)

    (worked,) = outcome.companies
    assert [each.spec for each in worked.figures] == list(figures)
    assert [each.verdict for each in worked.figures] == [Verdict.KEPT, Verdict.KEPT]
    # Three conversations, each opened under its own words.
    assert [system for system, _ in model.opened][1:] == [
        TOTAL_DEBT.system,
        poc2_second_figure.system,
    ]

    def rows(path: Path) -> list[str]:
        return path.read_text(encoding="utf-8").splitlines()

    assert set(files.days) == {"total_debt", "long_term_debt"}
    assert files.days["long_term_debt"] == outcome.run_dir / "long_term_debt.csv"
    assert rows(files.days["total_debt"])[1].startswith("Alpha,0000001001,2024-03-31,read,450")
    assert rows(files.days["long_term_debt"])[1].startswith(
        f"Alpha,0000001001,2024-03-31,read,400000000,{LONG_TERM},"
    )
    # The lines and the doubts say which figure they are of.
    assert rows(files.lines)[1:] == [
        f"Alpha,0000001001,total_debt,sum,+{COMMERCIAL_PAPER} +{CURRENT_PART} +{LONG_TERM},,",
        f"Alpha,0000001001,long_term_debt,sum,+{LONG_TERM},,",
    ]
    assert {row.split(",")[2] for row in rows(files.doubts)[1:]} == {"long_term_debt"}
    assert [row.split(",")[2] for row in rows(files.outcomes)[1:]] == [
        "kind",
        "total_debt",
        "long_term_debt",
    ]
    # Each conversation has its own saved answer, and its own case in the ledger.
    saved = sorted(path.name.split("-")[1] for path in (outcome.run_dir / "answers").iterdir())
    assert saved == ["kind", "long_term_debt", "total_debt"]
    cases = [row.split(",")[2] for row in rows(tmp_path / "ledger.csv")[1:]]
    assert cases == ["0000001001-kind", "0000001001-total_debt", "0000001001-long_term_debt"]

    # A second run of the same name asks nothing for either figure.
    again = run_companies(
        tmp_path / "sources",
        tmp_path,
        scripted(_never),
        ledger,
        run="trial",
        companies=(_ALPHA,),
        figures=figures,
        agents=1,
    )
    assert [each.spent.replayed for each in again.companies[0].figures] == [True, True]


def test_a_number_quoted_from_a_page_is_written_with_its_figure(tmp_path: Path) -> None:
    """The file of the quoted numbers says which figure each is of (ADR 0141)."""
    quote = PageAmount(
        TOTAL_DEBT.figure,
        "0001001001-25-000001",
        None,
        date(2024, 12, 31),
        (PrintedNumber("annual-report.htm", 7, "190", 1),),
        Scale.MILLIONS,
    )
    debt = FigureOutcome(
        TOTAL_DEBT,
        Verdict.KEPT,
        Answer(TOTAL_DEBT, amounts=(quote,)),
        judgement=Judgement((), (), (), ()),
    )
    worked = CompanyWorked(_ALPHA, (), KindOutcome(Verdict.NOT_SETTLED), (debt,))

    files = write_run(tmp_path, _FIGURES, (worked,))

    assert files.amounts.read_text(encoding="utf-8").splitlines() == [
        "company,number,figure,filing,day,scale,numbers,amount",
        "Alpha,0000001001,total_debt,0001001001-25-000001,2024-12-31,millions,"
        "+annual-report.htm#7=190,190000000",
    ]


def test_a_second_run_of_the_same_name_asks_nothing_and_judges_the_saved_answers_again(
    tmp_path: Path, on_disk: CompanyFilings, scripted: Scripted
) -> None:
    """A saved answer is replayed: a figure does not move without a new report (ADR 0070)."""
    first, ledger = _run(tmp_path, scripted(_play))
    spent = ledger.spent

    second, ledger = _run(tmp_path, scripted(_never))

    worked = second.companies[0]
    assert worked.kind is not None
    assert (worked.kind.verdict, worked.figures[0].verdict) == (Verdict.KEPT, Verdict.KEPT)
    assert worked.figures[0].judgement == first.companies[0].figures[0].judgement
    # Nothing was spent again; what the saved conversation took is still told.
    assert second.spent == 0
    assert ledger.spent == spent
    assert worked.figures[0].spent.replayed and worked.figures[0].spent.turns == 1
    files = write_run(second.run_dir, _FIGURES, second.companies)
    assert files.outcomes.read_text(encoding="utf-8").splitlines()[2].endswith(",yes")


def test_a_saved_answer_is_named_by_what_would_change_it(
    tmp_path: Path, on_disk: CompanyFilings, scripted: Scripted
) -> None:
    """Another effort, or a new report, is another file: the company is asked again."""
    _run(tmp_path, scripted(_play))
    again = scripted(_play)

    _run(tmp_path, again, settings="effort=max")

    assert len(again.sent) == 2
    run_dir = tmp_path / "runs" / "trial"
    one = answer_file(run_dir, on_disk, "kind", KIND_VERSION, "claude-opus-5-5", "effort=high")
    other = answer_file(run_dir, on_disk, "kind", KIND_VERSION, "claude-opus-5-5", "effort=max")
    fewer = replace(on_disk, reports=on_disk.reports[:-1])
    assert one != other
    assert one != answer_file(
        run_dir, fewer, "kind", KIND_VERSION, "claude-opus-5-5", "effort=high"
    )
    # New words are another file too, and each conversation has its own version.
    assert one != answer_file(run_dir, on_disk, "kind", "another", "claude-opus-5-5", "effort=high")
    assert one.name.startswith("0000001001-kind-") and one.is_file() and other.is_file()


def test_a_saved_answer_holds_the_conversation_for_a_person_to_read(
    tmp_path: Path, on_disk: CompanyFilings, scripted: Scripted
) -> None:
    """What was sent, what the model asked for, and what it took."""
    _run(tmp_path, scripted(_play))
    run_dir = tmp_path / "runs" / "trial"
    path = answer_file(
        run_dir,
        on_disk,
        "total_debt",
        TOTAL_DEBT.version,
        "claude-opus-5-5",
        "effort=high",
    )

    content = json.loads(path.read_text(encoding="utf-8"))
    saved = load_answer(path)

    assert content["company"] == "Alpha"
    assert content["verdict"] == "kept"
    assert content["conversation"][0]["sent"].startswith("The company is Alpha.")
    assert content["conversation"][0]["asked"][0]["tool"] == "submit"
    assert saved is not None
    assert (saved.verdict, saved.spent.turns, saved.spent.replayed) == (Verdict.KEPT, 1, True)
    assert saved.spent.usage == _USAGE
    assert load_answer(run_dir / "answers" / "none.json") is None
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(Poc2Error, match="is not a saved answer"):
        load_answer(path)


def test_a_conversation_that_ended_without_an_answer_is_not_held_again(
    tmp_path: Path, on_disk: CompanyFilings, scripted: Scripted
) -> None:
    """It is saved as it ended, and a later run of the same name tells it again."""
    silent = scripted(lambda *_: Reply("I am not sure.", (), "end_turn", _USAGE))

    first, _ = _run(tmp_path, silent)
    second, _ = _run(tmp_path, scripted(_never))

    for outcome in (first, second):
        worked = outcome.companies[0]
        assert worked.kind is not None
        assert worked.kind.verdict is Verdict.NOT_SETTLED
        assert worked.figures[0].note == "the model ended its turn twice without an answer"
    files = write_run(second.run_dir, _FIGURES, second.companies)
    assert files.kinds.read_text(encoding="utf-8").splitlines()[1] == (
        "Alpha,0000001001,not_settled,,,the model ended its turn twice without an answer,,,,,"
    )


def test_a_company_whose_work_fails_is_told_and_the_others_are_worked(
    tmp_path: Path, on_disk: CompanyFilings, scripted: Scripted
) -> None:
    """Gamma has no report saved."""
    outcome, _ = _run(tmp_path, scripted(_play), companies=(_GAMMA, _ALPHA))

    assert [each.company for each in outcome.companies] == [_ALPHA]
    assert [(each.company, each.reason) for each in outcome.failed] == [
        (_GAMMA, "no yearly or quarterly report of Gamma is saved")
    ]


def test_a_run_the_money_limit_ends_saves_nothing_it_could_not_finish(
    tmp_path: Path, on_disk: CompanyFilings, scripted: Scripted
) -> None:
    """The conversation the limit ended is held again once there is money."""
    stopped, _ = _run(tmp_path, scripted(_play), limit="0.000001")

    worked = stopped.companies[0]
    # The first request took the ledger past its limit: the kind was
    # answered with it, and the second conversation never began.
    assert worked.kind is not None
    assert worked.kind.verdict is Verdict.KEPT
    assert worked.figures[0].verdict is Verdict.NOT_SETTLED
    assert stopped.stopped_for_money
    again = scripted(_play)
    resumed, _ = _run(tmp_path, again)
    assert resumed.companies[0].figures[0].verdict is Verdict.KEPT
    # Only the conversation that was not finished is held.
    assert len(again.sent) == 1


def test_a_run_may_leave_out_the_kind_of_company(
    tmp_path: Path, on_disk: CompanyFilings, scripted: Scripted
) -> None:
    """The kinds are settled elsewhere, so a run on a figure need not pay for them (ADR 0143)."""
    model = scripted(_play)

    outcome, _ = _run(tmp_path, model, asks_kind=False)
    files = write_run(outcome.run_dir, _FIGURES, outcome.companies)

    (worked,) = outcome.companies
    assert worked.kind is None
    assert [each.verdict for each in worked.figures] == [Verdict.KEPT]
    assert len(model.opened) == 1
    assert outcome.spent == worked.figures[0].spent.cost > 0
    # The file of the kinds is there, with its header and no row.
    assert len(files.kinds.read_text(encoding="utf-8").splitlines()) == 1
    assert ",kind," not in files.outcomes.read_text(encoding="utf-8")
