"""A sign a report types reversed, told by its own arithmetic (ADR 0059).

A report sometimes types a line with the reverse sign, usually in every
column. The newer report wins (ADR 0050), so its column for the year before
overwrites an older report's right figure, and where no later report states
that period again the wrong sign stays. Hilton's reports of late 2018 to
mid 2021 type income tax reversed, and its tax of 2018 was stored as -309
million where +309 is right.

The report says so itself: pretax income less income tax is net income. A
column *speaks for a turned sign* when that sum holds only with the sign of
one of its three figures turned (``checks.profit_sum``). One column can be a
coincidence, when another line between the two profits happens to be twice
the tax, so a sign is turned only with a second piece of evidence:

- **(a) A second column of the same report** speaks for the same sign, and
  no column of the report holds as typed. The report types the line
  reversed, and every amount of that figure in it is turned.
- **(b) Another report of the company** states the column's period with the
  same amount and the opposite sign, and its own column does not speak for
  a turned sign. Then every amount of the figure in the report is turned if
  none of its columns holds as typed, and that one amount otherwise.

(a) is applied first, and (b) reads the amounts as (a) left them. Each is
applied once: a turn is never the evidence for another one.

A turned amount is marked `sign_corrected`. Its fact stays as the report
typed it, and the figure is traced to it.

Author: Emre Tezel
"""

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date

from pyvalue.db import FoundAs
from pyvalue.statements.checks import ProfitSum, profit_sum, sum_tolerance
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.tags import Figured

# A column of a report: the period it is for.
type _Period = tuple[date, date]

# The figures of the profit sum. Net income is the group's, or the parent's
# share where a report states only that: without minority shareholders the
# two are one amount.
_OF_THE_SUM: frozenset[Figure] = frozenset(
    {Figure.PRETAX_INCOME, Figure.INCOME_TAX, Figure.NET_INCOME, Figure.NET_INCOME_TO_PARENT}
)

# How many columns of one report must speak for the same turned sign.
_COLUMNS_THAT_AGREE: int = 2


@dataclass(frozen=True, slots=True)
class _Columns:
    """What the profit sums of one report's columns say.

    A column in neither gives no evidence: a figure of the three is missing,
    or the sum holds in no way, or in more than one.

    Attributes:
        as_typed: The columns whose sum holds as the report typed it.
        turned: The columns whose sum holds only with one figure's sign
            turned, each with that figure.
    """

    as_typed: frozenset[_Period]
    turned: Mapping[_Period, Figure]


def _columns(figures: Sequence[Figured]) -> _Columns:
    """Judge the profit sum of each column of one report."""
    by_period: dict[_Period, dict[Figure, Figured]] = {}
    for each in figures:
        if each.figure in _OF_THE_SUM and each.first_day is not None:
            by_period.setdefault((each.first_day, each.last_day), {})[each.figure] = each
    as_typed: set[_Period] = set()
    turned: dict[_Period, Figure] = {}
    for period, stated in by_period.items():
        pretax = stated.get(Figure.PRETAX_INCOME)
        tax = stated.get(Figure.INCOME_TAX)
        net = stated.get(Figure.NET_INCOME, stated.get(Figure.NET_INCOME_TO_PARENT))
        if pretax is None or tax is None or net is None:
            continue
        # A figure the checks left out has no amount to judge with.
        if pretax.value is None or tax.value is None or net.value is None:
            continue
        # One report states its figures in one currency, so the three add up.
        tolerance = sum_tolerance(max(pretax.rounding, tax.rounding, net.rounding), parts=2)
        way = profit_sum(pretax.value, tax.value, net.value, tolerance)
        if way is ProfitSum.AS_TYPED:
            as_typed.add(period)
        elif way is ProfitSum.PRETAX_TURNED:
            turned[period] = Figure.PRETAX_INCOME
        elif way is ProfitSum.TAX_TURNED:
            turned[period] = Figure.INCOME_TAX
        elif way is ProfitSum.NET_TURNED:
            turned[period] = net.figure
    return _Columns(frozenset(as_typed), turned)


def _turn(
    figures: Sequence[Figured], figure: Figure, periods: Collection[_Period] | None = None
) -> tuple[Figured, ...]:
    """Turn the sign of a figure's amounts in one report: all of them, or those of some columns."""
    return tuple(
        replace(each, value=-each.value, found_as=FoundAs.SIGN_CORRECTED)
        if each.figure is figure
        and each.value is not None
        and each.first_day is not None
        and (periods is None or (each.first_day, each.last_day) in periods)
        else each
        for each in figures
    )


def _by_its_own_columns(figures: tuple[Figured, ...]) -> tuple[Figured, ...]:
    """Turn the figure two columns of a report speak for, where none holds as typed (a)."""
    columns = _columns(figures)
    if columns.as_typed:
        return figures
    spoken = Counter(columns.turned.values())
    agreed = [figure for figure, count in spoken.items() if count >= _COLUMNS_THAT_AGREE]
    # Two figures spoken for at once is no clear word on either.
    return _turn(figures, agreed[0]) if len(agreed) == 1 else figures


def settle_signs(reports: Sequence[tuple[Figured, ...]]) -> list[tuple[Figured, ...]]:
    """Turn the amounts a company's reports type with the reverse sign.

    Args:
        reports: What each report of one company states, one entry per
            report.

    Returns:
        The same, in the same order, with the amounts the rule proves
        reversed turned and marked `sign_corrected`.
    """
    settled = [_by_its_own_columns(figures) for figures in reports]
    columns = [_columns(figures) for figures in settled]

    # (b): every report's statement of each figure and period, to find the
    # same amount with the opposite sign in another report.
    stated: dict[tuple[Figure, _Period], list[tuple[int, int, int]]] = {}
    for position, figures in enumerate(settled):
        for each in figures:
            if each.figure in _OF_THE_SUM and each.first_day is not None and each.value:
                key = (each.figure, (each.first_day, each.last_day))
                stated.setdefault(key, []).append((position, each.value, each.rounding))
    proven: dict[tuple[int, Figure], set[_Period]] = {}
    for (figure, period), statements in stated.items():
        for position, value, rounding in statements:
            if columns[position].turned.get(period) is not figure:
                continue
            if any(
                other != position
                and columns[other].turned.get(period) is not figure
                and abs(value + other_value) <= max(rounding, other_rounding)
                for other, other_value, other_rounding in statements
            ):
                proven.setdefault((position, figure), set()).add(period)
    for (position, figure), periods in proven.items():
        # A report none of whose columns holds as typed types the line
        # reversed throughout, also in a column that cannot be judged: Dover's
        # report of April 2019, whose column for 2018 holds a discontinued
        # business. Otherwise the error is in the one amount.
        whole_report = not columns[position].as_typed
        settled[position] = _turn(settled[position], figure, None if whole_report else periods)
    return settled
