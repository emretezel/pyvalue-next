"""Gates 3, 4 and 5 of the screen, which read a margin, worked out by code (ADR 0154, ADR 0167).

The two that read the gross margin, revenue less cost of revenue over
revenue (``docs/qarp-screen.md``):

- **Gate 3**, ``gross_margin``: the margin of the newest twelve months is at
  least 35%.
- **Gate 4**, ``gross_margin_steadiness``: the margins of the ten newest
  fiscal years spread around their average by at most 7 points of margin.
  The spread is the population standard deviation, as in the legacy screen.

And the one that reads the operating margin:

- **Gate 5**, ``operating_margin_floor``: every one of the seven newest
  fiscal years has an operating margin of at least 5%.

Three rules are these gates' own:

- **A company that has no cost of revenue is read by its operating margin**
  in gates 3 and 4, against the same limits (ADR 0083): its answer on the
  cost is 'none'. The operating margin is never above the gross margin, so
  the gates are not made easier.
- **A gate never mixes the two margins** (ADR 0100). Where one of the
  periods a gate reads is 'none', it reads the operating margin for every
  one of them: a spread of two measures says nothing. Each gate by itself.
- **A period without revenue has no margin, and is below any limit** (ADR
  0154): a business that sold nothing in a year did not stay profitable in
  it, and did not keep its margin steady.

Gate 4 has no half verdict where a year lacks an amount: a spread cannot be
told with a year not known, which can move it to either side of the limit.

What a year's operating margin is, is ``pyvalue.poc2.margins``; what a
period's gross margin is, ``pyvalue.poc2.gross_margin``. What every gate
shares, a verdict, a young company and the years that follow one another,
is ``pyvalue.poc2.gate_parts``; the gates that read no margin, and the one
place a company's gates are put together, are ``pyvalue.poc2.gates``.

Author: Emre Tezel
"""

from collections.abc import Sequence
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction

from pyvalue.poc.screen import Gate
from pyvalue.poc2.gate_parts import (
    SCREEN,
    GateResult,
    GateVerdict,
    gate_result,
    more,
    no_twelve_months,
    the_year,
    too_young,
)
from pyvalue.poc2.gross_margin import GrossMargin, Measure
from pyvalue.poc2.margins import NoMargin, YearMargin
from pyvalue.poc2.output import TWELVE_MONTHS
from pyvalue.poc2.tax_rate import percent

# Gate 3: the lowest margin the newest twelve months may have. The limits
# of the legacy screen, kept as the reference (``docs/qarp-screen.md``).
GROSS: Fraction = Fraction(35, 100)
# Gate 4: the widest the yearly margins may spread around their average: 7
# points of margin.
SPREAD: Fraction = Fraction(7, 100)
# Gate 5: the lowest operating margin a year may have.
FLOOR: Fraction = Fraction(5, 100)

GROSS_GATE: Gate = SCREEN["gross_margin"]
STEADY_GATE: Gate = SCREEN["gross_margin_steadiness"]
FLOOR_GATE: Gate = SCREEN["operating_margin_floor"]

# What a reason says where the operating margin stood in for the gross one.
_IN_ITS_PLACE: str = "the operating margin is read: no cost of revenue"


def gross_margin(periods: Sequence[GrossMargin]) -> GateResult:
    """Work out gate 3: the margin of the newest twelve months at 35% or above.

    Args:
        periods: One company's periods of revenue with the cost and the
            operating profit beside them (``gross_margin.gross_margins``):
            its fiscal years and, where they could be made, its twelve
            months; at least one period.

    Returns:
        The gate's result. Its value is the margin, where one was divided,
        and the reason names the twelve months by their last day, and says
        where the operating margin was read.
    """
    gate = GROSS_GATE
    newest = [period for period in periods if period.period == TWELVE_MONTHS]
    if not newest:
        return no_twelve_months(gate, periods, "revenue")
    twelve = newest[-1]
    measure = twelve.measure
    span = f"the twelve months to {twelve.last_day.isoformat()}"
    note = f"; {_IN_ITS_PLACE}" if measure is Measure.OPERATING else ""
    found = twelve.margin(measure)
    if found is NoMargin.NO_REVENUE:
        # ADR 0167, decision 7: nothing is divided, as for a year of gate 5.
        return gate_result(gate, periods, GateVerdict.FAILS, "", f"no revenue in {span}{note}")
    if isinstance(found, NoMargin):
        reason = f"missing in {span}: {', '.join(twelve.lacking(measure))}{note}"
        return gate_result(gate, periods, GateVerdict.NOT_WORKED_OUT, "", reason)
    verdict = GateVerdict.PASSES if found >= GROSS else GateVerdict.FAILS
    return gate_result(gate, periods, verdict, percent(found), f"{span}{note}")


def variance_of(margins: Sequence[Fraction]) -> Fraction:
    """Return how far margins spread around their average, squared: the population's variance.

    Args:
        margins: The margins, as exact fractions; at least one.

    Returns:
        The average of the squared distances from the average, exact.
    """
    average = sum(margins, Fraction(0)) / len(margins)
    return sum(((margin - average) ** 2 for margin in margins), Fraction(0)) / len(margins)


def points_of(variance: Fraction) -> str:
    """Write the spread a variance stands for, in points of margin with two decimals.

    A square root is no fraction, so it is taken in decimals, with far more
    digits than are written: the same text on every machine. The verdict
    does not read it: the variance itself is held against the limit.

    Args:
        variance: The variance of margins written as fractions of one, as
            ``variance_of`` gives it.

    Returns:
        The standard deviation in points: `1.63` for margins of 38%, 40%
        and 42%.
    """
    with localcontext() as context:
        context.prec = 50
        spread = (Decimal(variance.numerator) / Decimal(variance.denominator)).sqrt() * 100
        return str(spread.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def gross_margin_steadiness(years: Sequence[GrossMargin]) -> GateResult:
    """Work out gate 4: the margins of the ten newest years spread by 7 points or less.

    Args:
        years: One company's fiscal years that follow one another, the
            oldest first; at least one.

    Returns:
        The gate's result. Its value is the spread in points of margin,
        where every year has a margin, and the reason counts the years,
        says where the operating margin was read, and names a year without
        revenue or without an amount.
    """
    gate = STEADY_GATE
    young = too_young(gate, years)
    if young is not None:
        return young
    read = years[-gate.fiscal_years :]
    # ADR 0100: one measure for all the years of the gate. A gross margin
    # in some years and an operating margin in others would be a spread of
    # two measures.
    without = [year for year in read if year.no_cost]
    measure = Measure.OPERATING if without else Measure.GROSS
    note = f"; {_IN_ITS_PLACE} in {the_year(without[-1])}{more(len(without))}" if without else ""

    found = [(year.margin(measure), year) for year in read]
    unsold = [year for margin, year in found if margin is NoMargin.NO_REVENUE]
    if unsold:
        # ADR 0167, decision 7: sure whatever the other years hold.
        reason = f"no revenue in {the_year(unsold[-1])}{more(len(unsold))}{note}"
        return gate_result(gate, read, GateVerdict.FAILS, "", reason)
    missing = [year for margin, year in found if margin is NoMargin.MISSING]
    if missing:
        # One year not known can move the spread to either side of the
        # limit, so nothing is said (ADR 0167, decision 9).
        lacking = ", ".join(missing[-1].lacking(measure))
        reason = f"missing in {the_year(missing[-1])}: {lacking}{more(len(missing))}{note}"
        return gate_result(gate, read, GateVerdict.NOT_WORKED_OUT, "", reason)
    margins = [margin for margin, _ in found if isinstance(margin, Fraction)]
    variance = variance_of(margins)
    # Held against the limit squared: both are fractions, so a spread of
    # exactly 7 points is told the same on every machine.
    verdict = GateVerdict.PASSES if variance <= SPREAD**2 else GateVerdict.FAILS
    return gate_result(
        gate, read, verdict, points_of(variance), f"the spread of {len(margins)} years{note}"
    )


def margin_floor(years: Sequence[YearMargin]) -> GateResult:
    """Work out gate 5: every one of the seven newest years at a margin of 5% or above.

    Args:
        years: One company's fiscal years that follow one another, the
            oldest first.

    Returns:
        The gate's result. Its value is the lowest margin of the years that
        have one, and the reason names that year, the years without revenue
        and what is missing.
    """
    gate = FLOOR_GATE
    young = too_young(gate, years)
    if young is not None:
        return young
    read = years[-gate.fiscal_years :]
    margins = [(year.verdict, year) for year in read if isinstance(year.verdict, Fraction)]
    # ADR 0154, decision 2: a year without revenue has no margin, and is
    # below any limit. Both its figures are read, so nothing is missing.
    unsold = [year for year in read if year.verdict is NoMargin.NO_REVENUE]
    missing = [year for year in read if year.verdict is NoMargin.MISSING]
    if unsold or any(margin < FLOOR for margin, _ in margins):
        # One year below the limit is enough, whatever the others hold.
        verdict = GateVerdict.FAILS
    elif missing:
        verdict = GateVerdict.NOT_WORKED_OUT
    else:
        verdict = GateVerdict.PASSES

    value = ""
    notes: list[str] = []
    if margins:
        # The oldest of two years with the same margin: the first met.
        lowest, of = min(margins, key=lambda each: each[0])
        value = percent(lowest)
        notes.append(f"lowest in {the_year(of)}")
    if unsold:
        notes.append(f"no revenue in {the_year(unsold[-1])}{more(len(unsold))}")
    if missing:
        lacking = ", ".join(missing[-1].lacking)
        notes.append(f"missing in {the_year(missing[-1])}: {lacking}{more(len(missing))}")
    return gate_result(gate, read, verdict, value, "; ".join(notes))
