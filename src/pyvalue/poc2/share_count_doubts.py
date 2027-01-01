"""What is doubted of an answer on the share count, beside what any figure is asked (ADR 0168).

A count of shares has no sum of a report to be held against: an income
statement adds nothing up to it. Its doubts are about which average is
named, about two counts added together, and about what the basis rule found
(ADR 0169).

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from datetime import date
from fractions import Fraction

from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.doubts import Doubt, listed
from pyvalue.poc2.flow_doubts import outside_the_statement
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.lines import Stated
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.share_count import is_a_standard_count, is_basic, is_diluted

# How far a fiscal year's count may stand from the year before it, on one
# basis, before it is asked about: more than one and a half times it, or
# under two thirds of it. A company that pays for a large takeover in shares
# comes near it, and a split no report states again passes it.
_MOST_GROWTH: Fraction = Fraction(3, 2)


def _periods(read: PeriodsRead) -> list[tuple[DayRead, bool]]:
    """Return every period that has a count, each with whether it is a fiscal year."""
    return [
        (each, of_a_year)
        for periods, of_a_year in ((read.years, True), (read.quarters, False))
        for each in periods
        if each.state is DayState.READ
    ]


def _stated_for(line: FlowLine, day: date, of_a_year: bool) -> Stated | None:
    """Return what a line states for the period that ends on a day; None where it states none."""
    amounts: Mapping[date, Stated] = line.by_year if of_a_year else line.by_day
    return amounts.get(day)


def none_refused(read: PeriodsRead) -> list[Doubt]:
    """Refuse every period an answer says the company has no shares in."""
    days = sorted(
        {each.day for each in (*read.years, *read.quarters) if each.state is DayState.NONE}
    )
    if not days:
        return []
    return [
        Doubt(
            "count:none",
            f"For the periods that end on {listed(days)} the answer says 'none'. Every company "
            "has shares: name the line of the average diluted count for them, or say "
            "'not_stated' where no report states it.",
            refused=True,
        )
    ]


def not_above_zero(read: PeriodsRead) -> list[Doubt]:
    """Refuse a period whose count is zero or below."""
    days = sorted({each.day for each, _ in _periods(read) if (each.value or 0) <= 0})
    if not days:
        return []
    return [
        Doubt(
            "zero",
            f"The lines named give no share, or fewer, for the periods that end on "
            f"{listed(days)}. A count of shares is above zero: name the line of the average "
            "diluted count, with '+'.",
            refused=True,
        )
    ]


def basic_named(lines: Sequence[FlowLine], read: PeriodsRead) -> list[Doubt]:
    """Refuse a basic average read for a period a report states a diluted average for.

    Args:
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
    """
    by_name = {line.written: line for line in lines}
    diluted = [line for line in lines if is_diluted(line.text)]
    found: dict[str, list[date]] = {}
    for each, of_a_year in _periods(read):
        if not any(_stated_for(line, each.day, of_a_year) for line in diluted):
            continue
        for part in each.parts:
            line = by_name.get(part.written)
            if part.tag and is_basic(part.tag.lower() if line is None else line.text):
                found.setdefault(part.written, []).append(each.day)
    return [
        Doubt(
            f"basic:{written}",
            f"The answer reads {written}, a basic average, for the periods that end on "
            f"{listed(sorted(set(days)))}, and a report states a diluted average for them. The "
            "figure is the diluted one: name its line for those periods.",
            refused=True,
        )
        for written, days in sorted(found.items())
    ]


def diluted_beside(lines: Sequence[FlowLine], read: PeriodsRead) -> list[Doubt]:
    """Ask about a diluted average of an income statement that a period does not read.

    Never the same count under another tag, never what another report
    states for the period, and never a part of the company where the period
    reads a line of the company as a whole.

    Args:
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
    """
    others = [line for line in lines if line.on_sheet and line.part is None]
    found: dict[str, tuple[FlowLine, list[date]]] = {}
    for each, of_a_year in _periods(read):
        named = {part.written for part in each.parts}
        counts = {part.value for part in each.parts}
        for line in others:
            stated = _stated_for(line, each.day, of_a_year)
            if stated is None or line.written in named or not is_diluted(line.text):
                continue
            # Another report's statement of the period is no second line: a
            # year of loss is stated under the one tag for both averages,
            # and again under the diluted one once a later year has a profit.
            if stated.value in counts or stated.filing != each.filing:
                continue
            found.setdefault(line.written, (line, []))[1].append(each.day)
    return [
        Doubt(
            f"beside:{written}",
            f"An income statement prints {line.label} ({written}) for the periods that end on "
            f"{listed(sorted(set(days)))}, a diluted average by its name, and the answer reads "
            "another line for them. Name it in the other's place, or say under this key why it "
            "is not the company's share count.",
        )
        for written, (line, days) in sorted(found.items())
    ]


def two_counts_added(read: PeriodsRead) -> list[Doubt]:
    """Ask about two lines one report states for one period, which the answer adds up.

    Two lines are together the count where each counts shares the other
    does not: two classes of share. They are not where both count the same
    shares, as the equivalent of one class and of another.

    Args:
        read: The figure for every wanted period, as the answer gives it.
    """
    found: dict[tuple[str, ...], tuple[str, list[date]]] = {}
    for each, _ in _periods(read):
        stated = sorted(
            (part.written, part.value) for part in each.parts if part.tag and part.value
        )
        if len(stated) < 2:
            continue
        names = tuple(written for written, _ in stated)
        words = ", ".join(f"{written} {millions(value)} million" for written, value in stated)
        found.setdefault(names, (words, []))[1].append(each.day)
    return [
        Doubt(
            f"two:{'+'.join(names)}",
            f"For the periods that end on {listed(sorted(set(days)))} one report states "
            f"{' and '.join(names)}, and the answer adds them up: {words}. Two lines are "
            "together the share count only where each counts shares the other does not, as two "
            "classes of share do. Where they count the same shares, in two units or for the "
            "basic and the diluted average, name one of them. Where they are two classes, say "
            "so under this key.",
        )
        for names, (words, days) in sorted(found.items())
    ]


def years_that_jump(read: PeriodsRead) -> list[Doubt]:
    """Ask about a fiscal year whose count stands far from the year before it, on one basis."""
    counted = [each for each in read.years if each.state is DayState.READ and each.value]
    found: list[Doubt] = []
    for before, after in zip(counted, counted[1:], strict=False):
        assert before.value is not None and after.value is not None
        ratio = Fraction(after.value, before.value)
        if 1 / _MOST_GROWTH <= ratio <= _MOST_GROWTH:
            continue
        found.append(
            Doubt(
                f"jump:{after.day.isoformat()}",
                f"The fiscal year to {after.day.isoformat()} counts {millions(after.value)} "
                f"million shares and the year to {before.day.isoformat()} "
                f"{millions(before.value)} million, {float(ratio):.2f} times as many, after "
                "code put both on one basis. Say under this key what happened: shares given "
                "for a takeover or bought back, or a split no report states again. Where the "
                "line named is not the same count in both years, mend the lines.",
            )
        )
    return found


def basis_unclear(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Ask about a report that states earlier periods again at ratios that are not one number."""
    if read.basis is None:
        return []
    return [
        Doubt(
            f"basis:{filings.reports[each.report].printed.report.filing}",
            f"The report {filings.reports[each.report].printed.report.filing} states earlier "
            f"periods again at between {float(each.lowest):.3f} and {float(each.highest):.3f} "
            "times what earlier reports stated for them. A split moves every period by one "
            "ratio, so code took no ratio from this report, and the counts before it are as "
            "they were stated. Say under this key what the report did: a change of an "
            "accounting rule, a correction. Where the line named is not the same count in "
            "both reports, mend the lines.",
        )
        for each in read.basis.unclear
    ]


def outside_and_no_standard_tag(lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Ask about a named line that stands on no income statement, unless its tag says what it is.

    Many companies print their earnings per share on the income statement
    and the average number of shares in a note. Under one of the two
    standard tags that line is the figure wherever it stands.
    """
    return [
        doubt
        for doubt in outside_the_statement(lines, answer)
        if not is_a_standard_count(doubt.key.partition(":")[2])
    ]


def share_count_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on the share count, beside what any figure is asked.

    Args:
        filings: The company and its reports, read in shares.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods. Not looked at.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer. Not looked at: the reading says all of it.
    """
    return [
        *none_refused(read),
        *not_above_zero(read),
        *basic_named(lines, read),
        *diluted_beside(lines, read),
        *two_counts_added(read),
        *years_that_jump(read),
        *basis_unclear(filings, read),
        *outside_and_no_standard_tag(lines, answer),
    ]
