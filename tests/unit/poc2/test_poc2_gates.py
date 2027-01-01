"""Tests for ``pyvalue.poc2.gates``: gates 1, 2, 6 to 11 and 13, and a company's gates together.

The gates that read a margin, 3, 4 and 5, are tested with their module
(``test_poc2_margin_gates``); here they are met where a company's gates are
put together (ADR 0150 to 0170).

Each gate on made-up years and by properties, the years a gate reads, what a
gate says where a figure is missing, the file, and the fiscal years of net
income and of the share count read from a run. No test makes a request.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.csv_file import write_csv
from pyvalue.poc2.conversion import Conversion
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.gate_parts import GateResult, GateVerdict
from pyvalue.poc2.gates import (
    ABOVE,
    ADDED,
    ADDED_GATE,
    CASH_GATE,
    CASH_YEARS_GATE,
    CONVERSION,
    COVER,
    DEBT_SERVICE_GATE,
    GATES_FILE,
    GATES_HEADER,
    GROWTH,
    GROWTH_GATE,
    LEVERAGE,
    LEVERAGE_GATE,
    LOSS_GATE,
    WORST,
    WORST_GATE,
    YEARS_ABOVE,
    YEARS_GATE,
    added_capital,
    cash_conversion,
    cash_conversion_ten_years,
    debt_service,
    gates_of,
    leverage,
    net_income_of_run,
    no_loss_year,
    return_gates,
    share_count_growth,
    share_count_of_run,
    worst_year,
    write_gates,
    yearly_growth,
    years_above,
)
from pyvalue.poc2.gross_margin import GrossMargin
from pyvalue.poc2.interest_cover import InterestCover
from pyvalue.poc2.leverage import Leverage
from pyvalue.poc2.margins import YearMargin
from pyvalue.poc2.output import (
    FISCAL_YEAR,
    PERIODS_HEADER,
    QUARTER,
    TWELVE_MONTHS,
    FigureRow,
    days_file,
)
from pyvalue.poc2.returns import Capital, YearReturn

_ALPHA: str = "0000001001"
_BETA: str = "0000002002"
_GAMMA: str = "0000003003"
_DELTA: str = "0000004004"
_EPSILON: str = "0000005005"
_ZETA: str = "0000006006"
_ETA: str = "0000007007"
_THETA: str = "0000008008"

# The newest fiscal year of every made-up company.
_NEWEST: int = 2025


def _capital(year: int, invested: int | None) -> Capital:
    """The capital at the end of a calendar year, held as debt alone."""
    return Capital(date(year, 12, 31), invested, 0, 0)


def _company(
    profits: Sequence[int | None],
    *,
    capital: Sequence[int | None] | None = None,
    name: str = "Alpha",
    number: str = _ALPHA,
) -> list[YearReturn]:
    """Calendar fiscal years that follow one another and end with the newest.

    A year is taxed at 0%, so its profit is its profit after tax, and with a
    capital of 100 at both ends its return in percent is its profit.

    Args:
        profits: The operating profit of each year, the oldest first.
        capital: The invested capital at each year end, with the one before
            the oldest year first: one more than the profits. 100 on every
            day where it is not given.
    """
    ends = [100] * (len(profits) + 1) if capital is None else capital
    assert len(ends) == len(profits) + 1
    first = _NEWEST - len(profits) + 1
    return [
        YearReturn(
            name,
            number,
            date(first + place, 1, 1),
            date(first + place, 12, 31),
            profit,
            100,
            0,
            _capital(first + place - 1, ends[place]),
            _capital(first + place, ends[place + 1]),
        )
        for place, profit in enumerate(profits)
    ]


def _margins(
    profits: Sequence[int | None],
    *,
    revenue: Sequence[int | None] | None = None,
    name: str = "Alpha",
    number: str = _ALPHA,
) -> list[YearMargin]:
    """Calendar fiscal years that follow one another and end with the newest.

    With a revenue of 100 in every year, a year's margin in percent is its
    profit.

    Args:
        profits: The operating profit of each year, the oldest first.
        revenue: The revenue of each year; 100 in every year where it is not
            given.
    """
    sold = [100] * len(profits) if revenue is None else revenue
    first = _NEWEST - len(profits) + 1
    return [
        YearMargin(
            name, number, date(first + place, 1, 1), date(first + place, 12, 31), profit, amount
        )
        for place, (profit, amount) in enumerate(zip(profits, sold, strict=True))
    ]


def _grossed(
    costs: Sequence[int],
    twelve: int | None = None,
    *,
    name: str = "Alpha",
    number: str = _ALPHA,
) -> list[GrossMargin]:
    """Calendar fiscal years of a revenue of 100 with their cost, and the twelve months after.

    Args:
        costs: The cost of revenue of each year, the oldest first.
        twelve: The cost of the twelve months to the end of September after
            the newest year; None where the company has no twelve months.
    """
    first = _NEWEST - len(costs) + 1
    periods = [
        GrossMargin(
            name,
            number,
            FISCAL_YEAR,
            date(first + place, 1, 1),
            date(first + place, 12, 31),
            100,
            cost,
            False,
            None,
        )
        for place, cost in enumerate(costs)
    ]
    if twelve is not None:
        first_day, last_day = date(_NEWEST, 10, 1), date(_NEWEST + 1, 9, 30)
        periods.append(
            GrossMargin(name, number, TWELVE_MONTHS, first_day, last_day, 100, twelve, False, None)
        )
    return periods


def _earnings(
    amounts: Sequence[int | None], *, name: str = "Alpha", number: str = _ALPHA
) -> list[FigureRow]:
    """Calendar fiscal years of net income that follow one another and end with the newest.

    Args:
        amounts: The net income of each year, the oldest first; None for a
            year the run has no amount for.
    """
    first = _NEWEST - len(amounts) + 1
    return [
        FigureRow(
            name,
            number,
            FISCAL_YEAR,
            date(first + place, 1, 1),
            date(first + place, 12, 31),
            "not_stated" if amount is None else "read",
            amount,
            "",
        )
        for place, amount in enumerate(amounts)
    ]


def _counts(
    counts: Sequence[int | None], *, name: str = "Alpha", number: str = _ALPHA
) -> list[FigureRow]:
    """Calendar fiscal years of the share count that follow one another and end with the newest.

    A row of a figure's file is the same whatever the figure, so these are
    the rows of ``_earnings`` with numbers of shares in them.

    Args:
        counts: The share count of each year, the oldest first; None for a
            year the run has no count for.
    """
    return _earnings(counts, name=name, number=number)


def _twelve_months(
    cash: int | None, net_income: int | None, *, name: str = "Alpha", number: str = _ALPHA
) -> Conversion:
    """The twelve months to the end of September after the newest fiscal year."""
    first, last = date(_NEWEST, 10, 1), date(_NEWEST + 1, 9, 30)
    return Conversion(name, number, TWELVE_MONTHS, first, last, cash, net_income)


def _converted(
    cash: Sequence[int | None],
    *,
    net_income: Sequence[int | None] | None = None,
    name: str = "Alpha",
    number: str = _ALPHA,
) -> list[Conversion]:
    """Calendar fiscal years that follow one another and end with the newest.

    With a net income of 100 in every year, a year's cash conversion in
    hundredths is its operating cash flow.

    Args:
        cash: The operating cash flow of each year, the oldest first.
        net_income: The net income of each year; 100 in every year where it
            is not given.
    """
    earned = [100] * len(cash) if net_income is None else net_income
    first = _NEWEST - len(cash) + 1
    return [
        Conversion(
            name,
            number,
            FISCAL_YEAR,
            date(first + place, 1, 1),
            date(first + place, 12, 31),
            flow,
            amount,
        )
        for place, (flow, amount) in enumerate(zip(cash, earned, strict=True))
    ]


def _levered(
    debt: int | None,
    cash: int | None,
    operating_profit: int | None,
    depreciation: int | None,
    *,
    name: str = "Alpha",
    number: str = _ALPHA,
    year: int = _NEWEST,
) -> Leverage:
    """The twelve months to the end of September after a fiscal year, with their balances."""
    first, last = date(year, 10, 1), date(year + 1, 9, 30)
    return Leverage(name, number, first, last, debt, cash, operating_profit, depreciation)


def _covered(
    operating_profit: int | None,
    interest: int | None,
    *,
    name: str = "Alpha",
    number: str = _ALPHA,
    year: int = _NEWEST,
) -> InterestCover:
    """The same twelve months as ``_levered``, with the interest they were charged."""
    first, last = date(year, 10, 1), date(year + 1, 9, 30)
    return InterestCover(name, number, first, last, operating_profit, interest)


def test_the_gates_names_and_years_are_the_screens_and_the_limits_the_legacy_screens() -> None:
    """One table names the gates; the limits are those of `docs/qarp-screen.md`."""
    assert (YEARS_GATE.key, YEARS_GATE.fiscal_years) == ("return_on_capital_years", 10)
    assert (WORST_GATE.key, WORST_GATE.fiscal_years) == ("return_on_capital_worst_year", 10)
    assert (ADDED_GATE.key, ADDED_GATE.fiscal_years) == ("return_on_added_capital", 6)
    assert (LOSS_GATE.key, LOSS_GATE.fiscal_years) == ("no_loss_year", 10)
    # A change over five years needs both ends, as gate 13.
    assert (GROWTH_GATE.key, GROWTH_GATE.fiscal_years) == ("share_count_growth", 6)
    # Gate 6 reads the twelve months, and no fiscal year.
    assert (CASH_GATE.key, CASH_GATE.fiscal_years, CASH_GATE.trailing) == (
        "cash_conversion",
        0,
        True,
    )
    assert (CASH_YEARS_GATE.key, CASH_YEARS_GATE.fiscal_years) == ("cash_conversion_ten_years", 10)
    # Gate 8 reads the twelve months and the balances of their last day.
    assert (LEVERAGE_GATE.key, LEVERAGE_GATE.fiscal_years, LEVERAGE_GATE.trailing) == (
        "leverage",
        0,
        True,
    )
    # Gate 9 reads the twelve months too.
    assert (DEBT_SERVICE_GATE.key, DEBT_SERVICE_GATE.fiscal_years, DEBT_SERVICE_GATE.trailing) == (
        "debt_service",
        0,
        True,
    )
    assert Fraction(6) == COVER
    assert Fraction(5, 2) == LEVERAGE
    assert Fraction(9, 10) == CONVERSION
    assert Fraction(12, 100) == ABOVE
    assert YEARS_ABOVE == 7
    assert Fraction(7, 100) == WORST
    assert Fraction(12, 100) == ADDED
    assert Fraction(1, 100) == GROWTH


@pytest.mark.parametrize(
    ("profits", "verdict", "value"),
    [
        ([13] * 7 + [5] * 3, GateVerdict.PASSES, "7 of 10"),
        ([13] * 6 + [5] * 4, GateVerdict.FAILS, "6 of 10"),
        # A year on the limit is not above it.
        ([13] * 6 + [12] + [5] * 3, GateVerdict.FAILS, "6 of 10"),
        ([30] * 10, GateVerdict.PASSES, "10 of 10"),
        ([-5] * 10, GateVerdict.FAILS, "0 of 10"),
    ],
)
def test_gate_1_passes_with_seven_of_ten_years_above_twelve_percent(
    profits: list[int], verdict: GateVerdict, value: str
) -> None:
    """Above 12% in at least 7 of 10 years."""
    found = years_above(_company(profits))

    assert (found.gate, found.verdict, found.value, found.reason) == (
        "return_on_capital_years",
        verdict,
        value,
        "",
    )


def test_gate_1_reads_the_ten_newest_years_only() -> None:
    """Three good years before the ten do not count."""
    found = years_above(_company([30] * 3 + [5] * 4 + [30] * 6))

    assert (found.verdict, found.value) == (GateVerdict.FAILS, "6 of 10")


@pytest.mark.parametrize(
    ("profits", "verdict", "value", "reason"),
    [
        ([20] * 10, GateVerdict.PASSES, "20.00", "lowest in the year to 2016-12-31"),
        # A year on the limit clears it.
        ([20] * 4 + [7] + [20] * 5, GateVerdict.PASSES, "7.00", "lowest in the year to 2020-12-31"),
        ([20] * 9 + [6], GateVerdict.FAILS, "6.00", "lowest in the year to 2025-12-31"),
        ([20, -3] + [20] * 8, GateVerdict.FAILS, "-3.00", "lowest in the year to 2017-12-31"),
    ],
)
def test_gate_2_passes_where_every_year_is_at_least_seven_percent(
    profits: list[int], verdict: GateVerdict, value: str, reason: str
) -> None:
    """The lowest of the ten yearly returns, at least 7%."""
    found = worst_year(_company(profits))

    assert (found.gate, found.verdict, found.value, found.reason) == (
        "return_on_capital_worst_year",
        verdict,
        value,
        reason,
    )


def test_a_profitable_year_on_no_capital_clears_both_limits() -> None:
    """Decision 2 of ADR 0150: debt 20, equity -10, cash 30, operating profit 50."""
    years = _company([50] + [5] * 3 + [13] * 6)
    years[0] = replace(
        years[0],
        opening=Capital(date(2015, 12, 31), 20, -10, 30),
        closing=Capital(date(2016, 12, 31), 20, -10, 30),
    )
    note = "1 profitable year on no capital, counted as clearing the limit"

    first, second = years_above(years), worst_year(years)

    # The year on no capital is the seventh above 12%.
    assert (first.verdict, first.value, first.reason) == (GateVerdict.PASSES, "7 of 10", note)
    # It clears 7% too, so only the three years at 5% fail the gate.
    assert (second.verdict, second.value) == (GateVerdict.FAILS, "5.00")
    assert second.reason == f"lowest in the year to 2017-12-31; {note}"

    # The smallest profit there is clears as well.
    alone = _company([1] + [13] * 9, capital=[-300] + [100] * 10)
    found = worst_year(alone)
    assert (found.verdict, found.value) == (GateVerdict.PASSES, "13.00")


def test_a_year_on_no_capital_without_a_profit_counts_against() -> None:
    """The same year with an operating profit of -5, and of zero."""
    note = "no operating profit on no capital in the year to 2016-12-31"
    for profit in (-5, 0):
        years = _company([profit] + [13] * 9, capital=[-300] + [100] * 10)

        first, second = years_above(years), worst_year(years)

        assert (first.verdict, first.value, first.reason) == (GateVerdict.PASSES, "9 of 10", note)
        assert (second.verdict, second.value) == (GateVerdict.FAILS, "13.00")
        assert second.reason == f"lowest in the year to 2017-12-31; {note}"


def test_several_years_on_no_capital_are_counted_in_the_note() -> None:
    """As HP's four: the note says how many."""
    years = _company([50] * 4 + [130] * 6, capital=[-300, -300, -300, -300] + [500] * 7)

    found = years_above(years)

    # The fourth year opens below zero and closes above: its average is 100,
    # and its return 50%. The six after it earn 26% on a capital of 500.
    assert (found.verdict, found.value) == (GateVerdict.PASSES, "10 of 10")
    assert found.reason == "3 profitable years on no capital, counted as clearing the limit"


@pytest.mark.parametrize(
    ("profits", "capital", "verdict", "value", "note"),
    [
        # The three cases of the record's example.
        ((100, 150), (500, 800), GateVerdict.PASSES, "16.67", ""),
        ((100, 150), (500, 450), GateVerdict.PASSES, "", "; the capital did not rise"),
        ((150, 140), (500, 800), GateVerdict.FAILS, "", "; the after-tax profit did not rise"),
        # On the limit, and a hair under it.
        ((100, 136), (500, 800), GateVerdict.PASSES, "12.00", ""),
        ((100, 135), (500, 800), GateVerdict.FAILS, "11.67", ""),
        # Capital that stayed where it was did not rise.
        ((100, 150), (500, 500), GateVerdict.PASSES, "", "; the capital did not rise"),
        # A profit that stayed where it was did not rise, whatever the capital did.
        ((100, 100), (500, 450), GateVerdict.FAILS, "", "; the after-tax profit did not rise"),
        # Capital below zero at both ends still has a rise.
        ((100, 150), (-300, -100), GateVerdict.PASSES, "25.00", ""),
    ],
)
def test_gate_13_divides_the_rise_in_profit_by_the_rise_in_capital(
    profits: tuple[int, int],
    capital: tuple[int, int],
    verdict: GateVerdict,
    value: str,
    note: str,
) -> None:
    """Decision 3 of ADR 0150 on its small example: the newest year against the fifth before."""
    old, new = profits
    first, last = capital
    # The four years between hold nothing the gate reads.
    years = _company([old, 1, 1, 1, 1, new], capital=[7, first, 7, 7, 7, 7, last])

    found = added_capital(years)

    assert (found.gate, found.verdict, found.value) == ("return_on_added_capital", verdict, value)
    assert found.reason == f"2020-12-31 to 2025-12-31{note}"


def test_gate_13_takes_the_tax_off_both_ends_at_the_rate_each_year_is_read_at() -> None:
    """A newest year taxed at a half against an old year taxed at a quarter."""
    years = _company([100, 1, 1, 1, 1, 300], capital=[7, 500, 7, 7, 7, 7, 800])
    years[0] = replace(years[0], pretax_income=100, income_tax=25)
    years[-1] = replace(years[-1], pretax_income=100, income_tax=60)

    found = added_capital(years)

    # 150 less 75, over 300.
    assert (found.verdict, found.value) == (GateVerdict.PASSES, "25.00")


def test_a_company_with_too_few_years_is_too_young_for_a_gate() -> None:
    """Ten years for gates 1 and 2, six for gate 13."""
    first, second, third = return_gates(_company([30] * 9))
    young = "young: 9 fiscal years that follow one another, of 10"
    assert (first.verdict, first.value, first.reason) == (GateVerdict.NOT_WORKED_OUT, "", young)
    assert (second.verdict, second.value, second.reason) == (GateVerdict.NOT_WORKED_OUT, "", young)
    # Nine years are enough for a change over five.
    assert third.verdict is GateVerdict.FAILS

    assert [each.verdict for each in return_gates(_company([30] * 5))] == [
        GateVerdict.NOT_WORKED_OUT
    ] * 3
    assert return_gates(_company([30] * 5))[2].reason == (
        "young: 5 fiscal years that follow one another, of 6"
    )
    # Six are just enough.
    assert return_gates(_company([30] * 6))[2].verdict is GateVerdict.FAILS


def test_a_year_the_file_lacks_is_not_counted_over() -> None:
    """Only the newest years that follow one another are read."""
    years = _company([30] * 12)
    # The fourth year is gone: eight years follow one another to the newest.
    del years[3]

    first, _, third = return_gates(years)

    assert first.reason == "young: 8 fiscal years that follow one another, of 10"
    assert third.reason == "2020-12-31 to 2025-12-31; the after-tax profit did not rise"

    # A year whose first day is not known ends the run of years too.
    unknown = _company([30] * 12)
    unknown[6] = replace(unknown[6], first_day=None)
    assert return_gates(unknown)[0].reason == (
        "young: 6 fiscal years that follow one another, of 10"
    )


def _without_cash(year: YearReturn) -> YearReturn:
    """The same year with no amount of cash on its last day."""
    return replace(year, closing=replace(year.closing, cash=None))


def test_gate_1_says_only_what_is_certain_where_a_figure_is_missing() -> None:
    """Seven sure years pass, too few with every unknown one fail, and the rest is open."""
    missing = "missing in the year to 2025-12-31: cash on 2025-12-31"

    sure = _company([13] * 7 + [5] * 3)
    sure[-1] = _without_cash(sure[-1])
    found = years_above(sure)
    assert (found.verdict, found.value, found.reason) == (GateVerdict.PASSES, "7 of 10", missing)

    too_few = _company([13] * 5 + [5] * 5)
    too_few[-1] = _without_cash(too_few[-1])
    found = years_above(too_few)
    assert (found.verdict, found.value, found.reason) == (GateVerdict.FAILS, "5 of 10", missing)

    open_ = _company([13] * 6 + [5] * 4)
    open_[-1] = _without_cash(open_[-1])
    found = years_above(open_)
    assert (found.verdict, found.value) == (GateVerdict.NOT_WORKED_OUT, "6 of 10")
    assert found.reason == missing


def test_gate_2_says_only_what_is_certain_where_a_figure_is_missing() -> None:
    """One sure year below the limit fails; otherwise a missing year leaves the gate open."""
    below = _company([20] * 8 + [6, 20])
    below[-1] = _without_cash(below[-1])
    found = worst_year(below)
    assert (found.verdict, found.value) == (GateVerdict.FAILS, "6.00")
    assert found.reason == (
        "lowest in the year to 2024-12-31; missing in the year to 2025-12-31: cash on 2025-12-31"
    )

    open_ = [_without_cash(year) for year in _company([20] * 10)]
    found = worst_year(open_)
    assert (found.verdict, found.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert found.reason == (
        "missing in the year to 2025-12-31: cash on 2025-12-31, and in 9 more years"
    )


def test_gate_13_says_only_what_is_certain_where_a_figure_is_missing() -> None:
    """A profit that did not rise fails whatever the capital; else what is missing is named."""
    fell = _company([150, 1, 1, 1, 1, 140])
    fell[-1] = _without_cash(fell[-1])
    assert added_capital(fell).verdict is GateVerdict.FAILS

    rose = _company([100, 1, 1, 1, 1, 150])
    rose[0], rose[-1] = _without_cash(rose[0]), _without_cash(rose[-1])
    found = added_capital(rose)
    assert (found.verdict, found.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert found.reason == (
        "2020-12-31 to 2025-12-31; missing: cash on 2020-12-31, cash on 2025-12-31"
    )

    no_profit = _company([None, 1, 1, 1, 1, 150])
    no_profit[-1] = replace(no_profit[-1], income_tax=None)
    found = added_capital(no_profit)
    assert found.verdict is GateVerdict.NOT_WORKED_OUT
    assert found.reason == (
        "2020-12-31 to 2025-12-31; missing: operating profit in the year to 2020-12-31, "
        "income tax in the year to 2025-12-31"
    )


def test_every_company_gets_its_twelve_gates_in_the_order_of_the_screen(tmp_path: Path) -> None:
    """Twelve rows a company in the file, the companies as they first come in."""
    beta = _company([30] * 10, name="Beta", number=_BETA)
    alpha = _company([100, 1, 1, 1, 1, 150], capital=[7, 500, 7, 7, 7, 7, 800])
    # The margins and the net income come in the other order: the order is
    # that of the returns.
    kept = [*_margins([100, 1, 1, 1, 1, 150]), *_margins([30] * 10, name="Beta", number=_BETA)]
    closed = [*_earnings([60, 1, 1, 1, 1, 90]), *_earnings([20] * 10, name="Beta", number=_BETA)]
    # Alpha's twelve months hold a loss; Beta's years are read with no
    # twelve months beside them.
    converted = [
        *_converted([120] * 6),
        _twelve_months(80, -50),
        *_converted([120] * 9 + [80], name="Beta", number=_BETA),
    ]

    # Beta owes twice what it earns in its twelve months; Alpha's operating
    # profit has no twelve months.
    levered = [_levered(300, 100, 80, 20, name="Beta", number=_BETA)]
    # So its interest is read: eight times earned.
    covered = [_covered(80, 10, name="Beta", number=_BETA)]
    # Beta keeps 40% in every year and in its twelve months; Alpha's six
    # years have no twelve months of revenue after them.
    grossed = [*_grossed([70] * 6), *_grossed([60] * 10, 60, name="Beta", number=_BETA)]
    # Alpha counts 104 shares where it counted 100 five years before; Beta
    # bought a tenth of its shares back in its ten years, and the five the
    # gate reads began at 95.
    counted = [
        *_counts([100, 7, 7, 7, 7, 104]),
        *_counts([100, 99, 98, 97, 95, 94, 93, 92, 91, 90], name="Beta", number=_BETA),
    ]

    results = gates_of([*beta, *alpha], kept, closed, converted, levered, covered, grossed, counted)
    path = write_gates(tmp_path / "worked" / "first", results)

    assert [(each.company, each.gate) for each in results] == [
        ("Beta", "return_on_capital_years"),
        ("Beta", "return_on_capital_worst_year"),
        ("Beta", "gross_margin"),
        ("Beta", "gross_margin_steadiness"),
        ("Beta", "operating_margin_floor"),
        ("Beta", "cash_conversion"),
        ("Beta", "cash_conversion_ten_years"),
        ("Beta", "leverage"),
        ("Beta", "debt_service"),
        ("Beta", "no_loss_year"),
        ("Beta", "share_count_growth"),
        ("Beta", "return_on_added_capital"),
        ("Alpha", "return_on_capital_years"),
        ("Alpha", "return_on_capital_worst_year"),
        ("Alpha", "gross_margin"),
        ("Alpha", "gross_margin_steadiness"),
        ("Alpha", "operating_margin_floor"),
        ("Alpha", "cash_conversion"),
        ("Alpha", "cash_conversion_ten_years"),
        ("Alpha", "leverage"),
        ("Alpha", "debt_service"),
        ("Alpha", "no_loss_year"),
        ("Alpha", "share_count_growth"),
        ("Alpha", "return_on_added_capital"),
    ]
    assert path == tmp_path / "worked" / "first" / GATES_FILE
    young = '"young: 6 fiscal years that follow one another, of 10"'
    assert path.read_text(encoding="utf-8").splitlines() == [
        ",".join(GATES_HEADER),
        f"Beta,{_BETA},return_on_capital_years,passes,10 of 10,",
        f"Beta,{_BETA},return_on_capital_worst_year,passes,30.00,lowest in the year to 2016-12-31",
        f"Beta,{_BETA},gross_margin,passes,40.00,the twelve months to 2026-09-30",
        f"Beta,{_BETA},gross_margin_steadiness,passes,0.00,the spread of 10 years",
        f"Beta,{_BETA},operating_margin_floor,passes,30.00,lowest in the year to 2019-12-31",
        f"Beta,{_BETA},cash_conversion,not_worked_out,,missing: the twelve months of net income",
        f"Beta,{_BETA},cash_conversion_ten_years,passes,1.20,the middle of 10 years",
        f"Beta,{_BETA},leverage,passes,2.00,the twelve months to 2026-09-30",
        f"Beta,{_BETA},debt_service,passes,8.00,the twelve months to 2026-09-30",
        f"Beta,{_BETA},no_loss_year,passes,20,lowest in the year to 2016-12-31",
        # 90 over 95, between the newest year and the fifth before it.
        f"Beta,{_BETA},share_count_growth,passes,-1.08,2020-12-31 to 2025-12-31",
        f"Beta,{_BETA},return_on_added_capital,fails,,"
        "2020-12-31 to 2025-12-31; the after-tax profit did not rise",
        f"Alpha,{_ALPHA},return_on_capital_years,not_worked_out,,{young}",
        f"Alpha,{_ALPHA},return_on_capital_worst_year,not_worked_out,,{young}",
        f"Alpha,{_ALPHA},gross_margin,not_worked_out,,missing: the twelve months of revenue",
        f"Alpha,{_ALPHA},gross_margin_steadiness,not_worked_out,,{young}",
        f"Alpha,{_ALPHA},operating_margin_floor,not_worked_out,,"
        '"young: 6 fiscal years that follow one another, of 7"',
        f"Alpha,{_ALPHA},cash_conversion,fails,,no profit in the twelve months to 2026-09-30",
        f"Alpha,{_ALPHA},cash_conversion_ten_years,not_worked_out,,{young}",
        f"Alpha,{_ALPHA},leverage,not_worked_out,,missing: the twelve months of operating profit",
        f"Alpha,{_ALPHA},debt_service,not_worked_out,,"
        "missing: the twelve months of operating profit",
        f"Alpha,{_ALPHA},no_loss_year,not_worked_out,,{young}",
        # Six years are enough for gate 11, as for gate 13.
        f"Alpha,{_ALPHA},share_count_growth,passes,0.79,2020-12-31 to 2025-12-31",
        f"Alpha,{_ALPHA},return_on_added_capital,passes,16.67,2020-12-31 to 2025-12-31",
    ]


def test_a_company_gets_the_gates_that_can_be_worked_out_of_what_it_is_in() -> None:
    """Decision 5 of ADR 0156: a company with net income alone gets gate 10 alone.

    The returns and the margins are made from the years of operating profit,
    so a company in one of the two alone only guards. So does a company met
    only in the twelve months of the conversions: gate 7 reads fiscal years,
    and it gets gate 6 alone. A company met only in the leverages gets gate 8
    alone, and one whose operating profit has fiscal years and no twelve
    months has a gate 8 that says so (ADR 0160, decision 6), and a gate 9
    too. A company met only in the gross margins gets gates 3 and 4 alone. A
    company met only in the covers gets gate 9 alone, with no
    leverage to spare it. A company met only in the share counts gets gate
    11 alone (ADR 0170).
    """
    results = gates_of(
        _company([30] * 10, name="Beta", number=_BETA),
        _margins([10] * 7, name="Alpha"),
        [*_earnings([5] * 10, name="Gamma", number=_GAMMA), *_earnings([5] * 10, name="Alpha")],
        [_twelve_months(110, 100, name="Delta", number=_DELTA)],
        [_levered(300, 100, 80, 20, name="Epsilon", number=_EPSILON)],
        [_covered(80, 10, name="Zeta", number=_ZETA)],
        _grossed([60] * 10, 60, name="Eta", number=_ETA),
        _counts([100] * 6, name="Theta", number=_THETA),
    )

    assert [(each.company, each.gate) for each in results] == [
        ("Beta", "return_on_capital_years"),
        ("Beta", "return_on_capital_worst_year"),
        ("Beta", "leverage"),
        ("Beta", "debt_service"),
        ("Beta", "return_on_added_capital"),
        ("Alpha", "operating_margin_floor"),
        ("Alpha", "no_loss_year"),
        ("Gamma", "no_loss_year"),
        ("Delta", "cash_conversion"),
        ("Epsilon", "leverage"),
        ("Zeta", "debt_service"),
        ("Eta", "gross_margin"),
        ("Eta", "gross_margin_steadiness"),
        ("Theta", "share_count_growth"),
    ]
    for gate in ("leverage", "debt_service"):
        without = next(each for each in results if (each.company, each.gate) == ("Beta", gate))
        assert (without.verdict, without.value, without.reason) == (
            GateVerdict.NOT_WORKED_OUT,
            "",
            "missing: the twelve months of operating profit",
        )
    alone = next(each for each in results if each.company == "Zeta")
    assert (alone.verdict, alone.value) == (GateVerdict.PASSES, "8.00")


@pytest.mark.parametrize(
    ("amounts", "verdict", "value", "reason"),
    [
        ([10] * 10, GateVerdict.PASSES, "10", "lowest in the year to 2016-12-31"),
        # The record's company A: the lowest year is named, and is above zero.
        ([10, 12, 9] + [10] * 7, GateVerdict.PASSES, "9", "lowest in the year to 2018-12-31"),
        # B: one year below zero is enough.
        (
            [10, 12, -3] + [10] * 7,
            GateVerdict.FAILS,
            "-3",
            "lowest in the year to 2018-12-31; 1 year below zero",
        ),
        # C: a year of exactly zero is no loss.
        ([10, 0, 12] + [10] * 7, GateVerdict.PASSES, "0", "lowest in the year to 2017-12-31"),
        (
            [-5, -7, -5] + [10] * 7,
            GateVerdict.FAILS,
            "-7",
            "lowest in the year to 2017-12-31; 3 years below zero",
        ),
    ],
)
def test_gate_10_passes_where_no_year_has_a_net_income_below_zero(
    amounts: list[int], verdict: GateVerdict, value: str, reason: str
) -> None:
    """Decisions 1 and 3 of ADR 0156: ten fiscal years, none below zero."""
    found = no_loss_year(_earnings(amounts))

    assert (found.company, found.number) == ("Alpha", _ALPHA)
    assert (found.gate, found.verdict, found.value, found.reason) == (
        "no_loss_year",
        verdict,
        value,
        reason,
    )


def test_gate_10_reads_the_ten_newest_years_only() -> None:
    """Three years of a loss before the ten do not count."""
    found = no_loss_year(_earnings([-30] * 3 + [10] * 10))

    assert (found.verdict, found.value) == (GateVerdict.PASSES, "10")
    assert found.reason == "lowest in the year to 2016-12-31"


def test_a_company_with_fewer_than_ten_years_has_no_verdict_of_gate_10() -> None:
    """Decision 2 of ADR 0156, the author's: also where one of its years is a loss."""
    reason = "young: 8 fiscal years that follow one another, of 10"

    # The record's company D, and the same years without the loss.
    for amounts in ([10] * 7 + [-3], [10] * 8):
        young = no_loss_year(_earnings(amounts))
        assert (young.verdict, young.value, young.reason) == (
            GateVerdict.NOT_WORKED_OUT,
            "",
            reason,
        )
    # Ten are just enough.
    assert no_loss_year(_earnings([10] * 10)).verdict is GateVerdict.PASSES

    # The fourth of twelve years is gone: eight follow one another to the
    # newest, and the loss before the gap is not read.
    years = _earnings([-3] + [10] * 11)
    del years[3]
    results = gates_of([], [], years, [], [], [], [], [])
    assert [(each.verdict, each.reason) for each in results] == [
        (GateVerdict.NOT_WORKED_OUT, reason)
    ]


def test_gate_10_says_only_what_is_certain_where_a_year_has_no_amount() -> None:
    """Decision 4 of ADR 0156: one sure loss fails; otherwise the gate stays open."""
    missing = "missing in the year to 2025-12-31: net income"

    lost = no_loss_year(_earnings([10] * 4 + [-2] + [10] * 4 + [None]))
    assert (lost.verdict, lost.value) == (GateVerdict.FAILS, "-2")
    assert lost.reason == f"lowest in the year to 2020-12-31; 1 year below zero; {missing}"

    open_ = no_loss_year(_earnings([10] * 8 + [None, None]))
    assert (open_.verdict, open_.value) == (GateVerdict.NOT_WORKED_OUT, "10")
    assert open_.reason == f"lowest in the year to 2016-12-31; {missing}, and in 1 more year"

    nothing = no_loss_year(_earnings([None] * 10))
    assert (nothing.verdict, nothing.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert nothing.reason == f"{missing}, and in 9 more years"


@pytest.mark.parametrize(
    ("cash", "net_income", "verdict", "value"),
    [
        # The three twelve months of the record's example.
        (110, 100, GateVerdict.PASSES, "1.10"),
        (70, 100, GateVerdict.FAILS, "0.70"),
        (80, -50, GateVerdict.FAILS, ""),
        # Exactly on the limit passes, and a ten-thousandth below it fails,
        # though it is written the same: the limit is held as a fraction.
        (90, 100, GateVerdict.PASSES, "0.90"),
        (8_999, 10_000, GateVerdict.FAILS, "0.90"),
        # Cash that went out beside a profit.
        (-20, 100, GateVerdict.FAILS, "-0.20"),
        # No profit: a net income of zero, and a loss with cash that went out.
        (80, 0, GateVerdict.FAILS, ""),
        (-20, -50, GateVerdict.FAILS, ""),
    ],
)
def test_gate_6_passes_where_nine_tenths_of_the_twelve_months_profit_arrived_as_cash(
    cash: int, net_income: int, verdict: GateVerdict, value: str
) -> None:
    """Decisions 1 and 2 of ADR 0158: twelve months without a profit fail, whatever the cash."""
    found = cash_conversion([*_converted([120] * 10), _twelve_months(cash, net_income)])

    assert (found.gate, found.verdict, found.value) == ("cash_conversion", verdict, value)
    span = "the twelve months to 2026-09-30"
    assert found.reason == (span if net_income > 0 else f"no profit in {span}")


def test_gate_6_reads_the_twelve_months_alone_whatever_the_fiscal_years() -> None:
    """Years that converted nothing, or too few of them, do not reach it."""
    poor = cash_conversion([*_converted([10] * 10), _twelve_months(110, 100)])
    young = cash_conversion([*_converted([120] * 2), _twelve_months(110, 100)])
    alone = cash_conversion([_twelve_months(110, 100)])

    for found in (poor, young, alone):
        assert (found.verdict, found.value) == (GateVerdict.PASSES, "1.10")
        assert (found.company, found.number) == ("Alpha", _ALPHA)


def test_gate_6_is_not_worked_out_where_the_twelve_months_or_an_amount_are_missing() -> None:
    """Decision 7 of ADR 0158: it names what is missing, and a loss that is read still fails."""
    none = cash_conversion(_converted([120] * 10))
    no_cash = cash_conversion([*_converted([120] * 10), _twelve_months(None, 100)])
    no_income = cash_conversion([*_converted([120] * 10), _twelve_months(110, None)])
    neither = cash_conversion([*_converted([120] * 10), _twelve_months(None, None)])
    loss = cash_conversion([*_converted([120] * 10), _twelve_months(None, -50)])

    assert (none.verdict, none.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert none.reason == "missing: the twelve months of net income"
    span = "missing in the twelve months to 2026-09-30"
    assert (no_cash.verdict, no_cash.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        f"{span}: operating cash flow",
    )
    assert (no_income.verdict, no_income.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        f"{span}: net income",
    )
    assert neither.reason == f"{span}: operating cash flow, net income"
    # The net income is read and is a loss: the cash is not needed.
    assert (loss.verdict, loss.reason) == (
        GateVerdict.FAILS,
        "no profit in the twelve months to 2026-09-30",
    )


@pytest.mark.parametrize(
    ("cash", "verdict", "value"),
    [
        # The record's example: 0.80, 1.00, 1.20 and seven of 1.10.
        ([80, 100, 120, *[110] * 7], GateVerdict.PASSES, "1.10"),
        # Of ten years, halfway between the fifth and the sixth: 0.90.
        ([80] * 5 + [100] * 5, GateVerdict.PASSES, "0.90"),
        ([80] * 5 + [98] * 5, GateVerdict.FAILS, "0.89"),
        # Four poor years do not move the middle, and six do.
        ([10] * 4 + [110] * 6, GateVerdict.PASSES, "1.10"),
        ([10] * 6 + [110] * 4, GateVerdict.FAILS, "0.10"),
        # Cash that went out in most years.
        ([-30] * 6 + [110] * 4, GateVerdict.FAILS, "-0.30"),
    ],
)
def test_gate_7_passes_where_the_middle_year_of_ten_converted_nine_tenths(
    cash: list[int], verdict: GateVerdict, value: str
) -> None:
    """Decision 3 of ADR 0158 on its small example, whatever the order of the years."""
    for years in (cash, cash[::-1]):
        found = cash_conversion_ten_years(_converted(years))

        assert (found.gate, found.verdict) == ("cash_conversion_ten_years", verdict)
        assert (found.value, found.reason) == (value, "the middle of 10 years")


def test_a_year_without_a_profit_is_left_out_of_gate_7() -> None:
    """Decisions 3 and 4 of ADR 0158: however many, and whatever its cash."""
    one = cash_conversion_ten_years(_converted([110] * 10, net_income=[100] * 9 + [-50]))
    # A year of exactly zero has no conversion either.
    zero = cash_conversion_ten_years(_converted([110] * 10, net_income=[0] + [100] * 9))
    # Four years with a profit are enough: the legacy screen asked for six.
    six = cash_conversion_ten_years(_converted([110] * 10, net_income=[-50] * 6 + [100] * 4))
    last = cash_conversion_ten_years(_converted([110] * 10, net_income=[-50] * 9 + [100]))
    # The years left out do not count as poor ones: the middle is of the rest.
    poor = cash_conversion_ten_years(
        _converted([500] * 6 + [80, 80, 80, 110], net_income=[-50] * 6 + [100] * 4)
    )

    assert (one.verdict, one.value) == (GateVerdict.PASSES, "1.10")
    assert one.reason == "the middle of 9 years; 1 year without a profit left out"
    assert (zero.verdict, zero.reason) == (one.verdict, one.reason)
    assert (six.verdict, six.value) == (GateVerdict.PASSES, "1.10")
    assert six.reason == "the middle of 4 years; 6 years without a profit left out"
    assert last.reason == "the middle of 1 year; 9 years without a profit left out"
    assert (poor.verdict, poor.value) == (GateVerdict.FAILS, "0.80")


def test_gate_7_fails_where_no_year_has_a_profit() -> None:
    """Decision 5 of ADR 0158: nothing is missing, and no profit arrived as cash."""
    found = cash_conversion_ten_years(_converted([110] * 10, net_income=[-50] * 9 + [0]))

    assert (found.verdict, found.value) == (GateVerdict.FAILS, "")
    assert found.reason == "no year with a profit"


def test_gate_7_reads_the_ten_newest_years_only() -> None:
    """Three poor years before the ten do not reach it."""
    found = cash_conversion_ten_years(_converted([10] * 3 + [110] * 10))

    assert (found.verdict, found.value) == (GateVerdict.PASSES, "1.10")
    assert found.reason == "the middle of 10 years"


def test_a_company_with_fewer_than_ten_years_has_no_verdict_of_gate_7() -> None:
    """Decision 6 of ADR 0158: one rule for a young company in every gate that reads years."""
    for cash in ([110] * 9, [10] * 9):
        found = cash_conversion_ten_years(_converted(cash))

        assert (found.verdict, found.value) == (GateVerdict.NOT_WORKED_OUT, "")
        assert found.reason == "young: 9 fiscal years that follow one another, of 10"


def test_gate_7_is_not_worked_out_where_a_year_lacks_an_amount_its_conversion_needs() -> None:
    """Decision 7 of ADR 0158: one year not known can move the middle to either side."""
    cash: list[int | None] = [110] * 10
    cash[7] = None
    one = cash_conversion_ten_years(_converted(cash))
    cash[2] = None
    two = cash_conversion_ten_years(_converted(cash))
    income: list[int | None] = [100] * 10
    income[9] = None
    neither = cash_conversion_ten_years(_converted(cash, net_income=income))
    # A year of a loss needs no cash: it is left out, and nothing is missing.
    income = [100] * 10
    income[7] = income[2] = -50
    left_out = cash_conversion_ten_years(_converted(cash, net_income=income))

    assert (one.verdict, one.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert one.reason == "missing in the year to 2023-12-31: operating cash flow"
    assert two.reason == (
        "missing in the year to 2023-12-31: operating cash flow, and in 1 more year"
    )
    assert neither.reason == "missing in the year to 2025-12-31: net income, and in 2 more years"
    assert (left_out.verdict, left_out.value) == (GateVerdict.PASSES, "1.10")
    assert left_out.reason == "the middle of 8 years; 2 years without a profit left out"


def test_a_year_the_conversions_lack_is_not_counted_over_by_gate_7() -> None:
    """Ten years with a gap are not ten years that follow one another."""
    years = _converted([110] * 11)
    del years[4]

    results = gates_of([], [], [], years, [], [], [], [])

    assert [(each.gate, each.verdict) for each in results] == [
        ("cash_conversion", GateVerdict.NOT_WORKED_OUT),
        ("cash_conversion_ten_years", GateVerdict.NOT_WORKED_OUT),
    ]
    assert results[1].reason == "young: 6 fiscal years that follow one another, of 10"


@pytest.mark.parametrize(
    ("debt", "cash", "earnings", "verdict", "value", "reason"),
    [
        # The record's five companies, A to E.
        (300, 100, 100, GateVerdict.PASSES, "2.00", "the twelve months to 2026-09-30"),
        (400, 100, 100, GateVerdict.FAILS, "3.00", "the twelve months to 2026-09-30"),
        (100, 150, 100, GateVerdict.PASSES, "", "no net debt on 2026-09-30"),
        (300, 100, -20, GateVerdict.FAILS, "", "no earnings in the twelve months to 2026-09-30"),
        (100, 150, -20, GateVerdict.PASSES, "", "no net debt on 2026-09-30"),
        # A company on the limit passes, and one a hundredth above it fails.
        (350, 100, 100, GateVerdict.PASSES, "2.50", "the twelve months to 2026-09-30"),
        (351, 100, 100, GateVerdict.FAILS, "2.51", "the twelve months to 2026-09-30"),
        # Cash that is exactly the debt is no net debt, also with no debt at all.
        (100, 100, -20, GateVerdict.PASSES, "", "no net debt on 2026-09-30"),
        (0, 0, 100, GateVerdict.PASSES, "", "no net debt on 2026-09-30"),
        # Nothing is divided by earnings of zero.
        (300, 100, 0, GateVerdict.FAILS, "", "no earnings in the twelve months to 2026-09-30"),
    ],
)
def test_gate_8_passes_where_the_net_debt_is_at_most_two_and_a_half_times_the_earnings(
    debt: int, cash: int, earnings: int, verdict: GateVerdict, value: str, reason: str
) -> None:
    """Decisions 1 to 3 of ADR 0160 on its small example: cash at or above debt passes."""
    # A fifth of the earnings is depreciation: the gate reads the two added.
    depreciation = 20
    found = leverage([_levered(debt, cash, earnings - depreciation, depreciation)])

    assert (found.company, found.number, found.gate) == ("Alpha", _ALPHA, "leverage")
    assert (found.verdict, found.value, found.reason) == (verdict, value, reason)


def test_gate_8_adds_the_depreciation_to_an_operating_loss() -> None:
    """A loss smaller than the depreciation leaves earnings to hold the debt against."""
    found = leverage([_levered(300, 100, -50, 150)])

    assert (found.verdict, found.value) == (GateVerdict.PASSES, "2.00")


def test_gate_8_reads_the_newest_twelve_months() -> None:
    """A run's file holds one a company; of two, the newest is the company's."""
    older = _levered(900, 100, 80, 20, year=_NEWEST - 1)
    newest = _levered(300, 100, 80, 20)

    found = leverage([older, newest])

    assert (found.verdict, found.value, found.reason) == (
        GateVerdict.PASSES,
        "2.00",
        "the twelve months to 2026-09-30",
    )


def test_gate_8_is_not_worked_out_where_an_amount_its_verdict_turns_on_is_missing() -> None:
    """Decision 6 of ADR 0160: it names what is missing, and no net debt still passes."""
    no_debt = leverage([_levered(None, 100, 80, 20)])
    no_cash = leverage([_levered(300, None, 80, 20)])
    no_profit = leverage([_levered(300, 100, None, 20)])
    no_depreciation = leverage([_levered(300, 100, 80, None)])
    nothing = leverage([_levered(None, None, None, None)])
    # The two balances are read and the cash covers the debt: the earnings
    # are not needed.
    covered = leverage([_levered(100, 150, None, None)])
    # A loss before depreciation that is read fails only with the
    # depreciation read too: with it the earnings may be above zero.
    loss = leverage([_levered(300, 100, -50, None)])

    span = "missing in the twelve months to 2026-09-30"
    assert (no_debt.verdict, no_debt.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert no_debt.reason == f"{span}: total debt on 2026-09-30"
    assert (no_cash.verdict, no_cash.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        f"{span}: cash on 2026-09-30",
    )
    assert (no_profit.verdict, no_profit.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        f"{span}: operating profit",
    )
    assert (no_depreciation.verdict, no_depreciation.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        f"{span}: depreciation and amortisation",
    )
    assert nothing.reason == (
        f"{span}: total debt on 2026-09-30, cash on 2026-09-30, operating profit, "
        "depreciation and amortisation"
    )
    assert (covered.verdict, covered.reason) == (GateVerdict.PASSES, "no net debt on 2026-09-30")
    assert (loss.verdict, loss.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        f"{span}: depreciation and amortisation",
    )


_SPAN: str = "the twelve months to 2026-09-30"
_SPARED: str = "the interest is not read"


@pytest.mark.parametrize(
    ("debt", "cash", "profit", "depreciation", "interest", "verdict", "value", "reason"),
    [
        # The record's companies A to H. A: a leverage of 0.80 spares the interest.
        (180, 100, 30, 70, 10, GateVerdict.PASSES, "", f"a leverage of 0.80 in {_SPAN}: {_SPARED}"),
        # B and C: a leverage of 2.00, so the cover is read.
        (300, 100, 70, 30, 10, GateVerdict.PASSES, "7.00", _SPAN),
        (300, 100, 30, 70, 10, GateVerdict.FAILS, "3.00", _SPAN),
        # D: its answer on the interest was not kept, so there is no amount.
        (
            300,
            100,
            30,
            70,
            None,
            GateVerdict.NOT_WORKED_OUT,
            "",
            f"missing in {_SPAN}: interest expense",
        ),
        # E and F: no net debt, whatever is earned (the author's choice).
        (100, 150, 30, 70, 10, GateVerdict.PASSES, "", f"no net debt on 2026-09-30: {_SPARED}"),
        (100, 150, -20, 0, 10, GateVerdict.PASSES, "", f"no net debt on 2026-09-30: {_SPARED}"),
        # G: charged no interest, nothing is divided.
        (300, 100, 30, 70, 0, GateVerdict.PASSES, "", f"no interest in {_SPAN}"),
        # H: an operating loss is divided as any profit.
        (300, 100, -20, 120, 10, GateVerdict.FAILS, "-2.00", _SPAN),
        # The two limits are inside: a leverage of exactly 1.5, a cover of exactly 6.
        (250, 100, 30, 70, 10, GateVerdict.PASSES, "", f"a leverage of 1.50 in {_SPAN}: {_SPARED}"),
        (300, 100, 60, 40, 10, GateVerdict.PASSES, "6.00", _SPAN),
        (300, 100, 59, 41, 10, GateVerdict.FAILS, "5.90", _SPAN),
        # Net debt and no earnings (gate 8 fails) spares nothing.
        (300, 100, -40, 20, 10, GateVerdict.FAILS, "-4.00", _SPAN),
    ],
)
def test_gate_9_passes_where_the_company_is_spared_or_earns_six_times_its_interest(
    debt: int,
    cash: int,
    profit: int,
    depreciation: int,
    interest: int | None,
    verdict: GateVerdict,
    value: str,
    reason: str,
) -> None:
    """Decisions 1 to 5 of ADR 0163 on its small example."""
    found = debt_service([_covered(profit, interest)], [_levered(debt, cash, profit, depreciation)])

    assert (found.company, found.number, found.gate) == ("Alpha", _ALPHA, "debt_service")
    assert (found.verdict, found.value, found.reason) == (verdict, value, reason)


def test_gate_9_says_only_what_is_certain_where_the_leverage_is_not_known() -> None:
    """Decision 6 of ADR 0163: six times earned passes; less might have been spared."""
    unknown = [_levered(None, 100, 70, 30)]
    enough = debt_service([_covered(70, 10)], unknown)
    too_little = debt_service([_covered(30, 10)], unknown)
    # A company with no leverage at all, and one whose leverage is of other days.
    none = debt_service([_covered(30, 10)], [])
    other_days = debt_service([_covered(30, 10)], [_levered(100, 150, 30, 70, year=_NEWEST - 1)])
    # No interest, or no amount of it, is said whatever the leverage.
    free = debt_service([_covered(30, 0)], unknown)
    missing = debt_service([_covered(30, None)], unknown)

    assert (enough.verdict, enough.value, enough.reason) == (GateVerdict.PASSES, "7.00", _SPAN)
    assert (too_little.verdict, too_little.value, too_little.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        "3.00",
        f"missing in {_SPAN}: total debt on 2026-09-30",
    )
    for found in (none, other_days):
        assert (found.verdict, found.value, found.reason) == (
            GateVerdict.NOT_WORKED_OUT,
            "3.00",
            f"missing in {_SPAN}: the leverage",
        )
    assert (free.verdict, free.reason) == (GateVerdict.PASSES, f"no interest in {_SPAN}")
    assert (missing.verdict, missing.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        f"missing in {_SPAN}: interest expense",
    )


def test_gate_9_needs_no_operating_profit_where_the_company_is_spared() -> None:
    """Cash above the debt is said with nothing else read, as in gate 8."""
    found = debt_service([_covered(None, None)], [_levered(100, 150, None, None)])
    without_profit = debt_service([_covered(None, 10)], [_levered(300, 100, None, 20)])

    assert (found.verdict, found.reason) == (
        GateVerdict.PASSES,
        f"no net debt on 2026-09-30: {_SPARED}",
    )
    assert (without_profit.verdict, without_profit.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        f"missing in {_SPAN}: operating profit",
    )


def test_gate_9_reads_the_newest_twelve_months() -> None:
    """Of two, the newest cover, beside the leverage of the same days."""
    covers = [_covered(10, 10, year=_NEWEST - 1), _covered(70, 10)]
    levered = [_levered(100, 150, 10, 0, year=_NEWEST - 1), _levered(300, 100, 70, 30)]

    found = debt_service(covers, levered)

    assert (found.verdict, found.value, found.reason) == (GateVerdict.PASSES, "7.00", _SPAN)


@pytest.mark.parametrize(
    ("old", "new", "verdict", "value"),
    [
        # The record's companies A, B and C.
        (100, 104, GateVerdict.PASSES, "0.79"),
        (100, 106, GateVerdict.FAILS, "1.17"),
        # Shares bought back: the count fell, and the value is below zero.
        (100, 90, GateVerdict.PASSES, "-2.09"),
        (100, 100, GateVerdict.PASSES, "0.00"),
        # D: exactly 1% a year is at most 1% a year, and one share more is not.
        (100**5, 101**5, GateVerdict.PASSES, "1.00"),
        (100**5, 101**5 + 1, GateVerdict.FAILS, "1.00"),
    ],
)
def test_gate_11_passes_where_the_share_count_grew_by_at_most_one_percent_a_year(
    old: int, new: int, verdict: GateVerdict, value: str
) -> None:
    """Decisions 1, 4 and 6 of ADR 0170: the newest year against the fifth before it."""
    found = share_count_growth(_counts([old, 7, 7, 7, 7, new]))

    assert (found.company, found.number) == ("Alpha", _ALPHA)
    assert (found.gate, found.verdict, found.value, found.reason) == (
        "share_count_growth",
        verdict,
        value,
        "2020-12-31 to 2025-12-31",
    )


def test_gate_11_reads_the_newest_year_and_the_fifth_before_it_alone() -> None:
    """Decision 5 of ADR 0170: not the years between, with or without a count, nor those before."""
    found = share_count_growth(_counts([1, 1, 1, 1, 100, 900, None, 3, 900, 104]))

    assert (found.verdict, found.value) == (GateVerdict.PASSES, "0.79")
    assert found.reason == "2020-12-31 to 2025-12-31"


def test_a_company_with_fewer_than_six_years_has_no_verdict_of_gate_11() -> None:
    """Decision 2 of ADR 0170, the author's standing rule: whatever its counts say."""
    # The record's company E: its count doubled in the years it has.
    young = share_count_growth(_counts([100, 100, 100, 100, 200]))
    assert (young.verdict, young.value, young.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        "",
        "young: 5 fiscal years that follow one another, of 6",
    )
    # Six are just enough.
    assert share_count_growth(_counts([100] * 6)).verdict is GateVerdict.PASSES

    # The fifth of eight years is gone: three follow one another to the
    # newest, and the years before the gap are not counted over.
    years = _counts([100] * 8)
    del years[4]
    results = gates_of([], [], [], [], [], [], [], years)
    assert [(each.gate, each.verdict, each.reason) for each in results] == [
        (
            "share_count_growth",
            GateVerdict.NOT_WORKED_OUT,
            "young: 3 fiscal years that follow one another, of 6",
        )
    ]


def test_gate_11_is_not_worked_out_where_one_of_its_two_years_has_no_count() -> None:
    """Decision 3 of ADR 0170: the year is named, and nothing is divided."""
    span = "2020-12-31 to 2025-12-31"
    older = "the share count in the year to 2020-12-31"
    newer = "the share count in the year to 2025-12-31"

    for counts, missing in (
        ([None, 7, 7, 7, 7, 104], older),
        ([100, 7, 7, 7, 7, None], newer),
        ([None, 7, 7, 7, 7, None], f"{older}, {newer}"),
        # No kept answer holds a count of zero or below (ADR 0168): a file
        # that does has no count to divide by.
        ([0, 7, 7, 7, 7, 104], older),
        ([100, 7, 7, 7, 7, -4], newer),
    ):
        found = share_count_growth(_counts(counts))
        assert (found.verdict, found.value, found.reason) == (
            GateVerdict.NOT_WORKED_OUT,
            "",
            f"{span}; missing: {missing}",
        )


def test_the_growth_a_year_is_written_with_two_decimals_and_its_sign() -> None:
    """The fifth root in decimals, rounded half to even: the writing alone reads it."""
    assert yearly_growth(Fraction(104, 100), 5) == "0.79"
    assert yearly_growth(Fraction(90, 100), 5) == "-2.09"
    assert yearly_growth(Fraction(1), 5) == "0.00"
    # Twice as many shares in one year, and in five.
    assert yearly_growth(Fraction(2), 1) == "100.00"
    assert yearly_growth(Fraction(2), 5) == "14.87"
    # A count far larger than any company's: nothing is lost to a float.
    assert yearly_growth(Fraction(101**5 * 10**30, 100**5 * 10**30), 5) == "1.00"


# Numbers of shares, from a handful to more than any company counts.
_COUNTS: st.SearchStrategy[int] = st.integers(min_value=1, max_value=10**13)


@given(old=_COUNTS, new=_COUNTS, more=st.integers(min_value=0, max_value=10**13))
def test_more_shares_in_the_newest_year_never_turn_a_fail_of_gate_11_into_a_pass(
    old: int, new: int, more: int
) -> None:
    """A count that grew further did not grow less."""
    if share_count_growth(_counts([old, 7, 7, 7, 7, new])).verdict is GateVerdict.FAILS:
        grown = share_count_growth(_counts([old, 7, 7, 7, 7, new + more]))
        assert grown.verdict is GateVerdict.FAILS


@given(old=_COUNTS, new=_COUNTS, times=st.integers(min_value=1, max_value=1_000_000))
def test_a_split_of_both_years_does_not_change_gate_11(old: int, new: int, times: int) -> None:
    """Both counts on another basis (ADR 0169): the same verdict and the same value."""
    found = share_count_growth(_counts([old, 7, 7, 7, 7, new]))
    split = share_count_growth(_counts([old * times, 7, 7, 7, 7, new * times]))

    assert (split.verdict, split.value) == (found.verdict, found.value)


@given(old=_COUNTS, new=_COUNTS)
def test_gate_11_passes_exactly_where_the_count_is_within_the_limits_fifth_power(
    old: int, new: int
) -> None:
    """Whole numbers alone: new times 100 to the fifth against old times 101 to the fifth."""
    found = share_count_growth(_counts([old, 7, 7, 7, 7, new]))

    within = new * 100**5 <= old * 101**5
    assert found.verdict is (GateVerdict.PASSES if within else GateVerdict.FAILS)


def _period(company: str, number: str, kind: str, year: int, amount: str) -> list[str]:
    """One row of a file of periods: a calendar year of a company, or its last quarter."""
    first = f"{year}-01-01" if kind == FISCAL_YEAR else f"{year}-10-01"
    state = "read" if amount else "not_stated"
    return [company, number, kind, first, f"{year}-12-31", state, "", amount, "", "", ""]


def _net_income_file(run: Path, rows: Sequence[Sequence[str]], keep: Callable[..., None]) -> None:
    """Write a run's file of net income, every answer in it kept."""
    write_csv(days_file(run, "net_income"), PERIODS_HEADER, rows, Poc2Error)
    keep(run)


def test_the_fiscal_years_of_net_income_are_read_from_a_runs_file(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """The companies as they first come in, a company's years the oldest first, no quarter."""
    _net_income_file(
        tmp_path,
        [
            _period("Beta", _BETA, FISCAL_YEAR, 2025, "7"),
            _period("Alpha", _ALPHA, QUARTER, 2025, "2"),
            _period("Alpha", _ALPHA, FISCAL_YEAR, 2025, "-4"),
            _period("Beta", _BETA, FISCAL_YEAR, 2024, ""),
            _period("Alpha", _ALPHA, FISCAL_YEAR, 2024, "3"),
        ],
        keep_answers,
    )

    years = net_income_of_run(tmp_path)

    assert [(each.company, each.last_day, each.amount) for each in years] == [
        ("Beta", date(2024, 12, 31), None),
        ("Beta", date(2025, 12, 31), 7),
        ("Alpha", date(2024, 12, 31), 3),
        ("Alpha", date(2025, 12, 31), -4),
    ]
    assert all(each.period == FISCAL_YEAR for each in years)
    assert years[0].first_day == date(2024, 1, 1)


def test_a_run_gate_10_cannot_read_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """No file, no fiscal year in it, or one fiscal year of a company twice."""
    with pytest.raises(Poc2Error):
        net_income_of_run(tmp_path / "nowhere")

    quarters = tmp_path / "quarters"
    _net_income_file(quarters, [_period("Alpha", _ALPHA, QUARTER, 2025, "2")], keep_answers)
    with pytest.raises(Poc2Error, match="has no fiscal year of net income"):
        net_income_of_run(quarters)

    twice = tmp_path / "twice"
    _net_income_file(
        twice,
        [
            _period("Alpha", _ALPHA, FISCAL_YEAR, 2025, "2"),
            _period("Alpha", _ALPHA, FISCAL_YEAR, 2025, "3"),
        ],
        keep_answers,
    )
    with pytest.raises(Poc2Error, match="the net income of Alpha has the fiscal year"):
        net_income_of_run(twice)


def _share_count_file(run: Path, rows: Sequence[Sequence[str]], keep: Callable[..., None]) -> None:
    """Write a run's file of the share count, and say how its conversations ended."""
    write_csv(days_file(run, "diluted_shares_average"), PERIODS_HEADER, rows, Poc2Error)
    keep(run)


def test_the_fiscal_years_of_the_share_count_are_read_from_a_runs_file(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """As those of net income: a company's years the oldest first, and no quarter."""
    _share_count_file(
        tmp_path,
        [
            _period("Beta", _BETA, FISCAL_YEAR, 2025, "700"),
            _period("Alpha", _ALPHA, QUARTER, 2025, "205"),
            _period("Alpha", _ALPHA, FISCAL_YEAR, 2025, "204"),
            _period("Alpha", _ALPHA, FISCAL_YEAR, 2024, "200"),
        ],
        keep_answers,
    )

    years = share_count_of_run(tmp_path)

    assert [(each.company, each.last_day, each.amount) for each in years] == [
        ("Beta", date(2025, 12, 31), 700),
        ("Alpha", date(2024, 12, 31), 200),
        ("Alpha", date(2025, 12, 31), 204),
    ]
    assert all(each.period == FISCAL_YEAR for each in years)


def test_gate_11_reads_no_count_of_an_answer_that_was_not_kept(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """ADR 0162: a refused answer's counts stay in the file, and the gate meets none."""
    rows = [
        _period(company, number, FISCAL_YEAR, year, str(100 + year - 2020))
        for company, number in (("Alpha", _ALPHA), ("Beta", _BETA))
        for year in range(2020, 2026)
    ]
    write_csv(days_file(tmp_path, "diluted_shares_average"), PERIODS_HEADER, rows, Poc2Error)
    keep_answers(tmp_path, {("diluted_shares_average", _ALPHA): "refused"})

    results = gates_of([], [], [], [], [], [], [], share_count_of_run(tmp_path))

    assert [(each.company, each.verdict, each.value, each.reason) for each in results] == [
        (
            "Alpha",
            GateVerdict.NOT_WORKED_OUT,
            "",
            "2020-12-31 to 2025-12-31; missing: the share count in the year to 2020-12-31, "
            "the share count in the year to 2025-12-31",
        ),
        # 105 over 100.
        ("Beta", GateVerdict.PASSES, "0.98", "2020-12-31 to 2025-12-31"),
    ]


def test_a_run_gate_11_cannot_read_is_refused(
    tmp_path: Path, keep_answers: Callable[..., None]
) -> None:
    """No file, no fiscal year in it, or one fiscal year of a company twice."""
    with pytest.raises(Poc2Error):
        share_count_of_run(tmp_path / "nowhere")

    quarters = tmp_path / "quarters"
    _share_count_file(quarters, [_period("Alpha", _ALPHA, QUARTER, 2025, "205")], keep_answers)
    with pytest.raises(Poc2Error, match="has no fiscal year of share count"):
        share_count_of_run(quarters)

    twice = tmp_path / "twice"
    _share_count_file(
        twice,
        [
            _period("Alpha", _ALPHA, FISCAL_YEAR, 2025, "204"),
            _period("Alpha", _ALPHA, FISCAL_YEAR, 2025, "205"),
        ],
        keep_answers,
    )
    with pytest.raises(Poc2Error, match="the share count of Alpha has the fiscal year"):
        share_count_of_run(twice)


# Amounts of either sign, small enough to read in a failing example.
_AMOUNTS: st.SearchStrategy[int] = st.integers(min_value=-(10**9), max_value=10**9)


@st.composite
def _companies(draw: st.DrawFn) -> list[YearReturn]:
    """Ten years of one company, every figure of every year with an amount."""
    years = _company(
        draw(st.lists(_AMOUNTS, min_size=10, max_size=10)),
        capital=draw(st.lists(_AMOUNTS, min_size=11, max_size=11)),
    )
    taxes = draw(st.lists(st.tuples(_AMOUNTS, _AMOUNTS), min_size=10, max_size=10))
    return [
        replace(year, pretax_income=pretax, income_tax=tax)
        for year, (pretax, tax) in zip(years, taxes, strict=True)
    ]


def _scaled(capital: Capital | None, times: int) -> Capital:
    """The same capital in a smaller unit: a made-up company holds it as debt alone."""
    assert capital is not None and capital.debt is not None
    return replace(capital, debt=capital.debt * times)


def _times(years: Sequence[YearReturn], times: int) -> list[YearReturn]:
    """The same years with every amount in a smaller unit."""
    scaled: list[YearReturn] = []
    for year in years:
        assert year.operating_profit is not None
        assert year.pretax_income is not None and year.income_tax is not None
        scaled.append(
            replace(
                year,
                operating_profit=year.operating_profit * times,
                pretax_income=year.pretax_income * times,
                income_tax=year.income_tax * times,
                opening=_scaled(year.opening, times),
                closing=_scaled(year.closing, times),
            )
        )
    return scaled


def _verdicts(results: Sequence[GateResult]) -> list[tuple[str, GateVerdict, str]]:
    """What the gates came to, without the companies' names."""
    return [(each.gate, each.verdict, each.value) for each in results]


@given(years=_companies(), times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_a_gate(
    years: list[YearReturn], times: int
) -> None:
    """Dollars or thousands of them: every verdict and every value is the same."""
    assert _verdicts(return_gates(_times(years, times))) == _verdicts(return_gates(years))


@given(
    years=_companies(),
    place=st.integers(min_value=0, max_value=9),
    more=st.integers(min_value=0, max_value=10**9),
)
def test_a_higher_profit_in_one_year_never_takes_a_pass_of_gates_1_and_2_away(
    years: list[YearReturn], place: int, more: int
) -> None:
    """A year that earned more has a higher return, and a profit on no capital clears."""
    profit = years[place].operating_profit
    assert profit is not None
    better = [*years]
    better[place] = replace(years[place], operating_profit=profit + more)

    for gate in (years_above, worst_year):
        if gate(years).verdict is GateVerdict.PASSES:
            assert gate(better).verdict is GateVerdict.PASSES


@given(years=_companies())
def test_gate_13_never_passes_on_a_profit_that_did_not_rise(years: list[YearReturn]) -> None:
    """Whatever the capital did: a pass needs more profit after tax than five years before."""
    old, new = years[-6].after_tax, years[-1].after_tax
    assert old is not None and new is not None

    found = added_capital(years)

    assert found.verdict is not GateVerdict.NOT_WORKED_OUT
    if new <= old:
        assert found.verdict is GateVerdict.FAILS
    if found.verdict is GateVerdict.PASSES and found.value:
        # A ratio that passed is at the limit or above, to the hundredth.
        assert Fraction(found.value) >= ADDED * 100 - Fraction(1, 200)


@st.composite
def _earners(draw: st.DrawFn) -> list[FigureRow]:
    """Ten years of one company, each with a net income of either sign."""
    return _earnings(draw(st.lists(_AMOUNTS, min_size=10, max_size=10)))


def _net_income(year: FigureRow) -> int:
    """The net income of a made-up year, which has one."""
    assert year.amount is not None
    return year.amount


@given(years=_earners())
def test_gate_10_passes_only_where_every_year_is_at_zero_or_above(years: list[FigureRow]) -> None:
    """The rule in whole numbers, and the value is the lowest of the ten."""
    found = no_loss_year(years)
    amounts = [_net_income(year) for year in years]

    assert found.verdict is not GateVerdict.NOT_WORKED_OUT
    assert (found.verdict is GateVerdict.PASSES) == all(amount >= 0 for amount in amounts)
    assert found.value == str(min(amounts))


@given(years=_earners(), times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_gate_10(
    years: list[FigureRow], times: int
) -> None:
    """Dollars or thousands of them: the same verdict and reason, the value in the unit."""
    found = no_loss_year(years)
    scaled = no_loss_year([replace(year, amount=_net_income(year) * times) for year in years])

    assert (scaled.verdict, scaled.reason) == (found.verdict, found.reason)
    assert int(scaled.value) == int(found.value) * times


@given(
    years=_earners(),
    place=st.integers(min_value=0, max_value=9),
    more=st.integers(min_value=0, max_value=10**9),
)
def test_a_higher_net_income_in_one_year_never_takes_a_pass_of_gate_10_away(
    years: list[FigureRow], place: int, more: int
) -> None:
    """A year that earned more is no nearer a loss."""
    better = [*years]
    better[place] = replace(years[place], amount=_net_income(years[place]) + more)

    if no_loss_year(years).verdict is GateVerdict.PASSES:
        assert no_loss_year(better).verdict is GateVerdict.PASSES


@st.composite
def _converters(draw: st.DrawFn) -> list[Conversion]:
    """Ten years and the twelve months of one company, each amount of either sign."""
    cash = draw(st.lists(_AMOUNTS, min_size=10, max_size=10))
    earned = draw(st.lists(_AMOUNTS, min_size=10, max_size=10))
    return [
        *_converted(cash, net_income=earned),
        _twelve_months(draw(_AMOUNTS), draw(_AMOUNTS)),
    ]


def _cash_and_income(period: Conversion) -> tuple[int, int]:
    """The two figures of a made-up period, which has both."""
    assert period.operating_cash_flow is not None and period.net_income is not None
    return period.operating_cash_flow, period.net_income


def _cash_gates(periods: Sequence[Conversion]) -> list[GateResult]:
    """Gates 6 and 7 of a made-up company."""
    years = [period for period in periods if period.period == FISCAL_YEAR]
    return [cash_conversion(periods), cash_conversion_ten_years(years)]


@given(periods=_converters())
def test_gate_6_passes_only_where_a_profit_came_with_nine_tenths_of_it_in_cash(
    periods: list[Conversion],
) -> None:
    """The rule in whole numbers: ten times the cash is at least nine times the profit."""
    cash, earned = _cash_and_income(periods[-1])
    found = cash_conversion(periods)

    assert found.verdict is not GateVerdict.NOT_WORKED_OUT
    assert (found.verdict is GateVerdict.PASSES) == (earned > 0 and 10 * cash >= 9 * earned)


@given(periods=_converters())
def test_gate_7_lies_between_the_poorest_and_the_best_year_that_has_a_profit(
    periods: list[Conversion],
) -> None:
    """A middle value: all years at the limit or above pass, and all below it fail."""
    ratios = [
        Fraction(cash, earned) for cash, earned in map(_cash_and_income, periods[:-1]) if earned > 0
    ]
    found = cash_conversion_ten_years(periods[:-1])

    assert found.verdict is not GateVerdict.NOT_WORKED_OUT
    if not ratios:
        assert (found.verdict, found.value) == (GateVerdict.FAILS, "")
    elif min(ratios) >= CONVERSION:
        assert found.verdict is GateVerdict.PASSES
    elif max(ratios) < CONVERSION:
        assert found.verdict is GateVerdict.FAILS


@given(periods=_converters(), times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_gates_6_and_7(
    periods: list[Conversion], times: int
) -> None:
    """Dollars or thousands of them: the same verdict, value and reason."""
    scaled = [
        replace(period, operating_cash_flow=cash * times, net_income=earned * times)
        for period, (cash, earned) in zip(periods, map(_cash_and_income, periods), strict=True)
    ]

    assert _verdicts(_cash_gates(scaled)) == _verdicts(_cash_gates(periods))


@given(periods=_converters(), order=st.permutations(range(10)))
def test_which_year_a_conversion_fell_in_does_not_change_gate_7(
    periods: list[Conversion], order: list[int]
) -> None:
    """A middle value does not know the order of the years."""
    years = periods[:-1]
    moved = [
        replace(
            year,
            operating_cash_flow=years[place].operating_cash_flow,
            net_income=years[place].net_income,
        )
        for year, place in zip(years, order, strict=True)
    ]
    found, again = cash_conversion_ten_years(years), cash_conversion_ten_years(moved)

    assert (again.verdict, again.value, again.reason) == (found.verdict, found.value, found.reason)


@given(
    periods=_converters(),
    place=st.integers(min_value=0, max_value=10),
    more=st.integers(min_value=0, max_value=10**9),
)
def test_more_cash_in_one_period_never_takes_a_pass_of_gates_6_and_7_away(
    periods: list[Conversion], place: int, more: int
) -> None:
    """A period that brought in more cash on the same profit converted no less."""
    cash, _ = _cash_and_income(periods[place])
    better = [*periods]
    better[place] = replace(periods[place], operating_cash_flow=cash + more)

    for before, after in zip(_cash_gates(periods), _cash_gates(better), strict=True):
        if before.verdict is GateVerdict.PASSES:
            assert after.verdict is GateVerdict.PASSES


@st.composite
def _borrowers(draw: st.DrawFn) -> Leverage:
    """The twelve months of one company: balances at zero or above, flows of either sign."""
    owed = st.integers(min_value=0, max_value=10**9)
    return _levered(
        draw(owed), draw(owed), draw(_AMOUNTS), draw(st.integers(min_value=0, max_value=10**9))
    )


def _four(period: Leverage) -> tuple[int, int, int, int]:
    """The four figures of made-up twelve months, which have all of them."""
    assert period.debt is not None and period.cash is not None
    assert period.operating_profit is not None and period.depreciation is not None
    return period.debt, period.cash, period.operating_profit, period.depreciation


@given(period=_borrowers())
def test_gate_8_passes_only_without_net_debt_or_with_two_fifths_of_it_earned(
    period: Leverage,
) -> None:
    """The rule in whole numbers: twice the net debt is at most five times the earnings."""
    debt, cash, profit, depreciation = _four(period)
    owed, earned = debt - cash, profit + depreciation
    found = leverage([period])

    assert found.verdict is not GateVerdict.NOT_WORKED_OUT
    assert (found.verdict is GateVerdict.PASSES) == (
        owed <= 0 or (earned > 0 and 2 * owed <= 5 * earned)
    )
    # A value is written only where something was divided.
    assert (found.value != "") == (owed > 0 and earned > 0)


@given(period=_borrowers(), times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_gate_8(period: Leverage, times: int) -> None:
    """Dollars or thousands of them: the same verdict, value and reason."""
    debt, cash, profit, depreciation = _four(period)
    scaled = replace(
        period,
        debt=debt * times,
        cash=cash * times,
        operating_profit=profit * times,
        depreciation=depreciation * times,
    )

    assert _verdicts([leverage([scaled])]) == _verdicts([leverage([period])])


@given(
    period=_borrowers(),
    more_cash=st.integers(min_value=0, max_value=10**9),
    less_debt=st.integers(min_value=0, max_value=10**9),
    more_profit=st.integers(min_value=0, max_value=10**9),
)
def test_more_cash_less_debt_or_more_profit_never_takes_a_pass_of_gate_8_away(
    period: Leverage, more_cash: int, less_debt: int, more_profit: int
) -> None:
    """A company that owes less, holds more or earns more is no more levered."""
    debt, cash, profit, _ = _four(period)
    better = replace(
        period,
        debt=max(debt - less_debt, 0),
        cash=cash + more_cash,
        operating_profit=profit + more_profit,
    )

    if leverage([period]).verdict is GateVerdict.PASSES:
        assert leverage([better]).verdict is GateVerdict.PASSES


@st.composite
def _servicers(draw: st.DrawFn) -> tuple[Leverage, InterestCover]:
    """One company's twelve months: its leverage, and its cover on the same operating profit."""
    levered = draw(_borrowers())
    interest = draw(st.integers(min_value=0, max_value=10**9))
    return levered, _covered(levered.operating_profit, interest)


def _service(levered: Leverage, cover: InterestCover) -> GateResult:
    """Gate 9 of made-up twelve months."""
    return debt_service([cover], [levered])


@given(both=_servicers())
def test_gate_9_passes_only_spared_without_interest_or_with_six_times_it_earned(
    both: tuple[Leverage, InterestCover],
) -> None:
    """The rule in whole numbers, with every amount read: never without a verdict."""
    levered, cover = both
    debt, cash, profit, depreciation = _four(levered)
    assert cover.interest is not None
    owed, earned, interest = debt - cash, profit + depreciation, cover.interest
    spared = owed <= 0 or (earned > 0 and 2 * owed <= 3 * earned)
    found = _service(levered, cover)

    assert found.verdict is not GateVerdict.NOT_WORKED_OUT
    assert (found.verdict is GateVerdict.PASSES) == (
        spared or interest == 0 or profit >= 6 * interest
    )
    # A value is written only where the gate read a cover.
    assert (found.value != "") == (not spared and interest > 0)


@given(both=_servicers(), times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_gate_9(
    both: tuple[Leverage, InterestCover], times: int
) -> None:
    """Dollars or thousands of them: the same verdict, value and reason."""
    levered, cover = both
    debt, cash, profit, depreciation = _four(levered)
    assert cover.interest is not None
    scaled = replace(
        levered,
        debt=debt * times,
        cash=cash * times,
        operating_profit=profit * times,
        depreciation=depreciation * times,
    )
    scaled_cover = replace(cover, operating_profit=profit * times, interest=cover.interest * times)

    assert _verdicts([_service(scaled, scaled_cover)]) == _verdicts([_service(levered, cover)])


@given(
    both=_servicers(),
    more_profit=st.integers(min_value=0, max_value=10**9),
    less_interest=st.integers(min_value=0, max_value=10**9),
    more_cash=st.integers(min_value=0, max_value=10**9),
)
def test_more_profit_more_cash_or_less_interest_never_takes_a_pass_of_gate_9_away(
    both: tuple[Leverage, InterestCover], more_profit: int, less_interest: int, more_cash: int
) -> None:
    """A company that earns more, holds more or is charged less services its debt no worse."""
    levered, cover = both
    _, cash, profit, _ = _four(levered)
    assert cover.interest is not None
    better = replace(levered, cash=cash + more_cash, operating_profit=profit + more_profit)
    better_cover = replace(
        cover,
        operating_profit=profit + more_profit,
        interest=max(cover.interest - less_interest, 0),
    )

    if _service(levered, cover).verdict is GateVerdict.PASSES:
        assert _service(better, better_cover).verdict is GateVerdict.PASSES
