"""The doubts of depreciation and amortisation (ADR 0159).

Those any figure of a period has are in ``flow_doubts``, with those of a
figure that cannot be below zero. What is of depreciation and amortisation
alone:

- a report's cash-flow statement prints a second line of the figure beside
  one the answer reads, and the answer does not name it (``beside``): CME
  Group prints "Amortization of purchased intangibles" beside
  "Depreciation and amortization", and the first trial read 108 million
  where 331 is right (ADR 0062, ADR 0109);
- the answer names a line whose printed name speaks of something that is
  not the figure by itself (``other``): the amortisation of contract costs,
  of debt costs, of discounts and premiums on investments, of lease assets
  or of content, an accretion, an impairment (the author's choice of
  2026-12-31). It is right only where the statement prints one line for
  the figure and it together;
- the answer says the company had no depreciation and amortisation in a
  period (``depreciation:none``): a company that owns anything depreciates
  it, and a period no report prints the figure for is 'not_stated'.

No sum of a report says what its depreciation and amortisation comes to, as
the change in cash says of the operating cash flow. So a second line is
told by its name, and the report's own sum is the guard: two lines that one
sum adds with one sign stand beside each other, and neither holds the
other. Without such a sum code raises nothing.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings, Report, statement_labels
from pyvalue.poc.mapping import tag_key
from pyvalue.poc2.depreciation import (
    named_as_the_figure,
    printed_name,
    speaks_of_something_else,
)
from pyvalue.poc2.doubts import Doubt, listed
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.reading import Answer, DayState
from pyvalue.poc2.sums import Parts, Period, amounts_by_period, statement_sums
from pyvalue.sources.sec import StatementKind


@dataclass(frozen=True, slots=True)
class _Sheet:
    """What one report's cash-flow statement says, read once.

    Attributes:
        labels: What the statement prints for each of its lines, by tag.
        sums: The sums whose total the statement shows, each with its parts.
        amounts: The report's amounts for the company as a whole, by period
            and by tag.
    """

    labels: Mapping[str, str]
    sums: Sequence[tuple[str, Parts]]
    amounts: Mapping[Period, Mapping[str, int]]


def _sheet(report: Report) -> _Sheet:
    """Read what one report's cash-flow statement prints, adds up and states."""
    return _Sheet(
        statement_labels(report, StatementKind.CASH_FLOW),
        statement_sums(report, StatementKind.CASH_FLOW),
        amounts_by_period(report),
    )


@dataclass(frozen=True, slots=True)
class _Beside:
    """A line of the figure a statement prints beside one that is read.

    Attributes:
        label: What the statement calls it.
        filing: The report whose statement prints it.
        period: The first period it was found for.
        amount: What the report states for it there.
        read: The lines the answer reads there, as written.
        days: The last day of every wanted period it is left out of.
    """

    label: str
    filing: str
    period: Period
    amount: int
    read: str
    days: list[date]


def _left_out(sheet: _Sheet, period: Period, read_here: frozenset[str]) -> dict[str, int]:
    """Name the lines of the figure a statement adds beside those read, each with its amount.

    Args:
        sheet: One report's cash-flow statement.
        period: The year to date.
        read_here: The lines the answer reads for it, by what their tags
            are matched by.

    Returns:
        Every line of the statement that one of its sums adds with the sign
        of a line that is read, that the report states an amount for in the
        period, that is not read, and whose printed name says it can be the
        figure or a part of it.
    """
    amounts = sheet.amounts.get(period, {})
    found: dict[str, int] = {}
    for _, parts in sheet.sums:
        signs = {weight for tag, weight in parts if tag_key(tag) in read_here}
        for tag, weight in parts:
            amount = amounts.get(tag)
            if (
                weight in signs
                and amount
                and tag_key(tag) not in read_here
                and tag in sheet.labels
                and named_as_the_figure(sheet.labels[tag].lower(), tag.lower())
            ):
                found[tag] = amount
    return found


def second_line_left_out(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Ask about a line of the figure a statement prints beside one the answer reads.

    Every stretch a period is made of is held against the cash-flow
    statement of the report it is read from: a quarter is two years to
    date, and a yearly and a quarterly report may print different lines.

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.

    Returns:
        One doubt a line, in the order of the lines' tags.
    """
    sheets: dict[str, _Sheet] = {}
    reports = {report.printed.report.filing: report for report in filings.reports}
    found: dict[str, _Beside] = {}
    for each in (*read.years, *read.quarters):
        if each.state is not DayState.READ:
            continue
        for stretch in each.stretches:
            report = reports.get(stretch.filing)
            if report is None:
                continue
            if stretch.filing not in sheets:
                sheets[stretch.filing] = _sheet(report)
            read_here = frozenset(tag_key(part.tag) for part in stretch.parts if part.tag)
            period = (stretch.first_day, stretch.last_day)
            sheet = sheets[stretch.filing]
            for tag, amount in _left_out(sheet, period, read_here).items():
                written = " + ".join(sorted({part.written for part in stretch.parts if part.tag}))
                found.setdefault(
                    tag, _Beside(sheet.labels[tag], stretch.filing, period, amount, written, [])
                ).days.append(each.day)
    return [
        Doubt(
            f"beside:{tag}",
            f"The cash-flow statement of the report {beside.filing} prints {beside.label} ({tag}), "
            f"{millions(beside.amount)} million for {beside.period[0].isoformat()} to "
            f"{beside.period[1].isoformat()}, and adds it up beside {beside.read}, which the "
            "answer reads there. The answer does not name it, for the periods that end on "
            f"{listed(sorted(set(beside.days)))}. Where it is depreciation of property or "
            "amortisation of an intangible asset, name it too, with '+', in the same line of the "
            "answer. Where it is not, say what it is under this key.",
        )
        for tag, beside in sorted(found.items())
    ]


def named_for_something_else(lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Ask about a named line whose printed name speaks of something that is not the figure.

    Args:
        lines: Every line the agent is shown in a list.
        answer: The answer.
    """
    by_key = {line.key: line for line in lines if line.part is None}
    named = sorted({tag_key(term.tag) for row in answer.rows for term in row.terms})
    return [
        Doubt(
            f"other:{line.tag}",
            f"The answer names {line.label} ({line.tag}), whose name speaks of something besides "
            "the depreciation of property and the amortisation of intangible assets. Such a line "
            "is the figure only where the cash-flow statement prints this one line for the "
            "figure and it together: then say so under this key, and it is read whole. Where "
            "the statement prints the figure on another line, take this one out.",
        )
        for line in (by_key[key] for key in named if key in by_key)
        if speaks_of_something_else(printed_name(line))
    ]


def none_refused(read: PeriodsRead) -> list[Doubt]:
    """Refuse every period an answer gives no depreciation and amortisation.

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
            "depreciation:none",
            f"For the periods that end on {listed(days)} the answer says 'none'. A company that "
            "owns anything depreciates it: name the line its cash-flow statement adds back for "
            "them, with '+'. A period no report prints the figure for is 'not_stated', never "
            "none.",
            refused=True,
        )
    ]


def depreciation_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on the figure, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods. Not looked at.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    return [
        *none_refused(read),
        *second_line_left_out(filings, read),
        *named_for_something_else(lines, answer),
    ]
