"""The doubts of revenue (ADR 0153).

Those any figure of a period has are in ``flow_doubts``. What is of revenue
alone:

- a report's own sum takes its costs off another line than the one the
  answer reads (``top``, told by ``revenue_sums``); the same key refuses a
  'none' for a period a report states a revenue for;
- the answer says the company had no revenue in a period, and no income
  statement shows the period (``zero``).

A revenue below zero is not doubted: an investment firm's total of revenues
is below zero in a quarter of losses, as printed (Blackstone).

Author: Emre Tezel
"""

from collections.abc import Sequence
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.doubts import Doubt, listed
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.revenue import can_be_revenue
from pyvalue.poc2.revenue_sums import TopSum, top_sums
from pyvalue.poc2.sums import one_amount, said_by_sums
from pyvalue.statements.periods import NEAR


def _other_lines(each: DayRead, stated: Sequence[TopSum]) -> str | None:
    """Name what the newest sum takes its costs off, where a period reads something else.

    Args:
        each: The period, as the answer reads it.
        stated: What each report that may speak says of the period by its
            own sum, the oldest first.

    A period read from those lines alone, each added and for the company as
    a whole, is right whatever its amount: a later report may round it. Any
    other reading has to come to the same amount, which a part of the total
    does not, nor a line before a deduction.
    """
    if not stated or each.value is None:
        return None
    newest = stated[-1]
    plain = all(part.weight > 0 and part.breakdown is None for part in each.parts)
    if plain and {part.tag for part in each.parts} == set(newest.top):
        return None
    if one_amount(each.value, newest.revenue, beside=newest.revenue):
        return None
    return " + ".join(sorted(newest.top))


def costs_taken_off_elsewhere(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a period read from another line than the one the costs are taken off.

    The newest report that states the period is asked, since the latest
    report wins, and none older than the one the period is read from
    (``sums.SaidBySums``).

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.
    """
    sums = said_by_sums(filings, top_sums)
    found: dict[tuple[str, str], list[date]] = {}
    for each in (*read.years, *read.quarters):
        if each.state is not DayState.READ:
            continue
        lines = _other_lines(each, sums.of(each))
        if lines is not None:
            # A quarter worked out of two stretches reads each line twice.
            written = " + ".join(sorted({part.written for part in each.parts}))
            found.setdefault((written, lines), []).append(each.day)
    return [
        Doubt(
            f"top:{written}",
            f"For the periods that end on {listed(sorted(set(days)))} the answer reads {written}, "
            "which is not the amount the income statement takes its costs off there: that is "
            f"{lines}. Name it alone for them, with '+'.",
            refused=True,
        )
        for (written, lines), days in sorted(found.items())
    ]


def _stated_revenue(
    filings: CompanyFilings, day: date, years: bool, on_statement: Sequence[FlowLine]
) -> tuple[str | None, bool]:
    """Say what the reports state of the revenue of a period that ends on a day.

    Args:
        filings: The company and its reports.
        day: The period's last day.
        years: Whether the period is a fiscal year.
        on_statement: The lines of the income statements that can be revenue.

    Returns:
        The line that states a revenue for it, None where none does: the
        largest of them, which is the total where a statement prints its
        kinds of revenue too. And whether an income statement shows a period
        that ends on the day, so that it would print a revenue if there were
        one.
    """
    stated = [
        (amounts[day].value, line.written)
        for line in on_statement
        if day in (amounts := line.by_year if years else line.by_day)
    ]
    if stated:
        return max(stated)[1], False
    shown = any(
        abs(last - day) < NEAR
        for report in filings.reports
        if not report.pages_only
        for _, last in report.flow_periods
    )
    return None, shown


def none_unproven(
    filings: CompanyFilings, lines: Sequence[FlowLine], read: PeriodsRead
) -> list[Doubt]:
    """Look at the periods an answer gives no revenue: refuse a stated one, ask of the rest.

    A company that sells nothing yet prints no revenue line: Revolution
    Medicines in five of its reports. Where an income statement shows the
    period and states no revenue for it, nothing is asked. Where a report
    states a revenue for the period, be it zero, the line is the answer and
    'none' is refused.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
    """
    on_statement = [line for line in lines if line.on_sheet and can_be_revenue(line)]
    stated: dict[str, list[date]] = {}
    unproven: list[date] = []
    periods = [*((each, True) for each in read.years), *((each, False) for each in read.quarters)]
    for each, years in periods:
        if each.state is not DayState.NONE:
            continue
        line, shown = _stated_revenue(filings, each.day, years, on_statement)
        if line is not None:
            stated.setdefault(line, []).append(each.day)
        elif not shown:
            unproven.append(each.day)
    doubts = [
        Doubt(
            "top:none",
            f"For the periods that end on {listed(sorted(set(days)))} the answer says 'none', and "
            f"a report states a revenue for them: {line}. Name the line the income statement "
            "takes its costs off for them, with '+'.",
            refused=True,
        )
        for line, days in sorted(stated.items())
    ]
    if unproven:
        doubts.append(
            Doubt(
                "zero",
                f"For the periods that end on {listed(sorted(set(unproven)))} the answer says "
                "'none', and no income statement of a saved report shows them. Say where the "
                "reports show that the company had no revenue.",
            )
        )
    return doubts


def revenue_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on revenue, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods. Not looked at.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer. Not looked at: the reading says all of it.
    """
    return [*costs_taken_off_elsewhere(filings, read), *none_unproven(filings, lines, read)]
