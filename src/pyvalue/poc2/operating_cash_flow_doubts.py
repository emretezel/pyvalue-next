"""The doubts of operating cash flow (ADR 0157).

Those any figure of a period has are in ``flow_doubts``. What is of
operating cash flow alone:

- a report's change in cash is added up from other operating lines than the
  answer reads (``operating``, told by ``cash_flow_sums``): the cash of the
  continuing business where a sold one is printed beside it, a subtotal
  before the changes in working capital, a year a later report restated, a
  turned sign;
- a period is read by the continuing operations' part of a line, and the
  report states the same line for discontinued operations too
  (``operating:continuing``): Yum! Brands' reports of 2016 state every line
  of the cash-flow statement by the two parts only, and no sum of a report
  speaks of a line stated so;
- the answer says the company had no operating cash flow in a period
  (``operating:none``): every cash-flow statement prints one;
- the answer names a line for receivables the company sold
  (``operating:sold``): code adds it by itself (ADR 0137), so it would count
  twice.

A cash-flow statement states the year to date, so a quarter is two
stretches, and each is held against the sums of its own period. What code
adds for sold receivables is no part of what the sums are asked about.

An operating cash flow below zero is not doubted: the company used cash.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from datetime import date

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.poc2.cash_flow_sums import OperatingSum, operating_sums
from pyvalue.poc2.doubts import Doubt, listed
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.reading import Answer, DayState, Part, StretchRead, added_by_the_load
from pyvalue.poc2.sums import one_amount, said_by_sums
from pyvalue.statements.figures import Figure

# The lines code adds by itself in each report, by the report's filing
# number: each line by what its tag is matched by, with its sign.
type _Added = Mapping[str, Mapping[str, int]]

# How the two parts are told that a statement states its lines by, in the
# name of the part: the business that is left, and the one sold or closed.
_CONTINUING: str = "continuing"
_DISCONTINUED: str = "discontinued"


def _added(filings: CompanyFilings) -> _Added:
    """Return the lines for sold receivables that code adds, report by report."""
    return {
        report.printed.report.filing: added_by_the_load(report, Figure.OPERATING_CASH_FLOW)
        for report in filings.reports
    }


def _other_lines(own: Sequence[Part], stated: OperatingSum) -> str | None:
    """Name the lines a change in cash is added up from, where a stretch reads something else.

    Args:
        own: The lines the answer reads for the stretch, without what code
            adds for sold receivables.
        stated: What the report that may speak says of the stretch's period
            by its own sums.

    A stretch read from those lines alone, each added and for the company as
    a whole, is right whatever its amount: a later report may round it. Any
    other reading has to come to the same amount. The one total of a
    statement does under whatever tag, and the cash of the continuing
    business does not where a sold one is added beside it.
    """
    wanted = {tag_key(tag) for tag in stated.lines}
    plain = all(part.weight > 0 and part.breakdown is None for part in own)
    if plain and {tag_key(part.tag) for part in own} == wanted:
        return None
    amounts = [part.weight * part.value for part in own if part.value is not None]
    if len(amounts) < len(own):
        # A number quoted from a page has no amount of its own here.
        return None
    if one_amount(sum(amounts), stated.amount, beside=stated.amount):
        return None
    return " + ".join(sorted(stated.lines))


def from_another_line(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a period read from other lines than its change in cash is added up from.

    Every stretch a period is made of is asked about: the newest report that
    states the stretch's period, since the latest report wins, and none
    older than the one the stretch is read from (``sums.SaidBySums``). A
    stretch taken as first reported (ADR 0147) is held against its own
    report.

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.
    """
    sums = said_by_sums(filings, operating_sums)
    added = _added(filings)
    found: dict[tuple[str, str], list[date]] = {}
    for each in (*read.years, *read.quarters):
        if each.state is not DayState.READ:
            continue
        for stretch in each.stretches:
            said = sums.of_period(stretch.filing, (stretch.first_day, stretch.last_day))
            if not said:
                continue
            by_code = added.get(stretch.filing, {})
            own = [part for part in stretch.parts if tag_key(part.tag) not in by_code]
            lines = _other_lines(own, said[0] if each.first_reported else said[-1])
            if lines is not None:
                written = " + ".join(sorted({part.written for part in own}))
                found.setdefault((written, lines), []).append(each.day)
    return [
        Doubt(
            f"operating:{written}",
            f"For the periods that end on {listed(sorted(set(days)))} the answer reads {written} "
            "for a year to date, which is not the cash of operating activities that the report's "
            f"change in cash is added up from there: that is {lines}. Name that for them, each "
            "tag with '+', and nothing else.",
            refused=True,
        )
        for (written, lines), days in sorted(found.items())
    ]


def _axis(breakdown: str) -> str:
    """Return what a part of the company is a part by: the axis its name starts with."""
    return breakdown.partition("=")[0].lower()


def _sold_parts(report: Report, stretch: StretchRead) -> list[tuple[str, str]]:
    """Name the discontinued parts a stretch leaves out, each with the continuing part it reads.

    A part read for continuing operations has a counterpart where the
    stretch's report states the same tag, for the same period, by a part of
    the same axis whose name says discontinued operations, with an amount.
    """
    read_here = {
        (tag_key(part.tag), breakdown_key(part.breakdown))
        for part in stretch.parts
        if part.breakdown is not None
    }
    left_out: list[tuple[str, str]] = []
    for part in stretch.parts:
        if part.breakdown is None or part.weight < 0:
            continue
        if _CONTINUING not in part.breakdown.lower() or _DISCONTINUED in part.breakdown.lower():
            continue
        for (key, other, first, last), fact in report.parts.items():
            if (
                key == tag_key(part.tag)
                and (first, last) == (stretch.first_day, stretch.last_day)
                and (key, other) not in read_here
                and fact.breakdown is not None
                and _axis(fact.breakdown) == _axis(part.breakdown)
                and _DISCONTINUED in fact.breakdown.lower()
                and fact.value
            ):
                left_out.append((part.written, f"{fact.tag}[{fact.breakdown}]"))
    return left_out


def sold_business_left_out(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a period read by the continuing part of a line stated for a sold business too.

    The figure is as printed, with a sold business in it (the author's
    choice of 2026-12-31). Where a report states its operating cash by
    continuing and discontinued operations only, no sum speaks of it
    (``from_another_line``), so the part left out is told here.

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.
    """
    reports = {report.printed.report.filing: report for report in filings.reports}
    found: dict[tuple[str, str], list[date]] = {}
    for each in (*read.years, *read.quarters):
        if each.state is not DayState.READ:
            continue
        for stretch in each.stretches:
            report = reports.get(stretch.filing)
            for lines in () if report is None else _sold_parts(report, stretch):
                found.setdefault(lines, []).append(each.day)
    return [
        Doubt(
            f"operating:continuing:{written}",
            f"For the periods that end on {listed(sorted(set(days)))} the answer reads {written}, "
            "the part of continuing operations, and the report states the same line for "
            f"discontinued operations too: {other}. Discontinued operations are in the figure: "
            "name both parts for them, each with '+'.",
            refused=True,
        )
        for (written, other), days in sorted(found.items())
    ]


def none_refused(read: PeriodsRead) -> list[Doubt]:
    """Refuse every period an answer gives no operating cash flow.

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
            "operating:none",
            f"For the periods that end on {listed(days)} the answer says 'none'. Every cash-flow "
            "statement prints the cash of its operating activities: name its line for them, "
            "with '+'.",
            refused=True,
        )
    ]


def sold_receivables_named(filings: CompanyFilings, answer: Answer) -> list[Doubt]:
    """Refuse an answer that names a line code adds for receivables the company sold.

    Args:
        filings: The company and its reports.
        answer: The answer.
    """
    by_code = {key for lines in _added(filings).values() for key in lines}
    named = sorted(
        {
            term.tag
            for row in answer.rows
            for term in row.terms
            if term.breakdown is None and tag_key(term.tag) in by_code
        }
    )
    if not named:
        return []
    return [
        Doubt(
            "operating:sold",
            f"The answer names {' and '.join(named)}, a line for receivables the company sold. "
            "Code adds such a line by itself for every period a report states it: named here "
            "it counts twice. Take it out.",
            refused=True,
        )
    ]


def operating_cash_flow_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on operating cash flow, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list. Not looked at: the
            reports' own sums say which lines it is.
        calendar: The wanted periods. Not looked at.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    return [
        *from_another_line(filings, read),
        *sold_business_left_out(filings, read),
        *none_refused(read),
        *sold_receivables_named(filings, answer),
    ]
