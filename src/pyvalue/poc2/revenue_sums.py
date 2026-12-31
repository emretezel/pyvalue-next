"""What a report's own sums say of its revenue (ADR 0153).

An income statement adds a profit up as its revenue plus and its costs
minus. That sum tells the line no list of tags can: the one the costs are
taken off. It is the total of the revenues where the statement prints one,
with a lending arm's income and other income where the statement adds them
into it (Chevron, Deere), and the line after a deduction of the statement's
own (HCA Healthcare before 2018). Where a statement prints its revenues one
by one and no total, it is those lines together.

How a sum is believed, and which report is asked of a period, is in
``sums``.

Author: Emre Tezel
"""

from collections.abc import Mapping
from dataclasses import dataclass

from pyvalue.poc.filings import Report, label_of, statement_labels
from pyvalue.poc2.revenue import speaks_of_revenue
from pyvalue.poc2.sums import (
    Parts,
    Period,
    adds_up,
    amounts_by_period,
    income_sums,
    with_subtotals,
)
from pyvalue.sources.sec import StatementKind


@dataclass(frozen=True, slots=True)
class TopSum:
    """One period of a report, by the sum that takes its costs off its revenue.

    Attributes:
        top: The lines the costs are taken off, each by its tag with the
            amount the report states: one line where the statement prints a
            total of its revenues, several where it prints them one by one.
    """

    top: Mapping[str, int]

    @property
    def revenue(self) -> int:
        """The revenue of the period by the sum: the lines the costs are taken off, added up."""
        return sum(self.top.values())


# What a report's sums say of each period its income statement shows.
type TopSums = Mapping[Period, TopSum]


def _added_into(signed: Mapping[str, Parts], totals: set[str]) -> set[str]:
    """Return every line a report's sums add into one of some totals, however deep."""
    found: set[str] = set()
    waiting = list(totals)
    while waiting:
        for part, _ in signed.get(waiting.pop(), ()):
            if part not in found:
                found.add(part)
                waiting.append(part)
    return found


def top_sums(report: Report) -> TopSums:
    """Say which line a report takes its costs off, by period.

    The report's own sums say it: a profit is a revenue plus and a cost
    minus. A sum whose total is itself a revenue says nothing here: it adds
    the kinds of revenue up, or takes a deduction off them, and its total is
    the line the costs are then taken off. A line that another such line
    holds is a part of it and is left out: a statement may take the cost of
    its products off its product sales first.

    A sum is believed only where the company's own amounts add up by it
    (``sums.adds_up``). The costs taken off may be a subtotal no line states,
    which the report's own sum makes up (``sums.with_subtotals``): PACCAR's
    costs and expenses.
    """
    labels = statement_labels(report, StatementKind.INCOME)
    signed = report.view.signed

    def is_revenue(tag: str) -> bool:
        return speaks_of_revenue(f"{labels.get(tag) or label_of(report, tag)} {tag}".lower())

    # Each sum that takes a cost off a revenue: its total, its parts and the
    # revenues among them.
    sums = [
        (total, parts, top)
        for total, parts in income_sums(report)
        if not is_revenue(total)
        and any(weight < 0 for _, weight in parts)
        and (top := [tag for tag, weight in parts if weight > 0 and is_revenue(tag)])
    ]
    found: dict[Period, dict[str, int]] = {}
    for period, amounts in amounts_by_period(report).items():
        for total, parts, top in sums:
            stated = [tag for tag in top if tag in amounts]
            if not stated:
                continue
            filled = with_subtotals(parts, amounts, signed)
            if adds_up(total, parts, filled, beside=amounts[stated[0]]):
                found.setdefault(period, {}).update({tag: amounts[tag] for tag in stated})
    said: dict[Period, TopSum] = {}
    for period, top_lines in found.items():
        inside = _added_into(signed, set(top_lines))
        said[period] = TopSum(
            {tag: amount for tag, amount in top_lines.items() if tag not in inside}
        )
    return said
