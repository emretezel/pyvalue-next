"""Regression: a gate was worked out of the amounts of an answer code had refused.

A run writes the amounts code read from a refused answer's lines into the
figure's file, so that the score can hold them against the blind readings.
What works the gates out read that file and never looked at how the
conversation had ended. Found on 2027-01-01, when gate 9 was planned: Ford's
answer on interest expense was refused in the run ``ie-1``, and its amounts
would have given the gate a cover of -0.85 and a failure. The author's word
of that day: no gate uses a refused figure (ADR 0162).

Here one company's answer on interest expense is refused. Its cover would be
3, below the limit of 6, and its leverage is above 1.5: read, the refused
interest fails gate 9. It has to be not worked out instead, for a missing
interest expense, while a second company with the same amounts and a kept
answer still fails.

Author: Emre Tezel
"""

from collections.abc import Callable
from pathlib import Path

import pytest

from pyvalue.csv_file import write_csv
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.gate_parts import GateVerdict
from pyvalue.poc2.gates import debt_service
from pyvalue.poc2.interest_cover import interest_covers_of_runs
from pyvalue.poc2.leverage import leverages_of_runs
from pyvalue.poc2.output import DAYS_HEADER, PERIODS_HEADER, days_file

pytestmark = pytest.mark.regression

_KEPT: tuple[str, str] = ("Alpha", "0000001001")
_REFUSED: tuple[str, str] = ("Beta", "0000002002")


def _a_run(run: Path, flows: dict[str, str], balances: dict[str, str]) -> None:
    """Write the two companies' figures into one run, each with the same amounts."""
    for figure, amount in flows.items():
        rows = [
            [*company, kind, first, last, "read", "printed", amount, "", "", ""]
            for company in (_KEPT, _REFUSED)
            for kind, first, last in (
                ("fiscal_year", "2025-01-01", "2025-12-31"),
                ("twelve_months", "2025-10-01", "2026-09-30"),
            )
        ]
        write_csv(days_file(run, figure), PERIODS_HEADER, rows, Poc2Error)
    for figure, amount in balances.items():
        rows = [
            [*company, "2026-09-30", "read", amount, "", "", ""] for company in (_KEPT, _REFUSED)
        ]
        write_csv(days_file(run, figure), DAYS_HEADER, rows, Poc2Error)


def test_a_refused_interest_expense_fails_no_company_at_gate_9(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """The refused answer's 10 is in the file, and the gate does not read it."""
    run = tmp_path / "all"
    # Net debt of 200 on earnings of 100: a leverage of 2, so the interest
    # is read. A profit of 30 on interest of 10: a cover of 3.
    _a_run(
        run,
        {"operating_income": "30", "depreciation_amortization": "70", "interest_expense": "10"},
        {"total_debt": "300", "cash": "100"},
    )
    keep_answers(run, {("interest_expense", _REFUSED[1]): "refused"})

    covers = interest_covers_of_runs(run, run)
    levered = leverages_of_runs(run, run, run, run)
    kept, refused = (
        debt_service(
            [each for each in covers if each.number == number],
            [each for each in levered if each.number == number],
        )
        for number in (_KEPT[1], _REFUSED[1])
    )

    assert (kept.verdict, kept.value) == (GateVerdict.FAILS, "3.00")
    assert (refused.verdict, refused.value, refused.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        "",
        "missing in the twelve months to 2026-09-30: interest expense",
    )
