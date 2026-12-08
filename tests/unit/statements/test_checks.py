"""Tests for ``pyvalue.statements.checks``: each check fires, and does not fire.

The cases are defects measured on real statement data: those of ADR 0030
that ADR 0053 kept, the SEC's filings measured for ADR 0053, and the reversed
signs of ADR 0059.

Author: Emre Tezel
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.statements.checks import (
    ABSURD,
    ProfitSum,
    gross_profit_mismatch,
    is_absurd,
    is_impossible,
    is_restated,
    is_scale_outlier,
    is_sign_reversal,
    profit_sum,
    sum_tolerance,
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


@pytest.mark.parametrize(
    ("first", "newest", "reversal"),
    [
        (50 * _MILLION, -50 * _MILLION, True),
        (-50 * _MILLION, 50 * _MILLION, True),
        (50 * _MILLION, 50 * _MILLION, False),
        (50 * _MILLION, -49 * _MILLION, False),
        (0, 0, False),
    ],
)
def test_the_same_amount_with_the_reverse_sign_is_a_sign_reversal(
    first: int, newest: int, reversal: bool
) -> None:
    """Hilton's tax of 2018: +309 in its report for 2018, -309 in its report for 2019."""
    assert is_sign_reversal(first, newest) is reversal


@pytest.mark.parametrize(
    ("coarsest", "parts", "tolerance"),
    [(1, 2, 2), (_MILLION, 2, 1_500_001), (_MILLION, 3, 2_000_001), (1_000, 1, 1_001)],
)
def test_a_sum_of_rounded_amounts_may_be_off_by_half_a_rounding_each(
    coarsest: int, parts: int, tolerance: int
) -> None:
    """The total and each part are off by up to half the rounding, and one unit more."""
    assert sum_tolerance(coarsest, parts) == tolerance


@pytest.mark.parametrize(
    ("pretax", "tax", "net", "way"),
    [
        # As typed: 100 less 30 is 70.
        (100, 30, 70, ProfitSum.AS_TYPED),
        # A tax benefit and a loss, as typed: -100 less -20 is -80.
        (-100, -20, -80, ProfitSum.AS_TYPED),
        # Hilton 2018: tax typed -309 where it is an expense of 309.
        (1078, -309, 769, ProfitSum.TAX_TURNED),
        # Grab 2021: a pretax loss typed as +3,552.
        (3552, 3, -3555, ProfitSum.PRETAX_TURNED),
        # Goldman Sachs, nine months of 2020: net income typed -4,953.
        (6500, 1547, -4953, ProfitSum.NET_TURNED),
        # A discontinued business between the two profits: no way holds.
        (100, 30, 95, None),
        # A tax line of zero: the sum holds as typed and with the tax turned.
        (100, 0, 100, None),
        # No tax and a reversed profit: pretax or net, and nothing says which.
        (-100, 0, 100, None),
    ],
)
def test_the_profit_sum_holds_in_one_way_or_gives_no_word(
    pretax: int, tax: int, net: int, way: ProfitSum | None
) -> None:
    """Pretax income less income tax is net income, as typed or with one sign turned (ADR 0059)."""
    assert profit_sum(pretax, tax, net, tolerance=0) is way


def test_the_profit_sum_holds_within_the_tolerance() -> None:
    """Amounts rounded to millions add up to within their rounding."""
    assert profit_sum(100, 30, 71, tolerance=1) is ProfitSum.AS_TYPED
    assert profit_sum(100, 30, 72, tolerance=1) is None


_AMOUNTS = st.integers(-(10**12), 10**12)


@given(_AMOUNTS, _AMOUNTS)
def test_a_sum_that_holds_as_typed_is_never_read_as_a_turned_sign(pretax: int, tax: int) -> None:
    """Whatever the amounts, a column that adds up speaks for no turned sign."""
    assert profit_sum(pretax, tax, pretax - tax, tolerance=0) in (ProfitSum.AS_TYPED, None)


@given(_AMOUNTS.filter(lambda amount: amount != 0), _AMOUNTS.filter(lambda amount: amount != 0))
def test_a_reversed_tax_is_told_from_every_other_reading(pretax: int, tax: int) -> None:
    """With a profit and a tax that are not zero, a reversed tax sign is read as just that."""
    net = pretax - tax
    assert profit_sum(pretax, -tax, net, tolerance=0) is ProfitSum.TAX_TURNED or net == 0
