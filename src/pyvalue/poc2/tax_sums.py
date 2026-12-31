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
of are held to the same line of the same report. How a sum is believed, and
which report is asked of a period, is in ``sums``.

Author: Emre Tezel
"""

from collections.abc import Mapping
from dataclasses import dataclass

from pyvalue.poc.filings import Report, label_of, statement_labels
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.pretax_income import speaks_of_pretax_income
from pyvalue.poc2.sums import Parts, Period, adds_up, amounts_by_period, income_sums
from pyvalue.sources.sec import StatementKind

# How a tag of the company's income tax is told in a sum of its statement.
_TAX: str = "incometax"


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
type TaxSums = Mapping[Period, TaxSum]


@dataclass(frozen=True, slots=True)
class TaxedSum:
    """One sum of a report that takes an income tax off a profit before it.

    Attributes:
        total: The line the sum adds up to: a profit after tax.
        parts: The lines it adds and takes away.
        before: The lines among them the tax is taken from.
        taken: The lines among them taken off as income tax.
    """

    total: str
    parts: Parts
    before: tuple[str, ...]
    taken: tuple[str, ...]


def taxed_sums(report: Report) -> list[TaxedSum]:
    """Return the sums of a report's income statement that take an income tax off a pretax income.

    Which lines those are cannot be told by a list: a profit before tax is
    told by its printed name and its tag, and the tax by its tag and by
    being taken off. The net income is read from the same sums
    (``net_income_sums``): the way to it starts at their totals.
    """
    labels = statement_labels(report, StatementKind.INCOME)

    def is_pretax(tag: str) -> bool:
        return speaks_of_pretax_income(f"{labels.get(tag) or label_of(report, tag)} {tag}".lower())

    def is_tax(tag: str, weight: int) -> bool:
        return weight < 0 and _TAX in name_of(tag).lower() and not is_pretax(tag)

    return [
        TaxedSum(total, parts, before, taken)
        for total, parts in income_sums(report)
        if (before := tuple(tag for tag, weight in parts if weight > 0 and is_pretax(tag)))
        and (taken := tuple(tag for tag, weight in parts if is_tax(tag, weight)))
    ]


def tax_sums(report: Report) -> TaxSums:
    """Say which line a report takes its income tax from, and which it takes off, by period.

    The report's own sums say it: a profit after tax is one line plus, and
    the income tax minus (``taxed_sums``).

    A sum is believed only where the company's own amounts add up by it
    (``sums.adds_up``).
    """
    sums = taxed_sums(report)
    found: dict[Period, tuple[dict[str, int], dict[str, int]]] = {}
    for period, amounts in amounts_by_period(report).items():
        for each in sums:
            stated = [tag for tag in each.before if tag in amounts]
            if stated and adds_up(each.total, each.parts, amounts, beside=amounts[stated[0]]):
                pretax, tax = found.setdefault(period, ({}, {}))
                pretax.update({tag: amounts[tag] for tag in stated})
                tax.update({tag: amounts[tag] for tag in each.taken if tag in amounts})
    return {period: TaxSum(pretax, tax) for period, (pretax, tax) in found.items()}
