"""What a report's own sums say of the sign of its net-interest line (ADR 0061).

A report sometimes types net interest with the reverse sign. Emera's report
of March 2021 gives +738 million under a tag that means interest income less
interest expense, so its net interest expense of 2019 was read as -738. The
report says so itself: it adds the line into pretax income, and that sum
holds only with the line turned.

This is the first pass's part of the rule: for each column of one report,
what the sums that name the line say. One column can mislead, so the
company's pass decides what is turned (``signs``).

The test is for net interest only. Run on every line, it would turn right
amounts: some reports define a sum with a wrong weight, as Emerson and Tyson
do for the change in cash. For net interest the weights do not vary.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.db import FoundAs
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.decisions.mapping import CompanyMapping
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.report_view import OwnSum, ReportView
from pyvalue.statements.load.tags import Figured


@dataclass(frozen=True, slots=True)
class InterestColumns:
    """What a report's own sums say of its net-interest line, column by column.

    A column in neither set says nothing. No sum that can be judged names the
    line there, or the sum holds in no way or both ways, or two sums disagree.

    Attributes:
        as_typed: The periods where a sum holds with the line as typed.
        turned: The periods where a sum holds only with the line's sign
            turned.
    """

    as_typed: frozenset[tuple[date, date]]
    turned: frozenset[tuple[date, date]]


def _beside_negative_interest_expense(
    view: ReportView, mapping: CompanyMapping, own: OwnSum, line: str
) -> bool:
    """Say whether another line of a sum is an interest expense typed negative.

    TFI International's reports of 2023 and 2024 type finance costs, finance
    income and the net line all reversed, so finance income less finance
    costs gives the net line as typed. An interest expense cannot be
    negative, so such a sum proves nothing about the line beside it.
    """
    others = {each.tag for each in own.lines} - {line}
    for row in mapping.states.get(Figure.INTEREST_EXPENSE, ()):
        expense = view.fact_for(row, own.total.start, own.total.end, own.total.unit)
        if expense is not None and expense.tag in others and row.as_figure(expense.value) < 0:
            return True
    return False


def interest_columns(
    view: ReportView, mapping: CompanyMapping, figures: Sequence[Figured]
) -> InterestColumns:
    """Say what a report's own sums say of its net-interest line, column by column.

    Args:
        view: The report.
        mapping: The rows of the mapping file that apply to its company.
        figures: The figures the first pass found in it.
    """
    # The line of each column: the one fact that states the figure there. A
    # figure added up from parts has no one line, and one the checks left
    # out has no amount to judge.
    lines: dict[tuple[date, date], Fact] = {}
    for each in figures:
        if (
            each.figure is Figure.NET_INTEREST_EXPENSE
            and each.first_day is not None
            and each.value is not None
            and each.found_as is FoundAs.STATED
        ):
            (position,) = each.facts
            lines[(each.first_day, each.last_day)] = view.kept[position]

    as_typed: set[tuple[date, date]] = set()
    turned: set[tuple[date, date]] = set()
    for own in view.sums({line.tag for line in lines.values()}):
        if own.total.start is None:
            continue
        period = (own.total.start, own.total.end)
        line = lines.get(period)
        # A report may state the figure under one tag in one column and
        # another in the next: a sum counts where it names this column's.
        if line is None or all(each.tag != line.tag for each in own.lines):
            continue
        if own.holds:
            # A line of zero, or as small as the rounding of the sum, holds
            # either way: the sum cannot tell its sign.
            if not own.holds_turned(line.tag) and not _beside_negative_interest_expense(
                view, mapping, own, line.tag
            ):
                as_typed.add(period)
        elif own.holds_turned(line.tag) and not any(
            own.holds_turned(other.tag) for other in own.lines if other.tag != line.tag
        ):
            # Only this line turned makes the sum hold. Where another line
            # would do as well, the sum does not say which is wrong.
            turned.add(period)
    # Two sums that disagree on a column say nothing of it.
    return InterestColumns(frozenset(as_typed - turned), frozenset(turned - as_typed))
