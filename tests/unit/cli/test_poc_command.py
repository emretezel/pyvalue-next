"""Tests for ``pyvalue poc check`` and ``pyvalue poc fix``: thin commands that print counts once.

Author: Emre Tezel
"""

from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from pyvalue.cli import main
from pyvalue.db import Database
from pyvalue.poc import COMPANIES, DEFAULT_POC_DIR, CheckOutcome, Company, ScoreOutcome
from pyvalue.poc.agent import FixOutcome, Ledger
from pyvalue.poc.agent.company import CompanyWorked, State
from pyvalue.poc.agent.run import Failed
from pyvalue.poc.output import CheckFiles, CheckLines


def _stub(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """Put an empty outcome in place of the check and return what it was called with."""
    seen: dict[str, object] = {}
    files = CheckFiles(
        DEFAULT_POC_DIR / "figures.csv",
        DEFAULT_POC_DIR / "years.csv",
        DEFAULT_POC_DIR / "problems.csv",
        DEFAULT_POC_DIR / "scorecard.csv",
    )

    def check(*places: Path, **arguments: object) -> CheckOutcome:
        seen.update(arguments, places=places)
        return CheckOutcome((), files, 24.4)

    monkeypatch.setattr("pyvalue.cli.app.check_companies", check)
    return seen


def test_the_command_prints_its_counts_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The author's rule: counts once at the end, never a line per step."""
    monkeypatch.chdir(tmp_path)
    seen = _stub(monkeypatch)

    status = main(["poc", "check"])

    lines = capsys.readouterr().out.splitlines()
    assert status == 0
    assert seen["places"] == (Path("data") / "sources", DEFAULT_POC_DIR)
    assert callable(seen["progress"])
    assert lines == [
        "Companies: 0",
        "Reports read: 0",
        "Rows of figures: 0",
        "Rows of the agent applied: 0",
        "Amounts the agent read from pages, applied: 0",
        "Problems absent: 0",
        "Problems no_trailing_twelve_months: 0",
        "Problems impossible: 0",
        "Problems does_not_add_up: 0",
        "Problems far_off: 0",
        "Problems comes_and_goes: 0",
        "Problems off_statement: 0",
        "Problems line_left_out: 0",
        "Problems negative_quarter: 0",
        "Problems small_cost: 0",
        "Problems interest_without_debt: 0",
        "Problems net_beside_gross: 0",
        "Problems debt_held_for_sale: 0",
        "Problems in older quarters, counted and not asked: 0",
        "Cases for the agent: 0",
        "Gates that can be worked out: 0 of 0",
        "Companies left out until their next yearly report: 0",
        f"Every row: {DEFAULT_POC_DIR / 'figures.csv'}",
        f"By fiscal year and trailing twelve months: {DEFAULT_POC_DIR / 'years.csv'}",
        f"Every problem: {DEFAULT_POC_DIR / 'problems.csv'}",
        f"Every gate: {DEFAULT_POC_DIR / 'scorecard.csv'}",
        "Time: 24 seconds",
    ]


def test_a_company_with_nothing_saved_is_one_line_and_status_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """In an empty folder nothing is saved: the message says what to run first."""
    monkeypatch.chdir(tmp_path)

    status = main(["poc", "check"])

    assert status == 1
    assert "pyvalue: error: no report of Nvidia is saved" in capsys.readouterr().err


# --- pyvalue poc fix ---------------------------------------------------------------------------


def _left_for_money() -> CompanyWorked:
    """A company none of whose cases was worked, because the ledger was at its limit."""
    nothing = State(gates_ready=0, gates=0, cases=0)
    return CompanyWorked(
        company=COMPANIES[0],
        worked=(),
        rows=(),
        amounts=(),
        before=nothing,
        after=nothing,
        lines=CheckLines((), (), (), ()),
        stopped_for_money=True,
    )


def _fix_outcome(
    run_dir: Path,
    *,
    stopped_for_money: bool = False,
    failed: tuple[Failed, ...] = (),
    stopped_early: bool = False,
) -> FixOutcome:
    """An outcome of a run that worked nothing."""
    files = CheckFiles(
        run_dir / "figures.csv",
        run_dir / "years.csv",
        run_dir / "problems.csv",
        run_dir / "scorecard.csv",
    )
    return FixOutcome(
        run_dir=run_dir,
        companies=(_left_for_money(),) if stopped_for_money else (),
        files=files,
        outcomes=run_dir / "outcomes.csv",
        review=run_dir / "review.csv",
        spent=Decimal("1.2345"),
        seconds=61.2,
        failed=failed,
        stopped_early=stopped_early,
    )


def _stub_fix(
    monkeypatch: pytest.MonkeyPatch,
    *,
    stopped_for_money: bool = False,
    failed: tuple[Failed, ...] = (),
    stopped_early: bool = False,
) -> dict[str, object]:
    """Put an outcome in place of the run, and nothing in place of the model."""
    seen: dict[str, object] = {}

    def model(name: str, effort: str, max_tokens: int) -> object:
        seen.update(model=name, effort=effort, max_tokens=max_tokens)
        # The model says its own settings and the name of a run on it; the
        # command hands them on.
        return SimpleNamespace(settings="the model's settings", run_name=f"{name}-{effort}")

    def fix(*places: object, **arguments: object) -> FixOutcome:
        seen.update(arguments, places=places)
        run = arguments["run"]
        assert isinstance(run, str)
        return _fix_outcome(
            DEFAULT_POC_DIR / "runs" / run,
            stopped_for_money=stopped_for_money,
            failed=failed,
            stopped_early=stopped_early,
        )

    monkeypatch.setattr("pyvalue.cli.app.ClaudeModel", model)
    monkeypatch.setattr("pyvalue.cli.app.fix_companies", fix)
    return seen


def test_the_fix_command_runs_on_the_agreed_setting_and_prints_its_counts_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Without an option: Claude Haiku 5.5 at high effort (ADR 0075), a reply of at most 64,000
    tokens (ADR 0101), the trial's limit, every company, and the run named as the model names it."""
    monkeypatch.chdir(tmp_path)
    seen = _stub_fix(monkeypatch)

    status = main(["poc", "fix"])

    lines = capsys.readouterr().out.splitlines()
    run_dir = DEFAULT_POC_DIR / "runs" / "claude-haiku-5-5-high"
    assert status == 0
    assert (seen["model"], seen["effort"], seen["max_tokens"], seen["run"]) == (
        "claude-haiku-5-5",
        "high",
        64_000,
        "claude-haiku-5-5-high",
    )
    assert seen["settings"] == "the model's settings"
    assert seen["companies"] == COMPANIES
    # Eight companies at the same time where the command does not say (ADR 0089).
    assert seen["agents"] == 8
    ledger = seen["places"]
    assert isinstance(ledger, tuple) and isinstance(ledger[3], Ledger)
    assert (ledger[3].path, ledger[3].limit) == (DEFAULT_POC_DIR / "ledger.csv", Decimal(60))
    assert lines == [
        "Run: claude-haiku-5-5-high, on claude-haiku-5-5 at effort high, a reply of at most "
        "64,000 tokens",
        "Companies worked side by side: 8",
        "Companies worked: 0, failed: 0",
        "Cases without any row: 0",
        "Cases worked: 0, of them 0 asked of the model",
        "Cases kept: 0",
        "Cases refused: 0",
        "Cases cannot_tell: 0",
        "Cases not_settled: 0",
        "Rows code kept: 0",
        "Amounts read from pages that code kept: 0",
        "Cases left with the rows: 0",
        "Gates that can be worked out, of 0: 0 before, 0 after",
        "Spent in this run: USD 1.23",
        "Spent in all, of the limit of USD 60.00: USD 0.00",
        f"Every case: {run_dir / 'outcomes.csv'}",
        f"Cases for a person: {run_dir / 'review.csv'}",
        f"The figures with the rows: {run_dir / 'years.csv'}",
        "Time: 61 seconds",
    ]


def test_the_fix_command_takes_a_model_an_effort_a_cap_a_limit_and_companies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run on another model, or at another effort, has the folder the model names for it."""
    monkeypatch.chdir(tmp_path)
    seen = _stub_fix(monkeypatch)

    main(
        [
            "poc",
            "fix",
            "--model",
            "claude-opus-5-5",
            "--effort",
            "low",
            "--max-tokens",
            "64000",
            "--limit-usd",
            "2.50",
            "--company",
            "Nvidia",
            "--company",
            "Adobe",
            "--agents",
            "3",
        ]
    )

    assert (seen["model"], seen["effort"], seen["max_tokens"], seen["run"]) == (
        "claude-opus-5-5",
        "low",
        64_000,
        "claude-opus-5-5-low",
    )
    assert seen["companies"] == [COMPANIES[0], COMPANIES[1]]
    assert seen["agents"] == 3
    ledger = seen["places"]
    assert isinstance(ledger, tuple) and isinstance(ledger[3], Ledger)
    assert ledger[3].limit == Decimal("2.50")
    # A name of one's own for the run.
    main(["poc", "fix", "--run", "second-try"])
    assert seen["run"] == "second-try"


def test_a_run_that_left_cases_for_want_of_money_says_so_and_ends_with_status_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """It has not done what it was asked, though running it again goes on where it stopped."""
    monkeypatch.chdir(tmp_path)
    _stub_fix(monkeypatch, stopped_for_money=True)

    status = main(["poc", "fix"])

    assert status == 1
    assert "the run stopped because the money limit was reached" in capsys.readouterr().err


def test_a_company_that_failed_is_told_with_its_reason_and_the_status_is_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The others were worked all the same, and the next run works this one (ADR 0089)."""
    monkeypatch.chdir(tmp_path)
    _stub_fix(monkeypatch, failed=(Failed(COMPANIES[3], "the Claude API could not be reached"),))

    status = main(["poc", "fix"])

    told = capsys.readouterr()
    assert status == 1
    assert "Companies worked: 0, failed: 1" in told.out.splitlines()
    assert told.err.splitlines() == [
        "pyvalue: error: Apple was not worked: the Claude API could not be reached",
        "pyvalue: error: run the command again to work the companies that failed: what was "
        "answered is not asked again",
    ]


def test_a_run_that_stopped_after_failures_in_a_row_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """No further company was started: the fault is not a company's."""
    monkeypatch.chdir(tmp_path)
    failed = tuple(Failed(company, "no credentials") for company in COMPANIES[:5])
    _stub_fix(monkeypatch, failed=failed, stopped_early=True)

    status = main(["poc", "fix"])

    lines = capsys.readouterr().err.splitlines()
    assert status == 1
    assert len(lines) == 6
    assert lines[-1].startswith(
        "pyvalue: error: the run stopped because 5 companies in a row could not be worked; no "
        "further company was started."
    )


def _stub_us_companies(
    monkeypatch: pytest.MonkeyPatch, listed: tuple[Company, ...]
) -> dict[str, object]:
    """Put a list in place of the one made from the universe, and return what it was asked with."""
    asked: dict[str, object] = {}

    def us_companies(database: Database, sources_dir: Path) -> tuple[Company, ...]:
        asked.update(database=database.path, sources_dir=sources_dir)
        return listed

    monkeypatch.setattr("pyvalue.cli.app.us_companies", us_companies)
    return asked


def test_the_fix_command_works_every_us_company_of_the_universe_when_told(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ADR 0091: the list comes from the database and the saved lists, and goes to the run."""
    monkeypatch.chdir(tmp_path)
    seen = _stub_fix(monkeypatch)
    listed = (
        Company("ALPHA INC", "0000001001"),
        Company("MOVED, INC.", "0000002002", ("0000001500",)),
    )
    asked = _stub_us_companies(monkeypatch, listed)

    status = main(["poc", "fix", "--all-us", "--agents", "16", "--run", "all-us"])

    assert status == 0
    assert asked == {
        "database": Path("data") / "pyvalue.db",
        "sources_dir": Path("data") / "sources",
    }
    assert seen["companies"] == listed
    assert (seen["agents"], seen["run"]) == (16, "all-us")
    # Another database, where the universe is kept elsewhere.
    main(["poc", "fix", "--all-us", "--db", "elsewhere.db"])
    assert asked["database"] == Path("elsewhere.db")


def test_without_the_flag_the_universe_is_not_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run on the trial's companies opens no database, as before."""
    monkeypatch.chdir(tmp_path)
    seen = _stub_fix(monkeypatch)
    asked = _stub_us_companies(monkeypatch, ())

    main(["poc", "fix"])

    assert asked == {}
    assert seen["companies"] == COMPANIES


def test_every_us_company_and_a_company_by_name_are_not_asked_together(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A name is a company of the trial's: the two say different things about one run."""
    monkeypatch.chdir(tmp_path)
    seen = _stub_fix(monkeypatch)

    with pytest.raises(SystemExit):
        main(["poc", "fix", "--all-us", "--company", "Nvidia"])

    assert "not allowed with argument" in capsys.readouterr().err
    assert seen == {}


def test_a_universe_that_cannot_be_read_is_one_line_and_status_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """In an empty folder there is no database: the message says what to run first.

    No model is made and no run is started.
    """
    monkeypatch.chdir(tmp_path)
    seen = _stub_fix(monkeypatch)

    status = main(["poc", "fix", "--all-us"])

    assert status == 1
    assert "pyvalue db migrate" in capsys.readouterr().err
    assert "run" not in seen


@pytest.mark.parametrize("agents", ["0", "-2", "many", "1.5"])
def test_a_number_of_agents_that_is_no_whole_number_from_one_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    agents: str,
) -> None:
    """Before anything is read or asked."""
    monkeypatch.chdir(tmp_path)
    seen = _stub_fix(monkeypatch)

    with pytest.raises(SystemExit):
        main(["poc", "fix", "--agents", agents])

    assert f"'{agents}' is not a number of agents (1 or more)" in capsys.readouterr().err
    assert seen == {}


@pytest.mark.parametrize("amount", ["0", "-5", "a lot", "nan"])
def test_a_limit_that_is_no_amount_above_zero_is_refused(
    amount: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """argparse says what is wrong and ends with status 2."""
    with pytest.raises(SystemExit) as stopped:
        main(["poc", "fix", "--limit-usd", amount])

    assert stopped.value.code == 2
    assert f"'{amount}' is not an amount of dollars above zero" in capsys.readouterr().err


@pytest.mark.parametrize("cap", ["0", "-16000", "many", "1.5"])
def test_a_cap_that_is_no_whole_number_of_tokens_is_refused(
    cap: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """argparse says what is wrong and ends with status 2."""
    with pytest.raises(SystemExit) as stopped:
        main(["poc", "fix", "--max-tokens", cap])

    assert stopped.value.code == 2
    assert f"'{cap}' is not a number of tokens (1 or more)" in capsys.readouterr().err


# --- pyvalue poc score -------------------------------------------------------------------------


def test_the_score_command_holds_the_plain_load_or_a_run_against_the_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Without a run, the trial's own folder; with one, the run's, whose rows are applied."""
    monkeypatch.chdir(tmp_path)
    folders: list[Path] = []

    def scored(sources: Path, folder: Path, **arguments: object) -> ScoreOutcome:
        folders.append(folder)
        return ScoreOutcome((), folder / "score.csv", 3)

    monkeypatch.setattr("pyvalue.cli.app.score_companies", scored)

    assert main(["poc", "score"]) == 0
    plain = capsys.readouterr().out.splitlines()
    assert main(["poc", "score", "--run", "claude-haiku-5-5"]) == 0
    run = capsys.readouterr().out.splitlines()

    assert folders == [DEFAULT_POC_DIR, DEFAULT_POC_DIR / "runs" / "claude-haiku-5-5"]
    assert plain == [
        "State: the plain load",
        "Rows of the agent applied: 3",
        "Amounts the agent read from pages, applied: 0",
        "Rows of the answer key: 0",
        "Answers right: 0",
        "Answers wrong: 0",
        "Answers absent: 0",
        "Answers said_not_printed: 0",
        f"Every row of the key: {DEFAULT_POC_DIR / 'score.csv'}",
    ]
    assert run[0] == "State: the run claude-haiku-5-5"
