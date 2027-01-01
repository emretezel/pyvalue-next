"""Tests for the commands of ``pyvalue poc2``: thin commands that print counts once.

``run``, ``score``, ``rate`` and ``gates``.

Author: Emre Tezel
"""

from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from pyvalue.cli import main
from pyvalue.csv_file import write_csv
from pyvalue.poc.agent import Ledger, Verdict
from pyvalue.poc.companies import Company
from pyvalue.poc2 import (
    DEFAULT_POC2_DIR,
    DRAWN,
    PICKED,
    TOTAL_DEBT,
    Agreement,
    CompanyWorked,
    RunFiles,
    RunOutcome,
)
from pyvalue.poc2.cash import CASH
from pyvalue.poc2.companies import ADDED_FOR_CASH, ADDED_FOR_TOTAL_DEBT, picked_for
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.kinds import Kind, KindAnswer
from pyvalue.poc2.output import DAYS_HEADER, PERIODS_HEADER, days_file
from pyvalue.poc2.run import Failed
from pyvalue.poc2.score import ScoredDay, ScoredKind
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.work import FigureOutcome, KindOutcome, Spent

_DEERE: Company = Company("Deere", "0000315189")


def _worked(
    *, left_out: bool = True, stopped_for_money: bool = False, spec: FigureSpec = TOTAL_DEBT
) -> CompanyWorked:
    """Deere, left out for its lending arm, with one figure of it kept."""
    spent = Spent(turns=3, cost=Decimal("0.0412"), stopped_for_money=stopped_for_money)
    kind = KindOutcome(
        Verdict.KEPT, KindAnswer(Kind.LENDING_ARM, left_out, "its arm"), spent=Spent(turns=2)
    )
    debt = FigureOutcome(
        spec, Verdict.NOT_SETTLED if stopped_for_money else Verdict.KEPT, spent=spent
    )
    return CompanyWorked(_DEERE, (), kind, (debt,))


def _stub(
    monkeypatch: pytest.MonkeyPatch,
    *,
    companies: tuple[CompanyWorked, ...] = (),
    failed: tuple[Failed, ...] = (),
) -> dict[str, object]:
    """Put an outcome in place of the run, and nothing in place of the model."""
    seen: dict[str, object] = {}

    def model(name: str, effort: str, max_tokens: int) -> object:
        seen.update(model=name, effort=effort, max_tokens=max_tokens)
        return SimpleNamespace(settings="the model's settings", run_name=f"{name}-{effort}")

    def run(*places: object, **arguments: object) -> RunOutcome:
        seen.update(arguments, places=places)
        name = arguments["run"]
        assert isinstance(name, str)
        return RunOutcome(DEFAULT_POC2_DIR / "runs" / name, companies, failed, 61.2)

    def write(run_dir: Path, figures: tuple[FigureSpec, ...], worked: object) -> RunFiles:
        seen.update(written=worked, written_figures=figures)
        return RunFiles(
            run_dir / "kinds.csv",
            run_dir / "lines.csv",
            run_dir / "page_amounts.csv",
            {spec.key: run_dir / f"{spec.key}.csv" for spec in figures},
            run_dir / "doubts.csv",
            run_dir / "outcomes.csv",
        )

    monkeypatch.setattr("pyvalue.cli.app.ClaudeModel", model)
    monkeypatch.setattr("pyvalue.cli.app.run_companies", run)
    monkeypatch.setattr("pyvalue.cli.app.write_run", write)
    return seen


def test_the_run_command_works_the_sample_on_the_agreed_setting_and_prints_its_counts_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Claude Haiku 5.5 at high effort (ADR 0138), a ledger of its own with USD 55.

    Asked for no figure, a run asks for total debt, which the gates of the
    screen read, on the 18 companies it is tried on (ADR 0141).
    """
    monkeypatch.chdir(tmp_path)
    seen = _stub(monkeypatch, companies=(_worked(),))

    status = main(["poc2", "run", "--sample"])

    lines = capsys.readouterr().out.splitlines()
    run_dir = DEFAULT_POC2_DIR / "runs" / "claude-haiku-5-5-high"
    assert status == 0
    assert (seen["model"], seen["effort"], seen["max_tokens"], seen["run"]) == (
        "claude-haiku-5-5",
        "high",
        64_000,
        "claude-haiku-5-5-high",
    )
    assert seen["companies"] == PICKED + ADDED_FOR_TOTAL_DEBT + DRAWN
    assert seen["figures"] == seen["written_figures"] == (TOTAL_DEBT,)
    assert seen["settings"] == "the model's settings"
    assert seen["agents"] == 4
    places = seen["places"]
    assert isinstance(places, tuple) and isinstance(places[3], Ledger)
    assert places[:2] == (Path("data") / "sources", DEFAULT_POC2_DIR)
    assert (places[3].path, places[3].limit) == (DEFAULT_POC2_DIR / "ledger.csv", Decimal(55))
    assert lines == [
        "Run: claude-haiku-5-5-high, on claude-haiku-5-5 at effort high",
        "Companies worked: 1, failed: 0",
        "Answers kept: 1 on the kind, 1 on total debt",
        "Answers refused: 0 on the kind, 0 on total debt",
        "Answers cannot_tell: 0 on the kind, 0 on total debt",
        "Answers not_settled: 0 on the kind, 0 on total debt",
        "Companies left out: 1 (Deere)",
        "Spent in this run: USD 0.04",
        "Spent in all, of the limit of USD 55.00: USD 0.00",
        f"The kinds: {run_dir / 'kinds.csv'}",
        f"The lines: {run_dir / 'lines.csv'}",
        f"Total debt on every wanted day: {run_dir / 'total_debt.csv'}",
        f"The doubts and the reasons: {run_dir / 'doubts.csv'}",
        f"Every conversation: {run_dir / 'outcomes.csv'}",
        "Time: 61 seconds",
    ]


def test_the_run_command_asks_for_each_figure_named_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """ADR 0141: `--figure` may be given more than once, and a figure named twice is asked once."""
    monkeypatch.chdir(tmp_path)
    seen = _stub(monkeypatch, companies=(_worked(spec=CASH),))

    status = main(["poc2", "run", "--sample", "--figure", "cash", "--figure", "cash"])

    assert status == 0
    assert seen["figures"] == (CASH,)
    # The sample of a figure is the companies picked for it and the five drawn.
    assert seen["companies"] == picked_for(["cash"]) + DRAWN
    assert "Answers kept: 1 on the kind, 1 on cash" in capsys.readouterr().out


def test_a_run_of_two_figures_works_the_companies_of_both(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The figures in the order they are named, and each company once."""
    monkeypatch.chdir(tmp_path)
    seen = _stub(monkeypatch)

    status = main(["poc2", "run", "--picked", "--figure", "cash", "--figure", "total_debt"])

    assert status == 0
    assert seen["figures"] == (CASH, TOTAL_DEBT)
    # Cash is tried on the companies of total debt and on two more (ADR 0143).
    assert seen["companies"] == PICKED + ADDED_FOR_TOTAL_DEBT + ADDED_FOR_CASH
    out = capsys.readouterr().out
    assert "Answers kept: 0 on the kind, 0 on cash, 0 on total debt" in out


def test_the_commands_refuse_a_figure_the_trial_does_not_have(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Which figures there are is said in the error.

    Short-term debt, which the trial began with, is such a figure since it
    was taken out (ADR 0164).
    """
    monkeypatch.chdir(tmp_path)

    for command in (["run", "--sample"], ["score", "--run", "first"]):
        for figure in ("gross_profit", "short_term_debt"):
            with pytest.raises(SystemExit):
                main(["poc2", *command, "--figure", figure])
            refused = capsys.readouterr().err
            assert f"invalid choice: '{figure}'" in refused
            assert "(choose from 'total_debt', 'cash'," in refused


def test_the_run_command_takes_which_companies_a_model_a_name_and_a_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The picked, the drawn, or companies by name."""
    monkeypatch.chdir(tmp_path)
    seen = _stub(monkeypatch)

    # Total debt is tuned on the eleven and on the two added for it.
    assert main(["poc2", "run", "--picked"]) == 0
    assert seen["companies"] == PICKED + ADDED_FOR_TOTAL_DEBT
    # Revenue is tuned on 23: income tax's 21, with Altria and Blackstone (ADR 0153).
    assert main(["poc2", "run", "--picked", "--figure", "revenue"]) == 0
    assert seen["companies"] == picked_for(["revenue"])
    assert [company.name for company in picked_for(["revenue"])][-2:] == [
        "Altria",
        "Blackstone",
    ]
    assert main(["poc2", "run", "--drawn"]) == 0
    assert seen["companies"] == DRAWN
    status = main(
        [
            "poc2", "run", "--company", "Amazon", "--company", "Apple", "--run", "first",
            "--model", "claude-opus-5-5", "--effort", "low", "--agents", "1", "--limit-usd", "2.5",
        ]
    )  # fmt: skip

    assert status == 0
    companies = seen["companies"]
    assert isinstance(companies, tuple)
    assert [company.name for company in companies] == ["Amazon", "Apple"]
    assert (seen["model"], seen["effort"], seen["run"], seen["agents"]) == (
        "claude-opus-5-5",
        "low",
        "first",
        1,
    )
    places = seen["places"]
    assert isinstance(places, tuple) and places[3].limit == Decimal("2.5")
    assert "Companies left out: 0" in capsys.readouterr().out.splitlines()


def test_a_run_has_to_be_told_which_companies_it_works(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A run spends money: which companies it touches is never a default."""
    with pytest.raises(SystemExit) as stopped:
        main(["poc2", "run"])

    assert stopped.value.code == 2
    assert "one of the arguments --company --sample --picked --drawn is required" in (
        capsys.readouterr().err
    )


def test_a_company_that_failed_and_a_run_out_of_money_are_told_and_the_status_is_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A run that left something behind has not done what it was asked."""
    monkeypatch.chdir(tmp_path)
    _stub(
        monkeypatch,
        companies=(_worked(left_out=False, stopped_for_money=True),),
        failed=(Failed(Company("Ford", "0000037996"), "no report is saved"),),
    )

    status = main(["poc2", "run", "--sample"])

    errors = capsys.readouterr().err.splitlines()
    assert status == 1
    assert errors[-2] == "pyvalue: error: Ford was not worked: no report is saved"
    assert errors[-1].startswith(
        "pyvalue: error: the run stopped because the money limit was reached."
    )


def test_the_score_command_holds_a_run_against_the_blind_readings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Counts by verdict, and where every reading is written."""
    monkeypatch.chdir(tmp_path)
    seen: dict[str, object] = {}
    run_dir = DEFAULT_POC2_DIR / "runs" / "first"
    days = (
        ScoredDay(
            "Deere",
            "0000315189",
            "day",
            "2025-11-02",
            "amount",
            5,
            "read",
            5,
            Agreement.AGREES,
            "",
            "",
        ),
        ScoredDay(
            "Deere",
            "0000315189",
            "day",
            "2024-10-27",
            "amount",
            5,
            "read",
            9,
            Agreement.DIFFERS,
            "",
            "",
        ),
    )
    kinds = (
        ScoredKind(
            "Deere", "0000315189", "lending_arm", True, "lending_arm", True, Agreement.AGREES
        ),
    )

    def debt(figure: str, readings: Path, folder: Path) -> tuple[ScoredDay, ...]:
        seen.update(figure=figure, readings=readings, folder=folder)
        return days

    def kind(readings: Path, folder: Path) -> tuple[ScoredKind, ...]:
        seen.update(kinds=readings)
        return kinds

    monkeypatch.setattr("pyvalue.cli.app.score_figure", debt)
    monkeypatch.setattr("pyvalue.cli.app.score_kinds", kind)
    monkeypatch.setattr(
        "pyvalue.cli.app.write_score",
        lambda folder, figure, *_: (folder / f"score_{figure}.csv", folder / "score_kinds.csv"),
    )

    status = main(["poc2", "score", "--run", "first"])

    assert status == 0
    assert seen == {
        "figure": "total_debt",
        "readings": Path("docs/readings/poc2-total-debt-90.csv"),
        "folder": run_dir,
        "kinds": Path("docs/readings/poc2-kinds-18.csv"),
    }
    assert capsys.readouterr().out.splitlines() == [
        "Run: first",
        "Readings of total debt: 2",
        "  agrees: 1",
        "  differs: 1",
        "  not_in_run: 0",
        "Readings of the kind of company: 1",
        "  agrees: 1",
        "  differs: 0",
        "  not_in_run: 0",
        f"Every reading of total debt: {run_dir / 'score_total_debt.csv'}",
        f"Every reading of the kind: {run_dir / 'score_kinds.csv'}",
    ]

    # Another figure is scored against its own readings.
    assert main(["poc2", "score", "--run", "first", "--figure", "cash"]) == 0
    assert (seen["figure"], seen["readings"]) == (
        "cash",
        Path("docs/readings/poc2-cash-100.csv"),
    )
    assert "Readings of cash: 2" in capsys.readouterr().out


def test_a_run_that_is_not_there_is_one_line_and_status_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An error a person can mend is pyvalue's own."""
    monkeypatch.chdir(tmp_path)

    status = main(["poc2", "score", "--run", "nowhere"])

    assert status == 1
    assert capsys.readouterr().err.startswith("pyvalue: error: ")


def _fiscal_year(last_day: str, amount: str) -> list[str]:
    """One fiscal year of Deere in a run's file of a figure of a period."""
    first_day = f"{int(last_day[:4]) - 1}-11-01"
    return [
        "Deere", "0000315189", "fiscal_year", first_day, last_day, "read", "printed", amount,
        "", "", "",
    ]  # fmt: skip


def _two_runs(keep: Callable[..., None]) -> None:
    """A run with five fiscal years of pretax income and one with four of income tax."""
    runs = DEFAULT_POC2_DIR / "runs"
    pretax = [("2021-10-31", "100"), ("2022-10-30", "-100"), ("2023-10-29", "100"),
              ("2024-10-27", "100"), ("2025-11-02", "100")]  # fmt: skip
    tax = [("2021-10-31", "25"), ("2022-10-30", "10"), ("2023-10-29", "-10"), ("2024-10-27", "60")]
    for run, figure, years in (("pt", "pretax_income", pretax), ("tax", "income_tax", tax)):
        write_csv(
            days_file(runs / run, figure),
            PERIODS_HEADER,
            [_fiscal_year(last_day, amount) for last_day, amount in years],
            Poc2Error,
        )
        keep(runs / run)


def test_the_rate_command_works_out_the_tax_rates_of_two_runs_and_prints_its_counts_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    keep_answers: Callable[..., None],
) -> None:
    """ADR 0149: a rate or a reason for every fiscal year, and no model asked."""
    monkeypatch.chdir(tmp_path)
    _two_runs(keep_answers)

    status = main(["poc2", "rate", "--pretax-run", "pt", "--tax-run", "tax"])

    path = DEFAULT_POC2_DIR / "worked" / "pt_tax" / "tax_rate.csv"
    assert status == 0
    assert capsys.readouterr().out.splitlines() == [
        "Pretax income: the run pt",
        "Income tax: the run tax",
        "Fiscal years: 5",
        "  with a rate: 1",
        "  missing: 1",
        "  loss: 1",
        "  benefit: 1",
        "  above: 1",
        f"The tax rate of every fiscal year: {path}",
    ]
    written = path.read_text(encoding="utf-8").splitlines()
    assert len(written) == 6
    assert written[1] == "Deere,0000315189,2020-11-01,2021-10-31,100,25,25.00,,,"

    # The folder may be named, and the same runs write the same bytes.
    assert main(["poc2", "rate", "--pretax-run", "pt", "--tax-run", "tax", "--name", "again"]) == 0
    again = DEFAULT_POC2_DIR / "worked" / "again" / "tax_rate.csv"
    assert again.read_bytes() == path.read_bytes()


def test_the_rate_command_has_to_be_told_both_runs(capsys: pytest.CaptureFixture[str]) -> None:
    """Which run a figure is taken from is never a default."""
    with pytest.raises(SystemExit) as stopped:
        main(["poc2", "rate", "--pretax-run", "pt"])

    assert stopped.value.code == 2
    assert "--tax-run" in capsys.readouterr().err


def test_a_run_the_rate_command_cannot_read_is_one_line_and_status_one(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    keep_answers: Callable[..., None],
) -> None:
    """A run that is not there, or that holds no such figure."""
    monkeypatch.chdir(tmp_path)
    _two_runs(keep_answers)

    # The run of income tax holds no pretax income.
    for runs in (("nowhere", "tax"), ("tax", "tax")):
        status = main(["poc2", "rate", "--pretax-run", runs[0], "--tax-run", runs[1]])

        errors = capsys.readouterr().err.splitlines()
        assert status == 1
        assert len(errors) == 1 and errors[0].startswith("pyvalue: error: ")
    assert not (DEFAULT_POC2_DIR / "worked").exists()


# The thirteen options that name the runs the gates' figures are taken from.
_GATE_RUNS: tuple[str, ...] = (
    "--operating-run", "--pretax-run", "--tax-run", "--debt-run", "--cash-run", "--equity-run",
    "--revenue-run", "--net-income-run", "--operating-cash-flow-run", "--depreciation-run",
    "--interest-run", "--cost-of-revenue-run", "--share-count-run",
)  # fmt: skip

# The twelve months to the end of March 2026 of the two figures that gate 6
# reads: a net income of 40 and a cash of 36, exactly on its limit. And of
# the two that gate 8 adds up: an operating profit of 40 and a depreciation
# of 8, earnings of 48. And of the interest gate 9 holds that operating
# profit against: 5, a cover of 8. And of the two that gate 3 reads: a
# revenue of 400 and a cost of 260, a gross margin of 35%, exactly on its
# limit.
_TWELVE_MONTHS: dict[str, str] = {
    "revenue": "400",
    "cost_of_revenue": "260",
    "net_income": "40",
    "operating_cash_flow": "36",
    "operating_income": "40",
    "depreciation_amortization": "8",
    "interest_expense": "5",
}

# The balances on the last day of those twelve months: a debt of 150 and a
# cash of 30, a net debt of 120, which is exactly two and a half times the
# earnings, gate 8's limit: above one and a half times, so gate 9 reads the
# interest.
_NEWEST_BALANCES: dict[str, str] = {"total_debt": "150", "cash": "30", "total_equity": "0"}


def _gates_of(run: str, name: str) -> list[str]:
    """The command that works the gates out with every figure taken from one run."""
    named_runs = [word for option in _GATE_RUNS for word in (option, run)]
    return ["poc2", "gates", *named_runs, "--name", name]


def _a_run_with_thirteen_figures(
    keep: Callable[..., None], not_kept: dict[tuple[str, str], str] | None = None
) -> None:
    """Ten calendar years of Deere in one run: a return of 15%, and of 20% in the newest.

    The capital is 100 on every year end and 200 on the newest, held as debt
    alone; the profit is 20 a year and 40 in the newest, taxed at a quarter.
    The revenue is 200 a year and 500 in the newest: a margin of 10%, and of
    8% in the newest. The net income is 15 a year and 30 in the newest, and
    the operating cash flow 18 and 45: a cash conversion of 1.20, and of 1.50
    in the newest. The depreciation and amortisation is 5 a year and 8 in the
    newest, and the interest expense 4 and 5. The cost of revenue is 120 a
    year and 300 in the newest: a gross margin of 40% in every year. The
    share count is 100 a year and 104 in the newest, and has no twelve
    months (ADR 0168). The
    twelve months of seven of them are ``_TWELVE_MONTHS``, and the balances
    of their last day
    ``_NEWEST_BALANCES``. Every answer is kept, but for those ``not_kept``
    names by figure and SEC number.
    """
    run = DEFAULT_POC2_DIR / "runs" / "all"
    years = [str(year) for year in range(2016, 2026)]
    for figure, amount, newest in (
        ("operating_income", "20", "40"),
        ("pretax_income", "100", "100"),
        ("income_tax", "25", "25"),
        ("revenue", "200", "500"),
        ("net_income", "15", "30"),
        ("operating_cash_flow", "18", "45"),
        ("depreciation_amortization", "5", "8"),
        ("interest_expense", "4", "5"),
        ("cost_of_revenue", "120", "300"),
        ("diluted_shares_average", "100", "104"),
    ):
        rows = [
            [
                "Deere",
                "0000315189",
                "fiscal_year",
                f"{year}-01-01",
                f"{year}-12-31",
                "read",
                "printed",
                newest if year == "2025" else amount,
                "",
                "",
                "",
            ]  # fmt: skip
            for year in years
        ]
        if figure in _TWELVE_MONTHS:
            rows.append(
                [
                    "Deere",
                    "0000315189",
                    "twelve_months",
                    "2025-04-01",
                    "2026-03-31",
                    "read",
                    "worked out",
                    _TWELVE_MONTHS[figure],
                    "",
                    "",
                    "",
                ]  # fmt: skip
            )
        write_csv(days_file(run, figure), PERIODS_HEADER, rows, Poc2Error)
    for figure, amount, newest in (
        ("total_debt", "100", "200"),
        ("cash", "0", "0"),
        ("total_equity", "0", "0"),
    ):
        write_csv(
            days_file(run, figure),
            DAYS_HEADER,
            [
                [
                    "Deere",
                    "0000315189",
                    f"{year}-12-31",
                    "read",
                    newest if year == "2025" else amount,
                    "",
                    "",
                    "",
                ]  # fmt: skip
                for year in ["2015", *years]
            ]
            + [["Deere", "0000315189", "2026-03-31", "read", _NEWEST_BALANCES[figure], "", "", ""]],
            Poc2Error,
        )
    keep(run, not_kept)


def test_the_gates_command_works_out_twelve_gates_of_thirteen_runs_and_prints_its_counts_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    keep_answers: Callable[..., None],
) -> None:
    """ADR 0150 to 0170: a return, a margin and a conversion a year, a verdict a gate, no model."""
    monkeypatch.chdir(tmp_path)
    _a_run_with_thirteen_figures(keep_answers)

    status = main(_gates_of("all", "first"))

    folder = DEFAULT_POC2_DIR / "worked" / "first"
    assert status == 0
    assert capsys.readouterr().out.splitlines() == [
        "Operating profit: the run all",
        "Pretax income: the run all",
        "Income tax: the run all",
        "Total debt: the run all",
        "Cash: the run all",
        "Equity: the run all",
        "Revenue: the run all",
        "Net income: the run all",
        "Operating cash flow: the run all",
        "Depreciation and amortisation: the run all",
        "Interest expense: the run all",
        "Cost of revenue: the run all",
        "Share count: the run all",
        "Figures left unread, their answer not kept: 0",
        "Companies: 1",
        "Fiscal years of operating profit: 10",
        "Fiscal years of net income: 10",
        "Fiscal years of the share count: 10",
        "  return_on_capital_years: 1 passes, 0 fails, 0 not_worked_out",
        "  return_on_capital_worst_year: 1 passes, 0 fails, 0 not_worked_out",
        "  gross_margin: 1 passes, 0 fails, 0 not_worked_out",
        "  gross_margin_steadiness: 1 passes, 0 fails, 0 not_worked_out",
        "  operating_margin_floor: 1 passes, 0 fails, 0 not_worked_out",
        "  cash_conversion: 1 passes, 0 fails, 0 not_worked_out",
        "  cash_conversion_ten_years: 1 passes, 0 fails, 0 not_worked_out",
        "  leverage: 1 passes, 0 fails, 0 not_worked_out",
        "  debt_service: 1 passes, 0 fails, 0 not_worked_out",
        "  no_loss_year: 1 passes, 0 fails, 0 not_worked_out",
        "  share_count_growth: 1 passes, 0 fails, 0 not_worked_out",
        "  return_on_added_capital: 1 passes, 0 fails, 0 not_worked_out",
        f"The return of every fiscal year: {folder / 'returns.csv'}",
        f"The margin of every fiscal year: {folder / 'margins.csv'}",
        "The gross margin of every fiscal year and of the twelve months: "
        f"{folder / 'gross_margins.csv'}",
        "The cash conversion of every fiscal year and of the twelve months: "
        f"{folder / 'conversions.csv'}",
        f"The leverage of the twelve months: {folder / 'leverage.csv'}",
        f"The interest cover of the twelve months: {folder / 'interest_cover.csv'}",
        f"The figures left unread: {folder / 'refused.csv'}",
        f"The gates of every company: {folder / 'gates.csv'}",
    ]
    returns = (folder / "returns.csv").read_text(encoding="utf-8").splitlines()
    assert len(returns) == 11
    # 30 after tax over the average of 100 and 200.
    assert returns[-1] == (
        "Deere,0000315189,2025-01-01,2025-12-31,40,25.00,,25.00,30,2024-12-31,100,0,0,100,"
        "200,0,0,200,20.00,"
    )
    assert (folder / "gates.csv").read_text(encoding="utf-8").splitlines()[1:] == [
        "Deere,0000315189,return_on_capital_years,passes,10 of 10,",
        "Deere,0000315189,return_on_capital_worst_year,passes,15.00,"
        "lowest in the year to 2016-12-31",
        # 400 less 260, over 400: exactly on the limit.
        "Deere,0000315189,gross_margin,passes,35.00,the twelve months to 2026-03-31",
        # 40% in every one of the ten years.
        "Deere,0000315189,gross_margin_steadiness,passes,0.00,the spread of 10 years",
        # The newest of the seven years the gate reads: 40 over 500.
        "Deere,0000315189,operating_margin_floor,passes,8.00,lowest in the year to 2025-12-31",
        # 36 over 40: exactly on the limit.
        "Deere,0000315189,cash_conversion,passes,0.90,the twelve months to 2026-03-31",
        # Nine years of 18 over 15 and one of 45 over 30.
        "Deere,0000315189,cash_conversion_ten_years,passes,1.20,the middle of 10 years",
        # 150 less 30, over 40 and 8: exactly on the limit.
        "Deere,0000315189,leverage,passes,2.50,the twelve months to 2026-03-31",
        # Not spared by a leverage above 1.5: 40 over 5.
        "Deere,0000315189,debt_service,passes,8.00,the twelve months to 2026-03-31",
        "Deere,0000315189,no_loss_year,passes,15,lowest in the year to 2016-12-31",
        # 104 shares where there were 100 in the fifth year before.
        "Deere,0000315189,share_count_growth,passes,0.79,2020-12-31 to 2025-12-31",
        # 30 less 15 after tax, over 200 less 100.
        "Deere,0000315189,return_on_added_capital,passes,15.00,2020-12-31 to 2025-12-31",
    ]

    margins = (folder / "margins.csv").read_text(encoding="utf-8").splitlines()
    assert len(margins) == 11
    assert margins[1] == "Deere,0000315189,2016-01-01,2016-12-31,20,200,10.00,"
    assert margins[-1] == "Deere,0000315189,2025-01-01,2025-12-31,40,500,8.00,"

    # One row a fiscal year, and the twelve months after them: both margins
    # of each, and that the gross one is read.
    grossed = (folder / "gross_margins.csv").read_text(encoding="utf-8").splitlines()
    assert len(grossed) == 12
    assert grossed[1] == (
        "Deere,0000315189,fiscal_year,2016-01-01,2016-12-31,200,120,40.00,20,10.00,gross,"
    )
    assert grossed[-1] == (
        "Deere,0000315189,twelve_months,2025-04-01,2026-03-31,400,260,35.00,40,10.00,gross,"
    )

    # One row a fiscal year, and the twelve months after them.
    conversions = (folder / "conversions.csv").read_text(encoding="utf-8").splitlines()
    assert len(conversions) == 12
    assert conversions[1] == "Deere,0000315189,fiscal_year,2016-01-01,2016-12-31,18,15,1.20,"
    assert conversions[-2] == "Deere,0000315189,fiscal_year,2025-01-01,2025-12-31,45,30,1.50,"
    assert conversions[-1] == "Deere,0000315189,twelve_months,2025-04-01,2026-03-31,36,40,0.90,"

    # One row a company: its twelve months, with the balances of their last day.
    assert (folder / "leverage.csv").read_text(encoding="utf-8").splitlines()[1:] == [
        "Deere,0000315189,2025-04-01,2026-03-31,150,30,120,40,8,48,2.50,"
    ]

    # One row a company: the operating profit of its twelve months and their interest.
    assert (folder / "interest_cover.csv").read_text(encoding="utf-8").splitlines()[1:] == [
        "Deere,0000315189,2025-04-01,2026-03-31,40,5,8.00,"
    ]
    # Every answer was kept: nothing was left unread.
    assert (folder / "refused.csv").read_text(encoding="utf-8").splitlines() == [
        "company,number,figure,run,verdict"
    ]

    # The same runs write the same bytes.
    assert main(_gates_of("all", "again")) == 0
    again = DEFAULT_POC2_DIR / "worked" / "again"
    for file in (
        "returns.csv",
        "margins.csv",
        "gross_margins.csv",
        "conversions.csv",
        "leverage.csv",
        "interest_cover.csv",
        "refused.csv",
        "gates.csv",
    ):
        assert (again / file).read_bytes() == (folder / file).read_bytes()


def test_the_gates_command_reads_no_figure_of_an_answer_that_was_not_kept(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    keep_answers: Callable[..., None],
) -> None:
    """ADR 0162: a refused interest leaves gate 9 not worked out, and is listed."""
    monkeypatch.chdir(tmp_path)
    _a_run_with_thirteen_figures(keep_answers, {("interest_expense", "0000315189"): "refused"})

    status = main(_gates_of("all", "first"))

    folder = DEFAULT_POC2_DIR / "worked" / "first"
    printed = capsys.readouterr().out.splitlines()
    assert status == 0
    assert "Figures left unread, their answer not kept: 1" in printed
    assert "  debt_service: 0 passes, 0 fails, 1 not_worked_out" in printed
    # The other eleven gates read other figures, and stand.
    assert sum("1 passes, 0 fails, 0 not_worked_out" in line for line in printed) == 11
    assert (folder / "refused.csv").read_text(encoding="utf-8").splitlines()[1:] == [
        "Deere,0000315189,interest_expense,all,refused"
    ]
    gates = (folder / "gates.csv").read_text(encoding="utf-8").splitlines()
    assert (
        "Deere,0000315189,debt_service,not_worked_out,,"
        "missing in the twelve months to 2026-03-31: interest expense"
    ) in gates
    assert (folder / "interest_cover.csv").read_text(encoding="utf-8").splitlines()[1:] == [
        "Deere,0000315189,2025-04-01,2026-03-31,40,,,missing: interest expense"
    ]


def test_the_gates_command_reads_the_operating_margin_of_a_company_without_a_cost(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    keep_answers: Callable[..., None],
) -> None:
    """ADR 0167: 'none' in a run's file is a state, and its amount of 0 is never a cost."""
    monkeypatch.chdir(tmp_path)
    _a_run_with_thirteen_figures(keep_answers)
    # The answer on cost of revenue says 'none' for every year and quarter,
    # as a run writes it: no first day, the amount 0, and no twelve months.
    run = DEFAULT_POC2_DIR / "runs" / "all"
    none = [
        ["Deere", "0000315189", kind, "", last_day, "none", "", "0", "", "", ""]
        for kind, last_day in (
            *(("fiscal_year", f"{year}-12-31") for year in range(2016, 2026)),
            *(("quarter", day) for day in ("2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31")),
        )
    ]
    write_csv(days_file(run, "cost_of_revenue"), PERIODS_HEADER, none, Poc2Error)

    status = main(_gates_of("all", "first"))

    folder = DEFAULT_POC2_DIR / "worked" / "first"
    capsys.readouterr()
    assert status == 0
    gates = (folder / "gates.csv").read_text(encoding="utf-8").splitlines()
    in_place = "the operating margin is read: no cost of revenue"
    # 40 over 400 in the twelve months; 20 over 200 a year and 40 over 500
    # in the newest.
    assert (
        f"Deere,0000315189,gross_margin,fails,10.00,the twelve months to 2026-03-31; {in_place}"
    ) in gates
    assert (
        "Deere,0000315189,gross_margin_steadiness,passes,0.60,"
        f'"the spread of 10 years; {in_place} in the year to 2025-12-31, and in 9 more years"'
    ) in gates
    grossed = (folder / "gross_margins.csv").read_text(encoding="utf-8").splitlines()
    assert grossed[-1] == (
        "Deere,0000315189,twelve_months,2025-04-01,2026-03-31,400,none,,40,10.00,operating,"
    )


def test_the_gates_command_leaves_gates_3_and_4_open_for_a_refused_cost_of_revenue(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    keep_answers: Callable[..., None],
) -> None:
    """ADR 0162 and ADR 0167: a refused cost gives no margin, and is listed."""
    monkeypatch.chdir(tmp_path)
    _a_run_with_thirteen_figures(keep_answers, {("cost_of_revenue", "0000315189"): "refused"})

    status = main(_gates_of("all", "first"))

    folder = DEFAULT_POC2_DIR / "worked" / "first"
    printed = capsys.readouterr().out.splitlines()
    assert status == 0
    assert "  gross_margin: 0 passes, 0 fails, 1 not_worked_out" in printed
    assert "  gross_margin_steadiness: 0 passes, 0 fails, 1 not_worked_out" in printed
    assert (folder / "refused.csv").read_text(encoding="utf-8").splitlines()[1:] == [
        "Deere,0000315189,cost_of_revenue,all,refused"
    ]
    gates = (folder / "gates.csv").read_text(encoding="utf-8").splitlines()
    assert (
        "Deere,0000315189,gross_margin,not_worked_out,,"
        "missing in the twelve months to 2026-03-31: cost of revenue"
    ) in gates
    assert (
        "Deere,0000315189,gross_margin_steadiness,not_worked_out,,"
        '"missing in the year to 2025-12-31: cost of revenue, and in 9 more years"'
    ) in gates


def test_the_gates_command_has_to_be_told_every_run_and_the_folder(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Which run a figure is taken from is never a default, and neither is where it is written."""
    whole = _gates_of("all", "first")
    for option in (*_GATE_RUNS, "--name"):
        at = whole.index(option)
        with pytest.raises(SystemExit) as stopped:
            main(whole[:at] + whole[at + 2 :])

        assert stopped.value.code == 2
        assert option in capsys.readouterr().err


def test_a_run_the_gates_command_cannot_read_is_one_line_and_status_one(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    keep_answers: Callable[..., None],
) -> None:
    """A run that is not there: nothing is written."""
    monkeypatch.chdir(tmp_path)
    _a_run_with_thirteen_figures(keep_answers)

    status = main(_gates_of("nowhere", "first"))

    errors = capsys.readouterr().err.splitlines()
    assert status == 1
    assert len(errors) == 1 and errors[0].startswith("pyvalue: error: ")
    assert not (DEFAULT_POC2_DIR / "worked").exists()

    # The run of net income alone is not there, or that of operating cash
    # flow, of depreciation and amortisation, of interest expense, of cost
    # of revenue, or of the share count: each is read before anything is
    # written, so the returns and the margins leave no folder either.
    for option in (
        "--net-income-run",
        "--operating-cash-flow-run",
        "--depreciation-run",
        "--interest-run",
        "--cost-of-revenue-run",
        "--share-count-run",
    ):
        whole = _gates_of("all", "first")
        whole[whole.index(option) + 1] = "nowhere"

        status = main(whole)

        errors = capsys.readouterr().err.splitlines()
        assert status == 1
        assert len(errors) == 1 and errors[0].startswith("pyvalue: error: ")
        assert not (DEFAULT_POC2_DIR / "worked").exists()
