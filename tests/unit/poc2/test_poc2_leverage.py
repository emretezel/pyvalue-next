"""Tests for ``pyvalue.poc2.leverage``: the leverage of the twelve months (ADR 0160).

The leverage on made-up amounts and by properties, the four figures joined
by company, twelve months and last day, and the file. No test makes a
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
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.leverage import (
    LEVERAGE_FILE,
    LEVERAGE_HEADER,
    Leverage,
    NoLeverage,
    leverages,
    leverages_of_runs,
    write_leverages,
)
from pyvalue.poc2.output import (
    DAY,
    DAYS_HEADER,
    FISCAL_YEAR,
    PERIODS_HEADER,
    TWELVE_MONTHS,
    FigureRow,
    days_file,
)

_ALPHA: str = "0000001001"
_BETA: str = "0000002002"

# The twelve months every made-up company has, and their last day.
_FIRST: date = date(2025, 10, 1)
_LAST: date = date(2026, 9, 30)

# Amounts as large as any company's, of either sign, and balances, which are
# never below zero.
_AMOUNTS: st.SearchStrategy[int] = st.integers(min_value=-(10**13), max_value=10**13)
_BALANCES: st.SearchStrategy[int] = st.integers(min_value=0, max_value=10**13)


def _months(
    debt: int | None, cash: int | None, profit: int | None, depreciation: int | None
) -> Leverage:
    """The twelve months of Alpha."""
    return Leverage("Alpha", _ALPHA, _FIRST, _LAST, debt, cash, profit, depreciation)


@pytest.mark.parametrize(
    ("debt", "cash", "profit", "depreciation", "leverage"),
    [
        # The record's five companies, A to E, with earnings of 100 or -20.
        (300, 100, 80, 20, Fraction(2)),
        (400, 100, 80, 20, Fraction(3)),
        (100, 150, 80, 20, NoLeverage.NO_NET_DEBT),
        (300, 100, -40, 20, NoLeverage.NO_EARNINGS),
        (100, 150, -40, 20, NoLeverage.NO_NET_DEBT),
        # Cash that is exactly the debt is no net debt.
        (100, 100, 80, 20, NoLeverage.NO_NET_DEBT),
        # Nothing is divided by earnings of zero.
        (300, 100, -20, 20, NoLeverage.NO_EARNINGS),
        # A loss smaller than the depreciation leaves earnings.
        (300, 100, -20, 100, Fraction(5, 2)),
    ],
)
def test_the_leverage_is_the_net_debt_over_the_earnings(
    debt: int, cash: int, profit: int, depreciation: int, leverage: Fraction | NoLeverage
) -> None:
    """Decisions 1 to 3 of ADR 0160 on its small example."""
    months = _months(debt, cash, profit, depreciation)

    assert months.verdict == leverage
    assert (months.net_debt, months.earnings) == (debt - cash, profit + depreciation)
    assert months.lacking == ()


def test_twelve_months_with_an_amount_missing_have_no_leverage_and_name_the_figure() -> None:
    """Decision 6 of ADR 0160: no net debt is said whether the earnings are read or not."""
    assert _months(None, 100, 80, 20).verdict is NoLeverage.MISSING
    assert _months(None, 100, 80, 20).lacking == ("total debt on 2026-09-30",)
    assert _months(None, 100, 80, 20).net_debt is None
    assert _months(300, None, 80, 20).lacking == ("cash on 2026-09-30",)
    assert _months(300, 100, None, 20).verdict is NoLeverage.MISSING
    assert _months(300, 100, None, 20).lacking == ("operating profit",)
    assert _months(300, 100, None, 20).earnings is None
    assert _months(300, 100, 80, None).lacking == ("depreciation and amortisation",)
    assert _months(None, None, None, None).lacking == (
        "total debt on 2026-09-30",
        "cash on 2026-09-30",
        "operating profit",
        "depreciation and amortisation",
    )
    # The cash covers the debt: the earnings are not needed to say so.
    assert _months(100, 150, None, None).verdict is NoLeverage.NO_NET_DEBT
    # A loss before depreciation is not yet no earnings.
    assert _months(300, 100, -50, None).verdict is NoLeverage.MISSING


@given(
    debt=_BALANCES,
    cash=_BALANCES,
    profit=_AMOUNTS,
    depreciation=_BALANCES,
    times=st.integers(min_value=1, max_value=1_000_000),
)
def test_the_unit_the_amounts_are_in_does_not_change_the_leverage(
    debt: int, cash: int, profit: int, depreciation: int, times: int
) -> None:
    """Dollars or thousands of them: the same leverage, or the same reason for none."""
    scaled = _months(debt * times, cash * times, profit * times, depreciation * times)

    assert scaled.verdict == _months(debt, cash, profit, depreciation).verdict


@given(debt=_BALANCES, cash=_BALANCES, profit=_AMOUNTS, depreciation=_BALANCES)
def test_a_leverage_is_exact_and_only_net_debt_beside_earnings_has_one(
    debt: int, cash: int, profit: int, depreciation: int
) -> None:
    """The leverage times the earnings is the net debt, to the last unit, and is above zero."""
    found = _months(debt, cash, profit, depreciation).verdict
    owed, earned = debt - cash, profit + depreciation

    assert isinstance(found, Fraction) == (owed > 0 and earned > 0)
    if isinstance(found, Fraction):
        assert found * earned == owed
        assert found > 0
    elif owed <= 0:
        assert found is NoLeverage.NO_NET_DEBT
    else:
        assert found is NoLeverage.NO_EARNINGS


@given(
    debt=_BALANCES,
    cash=_BALANCES,
    profit=_AMOUNTS,
    depreciation=_BALANCES,
    more=st.integers(min_value=0, max_value=10**13),
)
def test_more_cash_never_makes_a_company_more_levered(
    debt: int, cash: int, profit: int, depreciation: int, more: int
) -> None:
    """With more cash a leverage is no higher, and no net debt stays no net debt."""
    before = _months(debt, cash, profit, depreciation).verdict
    after = _months(debt, cash + more, profit, depreciation).verdict

    if before is NoLeverage.NO_NET_DEBT:
        assert after is NoLeverage.NO_NET_DEBT
    elif isinstance(before, Fraction):
        assert after is NoLeverage.NO_NET_DEBT or (isinstance(after, Fraction) and after <= before)


def _period(
    number: str,
    amount: int | None,
    *,
    company: str = "Alpha",
    period: str = TWELVE_MONTHS,
    first_day: date = _FIRST,
    last_day: date = _LAST,
) -> FigureRow:
    """One row of a figure of a period: the twelve months unless told."""
    return FigureRow(company, number, period, first_day, last_day, "read", amount, "")


def _year(number: str, amount: int | None) -> FigureRow:
    """The fiscal year 2025 of a figure of a period, which the gate does not read."""
    return _period(
        number,
        amount,
        period=FISCAL_YEAR,
        first_day=date(2025, 1, 1),
        last_day=date(2025, 12, 31),
    )


def _on(number: str, amount: int | None, *, company: str = "Alpha", day: date = _LAST) -> FigureRow:
    """One row of a balance: on the last day of the twelve months unless told."""
    return FigureRow(company, number, DAY, None, day, "read", amount, "")


def test_the_four_figures_are_joined_by_company_twelve_months_and_last_day() -> None:
    """A fiscal year is no period of the gate, and each company keeps its own."""
    periods = leverages(
        [
            _year(_ALPHA, 999),
            _period(_ALPHA, 80),
            _period(_BETA, 40, company="Beta"),
        ],
        [
            _period(_BETA, 10, company="Beta"),
            _period(_ALPHA, 20),
            _year(_ALPHA, 999),
        ],
        [
            _on(_ALPHA, 999, day=date(2025, 12, 31)),
            _on(_ALPHA, 300),
            _on(_BETA, 60, company="Beta"),
        ],
        [_on(_BETA, 10, company="Beta"), _on(_ALPHA, 100)],
    )

    assert periods == (
        Leverage("Alpha", _ALPHA, _FIRST, _LAST, 300, 100, 80, 20),
        Leverage("Beta", _BETA, _FIRST, _LAST, 60, 10, 40, 10),
    )
    assert [period.verdict for period in periods] == [Fraction(2), Fraction(1)]


def test_the_periods_are_those_of_operating_profit_and_a_figure_without_one_is_left_empty() -> None:
    """Decision 5 of ADR 0160: it is said, not dropped; a company of another figure is none."""
    periods = leverages(
        [_period(_ALPHA, 80)],
        [_period(_BETA, 10, company="Beta")],
        [_on(_ALPHA, 300, day=date(2026, 6, 30)), _on(_BETA, 60, company="Beta")],
        [_on(_ALPHA, None)],
    )

    assert periods == (Leverage("Alpha", _ALPHA, _FIRST, _LAST, None, None, 80, None),)
    assert periods[0].lacking == (
        "total debt on 2026-09-30",
        "cash on 2026-09-30",
        "depreciation and amortisation",
    )


def test_a_depreciation_of_other_days_is_not_the_periods() -> None:
    """Two stretches can end on the same day: only that of the same days is added."""
    earned, owed, held = [_period(_ALPHA, 80)], [_on(_ALPHA, 300)], [_on(_ALPHA, 100)]

    stub = leverages(earned, [_period(_ALPHA, 20, first_day=date(2026, 1, 1))], owed, held)
    same = leverages(earned, [_period(_ALPHA, 20)], owed, held)

    assert (stub[0].depreciation, stub[0].verdict) == (None, NoLeverage.MISSING)
    assert (same[0].depreciation, same[0].verdict) == (20, Fraction(2))


def test_the_companies_stay_in_the_order_of_the_file_and_the_twelve_months_oldest_first() -> None:
    """The order of operating profit's file, whatever the order of its periods."""
    first, last = date(2024, 10, 1), date(2025, 9, 30)
    periods = leverages(
        [
            _period(_BETA, 1, company="Beta"),
            _period(_ALPHA, 1),
            _period(_BETA, 1, company="Beta", first_day=first, last_day=last),
        ],
        [],
        [],
        [],
    )

    assert [(period.company, period.last_day.year) for period in periods] == [
        ("Beta", 2025),
        ("Beta", 2026),
        ("Alpha", 2026),
    ]


def test_a_period_or_a_day_a_figure_has_twice_is_refused() -> None:
    """Which of two amounts is the one cannot be told."""
    earned, owed = [_period(_ALPHA, 80)], [_on(_ALPHA, 300)]

    with pytest.raises(
        Poc2Error, match="operating profit of Alpha has the twelve months to 2026-09-30 twice"
    ):
        leverages(earned * 2, earned, owed, owed)
    with pytest.raises(
        Poc2Error, match="depreciation and amortisation of Alpha has the twelve months to"
    ):
        leverages(earned, earned * 2, owed, owed)
    with pytest.raises(Poc2Error, match="total debt of Alpha has 2026-09-30 twice"):
        leverages(earned, earned, owed * 2, owed)
    with pytest.raises(Poc2Error, match="cash of Alpha has 2026-09-30 twice"):
        leverages(earned, earned, owed, owed * 2)


def _periods_of_a_figure(run: Path, figure: str, rows: list[tuple[str, str, str]]) -> None:
    """Write a run's file of a figure of a period: a fiscal year, then each company's months."""
    lines = [["Alpha", _ALPHA, FISCAL_YEAR, "2025-01-01", "2025-12-31", "read", "printed", "7"]]
    lines += [
        [company, number, TWELVE_MONTHS, "2025-10-01", "2026-09-30", "read", "printed", amount]
        for company, number, amount in rows
    ]
    write_csv(
        days_file(run, figure), PERIODS_HEADER, [line + [""] * 3 for line in lines], Poc2Error
    )


def _days_of_a_figure(run: Path, figure: str, rows: list[tuple[str, str, str]]) -> None:
    """Write a run's file of a balance: each company on the last day of its twelve months."""
    lines = [
        [company, number, "2026-09-30", "read", amount, "", "", ""]
        for company, number, amount in rows
    ]
    write_csv(days_file(run, figure), DAYS_HEADER, lines, Poc2Error)


def _four_runs(tmp_path: Path, keep: Callable[..., None]) -> tuple[Path, Path, Path, Path]:
    """Five companies, each figure in a run of its own: the record's A, B, D and E, and one more.

    Gamma has no cash on the day, and Delta no depreciation.
    """
    names = [
        ("Alpha", _ALPHA),
        ("Beta", _BETA),
        ("Gamma", "0000003003"),
        ("Delta", "0000004004"),
        ("Epsilon", "0000005005"),
    ]

    def rows(amounts: list[str]) -> list[tuple[str, str, str]]:
        return [
            (company, number, amount)
            for (company, number), amount in zip(names, amounts, strict=True)
        ]

    operating, depreciation = tmp_path / "op", tmp_path / "da"
    debt, cash = tmp_path / "debt", tmp_path / "cash"
    _periods_of_a_figure(operating, "operating_income", rows(["80", "80", "80", "-40", "-40"]))
    _periods_of_a_figure(
        depreciation, "depreciation_amortization", rows(["20", "20", "20", "", "20"])
    )
    _days_of_a_figure(debt, "total_debt", rows(["300", "400", "300", "300", "100"]))
    _days_of_a_figure(cash, "cash", rows(["100", "100", "", "100", "150"]))
    for run in (operating, depreciation, debt, cash):
        keep(run)
    return operating, depreciation, debt, cash


def test_the_leverage_is_worked_out_from_the_files_of_the_runs(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A leverage, one above the limit, a balance missing, a flow missing, no net debt."""
    periods = leverages_of_runs(*_four_runs(tmp_path, keep_answers))
    path = write_leverages(tmp_path / "worked" / "first", periods)

    days = "2025-10-01,2026-09-30"
    assert path == tmp_path / "worked" / "first" / LEVERAGE_FILE
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(LEVERAGE_HEADER),
        f"Alpha,{_ALPHA},{days},300,100,200,80,20,100,2.00,",
        f"Beta,{_BETA},{days},400,100,300,80,20,100,3.00,",
        f"Gamma,0000003003,{days},300,,,80,20,100,,missing: cash on 2026-09-30",
        f"Delta,0000004004,{days},300,100,200,-40,,,,missing: depreciation and amortisation",
        f"Epsilon,0000005005,{days},100,150,-50,-40,20,-20,,no_net_debt",
    ]


def test_net_debt_with_no_earnings_is_written_with_its_reason(tmp_path: Path) -> None:
    """The record's company D: nothing is divided."""
    path = write_leverages(tmp_path, [_months(300, 100, -40, 20)])

    assert path.read_text(encoding="utf-8").splitlines()[1] == (
        f"Alpha,{_ALPHA},2025-10-01,2026-09-30,300,100,200,-40,20,-20,,no_earnings"
    )


def test_the_same_runs_give_the_same_bytes(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A fixed input gives a byte-identical file."""
    runs = _four_runs(tmp_path, keep_answers)

    first = write_leverages(tmp_path / "first", leverages_of_runs(*runs))
    again = write_leverages(tmp_path / "again", leverages_of_runs(*runs))

    assert first.read_bytes() == again.read_bytes()


def test_a_run_without_the_figure_or_with_a_file_of_the_other_form_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """A run that did not ask for the figure, or whose file is of the other form."""
    operating, depreciation, debt, cash = _four_runs(tmp_path, keep_answers)

    # Each run holds one figure alone.
    with pytest.raises(Poc2Error):
        leverages_of_runs(depreciation, depreciation, debt, cash)
    with pytest.raises(Poc2Error):
        leverages_of_runs(operating, operating, debt, cash)
    with pytest.raises(Poc2Error):
        leverages_of_runs(operating, depreciation, cash, cash)
    with pytest.raises(Poc2Error):
        leverages_of_runs(operating, depreciation, debt, debt)

    # A file of days has no fiscal year, and one of periods no day.
    of_days, of_periods = tmp_path / "days", tmp_path / "periods"
    _days_of_a_figure(of_days, "depreciation_amortization", [("Alpha", _ALPHA, "20")])
    _periods_of_a_figure(of_periods, "cash", [("Alpha", _ALPHA, "100")])
    with pytest.raises(Poc2Error, match="has no fiscal year of depreciation and amortisation"):
        leverages_of_runs(operating, of_days, debt, cash)
    with pytest.raises(Poc2Error, match="has no day of cash"):
        leverages_of_runs(operating, depreciation, debt, of_periods)
