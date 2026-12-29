"""What a report's own sums say of its income tax (ADR 0146, 0148).

An income statement adds its profit after tax up as one line plus and the
income tax minus. That sum tells two lines no list of tags can:

- the line the tax is taken from, which is the pretax income
  (``pretax_income_doubts``): before equity earnings at Sempra, after them
  at Berkshire Hathaway, and tagged as a net income at PayPal;
- the line taken off, which is the income tax (``income_tax_doubts``):
  whatever sign its printed name gives it, and not the deferred part of it
  or the tax of a business that is no longer continued.

Both are read from the one sum, so that the two figures the tax rate is made
of are held to the same line of the same report.

Author: Emre Tezel
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.filings import Report, label_of, statement_labels
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.pretax_income import speaks_of_pretax_income
from pyvalue.sources.sec import StatementKind

# How a tag of the company's income tax is told in a sum of its statement.
_TAX: str = "incometax"

# How far two amounts may be apart, as a share, and still be one: totals are
# printed rounded.
_ROUNDED_BY: float = 0.005


@dataclass(frozen=True, slots=True)
class TaxSum:
    """One period of a report, by the sum that takes its income tax off.

    Attributes:
        before: The lines the tax is taken from, each by its tag with its
            amount.
        tax: The lines taken off as income tax, each by its tag with the
            amount the report states: an expense above zero, as the tag
            means it, whatever sign the page prints. Empty where the report
            states none of them for the period and the sum holds all the
            same: the profit after tax is then the pretax income, and the
            tax zero.
    """

    before: Mapping[str, int]
    tax: Mapping[str, int]

    @property
    def taken_off(self) -> int:
        """The income tax of the period by the sum: zero where no line of it is stated."""
        return sum(self.tax.values())


# What a report's sums say of each period its income statement shows.
type TaxSums = Mapping[tuple[date, date], TaxSum]


def one_amount(one: int, other: int, *, beside: int) -> bool:
    """Say whether two amounts are one, printed rounded, held against the size of a third."""
    return abs(one - other) <= _ROUNDED_BY * abs(beside)


def tax_sums(report: Report) -> TaxSums:
    """Say which line a report takes its income tax from, and which it takes off, by period.

    The report's own sums say it: a profit after tax is one line plus, and
    the income tax minus. Which lines those are cannot be told by a list.

    A sum is believed only where the company's own amounts add up by it. A
    subsidiary filed in the same report has sums of its own under the same
    tags: by those of Sempra's utilities the tax would be taken from a
    note's 1,789 million, which is no sum of Sempra.
    """
    labels = statement_labels(report, StatementKind.INCOME)
    shown = report.view.lines.get(StatementKind.INCOME, frozenset())

    def is_pretax(tag: str) -> bool:
        return speaks_of_pretax_income(f"{labels.get(tag) or label_of(report, tag)} {tag}".lower())

    def is_tax(tag: str, weight: int) -> bool:
        return weight < 0 and _TAX in name_of(tag).lower() and not is_pretax(tag)

    # Each sum that takes the tax from such a line: its total, its parts, the
    # lines the tax is taken from, and the lines taken off.
    sums = [
        (total, parts, before, taken)
        for total, parts in report.view.signed.items()
        if total in shown
        and (before := [tag for tag, weight in parts if weight > 0 and is_pretax(tag)])
        and (taken := [tag for tag, weight in parts if is_tax(tag, weight)])
    ]
    by_period: dict[tuple[date, date], dict[str, int]] = {}
    for (_, first, last), fact in report.facts.items():
        if first is not None:
            by_period.setdefault((first, last), {})[fact.tag] = fact.value
    found: dict[tuple[date, date], tuple[dict[str, int], dict[str, int]]] = {}
    for period, amounts in by_period.items():
        for total, parts, before, taken in sums:
            stated = [tag for tag in before if tag in amounts]
            if total not in amounts or not stated:
                continue
            added = sum(weight * amounts.get(tag, 0) for tag, weight in parts)
            if one_amount(added, amounts[total], beside=amounts[stated[0]]):
                pretax, tax = found.setdefault(period, ({}, {}))
                pretax.update({tag: amounts[tag] for tag in stated})
                tax.update({tag: amounts[tag] for tag in taken if tag in amounts})
    return {period: TaxSum(pretax, tax) for period, (pretax, tax) in found.items()}
