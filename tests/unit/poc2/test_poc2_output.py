"""Tests for ``pyvalue.poc2.output.read_figure``: a figure of a run read back from its file.

And for ``read_figure_with``, which what code works out of saved runs reads
a figure by: a run without a row of the kind it works with is refused. For
``periods_of`` and ``days_of``, which give such code a figure's periods of
one kind or the days of a balance, and for ``two_decimals``, which writes
what it works out.

What a run writes is tested with the runs and the figures; this is the way
back, which the score and the tax rate read (ADR 0149).

What code works out reads kept answers only (ADR 0162): the rows of an
answer that was refused, or never came, are handed out with no amount, the
score still reads them, and ``unread_of`` and ``write_unread`` say which
figures were left unread.

Author: Emre Tezel
"""

from collections.abc import Callable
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
    OUTCOMES_FILE,
    OUTCOMES_HEADER,
    PERIODS_HEADER,
    QUARTER,
    TWELVE_MONTHS,
    UNREAD,
    UNREAD_FILE,
    UNREAD_HEADER,
    FigureRow,
    Unread,
    days_file,
    days_of,
    periods_of,
    read_figure,
    read_figure_with,
    two_decimals,
    unread_of,
    whole_amount,
    write_unread,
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


def test_a_run_without_a_row_of_the_kind_a_caller_works_with_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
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
    keep_answers(tmp_path)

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


_BETA: str = "0000002002"
_GAMMA: str = "0000003003"
_INTEREST: str = "interest_expense"


def _a_year_of(company: str, number: str, amount: str) -> list[str]:
    """One fiscal year of a company in a run's file of a figure of a period."""
    head = [company, number, FISCAL_YEAR, "2025-01-01", "2025-12-31"]
    return [*head, "read", "printed", amount, "", "", ""]


def _three_answers(run: Path, keep: Callable[..., None]) -> None:
    """A run of interest expense: Alpha's answer kept, Beta's refused, Gamma's zero and kept."""
    write_csv(
        days_file(run, _INTEREST),
        PERIODS_HEADER,
        [
            _a_year_of("Alpha", _NUMBER, "10"),
            _a_year_of("Beta", _BETA, "12"),
            _a_year_of("Gamma", _GAMMA, "0"),
        ],
        Poc2Error,
    )
    keep(run, {(_INTEREST, _BETA): "refused"})


def test_what_code_works_out_reads_no_amount_of_an_answer_that_was_not_kept(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """The record's example: a refused answer's row stays, without its amount (ADR 0162)."""
    run = tmp_path / "ie"
    _three_answers(run, keep_answers)

    rows = read_figure_with(run, _INTEREST, FISCAL_YEAR, "interest expense")

    # No row is dropped: the company stays in what is worked out.
    assert [(row.company, row.state, row.amount) for row in rows] == [
        ("Alpha", "read", 10),
        ("Beta", UNREAD, None),
        ("Gamma", "read", 0),
    ]
    # The score reads the refused answer as the run wrote it.
    assert [row.amount for row in read_figure(run, _INTEREST)] == [10, 12, 0]


@pytest.mark.parametrize("ending", ["refused", "cannot_tell", "not_settled"])
def test_only_a_kept_answer_is_read(
    tmp_path: Path, keep_answers: Callable[..., None], ending: str
) -> None:
    """However a conversation ended, if not in a kept answer its figure is left unread."""
    write_csv(
        days_file(tmp_path, "cash"),
        DAYS_HEADER,
        [["Alpha", _NUMBER, "2025-12-31", "read", "5", "", "", ""]],
        Poc2Error,
    )
    keep_answers(tmp_path, {("cash", _NUMBER): ending})

    (row,) = read_figure_with(tmp_path, "cash", DAY, "cash")

    assert (row.state, row.amount) == (UNREAD, None)
    assert unread_of(tmp_path, "cash", "cash") == (
        Unread("Alpha", _NUMBER, "cash", tmp_path.name, ending),
    )


def test_the_figures_left_unread_are_told_and_written(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """One row for each answer that was not kept, and a file with its header alone for none."""
    run = tmp_path / "ie"
    _three_answers(run, keep_answers)

    unread = unread_of(run, _INTEREST, "interest expense")
    path = write_unread(tmp_path / "worked" / "first", unread)

    assert unread == (Unread("Beta", _BETA, _INTEREST, "ie", "refused"),)
    assert path == tmp_path / "worked" / "first" / UNREAD_FILE
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(UNREAD_HEADER),
        f"Beta,{_BETA},interest_expense,ie,refused",
    ]
    again = write_unread(tmp_path / "again", unread)
    assert again.read_bytes() == path.read_bytes()

    none = write_unread(tmp_path / "none", ())
    assert none.read_text(encoding="utf-8").splitlines() == [",".join(UNREAD_HEADER)]


def test_a_conversation_that_gave_no_answer_is_left_unread_too(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """It wrote no row into the figure's file, and is still said."""
    _three_answers(tmp_path, keep_answers)
    path = tmp_path / OUTCOMES_FILE
    # Delta was asked and could not tell: a conversation, and no row of the figure.
    spent = ",,,0,0,0,0,0,0.0000,no"
    path.write_text(
        path.read_text(encoding="utf-8") + f"Delta,0000004004,{_INTEREST},cannot_tell{spent}\n",
        encoding="utf-8",
    )

    unread = unread_of(tmp_path, _INTEREST, "interest expense")

    assert [(each.company, each.verdict) for each in unread] == [
        ("Beta", "refused"),
        ("Delta", "cannot_tell"),
    ]


def test_a_run_that_does_not_say_how_a_conversation_ended_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """No file of conversations, or no row for a company of the figure's file."""
    run = tmp_path / "ie"
    _three_answers(run, keep_answers)
    outcomes = run / OUTCOMES_FILE

    # The conversations of another figure say nothing of this one.
    kept = [["Alpha", _NUMBER, "cash", "kept", "", "", "0", "0", "0", "0", "0", "0.0000", "no"]]
    write_csv(outcomes, OUTCOMES_HEADER, kept, Poc2Error)
    with pytest.raises(Poc2Error, match="how the conversation on interest expense with Alpha"):
        read_figure_with(run, _INTEREST, FISCAL_YEAR, "interest expense")
    with pytest.raises(Poc2Error, match="how the conversation on interest expense with Alpha"):
        unread_of(run, _INTEREST, "interest expense")

    outcomes.unlink()
    with pytest.raises(Poc2Error, match="cannot read how the run's conversations ended"):
        read_figure_with(run, _INTEREST, FISCAL_YEAR, "interest expense")
