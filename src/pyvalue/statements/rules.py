"""The second pass: figures no tag states, worked out from other figures (ADR 0049, ADR 0055).

A short, fixed set of rules, the same for every source. Each reads only
figures of the same company and the same period, in one currency; each
applies only where its own figure is absent, so it never overwrites one; and
each marks its result `worked_out`, tracing it to the facts of the figures it
read. The pass runs on the rows, after the newer report has won (ADR 0055).

- `gross_profit`: `revenue` less `cost_of_revenue`.
- `ebit`: `pretax_income` plus `interest_expense` less `interest_income`,
  where all three are there.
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
to its totals. Pretax income gets no rule: net income plus tax is wrong for a
company with a discontinued business.

Author: Emre Tezel
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import date

from pyvalue.db import FoundAs
from pyvalue.statements.figures import Figure
from pyvalue.statements.periods import Row

# The figures of one period: what a rule reads.
type Period = Mapping[Figure, Row]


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


def _ebit(period: Period) -> Row | None:
    """EBIT: pretax income plus interest expense less interest income, all three there."""
    inputs = (Figure.PRETAX_INCOME, Figure.INTEREST_EXPENSE, Figure.INTEREST_INCOME)
    if any(each not in period for each in inputs):
        return None
    value = (
        period[Figure.PRETAX_INCOME].value
        + period[Figure.INTEREST_EXPENSE].value
        - period[Figure.INTEREST_INCOME].value
    )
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


def _copy(source: Figure) -> Callable[[Period], Row | None]:
    """Return a rule that takes one figure's amount where only it is there."""

    def rule(period: Period) -> Row | None:
        if source not in period:
            return None
        return _worked(period, period[source].value, (source,))

    return rule


# The rules, in the order they run: the figure each makes, and how.
RULES: tuple[tuple[Figure, Callable[[Period], Row | None]], ...] = (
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


def work_out(rows: Mapping[Figure, Sequence[Row]]) -> dict[Figure, tuple[Row, ...]]:
    """Work out, period by period, every figure a rule gives and no tag stated.

    Args:
        rows: A company's rows of every figure.

    Returns:
        The worked-out rows, by figure. A figure that is there is never
        worked out again.
    """
    periods: dict[tuple[date | None, date], dict[Figure, Row]] = {}
    for figure, figure_rows in rows.items():
        for row in figure_rows:
            periods.setdefault((row.first_day, row.last_day), {})[figure] = row
    worked: dict[Figure, list[Row]] = {}
    for (first_day, last_day), period in periods.items():
        for figure, rule in RULES:
            # A figure is there for a period when one of its rows covers any
            # of it: a stated year of gross profit beside quarters of revenue
            # leaves no quarter of gross profit to work out.
            if figure in period or _covered(rows.get(figure, ()), first_day, last_day):
                continue
            made = rule(period)
            if made is not None:
                period[figure] = made
                worked.setdefault(figure, []).append(made)
    return {
        figure: tuple(sorted(found, key=lambda row: row.last_day))
        for figure, found in worked.items()
    }


def _covered(rows: Sequence[Row], first_day: date | None, last_day: date) -> bool:
    """Say whether a figure's rows cover any of a period, or its day."""
    if first_day is None:
        return any(row.last_day == last_day for row in rows)
    return any(
        row.first_day is not None and row.first_day <= last_day and first_day <= row.last_day
        for row in rows
    )
