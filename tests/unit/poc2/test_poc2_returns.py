"""Tests for ``pyvalue.poc2.returns``: a fiscal year's return on capital (ADR 0150).

The rate a gate reads and the return on made-up amounts and by properties,
the six figures joined by company and fiscal year, and the file. No test
makes a request.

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
from pyvalue.poc2.output import DAYS_HEADER, PERIODS_HEADER, FigureRow, days_file
from pyvalue.poc2.returns import (
    RETURNS_FILE,
    RETURNS_HEADER,
    Capital,
    NoReturn,
    SixRuns,
    YearReturn,
    rate_read,
    returns_of_runs,
    write_returns,
    year_returns,
)
from pyvalue.poc2.tax_rate import MOST, NoRate, tax_rate

_ALPHA: str = "0000001001"
_BETA: str = "0000002002"

# Amounts as large as any company's, of either sign.
_AMOUNTS: st.SearchStrategy[int] = st.integers(min_value=-(10**13), max_value=10**13)


def _a_year(
    profit: int | None,
    pretax: int | None,
    tax: int | None,
    *,
    opening: int | None = 100,
    closing: int | None = 100,
) -> YearReturn:
    """The year 2025 of Alpha, its capital held as debt alone."""
    return YearReturn(
        "Alpha",
        _ALPHA,
        date(2025, 1, 1),
        date(2025, 12, 31),
        profit,
        pretax,
        tax,
        Capital(date(2024, 12, 31), opening, 0, 0),
        Capital(date(2025, 12, 31), closing, 0, 0),
    )


@pytest.mark.parametrize(
    ("own", "read"),
    [
        (Fraction(1, 4), Fraction(1, 4)),
        (Fraction(0), Fraction(0)),
        (NoRate.LOSS, Fraction(0)),
        (NoRate.BENEFIT, Fraction(0)),
        (NoRate.ABOVE, Fraction(1, 2)),
        (NoRate.MISSING, None),
    ],
)
def test_a_year_without_a_rate_is_read_at_none_or_at_a_half(
    own: Fraction | NoRate, read: Fraction | None
) -> None:
    """Decision 1 of ADR 0150, the author's rule of 2026-12-29."""
    assert rate_read(own) == read


@pytest.mark.parametrize(
    ("profit", "pretax", "tax", "rate", "expected"),
    [
        # The five years of the record's example: capital 100 at both ends.
        (20, 100, 25, Fraction(1, 4), Fraction(15, 100)),
        (20, 100, -10, Fraction(0), Fraction(20, 100)),
        (10, -100, 10, Fraction(0), Fraction(10, 100)),
        (20, 100, 60, Fraction(1, 2), Fraction(10, 100)),
        (10, 100, 60, Fraction(1, 2), Fraction(5, 100)),
    ],
)
def test_the_return_is_the_after_tax_profit_over_the_capital(
    profit: int, pretax: int, tax: int, rate: Fraction, expected: Fraction
) -> None:
    """Decision 1 on its small example: the rate read, then the return."""
    year = _a_year(profit, pretax, tax)

    assert year.rate == rate
    assert year.verdict == expected


def test_invested_capital_is_debt_plus_equity_less_cash_also_with_negative_equity() -> None:
    """Read as it is: a company that bought back more than it earned has less capital."""
    assert Capital(date(2025, 12, 31), 60, 70, 30).invested == 100
    assert Capital(date(2025, 12, 31), 500, -200, 100).invested == 200
    assert Capital(date(2025, 12, 31), 20, -10, 30).invested == -20
    assert Capital(date(2025, 12, 31), 0, 0, 0).invested == 0


def test_a_capital_with_a_part_missing_has_no_amount_and_names_the_part() -> None:
    """An absent figure is not zero."""
    capital = Capital(date(2025, 12, 31), None, 70, None)

    assert capital.invested is None
    assert capital.lacking == ("total debt on 2025-12-31", "cash on 2025-12-31")
    assert Capital(date(2025, 12, 31), 60, 70, 30).lacking == ()


def test_the_capital_is_the_average_of_the_years_two_ends() -> None:
    """A year that doubled its capital is held against the middle of the two."""
    year = _a_year(30, 100, 0, opening=100, closing=300)

    assert year.average_capital == 200
    assert year.verdict == Fraction(15, 100)
    # An odd sum is halved exactly: no whole division.
    assert _a_year(30, 100, 0, opening=100, closing=101).average_capital == Fraction(201, 2)


def test_a_year_on_no_capital_has_no_return() -> None:
    """Zero is no capital too: nothing is divided by it."""
    assert _a_year(50, 100, 25, opening=-20, closing=-20).verdict is NoReturn.NO_CAPITAL
    assert _a_year(50, 100, 25, opening=-100, closing=100).verdict is NoReturn.NO_CAPITAL
    # One unit above zero is capital.
    assert _a_year(50, 100, 0, opening=-100, closing=101).verdict == 100


def test_a_year_with_a_figure_missing_has_no_return_and_names_the_figure() -> None:
    """Missing is said before no capital: the capital may yet be read."""
    year = _a_year(None, 100, None, opening=-20, closing=None)

    assert year.verdict is NoReturn.MISSING
    assert year.after_tax is None
    assert year.lacking_profit == ("operating profit", "income tax")
    assert year.lacking == ("operating profit", "income tax", "total debt on 2025-12-31")
    # A rate that is missing leaves the profit without an amount after tax.
    assert _a_year(50, None, 10).verdict is NoReturn.MISSING
    assert _a_year(50, None, 10).lacking == ("pretax income",)


def test_a_year_whose_first_day_is_not_known_has_no_opening_capital() -> None:
    """The day the year opens on cannot be told, so neither can the average."""
    year = YearReturn(
        "Alpha", _ALPHA, None, date(2025, 12, 31), 20, 100, 25,
        None, Capital(date(2025, 12, 31), 100, 0, 0),
    )  # fmt: skip

    assert year.verdict is NoReturn.MISSING
    assert year.lacking == ("the year's first day",)


@given(income_tax=_AMOUNTS, pretax_income=_AMOUNTS)
def test_the_rate_read_is_from_zero_to_a_half_or_missing(
    income_tax: int, pretax_income: int
) -> None:
    """Every year with both figures gets a rate, and none is outside the range."""
    read = rate_read(tax_rate(income_tax, pretax_income))

    assert read is not None
    assert 0 <= read <= MOST


@given(
    profit=_AMOUNTS,
    pretax=_AMOUNTS,
    tax=_AMOUNTS,
    opening=_AMOUNTS,
    closing=_AMOUNTS,
    times=st.integers(min_value=1, max_value=1_000_000),
)
def test_the_unit_the_amounts_are_in_does_not_change_the_return(
    profit: int, pretax: int, tax: int, opening: int, closing: int, times: int
) -> None:
    """Dollars or thousands of them: the return and the reason are the same."""
    year = _a_year(profit, pretax, tax, opening=opening, closing=closing)
    scaled = _a_year(
        profit * times,
        pretax * times,
        tax * times,
        opening=opening * times,
        closing=closing * times,
    )

    assert scaled.verdict == year.verdict


@given(profit=_AMOUNTS, pretax=_AMOUNTS, tax=_AMOUNTS, opening=_AMOUNTS, closing=_AMOUNTS)
def test_a_return_is_exact_and_its_profit_lies_between_half_and_the_whole(
    profit: int, pretax: int, tax: int, opening: int, closing: int
) -> None:
    """The return times the capital gives the profit back, and no tax is above a half."""
    year = _a_year(profit, pretax, tax, opening=opening, closing=closing)
    after_tax, found = year.after_tax, year.verdict

    assert after_tax is not None
    low, high = sorted((Fraction(profit, 2), Fraction(profit)))
    assert low <= after_tax <= high
    assert isinstance(found, Fraction) == (opening + closing > 0)
    if isinstance(found, Fraction):
        assert found * Fraction(opening + closing, 2) == after_tax


def _period(
    number: str,
    last_day: str,
    amount: int | None,
    *,
    company: str = "Alpha",
    period: str = "fiscal_year",
) -> FigureRow:
    """One row of a figure of a period, a calendar fiscal year unless told."""
    last = date.fromisoformat(last_day)
    return FigureRow(company, number, period, date(last.year, 1, 1), last, "read", amount, "")


def _day(number: str, day: str, amount: int | None, *, company: str = "Alpha") -> FigureRow:
    """One row of a balance on a day."""
    return FigureRow(company, number, "day", None, date.fromisoformat(day), "read", amount, "")


def test_the_six_figures_are_joined_by_company_and_fiscal_year() -> None:
    """A year opens on the day before its first, and closes on its last."""
    years = year_returns(
        [
            _period(_ALPHA, "2025-03-31", 5, period="quarter"),
            _period(_ALPHA, "2025-12-31", 20),
            _period(_ALPHA, "2025-12-31", 20, period="twelve_months"),
        ],
        [_period(_ALPHA, "2025-12-31", 100)],
        [_period(_ALPHA, "2025-12-31", 25)],
        [_day(_ALPHA, "2024-12-31", 60), _day(_ALPHA, "2025-12-31", 160)],
        [_day(_ALPHA, "2024-12-31", 30), _day(_ALPHA, "2025-12-31", 30)],
        [_day(_ALPHA, "2024-12-31", 70), _day(_ALPHA, "2025-12-31", 70)],
    )

    assert len(years) == 1
    year = years[0]
    assert (year.company, year.number) == ("Alpha", _ALPHA)
    assert (year.first_day, year.last_day) == (date(2025, 1, 1), date(2025, 12, 31))
    assert (year.operating_profit, year.pretax_income, year.income_tax) == (20, 100, 25)
    assert year.opening == Capital(date(2024, 12, 31), 60, 70, 30)
    assert year.closing == Capital(date(2025, 12, 31), 160, 70, 30)
    # 15 after tax over the average of 100 and 200.
    assert year.verdict == Fraction(1, 10)


def test_the_years_are_those_of_operating_profit_and_a_figure_without_one_is_left_empty() -> None:
    """It is said, not dropped; and a year only another figure has is no year."""
    years = year_returns(
        [_period(_ALPHA, "2024-12-31", 20), _period(_ALPHA, "2025-12-31", 20)],
        [_period(_ALPHA, "2025-12-31", 100), _period(_ALPHA, "2023-12-31", 100)],
        [_period(_ALPHA, "2025-12-31", None)],
        [_day(_ALPHA, "2025-12-31", 60)],
        [_day(_ALPHA, "2025-12-31", 30)],
        [_day(_ALPHA, "2024-12-31", 70)],
    )

    assert [year.last_day.year for year in years] == [2024, 2025]
    older, newer = years
    assert (older.pretax_income, older.income_tax) == (None, None)
    assert older.lacking == (
        "pretax income", "income tax",
        "total debt on 2023-12-31", "equity on 2023-12-31", "cash on 2023-12-31",
        "total debt on 2024-12-31", "cash on 2024-12-31",
    )  # fmt: skip
    assert (newer.pretax_income, newer.income_tax) == (100, None)
    assert newer.closing == Capital(date(2025, 12, 31), 60, None, 30)


def test_the_companies_stay_in_the_order_of_the_file_and_the_years_oldest_first() -> None:
    """The order of operating profit's file, whatever the order of its years."""
    years = year_returns(
        [
            _period(_BETA, "2025-12-31", 1, company="Beta"),
            _period(_ALPHA, "2025-12-31", 1),
            _period(_BETA, "2024-12-31", 1, company="Beta"),
            _period(_ALPHA, "2023-12-31", 1),
        ],
        [], [], [], [], [],
    )  # fmt: skip

    assert [(year.company, year.last_day.year) for year in years] == [
        ("Beta", 2024),
        ("Beta", 2025),
        ("Alpha", 2023),
        ("Alpha", 2025),
    ]


def test_a_year_or_a_day_a_figure_has_twice_is_refused() -> None:
    """Which of two amounts is the one cannot be told."""
    year = [_period(_ALPHA, "2025-12-31", 20)]
    twice = [_day(_ALPHA, "2025-12-31", 60), _day(_ALPHA, "2025-12-31", 61)]

    with pytest.raises(Poc2Error, match="operating profit of Alpha has the fiscal year to 2025"):
        year_returns(year * 2, [], [], [], [], [])
    with pytest.raises(Poc2Error, match="total debt of Alpha has 2025-12-31 twice"):
        year_returns(year, [], [], twice, [], [])
    with pytest.raises(Poc2Error, match="cash of Alpha has 2025-12-31 twice"):
        year_returns(year, [], [], [], twice, [])
    with pytest.raises(Poc2Error, match="equity of Alpha has 2025-12-31 twice"):
        year_returns(year, [], [], [], [], twice)


def _a_period_row(last_day: str, amount: str) -> list[str]:
    """One fiscal year of Alpha in a run's file of a figure of a period."""
    first_day = f"{last_day[:4]}-01-01"
    return [
        "Alpha",
        _ALPHA,
        "fiscal_year",
        first_day,
        last_day,
        "read",
        "printed",
        amount,
        "",
        "",
        "",
    ]


def _a_day_row(day: str, amount: str) -> list[str]:
    """One day of Alpha in a run's file of a balance."""
    return ["Alpha", _ALPHA, day, "read" if amount else "not_stated", amount, "", "", ""]


def _six_runs(tmp_path: Path, keep: Callable[..., None]) -> SixRuns:
    """Three years of Alpha: the profits in one run, the balances in another."""
    flows, balances = tmp_path / "flows", tmp_path / "balances"
    for figure, amounts in (
        ("operating_income", ("20", "50", "-5")),
        ("pretax_income", ("100", "100", "-100")),
        ("income_tax", ("25", "-10", "10")),
    ):
        write_csv(
            days_file(flows, figure),
            PERIODS_HEADER,
            [
                _a_period_row(last_day, amount)
                for last_day, amount in zip(
                    ("2023-12-31", "2024-12-31", "2025-12-31"), amounts, strict=True
                )
            ],
            Poc2Error,
        )
    days = ("2022-12-31", "2023-12-31", "2024-12-31", "2025-12-31")
    for balance, on_days in (
        ("total_debt", ("60", "160", "20", "")),
        ("cash", ("30", "30", "250", "30")),
        ("total_equity", ("70", "70", "-10", "70")),
    ):
        write_csv(
            days_file(balances, balance),
            DAYS_HEADER,
            [_a_day_row(day, amount) for day, amount in zip(days, on_days, strict=True)],
            Poc2Error,
        )
    keep(flows)
    keep(balances)
    return SixRuns(flows, flows, flows, balances, balances, balances)


def test_the_returns_are_worked_out_from_the_files_of_the_runs(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A return, a year on no capital and a year with a balance missing, one row each."""
    years = returns_of_runs(_six_runs(tmp_path, keep_answers))
    path = write_returns(tmp_path / "worked" / "first", years)

    assert path == tmp_path / "worked" / "first" / RETURNS_FILE
    head = f"Alpha,{_ALPHA}"
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(RETURNS_HEADER),
        f"{head},2023-01-01,2023-12-31,20,25.00,,25.00,15,2022-12-31,60,70,30,100,160,70,30,200,"
        "10.00,",
        f"{head},2024-01-01,2024-12-31,50,,benefit,0.00,50,2023-12-31,160,70,30,200,20,-10,250,"
        "-240,,no_capital",
        f"{head},2025-01-01,2025-12-31,-5,,loss,0.00,-5,2024-12-31,20,-10,250,-240,,70,30,,,"
        "missing: total debt on 2025-12-31",
    ]


def test_the_same_runs_give_the_same_bytes(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A fixed input gives a bit-identical file, run after run."""
    runs = _six_runs(tmp_path, keep_answers)

    first = write_returns(tmp_path / "one", returns_of_runs(runs))
    second = write_returns(tmp_path / "two", returns_of_runs(runs))

    assert first.read_bytes() == second.read_bytes()


def test_a_run_without_the_figure_or_with_a_file_of_the_other_form_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A run that is not there, one without the figure, and a file of the wrong form."""
    runs = _six_runs(tmp_path, keep_answers)
    flows, balances = runs.operating, runs.debt

    with pytest.raises(Poc2Error, match="cannot read the run's figures"):
        returns_of_runs(SixRuns(tmp_path / "nowhere", flows, flows, balances, balances, balances))
    # The run of the balances holds no income tax.
    with pytest.raises(Poc2Error, match="cannot read the run's figures"):
        returns_of_runs(SixRuns(flows, flows, balances, balances, balances, balances))

    # A file of days under the name of a figure of a period, and the other way round.
    swapped = tmp_path / "swapped"
    write_csv(
        days_file(swapped, "operating_income"),
        DAYS_HEADER,
        [_a_day_row("2025-12-31", "20")],
        Poc2Error,
    )
    write_csv(
        days_file(swapped, "cash"),
        PERIODS_HEADER,
        [_a_period_row("2025-12-31", "30")],
        Poc2Error,
    )
    with pytest.raises(Poc2Error, match="has no fiscal year of operating profit"):
        returns_of_runs(SixRuns(swapped, flows, flows, balances, balances, balances))
    with pytest.raises(Poc2Error, match="has no day of cash"):
        returns_of_runs(SixRuns(flows, flows, flows, balances, swapped, balances))
