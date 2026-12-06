"""The checks that judge a figure of a statement by itself (ADR 0030).

Each check is a small pure function that answers one question about one
figure, one row or two neighbouring years: can this amount be true, does it
agree with the figures beside it. None of them knows where a figure came
from, so they hold for any source.

What a check does to a stored row (the row is left out, the figure is left
empty, or the row is stored with a warning) and how a finding is reported is
decided by the load that applies them, with ADR 0030. That load reads the
reported facts of ADR 0041 and is not built yet, so nothing calls these
functions until it is.

Author: Emre Tezel
"""

from collections.abc import Mapping

from pyvalue.statements.figures import Figure

# The figures that cannot be below zero. Capital expenditure, dividends and
# interest are stored as positive amounts going out, so a negative one is an
# error of sign or of scale, never a fact. The schema has the same list as
# constraints (ADR 0029), and a test holds the two together: a row the schema
# refused would stop a whole load.
NOT_NEGATIVE: frozenset[Figure] = frozenset(
    {
        Figure.COST_OF_REVENUE,
        Figure.INTEREST_EXPENSE,
        Figure.CAPITAL_EXPENDITURE,
        Figure.DEPRECIATION_AMORTIZATION,
        Figure.DIVIDENDS_PAID,
        Figure.TOTAL_LIABILITIES,
        Figure.CASH,
        Figure.SHORT_TERM_INVESTMENTS,
        Figure.CASH_AND_SHORT_TERM_INVESTMENTS,
        Figure.SHORT_TERM_DEBT,
        Figure.LONG_TERM_DEBT,
        Figure.TOTAL_DEBT_STATED,
        Figure.LEASE_OBLIGATIONS,
        Figure.CURRENT_ASSETS,
        Figure.CURRENT_LIABILITIES,
        Figure.NONCURRENT_LIABILITIES,
    }
)

# The figures that must be above zero: a company has assets and shares.
ABOVE_ZERO: frozenset[Figure] = frozenset({Figure.TOTAL_ASSETS, Figure.SHARES_OUTSTANDING})

# A value this large, either way, is an artefact: 10^17 is a hundred times the
# largest total in any currency that was seen when the checks were written.
ABSURD: int = 10**17

# A change of this factor or more between two years is a change of unit.
SCALE_FACTOR: int = 50

# The smallest neighbour a scale check compares with. Tiny figures of a
# company without revenue jump for real.
SCALE_FLOOR: int = 1_000_000

# How far apart two figures that should agree may be, as a share of the
# larger one: 1%.
TOLERANCE_PERCENT: int = 1

# The figures that tell whether a balance sheet shows debt.
_DEBT: tuple[Figure, ...] = (
    Figure.SHORT_TERM_DEBT,
    Figure.LONG_TERM_DEBT,
    Figure.TOTAL_DEBT_STATED,
)


def is_impossible(figure: Figure, amount: int) -> bool:
    """Say whether a figure's amount cannot be true.

    Args:
        figure: The figure.
        amount: Its amount, in whole units.
    """
    if figure in ABOVE_ZERO:
        return amount <= 0
    return figure in NOT_NEGATIVE and amount < 0


def is_absurd(amount: int) -> bool:
    """Say whether an amount is too large, either way, to be a figure."""
    return abs(amount) >= ABSURD


def is_zero_interest_with_debt(
    income: Mapping[Figure, int], balance_sheet: Mapping[Figure, int]
) -> bool:
    """Say whether a zero interest expense sits beside debt on the same date.

    Such a zero is odd, but companies' reports show it is more often true
    than not: no interest-bearing debt, interest capitalised, a company with
    no operations yet (7 of 11 cases read on 2026-11-30). So it is a reason
    for a warning, never for emptying the figure: a metric of interest cover
    must decide what it means.

    Args:
        income: The income statement's figures.
        balance_sheet: The figures of the balance sheet of the same date, or
            an empty mapping when there is none.
    """
    return income.get(Figure.INTEREST_EXPENSE) == 0 and any(
        balance_sheet.get(each, 0) > 0 for each in _DEBT
    )


def _apart(one: int, other: int) -> bool:
    """Say whether two positive amounts differ by the scale factor or more."""
    return one >= other * SCALE_FACTOR or other >= one * SCALE_FACTOR


def is_scale_outlier(before: int | None, value: int | None, after: int | None) -> bool:
    """Say whether a year's figure is off in scale from both its neighbours.

    It is when the figure is at least ``SCALE_FACTOR`` times larger or
    smaller than the year before and the year after, while those two are
    within that factor of each other. The three are in the same currency;
    the caller sees to that.

    Args:
        before: The figure of the year before, or ``None``.
        value: The figure of the year.
        after: The figure of the year after, or ``None``.
    """
    if before is None or value is None or after is None:
        return False
    if min(before, after) < SCALE_FLOOR or value <= 0:
        return False
    return _apart(value, before) and _apart(value, after) and not _apart(before, after)


def is_scale_step(before: int | None, value: int | None) -> bool:
    """Say whether a figure moved by the scale factor or more from the year before.

    Both years must be at least ``SCALE_FLOOR``, in the same currency.

    Args:
        before: The figure of the year before, or ``None``.
        value: The figure of the year.
    """
    if before is None or value is None:
        return False
    return min(before, value) >= SCALE_FLOOR and _apart(before, value)


def differ(one: int, other: int) -> bool:
    """Say whether two amounts that should agree differ by more than the tolerance.

    The tolerance is a share of the larger amount, and at least one unit,
    so two zeros, or two amounts a rounding apart, never differ.
    """
    allowed = max(abs(one), abs(other)) * TOLERANCE_PERCENT // 100
    return abs(one - other) > max(allowed, 1)


def gross_profit_mismatch(figures: Mapping[Figure, int]) -> bool:
    """Say whether revenue minus cost of revenue differs from gross profit.

    Only a row that has all three can be compared. The tolerance is a share
    of revenue.
    """
    revenue = figures.get(Figure.REVENUE)
    cost = figures.get(Figure.COST_OF_REVENUE)
    gross = figures.get(Figure.GROSS_PROFIT)
    if revenue is None or cost is None or gross is None:
        return False
    allowed = abs(revenue) * TOLERANCE_PERCENT // 100
    return abs(revenue - cost - gross) > max(allowed, 1)


def balance_sides_differ(total_assets: int | None, liabilities_and_equity: int | None) -> bool:
    """Say whether the two sides of a balance sheet differ.

    The stated total of liabilities and equity is compared, not the sum of
    the two stored figures: minority interest is often not broken out, and
    the sum misses it (ADR 0030).
    """
    if total_assets is None or liabilities_and_equity is None:
        return False
    return differ(total_assets, liabilities_and_equity)
