"""The doubts of income tax (ADR 0148).

Those any figure of a period has are in ``flow_doubts``. What is of income
tax alone, both told by the reports' own sums (``tax_sums``):

- a report takes another line off its pretax income than the one the answer
  reads, or the same line with its sign turned (``tax``); the same key
  refuses a 'none' for a period a report states an income tax for;
- the answer says the company is charged no income tax in a period, and no
  sum of a report shows it (``zero``).

Author: Emre Tezel
"""

from collections.abc import Sequence
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.doubts import Doubt, listed
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.income_tax import can_be_income_tax
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.tax_sums import TaxSum, TaxSums, one_amount, tax_sums
from pyvalue.statements.periods import NEAR

# What a period is called whose tax the sums show to be zero.
_NO_TAX: str = "no line: the profit after tax is the income before tax there"


def _other_line(each: DayRead, stated: Sequence[TaxSum]) -> str | None:
    """Name what the newest sum takes off as tax, where a period reads something else.

    Args:
        each: The period, as the answer reads it.
        stated: What each report that may speak says of the period by its
            own sum, the oldest first.

    A period read from that line alone, added, is right whatever its amount:
    a later report may round it. Any other reading has to come to the same
    amount, which a turned sign does not, nor one of two lines the sum takes
    off together.
    """
    if not stated or each.value is None:
        return None
    newest = stated[-1]
    alone = each.parts[0] if len(each.parts) == 1 else None
    if alone is not None and set(newest.tax) == {alone.tag} and alone.weight > 0:
        return None
    if one_amount(each.value, newest.taken_off, beside=newest.taken_off):
        return None
    return " + ".join(sorted(newest.tax)) or _NO_TAX


def taken_off_elsewhere(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a period read from another line than the one taken off the pretax income.

    The newest report that states the period is asked, since the latest
    report wins, and none older than the one the period is read from: a
    quarter may be worked out of what a later report restated, which only
    older ones state by itself (as for pretax income, ADR 0146).

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.
    """
    sums = [(report.printed.report.filing, tax_sums(report)) for report in filings.reports]
    place = {filing: index for index, (filing, _) in enumerate(sums)}
    found: dict[tuple[str, str], list[date]] = {}
    for each in (*read.years, *read.quarters):
        if each.first_day is None or each.state is not DayState.READ:
            continue
        period = (each.first_day, each.day)
        since = sums[place.get(each.filing, 0) :]
        line = _other_line(
            each, [by_period[period] for _, by_period in since if period in by_period]
        )
        if line is not None:
            written = " + ".join(sorted(part.written for part in each.parts))
            found.setdefault((written, line), []).append(each.day)
    return [
        Doubt(
            f"tax:{written}",
            f"For the periods that end on {listed(sorted(set(days)))} the answer reads {written}, "
            "which is not what the income statement takes off its income before income taxes "
            f"there: that is {line}. Name it alone for them, with '+'; where there is no line, "
            "answer 'none' for them.",
            refused=True,
        )
        for (written, line), days in sorted(found.items())
    ]


def _stated_tax(
    day: date, years: bool, on_statement: Sequence[FlowLine], sums: Sequence[TaxSums]
) -> tuple[str | None, bool]:
    """Say what the reports state of the income tax of a period that ends on a day.

    Args:
        day: The period's last day.
        years: Whether the period is a fiscal year.
        on_statement: The lines of the income statements that can be the tax.
        sums: What each report's own sums say, by period.

    Returns:
        The line that states an income tax for it, None where none does; and
        whether a report's sum shows the profit after tax to be the pretax
        income there, with no tax taken off.
    """
    for line in on_statement:
        if day in (line.by_year if years else line.by_day):
            return line.written, False
    ending = [
        each
        for by_period in sums
        for (_, last), each in by_period.items()
        if abs(last - day) < NEAR
    ]
    with_tax = [each for each in ending if each.tax]
    if with_tax:
        return min(with_tax[-1].tax), False
    return None, bool(ending)


def none_unproven(
    filings: CompanyFilings, lines: Sequence[FlowLine], read: PeriodsRead
) -> list[Doubt]:
    """Look at the periods an answer gives no income tax: refuse a stated one, ask of the rest.

    A company that is charged no income tax prints no line for it, or a dash
    in it, and its profit after tax is its pretax income: Revolution
    Medicines in 2018. Where a report's own sum shows that, nothing is
    asked. Where a report states an income tax for the period, be it zero,
    the line is the answer and 'none' is refused.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
    """
    on_statement = [line for line in lines if line.on_sheet and can_be_income_tax(line)]
    sums = [tax_sums(report) for report in filings.reports]
    stated: dict[str, list[date]] = {}
    unproven: list[date] = []
    periods = [*((each, True) for each in read.years), *((each, False) for each in read.quarters)]
    for each, years in periods:
        if each.state is not DayState.NONE:
            continue
        line, shown = _stated_tax(each.day, years, on_statement, sums)
        if line is not None:
            stated.setdefault(line, []).append(each.day)
        elif not shown:
            unproven.append(each.day)
    doubts = [
        Doubt(
            "tax:none",
            f"For the periods that end on {listed(sorted(set(days)))} the answer says 'none', and "
            f"a report states an income tax for them: {line}. Name it for them, with '+'.",
            refused=True,
        )
        for line, days in sorted(stated.items())
    ]
    if unproven:
        doubts.append(
            Doubt(
                "zero",
                f"For the periods that end on {listed(sorted(set(unproven)))} the answer says "
                "'none', and no sum of a report shows that the profit after tax is the income "
                "before tax there. Say where the income statement shows that no income tax is "
                "charged.",
            )
        )
    return doubts


def income_tax_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on income tax, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods. Not looked at.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer. Not looked at: the reading says all of it.
    """
    return [*taken_off_elsewhere(filings, read), *none_unproven(filings, lines, read)]
