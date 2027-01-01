"""Tests for ``pyvalue.poc2.conversion``: a period's cash conversion (ADR 0158).

The conversion on made-up amounts and by properties, the two figures joined
by company, kind of period and last day, and the file. No test makes a
request.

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
from pyvalue.poc2.conversion import (
    CONVERSIONS_FILE,
    CONVERSIONS_HEADER,
    Conversion,
    NoConversion,
    conversions,
    conversions_of_runs,
    write_conversions,
)
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import (
    DAYS_HEADER,
    FISCAL_YEAR,
    PERIODS_HEADER,
    TWELVE_MONTHS,
    FigureRow,
    days_file,
)

_ALPHA: str = "0000001001"
_BETA: str = "0000002002"

# Amounts as large as any company's, of either sign.
_AMOUNTS: st.SearchStrategy[int] = st.integers(min_value=-(10**13), max_value=10**13)


def _a_year(cash: int | None, net_income: int | None) -> Conversion:
    """The year 2025 of Alpha."""
    return Conversion(
        "Alpha", _ALPHA, FISCAL_YEAR, date(2025, 1, 1), date(2025, 12, 31), cash, net_income
    )


@pytest.mark.parametrize(
    ("cash", "net_income", "conversion"),
    [
        # The three twelve months of the record's example.
        (110, 100, Fraction(11, 10)),
        (70, 100, Fraction(7, 10)),
        (80, -50, NoConversion.NO_PROFIT),
        # Cash that went out beside a profit: a conversion below zero.
        (-20, 100, Fraction(-1, 5)),
        # A loss with cash that went out would come out above zero.
        (-20, -50, NoConversion.NO_PROFIT),
        # Nothing is divided by a net income of zero.
        (80, 0, NoConversion.NO_PROFIT),
    ],
)
def test_the_conversion_is_the_operating_cash_flow_over_the_net_income(
    cash: int, net_income: int, conversion: Fraction | NoConversion
) -> None:
    """Decision 1 of ADR 0158 on its small example, and a period without a profit."""
    year = _a_year(cash, net_income)

    assert year.verdict == conversion
    assert year.lacking == ()


def test_a_period_with_an_amount_missing_has_no_conversion_and_names_the_figure() -> None:
    """Decision 7 of ADR 0158: a loss that is read is a loss whatever the cash."""
    assert _a_year(None, 100).verdict is NoConversion.MISSING
    assert _a_year(None, 100).lacking == ("operating cash flow",)
    assert _a_year(110, None).verdict is NoConversion.MISSING
    assert _a_year(110, None).lacking == ("net income",)
    assert _a_year(None, None).lacking == ("operating cash flow", "net income")
    # No profit is said before a missing cash flow.
    assert _a_year(None, -50).verdict is NoConversion.NO_PROFIT
    assert _a_year(None, 0).verdict is NoConversion.NO_PROFIT


@given(cash=_AMOUNTS, net_income=_AMOUNTS, times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_the_conversion(
    cash: int, net_income: int, times: int
) -> None:
    """Dollars or thousands of them: the same conversion, or the same reason for none."""
    assert _a_year(cash * times, net_income * times).verdict == _a_year(cash, net_income).verdict


@given(cash=_AMOUNTS, net_income=_AMOUNTS)
def test_a_conversion_is_exact_and_only_a_period_with_a_profit_has_one(
    cash: int, net_income: int
) -> None:
    """The conversion times the net income is the cash, to the last unit."""
    found = _a_year(cash, net_income).verdict

    assert isinstance(found, Fraction) == (net_income > 0)
    if isinstance(found, Fraction):
        assert found * net_income == cash
        # Cash that came in has a conversion above zero, and cash that went
        # out one below.
        assert (found > 0) == (cash > 0)


def _period(
    number: str,
    last_day: str,
    amount: int | None,
    *,
    company: str = "Alpha",
    period: str = FISCAL_YEAR,
    first_day: str | None = None,
) -> FigureRow:
    """One row of a figure of a period, a calendar fiscal year unless told."""
    last = date.fromisoformat(last_day)
    first = date(last.year, 1, 1) if first_day is None else date.fromisoformat(first_day)
    return FigureRow(company, number, period, first, last, "read", amount, "")


def _twelve(number: str, amount: int | None, *, company: str = "Alpha") -> FigureRow:
    """The twelve months to the end of September 2026."""
    return _period(
        number,
        "2026-09-30",
        amount,
        company=company,
        period=TWELVE_MONTHS,
        first_day="2025-10-01",
    )


def test_the_two_figures_are_joined_by_company_kind_of_period_and_last_day() -> None:
    """A quarter is no period of the gates, and each company keeps its own."""
    periods = conversions(
        [
            _period(_ALPHA, "2025-03-31", 5, period="quarter"),
            _period(_ALPHA, "2025-12-31", 20),
            _twelve(_ALPHA, 30),
            _period(_BETA, "2025-12-31", 7, company="Beta"),
        ],
        [
            _period(_BETA, "2025-12-31", 14, company="Beta"),
            _twelve(_ALPHA, 27),
            _period(_ALPHA, "2025-03-31", 50, period="quarter"),
            _period(_ALPHA, "2025-12-31", 22),
        ],
    )

    assert periods == (
        Conversion("Alpha", _ALPHA, FISCAL_YEAR, date(2025, 1, 1), date(2025, 12, 31), 22, 20),
        Conversion("Alpha", _ALPHA, TWELVE_MONTHS, date(2025, 10, 1), date(2026, 9, 30), 27, 30),
        Conversion("Beta", _BETA, FISCAL_YEAR, date(2025, 1, 1), date(2025, 12, 31), 14, 7),
    )
    assert [period.verdict for period in periods] == [
        Fraction(11, 10),
        Fraction(9, 10),
        Fraction(2),
    ]


def test_a_fiscal_year_and_twelve_months_that_end_on_one_day_are_two_periods() -> None:
    """A company whose newest quarter closes its fiscal year has both, of the same days."""
    periods = conversions(
        [
            _period(_ALPHA, "2025-12-31", 20),
            _period(_ALPHA, "2025-12-31", 20, period=TWELVE_MONTHS),
        ],
        [
            _period(_ALPHA, "2025-12-31", 30),
            _period(_ALPHA, "2025-12-31", 30, period=TWELVE_MONTHS),
        ],
    )

    assert [(period.period, period.verdict) for period in periods] == [
        (FISCAL_YEAR, Fraction(3, 2)),
        (TWELVE_MONTHS, Fraction(3, 2)),
    ]


def test_the_periods_are_those_of_net_income_and_a_cash_flow_without_one_is_left_empty() -> None:
    """Decision 8 of ADR 0158: it is said, not dropped; a period only the cash has is none."""
    periods = conversions(
        [_period(_ALPHA, "2024-12-31", 20), _period(_ALPHA, "2025-12-31", 20), _twelve(_ALPHA, 9)],
        [_period(_ALPHA, "2025-12-31", None), _period(_ALPHA, "2023-12-31", 200)],
    )

    assert [
        (period.period, period.last_day.year, period.net_income, period.operating_cash_flow)
        for period in periods
    ] == [
        (FISCAL_YEAR, 2024, 20, None),
        (FISCAL_YEAR, 2025, 20, None),
        (TWELVE_MONTHS, 2026, 9, None),
    ]
    assert {period.lacking for period in periods} == {("operating cash flow",)}


def test_a_cash_flow_of_other_days_is_not_the_periods() -> None:
    """A stub and a full year can end on the same day."""
    earned = [_period(_ALPHA, "2025-12-31", 20)]

    stub = conversions(earned, [_period(_ALPHA, "2025-12-31", 30, first_day="2025-07-01")])
    same = conversions(earned, [_period(_ALPHA, "2025-12-31", 30, first_day="2025-01-01")])

    assert (stub[0].operating_cash_flow, stub[0].verdict) == (None, NoConversion.MISSING)
    assert (same[0].operating_cash_flow, same[0].verdict) == (30, Fraction(3, 2))


def test_the_companies_stay_in_the_order_of_the_file_and_the_years_oldest_first() -> None:
    """The order of net income's file, whatever the order of its periods."""
    periods = conversions(
        [
            _twelve(_BETA, 1, company="Beta"),
            _period(_BETA, "2025-12-31", 1, company="Beta"),
            _period(_ALPHA, "2025-12-31", 1),
            _period(_BETA, "2024-12-31", 1, company="Beta"),
            _twelve(_ALPHA, 1),
            _period(_ALPHA, "2023-12-31", 1),
        ],
        [],
    )

    assert [(period.company, period.period, period.last_day.year) for period in periods] == [
        ("Beta", FISCAL_YEAR, 2024),
        ("Beta", FISCAL_YEAR, 2025),
        ("Beta", TWELVE_MONTHS, 2026),
        ("Alpha", FISCAL_YEAR, 2023),
        ("Alpha", FISCAL_YEAR, 2025),
        ("Alpha", TWELVE_MONTHS, 2026),
    ]


def test_a_period_a_figure_has_twice_is_refused() -> None:
    """Which of two amounts is the one cannot be told: a year, and the twelve months."""
    year, twelve = [_period(_ALPHA, "2025-12-31", 20)], [_twelve(_ALPHA, 20)]

    with pytest.raises(Poc2Error, match="net income of Alpha has the fiscal year to 2025"):
        conversions(year * 2, year)
    with pytest.raises(Poc2Error, match="operating cash flow of Alpha has the fiscal year to"):
        conversions(year, year * 2)
    with pytest.raises(Poc2Error, match="net income of Alpha has the twelve months to 2026-09-30"):
        conversions(twelve * 2, twelve)
    with pytest.raises(Poc2Error, match="operating cash flow of Alpha has the twelve months to"):
        conversions(twelve, twelve * 2)


def _a_period_row(kind: str, first_day: str, last_day: str, amount: str) -> list[str]:
    """One period of Alpha in a run's file of a figure of a period."""
    return ["Alpha", _ALPHA, kind, first_day, last_day, "read", "printed", amount, "", "", ""]


def _two_runs(tmp_path: Path, keep: Callable[..., None]) -> tuple[Path, Path]:
    """Four years and the twelve months of Alpha's net income in one run, its cash in another."""
    earned, cash = tmp_path / "ni", tmp_path / "ocf"
    net_income = [("2022", "100"), ("2023", "100"), ("2024", "-50"), ("2025", "100")]
    flows = [("2022", "110"), ("2023", "-20"), ("2024", "80"), ("2025", "")]
    for run, figure, years, twelve in (
        (earned, "net_income", net_income, "200"),
        (cash, "operating_cash_flow", flows, "180"),
    ):
        rows = [
            _a_period_row(FISCAL_YEAR, f"{year}-01-01", f"{year}-12-31", amount)
            for year, amount in years
        ]
        rows.append(_a_period_row(TWELVE_MONTHS, "2025-10-01", "2026-09-30", twelve))
        write_csv(days_file(run, figure), PERIODS_HEADER, rows, Poc2Error)
        keep(run)
    return earned, cash


def test_the_conversions_are_worked_out_from_the_files_of_the_runs(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A conversion, one below zero, a loss year, a year without its cash, the twelve months."""
    periods = conversions_of_runs(*_two_runs(tmp_path, keep_answers))
    path = write_conversions(tmp_path / "worked" / "first", periods)

    assert path == tmp_path / "worked" / "first" / CONVERSIONS_FILE
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(CONVERSIONS_HEADER),
        f"Alpha,{_ALPHA},fiscal_year,2022-01-01,2022-12-31,110,100,1.10,",
        f"Alpha,{_ALPHA},fiscal_year,2023-01-01,2023-12-31,-20,100,-0.20,",
        f"Alpha,{_ALPHA},fiscal_year,2024-01-01,2024-12-31,80,-50,,no_profit",
        f"Alpha,{_ALPHA},fiscal_year,2025-01-01,2025-12-31,,100,,missing: operating cash flow",
        f"Alpha,{_ALPHA},twelve_months,2025-10-01,2026-09-30,180,200,0.90,",
    ]


def test_the_same_runs_give_the_same_bytes(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A fixed input gives a byte-identical file."""
    earned, cash = _two_runs(tmp_path, keep_answers)

    first = write_conversions(tmp_path / "first", conversions_of_runs(earned, cash))
    again = write_conversions(tmp_path / "again", conversions_of_runs(earned, cash))

    assert first.read_bytes() == again.read_bytes()


def test_a_run_without_the_figure_or_with_a_file_of_days_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A run that did not ask for the figure, and a file of a balance under its name."""
    earned, cash = _two_runs(tmp_path, keep_answers)

    # The run of operating cash flow holds no net income, and the other way
    # round.
    with pytest.raises(Poc2Error):
        conversions_of_runs(cash, cash)
    with pytest.raises(Poc2Error):
        conversions_of_runs(earned, earned)

    # A file of days has no fiscal year.
    of_days = tmp_path / "days"
    write_csv(
        days_file(of_days, "operating_cash_flow"),
        DAYS_HEADER,
        [["Alpha", _ALPHA, "2025-12-31", "read", "100", "", "", ""]],
        Poc2Error,
    )
    with pytest.raises(Poc2Error, match="has no fiscal year of operating cash flow"):
        conversions_of_runs(earned, of_days)
