"""The doubts of net income (ADR 0155).

Those any figure of a period has are in ``flow_doubts``. What is of net
income alone:

- a report's own sums end in another line than the one the answer reads
  (``bottom``, told by ``net_income_sums``): the part of the company's own
  shareholders where outside owners have a part too, the profit of the
  continuing business where a sold one follows, the income left to common
  shareholders, a year a later report restated, a turned sign;
- the answer says the company had no net income in a period
  (``bottom:none``): every income statement prints one.

A net income below zero is not doubted: it is a loss.

Author: Emre Tezel
"""

from collections.abc import Sequence
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.doubts import Doubt, listed
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.net_income_sums import BottomSum, bottom_sums
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.sums import one_amount, said_by_sums


def _other_line(each: DayRead, stated: Sequence[BottomSum]) -> str | None:
    """Name the line the newest sums end in, where a period reads something else.

    Args:
        each: The period, as the answer reads it.
        stated: What each report that may speak says of the period by its
            own sums, the oldest first.

    A period read from that line alone, added and for the company as a
    whole, is right whatever its amount: a later report may round it. Any
    other reading has to come to the same amount. The part of the company's
    own shareholders does where there are no outside owners, and not where
    there are.
    """
    if not stated or each.value is None:
        return None
    newest = stated[-1]
    plain = all(part.weight > 0 and part.breakdown is None for part in each.parts)
    if plain and {part.tag for part in each.parts} == {newest.line}:
        return None
    if one_amount(each.value, newest.amount, beside=newest.amount):
        return None
    return newest.line


def divided_elsewhere(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a period read from another amount than the last profit before it is divided.

    The newest report that states the period is asked, since the latest
    report wins, and none older than the one the period is read from
    (``sums.SaidBySums``).

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.
    """
    sums = said_by_sums(filings, bottom_sums)
    found: dict[tuple[str, str], list[date]] = {}
    for each in (*read.years, *read.quarters):
        if each.state is not DayState.READ:
            continue
        line = _other_line(each, sums.of(each))
        if line is not None:
            # A quarter worked out of two stretches reads each line twice.
            written = " + ".join(sorted({part.written for part in each.parts}))
            found.setdefault((written, line), []).append(each.day)
    return [
        Doubt(
            f"bottom:{written}",
            f"For the periods that end on {listed(sorted(set(days)))} the answer reads {written}, "
            "which is not the amount of the net income before a part of it is taken off for an "
            f"owner there: that is {line}. Name it alone for them, with '+'.",
            refused=True,
        )
        for (written, line), days in sorted(found.items())
    ]


def none_refused(read: PeriodsRead) -> list[Doubt]:
    """Refuse every period an answer gives no net income.

    Args:
        read: The figure for every wanted period, as the answer gives it.
    """
    days = sorted(
        {each.day for each in (*read.years, *read.quarters) if each.state is DayState.NONE}
    )
    if not days:
        return []
    return [
        Doubt(
            "bottom:none",
            f"For the periods that end on {listed(days)} the answer says 'none'. Every income "
            "statement prints a net income: name its line for them, with '+'.",
            refused=True,
        )
    ]


def net_income_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on net income, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list. Not looked at: the
            reports' own sums say which line it is.
        calendar: The wanted periods. Not looked at.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer. Not looked at: the reading says all of it.
    """
    return [*divided_elsewhere(filings, read), *none_refused(read)]
