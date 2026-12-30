"""The second trial end to end on the checked-in sample report, with no request (ADR 0139).

The sample report is saved as the download saves a filing, read from disk,
and worked by a scripted model: the kind of company, the lines of short-term
debt, the run's files, the score against a reading, and a second run that
asks nothing and writes the same bytes.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from pyvalue.csv_file import write_csv
from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.companies import Company
from pyvalue.poc2 import (
    SHORT_TERM_DEBT,
    Agreement,
    Poc2Error,
    run_companies,
    score_figure,
    score_kinds,
    write_run,
)
from pyvalue.poc2.score import KIND_READINGS_HEADER, READINGS_HEADER
from pyvalue.poc2.views import TAGS_HEAD

type SaveSample = Callable[[Path, str, date, str, Mapping[bytes, bytes]], Path]

_ALPHA: Company = Company("Alpha", "0000001001")
_USAGE: Usage = Usage(1_000, 100, 0, 0)


def _play(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
    """Say Alpha is ordinary, and has no short-term debt: its balance sheet prints none."""
    if "Say what kind of business it is" in opening:
        kind: dict[str, object] = {
            "kind": "ordinary",
            "left_out": False,
            "reason": "it sells equipment and services",
            "tag": "",
            "filing": "",
            "page": "",
            "line": 0,
            "words": "",
        }
        return Reply("", (ToolCall("call", "submit_kind", kind),), "tool_use", _USAGE)
    # The opening on a figure ends with every tag of the saved report (ADR 0151).
    assert TAGS_HEAD in opening
    debt: dict[str, object] = {
        "answer": "lines",
        "lines": [{"read": "none", "tags": [], "since": "", "until": ""}],
        "page_amounts": [],
        "not_stated": [],
        "reasons": [],
        "reason": "no borrowing is printed under its liabilities",
    }
    return Reply("", (ToolCall("call", "submit", debt),), "tool_use", _USAGE)


def _never(opening: str, turn: int, sent: str | Sequence[ToolResult]) -> Reply:
    raise AssertionError("a saved answer was asked for again")


@pytest.mark.integration
def test_a_saved_report_is_worked_scored_and_replayed_to_the_same_bytes(
    tmp_path: Path, save_sample: SaveSample, scripted: Callable[..., Model]
) -> None:
    """From the zip on disk to the score, and again with no request."""
    sources = tmp_path / "sources"
    save_sample(
        sources / "sec" / "filings" / _ALPHA.number,
        "10-K",
        date(2026, 2, 20),
        "0001001001-26-000001",
        {},
    )
    ledger = Ledger(tmp_path / "poc2" / "ledger.csv", Decimal(55))

    def run(model: Model) -> dict[str, bytes]:
        figures = (SHORT_TERM_DEBT,)
        outcome = run_companies(
            sources,
            tmp_path / "poc2",
            model,
            ledger,
            run="first",
            companies=(_ALPHA,),
            figures=figures,
            agents=1,
        )
        assert outcome.failed == ()
        (worked,) = outcome.companies
        (debt,) = worked.figures
        assert worked.kind is not None
        assert (worked.kind.verdict, debt.verdict) == (Verdict.KEPT, Verdict.KEPT)
        files = write_run(outcome.run_dir, figures, outcome.companies)
        return {
            path.name: path.read_bytes()
            for path in (
                files.kinds,
                files.lines,
                files.amounts,
                *files.days.values(),
                files.doubts,
            )
        }

    first = run(scripted(_play))
    spent = ledger.spent

    # The sample report's balance sheet is of 31 December 2025.
    debt = first["short_term_debt.csv"].decode().splitlines()
    assert debt[-1] == "Alpha,0000001001,2025-12-31,none,0,,,"
    assert first["lines.csv"].decode().splitlines()[1] == "Alpha,0000001001,short_term_debt,none,,,"
    assert (
        first["kinds.csv"].decode().splitlines()[1].startswith("Alpha,0000001001,kept,ordinary,no,")
    )

    # Held against a reading made from the page: none, and an ordinary company.
    run_dir = tmp_path / "poc2" / "runs" / "first"
    readings = tmp_path / "readings.csv"
    kinds = tmp_path / "kinds.csv"
    write_csv(
        readings,
        READINGS_HEADER,
        [
            ["Alpha", _ALPHA.number, "short_term_debt", "day", "", "2025-12-31", "none", "",
             "", "0001001001-26-000001", "2026-12-25", "no borrowing on the balance sheet"],
        ],
        Poc2Error,
    )  # fmt: skip
    write_csv(
        kinds,
        KIND_READINGS_HEADER,
        [["Alpha", _ALPHA.number, "ordinary", "no", "sells equipment", "2026-12-25"]],
        Poc2Error,
    )
    scored = score_figure(SHORT_TERM_DEBT.key, readings, run_dir)
    assert [each.verdict for each in scored] == [Agreement.AGREES]
    assert [each.verdict for each in score_kinds(kinds, run_dir)] == [Agreement.AGREES]

    # A second run asks nothing, spends nothing and writes the same bytes.
    assert run(scripted(_never)) == first
    assert ledger.spent == spent
