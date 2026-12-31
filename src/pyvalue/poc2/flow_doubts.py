"""The doubts any figure of a period has (ADR 0145, 0146).

An answer on a period is looked at as one on a day is (``doubts``). What
fits a period, whichever figure it is of:

- a wanted quarter or year has no amount and nothing is said of it
  (``empty``), or the answer says the company has none (``none``);
- a named line no report states for a period it is named for (``unknown``,
  ``unused``);
- a named line stands on no statement of the figure's kind (``outside``);
- one amount is read under two tags of one report (``same``);
- a period reads a sum of the figure's statement and a line a report adds
  into it (``twice``);
- a year and the year to date taken from it are read from different lines,
  so that the last quarter is wrong (``uneven``).

What is a figure's own is in a module of its own
(``operating_profit_doubts``, ``pretax_income_doubts``). A profit falls and
rises, so a hole or a low is not asked about.

The doubts about the lines of a reading are asked of the lines the answer
names (``named_alone``). A line code adds by itself, for receivables a
company sold (ADR 0157), is not the agent's to mend.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from itertools import combinations

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.poc.overrides import RowKind
from pyvalue.poc2.doubts import Doubt, listed, named_whole
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead, stated_for
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.pretax_income import speaks_of_pretax_income
from pyvalue.poc2.reading import Answer, DayRead, DayState, Part, StretchRead

# Interest under this share of the profit is not asked about where it is
# missing: PulteGroup's is half a million of 2,500.
_TOO_SMALL: float = 0.01


def is_small(parts: Sequence[Part], beside: int | None) -> bool:
    """Say whether some lines are together too small, beside a profit, to be asked about."""
    amounts = [abs(part.value) for part in parts if part.value is not None]
    return beside is not None and sum(amounts) < _TOO_SMALL * abs(beside)


def named_alone(read: PeriodsRead, answer: Answer) -> PeriodsRead:
    """Return a reading with the lines the answer names, and none that code adds by itself.

    T-Mobile's reports of 2016 print what it collected on sold receivables
    inside the operating cash, and its later ones on a line under investing,
    which code adds (ADR 0137, ADR 0157). That line is read for the year and
    not for its first nine months, and it may come to the amount of another
    line: neither is a fault of the answer. The amounts of the periods are
    as they were, with what code adds in them.

    Args:
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    named = {tag_key(term.tag) for row in answer.rows for term in row.terms}

    def own(parts: Sequence[Part]) -> tuple[Part, ...]:
        # A number quoted from a page has no tag, and is the answer's too.
        return tuple(part for part in parts if not part.tag or tag_key(part.tag) in named)

    def of(each: DayRead) -> DayRead:
        stretches = tuple(
            StretchRead(stretch.filing, stretch.first_day, stretch.last_day, own(stretch.parts))
            for stretch in each.stretches
        )
        return replace(each, parts=own(each.parts), stretches=stretches)

    return PeriodsRead(
        tuple(of(each) for each in read.quarters),
        tuple(of(each) for each in read.years),
        None if read.twelve_months is None else of(read.twelve_months),
    )


def periods_empty(read: PeriodsRead) -> list[Doubt]:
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


def answered_none(answer: Answer, instead: str) -> list[Doubt]:
    """Refuse an answer that a company has none of a profit: it has one, or a loss.

    Args:
        answer: The answer.
        instead: What to do in place of it, in words.
    """
    if all(row.kind is not RowKind.NOT_PRINTED for row in answer.rows):
        return []
    return [
        Doubt(
            "none",
            f"A line is read as 'none': the company would have no {answer.spec.name}. It has one "
            f"or a loss. {instead}",
            refused=True,
        )
    ]


def lines_not_stated(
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


def outside_the_statement(lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Ask about a named line that no statement of the figure's kind shows."""
    by_key = {line.key: line for line in lines if line.part is None}
    named = [by_key[key] for key in sorted(named_whole(answer.rows)) if key in by_key]
    return [
        Doubt(
            f"outside:{line.tag}",
            f"The answer names {line.label} ({line.tag}), which stands on no "
            f"{answer.spec.place.words} ({line.stands}). Say what it is, that it is of the "
            "whole company, and that no other line of the answer holds it.",
        )
        for line in named
        if not line.on_sheet
    ]


def _two_parts(one: Part, other: Part) -> bool:
    """Say whether two lines are the domestic and the foreign part of an income, by their tags."""
    ends = {name_of(part.tag).lower().endswith("domestic") for part in (one, other)}
    foreign = any(name_of(part.tag).lower().endswith("foreign") for part in (one, other))
    return len(ends) == 2 and foreign


def one_amount_twice(each: DayRead) -> tuple[str, ...] | None:
    """Return two lines of one stretch that are one amount under two tags; None where none are.

    Two tags with the same amount for the same period in the same report, or
    two tags that are both income before tax. The domestic and the foreign
    part of an income are two amounts.
    """
    for stretch in each.stretches:
        whole = [
            part for part in stretch.parts if part.tag and part.breakdown is None and part.value
        ]
        for one, other in combinations(whole, 2):
            if _two_parts(one, other):
                continue
            both_pretax = all(
                speaks_of_pretax_income(f":{name_of(part.tag)}".lower()) for part in (one, other)
            )
            if one.weight == other.weight and (one.value == other.value or both_pretax):
                return tuple(sorted((one.written, other.written)))
    return None


def under_two_tags(read: PeriodsRead) -> list[Doubt]:
    """Refuse a period that reads one amount under two tags of one report.

    A yearly report may tag its income before tax one way on the statement
    and another way in the note on tax. An answer that names both, because
    the quarterly reports use either, counts the year's twice: Intuit's
    fiscal 2026 came to 12,290 million for 5,884.
    """
    found: dict[tuple[str, ...], list[date]] = {}
    for each in (*read.years, *read.quarters):
        lines = one_amount_twice(each)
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


def total_beside_its_part(
    holds: Mapping[str, set[str]], read: PeriodsRead, statement: str
) -> list[Doubt]:
    """Refuse a period that reads a sum of the figure's statement and a line added into it.

    Only where a report states both for the period, so that the amount is
    there twice. That an answer names both is no fault by itself: a company
    may tag one total two ways, and the sums of another report may add the
    one into the other. PulteGroup's total of revenues is one tag in its
    quarterly reports and another in its yearly ones, and its quarterly
    reports add the second, stated by business, into the first. The answer
    has to name both, and no period reads both.

    Args:
        holds: For every sum of a report, the lines added into it, however
            deep (``doubts.held_by_sums``).
        read: The figure for every wanted period, as the answer gives it.
        statement: What the figure's statement is called: `income statement`.
    """
    found: dict[tuple[str, str], list[date]] = {}
    for each in (*read.years, *read.quarters):
        for stretch in each.stretches:
            whole = {
                tag_key(part.tag): part.tag
                for part in stretch.parts
                if part.tag and part.breakdown is None and part.weight > 0 and part.value
            }
            for total, tag in whole.items():
                for inside in sorted(holds.get(total, set()) & set(whole)):
                    found.setdefault((tag, whole[inside]), []).append(each.day)
    return [
        Doubt(
            f"twice:{tag}+{inside}",
            f"For the periods that end on {listed(sorted(set(days)))} one report states both "
            f"{tag} and {inside}, which the {statement} adds into {tag}: the amount counts "
            f"twice. Name {tag} alone for them, and split the line with 'since' and 'until' "
            "where other years need the other.",
            refused=True,
        )
        for (tag, inside), days in sorted(found.items())
    ]


def _lacking(each: DayRead) -> tuple[str, ...]:
    """Return the lines read for one stretch of a difference and not for another.

    A line that only changed its tag between two reports is there in both:
    the stretches then have as many lines each. Where one has more, those
    the shortest lacks are named.
    """
    named = [{part.written for part in stretch.parts} for stretch in each.stretches]
    if len({len(lines) for lines in named}) < 2:
        return ()
    return tuple(sorted(set().union(*named) - min(named, key=len)))


def uneven(read: PeriodsRead) -> list[Doubt]:
    """Ask about a quarter that is the difference of two stretches read from different lines."""
    by_lines: dict[tuple[str, ...], list[date]] = {}
    for each in read.quarters:
        lines = _lacking(each)
        # One amount read twice is said so already, and refused.
        falls_in = [part for part in each.parts if part.written in lines]
        if lines and one_amount_twice(each) is None and not is_small(falls_in, each.value):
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
