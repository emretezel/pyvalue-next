"""Tests for ``pyvalue.poc2.margin_gates``: gates 3, 4 and 5 (ADR 0154, ADR 0167).

Each gate on made-up periods and by properties: the rows of the records'
small examples, the periods a gate reads, the operating margin in the gross
margin's place, and what a gate says where a figure is missing. No test
makes a request.

Author: Emre Tezel
"""

from collections.abc import Collection, Sequence
from dataclasses import replace
from datetime import date
from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.poc2.gate_parts import GateResult, GateVerdict
from pyvalue.poc2.gates import gates_of
from pyvalue.poc2.gross_margin import GrossMargin
from pyvalue.poc2.margin_gates import (
    FLOOR,
    FLOOR_GATE,
    GROSS,
    GROSS_GATE,
    SPREAD,
    STEADY_GATE,
    gross_margin,
    gross_margin_steadiness,
    margin_floor,
    points_of,
    variance_of,
)
from pyvalue.poc2.margins import YearMargin
from pyvalue.poc2.output import FISCAL_YEAR, TWELVE_MONTHS

_ALPHA: str = "0000001001"

# The newest fiscal year of every made-up company.
_NEWEST: int = 2025

# What a reason says where the operating margin stood in for the gross one.
_IN_PLACE: str = "the operating margin is read: no cost of revenue"
_SPAN: str = "the twelve months to 2026-09-30"

# Amounts of either sign, small enough to read in a failing example.
_AMOUNTS: st.SearchStrategy[int] = st.integers(min_value=-(10**9), max_value=10**9)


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


def _years(
    costs: Sequence[int | None],
    *,
    without: Collection[int] = (),
    profits: Sequence[int | None] | None = None,
    revenue: Sequence[int | None] | None = None,
) -> list[GrossMargin]:
    """Alpha's calendar fiscal years that follow one another and end with the newest.

    With a revenue of 100 in every year, a year's gross margin in percent
    is 100 less its cost, and its operating margin its profit.

    Args:
        costs: The cost of revenue of each year, the oldest first; None for
            a year without an amount.
        without: The places of the years answered 'none': no cost of
            revenue can be read, whatever ``costs`` holds there.
        profits: The operating profit of each year; 20 in every year where
            it is not given.
        revenue: The revenue of each year; 100 where it is not given.
    """
    earned = [20] * len(costs) if profits is None else profits
    sold = [100] * len(costs) if revenue is None else revenue
    first = _NEWEST - len(costs) + 1
    return [
        GrossMargin(
            "Alpha",
            _ALPHA,
            FISCAL_YEAR,
            date(first + place, 1, 1),
            date(first + place, 12, 31),
            amount,
            None if place in without else cost,
            place in without,
            profit,
        )
        for place, (cost, profit, amount) in enumerate(zip(costs, earned, sold, strict=True))
    ]


def _twelve(
    cost: int | None,
    profit: int | None = 20,
    *,
    revenue: int | None = 100,
    no_cost: bool = False,
) -> GrossMargin:
    """Alpha's twelve months to the end of September after the newest fiscal year."""
    first, last = date(_NEWEST, 10, 1), date(_NEWEST + 1, 9, 30)
    return GrossMargin(
        "Alpha",
        _ALPHA,
        TWELVE_MONTHS,
        first,
        last,
        revenue,
        None if no_cost else cost,
        no_cost,
        profit,
    )


def test_the_gates_names_and_years_are_the_screens_and_the_limits_the_legacy_screens() -> None:
    """One table names the gates; the limits are those of `docs/qarp-screen.md`."""
    # Gate 3 reads the twelve months, and no fiscal year.
    assert (GROSS_GATE.key, GROSS_GATE.fiscal_years, GROSS_GATE.trailing) == (
        "gross_margin",
        0,
        True,
    )
    assert (STEADY_GATE.key, STEADY_GATE.fiscal_years) == ("gross_margin_steadiness", 10)
    assert (FLOOR_GATE.key, FLOOR_GATE.fiscal_years) == ("operating_margin_floor", 7)
    assert Fraction(35, 100) == GROSS
    assert Fraction(7, 100) == SPREAD
    assert Fraction(5, 100) == FLOOR


@pytest.mark.parametrize(
    ("twelve", "verdict", "value", "reason"),
    [
        # The seven companies of the record's example, A to G.
        (_twelve(60), GateVerdict.PASSES, "40.00", _SPAN),
        (_twelve(70), GateVerdict.FAILS, "30.00", _SPAN),
        (_twelve(None, 40, no_cost=True), GateVerdict.PASSES, "40.00", f"{_SPAN}; {_IN_PLACE}"),
        (_twelve(None, 20, no_cost=True), GateVerdict.FAILS, "20.00", f"{_SPAN}; {_IN_PLACE}"),
        (
            _twelve(None, None, no_cost=True),
            GateVerdict.NOT_WORKED_OUT,
            "",
            f"missing in {_SPAN}: operating profit; {_IN_PLACE}",
        ),
        (_twelve(None), GateVerdict.NOT_WORKED_OUT, "", f"missing in {_SPAN}: cost of revenue"),
        (_twelve(10, -10, revenue=0), GateVerdict.FAILS, "", f"no revenue in {_SPAN}"),
        # Twelve months on the limit clear it.
        (_twelve(65), GateVerdict.PASSES, "35.00", _SPAN),
        # A cost above the revenue is a margin below zero.
        (_twelve(110), GateVerdict.FAILS, "-10.00", _SPAN),
        # A revenue below zero has no margin either, whatever is read.
        (
            _twelve(None, 5, revenue=-10, no_cost=True),
            GateVerdict.FAILS,
            "",
            f"no revenue in {_SPAN}; {_IN_PLACE}",
        ),
        (_twelve(60, revenue=None), GateVerdict.NOT_WORKED_OUT, "", f"missing in {_SPAN}: revenue"),
    ],
)
def test_gate_3_passes_where_the_twelve_months_keep_thirty_five_percent(
    twelve: GrossMargin, verdict: GateVerdict, value: str, reason: str
) -> None:
    """Decisions 1, 4, 7 and 9 of ADR 0167, on the rows of its example."""
    found = gross_margin([*_years([90] * 3), twelve])

    assert (found.company, found.number) == ("Alpha", _ALPHA)
    assert (found.gate, found.verdict, found.value, found.reason) == (
        "gross_margin",
        verdict,
        value,
        reason,
    )


def test_gate_3_never_reads_the_amount_of_a_period_answered_none() -> None:
    """A cost of zero would be a margin of 100%: the gate reads the operating margin."""
    found = gross_margin([_twelve(0, 20, no_cost=True)])

    assert (found.verdict, found.value) == (GateVerdict.FAILS, "20.00")


def test_gate_3_reads_the_newest_twelve_months_alone() -> None:
    """Whatever the fiscal years hold, and an older twelve months too."""
    older = replace(_twelve(90), first_day=date(2024, 10, 1), last_day=date(2025, 9, 30))

    found = gross_margin([*_years([90] * 10), older, _twelve(60)])

    assert (found.verdict, found.value, found.reason) == (GateVerdict.PASSES, "40.00", _SPAN)


def test_gate_3_is_not_worked_out_where_the_twelve_months_could_not_be_made() -> None:
    """The newest fiscal year in their place is not built (ADR 0092)."""
    found = gross_margin(_years([60] * 10))

    assert (found.verdict, found.value, found.reason) == (
        GateVerdict.NOT_WORKED_OUT,
        "",
        "missing: the twelve months of revenue",
    )


@pytest.mark.parametrize(
    ("margins", "spread"),
    [
        # The two rows of the record's example.
        ([38, 40, 42], "1.63"),
        ([30, 40, 50], "8.16"),
        ([40, 40, 40], "0.00"),
        ([40], "0.00"),
    ],
)
def test_the_spread_is_the_populations_standard_deviation_in_points(
    margins: list[int], spread: str
) -> None:
    """Decision 3 of ADR 0167: as the legacy screen's, and not the sample's."""
    assert points_of(variance_of([Fraction(margin, 100) for margin in margins])) == spread


@pytest.mark.parametrize(
    ("costs", "verdict", "value"),
    [
        ([60] * 10, GateVerdict.PASSES, "0.00"),
        # Five years at 33% and five at 47%: exactly on the limit.
        ([67] * 5 + [53] * 5, GateVerdict.PASSES, "7.00"),
        ([68] * 5 + [52] * 5, GateVerdict.FAILS, "8.00"),
        # A margin below zero is a margin: a cost above the revenue.
        ([110, 60, 60, 60, 60, 60, 60, 60, 60, 60], GateVerdict.FAILS, "15.00"),
    ],
)
def test_gate_4_passes_where_ten_years_spread_by_seven_points_or_less(
    costs: list[int], verdict: GateVerdict, value: str
) -> None:
    """Decision 1 of ADR 0167: the spread of the ten yearly gross margins."""
    found = gross_margin_steadiness(_years(costs))

    assert (found.company, found.number) == ("Alpha", _ALPHA)
    assert (found.gate, found.verdict, found.value, found.reason) == (
        "gross_margin_steadiness",
        verdict,
        value,
        "the spread of 10 years",
    )


def test_gate_4_holds_the_limit_exactly_and_not_the_rounded_value() -> None:
    """A spread of 7.0005 points is written as 7.00 and fails."""
    sold = [100_000] * 10

    found = gross_margin_steadiness(_years([67_000] * 5 + [52_999] * 5, revenue=sold))

    assert (found.verdict, found.value) == (GateVerdict.FAILS, "7.00")


def test_gate_4_reads_the_ten_newest_years_only() -> None:
    """Three wild years before the ten do not count."""
    found = gross_margin_steadiness(_years([10, 90, 10] + [60] * 10))

    assert (found.verdict, found.value) == (GateVerdict.PASSES, "0.00")


def test_a_company_with_fewer_than_ten_years_has_no_verdict_of_gate_4() -> None:
    """Decision 8 of ADR 0167; and a year the file lacks is not counted over."""
    young = gross_margin_steadiness(_years([60] * 9))
    assert (young.verdict, young.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert young.reason == "young: 9 fiscal years that follow one another, of 10"

    # The fourth of twelve years is gone: eight follow one another to the newest.
    years = _years([60] * 12)
    del years[3]
    results = gates_of([], [], [], [], [], [], years, [])
    assert [(each.gate, each.reason) for each in results] == [
        ("gross_margin", "missing: the twelve months of revenue"),
        ("gross_margin_steadiness", "young: 8 fiscal years that follow one another, of 10"),
    ]


def test_gate_4_never_mixes_the_two_margins() -> None:
    """Decision 5 of ADR 0167: one year 'none' among the ten, and all ten are read by the other."""
    # The gross margins of the years that have one are wild, and are not read.
    costs = [10, 90] * 5
    profits = [18, 22] * 5

    found = gross_margin_steadiness(_years(costs, without={8, 9}, profits=profits))

    assert (found.verdict, found.value) == (GateVerdict.PASSES, "2.00")
    assert found.reason == (
        f"the spread of 10 years; {_IN_PLACE} in the year to 2025-12-31, and in 1 more year"
    )
    # A 'none' year before the ten does not turn the gate.
    older = gross_margin_steadiness(_years([60] * 11, without={0}))
    assert (older.value, older.reason) == ("0.00", "the spread of 10 years")


def test_gate_4_is_not_worked_out_where_a_year_lacks_an_amount() -> None:
    """Decision 9 of ADR 0167: a spread cannot be told with a year not known."""
    costs: list[int | None] = [60] * 10
    costs[6] = None
    refused = gross_margin_steadiness(_years(costs))
    assert (refused.verdict, refused.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert refused.reason == "missing in the year to 2022-12-31: cost of revenue"

    # Every year 'none', and no operating profit read for the company.
    outside = gross_margin_steadiness(_years([0] * 10, without=set(range(10)), profits=[None] * 10))
    assert (outside.verdict, outside.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert outside.reason == (
        "missing in the year to 2025-12-31: operating profit, and in 9 more years; "
        f"{_IN_PLACE} in the year to 2025-12-31, and in 9 more years"
    )


def test_a_year_without_revenue_fails_gate_4() -> None:
    """Decision 7 of ADR 0167: sure whatever another year lacks."""
    costs: list[int | None] = [60] * 10
    costs[2] = None
    sold: list[int | None] = [100] * 10
    sold[9] = 0

    found = gross_margin_steadiness(_years(costs, revenue=sold))

    assert (found.verdict, found.value) == (GateVerdict.FAILS, "")
    assert found.reason == "no revenue in the year to 2025-12-31"


@pytest.mark.parametrize(
    ("profits", "verdict", "value", "reason"),
    [
        ([10] * 7, GateVerdict.PASSES, "10.00", "lowest in the year to 2019-12-31"),
        # A year on the limit clears it.
        ([10] * 3 + [5] + [10] * 3, GateVerdict.PASSES, "5.00", "lowest in the year to 2022-12-31"),
        ([10] * 6 + [4], GateVerdict.FAILS, "4.00", "lowest in the year to 2025-12-31"),
        # A year of a loss has a margin below zero.
        ([10, -30] + [10] * 5, GateVerdict.FAILS, "-30.00", "lowest in the year to 2020-12-31"),
    ],
)
def test_gate_5_passes_where_every_year_has_a_margin_of_at_least_five_percent(
    profits: list[int], verdict: GateVerdict, value: str, reason: str
) -> None:
    """Decision 1 of ADR 0154: the lowest of the seven yearly margins, at least 5%."""
    found = margin_floor(_margins(profits))

    assert (found.company, found.number) == ("Alpha", _ALPHA)
    assert (found.gate, found.verdict, found.value, found.reason) == (
        "operating_margin_floor",
        verdict,
        value,
        reason,
    )


def test_gate_5_reads_the_seven_newest_years_only() -> None:
    """Three years of a loss before the seven do not count."""
    found = margin_floor(_margins([-30] * 3 + [10] * 7))

    assert (found.verdict, found.value) == (GateVerdict.PASSES, "10.00")
    assert found.reason == "lowest in the year to 2019-12-31"


def test_a_year_without_revenue_fails_gate_5() -> None:
    """Decision 2 of ADR 0154: no margin, and below the limit, whatever the profit."""
    # The record's fourth year: a loss of 20 on a revenue of zero.
    lost = margin_floor(_margins([10] * 6 + [-20], revenue=[100] * 6 + [0]))
    assert (lost.verdict, lost.value) == (GateVerdict.FAILS, "10.00")
    assert lost.reason == "lowest in the year to 2019-12-31; no revenue in the year to 2025-12-31"

    # A revenue below zero, and a profit beside it: still no margin.
    odd = margin_floor(_margins([10] * 5 + [5, 5], revenue=[100] * 5 + [-10, 0]))
    assert (odd.verdict, odd.value) == (GateVerdict.FAILS, "10.00")
    assert odd.reason == (
        "lowest in the year to 2019-12-31; no revenue in the year to 2025-12-31, and in 1 more year"
    )

    # A company that never sold anything has no margin to name.
    never = margin_floor(_margins([-20] * 7, revenue=[0] * 7))
    assert (never.verdict, never.value) == (GateVerdict.FAILS, "")
    assert never.reason == "no revenue in the year to 2025-12-31, and in 6 more years"


def test_a_company_with_fewer_than_seven_years_is_too_young_for_gate_5() -> None:
    """Seven are just enough, and a year the file lacks is not counted over."""
    young = margin_floor(_margins([10] * 6))
    assert (young.verdict, young.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert young.reason == "young: 6 fiscal years that follow one another, of 7"
    assert margin_floor(_margins([10] * 7)).verdict is GateVerdict.PASSES

    # The fourth of ten years is gone: six follow one another to the newest.
    years = _margins([10] * 10)
    del years[3]
    results = gates_of([], years, [], [], [], [], [], [])
    assert [each.reason for each in results] == [
        "young: 6 fiscal years that follow one another, of 7"
    ]


def test_gate_5_says_only_what_is_certain_where_a_figure_is_missing() -> None:
    """One sure year below the limit fails; otherwise a missing year leaves the gate open."""
    missing = "missing in the year to 2025-12-31: revenue"

    below = margin_floor(_margins([10] * 5 + [4, 10], revenue=[100] * 6 + [None]))
    assert (below.verdict, below.value) == (GateVerdict.FAILS, "4.00")
    assert below.reason == f"lowest in the year to 2024-12-31; {missing}"

    # A year without revenue is as sure as a year below the limit.
    unsold = margin_floor(_margins([10] * 5 + [-20, 10], revenue=[100] * 5 + [0, None]))
    assert unsold.verdict is GateVerdict.FAILS
    assert unsold.reason == (
        f"lowest in the year to 2019-12-31; no revenue in the year to 2024-12-31; {missing}"
    )

    open_ = margin_floor(_margins([10] * 6 + [None], revenue=[100] * 5 + [None, 100]))
    assert (open_.verdict, open_.value) == (GateVerdict.NOT_WORKED_OUT, "10.00")
    assert open_.reason == (
        "lowest in the year to 2019-12-31; "
        "missing in the year to 2025-12-31: operating profit, and in 1 more year"
    )

    nothing = margin_floor(_margins([None] * 7))
    assert (nothing.verdict, nothing.value) == (GateVerdict.NOT_WORKED_OUT, "")
    assert nothing.reason == (
        "missing in the year to 2025-12-31: operating profit, and in 6 more years"
    )


@st.composite
def _sellers(draw: st.DrawFn) -> list[YearMargin]:
    """Seven years of one company, each with a profit and a revenue of either sign."""
    return _margins(
        draw(st.lists(_AMOUNTS, min_size=7, max_size=7)),
        revenue=draw(st.lists(_AMOUNTS, min_size=7, max_size=7)),
    )


def _profit_and_revenue(year: YearMargin) -> tuple[int, int]:
    """The two figures of a made-up year, which has both."""
    assert year.operating_profit is not None and year.revenue is not None
    return year.operating_profit, year.revenue


@given(years=_sellers())
def test_gate_5_passes_only_where_every_year_sold_and_kept_a_twentieth(
    years: list[YearMargin],
) -> None:
    """The rule in whole numbers: a revenue above zero, and twenty profits no less than it."""
    found = margin_floor(years)
    figures = [_profit_and_revenue(year) for year in years]

    assert found.verdict is not GateVerdict.NOT_WORKED_OUT
    assert (found.verdict is GateVerdict.PASSES) == all(
        revenue > 0 and 20 * profit >= revenue for profit, revenue in figures
    )
    if found.verdict is GateVerdict.PASSES:
        # A margin that passed is at the limit or above, to the hundredth.
        assert Fraction(found.value) >= FLOOR * 100 - Fraction(1, 200)


@given(years=_sellers(), times=st.integers(min_value=1, max_value=1_000_000))
def test_the_unit_the_amounts_are_in_does_not_change_gate_5(
    years: list[YearMargin], times: int
) -> None:
    """Dollars or thousands of them: the same verdict, value and reason."""
    scaled = [
        replace(year, operating_profit=profit * times, revenue=revenue * times)
        for year, (profit, revenue) in zip(years, map(_profit_and_revenue, years), strict=True)
    ]

    assert margin_floor(scaled) == margin_floor(years)


@given(
    years=_sellers(),
    place=st.integers(min_value=0, max_value=6),
    more=st.integers(min_value=0, max_value=10**9),
)
def test_a_higher_profit_in_one_year_never_takes_a_pass_of_gate_5_away(
    years: list[YearMargin], place: int, more: int
) -> None:
    """A year that earned more on the same revenue has a higher margin."""
    profit, _ = _profit_and_revenue(years[place])
    better = [*years]
    better[place] = replace(years[place], operating_profit=profit + more)

    if margin_floor(years).verdict is GateVerdict.PASSES:
        assert margin_floor(better).verdict is GateVerdict.PASSES


# Revenues above zero and costs at zero or above, as a company that sells
# at a cost has them.
_SOLD: st.SearchStrategy[int] = st.integers(min_value=1, max_value=10**9)
_COSTS: st.SearchStrategy[int] = st.integers(min_value=0, max_value=10**9)


def _verdict(result: GateResult) -> tuple[GateVerdict, str, str]:
    """What a gate came to, without whose it is."""
    return result.verdict, result.value, result.reason


@given(revenue=_AMOUNTS, cost=_COSTS)
def test_gate_3_passes_only_where_thirty_five_hundredths_of_a_revenue_are_kept(
    revenue: int, cost: int
) -> None:
    """The rule in whole numbers: a revenue above zero, and no more than 65% of it spent."""
    found = gross_margin([_twelve(cost, revenue=revenue)])

    assert found.verdict is not GateVerdict.NOT_WORKED_OUT
    assert (found.verdict is GateVerdict.PASSES) == (revenue > 0 and 100 * cost <= 65 * revenue)
    if found.verdict is GateVerdict.PASSES:
        # A margin that passed is at the limit or above, to the hundredth.
        assert Fraction(found.value) >= GROSS * 100 - Fraction(1, 200)


@given(
    revenue=_AMOUNTS,
    cost=_COSTS,
    profit=_AMOUNTS,
    no_cost=st.booleans(),
    times=st.integers(min_value=1, max_value=1_000_000),
)
def test_the_unit_the_amounts_are_in_does_not_change_gate_3(
    revenue: int, cost: int, profit: int, no_cost: bool, times: int
) -> None:
    """Dollars or thousands of them: the same verdict, value and reason."""
    plain = _twelve(cost, profit, revenue=revenue, no_cost=no_cost)
    scaled = _twelve(cost * times, profit * times, revenue=revenue * times, no_cost=no_cost)

    assert gross_margin([scaled]) == gross_margin([plain])


@given(revenue=_SOLD, cost=_COSTS, more=_COSTS)
def test_a_higher_cost_never_gives_gate_3_a_pass(revenue: int, cost: int, more: int) -> None:
    """Whatever is added to the cost of the same revenue lowers the margin."""
    if gross_margin([_twelve(cost + more, revenue=revenue)]).verdict is GateVerdict.PASSES:
        assert gross_margin([_twelve(cost, revenue=revenue)]).verdict is GateVerdict.PASSES


@given(revenue=_SOLD, cost=_COSTS)
def test_ten_years_of_one_margin_have_no_spread(revenue: int, cost: int) -> None:
    """Equal margins spread by nothing, whatever the margin is."""
    found = gross_margin_steadiness(_years([cost] * 10, revenue=[revenue] * 10))

    assert (found.verdict, found.value) == (GateVerdict.PASSES, "0.00")


@given(
    revenue=_SOLD,
    costs=st.lists(_COSTS, min_size=10, max_size=10),
    shift=_COSTS,
)
def test_a_cost_that_rises_by_the_same_amount_in_every_year_does_not_change_gate_4(
    revenue: int, costs: list[int], shift: int
) -> None:
    """On one revenue every margin falls by the same points: the spread is the same."""
    sold = [revenue] * 10
    shifted = [cost + shift for cost in costs]

    assert _verdict(gross_margin_steadiness(_years(shifted, revenue=sold))) == _verdict(
        gross_margin_steadiness(_years(costs, revenue=sold))
    )


@given(
    sold=st.lists(_SOLD, min_size=10, max_size=10),
    costs=st.lists(_COSTS, min_size=10, max_size=10),
    order=st.permutations(range(10)),
    times=st.integers(min_value=1, max_value=1_000_000),
)
def test_neither_the_order_of_the_years_nor_the_unit_changes_gate_4(
    sold: list[int], costs: list[int], order: list[int], times: int
) -> None:
    """A spread is of the ten margins, whichever year each fell in, in any unit."""
    plain = gross_margin_steadiness(_years(costs, revenue=sold))
    moved = gross_margin_steadiness(
        _years(
            [costs[place] * times for place in order],
            revenue=[sold[place] * times for place in order],
        )
    )

    assert _verdict(moved) == _verdict(plain)


@given(
    low=st.integers(min_value=0, max_value=86),
    margins=st.lists(st.integers(min_value=0, max_value=14), min_size=10, max_size=10),
)
def test_margins_within_fourteen_points_of_one_another_always_pass_gate_4(
    low: int, margins: list[int]
) -> None:
    """No ten values spread around their average by more than half their range."""
    found = gross_margin_steadiness(_years([100 - low - margin for margin in margins]))

    assert found.verdict is GateVerdict.PASSES
    assert Fraction(found.value) <= SPREAD * 100
