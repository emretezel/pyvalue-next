"""Tests for ``pyvalue.poc2.output.read_figure``: a figure of a run read back from its file.

And for ``read_figure_with``, which what code works out of saved runs reads
a figure by: a run without a row of the kind it works with is refused.

What a run writes is tested with the runs and the figures; this is the way
back, which the score and the tax rate read (ADR 0149).

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.csv_file import write_csv
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import (
    DAY,
    DAYS_HEADER,
    FISCAL_YEAR,
    PERIODS_HEADER,
    QUARTER,
    FigureRow,
    days_file,
    read_figure,
    read_figure_with,
    whole_amount,
)

_NUMBER: str = "0000001001"


def test_a_figure_of_days_is_read_back_a_row_a_day(tmp_path: Path) -> None:
    """A balance has no period: it is of a day, and a day without an amount has none."""
    write_csv(
        days_file(tmp_path, "total_debt"),
        DAYS_HEADER,
        [
            ["Alpha", _NUMBER, "2025-12-31", "read", "500", "us-gaap:Debt", "report-2025", ""],
            ["Alpha", _NUMBER, "2025-09-30", "none", "0", "", "", ""],
            ["Alpha", _NUMBER, "2025-06-30", "not_stated", "", "", "", "no report"],
        ],
        Poc2Error,
    )

    rows = read_figure(tmp_path, "total_debt")

    assert rows == (
        FigureRow("Alpha", _NUMBER, DAY, None, date(2025, 12, 31), "read", 500, "report-2025"),
        FigureRow("Alpha", _NUMBER, DAY, None, date(2025, 9, 30), "none", 0, ""),
        FigureRow("Alpha", _NUMBER, DAY, None, date(2025, 6, 30), "not_stated", None, ""),
    )


def test_a_figure_of_periods_is_read_back_with_its_kind_of_period(tmp_path: Path) -> None:
    """The form of the file is told by its first line; a row may give no first day."""
    write_csv(
        days_file(tmp_path, "income_tax"),
        PERIODS_HEADER,
        [
            ["Alpha", _NUMBER, QUARTER, "", "2025-03-31", "joined", "", "", "", "", ""],
            [
                "Alpha", _NUMBER, FISCAL_YEAR, "2025-01-01", "2025-12-31", "read", "printed",
                "-20", "us-gaap:IncomeTaxExpenseBenefit", "report-2025", "",
            ],
        ],
        Poc2Error,
    )  # fmt: skip

    rows = read_figure(tmp_path, "income_tax")

    assert rows == (
        FigureRow("Alpha", _NUMBER, QUARTER, None, date(2025, 3, 31), "joined", None, ""),
        FigureRow(
            "Alpha",
            _NUMBER,
            FISCAL_YEAR,
            date(2025, 1, 1),
            date(2025, 12, 31),
            "read",
            -20,
            "report-2025",
        ),
    )


def test_a_cell_that_is_not_what_its_column_holds_is_refused(tmp_path: Path) -> None:
    """An amount that is no number, a day that is no day, and a file that is not there."""
    write_csv(
        days_file(tmp_path, "cash"),
        DAYS_HEADER,
        [["Alpha", _NUMBER, "2025-12-31", "read", "five", "", "", ""]],
        Poc2Error,
    )
    write_csv(
        days_file(tmp_path, "total_equity"),
        DAYS_HEADER,
        [["Alpha", _NUMBER, "the end of 2025", "read", "5", "", "", ""]],
        Poc2Error,
    )

    with pytest.raises(Poc2Error, match="row 2: 'five' is not an amount"):
        read_figure(tmp_path, "cash")
    with pytest.raises(Poc2Error, match="row 2: 'the end of 2025' is not a day"):
        read_figure(tmp_path, "total_equity")
    with pytest.raises(Poc2Error, match="cannot read the run's figures"):
        read_figure(tmp_path, "total_debt")


def test_a_run_without_a_row_of_the_kind_a_caller_works_with_is_refused(tmp_path: Path) -> None:
    """A file of days where fiscal years are meant, and the other way round."""
    write_csv(
        days_file(tmp_path, "cash"),
        DAYS_HEADER,
        [["Alpha", _NUMBER, "2025-12-31", "read", "5", "", "", ""]],
        Poc2Error,
    )
    write_csv(
        days_file(tmp_path, "net_income"),
        PERIODS_HEADER,
        [
            ["Alpha", _NUMBER, QUARTER, "2025-10-01", "2025-12-31", "read", "", "2", "", "", ""],
            [
                "Alpha",
                _NUMBER,
                FISCAL_YEAR,
                "2025-01-01",
                "2025-12-31",
                "read",
                "",
                "9",
                "",
                "",
                "",
            ],
        ],
        Poc2Error,
    )

    # Every row of the file is given, those of other kinds too.
    assert [row.period for row in read_figure_with(tmp_path, "cash", DAY, "cash")] == [DAY]
    periods = read_figure_with(tmp_path, "net_income", FISCAL_YEAR, "net income")
    assert [row.period for row in periods] == [QUARTER, FISCAL_YEAR]

    with pytest.raises(Poc2Error, match=r"the run in .* has no fiscal year of cash"):
        read_figure_with(tmp_path, "cash", FISCAL_YEAR, "cash")
    with pytest.raises(Poc2Error, match=r"the run in .* has no day of net income"):
        read_figure_with(tmp_path, "net_income", DAY, "net income")
    with pytest.raises(Poc2Error, match="cannot read the run's figures"):
        read_figure_with(tmp_path, "revenue", FISCAL_YEAR, "revenue")


def test_an_amount_is_whole_units_and_an_empty_cell_is_none() -> None:
    """The files hold whole units of the report's currency."""
    assert whole_amount("971100000", "a row") == 971_100_000
    assert whole_amount(" -5 ", "a row") == -5
    assert whole_amount("", "a row") is None
    assert whole_amount("  ", "a row") is None
