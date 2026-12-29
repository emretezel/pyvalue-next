"""Tests for ``pyvalue.poc2.score``: a run held against the blind readings.

Author: Emre Tezel
"""

from pathlib import Path

import pytest

from pyvalue.csv_file import write_csv
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import DAYS_HEADER, KINDS_FILE, KINDS_HEADER, days_file
from pyvalue.poc2.score import (
    KIND_READINGS_HEADER,
    READINGS_HEADER,
    Agreement,
    agrees,
    score_figure,
    score_kinds,
    write_score,
)


def _reading(day: str, expected: str, amount: str, number: str = "0000001001") -> list[str]:
    """One blind reading of short-term debt."""
    return [
        "Alpha",
        number,
        "short_term_debt",
        "day",
        "",
        day,
        expected,
        amount,
        "Current portion of long-term debt",
        "0001001001-26-010100",
        "2026-12-25",
        "balance sheet",
    ]


# The figure these tests score.
_FIGURE: str = "short_term_debt"


def _day(day: str, state: str, amount: str) -> list[str]:
    """One day of a run's figures."""
    return ["Alpha", "0000001001", day, state, amount, "", "", ""]


def _files(tmp_path: Path, readings: list[list[str]], run: list[list[str]]) -> tuple[Path, Path]:
    readings_file = tmp_path / "readings.csv"
    run_dir = tmp_path / "run"
    write_csv(readings_file, READINGS_HEADER, readings, Poc2Error)
    write_csv(days_file(run_dir, _FIGURE), DAYS_HEADER, run, Poc2Error)
    return readings_file, run_dir


def test_each_reading_is_marked_against_the_runs_figure(tmp_path: Path) -> None:
    """Within 5% agrees; none is zero; not stated is no amount; a day the run lacks says so."""
    readings, run_dir = _files(
        tmp_path,
        [
            _reading("2025-12-31", "amount", "100000000"),
            _reading("2025-09-30", "amount", "100000000"),
            _reading("2025-06-30", "none", ""),
            _reading("2025-03-31", "not_stated", ""),
            _reading("2024-12-31", "amount", "7000000"),
            _reading("2025-12-31", "amount", "5", number="0000009009"),
            # A reading of another figure is not this score's.
            ["Alpha", "0000001001", "cash", "day", "", "2025-12-31", "amount", "9", "", "", "", ""],
        ],
        [
            _day("2025-12-31", "read", "104000000"),
            _day("2025-09-30", "read", "106000000"),
            _day("2025-06-30", "none", "0"),
            _day("2025-03-31", "not_stated", ""),
            _day("2024-12-31", "not_stated", ""),
        ],
    )

    scored = score_figure(_FIGURE, readings, run_dir)

    assert [(each.day, each.verdict) for each in scored] == [
        ("2025-12-31", Agreement.AGREES),
        ("2025-09-30", Agreement.DIFFERS),
        ("2025-06-30", Agreement.AGREES),
        ("2025-03-31", Agreement.AGREES),
        ("2024-12-31", Agreement.DIFFERS),
        ("2025-12-31", Agreement.NOT_IN_RUN),
    ]
    assert (scored[0].read, scored[0].run, scored[0].run_state) == (
        100_000_000,
        104_000_000,
        "read",
    )
    assert (scored[5].run, scored[5].run_state) == (None, "")


def test_what_agreeing_means() -> None:
    """The author's tolerance of 2026-12-20: within plus or minus 5%."""
    assert agrees("amount", 100, "read", 105)
    assert agrees("amount", 100, "read", 95)
    assert not agrees("amount", 100, "read", 106)
    assert not agrees("amount", 100, "not_stated", None)
    # A reading of zero, or of none, agrees with a zero however the run got it.
    assert agrees("amount", 0, "read", 0)
    assert agrees("none", None, "read", 0)
    assert not agrees("none", None, "read", 1)
    assert not agrees("not_stated", None, "none", 0)


def test_a_reading_that_is_none_is_refused(tmp_path: Path) -> None:
    """An amount exactly where one is expected, and one of the three words."""
    for bad, message in (
        (_reading("2025-12-31", "maybe", "1"), "is not amount, none or not_stated"),
        (_reading("2025-12-31", "amount", ""), "gives an amount exactly where it expects one"),
        (_reading("2025-12-31", "none", "5"), "gives an amount exactly where it expects one"),
        (_reading("2025-12-31", "amount", "five"), "is not an amount"),
    ):
        readings, run_dir = _files(tmp_path, [bad], [])
        with pytest.raises(Poc2Error, match=message):
            score_figure(_FIGURE, readings, run_dir)


def test_the_kinds_agree_where_both_leave_the_company_out_or_both_keep_it(
    tmp_path: Path,
) -> None:
    """Two readers may name a kept company differently: what counts is whether it stays."""
    readings = tmp_path / "kinds.csv"
    run_dir = tmp_path / "run"
    write_csv(
        readings,
        KIND_READINGS_HEADER,
        [
            ["Alpha", "0000001001", "ordinary", "no", "a maker", "2026-12-25"],
            ["Beta", "0000002002", "lending_arm", "yes", "its arm", "2026-12-25"],
            ["Gamma", "0000003003", "ordinary", "no", "a seller", "2026-12-25"],
            ["Delta", "0000004004", "ordinary", "no", "a maker", "2026-12-25"],
        ],
        Poc2Error,
    )
    write_csv(
        run_dir / KINDS_FILE,
        KINDS_HEADER,
        [
            ["Alpha", "0000001001", "kept", "lending_arm", "no", "small", "", "", "", "", ""],
            ["Beta", "0000002002", "kept", "lending_arm", "no", "small", "", "", "", "", ""],
            ["Delta", "0000004004", "not_settled", "", "", "no answer", "", "", "", "", ""],
        ],
        Poc2Error,
    )

    scored = score_kinds(readings, run_dir)

    assert [(each.company, each.verdict) for each in scored] == [
        ("Alpha", Agreement.AGREES),
        ("Beta", Agreement.DIFFERS),
        ("Gamma", Agreement.NOT_IN_RUN),
        # The run gave no answer: it does not agree.
        ("Delta", Agreement.DIFFERS),
    ]
    assert (scored[0].run_kind, scored[0].run_left_out) == ("lending_arm", False)
    assert scored[3].run_left_out is None


def test_each_figure_is_scored_from_its_own_file(tmp_path: Path) -> None:
    """ADR 0141: a run holds a file for each figure, and a reading says which it is of."""
    other = ["Alpha", "0000001001", "long_term_debt", "day", "", "2025-12-31", "amount", "400"]
    readings, run_dir = _files(
        tmp_path,
        [_reading("2025-12-31", "amount", "100"), [*other, "", "", "", ""]],
        [_day("2025-12-31", "read", "100")],
    )
    write_csv(
        days_file(run_dir, "long_term_debt"),
        DAYS_HEADER,
        [_day("2025-12-31", "read", "380")],
        Poc2Error,
    )

    short = score_figure(_FIGURE, readings, run_dir)
    long = score_figure("long_term_debt", readings, run_dir)

    assert [(each.read, each.run, each.verdict) for each in short] == [(100, 100, Agreement.AGREES)]
    assert [(each.read, each.run, each.verdict) for each in long] == [(400, 380, Agreement.AGREES)]
    assert days_file(run_dir, "long_term_debt").name == "long_term_debt.csv"


def test_the_score_is_written_into_the_runs_folder(tmp_path: Path) -> None:
    """One file for short-term debt and one for the kinds."""
    readings, run_dir = _files(
        tmp_path, [_reading("2025-12-31", "amount", "100")], [_day("2025-12-31", "read", "100")]
    )
    kinds = tmp_path / "kinds.csv"
    write_csv(kinds, KIND_READINGS_HEADER, [], Poc2Error)
    write_csv(run_dir / KINDS_FILE, KINDS_HEADER, [], Poc2Error)

    debt_file, kind_file = write_score(
        run_dir, _FIGURE, score_figure(_FIGURE, readings, run_dir), score_kinds(kinds, run_dir)
    )

    # Named by the figure, so that two figures of one run do not share a file.
    assert debt_file == run_dir / "score_short_term_debt.csv"
    assert debt_file.read_text(encoding="utf-8").splitlines() == [
        "company,number,period,day,expected,read,run_state,run,verdict,label,filing",
        "Alpha,0000001001,day,2025-12-31,amount,100,read,100,agrees,"
        "Current portion of long-term debt,0001001001-26-010100",
    ]
    assert kind_file.read_text(encoding="utf-8").splitlines() == [
        "company,number,read_kind,read_left_out,run_kind,run_left_out,verdict"
    ]
