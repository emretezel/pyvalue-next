"""Tests for ``pyvalue statements load``: a thin command that prints its counts once.

Author: Emre Tezel
"""

from collections import Counter
from pathlib import Path

import pytest

from pyvalue.cli import main
from pyvalue.db import Database
from pyvalue.statements import DEFAULT_REPORTS_DIR, FindingKind, LoadCounts, StatementsLoad

_OUTCOME = StatementsLoad(
    counts=LoadCounts(
        companies=577,
        reports=7000,
        without_statements=390,
        not_read=1,
        documents=7000,
        facts=4_000_000,
        rounded=13_000,
        fiscal_years=6_800,
        figures=235_000,
        worked_out=14_000,
        share_counts=23_000,
    ),
    findings=Counter({FindingKind.RESTATED: 12, FindingKind.UNPLACED_LINE: 3}),
    findings_file=DEFAULT_REPORTS_DIR / "findings.csv",
    seconds=180.4,
)


def _stub(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """Put the prepared outcome in place of the load and return what it was called with."""
    seen: dict[str, object] = {}

    def load(database: Database, *places: Path, **arguments: object) -> StatementsLoad:
        seen.update(arguments, database=database.path, places=places)
        return _OUTCOME

    monkeypatch.setattr("pyvalue.cli.app.load_statements", load)
    return seen


def test_the_command_prints_its_counts_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The author's rule: counts once at the end, never a line per step."""
    monkeypatch.chdir(tmp_path)
    seen = _stub(monkeypatch)

    status = main(["statements", "load", "--processes", "3"])

    lines = capsys.readouterr().out.splitlines()
    assert status == 0
    assert seen["processes"] == 3
    assert callable(seen["progress"])
    assert lines[:10] == [
        f"Database: {Path('data') / 'pyvalue.db'}",
        "Companies found at the SEC: 577",
        "Reports read: 7,000",
        "Reports without tagged statements, left to the agent: 390",
        "Reports not read: 1",
        "Documents: 7,000",
        "Facts: 4,000,000, of them 13,000 amounts rounded to whole units",
        "Fiscal years: 6,800",
        "Figures: 235,000, of them 14,000 worked out",
        "Share counts: 23,000",
    ]
    assert "Findings restated: 12" in lines
    assert "Findings unplaced_line: 3" in lines
    assert "Findings scale_outlier: 0" in lines
    assert lines[-2:] == [
        f"Every finding: {DEFAULT_REPORTS_DIR / 'findings.csv'}",
        "Time: 180 seconds",
    ]


@pytest.mark.parametrize("count", ["0", "-1", "many"])
def test_a_number_of_processes_below_one_is_refused(
    count: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """argparse refuses it before anything runs."""
    with pytest.raises(SystemExit):
        main(["statements", "load", "--processes", count])
    assert "processes" in capsys.readouterr().err
