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

A figure of a period that cannot be below zero, as depreciation and
amortisation, is never kept below zero (ADR 0152, ADR 0159):

- a fiscal year, a quarter or a year to date the lines give below zero
  (``below_zero``) refuses the answer;
- a line read that a report states below zero is asked about
  (``below:<line>``), whichever sign the answer gives it;
- a quarter the difference of two years to date would make below zero is
  asked about (``negative_quarter``, ADR 0099): the load writes no such
  quarter, and the two reports may print different lines.

The doubts about the lines of a reading are asked of the lines the answer
names (``named_alone``). A line code adds by itself, for receivables a
company sold (ADR 0157), is not the agent's to mend.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from itertools import combinations

from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.poc.overrides import RowKind
from pyvalue.poc2.doubts import Doubt, listed, named_whole
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead, stated_for
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.pretax_income import speaks_of_pretax_income
from pyvalue.poc2.reading import Answer, DayRead, DayState, Part, StretchRead
from pyvalue.poc2.spec import FigureSpec

# Interest under this share of the profit is not asked about where it is
# missing: PulteGroup's is half a million of 2,500.
_TOO_SMALL: float = 0.01

# How many periods one doubt lists before it says how many more there are: a
# period is written by its two ends, twice as long as a day.
_MOST_PERIODS: int = 6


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
        read.negatives,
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


def _stretch_words(first_day: date, last_day: date) -> str:
    """Write one period by its two ends."""
    return f"{first_day.isoformat()} to {last_day.isoformat()}"


def _stretches_listed(periods: Sequence[tuple[date, date]]) -> str:
    """Write some periods, the first six and how many more there are."""
    shown = ", ".join(_stretch_words(*each) for each in periods[:_MOST_PERIODS])
    more = len(periods) - _MOST_PERIODS
    return f"{shown} and {more} more" if more > 0 else shown


def periods_below_zero(read: PeriodsRead, spec: FigureSpec) -> list[Doubt]:
    """Refuse an answer that gives a figure of a period below zero that cannot be (ADR 0152).

    Depreciation is a cost charged, and no period has less than none of it.
    Two things are below zero here: a year to date a report states so by
    the lines named, which the load then reads nothing from (ADR 0064), and
    a period whose amount comes out below zero all the same, as one put on
    the basis of its first report can (ADR 0147). No reason makes either
    right.

    Args:
        read: The figure for every wanted period, as the answer gives it.
        spec: The figure.
    """
    if not spec.never_below_zero:
        return []
    below: dict[tuple[date, date], int] = {
        (each.first_day, each.last_day): each.value for each in read.negatives if each.stated
    }
    newest = () if read.twelve_months is None else (read.twelve_months,)
    for each in (*read.years, *read.quarters, *newest):
        if each.value is not None and each.value < 0 and each.first_day is not None:
            below.setdefault((each.first_day, each.day), each.value)
    if not below:
        return []
    periods = sorted(below)
    first = periods[0]
    return [
        Doubt(
            "below_zero",
            f"{spec.name.capitalize()} cannot be below zero, and the lines the answer names give "
            f"it below zero for {len(periods)} periods: {_stretches_listed(periods)}. For "
            f"{_stretch_words(*first)} they give {millions(below[first])} million. A report may "
            "state a line with the other sign than its page prints, or state below zero what the "
            "page takes off, and a line named may be no part of the figure. Look at the "
            f"{spec.place.words} of the report that states the period. Then, for those periods "
            "alone: give the line the sign ('+' or '-') that counts it as the page shows, or "
            "name another line, or quote the whole figure from the page in 'page_amounts', or "
            "let no line hold for them and say 'not_stated'.",
            refused=True,
        )
    ]


def lines_below_zero(read: PeriodsRead, spec: FigureSpec) -> list[Doubt]:
    """Ask about a line read that a report states below zero, in a figure that cannot be.

    The figure may stay above zero and hide it (ADR 0152): Ford adds back
    "Other amortization" of 1,700 million below zero beside its
    depreciation. Such a line may be a part of the figure the page takes
    off, a line stated with the other sign than its page prints, or no part
    of the figure at all. Code cannot tell them apart and the page can, so
    the line is asked about whichever sign the answer gives it, and code
    turns no sign itself.

    Every stretch a period is made of is looked at, as a report states it: a
    quarter is the difference of two years to date, and a line that is
    below zero in both may come out above zero in the quarter.

    A line under a tag that states the figure with the other sign by what
    the tag means is not asked about where the answer takes it away
    (``FigureSpec.turned_by_its_tag``): an interest expense under a tag of
    interest income less interest expense stands below zero, and the
    report's own sum is held against its sign (ADR 0161).

    Args:
        read: The figure for every wanted period, with the lines the answer
            names (``named_alone``).
        spec: The figure.

    Returns:
        One doubt a line, in the order the lines are first read below zero.
    """
    if not spec.never_below_zero:
        return []
    found: dict[str, dict[tuple[date, date], tuple[StretchRead, Part]]] = {}
    turned = spec.turned_by_its_tag
    for each in (*read.years, *read.quarters):
        for stretch in each.stretches:
            for part in stretch.parts:
                # A tag that states the figure with the other sign by what
                # it means, taken away: below zero is what it should be.
                as_meant = turned is not None and part.weight < 0 and turned(part.tag)
                if part.value is not None and part.value < 0 and not as_meant:
                    found.setdefault(part.written, {}).setdefault(
                        (stretch.first_day, stretch.last_day), (stretch, part)
                    )
    doubts: list[Doubt] = []
    for written, stated in found.items():
        periods = sorted(stated)
        stretch, part = stated[periods[0]]
        does = (
            f"takes it away, which makes {spec.name} larger"
            if part.weight < 0
            else f"adds it, which makes {spec.name} smaller"
        )
        doubts.append(
            Doubt(
                f"below:{written}",
                f"A report states {written} below zero for {len(periods)} periods: "
                f"{_stretches_listed(periods)}. For {_stretch_words(*periods[0])} the report "
                f"{stretch.filing} states {millions(part.value)} million and the answer {does}. "
                f"{spec.name.capitalize()} cannot be below zero, so such a line is stated with "
                "the other sign than its page prints, or is something the page takes off, or is "
                f"no part of the figure. Look at the {spec.place.words} of that report. Then "
                "give the line the sign ('+' or '-') that counts it as the page shows, or take "
                "it out where it is no part of the figure. Where the answer is right as it "
                "stands, say why under this key.",
            )
        )
    return doubts


def negative_quarters(read: PeriodsRead, spec: FigureSpec) -> list[Doubt]:
    """Ask about a quarter that the difference of two years to date would make below zero.

    The load writes no such quarter: it is inside a longer period (ADR
    0064). Two amounts a company printed are not wrong for that, but their
    difference is a sign that the two may not be the same line (ADR 0099):
    Comfort Systems' depreciation was one line for nine months and another
    for the year. The agent reads both reports and says which it is.

    Args:
        read: The figure for every wanted period, as the answer gives it.
        spec: The figure.
    """
    if not spec.never_below_zero:
        return []
    made = {
        (each.first_day, each.last_day): each.value for each in read.negatives if not each.stated
    }
    if not made:
        return []
    periods = sorted(made)
    first = periods[0]
    return [
        Doubt(
            "negative_quarter",
            f"The years to date the answer reads would make {spec.name} below zero in "
            f"{len(periods)} quarters: {_stretches_listed(periods)}. For "
            f"{_stretch_words(*first)} the year to date that ends there is "
            f"{millions(-made[first])} million below the one before it. Code writes no such "
            "quarter: it stays inside a longer period. The two reports may print different "
            "lines: one may print a second line the other keeps in a note. Then name for each "
            "the lines its report prints, split with 'since' and 'until' where they change. "
            "Where both reports print the same lines with the amounts read, say so under this "
            "key.",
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
