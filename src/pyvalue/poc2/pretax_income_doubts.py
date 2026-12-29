"""The doubts of pretax income (ADR 0146), one of which operating profit has too.

Those any figure of a period has are in ``flow_doubts``. What is of pretax
income alone:

- a report's own sum takes the income tax from another line than the one the
  answer reads (``taxed``);
- a year's income before tax is read from a note, and the statement prints
  another (``pretax``).

An operating profit worked out from pretax income is asked both, of the
pretax income it is worked out from (ADR 0147).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

from pyvalue.poc.filings import CompanyFilings, Report, label_of, statement_labels
from pyvalue.poc2.doubts import Doubt, listed
from pyvalue.poc2.flow_doubts import answered_none
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.pretax_income import speaks_of_pretax_income
from pyvalue.poc2.reading import Answer, DayRead, Part
from pyvalue.sources.sec import StatementKind

# How the standard tag of income before tax and before equity earnings ends.
_BEFORE_EQUITY: str = "BeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"

# How a tag of the company's income tax is told in a sum of its statement.
_TAX: str = "incometax"

# How far two amounts may be apart, as a share, and still be one: totals are
# printed rounded.
_ROUNDED_BY: float = 0.005

# The income statement's lines a report takes its income tax from, by period:
# each by its tag, with its amount.
type Taxed = Mapping[tuple[date, date], Mapping[str, int]]

# What of a period is its income before tax: the amount and the lines it is
# read from; None where the period has none to ask about.
type PretaxOf = Callable[[DayRead], tuple[int, Sequence[Part]] | None]


def taxed_lines(report: Report) -> Taxed:
    """Say from which line of its income statement a report takes the income tax, by period.

    The report's own sums say it: a profit after tax is one line plus, and
    the income tax minus. Which line that is cannot be told by a list: it is
    before equity earnings at Sempra and after them at Berkshire Hathaway,
    and PayPal tags it as a net income.

    A sum is believed only where the company's own amounts add up by it. A
    subsidiary filed in the same report has sums of its own under the same
    tags: by those of Sempra's utilities the tax would be taken from a
    note's 1,789 million, which is no sum of Sempra.
    """
    labels = statement_labels(report, StatementKind.INCOME)
    shown = report.view.lines.get(StatementKind.INCOME, frozenset())

    def is_pretax(tag: str) -> bool:
        return speaks_of_pretax_income(f"{labels.get(tag) or label_of(report, tag)} {tag}".lower())

    # Each sum that takes the tax from such a line: its total, its parts, and
    # the lines the tax is taken from.
    sums = [
        (total, parts, before)
        for total, parts in report.view.signed.items()
        if total in shown
        and (before := [tag for tag, weight in parts if weight > 0 and is_pretax(tag)])
        and any(
            weight < 0 and _TAX in name_of(tag).lower() and not is_pretax(tag)
            for tag, weight in parts
        )
    ]
    by_period: dict[tuple[date, date], dict[str, int]] = {}
    for (_, first, last), fact in report.facts.items():
        if first is not None:
            by_period.setdefault((first, last), {})[fact.tag] = fact.value
    found: dict[tuple[date, date], dict[str, int]] = {}
    for period, amounts in by_period.items():
        for total, parts, before in sums:
            stated = [tag for tag in before if tag in amounts]
            if total not in amounts or not stated:
                continue
            added = sum(weight * amounts.get(tag, 0) for tag, weight in parts)
            if _one_amount(added, amounts[total], beside=amounts[stated[0]]):
                found.setdefault(period, {}).update({tag: amounts[tag] for tag in stated})
    return found


def _one_amount(one: int, other: int, *, beside: int) -> bool:
    """Say whether two amounts are one, printed rounded, held against the size of a third."""
    return abs(one - other) <= _ROUNDED_BY * abs(beside)


def _all_of_it(each: DayRead) -> tuple[int, Sequence[Part]] | None:
    """Return a period of pretax income as its own income before tax: all of it."""
    return None if each.value is None else (each.value, each.parts)


def taxed_elsewhere(
    filings: CompanyFilings,
    read: PeriodsRead,
    pretax_of: PretaxOf = _all_of_it,
    *,
    mend: str = "Name it alone for them.",
) -> list[Doubt]:
    """Refuse a period read from another line than the one the income tax is taken from.

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.
        pretax_of: What of a period is its income before tax. All of it for
            pretax income; for an operating profit that is worked out, the
            pretax income it is worked out from.
        mend: What the answer is told to do, in words.

    The newest report that states the period is asked, since the latest
    report wins: Kimberly-Clark's 2023 is 1,606 million by its report for
    2025, and 2,021 under the tag its older reports use. A report older than
    the one the period is read from says nothing: a quarter may be worked out of what a later
    report restated, which only older ones state by itself. Kimberly-Clark's
    first quarter of 2024 is 643 million without the business it no longer
    continues, and 781 in the reports of the time, under another tag.

    A period read from that line alone is right, whatever its amount: CoStar
    prints 6.7 million one year and 7 the next, when it rounds to millions.
    """
    taxed = [(report.printed.report.filing, taxed_lines(report)) for report in filings.reports]
    place = {filing: index for index, (filing, _) in enumerate(taxed)}
    found: dict[tuple[str, str], list[date]] = {}

    def other_line(each: DayRead) -> str | None:
        """Name the line the newest report takes the tax from, where the period reads another."""
        pretax = pretax_of(each)
        if each.first_day is None or pretax is None:
            return None
        value, parts = pretax
        period = (each.first_day, each.day)
        since = taxed[place.get(each.filing, 0) :]
        stated = [lines[period] for _, lines in since if period in lines]
        if not stated or (len(parts) == 1 and parts[0].tag in stated[-1]):
            return None
        if any(_one_amount(value, amount, beside=amount) for amount in stated[-1].values()):
            return None
        return min(stated[-1])

    for each in (*read.years, *read.quarters):
        line = other_line(each)
        pretax = pretax_of(each)
        if line is not None and pretax is not None:
            written = " + ".join(sorted(part.written for part in pretax[1]))
            found.setdefault((written, line), []).append(each.day)
    return [
        Doubt(
            f"taxed:{written}",
            f"For the periods that end on {listed(sorted(set(days)))} the answer reads {written}, "
            "which is not the amount the income statement takes the income tax from there: that "
            f"is {line}. {mend}",
            refused=True,
        )
        for (written, line), days in found.items()
    ]


def _pretax_beside(report: Report, period: tuple[date, date], tag: str, taxed: Taxed) -> str | None:
    """Return the pretax income a report prints where a tag states another; None where none does.

    Both amounts are the one report's, for one period, so that a year a later
    report restates is not taken for two lines.
    """
    of_period = {
        fact.tag: fact.value
        for (_, first, last), fact in report.facts.items()
        if (first, last) == period and speaks_of_pretax_income(f":{name_of(fact.tag)}".lower())
    }
    shown = report.view.lines.get(StatementKind.INCOME, frozenset())
    printed = {each: value for each, value in of_period.items() if each in shown}
    # A subsidiary filed in the same report may print its own income under the
    # note's tag, so that the tag stands on an income statement too. The
    # line the report takes the tax from settles it, and where no sum says,
    # the standard tag that says it is before equity earnings.
    settled = {each: value for each, value in printed.items() if each in taxed.get(period, {})}
    if not settled:
        settled = {each: value for each, value in printed.items() if each.endswith(_BEFORE_EQUITY)}
    printed = settled or printed
    if tag not in of_period or tag in printed or of_period[tag] in printed.values():
        return None
    return min(printed, default=None)


def pretax_of_a_note(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a year read from a note's pretax income where the statement prints another.

    Sempra prints its income before income taxes and equity earnings, 1,169
    million in 2025, and a note adds the equity earnings to it: 1,789.
    """
    found: dict[tuple[str, str], list[date]] = {}
    newest_first = [(report, taxed_lines(report)) for report in reversed(filings.reports)]
    for each in read.years:
        if each.first_day is None:
            continue
        for part in each.parts:
            if part.breakdown is not None or not part.tag:
                continue
            others = (
                _pretax_beside(report, (each.first_day, each.day), part.tag, taxed)
                for report, taxed in newest_first
            )
            other = next((line for line in others if line is not None), None)
            if other is not None:
                found.setdefault((part.tag, other), []).append(each.day)
    return [
        Doubt(
            f"pretax:{tag}",
            f"For the fiscal years that end on {listed(sorted(set(days)))} the answer reads {tag} "
            f"for income before tax, and the income statement prints another line for it, "
            f"{line}, with another amount. Name that one.",
            refused=True,
        )
        for (tag, line), days in found.items()
    ]


def pretax_income_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on pretax income, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list. Not looked at.
        calendar: The wanted periods. Not looked at.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    return [
        *answered_none(answer, "Name the line before the income tax."),
        # The name of a line is asked only where no sum tells it is wrong.
        *(taxed_elsewhere(filings, read) or pretax_of_a_note(filings, read)),
    ]
