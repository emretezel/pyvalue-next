"""The doubts any figure has, after code has read the lines named (ADR 0139, 0140, 0141).

An agent's wrong line is as silent as a mapping's: the amount it gives looks
like any other. So every answer is read first and then looked at the way a
reader of the report would look at it. Nothing here asks a model: the doubts
cost no request.

- **Some doubts refuse the answer.** A day left empty, a line no report
  states, a line that states nothing on the days it is named for, a line
  counted twice through its own sum or beside a part of itself, a number
  quoted for a day said to have none. No reason can make these right.
- **The others ask for a reason.** A hole in the series or a stretch far
  below the days beside it. Each may be right, and the agent says why; the
  reasons are kept for whoever checks the run.
- **A figure that cannot be below zero is never kept below zero** (ADR
  0152): a debt is owed and cash is held. An answer that gives one below
  zero is refused, and a line a report states below zero is asked about,
  whichever sign the answer gives it. Code never turns a sign itself: the
  agent does, from the page.
- **One looks at the amounts of the lines named** (ADR 0141): a line that
  is the sum of others named with it is a total beside its parts.
- **Three of them look at parts of the company** (ADR 0140), which a line
  may be stated for: a part the report states beside one the answer reads,
  a part that states more than the line as a whole, and a line named for
  other days that states more on a day than all that is read there. Ford's
  debt is printed by parts only, and an answer that read the smallest part
  alone on eight days was kept (the run `third`).

The doubts that depend on where a figure's lines stand on a balance sheet
are in ``place_doubts``; ``judgement`` puts both in their order and says
whether an answer is kept.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import combinations

from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc2.borrowing import about_the_debt
from pyvalue.poc2.lines import Line, Side
from pyvalue.poc2.parts import amounts_on, by_tag_and_day, is_part_of, of_one_kind
from pyvalue.poc2.reading import Answer, DayRead, DayState, Part, written_lines
from pyvalue.poc2.spec import FigureSpec
from pyvalue.sources.xbrl import Fact

# How many parts of the company the answer does not read are asked about at
# the most: the largest first.
MOST_PART_DOUBTS: int = 8

# A part of the company is not inside the line as a whole where it states
# more than this many times the line: Amazon's term loan of 8,000 million
# beside short-term borrowings of 1,100.
_TIMES_THE_WHOLE: int = 2

# A stretch of days is far below the days beside it where its amounts are
# under a tenth of both. Ford's debt read 130 million between 53,493 and
# 49,471; a true swing of that size is rare, and is answered with a reason.
_TIMES_BELOW: int = 10

# How many days one doubt lists before it says how many more there are.
_MOST_DAYS: int = 12

# A line is the sum of others where it is within one part in this many of
# them added up: totals are printed rounded, and a sum of rounded parts may
# be one off in its last figure.
_SUM_WITHIN_ONE_IN: int = 10_000

# On how many days a line has to be the sum of the same others before it is
# asked about: one day may be chance.
_DAYS_A_SUM: int = 2

# Among how many of the lines named beside it, the largest, a sum is looked
# for: every choice of them is tried.
_MOST_PARTS_OF_A_SUM: int = 12


@dataclass(frozen=True, slots=True)
class Doubt:
    """One thing code doubts about an answer.

    Attributes:
        key: What names it: the agent gives its reason under this key, and
            a file of the run writes it.
        words: The doubt, in words for the model and for a person.
        refused: Whether the answer cannot be kept while the doubt stands;
            otherwise the agent may answer it with a reason.
    """

    key: str
    words: str
    refused: bool = False


def listed(days: Sequence[date]) -> str:
    """Write some days, the first twelve and how many more."""
    shown = ", ".join(day.isoformat() for day in days[:_MOST_DAYS])
    more = len(days) - _MOST_DAYS
    return f"{shown} and {more} more" if more > 0 else shown


def held_by_sums(filings: CompanyFilings) -> dict[str, set[str]]:
    """Return, for every sum of a balance sheet, the lines added into it, however deep."""
    direct: dict[str, set[str]] = {}
    for report in filings.reports:
        for total, parts in report.view.signed.items():
            direct.setdefault(tag_key(total), set()).update(
                tag_key(part) for part, weight in parts if weight > 0
            )
    deep: dict[str, set[str]] = {}
    for total in direct:
        found: set[str] = set()
        waiting = [total]
        while waiting:
            for part in direct.get(waiting.pop(), ()):
                if part not in found:
                    found.add(part)
                    waiting.append(part)
        deep[total] = found
    return deep


def named_whole(rows: Sequence[AgentRow]) -> set[str]:
    """Return the lines some rows name for the company as a whole."""
    return {tag_key(term.tag) for row in rows for term in row.terms if term.breakdown is None}


def left_empty(filings: CompanyFilings, days: Sequence[DayRead]) -> list[Doubt]:
    """Refuse an answer that leaves a wanted day without an amount and without a word."""
    empty = [each.day for each in days if each.state is DayState.EMPTY]
    if not empty:
        return []
    wanted = set(empty)
    cover = [
        f"{report.printed.report.filing} ({report.printed.report.form})"
        for report in reversed(filings.reports)
        if wanted & report.view.balance_days
    ]
    in_pages = [
        f"{report.printed.report.filing} ({report.printed.report.form}, filed "
        f"{report.printed.report.filed_on.isoformat()})"
        for report in reversed(filings.reports)
        if report.pages_only
    ]
    words = (
        f"{len(empty)} wanted days have no amount: {listed(empty)}. Name a line a report states "
        "for them, quote the number from a page, say the company has none (a row 'none'), or "
        "say no report states it ('not_stated')."
    )
    if cover:
        words += f" Reports whose balance sheet shows such a day: {', '.join(cover[:_MOST_DAYS])}."
    if in_pages:
        words += f" Reports in pages only: {', '.join(in_pages)}."
    return [Doubt("empty", words, refused=True)]


def said_and_read(days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
    """Refuse a day answered 'not stated' that the lines named give an amount for."""
    said = {each.day for each in answer.not_stated}
    both = [each.day for each in days if each.state is DayState.READ and each.day in said]
    if not both:
        return []
    return [
        Doubt(
            "stated",
            f"'not_stated' names {listed(both)}, and a line of the answer gives an amount "
            "there. Take the days out of 'not_stated'.",
            refused=True,
        )
    ]


def quoted_and_none(answer: Answer) -> list[Doubt]:
    """Refuse a number quoted from a page for a day on which a line says the company has none.

    The day reads zero, and the quote is read by nothing. PayPal's agent
    quoted the 800 million drawn under a credit agreement on 2017-09-30 and
    let its line 'none' run to that day: the day read zero, and the answer
    was kept (the run `hard-1`, ADR 0140). A day has one answer.
    """
    doubts: list[Doubt] = []
    for amount in answer.amounts:
        row = answer.row_for(amount.last_day)
        if row is None or row.kind is not RowKind.NOT_PRINTED:
            continue
        day = amount.last_day.isoformat()
        doubts.append(
            Doubt(
                f"quoted:{day}",
                f"'page_amounts' quotes a number for {day}, and a line read as 'none' holds "
                "for that day: the day reads zero and the quote is not read. End the 'none' "
                "line the day before, or take the quote out.",
                refused=True,
            )
        )
    return doubts


def unknown_lines(filings: CompanyFilings, lines: Sequence[Line], answer: Answer) -> list[Doubt]:
    """Refuse a line no report states a balance for."""
    known = {line.key for line in lines}
    doubts: list[Doubt] = []
    for row in answer.rows:
        for term in row.terms:
            key = tag_key(term.tag)
            if term.breakdown is None:
                stated = key in known
            else:
                part = breakdown_key(term.breakdown)
                stated = any(
                    each[0] == key and each[1] == part and each[2] is None
                    for report in filings.reports
                    for each in report.parts
                )
            if not stated:
                written = term.tag if term.breakdown is None else f"{term.tag}[{term.breakdown}]"
                doubts.append(
                    Doubt(
                        f"unknown:{written}",
                        f"No report states a balance for {written}. Write a tag as a tool "
                        "showed it.",
                        refused=True,
                    )
                )
    return doubts


def _written_twice(row: AgentRow) -> list[Doubt]:
    """Refuse a row that writes one line more than once: it is added as often."""
    written = [(tag_key(term.tag), term.breakdown) for term in row.terms]
    return [
        Doubt(
            f"twice:{key}",
            f"One row names {key}{'' if breakdown is None else f'[{breakdown}]'} more "
            "than once: the amount would count twice.",
            refused=True,
        )
        for key, breakdown in sorted({each for each in written if written.count(each) > 1})
    ]


def written_twice(answer: Answer) -> list[Doubt]:
    """Refuse an answer a row of which writes one line more than once."""
    return [doubt for row in answer.rows for doubt in _written_twice(row)]


def counted_twice(holds: Mapping[str, set[str]], answer: Answer) -> list[Doubt]:
    """Refuse a row of a figure of a day that counts money twice.

    A line written twice in one row is added twice. So is a sum of the
    balance sheet named beside a line added into it. A figure of a period is
    asked the second of a period that reads both
    (``flow_doubts.total_beside_its_part``).
    """
    doubts: list[Doubt] = []
    for row in answer.rows:
        doubts.extend(_written_twice(row))
        named = {
            tag_key(term.tag): term.tag
            for term in row.terms
            if term.breakdown is None and term.weight > 0
        }
        for total, tag in named.items():
            for part in sorted(holds.get(total, set()) & set(named)):
                doubts.append(
                    Doubt(
                        f"twice:{tag}+{named[part]}",
                        f"One row names {tag} and {named[part]}, which the balance sheet adds "
                        f"into {tag}: the amount would count twice.",
                        refused=True,
                    )
                )
    return doubts


def _written(tag: str, part: str | None) -> str:
    """Write a line as an answer names it: its tag, with its part in square brackets."""
    return tag if part is None else f"{tag}[{part}]"


def _read_on(each: DayRead) -> set[tuple[str, str | None]]:
    """Return the lines a day is read from, each by what its tag and its part are matched by."""
    return {
        (tag_key(part.tag), None if part.breakdown is None else breakdown_key(part.breakdown))
        for part in each.parts
        if part.tag
    }


def part_counted_twice(days: Sequence[DayRead]) -> list[Doubt]:
    """Refuse a day that reads a line for a part of the company and for a part of that part.

    Ford's report for 2019 states its "Other" debt payable within one year,
    130 million, and the same 130 again by its kind of debt. Both read, the
    day counts them twice. What a day reads is asked, and not what the
    answer names: a later report may spell a part with one axis less, and an
    answer names both spellings, of which a report states one.
    """
    twice: dict[tuple[str, str], list[date]] = {}
    for each in days:
        by_part = [part for part in each.parts if part.tag and part.breakdown is not None]
        for part in by_part:
            for whole in by_part:
                if (
                    whole.breakdown is not None
                    and part.breakdown is not None
                    and tag_key(part.tag) == tag_key(whole.tag)
                    and is_part_of(part.breakdown, whole.breakdown)
                ):
                    twice.setdefault((whole.written, part.written), []).append(each.day)
    return [
        Doubt(
            f"twice:{part}",
            f"On {listed(found)} the answer reads {whole} and {part}, which is a part of it: "
            "the amount counts twice. Take the smaller part out of the line.",
            refused=True,
        )
        for (whole, part), found in sorted(twice.items())
    ]


def names_nothing(filings: CompanyFilings, days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
    """Refuse a line that no report states on any of the days it is named for.

    A row read as a sum adds whichever of its lines a report states, and
    says nothing of a line that none does. So a part written a little
    otherwise than the reports write it drops out in silence: Amazon's term
    loan of 8,000 million was named for three quarter ends of 2023 and read
    on none of them (the run `picked-2`). A line that is named for some days
    and stated on none of them is a mistake in the answer, in the line or in
    the days.

    What the reports state is asked, and not what the answer read: a line
    that is stated and not read is another matter, and saying of it that no
    report states it sent two agents the wrong way (Ford, ADR 0140).
    """
    doubts: list[Doubt] = []
    for row in answer.rows:
        mine = [each.day for each in days if row.covers(each.day)]
        if not mine:
            continue
        for term in row.terms:
            if amounts_on(filings, term, mine):
                continue
            written = _written(term.tag, term.breakdown)
            doubts.append(
                Doubt(
                    f"unused:{written}",
                    f"The answer names {written} for {mine[0].isoformat()} to "
                    f"{mine[-1].isoformat()}, and no report states it on any of those days: "
                    "the amounts there are without it. Take it out, give it the days it is "
                    "stated on, or write the tag and its part as a tool showed them.",
                    refused=True,
                )
            )
    return doubts


def parts_not_read(
    filings: CompanyFilings, days: Sequence[DayRead], spec: FigureSpec
) -> list[Doubt]:
    """Ask about a part of the company that a report states beside what the answer reads.

    Two cases, both seen on the page by anyone who reads the line:

    - The report states the line for another part of the same kind too:
      Ford's report for the first quarter of 2018 states its debt payable
      within one year for the car business, 3,751 million, and for Ford
      Credit, 49,232. An answer that names the one spelling and not the
      other reads the car business alone.
    - The report states the line for a part with more than for the company
      as a whole, so the part cannot be inside the line: Amazon's term loan
      of 8,000 million under the tag of its short-term borrowings, of which
      the company as a whole states 1,100. This is not asked of equity: its parts are
      retained earnings and the shares bought back, one above the whole and
      the other below zero (ADR 0144).

    Args:
        filings: The company and its reports.
        days: The figure on every wanted day, as the answer gives it.
        spec: The figure.
    """
    inside_the_whole = spec.place.side is not Side.OWNERS
    reports = {report.printed.report.filing: report for report in filings.reports}
    stated: dict[str, dict[tuple[str, date], tuple[Fact, ...]]] = {}
    # Each part once, with its amount on each day: two parts the answer reads
    # may both stand beside it, and the day is one day.
    found: dict[str, tuple[str, dict[date, int]]] = {}

    def note(fact: Fact, day: date, why: str) -> None:
        written = _written(fact.tag, fact.breakdown)
        found.setdefault(written, (why, {}))[1][day] = fact.value

    for each in days:
        report = reports.get(each.filing)
        if report is None:
            continue
        beside = stated.setdefault(each.filing, by_tag_and_day(report))
        read = _read_on(each)
        for part in each.parts:
            if not part.tag or part.value is None:
                continue
            key = tag_key(part.tag)
            for fact in beside.get((key, each.day), ()):
                if fact.breakdown is None or not fact.value:
                    continue
                if (key, breakdown_key(fact.breakdown)) in read:
                    continue
                if part.breakdown is None:
                    if inside_the_whole and _is_beside_the_whole(fact, part.value):
                        note(fact, each.day, _MORE_THAN_THE_WHOLE.format(whole=part.written))
                elif of_one_kind(fact.breakdown, part.breakdown):
                    note(fact, each.day, _BESIDE_A_PART_READ)
    largest = sorted(
        found.items(),
        key=lambda each: (-max(abs(amount) for amount in each[1][1].values()), each[0]),
    )
    doubts: list[Doubt] = []
    for written, (why, on) in largest[:MOST_PART_DOUBTS]:
        first = min(on)
        doubts.append(
            Doubt(
                f"part:{written}",
                f"On {listed(sorted(on))} the report the day is read from states {written}, "
                f"{millions(on[first])} million on {first.isoformat()}, and the answer does "
                f"not read it. {why} Name it in the line for those days where it is "
                f"{spec.name} as well, or say why it is not.",
            )
        )
    return doubts


def _is_beside_the_whole(fact: Fact, whole: int) -> bool:
    """Say whether a part states so much more than the line as a whole that it is not inside it.

    A part a little above the whole is the same money counted another way:
    the amount to repay where the line is what is carried (Airbnb's notes
    of 2,000 million, carried at 1,996), a segment before what is owed
    within the group is taken out (PulteGroup). And a part that is the
    line's fair value, or what is left to draw, is no part of it at all.
    Measured on the runs `third` and `fourth`, these were 14 of the 15
    parts above the whole; the fifteenth was Amazon's term loan.
    """
    if fact.breakdown is None or fact.value <= whole * _TIMES_THE_WHOLE:
        return False
    return not about_the_debt(fact.breakdown.lower())


_BESIDE_A_PART_READ: str = (
    "It is a part of the same kind as one the answer reads there, so the line as a whole is "
    "more than what is read."
)
_MORE_THAN_THE_WHOLE: str = (
    "That is more than {whole} states for the company as a whole, so the part is not inside "
    "the line the answer names."
)


def left_out(filings: CompanyFilings, days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
    """Ask about a line named for other days that states more on a day than all read there.

    The agent of the run `third` named Ford Credit's debt payable within one
    year, about 51,000 million, for some days, and for eight others a line
    that reads the "Other" part alone, 130 million. A line the answer itself
    takes for the figure, stated on a day and larger than everything
    read on it, is left out of that day or is no debt there, and the agent
    says which. A line that states less may be the same money under another
    tag, which the answer reads, and is not asked about: measured on the
    runs, that is what it is at ADP, Kroger and Charles Schwab.
    """
    wanted = [each.day for each in days]
    terms = {
        (tag_key(term.tag), None if term.breakdown is None else breakdown_key(term.breakdown)): term
        for row in answer.rows
        for term in row.terms
        if term.weight > 0
    }
    doubts: list[Doubt] = []
    for line, term in sorted(terms.items(), key=lambda each: (each[0][0], each[0][1] or "")):
        stated = amounts_on(filings, term, wanted)
        left = [
            (each.day, stated[each.day], each.value or 0)
            for each in days
            if each.state is not DayState.EMPTY
            and line not in _read_on(each)
            and each.day in stated
            and stated[each.day] > (each.value or 0)
        ]
        if not left:
            continue
        written = _written(term.tag, term.breakdown)
        day, amount, read = left[0]
        doubts.append(
            Doubt(
                f"left:{written}",
                f"The answer names {written} for other days. A report states it on "
                f"{listed([each[0] for each in left])} too, {millions(amount)} million on "
                f"{day.isoformat()}, which is more than the {millions(read)} million the answer "
                "reads there. Put it into the line that holds for those days, or say why it is "
                f"no {answer.spec.name} on them.",
            )
        )
    return doubts


def holes(days: Sequence[DayRead], name: str) -> list[Doubt]:
    """Ask about days without debt that stand between two days with debt.

    A tag a company stopped using shows as such a hole: the line is there
    before and after, under two names, and the answer names one.

    Args:
        days: The figure on every wanted day, as the answer gives it.
        name: What the figure is called, for the doubt's words.
    """
    doubts: list[Doubt] = []
    with_debt = [place for place, each in enumerate(days) if each.value]
    for before, after in zip(with_debt, with_debt[1:], strict=False):
        between = days[before + 1 : after]
        # A day left empty is refused already, and is no hole to explain.
        if not between or any(each.state is DayState.EMPTY for each in between):
            continue
        doubts.append(
            Doubt(
                f"hole:{between[0].day.isoformat()}",
                f"{name.capitalize()} is {millions(days[before].value)} million on "
                f"{days[before].day.isoformat()}, nothing from {between[0].day.isoformat()} to "
                f"{between[-1].day.isoformat()}, and {millions(days[after].value)} million on "
                f"{days[after].day.isoformat()}. Say whether the company had none in between, "
                "or a line is missing.",
            )
        )
    return doubts


def _read_from(parts: Sequence[Part]) -> str:
    """Write the lines a day is read from, for a doubt."""
    return written_lines(parts) or "no line"


def lows(days: Sequence[DayRead], spec: FigureSpec) -> list[Doubt]:
    """Ask about a stretch of days far below the days on both sides of it.

    A sum adds whichever of its lines a report states. So a report that tags
    one part of a line and prints the other untagged gives the one part
    alone, with no word: Ford's report for the first quarter of 2016 tags
    1,941 million of the 47,741 its page prints. Such a day stands under a
    tenth of the days beside it. A stretch of nothing but zero is a hole,
    which is asked about already. An amount below zero is no such stretch:
    equity falls below zero where a company buys back its shares, and a
    figure that cannot be below zero is refused there (``below_zero``).

    Args:
        days: The figure on every wanted day, as the answer gives it.
        spec: The figure.
    """
    fell = "borrowings" if spec.place.side is Side.OWED else spec.name
    stated = [each for each in days if each.value is not None]
    doubts: list[Doubt] = []
    place = 1
    while place < len(stated) - 1:
        before = stated[place - 1]
        end = place
        while end < len(stated) - 1 and 0 <= (stated[end].value or 0) * _TIMES_BELOW < (
            before.value or 0
        ):
            end += 1
        low, after = stated[place:end], stated[end]
        if (
            not low
            or not any(each.value for each in low)
            or any((each.value or 0) * _TIMES_BELOW >= (after.value or 0) for each in low)
        ):
            place += 1
            continue
        first = next(each for each in low if each.value)
        doubts.append(
            Doubt(
                f"low:{low[0].day.isoformat()}",
                f"{spec.name.capitalize()} is {millions(before.value)} million on "
                f"{before.day.isoformat()}, {millions(first.value)} million on "
                f"{first.day.isoformat()} and under a tenth of the days beside them from "
                f"{low[0].day.isoformat()} to {low[-1].day.isoformat()}, and "
                f"{millions(after.value)} million on {after.day.isoformat()}. On "
                f"{first.day.isoformat()} it is read from {_read_from(first.parts)}; on "
                f"{before.day.isoformat()} from {_read_from(before.parts)}. Say whether the "
                f"{fell} fell so, or a line or a part is missing on those days. A report "
                "may tag one part of a line and print the rest untagged: then let no line hold "
                "for that day, with 'until' the day before it and 'since' the day after, and "
                "quote the whole figure from the report's page in 'page_amounts'. Look at the "
                f"report {first.filing}.",
            )
        )
        place = end
    return doubts


def below_zero(days: Sequence[DayRead], spec: FigureSpec) -> list[Doubt]:
    """Refuse an answer that gives below zero a figure that cannot be below zero (ADR 0152).

    A debt is an amount owed and cash an amount held. Whatever a report's
    data states, neither is below zero, and the author's word is that none
    is stored so. No reason of the agent's makes it right: the answer is
    mended or the day is left without an amount.

    Args:
        days: The figure on every wanted day, as the answer gives it.
        spec: The figure.
    """
    below = [each for each in days if each.value is not None and each.value < 0]
    if not spec.never_below_zero or not below:
        return []
    first = below[0]
    return [
        Doubt(
            "below_zero",
            f"{spec.name.capitalize()} cannot be below zero, and the answer gives it below zero "
            f"on {len(below)} wanted days: {listed([each.day for each in below])}. On "
            f"{first.day.isoformat()} it is {millions(first.value)} million, read from "
            f"{_read_from(first.parts)}. A report may state a line with the other sign than its "
            "page prints, or state below zero what the page takes off. Look at the page of the "
            f"report {first.filing}. Then, for those days alone: give the line the sign ('+' or "
            "'-') that counts it as the page shows, or quote the whole figure from the page in "
            "'page_amounts', or name another line, or let no line hold for them and say "
            "'not_stated'.",
            refused=True,
        )
    ]


def stated_below_zero(days: Sequence[DayRead], spec: FigureSpec) -> list[Doubt]:
    """Ask about a line a report states below zero, in a figure that cannot be below zero.

    The figure may stay above zero and hide it (ADR 0152). McDonald's
    reports state the cash of its businesses held for sale as 174.0 million
    below zero at the end of 2016: added like any other line, cash reads
    1,049.4 million where 1,397.4 is right. The agent took the line away for
    those days, which mends it. The same answer on a deduction that a
    report states below zero counts the deduction as more of the figure.
    Code cannot tell the two apart and the page can, so the line is asked
    about whichever sign the answer gives it, and code turns no sign itself.

    A number quoted from a page is one amount for the whole day and no line
    a report states: it has no amount of its own here.

    Args:
        days: The figure on every wanted day, as the answer gives it.
        spec: The figure.

    Returns:
        One doubt a line, a part of the company being a line of its own, in
        the order the lines are first read below zero.
    """
    if not spec.never_below_zero:
        return []
    found: dict[str, list[tuple[DayRead, Part]]] = {}
    for each in days:
        for part in each.parts:
            if part.value is not None and part.value < 0:
                found.setdefault(part.written, []).append((each, part))
    doubts: list[Doubt] = []
    for written, on in found.items():
        day, part = on[0]
        does = (
            f"takes it away, which makes {spec.name} larger"
            if part.weight < 0
            else f"adds it, which makes {spec.name} smaller"
        )
        doubts.append(
            Doubt(
                f"below:{written}",
                f"A report states {written} below zero on {len(on)} wanted days: "
                f"{listed([each.day for each, _ in on])}. On {day.day.isoformat()} it states "
                f"{millions(part.value)} million and the answer {does}: {spec.name} is "
                f"{millions(day.value)} million there. {spec.name.capitalize()} cannot be below "
                "zero, so such a line is stated with the other sign than its page prints, or is "
                "something the page takes off. Look at the page of the report "
                f"{day.filing}. Then, for those days alone: give the line the sign ('+' or '-') "
                "that counts it as the page shows, or quote the whole figure from the page in "
                "'page_amounts', or name another line, or let no line hold for them. Where the "
                "answer is right as it stands, say why under this key.",
            )
        )
    return doubts


def _a_sum_among(parts: Sequence[Part]) -> tuple[Part, tuple[Part, ...]] | None:
    """Find, among the lines one day is read from, one that is some of the others added up.

    Returns:
        The line that is a sum and the lines it is the sum of, the fewest
        that add up to it; None where no line of the day is such a sum.
    """
    stated = [part for part in parts if part.value]
    for total in sorted(stated, key=lambda part: -abs(part.value or 0)):
        others = sorted(
            (part for part in stated if part is not total), key=lambda part: -abs(part.value or 0)
        )[:_MOST_PARTS_OF_A_SUM]
        for size in range(1, len(others) + 1):
            for chosen in combinations(others, size):
                added = sum(part.value or 0 for part in chosen)
                whole = total.value or 0
                if abs(added - whole) * _SUM_WITHIN_ONE_IN <= abs(whole):
                    return total, chosen
    return None


def sum_beside_its_parts(days: Sequence[DayRead], name: str) -> list[Doubt]:
    """Ask about a line read on a day that is the sum of other lines read on the same day.

    A company states the same debt several ways: its long-term debt
    "including current portion" beside the current portion, a note's total
    of debt beside the lines of the balance sheet. Where a balance sheet's
    own sums say so the answer is refused (``counted_twice``); a note has no
    such sums, so the amounts are asked. A day that reads a line and the
    lines that make it up counts the money twice, with nothing to see: all
    of them are borrowings by their names (ADR 0141).

    What a day reads is asked, and not what the answer names. A day is read
    from one report, and a line that changed its tag over the years is named
    under every tag it has had: two reports state the same amount for a day
    under two tags, and only one of them is read.

    Two different borrowings of the same amount are told the same way, which
    is why this asks for a reason and does not refuse.

    Args:
        days: The figure on every wanted day, as the answer gives it.
        name: What the figure is called, for the doubt's words.
    """
    # For each line read as a sum: the lines it is the sum of, and the days.
    found: dict[str, dict[tuple[str, ...], list[tuple[date, int]]]] = {}
    for each in days:
        sum_of = _a_sum_among(each.parts)
        if sum_of is None:
            continue
        total, parts = sum_of
        of = tuple(sorted(part.written for part in parts))
        found.setdefault(total.written, {}).setdefault(of, []).append((each.day, total.value or 0))
    doubts: list[Doubt] = []
    for total_written, by_parts in sorted(found.items()):
        on = sorted(day for stated in by_parts.values() for day in stated)
        if len(on) < _DAYS_A_SUM:
            continue
        # The lines it is most often the sum of are the ones named; where it
        # is the sum of others on other days, that is said.
        parts_written, most = max(by_parts.items(), key=lambda each: (len(each[1]), each[0]))
        others = "the others added up" if len(parts_written) > 1 else "the other"
        more = "" if len(by_parts) == 1 else " On the other days it is the sum of other lines read."
        day, amount = most[0]
        doubts.append(
            Doubt(
                f"adds:{total_written}",
                f"On {listed([each[0] for each in on])} the answer reads {total_written} beside "
                f"lines it is the sum of, from the same report. On {day.isoformat()} it states "
                f"{millions(amount)} million, and beside it are read "
                f"{' and '.join(parts_written)}, of which it is {others}.{more} A total read "
                f"beside its parts counts the money twice. Take the total or its parts out of "
                f"the line, or say why they are different {name}.",
            )
        )
    return doubts
