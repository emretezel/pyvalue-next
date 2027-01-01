"""What a report's own sums say of its cost of revenue (ADR 0165).

An income statement that prints a gross profit says, in a sum of its own,
what it takes off its revenue to reach it: mostly one line of cost of sales,
and at some companies a second, such as the excise taxes Altria prints above
its gross profit. That sum is the figure as printed, and no list of tags
tells it.

A statement that prints no gross profit still says how much it takes off its
revenue down to its operating profit, or to its income before tax where it
prints no operating line: everything the company spends to operate. A cost
of revenue that is a small part of that is asked about (ADR 0103).

How a sum is believed, and which report is asked of a period, is in
``sums``. Which line the costs are taken off is revenue's
(``revenue_sums``), and which line the tax is taken from is the tax's
(``tax_sums``).

Author: Emre Tezel
"""

from collections.abc import Mapping
from dataclasses import dataclass

from pyvalue.poc.filings import Report, label_of, statement_labels
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.revenue_sums import top_sums
from pyvalue.poc2.sums import (
    Period,
    adds_up,
    amounts_by_period,
    income_sums,
    one_amount,
    with_subtotals,
)
from pyvalue.poc2.tax_sums import tax_sums
from pyvalue.sources.sec import StatementKind

# The standard tag of a gross profit, as its name reads, and what a page
# calls one.
_GROSS_TAG: str = "grossprofit"
_GROSS_NAMES: tuple[str, ...] = ("gross profit", "gross margin")
# The standard tag of the operating line.
_OPERATING: str = "us-gaap:OperatingIncomeLoss"


@dataclass(frozen=True, slots=True)
class CostSum:
    """One period of a report, by what its own sums take off its revenue.

    Attributes:
        revenue: What the costs are taken off (``revenue_sums``); None where
            no sum of the report says.
        gross: The gross profit the income statement prints for the company;
            None where it prints none.
        taken_off: The lines the statement takes off its revenue to reach
            its gross profit, each by its tag with its amount. Empty where
            no gross profit is printed.
        spent: Everything the statement takes off its revenue down to its
            operating profit, or to its income before tax where it prints
            no operating line; None where neither is told.
    """

    revenue: int | None
    gross: int | None
    taken_off: Mapping[str, int]
    spent: int | None

    @property
    def cost(self) -> int | None:
        """The cost of revenue by the sum: the revenue less the printed gross profit."""
        if self.revenue is None or self.gross is None:
            return None
        return self.revenue - self.gross


# What a report's sums say of each period its income statement shows.
type CostSums = Mapping[Period, CostSum]


def cost_sums(report: Report) -> CostSums:
    """Say what a report takes off its revenue, by period.

    A gross profit is told by its tag or by what the statement calls it, and
    by being a sum that takes a cost off a revenue. It is believed only
    where the company's own amounts add up by it (``sums.adds_up``), and
    only where it is the gross profit of the whole company: a sum whose
    revenues are not what the statement takes its costs off is the gross
    margin of one business, and says nothing of the company.
    """
    labels = statement_labels(report, StatementKind.INCOME)
    signed = report.view.signed
    tops = top_sums(report)
    taxed = tax_sums(report)

    def is_gross(tag: str) -> bool:
        name = (labels.get(tag) or label_of(report, tag)).lower()
        return name_of(tag).lower() == _GROSS_TAG or any(word in name for word in _GROSS_NAMES)

    gross_sums = [
        (total, parts)
        for total, parts in income_sums(report)
        if is_gross(total)
        and any(weight < 0 for _, weight in parts)
        and any(weight > 0 for _, weight in parts)
    ]
    said: dict[Period, CostSum] = {}
    for period, amounts in amounts_by_period(report).items():
        top = tops.get(period)
        revenue = None if top is None else top.revenue
        gross: int | None = None
        taken_off: dict[str, int] = {}
        for total, parts in gross_sums:
            if total not in amounts:
                continue
            filled = with_subtotals(parts, amounts, signed)
            earned = sum(filled.get(tag, 0) for tag, weight in parts if weight > 0)
            if not earned or not adds_up(total, parts, filled, beside=earned):
                continue
            if revenue is not None and not one_amount(earned, revenue, beside=revenue):
                continue
            revenue, gross = earned, amounts[total]
            taken_off = {tag: filled[tag] for tag, weight in parts if weight < 0 and tag in filled}
            break
        if revenue is None:
            continue
        before = taxed.get(period)
        if _OPERATING in amounts:
            spent: int | None = revenue - amounts[_OPERATING]
        elif before is not None and before.before:
            spent = revenue - sum(before.before.values())
        else:
            spent = None
        said[period] = CostSum(revenue, gross, taken_off, spent)
    return said
