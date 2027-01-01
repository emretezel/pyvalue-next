"""Gates 1, 2, 6 to 11 and 13 of the screen, and a company's gates put together.

Worked out by code from saved runs, with no conversation (ADR 0150 to 0170).
The gates that read a margin, 3, 4 and 5, are ``pyvalue.poc2.margin_gates``;
what every gate shares, ``pyvalue.poc2.gate_parts``.

The three gates that read the return on capital (``docs/qarp-screen.md``):

- **Gate 1**, ``return_on_capital_years``: seven or more of the ten newest
  fiscal years have a return above 12%.
- **Gate 2**, ``return_on_capital_worst_year``: every one of the ten has a
  return of at least 7%.
- **Gate 13**, ``return_on_added_capital``: the rise in after-tax operating
  profit over five years, divided by the rise in invested capital, is at
  least 12%.

And the two that read the cash conversion, operating cash flow over net
income (ADR 0158):

- **Gate 6**, ``cash_conversion``: the conversion of the newest twelve
  months is at least 0.90. Twelve months without a profit fail it, whatever
  their cash (the author's choice of 2026-12-31): the gate asks whether
  profits arrive as cash, and there is none to arrive.
- **Gate 7**, ``cash_conversion_ten_years``: the middle value of the
  conversions of the ten newest fiscal years is at least 0.90. A year
  without a profit has no conversion and is left out, however many there
  are: gate 10 is where a loss year is judged, on the same ten years. With
  no year left to read, the gate fails.

And the one that reads the leverage, net debt over operating profit plus
depreciation and amortisation (ADR 0160):

- **Gate 8**, ``leverage``: the leverage of the newest twelve months is at
  most 2.5. A company whose cash is at or above its debt passes whatever it
  earns (the author's choice of 2026-12-31): there is no net debt to hold
  against anything. One with net debt and no earnings fails: nothing it
  earned stands against what it owes.

And the one that reads the interest cover, operating profit over interest
expense (ADR 0163):

- **Gate 9**, ``debt_service``: the cover of the newest twelve months is at
  least 6. A company whose leverage is at most 1.5 passes without its
  interest being read, and so does one with no net debt, whatever it earns
  (the author's choice of 2027-01-01): cash covers what it owes. One that
  is charged no interest passes too. Where the leverage is not known, a
  cover at or above the limit still passes, and one below it leaves the
  gate not worked out: the leverage might have spared the company.

And the one that reads net income:

- **Gate 10**, ``no_loss_year``: none of the ten newest fiscal years has a
  net income below zero (ADR 0156). A year of exactly zero is no loss. Net
  income is not worked out of other figures, so the gate reads the fiscal
  years of the run's own file (``net_income_of_run``), and no file of years
  stands between.

And the one that reads the share count:

- **Gate 11**, ``share_count_growth``: the share count of the newest fiscal
  year is at most 1% a year above that of the fifth fiscal year before it
  (ADR 0170; the two years are the author's choice of 2027-01-01). A count
  that fell passes: the gate asks whether the owners' part of the profit is
  kept from leaking away, and shares bought back enlarge it. The count is
  the average diluted one of a fiscal year, on the basis of the company's
  newest report (ADR 0168, ADR 0169), read from the run's own file
  (``share_count_of_run``), as gate 10 reads net income.

What a year's return is, and which tax rate it is taken at, is
``pyvalue.poc2.returns``; what a period's cash conversion is,
``pyvalue.poc2.conversion``; what the leverage of the twelve months is,
``pyvalue.poc2.leverage``; what their interest cover is,
``pyvalue.poc2.interest_cover``.
A figure whose answer was not kept has no amount for any gate (ADR 0162):
the reader of the runs' files sees to it (``output.read_figure_with``), so a
gate meets it as it meets any missing amount.
Three rules are the gates' own:

- **A profitable year on no capital clears both limits** (the author's
  choice of 2026-12-29). A year whose average invested capital is zero or
  below has no return, but a business that earns a profit with no capital of
  its own is what gates 1 and 2 look for. With an operating profit of zero
  or below such a year counts against the company.
- **Capital that did not rise passes gate 13 where the profit rose** (the
  author's choice of the same day): profit that grew with no capital added
  is the best answer to the gate's question, and the ratio itself would be
  negative or without a meaning.
- **A gate says only what is certain.** Where a figure has no amount, gate 1
  still passes on seven sure years and gate 2 still fails on one sure year
  below its limit; otherwise the gate is not worked out, and says what is
  missing. A company with fewer fiscal years than a gate reads is too young
  for it, as in the first trial: also for gate 10 where one of the years it
  has is a loss (the author's choice of 2026-12-31). Gate 7 has no such
  half verdict: a middle value cannot be told with a year not known, so one
  missing year leaves it not worked out.

A gate's name and the fiscal years it reads are the first trial's table
(``pyvalue.poc.screen``), so that they stay in one place. The limits are
with the gates: that table holds none.

Author: Emre Tezel
"""

from collections.abc import Sequence
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from statistics import median

from pyvalue.csv_file import write_csv
from pyvalue.poc.screen import GATES, SPARING_LEVERAGE, Gate
from pyvalue.poc2.conversion import Conversion, NoConversion
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.gate_parts import (
    SCREEN,
    GateResult,
    GateVerdict,
    by_company,
    gate_result,
    more,
    newest_following,
    no_twelve_months,
    the_year,
    too_young,
)
from pyvalue.poc2.gross_margin import GrossMargin
from pyvalue.poc2.interest_cover import InterestCover, NoCover
from pyvalue.poc2.leverage import Leverage, NoLeverage
from pyvalue.poc2.margin_gates import gross_margin, gross_margin_steadiness, margin_floor
from pyvalue.poc2.margins import YearMargin
from pyvalue.poc2.output import (
    FISCAL_YEAR,
    TWELVE_MONTHS,
    FigureRow,
    read_figure_with,
    two_decimals,
)
from pyvalue.poc2.returns import NoReturn, YearReturn
from pyvalue.poc2.tax_rate import fiscal_years, percent
from pyvalue.statements.figures import Figure

# Gate 1: a year counts where its return is above this, and the gate passes
# with this many such years of the ten. The limits of the legacy screen,
# kept as the reference (``docs/qarp-screen.md``).
ABOVE: Fraction = Fraction(12, 100)
YEARS_ABOVE: int = 7
# Gate 2: the lowest return a year may have.
WORST: Fraction = Fraction(7, 100)
# Gates 6 and 7: the least of a company's net income that has to arrive as
# operating cash, in the twelve months and in the middle year of ten.
CONVERSION: Fraction = Fraction(9, 10)
# Gate 8: the most net debt a company may have for each unit it earns in
# twelve months, before interest, tax, depreciation and amortisation.
LEVERAGE: Fraction = Fraction(5, 2)
# Gate 9: the least a company's operating profit of twelve months has to be
# of the interest it was charged in them. The leverage at or below which the
# interest is not read is the first trial's, ``screen.SPARING_LEVERAGE``.
COVER: Fraction = Fraction(6)
# Gate 11: the most a company's share count may grow in a year, over the
# years between the two the gate holds against each other.
GROWTH: Fraction = Fraction(1, 100)
# Gate 13: the lowest return on the capital added.
ADDED: Fraction = Fraction(12, 100)

YEARS_GATE: Gate = SCREEN["return_on_capital_years"]
WORST_GATE: Gate = SCREEN["return_on_capital_worst_year"]
CASH_GATE: Gate = SCREEN["cash_conversion"]
CASH_YEARS_GATE: Gate = SCREEN["cash_conversion_ten_years"]
LEVERAGE_GATE: Gate = SCREEN["leverage"]
DEBT_SERVICE_GATE: Gate = SCREEN["debt_service"]
LOSS_GATE: Gate = SCREEN["no_loss_year"]
GROWTH_GATE: Gate = SCREEN["share_count_growth"]
ADDED_GATE: Gate = SCREEN["return_on_added_capital"]

# Where each gate stands in the screen: a company's gates are written in the
# screen's order, whichever figures each is worked out of.
_PLACE: dict[str, int] = {gate.key: place for place, gate in enumerate(GATES)}

# The file of the gates, in the folder of what code works out of several
# runs (``output.WORKED_FOLDER``).
GATES_FILE: str = "gates.csv"
GATES_HEADER: tuple[str, ...] = ("company", "number", "gate", "verdict", "value", "reason")


def _clears(year: YearReturn, limit: Fraction, *, strictly: bool) -> bool | None:
    """Say whether a year's return clears a limit; None where it cannot be told.

    Args:
        year: The year.
        limit: The limit.
        strictly: Whether the return has to be above the limit (gate 1), not
            only at it (gate 2).
    """
    found = year.verdict
    if isinstance(found, Fraction):
        return found > limit if strictly else found >= limit
    if found is NoReturn.MISSING:
        return None
    # No capital (ADR 0150, decision 2): a profit earned on no capital
    # clears any limit, and a loss clears none. The profit has an amount
    # here: a year without one is missing, not on no capital.
    return year.operating_profit is not None and year.operating_profit > 0


def _notes(years: Sequence[YearReturn]) -> list[str]:
    """Say what a reader of gates 1 and 2 needs to know beside the value.

    The years on no capital, which have no return and still count; and the
    years a figure is missing in, the newest named with what it lacks.
    """
    notes: list[str] = []
    on_none = [year for year in years if year.verdict is NoReturn.NO_CAPITAL]
    earning = [year for year in on_none if year.operating_profit and year.operating_profit > 0]
    losing = [year for year in on_none if year not in earning]
    if earning:
        years_word = "year" if len(earning) == 1 else "years"
        notes.append(
            f"{len(earning)} profitable {years_word} on no capital, counted as clearing the limit"
        )
    if losing:
        notes.append(f"no operating profit on no capital in {the_year(losing[-1])}")
    missing = [year for year in years if year.verdict is NoReturn.MISSING]
    if missing:
        lacking = ", ".join(missing[-1].lacking)
        notes.append(f"missing in {the_year(missing[-1])}: {lacking}{more(len(missing))}")
    return notes


def years_above(years: Sequence[YearReturn]) -> GateResult:
    """Work out gate 1: seven or more of the ten newest years above 12%.

    Args:
        years: One company's fiscal years that follow one another, the
            oldest first.

    Returns:
        The gate's result. Its value is the years above the limit of the
        years read: `9 of 10`.
    """
    gate = YEARS_GATE
    young = too_young(gate, years)
    if young is not None:
        return young
    read = years[-gate.fiscal_years :]
    marks = [_clears(year, ABOVE, strictly=True) for year in read]
    above, unknown = marks.count(True), marks.count(None)
    if above >= YEARS_ABOVE:
        # Sure whatever the years not known hold.
        verdict = GateVerdict.PASSES
    elif above + unknown < YEARS_ABOVE:
        # Sure too: with every year not known above the limit, still too few.
        verdict = GateVerdict.FAILS
    else:
        verdict = GateVerdict.NOT_WORKED_OUT
    return gate_result(gate, read, verdict, f"{above} of {len(read)}", "; ".join(_notes(read)))


def worst_year(years: Sequence[YearReturn]) -> GateResult:
    """Work out gate 2: every one of the ten newest years at 7% or above.

    Args:
        years: One company's fiscal years that follow one another, the
            oldest first.

    Returns:
        The gate's result. Its value is the lowest return of the years that
        have one, and the reason names that year.
    """
    gate = WORST_GATE
    young = too_young(gate, years)
    if young is not None:
        return young
    read = years[-gate.fiscal_years :]
    marks = [_clears(year, WORST, strictly=False) for year in read]
    if False in marks:
        # One year below the limit is enough, whatever the others hold.
        verdict = GateVerdict.FAILS
    elif None in marks:
        verdict = GateVerdict.NOT_WORKED_OUT
    else:
        verdict = GateVerdict.PASSES

    value, notes = "", _notes(read)
    returns = [(year.verdict, year) for year in read if isinstance(year.verdict, Fraction)]
    if returns:
        # The oldest of two years with the same return: the first met.
        lowest, of = min(returns, key=lambda each: each[0])
        value = percent(lowest)
        notes.insert(0, f"lowest in {the_year(of)}")
    return gate_result(gate, read, verdict, value, "; ".join(notes))


def added_capital(years: Sequence[YearReturn]) -> GateResult:
    """Work out gate 13: the return on the capital added in five years.

    The newest fiscal year is held against the fifth before it: the rise in
    after-tax operating profit over the rise in invested capital, at the
    two years' last days.

    Args:
        years: One company's fiscal years that follow one another, the
            oldest first.

    Returns:
        The gate's result. Its value is the ratio, where one was divided.
    """
    gate = ADDED_GATE
    young = too_young(gate, years)
    if young is not None:
        return young
    read = years[-gate.fiscal_years :]
    old, new = read[0], read[-1]
    span = f"{old.last_day.isoformat()} to {new.last_day.isoformat()}"

    def result(verdict: GateVerdict, value: str, note: str) -> GateResult:
        return gate_result(gate, read, verdict, value, f"{span}; {note}" if note else span)

    def missing(lacking: Sequence[str]) -> GateResult:
        return result(GateVerdict.NOT_WORKED_OUT, "", f"missing: {', '.join(lacking)}")

    before, after = old.after_tax, new.after_tax
    if before is None or after is None:
        return missing(
            [f"{name} in {the_year(year)}" for year in (old, new) for name in year.lacking_profit]
        )
    rise = after - before
    if rise <= 0:
        # Sure whatever the capital did: no rise in profit earns nothing on
        # capital that was added, and is no growth on capital that was not.
        return result(GateVerdict.FAILS, "", "the after-tax profit did not rise")
    first, last = old.closing.invested, new.closing.invested
    if first is None or last is None:
        return missing([*old.closing.lacking, *new.closing.lacking])
    added = last - first
    if added <= 0:
        # ADR 0150, decision 3: the profit grew with no capital added.
        return result(GateVerdict.PASSES, "", "the capital did not rise")
    ratio = rise / added
    verdict = GateVerdict.PASSES if ratio >= ADDED else GateVerdict.FAILS
    return result(verdict, percent(ratio), "")


def cash_conversion(periods: Sequence[Conversion]) -> GateResult:
    """Work out gate 6: the cash conversion of the newest twelve months at 0.90 or above.

    Args:
        periods: One company's periods of net income with the cash beside
            them (``conversion.conversions``): its fiscal years and, where
            they could be made, its twelve months; at least one period.

    Returns:
        The gate's result. Its value is the conversion, where one was
        divided, and the reason names the twelve months by their last day.
    """
    gate = CASH_GATE
    newest = [period for period in periods if period.period == TWELVE_MONTHS]
    if not newest:
        return no_twelve_months(gate, periods, "net income")
    twelve = newest[-1]
    span = f"the twelve months to {twelve.last_day.isoformat()}"
    found = twelve.verdict
    if found is NoConversion.NO_PROFIT:
        # ADR 0158, decision 2: nothing is divided, and the cash is not
        # looked at. A profit that is not there did not arrive as cash.
        return gate_result(gate, periods, GateVerdict.FAILS, "", f"no profit in {span}")
    if isinstance(found, NoConversion):
        reason = f"missing in {span}: {', '.join(twelve.lacking)}"
        return gate_result(gate, periods, GateVerdict.NOT_WORKED_OUT, "", reason)
    verdict = GateVerdict.PASSES if found >= CONVERSION else GateVerdict.FAILS
    return gate_result(gate, periods, verdict, two_decimals(found), span)


def cash_conversion_ten_years(years: Sequence[Conversion]) -> GateResult:
    """Work out gate 7: the middle cash conversion of the ten newest years at 0.90 or above.

    Args:
        years: One company's fiscal years that follow one another, the
            oldest first; at least one.

    Returns:
        The gate's result. Its value is the middle value of the years that
        have a profit, and the reason counts them and the years left out.
    """
    gate = CASH_YEARS_GATE
    young = too_young(gate, years)
    if young is not None:
        return young
    read = years[-gate.fiscal_years :]
    found = [(year.verdict, year) for year in read]
    missing = [year for verdict, year in found if verdict is NoConversion.MISSING]
    if missing:
        # One year not known can move the middle value to either side of the
        # limit, so nothing is said (ADR 0158, decision 7).
        lacking = ", ".join(missing[-1].lacking)
        reason = f"missing in {the_year(missing[-1])}: {lacking}{more(len(missing))}"
        return gate_result(gate, read, GateVerdict.NOT_WORKED_OUT, "", reason)
    ratios = [verdict for verdict, _ in found if isinstance(verdict, Fraction)]
    left_out = len(read) - len(ratios)
    if not ratios:
        # ADR 0158, decision 5: every figure is read, and they say that no
        # year had a profit to arrive as cash.
        return gate_result(gate, read, GateVerdict.FAILS, "", "no year with a profit")
    # Of an even number of years, halfway between the two in the middle: a
    # fraction still, so the limit is held exactly.
    middle = median(ratios)
    verdict = GateVerdict.PASSES if middle >= CONVERSION else GateVerdict.FAILS
    reason = f"the middle of {len(ratios)} year{'' if len(ratios) == 1 else 's'}"
    if left_out:
        reason += f"; {left_out} year{'' if left_out == 1 else 's'} without a profit left out"
    return gate_result(gate, read, verdict, two_decimals(middle), reason)


def leverage(periods: Sequence[Leverage]) -> GateResult:
    """Work out gate 8: the leverage of the newest twelve months at 2.5 or below.

    Args:
        periods: One company's twelve months of operating profit with the
            depreciation and the balances beside them
            (``leverage.leverages``), the oldest first; at least one. The
            newest is read.

    Returns:
        The gate's result. Its value is the leverage, where one was
        divided, and the reason names the twelve months by their last day,
        or says that the company has no net debt, or no earnings.
    """
    gate = LEVERAGE_GATE
    twelve = periods[-1]
    span = f"the twelve months to {twelve.last_day.isoformat()}"
    found = twelve.verdict
    if found is NoLeverage.NO_NET_DEBT:
        # ADR 0160, decision 2: nothing is divided, and the earnings are
        # not looked at. A company that owes no more than its cash has no
        # debt to be small or large against them.
        reason = f"no net debt on {twelve.last_day.isoformat()}"
        return gate_result(gate, periods, GateVerdict.PASSES, "", reason)
    if found is NoLeverage.NO_EARNINGS:
        # ADR 0160, decision 3: nothing is divided. A debt that nothing
        # earned stands against is not small.
        return gate_result(gate, periods, GateVerdict.FAILS, "", f"no earnings in {span}")
    if isinstance(found, NoLeverage):
        reason = f"missing in {span}: {', '.join(twelve.lacking)}"
        return gate_result(gate, periods, GateVerdict.NOT_WORKED_OUT, "", reason)
    verdict = GateVerdict.PASSES if found <= LEVERAGE else GateVerdict.FAILS
    return gate_result(gate, periods, verdict, two_decimals(found), span)


def debt_service(periods: Sequence[InterestCover], levered: Sequence[Leverage]) -> GateResult:
    """Work out gate 9: the interest cover of the newest twelve months at 6 or above.

    A company with little or no net debt is spared its interest: the gate
    passes on gate 8's leverage alone, and the cover is not looked at.

    Args:
        periods: One company's twelve months of operating profit with the
            interest expense beside them (``interest_cover.interest_covers``),
            the oldest first; at least one. The newest is read.
        levered: The same company's twelve months with their leverage
            (``leverage.leverages``); empty where it has none. The one of
            the same days as the newest cover is read.

    Returns:
        The gate's result. Its value is the cover, where the gate read one,
        and the reason names the twelve months by their last day, or says
        what spared the company its interest.
    """
    gate = DEBT_SERVICE_GATE
    twelve = periods[-1]
    span = f"the twelve months to {twelve.last_day.isoformat()}"
    # Gate 8's leverage of the same days: another stretch's says nothing of
    # the debt this interest was charged on.
    beside = next(
        (
            each
            for each in reversed(levered)
            if (each.first_day, each.last_day) == (twelve.first_day, twelve.last_day)
        ),
        None,
    )
    owed = None if beside is None else beside.verdict
    if owed is NoLeverage.NO_NET_DEBT:
        # ADR 0163, decision 2: whatever it earns. Cash covers what the
        # company owes, so what the debt costs is not held against it.
        reason = f"no net debt on {twelve.last_day.isoformat()}: the interest is not read"
        return gate_result(gate, periods, GateVerdict.PASSES, "", reason)
    if isinstance(owed, Fraction) and owed <= SPARING_LEVERAGE:
        reason = f"a leverage of {two_decimals(owed)} in {span}: the interest is not read"
        return gate_result(gate, periods, GateVerdict.PASSES, "", reason)

    found = twelve.verdict
    if found is NoCover.NO_INTEREST:
        # Decision 3: nothing is divided. No interest is no debt service.
        return gate_result(gate, periods, GateVerdict.PASSES, "", f"no interest in {span}")
    if isinstance(found, NoCover):
        # Decision 5: a company that owes money and prints no interest, or
        # whose answer on it was not kept (ADR 0162).
        reason = f"missing in {span}: {', '.join(twelve.lacking)}"
        return gate_result(gate, periods, GateVerdict.NOT_WORKED_OUT, "", reason)
    if found >= COVER:
        # Sure whatever the leverage is: spared or not, the gate passes.
        return gate_result(gate, periods, GateVerdict.PASSES, two_decimals(found), span)
    if owed is None or owed is NoLeverage.MISSING:
        # Decision 6: below the limit, and the leverage that might have
        # spared the company is not known.
        lacking = "the leverage" if beside is None else ", ".join(beside.lacking)
        reason = f"missing in {span}: {lacking}"
        return gate_result(gate, periods, GateVerdict.NOT_WORKED_OUT, two_decimals(found), reason)
    # Net debt above one and a half times the earnings, or with no earnings
    # at all (ADR 0160, decision 3), and too little earned for its interest.
    return gate_result(gate, periods, GateVerdict.FAILS, two_decimals(found), span)


def no_loss_year(years: Sequence[FigureRow]) -> GateResult:
    """Work out gate 10: none of the ten newest years with a net income below zero.

    Args:
        years: One company's fiscal years of net income that follow one
            another, the oldest first.

    Returns:
        The gate's result. Its value is the lowest net income of the years
        that have an amount, in whole units, and the reason names that
        year, counts the years below zero and names a year without an
        amount.
    """
    gate = LOSS_GATE
    young = too_young(gate, years)
    if young is not None:
        # ADR 0156, decision 2: also where one of its years is a loss. A
        # young company has one rule in every gate.
        return young
    read = years[-gate.fiscal_years :]
    earned = [(year.amount, year) for year in read if year.amount is not None]
    # Below zero only: a year that closed on exactly nothing lost nothing.
    losses = [year for amount, year in earned if amount < 0]
    missing = [year for year in read if year.amount is None]
    if losses:
        # One loss year is enough, whatever the others hold.
        verdict = GateVerdict.FAILS
    elif missing:
        verdict = GateVerdict.NOT_WORKED_OUT
    else:
        verdict = GateVerdict.PASSES

    value = ""
    notes: list[str] = []
    if earned:
        # The oldest of two years with the same net income: the first met.
        lowest, of = min(earned, key=lambda each: each[0])
        value = str(lowest)
        notes.append(f"lowest in {the_year(of)}")
    if losses:
        notes.append(f"{len(losses)} year{'' if len(losses) == 1 else 's'} below zero")
    if missing:
        notes.append(f"missing in {the_year(missing[-1])}: net income{more(len(missing))}")
    return gate_result(gate, read, verdict, value, "; ".join(notes))


def yearly_growth(ratio: Fraction, years: int) -> str:
    """Write the growth a year that a ratio over some years stands for, in percent.

    A root is no fraction, so it is taken in decimals, with far more digits
    than are written: the same text on every machine. The verdict does not
    read it: the ratio itself is held against the limit's power.

    Args:
        ratio: The newer count over the older one; above zero.
        years: How many years lie between the two.

    Returns:
        The growth a year with two decimals: `0.79` for 104 shares where
        there were 100 five years before, and `-2.09` for 90.
    """
    with localcontext() as context:
        context.prec = 50
        whole = Decimal(ratio.numerator) / Decimal(ratio.denominator)
        # ``ln`` and ``exp`` are rounded correctly at the context's digits,
        # whatever the machine: a power with a fraction as its exponent is.
        a_year = (whole.ln() / years).exp() - 1
        return str((a_year * 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def share_count_growth(years: Sequence[FigureRow]) -> GateResult:
    """Work out gate 11: the share count at most 1% a year above that of five years before.

    The newest fiscal year is held against the fifth before it. The years
    between them are not read: the gate asks where the count came to, not
    how it got there.

    Args:
        years: One company's fiscal years of the share count that follow
            one another, the oldest first; every count on one basis
            (ADR 0169).

    Returns:
        The gate's result. Its value is the growth a year in percent,
        below zero where the count fell, and the reason names the last
        days of the two years, and a year without a count.
    """
    gate = GROWTH_GATE
    young = too_young(gate, years)
    if young is not None:
        return young
    read = years[-gate.fiscal_years :]
    old, new = read[0], read[-1]
    span = f"{old.last_day.isoformat()} to {new.last_day.isoformat()}"
    # A count is above zero wherever an answer is kept (ADR 0168, decision
    # 8). One that is not is no count to divide by, and is met as a year
    # without one, so a file made by hand cannot stop the gates.
    lacking = [
        f"the share count in {the_year(year)}"
        for year in (old, new)
        if year.amount is None or year.amount <= 0
    ]
    # The two tests for None say again what ``lacking`` holds: they tell
    # the type checker that both counts are numbers below.
    if lacking or old.amount is None or new.amount is None:
        reason = f"{span}; missing: {', '.join(lacking)}"
        return gate_result(gate, read, GateVerdict.NOT_WORKED_OUT, "", reason)
    ratio = Fraction(new.amount, old.amount)
    between = len(read) - 1
    # The limit's power, and no root of the ratio: both sides are fractions,
    # so a company exactly at 1% a year passes, and one share more fails.
    verdict = GateVerdict.PASSES if ratio <= (1 + GROWTH) ** between else GateVerdict.FAILS
    return gate_result(gate, read, verdict, yearly_growth(ratio, between), span)


def _fiscal_years_of_run(run: Path, figure: Figure, name: str) -> tuple[FigureRow, ...]:
    """Read the fiscal years of one figure from the file of a saved run.

    For a gate that reads a figure as the run gives it: nothing is joined
    or divided, so the years are the rows of the file.

    Args:
        run: The folder of the run the figure is taken from.
        figure: The figure.
        name: The figure in plain words, for the error.

    Returns:
        One row a fiscal year: the companies in the order they first come
        in, and a company's years the oldest first.

    Raises:
        Poc2Error: If the file cannot be read, holds no fiscal year (a run
            that did not ask for the figure), or has one fiscal year of a
            company twice.
    """
    rows = read_figure_with(run, figure.value, FISCAL_YEAR, name)
    of_company = by_company(tuple(fiscal_years(rows, name).values()))
    return tuple(
        year
        for years in of_company.values()
        for year in sorted(years, key=lambda each: each.last_day)
    )


def net_income_of_run(run: Path) -> tuple[FigureRow, ...]:
    """Read the fiscal years of net income from the file of a saved run.

    Gate 10 reads the figure as the run gives it, with no file of years
    between.

    Args:
        run: The folder of the run net income is taken from.

    Returns:
        One row a fiscal year: the companies in the order they first come
        in, and a company's years the oldest first.

    Raises:
        Poc2Error: If the file cannot be read, holds no fiscal year (a run
            that did not ask for the figure), or has one fiscal year of a
            company twice.
    """
    return _fiscal_years_of_run(run, Figure.NET_INCOME, "net income")


def share_count_of_run(run: Path) -> tuple[FigureRow, ...]:
    """Read the fiscal years of the share count from the file of a saved run.

    Gate 11 reads the figure as the run gives it. A fiscal year's count is
    what a report states for the year, never worked out of its quarters
    (ADR 0168), and the run has put every count on the basis of the
    company's newest report (ADR 0169).

    Args:
        run: The folder of the run the share count is taken from.

    Returns:
        One row a fiscal year: the companies in the order they first come
        in, and a company's years the oldest first.

    Raises:
        Poc2Error: If the file cannot be read, holds no fiscal year (a run
            that did not ask for the figure), or has one fiscal year of a
            company twice.
    """
    return _fiscal_years_of_run(run, Figure.DILUTED_SHARES_AVERAGE, "share count")


def return_gates(years: Sequence[YearReturn]) -> tuple[GateResult, ...]:
    """Work out the three gates of one company that read the return on capital.

    Args:
        years: The company's fiscal years, the oldest first; at least one.

    Returns:
        Gates 1, 2 and 13, in that order.
    """
    following = newest_following(years)
    return (years_above(following), worst_year(following), added_capital(following))


def gates_of(
    returns: Sequence[YearReturn],
    margins: Sequence[YearMargin],
    net_income: Sequence[FigureRow],
    conversions: Sequence[Conversion],
    leverages: Sequence[Leverage],
    covers: Sequence[InterestCover],
    grossed: Sequence[GrossMargin],
    counted: Sequence[FigureRow],
) -> tuple[GateResult, ...]:
    """Work out the gates of every company.

    Args:
        returns: The fiscal years of the companies with their return on
            capital, a company's years the oldest first
            (``returns.year_returns``).
        margins: The same with their operating margin
            (``margins.year_margins``).
        net_income: The same with their net income, as the run's file gives
            them (``net_income_of_run``).
        conversions: The periods of the companies with their cash
            conversion: a company's fiscal years the oldest first, then its
            twelve months (``conversion.conversions``).
        leverages: The twelve months of the companies with their leverage
            (``leverage.leverages``).
        covers: The same with their interest cover
            (``interest_cover.interest_covers``).
        grossed: The periods of the companies with their gross margin: a
            company's fiscal years the oldest first, then its twelve months
            (``gross_margin.gross_margins``).
        counted: The fiscal years of the companies with their share count,
            as the run's file gives them (``share_count_of_run``).

    Returns:
        A company's gates in the order of the screen: 1 to 11 and 13. The
        companies are in the order they first come in: those of the
        returns, then of the margins, then of net income, then of the
        conversions, then of the leverages, then of the covers, then of
        the gross margins, then of the share counts. The share count is a
        run of its own too. The first two and the fifth and sixth are made
        from the periods of operating profit, so a company is in all four
        where its twelve months could be made; net income is a run of its
        own and may hold other companies, and the conversions are made from
        its periods; the gross margins are made from the periods of
        revenue. A company gets the gates that can be worked out of what it
        is in.
    """
    earned, kept, closed = by_company(returns), by_company(margins), by_company(net_income)
    converted, levered = by_company(conversions), by_company(leverages)
    covered, sold, shared = by_company(covers), by_company(grossed), by_company(counted)
    found: list[GateResult] = []
    for number in dict.fromkeys(
        [*earned, *kept, *closed, *converted, *levered, *covered, *sold, *shared]
    ):
        of_company: list[GateResult] = []
        if number in earned:
            of_company.extend(return_gates(earned[number]))
        if number in sold:
            margins_of = sold[number]
            of_company.append(gross_margin(margins_of))
            steady = [period for period in margins_of if period.period == FISCAL_YEAR]
            if steady:
                # Gate 4 reads fiscal years alone, as gate 7 below.
                of_company.append(gross_margin_steadiness(newest_following(steady)))
        if number in kept:
            of_company.append(margin_floor(newest_following(kept[number])))
        if number in closed:
            of_company.append(no_loss_year(newest_following(closed[number])))
        if number in shared:
            of_company.append(share_count_growth(newest_following(shared[number])))
        if number in converted:
            periods = converted[number]
            of_company.append(cash_conversion(periods))
            years = [period for period in periods if period.period == FISCAL_YEAR]
            if years:
                # Gate 7 reads fiscal years alone. A company met only in
                # its twelve months has none to count, and no row.
                of_company.append(cash_conversion_ten_years(newest_following(years)))
        if number in levered:
            of_company.append(leverage(levered[number]))
        elif number in earned:
            # Operating profit has fiscal years here and no twelve months
            # (ADR 0160, decision 6): the gate has nothing to read, and
            # says so, as gate 6 does of net income.
            of_company.append(no_twelve_months(LEVERAGE_GATE, earned[number], "operating profit"))
        if number in covered:
            # Gate 9 is spared by gate 8, so it reads the company's leverage
            # beside its cover; a company met only in the covers has none.
            of_company.append(debt_service(covered[number], levered.get(number, ())))
        elif number in earned:
            # As gate 8 above: fiscal years, and no twelve months to read.
            of_company.append(
                no_twelve_months(DEBT_SERVICE_GATE, earned[number], "operating profit")
            )
        found.extend(sorted(of_company, key=lambda each: _PLACE[each.gate]))
    return tuple(found)


def write_gates(folder: Path, results: Sequence[GateResult]) -> Path:
    """Write the gates into a folder, one row a company and gate.

    Args:
        folder: The folder; it is made where it is missing.
        results: The results, in the order they are written.

    Returns:
        The file.

    Raises:
        Poc2Error: If the file cannot be written.
    """
    path = folder / GATES_FILE
    write_csv(
        path,
        GATES_HEADER,
        [
            [each.company, each.number, each.gate, each.verdict.value, each.value, each.reason]
            for each in results
        ],
        Poc2Error,
    )
    return path
