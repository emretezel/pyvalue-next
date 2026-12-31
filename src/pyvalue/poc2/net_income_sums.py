"""What a report's own sums say of its net income (ADR 0155).

An income statement adds its profit up in steps, and says so in sums of its
own: the profit after tax is a profit plus and the income tax minus; a
business sold or closed, or a share of another company's profit, is added
after it; and at the end the profit is divided among its owners, the outside
owners of subsidiaries and the holders of preferred shares first. Those sums
tell the line no list of tags can: the last profit before it is divided,
which is the net income of the group. It is tagged as the group's profit at
Chevron, as the parent's at McDonald's, which has no outside owners, and as
the income available to common shareholders at Monster Beverage.

Two kinds of report, and a rule for each:

- a report whose sums divide the profit names the line itself: the one an
  owner's part is taken off;
- a report whose sums divide nothing has one net income, the end of the way
  that starts where the income tax is taken off (``tax_sums.taxed_sums``).

Code says nothing where it is not sure: a wrong line named here would refuse
a right answer. How a sum is believed is in ``sums``.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from pyvalue.poc.filings import Report, label_of, statement_labels
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.sums import (
    Parts,
    Period,
    adds_up,
    amounts_by_period,
    income_sums,
    one_amount,
)
from pyvalue.poc2.tax_sums import taxed_sums
from pyvalue.sources.sec import StatementKind

# How a sum is told whose total is no profit of the period: the income with
# what went past the income statement.
_COMPREHENSIVE: str = "comprehensive"
# What a line speaks of that a sum takes off to divide the profit among its
# owners: the part of the outside owners of subsidiaries, and the dividends
# of preferred and participating shares.
_AN_OWNERS_PART: tuple[str, ...] = (
    "noncontrolling",
    "non-controlling",
    "minority",
    "preferred",
    "preference",
    "participating",
)
# The standard tags of a statement's last profit, as their names read. The
# end of a way is believed only where the statement states none of these
# with another amount: a report may leave out the sum that adds a sold
# business in (ADP's quarterly reports of 2016), and the way then ends a
# line too early.
_LAST_PROFIT: frozenset[str] = frozenset(
    {"profitloss", "netincomeloss", "netincomelossavailabletocommonstockholdersbasic"}
)

# A sum of a report: its total and its parts.
type Sum = tuple[str, Parts]


@dataclass(frozen=True, slots=True)
class BottomSum:
    """One period of a report, by the sums that end in its net income.

    Attributes:
        line: The tag of the line the sums end in: the last profit after
            tax, before a part of it is taken off for an owner.
        amount: What the report states for it.
    """

    line: str
    amount: int


# What a report's sums say of each period its income statement shows.
type BottomSums = Mapping[Period, BottomSum]


def _divided(
    dividing: Sequence[Sum], adding: Sequence[Sum], amounts: Mapping[str, int]
) -> str | None:
    """Name the line the sums of one period take an owner's part off.

    Args:
        dividing: The sums that take an owner's part off a profit.
        adding: The other sums whose total is a profit.
        amounts: The period's amounts, by tag.

    Returns:
        The one line that an owner's part is taken off and that is itself
        no profit after such a part: Sempra takes its outside owners' part
        off its net income and the preferred dividends off what is left.
        None where the period's amounts add up by no such sum, where they
        name two lines, or where a sum adds something more to the line: it
        is then no last profit.
    """
    after_a_part = {total for total, _ in dividing}
    found = {
        tag
        for total, parts in dividing
        for tag, weight in parts
        if weight > 0
        and tag in amounts
        and tag not in after_a_part
        and adds_up(total, parts, amounts, beside=amounts[tag])
    }
    if len(found) != 1:
        return None
    (line,) = found
    added_to = any((line, 1) in parts for _, parts in adding)
    return None if added_to else line


def _the_end(start: str, adding: Sequence[Sum], amounts: Mapping[str, int]) -> str | None:
    """Follow the sums of one period up from a profit after tax to the last profit.

    Args:
        start: The total of a sum that takes the income tax off.
        adding: The sums whose total is a profit, none of which takes an
            owner's part off.
        amounts: The period's amounts, by tag.

    Returns:
        The line the sums end in; None where they do not tell it: a profit
        is added into two sums, or the company's own amounts do not add up
        by the sum that goes on.
    """
    line = start
    seen = {start}
    while True:
        onward = [each for each in adding if (line, 1) in each[1] and each[0] not in seen]
        if not onward:
            return line
        if len(onward) > 1:
            return None
        total, parts = onward[0]
        if not adds_up(total, parts, amounts, beside=amounts[line]):
            return None
        line = total
        seen.add(total)


def _undivided(
    starts: Sequence[Sum], adding: Sequence[Sum], shown: frozenset[str], amounts: Mapping[str, int]
) -> str | None:
    """Name the one net income of a period whose report divides no profit.

    Args:
        starts: The sums that take the income tax off a pretax income.
        adding: The sums whose total is a profit.
        shown: The lines the income statement shows.
        amounts: The period's amounts, by tag.

    Returns:
        The line every way from a sum that adds up ends in; None where a
        way is not told, where two ways end in two lines, or where the
        statement states a last profit of another amount under one of the
        standard tags: a sum on the way is then missing from the report.
    """
    ends: set[str] = set()
    for total, parts in starts:
        if total not in amounts or not adds_up(total, parts, amounts, beside=amounts[total]):
            continue
        end = _the_end(total, adding, amounts)
        if end is None:
            return None
        ends.add(end)
    if len(ends) != 1:
        return None
    (line,) = ends
    another = any(
        name_of(tag).lower() in _LAST_PROFIT
        and not one_amount(amounts[tag], amounts[line], beside=amounts[line])
        for tag in shown
        if tag in amounts and tag != line
    )
    return None if another else line


def bottom_sums(report: Report) -> BottomSums:
    """Say which line a report's sums end in as the profit of the whole group, by period.

    Where a sum of the report takes an owner's part off a profit, that
    profit is the line (``_divided``), and nothing else is asked: such a
    report may leave out a sum on the way from the tax, as Kimberly-Clark's
    quarterly reports of 2020 leave out the one that adds its share of
    affiliates' profit. Where no sum divides the profit, the way from the
    tax is followed to its end (``_undivided``). A sum whose total is the
    comprehensive income is no part of either.

    A sum is believed only where the company's own amounts add up by it
    (``sums.adds_up``).
    """
    labels = statement_labels(report, StatementKind.INCOME)
    shown = report.view.lines.get(StatementKind.INCOME, frozenset())

    def named(tag: str) -> str:
        return f"{labels.get(tag) or label_of(report, tag)} {tag}".lower()

    def divides(parts: Parts) -> bool:
        return any(
            weight < 0 and any(word in named(tag) for word in _AN_OWNERS_PART)
            for tag, weight in parts
        )

    profits = [
        (total, parts)
        for total, parts in income_sums(report)
        if _COMPREHENSIVE not in name_of(total).lower()
    ]
    taxed = taxed_sums(report)
    # A sum that takes the tax and an owner's part off at once states no
    # profit of the group: it neither starts a way nor names a line.
    both = {each.total for each in taxed if divides(each.parts)}
    dividing = [each for each in profits if divides(each[1]) and each[0] not in both]
    adding = [each for each in profits if not divides(each[1])]
    starts = [(each.total, each.parts) for each in taxed if each.total not in both]

    said: dict[Period, BottomSum] = {}
    for period, amounts in amounts_by_period(report).items():
        if both:
            line = None
        elif dividing:
            line = _divided(dividing, adding, amounts)
        else:
            line = _undivided(starts, adding, shown, amounts)
        if line is not None:
            said[period] = BottomSum(line, amounts[line])
    return said
