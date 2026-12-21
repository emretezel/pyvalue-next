"""The second pass: figures no tag states, worked out from other figures (ADR 0049, ADR 0055).

A short, fixed set of rules, the same for every source. Each reads only
figures of the same company and the same period, in one currency; each
applies only where its own figure is absent, so it never overwrites one; and
each marks its result `worked_out`, tracing it to the facts of the figures it
read. The pass runs on the rows, after the newer report has won (ADR 0055).

A figure's amount for a period is its row for that period, or the sum of its
rows that make the period up (ADR 0065). A company that states interest
income only for the year has four quarters of pretax income beside it: no
quarter has every input, the year has, and EBIT is worked out for the year.
The periods are taken from the shortest, so a figure is worked out for the
shortest period that every input's rows add up to.

- `gross_profit`: `revenue` less `cost_of_revenue`.
- `ebit`: `pretax_income` plus `interest_expense` less `interest_income`,
  where all three are there. Where that gives nothing, `pretax_income` plus
  `net_interest_expense`, which is the same figure for a company that prints
  interest as one net line (ADR 0066).
- `total_equity`: `equity` plus `minority_interest`, none where absent. A
  company without minority shareholders prints one equity line, the parent's
  and the group's at once (the author's choice of 2026-12-07, ADR 0056).
- `total_liabilities`: `liabilities_and_equity` less `total_equity` less
  `temporary_equity`, which counts as none where it is absent.
- `equity`: `total_equity` less `minority_interest`, none where absent.
- `total_debt`: `short_term_debt` plus `long_term_debt`, where at least one
  is there.
- `net_income`, `net_income_to_parent`: where only one is there, the other is
  the same amount.

An absent line counts as none only on the balance sheet, whose lines add up
to its totals: interest income a report does not print is not none, so
interest expense alone gives no EBIT. Pretax income gets no rule: net income
plus tax is wrong for a company with a discontinued business.

Author: Emre Tezel
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import date, timedelta

from pyvalue.db import FoundAs
from pyvalue.statements.figures import Figure
from pyvalue.statements.periods import Row

# The figures of one period: what a rule reads.
type Period = Mapping[Figure, Row]

# A rule: the row it makes from the figures of one period, or None.
type Rule = Callable[[Period], Row | None]

_DAY: timedelta = timedelta(days=1)


def _worked(period: Period, value: int, inputs: Iterable[Figure]) -> Row | None:
    """Return a worked-out row from figures of one period, or None if their currencies differ."""
    rows = [period[each] for each in inputs if each in period]
    if len({row.currency for row in rows}) != 1:
        return None
    facts = tuple(dict.fromkeys(fact for row in rows for fact in row.facts))
    first = rows[0]
    return Row(first.first_day, first.last_day, value, first.currency, FoundAs.WORKED_OUT, facts)


def _gross_profit(period: Period) -> Row | None:
    """Gross profit: revenue less cost of revenue."""
    if Figure.REVENUE not in period or Figure.COST_OF_REVENUE not in period:
        return None
    value = period[Figure.REVENUE].value - period[Figure.COST_OF_REVENUE].value
    return _worked(period, value, (Figure.REVENUE, Figure.COST_OF_REVENUE))


# The lines EBIT is worked out from, in its first way. The check of the proof
# of concept asks for the one a company lacks where it prints no operating line
# (ADR 0081), so they are named here once.
EBIT_INPUTS: tuple[Figure, ...] = (
    Figure.PRETAX_INCOME,
    Figure.INTEREST_EXPENSE,
    Figure.INTEREST_INCOME,
)


def _ebit(period: Period) -> Row | None:
    """EBIT: pretax income plus interest expense less interest income, all three there."""
    inputs = EBIT_INPUTS
    if any(each not in period for each in inputs):
        return None
    value = (
        period[Figure.PRETAX_INCOME].value
        + period[Figure.INTEREST_EXPENSE].value
        - period[Figure.INTEREST_INCOME].value
    )
    return _worked(period, value, inputs)


def _ebit_from_net_interest(period: Period) -> Row | None:
    """EBIT of a company that prints interest as one net line: pretax income plus that line.

    Net interest expense is interest expense less interest income, so this
    is the same figure. A net line that is income is a negative expense, and
    is taken off.
    """
    inputs = (Figure.PRETAX_INCOME, Figure.NET_INTEREST_EXPENSE)
    if any(each not in period for each in inputs):
        return None
    value = period[Figure.PRETAX_INCOME].value + period[Figure.NET_INTEREST_EXPENSE].value
    return _worked(period, value, inputs)


def _amount(period: Period, figure: Figure) -> int:
    """A balance-sheet line's amount; an absent line counts as none."""
    row = period.get(figure)
    return 0 if row is None else row.value


def _total_liabilities(period: Period) -> Row | None:
    """Total liabilities: liabilities and equity, less total equity and temporary equity."""
    if Figure.LIABILITIES_AND_EQUITY not in period or Figure.TOTAL_EQUITY not in period:
        return None
    value = (
        period[Figure.LIABILITIES_AND_EQUITY].value
        - period[Figure.TOTAL_EQUITY].value
        - _amount(period, Figure.TEMPORARY_EQUITY)
    )
    inputs = (Figure.LIABILITIES_AND_EQUITY, Figure.TOTAL_EQUITY, Figure.TEMPORARY_EQUITY)
    return _worked(period, value, inputs)


def _total_equity(period: Period) -> Row | None:
    """The group's equity: the parent's, plus minority interest."""
    if Figure.EQUITY not in period:
        return None
    value = period[Figure.EQUITY].value + _amount(period, Figure.MINORITY_INTEREST)
    return _worked(period, value, (Figure.EQUITY, Figure.MINORITY_INTEREST))


def _equity(period: Period) -> Row | None:
    """The parent's equity: total equity less minority interest."""
    if Figure.TOTAL_EQUITY not in period:
        return None
    value = period[Figure.TOTAL_EQUITY].value - _amount(period, Figure.MINORITY_INTEREST)
    return _worked(period, value, (Figure.TOTAL_EQUITY, Figure.MINORITY_INTEREST))


def _total_debt(period: Period) -> Row | None:
    """Total debt: short-term plus long-term debt, where at least one is there."""
    if Figure.SHORT_TERM_DEBT not in period and Figure.LONG_TERM_DEBT not in period:
        return None
    value = _amount(period, Figure.SHORT_TERM_DEBT) + _amount(period, Figure.LONG_TERM_DEBT)
    return _worked(period, value, (Figure.SHORT_TERM_DEBT, Figure.LONG_TERM_DEBT))


def _copy(source: Figure) -> Rule:
    """Return a rule that takes one figure's amount where only it is there."""

    def rule(period: Period) -> Row | None:
        if source not in period:
            return None
        return _worked(period, period[source].value, (source,))

    return rule


# The rules, in the order they run: the figure each makes, and how.
RULES: tuple[tuple[Figure, Rule], ...] = (
    (Figure.GROSS_PROFIT, _gross_profit),
    (Figure.EBIT, _ebit),
    # Before total liabilities, which reads it.
    (Figure.TOTAL_EQUITY, _total_equity),
    (Figure.TOTAL_LIABILITIES, _total_liabilities),
    (Figure.EQUITY, _equity),
    (Figure.TOTAL_DEBT, _total_debt),
    (Figure.NET_INCOME, _copy(Figure.NET_INCOME_TO_PARENT)),
    (Figure.NET_INCOME_TO_PARENT, _copy(Figure.NET_INCOME)),
)

# A figure's second way. It is tried only after the rules above have run over
# every period, so it fills the periods they left and never takes one from
# them: a quarter that has the net interest line does not take the year from
# a company that prints interest income once a year (ADR 0066).
SECOND_WAYS: tuple[tuple[Figure, Rule], ...] = ((Figure.EBIT, _ebit_from_net_interest),)


def work_out(rows: Mapping[Figure, Sequence[Row]]) -> dict[Figure, tuple[Row, ...]]:
    """Work out, period by period, every figure a rule gives and no tag stated.

    The periods are those of the company's rows, of any figure, taken from
    the shortest. For each, a figure is read as its row for that period, or
    as the sum of its rows that make the period up (ADR 0065). The rules run
    over every period first, then the second ways over every period
    (ADR 0066).

    Args:
        rows: A company's rows of every figure.

    Returns:
        The worked-out rows, by figure. A figure that is there is never
        worked out again, and no two rows of a figure overlap.
    """
    periods: dict[tuple[date | None, date], dict[Figure, Row]] = {}
    for figure, figure_rows in rows.items():
        for row in figure_rows:
            periods.setdefault((row.first_day, row.last_day), {})[figure] = row
    # Each figure's rows of a period by their first day. A figure's rows never
    # overlap (ADR 0050), so its amount for a longer period is found by
    # walking from one row to the next.
    by_first_day: dict[Figure, dict[date, Row]] = {
        figure: {row.first_day: row for row in figure_rows if row.first_day is not None}
        for figure, figure_rows in rows.items()
    }
    # Every row of a figure, the worked-out ones as they come: what says that
    # a period is covered.
    there: dict[Figure, list[Row]] = {
        figure: list(figure_rows) for figure, figure_rows in rows.items()
    }
    worked: dict[Figure, list[Row]] = {}
    ordered = sorted(periods, key=_shortest_first)
    # What each period reads: beside its own rows, every figure whose rows
    # make it up. The sums rest on the rows the pass was given, never on one
    # it worked out, so they are the same whatever the rules go on to make.
    for first_day, last_day in ordered:
        if first_day is None:
            continue
        period = periods[(first_day, last_day)]
        for figure, starts in by_first_day.items():
            if figure not in period:
                total = _added_up(starts, first_day, last_day)
                if total is not None:
                    period[figure] = total
    for rules in (RULES, SECOND_WAYS):
        for first_day, last_day in ordered:
            period = periods[(first_day, last_day)]
            for figure, rule in rules:
                # A figure is there for a period when one of its rows covers
                # any of it: a stated year of gross profit beside quarters of
                # revenue leaves no quarter of gross profit to work out, four
                # worked-out quarters of EBIT leave no year to work out on
                # top, and a year of EBIT leaves no quarter to a second way.
                if figure in period or _covered(there.get(figure, ()), first_day, last_day):
                    continue
                made = rule(period)
                if made is not None:
                    period[figure] = made
                    there.setdefault(figure, []).append(made)
                    worked.setdefault(figure, []).append(made)
    return {
        figure: tuple(sorted(found, key=lambda row: row.last_day))
        for figure, found in worked.items()
    }


def _shortest_first(period: tuple[date | None, date]) -> tuple[int, date]:
    """Order the periods: the days of the balance sheet, then the periods from the shortest.

    The shortest period that has every input is the one a figure is worked
    out for; a longer one around it is then covered.
    """
    first_day, last_day = period
    return (0 if first_day is None else (last_day - first_day).days + 1, last_day)


def _added_up(starts: Mapping[date, Row], first_day: date, last_day: date) -> Row | None:
    """Return a figure's amount for a period as the sum of its rows that make the period up.

    The rows have to fit exactly: the first starts on the period's first
    day, each follows the one before without a gap, the last ends on the
    period's last day, and all are in one currency. Otherwise the figure has
    no amount for the period, and None is returned: a line a report leaves
    out is never read as zero (ADR 0055).

    The sum is what a rule reads and is never stored; it carries the facts of
    its rows, so that a worked-out figure is traced to all of them.

    Args:
        starts: The figure's rows of a period, by their first day.
        first_day: The period's first day.
        last_day: The period's last day.
    """
    parts: list[Row] = []
    day = first_day
    while day <= last_day:
        row = starts.get(day)
        if row is None or row.last_day > last_day:
            return None
        parts.append(row)
        day = row.last_day + _DAY
    if len({row.currency for row in parts}) != 1:
        return None
    facts = tuple(dict.fromkeys(fact for row in parts for fact in row.facts))
    value = sum(row.value for row in parts)
    return Row(first_day, last_day, value, parts[0].currency, FoundAs.WORKED_OUT, facts)


def _covered(rows: Sequence[Row], first_day: date | None, last_day: date) -> bool:
    """Say whether a figure's rows cover any of a period, or its day."""
    if first_day is None:
        return any(row.last_day == last_day for row in rows)
    return any(
        row.first_day is not None and row.first_day <= last_day and first_day <= row.last_day
        for row in rows
    )
