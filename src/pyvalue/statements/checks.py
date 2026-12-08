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

Three more are of a sign (ADR 0059): how far a sum of rounded amounts may be
off, in which one way pretax income less income tax gives net income, and
whether a later report gives a figure with the reverse sign.

Author: Emre Tezel
"""

from enum import StrEnum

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


def is_sign_reversal(first: int, newest: int) -> bool:
    """Say whether a later report gives a figure's first amount with the reverse sign.

    No company restates a figure to exactly its negative: one of the two
    reports typed the sign wrong (ADR 0059).
    """
    return first != 0 and newest == -first


def sum_tolerance(coarsest: int, parts: int) -> int:
    """How far a sum may be from its stated total when every amount is rounded.

    Each amount is off by up to half its rounding, the total as well as the
    parts, and one unit more covers a rounding of an odd size.

    Args:
        coarsest: The coarsest rounding among the total and its parts, in
            whole units; 1 for exact amounts.
        parts: How many parts the sum has.
    """
    return coarsest * (parts + 1) // 2 + 1


class ProfitSum(StrEnum):
    """A way pretax income less income tax gives net income (ADR 0059)."""

    AS_TYPED = "as_typed"
    PRETAX_TURNED = "pretax_turned"
    TAX_TURNED = "tax_turned"
    NET_TURNED = "net_turned"


def profit_sum(pretax: int, tax: int, net: int, tolerance: int) -> ProfitSum | None:
    """Say the one way pretax income less income tax gives net income.

    The sum holds as typed in most columns of most reports. Where it holds
    only with the sign of one of the three turned, the report may have typed
    that line with the reverse sign; the caller asks for more evidence,
    because another line between the two profits can make it so by
    coincidence (ADR 0059).

    Args:
        pretax: Pretax income.
        tax: Income tax, an expense when positive.
        net: Net income.
        tolerance: How far the sum may be off and still hold.

    Returns:
        The way the sum holds; None where it holds in no way, as with a
        discontinued business between the two profits, or in more than one,
        as with a tax line of zero.
    """
    ways = [
        way
        for way, computed in (
            (ProfitSum.AS_TYPED, pretax - tax),
            (ProfitSum.PRETAX_TURNED, -pretax - tax),
            (ProfitSum.TAX_TURNED, pretax + tax),
            # Net income typed reversed: pretax less tax gives minus what is typed.
            (ProfitSum.NET_TURNED, tax - pretax),
        )
        if abs(computed - net) <= tolerance
    ]
    return ways[0] if len(ways) == 1 else None
