"""The checks that judge a figure by itself (ADR 0053).

Each check is a small pure function that answers one question about one
figure, one period or neighbouring years: can this amount be true, does it
agree with the figures beside it, did a later report change it much. None of
them knows where a figure came from, so they hold for any source.

What follows from a check is ADR 0053's: an impossible or absurd figure is
left out and reported, a scale outlier and a gross-profit mismatch are stored
and reported, a large restatement is reported. The statements load applies
them (ADR 0055).

Of the checks of ADR 0030, two went: whether the two sides of a balance sheet
agree, which the filing's own sums check, and a zero interest expense beside
debt, which was usually real.

Author: Emre Tezel
"""

from pyvalue.statements.figures import ABOVE_ZERO, NEVER_NEGATIVE, Figure

# A value this large, either way, is an artefact: 10^17 is a hundred times the
# largest total in any currency that was seen when the checks were written.
ABSURD: int = 10**17

# A change of this factor or more between two years is a change of unit.
SCALE_FACTOR: int = 50

# The smallest neighbour a scale check compares with. Tiny figures of a
# company without revenue jump for real.
SCALE_FLOOR: int = 1_000_000

# How far gross profit may be from revenue less cost of revenue, as a share
# of revenue: 1%.
TOLERANCE_PERCENT: int = 1

# How far a later report may move a figure before the change is reported:
# 5% (ADR 0053).
RESTATED_PERCENT: int = 5


def is_impossible(figure: Figure, amount: int) -> bool:
    """Say whether a figure's amount cannot be true.

    A negative amount of a figure that is an amount paid, charged or held
    cannot be; nor can total assets of zero or less.

    Args:
        figure: The figure.
        amount: Its amount, in whole units.
    """
    if figure in ABOVE_ZERO:
        return amount <= 0
    return figure in NEVER_NEGATIVE and amount < 0


def is_absurd(amount: int) -> bool:
    """Say whether an amount is too large, either way, to be a figure."""
    return abs(amount) >= ABSURD


def _apart(one: int, other: int) -> bool:
    """Say whether two positive amounts differ by the scale factor or more."""
    return one >= other * SCALE_FACTOR or other >= one * SCALE_FACTOR


def is_scale_outlier(before: int | None, value: int | None, after: int | None) -> bool:
    """Say whether a year's figure is off in scale from both its neighbours.

    It is when the figure is at least ``SCALE_FACTOR`` times larger or
    smaller than the year before and the year after, while those two are
    within that factor of each other. The three are in the same currency, or
    are share counts; the caller sees to that.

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


def gross_profit_mismatch(revenue: int, cost_of_revenue: int, gross_profit: int) -> bool:
    """Say whether revenue less cost of revenue differs from gross profit.

    The tolerance is 1% of revenue, and at least one unit.
    """
    allowed = abs(revenue) * TOLERANCE_PERCENT // 100
    return abs(revenue - cost_of_revenue - gross_profit) > max(allowed, 1)


def is_restated(first: int, newest: int) -> bool:
    """Say whether a later report moved a figure by more than 5% of its first amount.

    The newer report wins whatever the change (ADR 0050); a change this
    large is reported, so that a step in a history is seen (ADR 0053). A
    first amount of zero is restated by any other amount.
    """
    return abs(newest - first) * 100 > abs(first) * RESTATED_PERCENT
