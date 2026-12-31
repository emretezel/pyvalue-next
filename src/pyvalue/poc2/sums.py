"""A report's own sums, and which report is asked of a period (ADR 0146, 0148, 0153).

An income statement adds its lines up, and says so in sums of its own: a
profit after tax is one line plus and the income tax minus, a profit is the
revenue plus and the costs minus. Such a sum tells what no list of tags can:
which line the tax is taken from, which line is taken off, and which line
the costs are taken off. A cash-flow statement adds the change in its cash
up from its three sections (ADR 0157). What each figure reads from a sum is
in a module of its own (``tax_sums``, ``revenue_sums``, ``net_income_sums``,
``cash_flow_sums``). What they share is here:

- a report's amounts by period, and whether the company's own amounts add up
  by a sum, without which the sum is not believed; a subtotal that no line
  states is worked out from the report's own sum of it;
- the sign a line has in a total, however deep it stands under it: what an
  interest line does to the income before tax (ADR 0145, ADR 0161);
- which reports are asked of a period: the newest that states it, since the
  latest report wins, and none older than the one the period is read from.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence, Set
from datetime import date

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import tag_key
from pyvalue.poc2.reading import DayRead
from pyvalue.sources.sec import StatementKind

# A period of a report: its first and its last day.
type Period = tuple[date, date]

# The parts of a sum, each with the sign it is summed with: 1 where it is
# added and -1 where it is taken away.
type Parts = Set[tuple[str, int]]

# How far two amounts may be apart, as a share, and still be one: totals are
# printed rounded.
_ROUNDED_BY: float = 0.005


def one_amount(one: int, other: int, *, beside: int) -> bool:
    """Say whether two amounts are one, printed rounded, held against the size of a third."""
    return abs(one - other) <= _ROUNDED_BY * abs(beside)


def amounts_by_period(report: Report) -> dict[Period, dict[str, int]]:
    """Return a report's amounts for the company as a whole, by period and by tag as written."""
    by_period: dict[Period, dict[str, int]] = {}
    for (_, first, last), fact in report.facts.items():
        if first is not None:
            by_period.setdefault((first, last), {})[fact.tag] = fact.value
    return by_period


def statement_sums(report: Report, statement: StatementKind) -> list[tuple[str, Parts]]:
    """Return the sums of a report whose total one of its statements shows, each with its parts."""
    shown = report.view.lines.get(statement, frozenset())
    return [(total, parts) for total, parts in report.view.signed.items() if total in shown]


def income_sums(report: Report) -> list[tuple[str, Parts]]:
    """Return the sums of a report whose total its income statement shows, each with its parts."""
    return statement_sums(report, StatementKind.INCOME)


def adds_up(total: str, parts: Parts, amounts: Mapping[str, int], *, beside: int) -> bool:
    """Say whether the company's own amounts of a period add up by a sum.

    A sum is believed only where they do. A subsidiary filed in the same
    report has sums of its own under the same tags: by those of Sempra's
    utilities the tax would be taken from a note's 1,789 million, which is no
    sum of Sempra.

    Args:
        total: The line the sum adds up to.
        parts: The lines it adds and takes away. One the period has no
            amount for counts as zero.
        amounts: The period's amounts, by tag.
        beside: The amount the rounding is held against.
    """
    if total not in amounts:
        return False
    added = sum(weight * amounts.get(tag, 0) for tag, weight in parts)
    return one_amount(added, amounts[total], beside=beside)


def with_subtotals(
    parts: Parts, amounts: Mapping[str, int], signed: Mapping[str, Parts]
) -> Mapping[str, int]:
    """Give the parts of a sum that a period states no amount for the sum of their own parts.

    PACCAR takes its costs and expenses off its revenues, and states no
    amount for them: they are a subtotal of the report's sums that no line
    prints. Its own sum adds them up from the lines the statement does
    print, however deep. A part no sum makes up stays without an amount.

    The reading of the tax (``tax_sums``) does not use this: every saved
    answer on it was judged by the amounts a report states, and to believe
    more sums there is a decision of its own.

    Args:
        parts: The parts of the sum.
        amounts: The period's amounts, by tag.
        signed: The report's own sums: for each total, its parts.

    Returns:
        The period's amounts, with those worked out so.
    """

    def worked_out(tag: str, above: frozenset[str]) -> int | None:
        if tag in amounts:
            return amounts[tag]
        if tag not in signed or tag in above:
            return None
        made = [(worked_out(part, above | {tag}), weight) for part, weight in signed[tag]]
        known = [amount * weight for amount, weight in made if amount is not None]
        return sum(known) if known else None

    filled = dict(amounts)
    for tag, _ in parts:
        amount = worked_out(tag, frozenset())
        if amount is not None:
            filled[tag] = amount
    return filled


def signs_under(report: Report, total: str) -> dict[str, int]:
    """Return the sign each line has in a total by a report's own sums, however deep.

    A line taken away from a line that is taken away is added. The first way
    to a line is the one kept.

    Args:
        report: The report.
        total: The total, by its tag as the report's sums write it.

    Returns:
        For each line under the total, by what its tag is matched by: 1
        where the report adds it to the total, -1 where it takes it away.
    """
    found: dict[str, int] = {}
    waiting = [(part, sign) for part, sign in report.view.signed.get(total, ())]
    while waiting:
        tag, sign = waiting.pop()
        if tag_key(tag) in found:
            continue
        found[tag_key(tag)] = sign
        waiting.extend((part, sign * weight) for part, weight in report.view.signed.get(tag, ()))
    return found


class SaidBySums[Said]:
    """What each report's own sums say of its periods, the oldest report first."""

    def __init__(self, reports: Sequence[tuple[str, Mapping[Period, Said]]]) -> None:
        """Take what the sums of each report say.

        Args:
            reports: Each report by its filing number, the oldest first, with
                what its sums say by period.
        """
        self._reports: tuple[tuple[str, Mapping[Period, Said]], ...] = tuple(reports)
        self._place: dict[str, int] = {
            filing: index for index, (filing, _) in enumerate(self._reports)
        }

    def of_period(self, filing: str, period: Period) -> list[Said]:
        """Return what the reports say of a period, from the one it is read from on.

        Args:
            filing: The report the period is read from. An older one says
                nothing; one that is not among the company's lets every
                report speak.
            period: The period.
        """
        since = self._reports[self._place.get(filing, 0) :]
        return [said[period] for _, said in since if period in said]

    def of(self, each: DayRead) -> list[Said]:
        """Return what the reports that may speak say of a period, the oldest first.

        The newest report that states the period is asked, since the latest
        report wins: Kimberly-Clark's 2023 is 1,606 million by its report
        for 2025, and 2,021 under the tag its older reports use. A report
        older than the one the period is read from says nothing: a quarter
        may be worked out of what a later report restated, which only older
        ones state by itself.

        Args:
            each: The period, as an answer reads it. One without a first day
                has no amount, and nothing is said of it.
        """
        if each.first_day is None:
            return []
        return self.of_period(each.filing, (each.first_day, each.day))


def said_by_sums[Said](
    filings: CompanyFilings, read: Callable[[Report], Mapping[Period, Said]]
) -> SaidBySums[Said]:
    """Read what the sums of each report of a company say, the oldest report first.

    Args:
        filings: The company and its reports.
        read: What is read from one report's sums, by period.
    """
    return SaidBySums([(report.printed.report.filing, read(report)) for report in filings.reports])
