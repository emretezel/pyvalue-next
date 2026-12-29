"""The doubts of a figure of a period: operating profit (ADR 0145).

An answer on a period is looked at as one on a day is (``doubts``): what fits
both is called here. What is its own:

- the company prints the line, and the answer works the figure out
  (``printed``), which refuses it; or another line of the income statement is
  named like the figure (``unnamed``);
- a named line stands on no income statement (``outside``), or joins
  interest with something else (``mixed``);
- an interest line is not taken back out of pretax income (``sign``);
- a year's income before tax is read from a note, and the statement prints
  another (``pretax``);
- the income statement prints interest the answer does not read
  (``interest``);
- one amount is read under two tags of one report (``same``);
- a period is read from interest alone (``alone``), or from pretax income
  alone where other periods have interest (``bare``);
- a year and the year to date taken from it are read from different lines,
  so that the last quarter is wrong (``uneven``).

A profit falls and rises, so a hole or a low is not asked about.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from datetime import date
from itertools import combinations

from pyvalue.poc.filings import CompanyFilings, Report, label_of, statement_labels
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.poc.overrides import RowKind
from pyvalue.poc2.doubts import (
    Doubt,
    counted_twice,
    held_by_sums,
    listed,
    named_whole,
    part_counted_twice,
    quoted_and_none,
    said_and_read,
    sum_beside_its_parts,
)
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead, stated_for
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.operating_profit import speaks_of_interest, speaks_of_pretax_income
from pyvalue.poc2.reading import Answer, DayRead, DayState, Made, Part
from pyvalue.sources.sec import StatementKind

# The standard tag of the operating line, by its name.
_OPERATING_LINE: str = "OperatingIncomeLoss"

# What tells interest that is revenue, which stays in the profit: that of
# client funds at ADP, that of its lending arm at Deere.
_REVENUE: tuple[str, ...] = ("revenue", "held for clients")

# What the standard tags of an interest expense and of an interest income
# begin with. Their amounts are above zero for an expense and for an income.
_EXPENSE_TAGS: tuple[str, ...] = ("InterestExpense",)
_INCOME_TAGS: tuple[str, ...] = (
    "InterestIncomeOther",
    "InterestIncomeExpense",
    "InvestmentIncomeInterest",
    "InvestmentIncomeNet",
    "InterestAndDividendIncome",
)


# How the standard tag of income before tax and before equity earnings ends.
_BEFORE_EQUITY: str = "BeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"

# Interest under this share of the profit is not asked about where it is
# missing: PulteGroup's is half a million of 2,500.
_TOO_SMALL: float = 0.01


def _is_small(parts: Sequence[Part], beside: int | None) -> bool:
    """Say whether some lines are together too small, beside a profit, to be asked about."""
    amounts = [abs(part.value) for part in parts if part.value is not None]
    return beside is not None and sum(amounts) < _TOO_SMALL * abs(beside)


def _periods_empty(read: PeriodsRead) -> list[Doubt]:
    """Refuse an answer that leaves a wanted quarter or year without an amount and a word."""
    quarters = [each.day for each in read.quarters if each.state is DayState.EMPTY]
    years = [each.day for each in read.years if each.state is DayState.EMPTY]
    if not quarters and not years:
        return []
    which = " and ".join(
        words
        for words in (
            f"the fiscal years that end on {listed(years)}" if years else "",
            f"the quarters that end on {listed(quarters)}" if quarters else "",
        )
        if words
    )
    return [
        Doubt(
            "empty",
            f"No amount for {which}. Name a line a report states for them, quote the number "
            "from a page, or say no report states it ('not_stated').",
            refused=True,
        )
    ]


def _none(answer: Answer) -> list[Doubt]:
    """Refuse an answer that a company has no operating profit: it has one, or a loss."""
    if all(row.kind is not RowKind.NOT_PRINTED for row in answer.rows):
        return []
    return [
        Doubt(
            "none",
            f"A line is read as 'none': the company would have no {answer.spec.name}. It has one "
            "or a loss. Where no operating line is printed, work the figure out.",
            refused=True,
        )
    ]


def _stated(
    filings: CompanyFilings, lines: Sequence[FlowLine], calendar: Calendar, answer: Answer
) -> list[Doubt]:
    """Refuse a line no report states for a period, or for none of the periods it is named for."""
    known = {line.key for line in lines if line.part is None}
    wanted = tuple(sorted({*calendar.quarters, *calendar.year_ends}))
    doubts: list[Doubt] = []
    for row in answer.rows:
        mine = [day for day in wanted if row.covers(day)]
        for term in row.terms:
            part = None if term.breakdown is None else breakdown_key(term.breakdown)
            key = tag_key(term.tag)
            written = term.tag if term.breakdown is None else f"{term.tag}[{term.breakdown}]"
            if (part is None and key not in known) or not stated_for(filings, key, part, wanted):
                doubts.append(
                    Doubt(
                        f"unknown:{written}",
                        f"No report states {written} for a wanted period. Write a tag as a tool "
                        "showed it.",
                        refused=True,
                    )
                )
            elif mine and not stated_for(filings, key, part, mine):
                doubts.append(
                    Doubt(
                        f"unused:{written}",
                        f"The answer names {written} for {mine[0].isoformat()} to "
                        f"{mine[-1].isoformat()}, and no report states it for any period that "
                        "ends there: the amounts are without it. Take it out, or give it the "
                        "days it is stated for.",
                        refused=True,
                    )
                )
    return doubts


def _printed_periods(filings: CompanyFilings) -> set[tuple[date, date]]:
    """Return the periods an income statement states the standard operating line for."""
    return {
        (first, last)
        for report in filings.reports
        for (_, first, last), fact in report.facts.items()
        if first is not None
        and name_of(fact.tag) == _OPERATING_LINE
        and fact.tag in report.view.lines.get(StatementKind.INCOME, frozenset())
    }


def _printed(
    filings: CompanyFilings, calendar: Calendar, read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Refuse a figure worked out for a year the company prints the operating line for.

    A closed year is asked as a whole, and the quarters of the running year
    by the year to date: where a later report states the line for an earlier
    year only, its quarters come out inside one longer row.
    """
    stated = _printed_periods(filings)
    worked = [
        each.day
        for each, year in zip(read.years, calendar.years, strict=True)
        if each.made is Made.WORKED_OUT and (year.first_day, each.day) in stated
    ]
    if calendar.running is not None:
        worked.extend(
            each.day
            for each in read.quarters
            if each.made is Made.WORKED_OUT and (calendar.running.first_day, each.day) in stated
        )
    if not worked:
        return []
    return [
        Doubt(
            "printed",
            f"The income statement prints an operating line ({_OPERATING_LINE}) for the periods "
            f"that end on {listed(worked)}, and the answer works the {answer.spec.name} out. Name "
            "that line alone for those fiscal years.",
            refused=True,
        )
    ]


def _unnamed(lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer) -> list[Doubt]:
    """Ask about a line of the income statement named like the figure where it is worked out."""
    named = {tag_key(term.tag) for row in answer.rows for term in row.terms}
    worked = {each.day for each in (*read.years, *read.quarters) if each.made is not Made.PRINTED}
    doubts: dict[str, Doubt] = {}
    for line in lines:
        # The standard line is asked by the periods it is printed for.
        if not line.on_sheet or line.key in named or name_of(line.tag) == _OPERATING_LINE:
            continue
        on = sorted((line.by_year.keys() | line.by_day.keys()) & worked)
        if on and answer.spec.naming.speaks(line.text):
            doubts[line.tag] = Doubt(
                f"unnamed:{line.tag}",
                f"The income statement prints {line.label} ({line.tag}) for periods that end on "
                f"{listed(on)}, its name speaks of an {answer.spec.naming.subject}, and the answer "
                "works the figure out there. Name it, or say why it is not the company's "
                f"{answer.spec.name}.",
            )
    return list(doubts.values())


def _pretax_beside(report: Report, period: tuple[date, date], tag: str) -> str | None:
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
    # standard tag that says it is before equity earnings then settles it.
    settled = {each: value for each, value in printed.items() if each.endswith(_BEFORE_EQUITY)}
    printed = settled or printed
    if tag not in of_period or tag in printed or of_period[tag] in printed.values():
        return None
    return min(printed, default=None)


def _pretax_of_a_note(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a year worked out from a note's pretax income where the statement prints another.

    Sempra prints its income before income taxes and equity earnings, 1,169
    million in 2025, and a note adds the equity earnings to it: 1,789.
    """
    found: dict[tuple[str, str], list[date]] = {}
    for each in read.years:
        if each.made is not Made.WORKED_OUT or each.first_day is None:
            continue
        for part in each.parts:
            if part.breakdown is not None or not part.tag:
                continue
            others = (
                _pretax_beside(report, (each.first_day, each.day), part.tag)
                for report in reversed(filings.reports)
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


def _interest_left(lines: Sequence[FlowLine], read: PeriodsRead) -> list[Doubt]:
    """Ask about interest the income statement prints for a worked-out year that is not read.

    Sempra prints its interest income every year, and an answer took it off
    in eight years of ten. Only a line stated for the company as a whole is
    asked about, and only for closed years: one question a line is enough.
    """
    left: dict[str, tuple[FlowLine, list[date]]] = {}
    apart = {each.day for each in read.quarters if each.state is not DayState.JOINED}
    # The years no quarter of which has an amount of its own: a line stated
    # once a year spoils none of them.
    whole: set[date] = set()
    for each in read.years:
        if each.made is not Made.WORKED_OUT:
            continue
        used = {tag_key(part.tag) for part in each.parts if part.tag}
        amounts = {part.value for part in each.parts}
        if each.first_day is not None and not any(
            each.first_day <= day <= each.day for day in apart
        ):
            whole.add(each.day)
        for line in lines:
            stated = line.by_year.get(each.day)
            if (
                line.part is None
                and line.on_sheet
                and line.key not in used
                and stated is not None
                and stated.value != 0
                # The same amount under another tag is read already.
                and stated.value not in amounts
                and speaks_of_interest(line.text)
                and not any(word in line.text for word in _REVENUE)
            ):
                left.setdefault(line.tag, (line, []))[1].append(each.day)
    return [
        Doubt(
            f"interest:{tag}",
            f"The income statement prints {line.label} ({tag}) for the fiscal years that end on "
            f"{listed(days)}, and the answer does not read it there. Name it for them, or say why "
            "it is no interest to take back out: it is revenue, or another line named holds it."
            + (
                " No quarter of these years has an amount of its own, so a line stated once a "
                "year spoils none: name it."
                if whole.issuperset(days)
                else ""
            ),
        )
        for tag, (line, days) in left.items()
    ]


def _named_oddly(lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Ask about a named line that no income statement shows, or that is interest and more."""
    by_key = {line.key: line for line in lines if line.part is None}
    doubts: list[Doubt] = []
    for key in sorted(named_whole(answer.rows)):
        line = by_key.get(key)
        if line is None:
            continue
        if not line.on_sheet:
            doubts.append(
                Doubt(
                    f"outside:{line.tag}",
                    f"The answer names {line.label} ({line.tag}), which stands on no income "
                    f"statement ({line.stands}). Say what it is, that it is of the whole company, "
                    "and that no other line of the answer holds it.",
                )
            )
        if answer.spec.naming.speaks_of_more(line.label.lower()):
            doubts.append(
                Doubt(
                    f"mixed:{line.tag}",
                    f"The answer names {line.label} ({line.tag}), whose name joins interest with "
                    "something else, which would be taken out with it. Name a line that states "
                    "the interest alone, or say why there is none.",
                )
            )
    return doubts


def _signs_under(report: Report, total: str) -> dict[str, int]:
    """Return the sign each line has in a total by a report's own sums, however deep.

    A line taken away from a line that is taken away is added. The first way
    to a line is the one kept.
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


def _by_its_tag(tag: str) -> int | None:
    """Return the sign that takes a standard interest line back out; None for another line."""
    if not tag.startswith("us-gaap:"):
        return None
    if name_of(tag).startswith(_EXPENSE_TAGS):
        return 1
    return -1 if name_of(tag).startswith(_INCOME_TAGS) else None


def _sign(filings: CompanyFilings, lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Refuse an interest line that is not taken back out of pretax income.

    The report's own sums say what the line does to pretax income: an
    expense is taken away there, so it is added here. Where no sum says so,
    as for a line of a note, a standard tag's name does.
    """
    text_of = {line.key: line.text for line in lines}
    doubts: dict[str, Doubt] = {}
    for row in answer.rows:
        pretax = {
            tag_key(term.tag)
            for term in row.terms
            if speaks_of_pretax_income(text_of.get(tag_key(term.tag), ""))
        }
        if not pretax:
            continue
        for term in row.terms:
            key = tag_key(term.tag)
            if key in pretax or not speaks_of_interest(text_of.get(key, term.tag.lower())):
                continue
            in_sums = {
                signs[key]
                for report in filings.reports
                for total in report.view.signed
                if tag_key(total) in pretax and key in (signs := _signs_under(report, total))
            }
            # Reports that disagree say nothing.
            right = -next(iter(in_sums)) if len(in_sums) == 1 else _by_its_tag(term.tag)
            if right is None or right == term.weight:
                continue
            does = "takes away from" if right > 0 else "adds to"
            doubts[term.tag] = Doubt(
                f"sign:{term.tag}",
                f"The company {does} its income before tax what it states under {term.tag}. To "
                f"take it back out its sign has to be '{'+' if right > 0 else '-'}'.",
                refused=True,
            )
    return list(doubts.values())


def _speaking(filings: CompanyFilings, each: DayRead) -> tuple[list[Part], list[Part]]:
    """Return the interest lines a period is read from, and its other lines."""
    reports = {report.printed.report.filing: report for report in filings.reports}
    report = reports.get(each.filing)
    interest: list[Part] = []
    other: list[Part] = []
    for part in each.parts:
        label = ""
        if report is not None and part.tag:
            labels = statement_labels(report, StatementKind.INCOME)
            label = labels.get(part.tag) or label_of(report, part.tag)
        speaks = part.tag and speaks_of_interest(f"{label} {part.tag}".lower())
        (interest if speaks else other).append(part)
    return interest, other


def _alone(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a period read from interest alone, and ask of one read from pretax income alone.

    A sum adds whichever of its lines a report states, and says nothing of
    one it does not. So a pretax income that changed its tag leaves the
    interest alone, and an interest that did leaves it in the profit.
    """
    of_interest: list[date] = []
    bare: list[date] = []
    # The interest of the years and what they earned, which say whether the
    # company's interest is worth a question at all.
    with_interest: list[Part] = []
    earned = 0
    for each in (*read.years, *read.quarters):
        if each.made is not Made.WORKED_OUT:
            continue
        interest, other = _speaking(filings, each)
        if interest and not other:
            of_interest.append(each.day)
        elif interest:
            with_interest.extend(interest)
            earned += abs(each.value or 0)
        elif all(part.tag for part in other):
            bare.append(each.day)
    doubts: list[Doubt] = []
    if of_interest:
        days = sorted(set(of_interest))
        doubts.append(
            Doubt(
                "alone",
                f"For the periods that end on {listed(days)} only interest is read, and no income "
                "before tax. Name the tag income before tax has there.",
                refused=True,
            )
        )
    if bare and not _is_small(with_interest, earned):
        days = sorted(set(bare))
        doubts.append(
            Doubt(
                f"bare:{days[0].isoformat()}",
                f"For the periods that end on {listed(days)} income before tax is read and no "
                "interest, which is read for other periods. Name the tag interest has there, or "
                "say that the company had none.",
            )
        )
    return doubts


def _one_amount_twice(each: DayRead) -> tuple[str, ...] | None:
    """Return two lines of one stretch that are one amount under two tags; None where none are.

    Two tags with the same amount for the same period in the same report, or
    two tags that are both income before tax.
    """
    for stated in each.stretches:
        whole = [part for part in stated if part.tag and part.breakdown is None and part.value]
        for one, other in combinations(whole, 2):
            both_pretax = all(
                speaks_of_pretax_income(f":{name_of(part.tag)}".lower()) for part in (one, other)
            )
            if one.weight == other.weight and (one.value == other.value or both_pretax):
                return tuple(sorted((one.written, other.written)))
    return None


def _twice(read: PeriodsRead) -> list[Doubt]:
    """Refuse a period that reads one amount under two tags of one report.

    A yearly report may tag its income before tax one way on the statement
    and another way in the note on tax. An answer that names both, because
    the quarterly reports use either, counts the year's twice: Intuit's
    fiscal 2026 came to 12,290 million for 5,884.
    """
    found: dict[tuple[str, ...], list[date]] = {}
    for each in (*read.years, *read.quarters):
        lines = _one_amount_twice(each)
        if lines is not None:
            found.setdefault(lines, []).append(each.day)
    return [
        Doubt(
            f"same:{'+'.join(lines)}",
            f"For the periods that end on {listed(sorted(set(days)))} one report states both "
            f"{' and '.join(lines)}, which are one amount under two tags: it counts twice. Name "
            "one of them for those fiscal years, the one the other reports of the year state "
            "too, and split the line with 'since' and 'until' where other years need the other.",
            refused=True,
        )
        for lines, days in sorted(found.items())
    ]


def _lacking(each: DayRead) -> tuple[str, ...]:
    """Return the lines read for one stretch of a difference and not for another.

    A line that only changed its tag between two reports is there in both:
    the stretches then have as many lines each. Where one has more, those
    the shortest lacks are named.
    """
    named = [{part.written for part in stated} for stated in each.stretches]
    if len({len(lines) for lines in named}) < 2:
        return ()
    return tuple(sorted(set().union(*named) - min(named, key=len)))


def _uneven(read: PeriodsRead) -> list[Doubt]:
    """Ask about a quarter that is the difference of two stretches read from different lines."""
    by_lines: dict[tuple[str, ...], list[date]] = {}
    for each in read.quarters:
        lines = _lacking(each)
        # One amount read twice is said so already, and refused.
        falls_in = [part for part in each.parts if part.written in lines]
        if lines and _one_amount_twice(each) is None and not _is_small(falls_in, each.value):
            by_lines.setdefault(lines, []).append(each.day)
    return [
        Doubt(
            f"uneven:{days[0].isoformat()}",
            f"The quarters that end on {listed(days)} are a year to date less an earlier one, and "
            f"{' and '.join(lines)} is read for one of the two and not for the other, so the "
            "whole of it falls into the one quarter. Take a line out that is stated once a year "
            "only, name the tag the other report states, or let one line hold for a whole fiscal "
            "year.",
        )
        for lines, days in by_lines.items()
    ]


def flow_doubts_of(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> tuple[Doubt, ...]:
    """Look at an answer on a figure of a period that has been read, and say what is doubted.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.

    Returns:
        The doubts that refuse the answer first, then those the agent may
        answer with a reason.
    """
    holds: Mapping[str, set[str]] = held_by_sums(filings)
    found = [
        *_periods_empty(read),
        *_none(answer),
        *said_and_read(read.quarters, answer),
        *quoted_and_none(answer),
        *_stated(filings, lines, calendar, answer),
        *counted_twice(holds, answer),
        *part_counted_twice(read.quarters),
        *_printed(filings, calendar, read, answer),
        *_sign(filings, lines, answer),
        *_alone(filings, read),
        *_unnamed(lines, read, answer),
        *_pretax_of_a_note(filings, read),
        *_interest_left(lines, read),
        *_named_oddly(lines, answer),
        *_twice(read),
        *_uneven(read),
        *sum_beside_its_parts(read.quarters, answer.spec.name),
    ]
    return tuple(sorted(found, key=lambda doubt: not doubt.refused))
