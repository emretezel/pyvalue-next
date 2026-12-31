"""Tests for ``pyvalue.poc2.output.read_figure``: a figure of a run read back from its file.

And for ``read_figure_with``, which what code works out of saved runs reads
a figure by: a run without a row of the kind it works with is refused. For
``periods_of`` and ``days_of``, which give such code a figure's periods of
one kind or the days of a balance, and for ``two_decimals``, which writes
what it works out.

What a run writes is tested with the runs and the figures; this is the way
back, which the score and the tax rate read (ADR 0149).

Author: Emre Tezel
"""

from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.csv_file import write_csv
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import (
    DAY,
    DAYS_HEADER,
    FISCAL_YEAR,
    PERIODS_HEADER,
    QUARTER,
    TWELVE_MONTHS,
    FigureRow,
    days_file,
    days_of,
    periods_of,
    read_figure,
    read_figure_with,
    two_decimals,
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


def _row(kind: str, last_day: str, amount: int | None, *, number: str = _NUMBER) -> FigureRow:
    """One period of a figure, read back."""
    return FigureRow("Alpha", number, kind, None, date.fromisoformat(last_day), "read", amount, "")


def test_the_periods_of_one_kind_are_given_by_company_and_last_day() -> None:
    """The fiscal years, or the twelve months: the other rows are passed over (ADR 0158)."""
    rows = [
        _row(QUARTER, "2025-12-31", 2),
        _row(FISCAL_YEAR, "2025-12-31", 9),
        _row(FISCAL_YEAR, "2024-12-31", 8),
        _row(TWELVE_MONTHS, "2026-03-31", 10),
        _row(FISCAL_YEAR, "2025-12-31", 7, number="0000002002"),
    ]

    years = periods_of(rows, FISCAL_YEAR, "net income")
    newest = periods_of(rows, TWELVE_MONTHS, "net income")

    # In the order of the file.
    assert [(number, day.isoformat(), row.amount) for (number, day), row in years.items()] == [
        (_NUMBER, "2025-12-31", 9),
        (_NUMBER, "2024-12-31", 8),
        ("0000002002", "2025-12-31", 7),
    ]
    assert [row.amount for row in newest.values()] == [10]


def test_a_period_a_figure_has_twice_is_refused_in_the_words_of_its_kind() -> None:
    """Which of two amounts is the period's cannot be told."""
    year, twelve = _row(FISCAL_YEAR, "2025-12-31", 9), _row(TWELVE_MONTHS, "2026-03-31", 10)

    with pytest.raises(
        Poc2Error, match="the cash of Alpha has the fiscal year to 2025-12-31 twice"
    ):
        periods_of([year, year], FISCAL_YEAR, "cash")
    with pytest.raises(Poc2Error, match="of Alpha has the twelve months to 2026-03-31 twice"):
        periods_of([twelve, year, twelve], TWELVE_MONTHS, "cash")
    # Twice among the rows of another kind is not asked about.
    assert list(periods_of([twelve, year, twelve], FISCAL_YEAR, "cash").values()) == [year]


def test_the_days_of_a_balance_are_given_by_company_and_day() -> None:
    """The amount of each day, a day without one too; a period is passed over (ADR 0160)."""
    rows = [
        _row(DAY, "2025-12-31", 9),
        _row(FISCAL_YEAR, "2025-12-31", 99),
        _row(DAY, "2026-03-31", None),
        _row(DAY, "2025-12-31", 7, number="0000002002"),
    ]

    days = days_of(rows, "cash")

    # In the order of the file.
    assert [(number, day.isoformat(), amount) for (number, day), amount in days.items()] == [
        (_NUMBER, "2025-12-31", 9),
        (_NUMBER, "2026-03-31", None),
        ("0000002002", "2025-12-31", 7),
    ]


def test_a_day_a_balance_has_twice_is_refused() -> None:
    """Which of two amounts is the day's cannot be told."""
    day = _row(DAY, "2025-12-31", 9)

    with pytest.raises(Poc2Error, match="the cash of Alpha has 2025-12-31 twice"):
        days_of([day, _row(DAY, "2026-03-31", 1), day], "cash")
    # Twice among the rows of a period is not asked about.
    year = _row(FISCAL_YEAR, "2025-12-31", 9)
    assert days_of([year, day, year], "cash") == {(_NUMBER, date(2025, 12, 31)): 9}


def test_a_fraction_is_written_with_two_decimals_and_its_sign_apart() -> None:
    """Rounded on the fraction, half to even: no binary fraction comes in."""
    assert two_decimals(Fraction(11, 10)) == "1.10"
    assert two_decimals(Fraction(9, 10)) == "0.90"
    assert two_decimals(Fraction(0)) == "0.00"
    assert two_decimals(Fraction(1, 3)) == "0.33"
    assert two_decimals(Fraction(2, 3)) == "0.67"
    assert two_decimals(Fraction(254, 10)) == "25.40"
    # Half to even: 0.125 goes down, 0.135 up.
    assert two_decimals(Fraction(1, 8)) == "0.12"
    assert two_decimals(Fraction(27, 200)) == "0.14"
    # Below zero the sign is written apart: not the `-2.80` of whole division.
    assert two_decimals(Fraction(-6, 5)) == "-1.20"
    assert two_decimals(Fraction(-1, 1000)) == "0.00"


@given(
    hundredths=st.integers(min_value=-(10**9), max_value=10**9),
)
def test_a_value_of_whole_hundredths_is_written_as_it_is(hundredths: int) -> None:
    """What is written reads back as the same fraction."""
    written = two_decimals(Fraction(hundredths, 100))

    assert Fraction(written) == Fraction(hundredths, 100)
    assert len(written.split(".")[1]) == 2
