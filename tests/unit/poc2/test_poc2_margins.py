"""Tests for ``pyvalue.poc2.margins``: a fiscal year's operating margin (ADR 0154).

The margin on made-up amounts and by properties, the two figures joined by
company and fiscal year, and the file. No test makes a request.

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
from pyvalue.poc2.margins import (
    MARGINS_FILE,
    MARGINS_HEADER,
    NoMargin,
    YearMargin,
    margin_of,
    margins_of_runs,
    write_margins,
    year_margins,
)
from pyvalue.poc2.output import DAYS_HEADER, PERIODS_HEADER, FigureRow, days_file

_ALPHA: str = "0000001001"
_BETA: str = "0000002002"

# Amounts as large as any company's, of either sign.
_AMOUNTS: st.SearchStrategy[int] = st.integers(min_value=-(10**13), max_value=10**13)


def _a_year(profit: int | None, revenue: int | None) -> YearMargin:
    """The year 2025 of Alpha."""
    return YearMargin("Alpha", _ALPHA, date(2025, 1, 1), date(2025, 12, 31), profit, revenue)


@pytest.mark.parametrize(
    ("profit", "revenue", "margin"),
    [
        # The four years of the record's example.
        (10, 100, Fraction(1, 10)),
        (5, 100, Fraction(1, 20)),
        (4, 100, Fraction(1, 25)),
        (-20, 0, NoMargin.NO_REVENUE),
        # A loss on a revenue has a margin below zero.
        (-30, 100, Fraction(-3, 10)),
        # A revenue below zero: a loss over it would come out above zero.
        (-30, -10, NoMargin.NO_REVENUE),
        (5, -10, NoMargin.NO_REVENUE),
    ],
)
def test_the_margin_is_the_operating_profit_over_the_revenue(
    profit: int, revenue: int, margin: Fraction | NoMargin
) -> None:
    """Decisions 1 and 2 of ADR 0154 on their small example."""
    year = _a_year(profit, revenue)

    assert year.verdict == margin
    assert year.lacking == ()


def test_a_year_with_a_figure_missing_has_no_margin_and_names_the_figure() -> None:
    """Missing is said before a revenue of zero: what is not read cannot be judged."""
    assert _a_year(None, 100).verdict is NoMargin.MISSING
    assert _a_year(None, 100).lacking == ("operating profit",)
    assert _a_year(10, None).verdict is NoMargin.MISSING
    assert _a_year(10, None).lacking == ("revenue",)
    assert _a_year(None, 0).verdict is NoMargin.MISSING
    assert _a_year(None, None).lacking == ("operating profit", "revenue")


@given(profit=_AMOUNTS, revenue=_AMOUNTS, times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_the_margin(
    profit: int, revenue: int, times: int
) -> None:
    """Dollars or thousands of them: the same margin, or the same reason for none."""
    assert _a_year(profit * times, revenue * times).verdict == _a_year(profit, revenue).verdict


@given(profit=_AMOUNTS, revenue=_AMOUNTS)
def test_a_margin_is_exact_and_only_a_year_with_revenue_has_one(profit: int, revenue: int) -> None:
    """The margin times the revenue is the profit, to the last unit."""
    found = _a_year(profit, revenue).verdict

    assert isinstance(found, Fraction) == (revenue > 0)
    if isinstance(found, Fraction):
        assert found * revenue == profit
        # A profit has a margin above zero, and a loss one below.
        assert (found > 0) == (profit > 0)


def _period(
    number: str,
    last_day: str,
    amount: int | None,
    *,
    company: str = "Alpha",
    period: str = "fiscal_year",
    first_day: str | None = None,
) -> FigureRow:
    """One row of a figure of a period, a calendar fiscal year unless told."""
    last = date.fromisoformat(last_day)
    first = date(last.year, 1, 1) if first_day is None else date.fromisoformat(first_day)
    return FigureRow(company, number, period, first, last, "read", amount, "")


def test_the_two_figures_are_joined_by_company_and_fiscal_year() -> None:
    """Quarters and twelve months are no fiscal year, and each company keeps its own."""
    years = year_margins(
        [
            _period(_ALPHA, "2025-03-31", 5, period="quarter"),
            _period(_ALPHA, "2025-12-31", 20),
            _period(_ALPHA, "2025-12-31", 21, period="twelve_months"),
            _period(_BETA, "2025-12-31", 7, company="Beta"),
        ],
        [
            _period(_BETA, "2025-12-31", 70, company="Beta"),
            _period(_ALPHA, "2025-03-31", 50, period="quarter"),
            _period(_ALPHA, "2025-12-31", 200),
        ],
    )

    assert years == (
        YearMargin("Alpha", _ALPHA, date(2025, 1, 1), date(2025, 12, 31), 20, 200),
        YearMargin("Beta", _BETA, date(2025, 1, 1), date(2025, 12, 31), 7, 70),
    )
    assert [year.verdict for year in years] == [Fraction(1, 10), Fraction(1, 10)]


def test_the_years_are_those_of_operating_profit_and_a_revenue_without_one_is_left_empty() -> None:
    """It is said, not dropped; and a year only revenue has is no year."""
    years = year_margins(
        [_period(_ALPHA, "2024-12-31", 20), _period(_ALPHA, "2025-12-31", 20)],
        [_period(_ALPHA, "2025-12-31", None), _period(_ALPHA, "2023-12-31", 200)],
    )

    assert [(year.last_day.year, year.operating_profit, year.revenue) for year in years] == [
        (2024, 20, None),
        (2025, 20, None),
    ]
    assert [year.lacking for year in years] == [("revenue",), ("revenue",)]


def test_a_revenue_of_other_days_is_not_the_years() -> None:
    """Decision 6 of ADR 0154: a stub and a full year can end on the same day."""
    profit = [_period(_ALPHA, "2025-12-31", 20)]

    stub = year_margins(profit, [_period(_ALPHA, "2025-12-31", 200, first_day="2025-07-01")])
    same = year_margins(profit, [_period(_ALPHA, "2025-12-31", 200, first_day="2025-01-01")])

    assert (stub[0].revenue, stub[0].verdict) == (None, NoMargin.MISSING)
    assert (same[0].revenue, same[0].verdict) == (200, Fraction(1, 10))


def test_the_companies_stay_in_the_order_of_the_file_and_the_years_oldest_first() -> None:
    """The order of operating profit's file, whatever the order of its years."""
    years = year_margins(
        [
            _period(_BETA, "2025-12-31", 1, company="Beta"),
            _period(_ALPHA, "2025-12-31", 1),
            _period(_BETA, "2024-12-31", 1, company="Beta"),
            _period(_ALPHA, "2023-12-31", 1),
        ],
        [],
    )

    assert [(year.company, year.last_day.year) for year in years] == [
        ("Beta", 2024),
        ("Beta", 2025),
        ("Alpha", 2023),
        ("Alpha", 2025),
    ]


def test_a_year_a_figure_has_twice_is_refused() -> None:
    """Which of two amounts is the one cannot be told."""
    year = [_period(_ALPHA, "2025-12-31", 20)]

    with pytest.raises(Poc2Error, match="operating profit of Alpha has the fiscal year to 2025"):
        year_margins(year * 2, year)
    with pytest.raises(Poc2Error, match="revenue of Alpha has the fiscal year to 2025"):
        year_margins(year, year * 2)


def _a_period_row(last_day: str, amount: str) -> list[str]:
    """One fiscal year of Alpha in a run's file of a figure of a period."""
    first_day = f"{last_day[:4]}-01-01"
    head = ["Alpha", _ALPHA, "fiscal_year", first_day, last_day]
    return [*head, "read", "printed", amount, "", "", ""]


def _two_runs(tmp_path: Path, keep: Callable[..., None]) -> tuple[Path, Path]:
    """Four years of Alpha's profit in one run, and of its revenue in another."""
    operating, revenue = tmp_path / "op", tmp_path / "rev"
    profits = [
        ("2022-12-31", "10"),
        ("2023-12-31", "-30"),
        ("2024-12-31", "-20"),
        ("2025-12-31", ""),
    ]
    sold = [
        ("2022-12-31", "100"),
        ("2023-12-31", "100"),
        ("2024-12-31", "0"),
        ("2025-12-31", "100"),
    ]
    for run, figure, years in (
        (operating, "operating_income", profits),
        (revenue, "revenue", sold),
    ):
        write_csv(
            days_file(run, figure),
            PERIODS_HEADER,
            [_a_period_row(last_day, amount) for last_day, amount in years],
            Poc2Error,
        )
        keep(run)
    return operating, revenue


def test_the_margins_are_worked_out_from_the_files_of_the_runs(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A margin, a margin below zero, a year without revenue and a year with a figure missing."""
    years = margins_of_runs(*_two_runs(tmp_path, keep_answers))
    path = write_margins(tmp_path / "worked" / "first", years)

    assert path == tmp_path / "worked" / "first" / MARGINS_FILE
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(MARGINS_HEADER),
        f"Alpha,{_ALPHA},2022-01-01,2022-12-31,10,100,10.00,",
        f"Alpha,{_ALPHA},2023-01-01,2023-12-31,-30,100,-30.00,",
        f"Alpha,{_ALPHA},2024-01-01,2024-12-31,-20,0,,no_revenue",
        f"Alpha,{_ALPHA},2025-01-01,2025-12-31,,100,,missing: operating profit",
    ]


def test_the_same_runs_give_the_same_bytes(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A fixed input gives a byte-identical file."""
    operating, revenue = _two_runs(tmp_path, keep_answers)

    first = write_margins(tmp_path / "first", margins_of_runs(operating, revenue))
    again = write_margins(tmp_path / "again", margins_of_runs(operating, revenue))

    assert first.read_bytes() == again.read_bytes()


def test_a_run_without_the_figure_or_with_a_file_of_days_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A run that did not ask for the figure, and a file of a balance under its name."""
    operating, revenue = _two_runs(tmp_path, keep_answers)

    # The run of revenue holds no operating profit, and the other way round.
    with pytest.raises(Poc2Error):
        margins_of_runs(revenue, revenue)
    with pytest.raises(Poc2Error):
        margins_of_runs(operating, operating)

    # A file of days has no fiscal year.
    of_days = tmp_path / "days"
    write_csv(
        days_file(of_days, "revenue"),
        DAYS_HEADER,
        [["Alpha", _ALPHA, "2025-12-31", "read", "100", "", "", ""]],
        Poc2Error,
    )
    with pytest.raises(Poc2Error, match="has no fiscal year of revenue"):
        margins_of_runs(operating, of_days)


@pytest.mark.parametrize(
    ("kept", "revenue", "margin"),
    [
        (40, 100, Fraction(2, 5)),
        (-30, 100, Fraction(-3, 10)),
        (0, 100, Fraction(0)),
        # Nothing is divided by a revenue of zero, and below zero a loss
        # would come out as a margin above zero.
        (40, 0, NoMargin.NO_REVENUE),
        (-40, -100, NoMargin.NO_REVENUE),
        # Where both hold, what is missing is said.
        (None, 0, NoMargin.MISSING),
        (40, None, NoMargin.MISSING),
    ],
)
def test_one_rule_divides_every_margin_the_gates_read(
    kept: int | None, revenue: int | None, margin: Fraction | NoMargin
) -> None:
    """ADR 0167: the operating margin of gate 5 and the gross margin of gates 3 and 4."""
    assert margin_of(kept, revenue) == margin
