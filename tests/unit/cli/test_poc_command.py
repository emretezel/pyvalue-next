"""Tests for ``pyvalue poc check``: a thin command that prints its counts once.

Author: Emre Tezel
"""

from pathlib import Path

import pytest

from pyvalue.cli import main
from pyvalue.poc import DEFAULT_POC_DIR, CheckOutcome
from pyvalue.poc.output import CheckFiles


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
        "Problems absent: 0",
        "Problems no_trailing_twelve_months: 0",
        "Problems impossible: 0",
        "Problems does_not_add_up: 0",
        "Problems far_off: 0",
        "Problems comes_and_goes: 0",
        "Problems off_statement: 0",
        "Problems in older quarters, counted and not asked: 0",
        "Cases for the agent: 0",
        "Gates that can be worked out: 0 of 0",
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
