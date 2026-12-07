"""Tests for ``pyvalue.statements.checks``: each check fires, and does not fire.

The cases are defects measured on real statement data: those of ADR 0030
that ADR 0053 kept, and the SEC's filings measured for ADR 0053.

Author: Emre Tezel
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.statements.checks import (
    ABSURD,
    gross_profit_mismatch,
    is_absurd,
    is_impossible,
    is_restated,
    is_scale_outlier,
)
from pyvalue.statements.figures import ABOVE_ZERO, NEVER_NEGATIVE, Figure

_MILLION: int = 1_000_000


@pytest.mark.parametrize("figure", sorted(NEVER_NEGATIVE))
def test_a_negative_figure_that_cannot_be_negative_is_impossible_and_zero_is_not(
    figure: Figure,
) -> None:
    """Disney's interest expense of -1,973 million in 2023 was a sign typed wrong."""
    assert is_impossible(figure, -1)
    assert not is_impossible(figure, 0)


@pytest.mark.parametrize("figure", sorted(ABOVE_ZERO))
def test_total_assets_and_its_other_side_must_be_above_zero(figure: Figure) -> None:
    """A company has assets."""
    assert is_impossible(figure, 0)
    assert not is_impossible(figure, 1)


@pytest.mark.parametrize(
    "figure",
    [
        Figure.REVENUE,
        Figure.GROSS_PROFIT,
        Figure.OPERATING_INCOME,
        Figure.EBIT,
        Figure.INTEREST_INCOME,
        Figure.NET_INTEREST_EXPENSE,
        Figure.PRETAX_INCOME,
        Figure.INCOME_TAX,
        Figure.NET_INCOME,
        Figure.OPERATING_CASH_FLOW,
        Figure.STOCK_BASED_COMPENSATION,
        Figure.EQUITY,
        Figure.MINORITY_INTEREST,
        Figure.TOTAL_EQUITY,
    ],
)
def test_a_figure_that_can_be_negative_never_is_impossible(figure: Figure) -> None:
    """A loss, an outflow, negative equity in 285 reports, interest income at negative rates."""
    assert not is_impossible(figure, -(10**12))


def test_the_two_lists_do_not_overlap() -> None:
    """A figure is either never negative or above zero."""
    assert NEVER_NEGATIVE.isdisjoint(ABOVE_ZERO)


@pytest.mark.parametrize(
    ("amount", "absurd"), [(ABSURD, True), (-ABSURD, True), (ABSURD - 1, False)]
)
def test_an_amount_of_ten_to_the_seventeen_or_more_is_absurd(amount: int, absurd: bool) -> None:
    """One company's cash-flow rows were once given as 10^18."""
    assert is_absurd(amount) is absurd


@pytest.mark.parametrize(
    ("before", "value", "after", "outlier"),
    [
        # KBC Ancora: total assets in units, then thousands, then units.
        (2_441_801_181, 3_098_302, 3_108_930_196, True),
        (3_815_000, 1_450, 1_501_000, True),
        (100 * _MILLION, 6_000 * _MILLION, 120 * _MILLION, True),
        # A share count a thousand times off between two reports (ADR 0053).
        (2_560 * _MILLION, 2_570_000 * _MILLION, 2_580 * _MILLION, True),
        # A real fall that stays down is a step, not an outlier.
        (5_000 * _MILLION, 50 * _MILLION, 60 * _MILLION, False),
        # Neighbours far apart themselves: no verdict on the middle.
        (_MILLION, 100 * _MILLION, 5_000 * _MILLION, False),
        # A neighbour below the floor: a small company's figures jump for real.
        (999_999, 1, 1_200_000, False),
        (10 * _MILLION, 0, 12 * _MILLION, False),
        (10 * _MILLION, -5, 12 * _MILLION, False),
        (None, 1, 12 * _MILLION, False),
        (10 * _MILLION, None, 12 * _MILLION, False),
        (10 * _MILLION, 1, None, False),
        # Within the factor: not an outlier.
        (10 * _MILLION, 400 * _MILLION, 12 * _MILLION, False),
    ],
)
def test_a_figure_off_in_scale_from_both_neighbours_is_an_outlier(
    before: int | None, value: int | None, after: int | None, outlier: bool
) -> None:
    """Fifty times larger or smaller than the year before and the year after."""
    assert is_scale_outlier(before, value, after) is outlier


@pytest.mark.parametrize(
    ("revenue", "cost", "gross", "mismatch"),
    [
        (1000, 600, 400, False),
        (1000, 600, 409, False),
        (1000, 600, 411, True),
        (0, 0, 0, False),
        (0, 0, 2, True),
    ],
)
def test_gross_profit_must_be_revenue_less_cost_within_one_percent_of_revenue(
    revenue: int, cost: int, gross: int, mismatch: bool
) -> None:
    """Mostly a cost line that leaves out depreciation (ADR 0053)."""
    assert gross_profit_mismatch(revenue, cost, gross) is mismatch


@pytest.mark.parametrize(
    ("first", "newest", "restated"),
    [
        # IBM's revenue of 2020: 73,620 million first, 55,179 after Kyndryl.
        (73_620, 55_179, True),
        (100, 105, False),
        (100, 106, True),
        (100, 94, True),
        (-100, -105, False),
        (0, 0, False),
        (0, 1, True),
    ],
)
def test_a_change_of_more_than_five_percent_is_a_restatement_to_report(
    first: int, newest: int, restated: bool
) -> None:
    """The newer report wins whatever the change; above 5% it is reported (ADR 0053)."""
    assert is_restated(first, newest) is restated


@given(st.integers(-(10**15), 10**15))
def test_a_figure_stated_again_unchanged_is_never_restated(amount: int) -> None:
    """The same amount twice is no change."""
    assert not is_restated(amount, amount)
