"""A sign a report types reversed, told by its own arithmetic (ADR 0059, ADR 0061).

A report sometimes types a line with the reverse sign, usually in every
column. The newer report wins (ADR 0050), so its column for the year before
overwrites an older report's right figure, and where no later report states
that period again the wrong sign stays. Hilton's reports of late 2018 to
mid 2021 type income tax reversed, and its tax of 2018 was stored as -309
million where +309 is right.

The report says so itself, in two ways, each for its own figures.

**The profit sum** (ADR 0059), for pretax income, income tax and net income:
pretax income less income tax is net income. A column *speaks for a turned
sign* when that sum holds only with the sign of one of its three figures
turned (``checks.profit_sum``). One column can be a coincidence, when another
line between the two profits happens to be twice the tax, so a sign is turned
only with a second piece of evidence:

- **(a) A second column of the same report** speaks for the same sign, and
  no column of the report holds as typed. The report types the line
  reversed, and every amount of that figure in it is turned.
- **(b) Another report of the company** states the column's period with the
  same amount and the opposite sign, and its own column does not speak for
  a turned sign. Then every amount of the figure in the report is turned if
  none of its columns holds as typed, and that one amount otherwise.

**The report's own sums** (ADR 0061), for net interest expense, which the
profit sum does not name. A column says "turned" where a sum of the report
that names the line holds only with it turned, and "as typed" where one
holds as typed (``net_interest``, in a report's first pass). Again a second
piece of evidence is asked for:

- **Step 1. Two columns of one report** say "turned", and none says "as
  typed". Every amount of net interest in the report is turned, and the
  columns that said so are *proven*.
- **Step 2. Another report of the company** states a period with the same
  amount and the opposite sign, and only one of the two columns is proven:
  it says "as typed", or step 1 turned it. The other is turned. Every amount
  of net interest in its report is turned where nothing speaks for that
  report, and that one amount otherwise.

Step 2 asks less than (b) of the column it turns: that column may say
nothing itself. So it is guarded. An amount a proven report states with the
same sign is never turned, and it speaks for its report: only the amounts
proven reversed are turned there. And a report step 1 turned is not turned
again.

In both rules the first piece of evidence is applied first, and the second
reads the amounts as the first left them. Each is applied once: a turn is
never the evidence for another one.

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
from pyvalue.statements.load.net_interest import InterestColumns
from pyvalue.statements.load.tags import Figured

# A column of a report: the period it is for.
type _Period = tuple[date, date]

# What a company's reports state of some figures: for each figure and period,
# each report's place among them, its amount and the amount's rounding.
type _Stated = dict[tuple[Figure, _Period], list[tuple[int, int, int]]]

# The figures of the profit sum. Net income is the group's, or the parent's
# share where a report states only that: without minority shareholders the
# two are one amount.
_OF_THE_SUM: frozenset[Figure] = frozenset(
    {Figure.PRETAX_INCOME, Figure.INCOME_TAX, Figure.NET_INCOME, Figure.NET_INCOME_TO_PARENT}
)

# The figure a report's own sums are asked about (ADR 0061).
_OF_ITS_OWN_SUMS: Figure = Figure.NET_INTEREST_EXPENSE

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


def _stated(reports: Sequence[tuple[Figured, ...]], of: Collection[Figure]) -> _Stated:
    """Gather what every report states of some figures, by figure and period.

    An amount of zero is left out: it has no sign to compare.
    """
    stated: _Stated = {}
    for position, figures in enumerate(reports):
        for each in figures:
            if each.figure in of and each.first_day is not None and each.value:
                key = (each.figure, (each.first_day, each.last_day))
                stated.setdefault(key, []).append((position, each.value, each.rounding))
    return stated


def _one_amount(value: int, rounding: int, other_value: int, other_rounding: int) -> bool:
    """Say whether two reports state one amount with one sign, within the coarser rounding."""
    return abs(value - other_value) <= max(rounding, other_rounding)


def _reversed(value: int, rounding: int, other_value: int, other_rounding: int) -> bool:
    """Say whether two reports state one amount with opposite signs, within the coarser rounding."""
    return _one_amount(value, rounding, -other_value, other_rounding)


def _by_its_own_columns(figures: tuple[Figured, ...]) -> tuple[Figured, ...]:
    """Turn the figure two columns of a report speak for, where none holds as typed (a)."""
    columns = _columns(figures)
    if columns.as_typed:
        return figures
    spoken = Counter(columns.turned.values())
    agreed = [figure for figure, count in spoken.items() if count >= _COLUMNS_THAT_AGREE]
    # Two figures spoken for at once is no clear word on either.
    return _turn(figures, agreed[0]) if len(agreed) == 1 else figures


def _by_the_profit_sum(reports: Sequence[tuple[Figured, ...]]) -> list[tuple[Figured, ...]]:
    """Turn the figures of the profit sum that it proves reversed (ADR 0059)."""
    settled = [_by_its_own_columns(figures) for figures in reports]
    columns = [_columns(figures) for figures in settled]

    # (b): every report's statement of each figure and period, to find the
    # same amount with the opposite sign in another report.
    proven: dict[tuple[int, Figure], set[_Period]] = {}
    for (figure, period), statements in _stated(settled, _OF_THE_SUM).items():
        for position, value, rounding in statements:
            if columns[position].turned.get(period) is not figure:
                continue
            if any(
                other != position
                and columns[other].turned.get(period) is not figure
                and _reversed(value, rounding, other_value, other_rounding)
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


def _by_their_own_sums(
    reports: Sequence[tuple[Figured, ...]], interest: Sequence[InterestColumns]
) -> list[tuple[Figured, ...]]:
    """Turn the net interest the reports' own sums prove reversed (ADR 0061)."""
    settled = list(reports)

    # Step 1: a report two of whose columns say "turned", and none "as typed",
    # types the line reversed. Emera's reports for 2020 to 2022 do. Turned,
    # those columns hold: they are proven, as a column that says "as typed".
    proven: list[frozenset[_Period]] = []
    turned_whole: set[int] = set()
    for position, (figures, columns) in enumerate(zip(reports, interest, strict=True)):
        if not columns.as_typed and len(columns.turned) >= _COLUMNS_THAT_AGREE:
            settled[position] = _turn(figures, _OF_ITS_OWN_SUMS)
            turned_whole.add(position)
            proven.append(columns.turned)
        else:
            proven.append(columns.as_typed)

    # Step 2: where two reports state a period with opposite signs, one of
    # them typed it wrong. A proven column is the right one, so the other is
    # reversed, unless it is proven too.
    reversed_in: dict[int, set[_Period]] = {}
    spoken_for: set[int] = set()
    for (_, period), statements in _stated(settled, {_OF_ITS_OWN_SUMS}).items():
        for position, value, rounding in statements:
            # A report step 1 turned is not turned again: turned back, an
            # amount would be as typed and still marked as corrected.
            if position in turned_whole or period in proven[position]:
                continue
            right = [
                (other_value, other_rounding)
                for other, other_value, other_rounding in statements
                if other != position and period in proven[other]
            ]
            if any(_one_amount(value, rounding, *other) for other in right):
                # A proven report states the amount with the same sign: it is
                # never turned, and the report does not type the line
                # reversed throughout.
                spoken_for.add(position)
            elif any(_reversed(value, rounding, *other) for other in right):
                reversed_in.setdefault(position, set()).add(period)
    for position, periods in reversed_in.items():
        # A report nothing speaks for types the line reversed throughout,
        # also in a column no proven report states: Burlington's report for
        # fiscal 2015 and its column for fiscal 2013. Otherwise the error is
        # in the amounts proven reversed.
        whole_report = not proven[position] and position not in spoken_for
        settled[position] = _turn(
            settled[position], _OF_ITS_OWN_SUMS, None if whole_report else periods
        )
    return settled


def settle_signs(
    reports: Sequence[tuple[Figured, ...]], interest: Sequence[InterestColumns]
) -> list[tuple[Figured, ...]]:
    """Turn the amounts a company's reports type with the reverse sign.

    Args:
        reports: What each report of one company states, one entry per
            report.
        interest: What each report's own sums say of its net-interest line,
            in the same order.

    Returns:
        The figures, in the same order, with the amounts the two rules prove
        reversed turned and marked `sign_corrected`.
    """
    # The two rules are about different figures, so neither reads what the
    # other turned.
    return _by_their_own_sums(_by_the_profit_sum(reports), interest)
