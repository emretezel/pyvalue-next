"""The doubts that depend on where a figure's lines stand on a balance sheet (ADR 0139, 0141).

A reader of the balance sheet knows where to look for a figure: short-term
debt among the current liabilities. Four doubts follow from that place, and
each reads it from the figure's description (``figures.Place``), so that a
figure that stands elsewhere is looked at the same way:

- more of the figure than the place's own sum, which refuses the answer;
- a line that stands there, speaks of the figure and is not named;
- such a line that the balance sheet prints by parts of the company only;
- a named line that stands elsewhere, or whose name speaks of two things.

A fifth is of a figure that is all a company owes: the liabilities of a
business held for sale, which hold its borrowings on no line of debt (ADR
0110). A sixth is of a figure among the assets or of the owners' share: a day
whose balance sheet no report tags, of which other statements may state one
line and not the rest (ADR 0143). A seventh is of the owners' share alone:
total assets less total liabilities is another amount (ADR 0144).

Which lines speak of the figure is told by their names, in the way the
figure's description says (``spec.Naming``).

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from datetime import date

from pyvalue.poc.agent.views import millions
from pyvalue.poc.checks import HELD_FOR_SALE_ONE_IN
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import tag_key
from pyvalue.poc2.borrowing import (
    about_the_debt,
    due_later,
    due_within_a_year,
    liabilities_held_for_sale,
    of_a_business_held_for_sale,
)
from pyvalue.poc2.doubts import Doubt, listed, named_whole
from pyvalue.poc2.lines import (
    ASSETS_TOTALS,
    BOTH_SIDES_TOTALS,
    LIABILITIES_TOTALS,
    Line,
    Side,
    name_of,
)
from pyvalue.poc2.reading import Answer, DayRead, DayState

# How many lines of the notes are asked about at the most: the largest first.
MOST_NOTE_DOUBTS: int = 8

# How far equity may be from total assets less total liabilities: each of the
# amounts is printed rounded, mostly to a million.
_ROUNDED_BY: int = 2_000_000


def above_the_total(lines: Sequence[Line], days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
    """Refuse more of a figure than the sum of the place its lines stand in.

    More short-term debt than the balance sheet has current liabilities: a
    line named is no part of them, or is counted twice.

    Args:
        lines: The lines the company states for itself as a whole.
        days: The figure on every wanted day, as the answer gives it.
        answer: The answer, which says which figure it is of.
    """
    spec = answer.spec
    totals = [line for line in lines if spec.place.is_total(line)]
    above: list[date] = []
    for each in days:
        if each.value is None:
            continue
        for total in totals:
            stated = total.by_day.get(each.day)
            if stated is not None and each.value > stated.value:
                above.append(each.day)
                break
    if not above:
        return []
    return [
        Doubt(
            "above",
            f"{spec.name.capitalize()} is more than the {spec.place.words} on {listed(above)}. "
            "A line named is not a part of them, or is counted twice.",
            refused=True,
        )
    ]


def _on_a_wanted_day(line: Line, wanted: set[date]) -> int:
    """Return a line's newest amount on a wanted day; 0 where it states none there."""
    stated = [(day, each.value) for day, each in line.by_day.items() if day in wanted]
    return max(stated)[1] if stated else 0


def unnamed(
    lines: Sequence[Line], holds: Mapping[str, set[str]], days: Sequence[DayRead], answer: Answer
) -> list[Doubt]:
    """Ask about a line that speaks of borrowing, stands where the figure does, and is not named.

    A line in the figure's place needs only to speak of borrowing: for
    short-term debt it is due within a year by standing under the current
    liabilities. A line named long-term is passed over where the figure is
    only what falls due within a year: a balance sheet without a current
    part prints its long-term borrowings among all its liabilities.

    For such a figure a line of the notes is asked about too. It has to say
    itself that it is due within a year, and must not be something about the
    debt, such as its fair value. A line that a named sum already holds, or
    that is the sum of named lines, is counted, and is not asked about.

    Args:
        lines: The lines the company states for itself as a whole.
        holds: For every sum of a balance sheet, the lines added into it.
        days: The figure on every wanted day.
        answer: The answer.
    """
    spec = answer.spec
    wanted = {each.day for each in days}
    named = named_whole(answer.rows)
    counted = set(named)
    for total in named:
        counted |= holds.get(total, set())
    counted |= {total for total, parts in holds.items() if parts & named}
    under: list[Doubt] = []
    notes: list[tuple[int, Doubt]] = []
    for line in lines:
        if line.key in counted or spec.place.is_total(line) or not spec.naming.speaks(line.text):
            continue
        newest = _on_a_wanted_day(line, wanted)
        if not any(each.value for day, each in line.by_day.items() if day in wanted):
            continue
        told = f"{line.label} ({line.tag}), newest amount {millions(newest)} million"
        if spec.place.holds(line):
            if spec.within_a_year and due_later(line.text):
                continue
            under.append(
                Doubt(
                    f"unnamed:{line.tag}",
                    f"The balance sheet prints {told} under its {spec.place.words}, its name "
                    f"speaks of {spec.naming.subject}, and the answer does not name it.",
                )
            )
        elif (
            spec.within_a_year
            and not line.on_sheet
            and due_within_a_year(line.text)
            and not about_the_debt(line.text)
        ):
            notes.append(
                (
                    newest,
                    Doubt(
                        f"note:{line.tag}",
                        f"A note states {told}; its name speaks of borrowing due within a "
                        "year, and the answer neither names it nor names a line that holds it.",
                    ),
                )
            )
    largest = sorted(notes, key=lambda each: (-abs(each[0]), each[1].key))
    return under + [doubt for _, doubt in largest[:MOST_NOTE_DOUBTS]]


def unnamed_by_parts(
    parts: Sequence[Line], holds: Mapping[str, set[str]], days: Sequence[DayRead], answer: Answer
) -> list[Doubt]:
    """Ask about a borrowing the balance sheet prints by parts only, of which no part is named.

    Such a line states nothing for the company as a whole, so the doubt
    about a line in the figure's place never sees it: an answer of 'none'
    for Ford would be kept.

    Args:
        parts: The parts of the lines a balance sheet prints by parts only.
        holds: For every sum of a balance sheet, the lines added into it.
        days: The figure on every wanted day.
        answer: The answer.
    """
    spec = answer.spec
    wanted = {each.day for each in days}
    named = {tag_key(term.tag) for row in answer.rows for term in row.terms}
    counted = set(named)
    for total in named_whole(answer.rows):
        counted |= holds.get(total, set())
    by_tag: dict[str, list[Line]] = {}
    for line in parts:
        by_tag.setdefault(line.key, []).append(line)
    doubts: list[Doubt] = []
    for key, of_tag in sorted(by_tag.items()):
        first = of_tag[0]
        text = f"{first.label} {first.tag}".lower()
        if key in counted or not spec.naming.speaks(text):
            continue
        if spec.within_a_year and due_later(text):
            continue
        if not any(spec.place.holds(line) for line in of_tag):
            continue
        largest = max(_on_a_wanted_day(line, wanted) for line in of_tag)
        if not largest:
            continue
        doubts.append(
            Doubt(
                f"unnamed:{first.tag}",
                f"The balance sheet prints {first.label} ({first.tag}) by parts of the company "
                f"only, {len(of_tag)} of them in the list of lines, the largest newest amount "
                f"{millions(largest)} million. Its name speaks of {spec.naming.subject}, "
                "and the answer names none of its parts.",
            )
        )
    return doubts


# What is said of a line named from outside the place of a figure that is
# only what falls due within a year: the money may be the long-term debt's.
_COUNTED_ELSEWHERE: str = (
    " Where that line is the long-term debt, take the line out of the answer: the screen adds "
    "short-term and long-term debt."
)


def named_oddly(lines: Sequence[Line], answer: Answer) -> list[Doubt]:
    """Ask about a named line that stands outside the figure's place, or is two things.

    Args:
        lines: The lines the company states for itself as a whole.
        answer: The answer.
    """
    spec = answer.spec
    by_key = {line.key: line for line in lines}
    doubts: list[Doubt] = []
    for key in sorted(named_whole(answer.rows)):
        line = by_key.get(key)
        if line is None:
            continue
        if not spec.place.holds(line):
            where = "on the balance sheet outside" if line.on_sheet else "in a note, not under"
            doubts.append(
                Doubt(
                    f"outside:{line.tag}",
                    f"The answer names {line.label} ({line.tag}), which stands {where} the "
                    f"{spec.place.words}. Say which line of the balance sheet holds this money, "
                    "and that the answer does not count it twice."
                    + (_COUNTED_ELSEWHERE if spec.within_a_year else ""),
                )
            )
        if spec.naming.speaks_of_more(line.label.lower()):
            doubts.append(
                Doubt(
                    f"mixed:{line.tag}",
                    f"The answer names {line.label} ({line.tag}), whose name speaks of "
                    f"something besides {spec.naming.subject}. Say why the whole line is "
                    f"{spec.name}.",
                )
            )
    return doubts


def held_for_sale(lines: Sequence[Line], days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
    """Ask about the liabilities of a business held for sale that may hold borrowings (ADR 0110).

    A company that sells a business moves all its liabilities, borrowings
    among them, into one line, "liabilities held for sale", and its lines of
    debt no longer hold them. They are still owed: Sempra's debt at the end
    of 2025 is 43,176 million with them and 35,021 without. Where that line
    is a fifth of the debt read or more, as in the first trial, the agent
    names the note's lines that state those borrowings, or says that the
    line holds none.

    Only a figure that is all a company owes is asked, and none of what it
    owns or of its owners' share. A day whose amount is
    quoted from a page was read by the agent there, and a day that reads a
    line of the business held for sale already counts it.

    Args:
        lines: The lines the company states for itself as a whole.
        days: The figure on every wanted day, as the answer gives it.
        answer: The answer.
    """
    spec = answer.spec
    if spec.within_a_year or spec.place.side is not Side.OWED:
        return []
    held = [
        line for line in lines if liabilities_held_for_sale(line.tag) and spec.place.holds(line)
    ]
    found: list[tuple[date, int, int]] = []
    for each in days:
        if each.state not in (DayState.READ, DayState.NONE) or each.value is None:
            continue
        if any(part.value is None or of_a_business_held_for_sale(part.tag) for part in each.parts):
            continue
        amount = sum(line.by_day[each.day].value for line in held if each.day in line.by_day)
        if amount > 0 and amount * HELD_FOR_SALE_ONE_IN >= each.value:
            found.append((each.day, amount, each.value))
    if not found:
        return []
    day, amount, read = found[0]
    return [
        Doubt(
            f"held:{day.isoformat()}",
            f"On {listed([each[0] for each in found])} the balance sheet prints liabilities held "
            f"for sale, {millions(amount)} million on {day.isoformat()}, a fifth or more of the "
            f"{spec.name} read there ({millions(read)} million). The borrowings of a business "
            "held for sale stand inside that line and on no line of debt, and are still owed. "
            "Name the lines of the note that state them for those days, or say that the line "
            "holds no borrowing.",
        )
    ]


def no_tagged_sheet(
    filings: CompanyFilings, days: Sequence[DayRead], answer: Answer
) -> list[Doubt]:
    """Ask about a day that tags give an amount for though no tagged balance sheet shows it.

    Airbnb's balance sheet of the end of 2019 is only in a report in pages. A
    later cash-flow statement tags the cash of that day and nothing tags its
    1,061 million of securities, so the sum read the cash alone and nothing
    looked wrong (the run `cash-picked-1`, ADR 0143).

    A debt is not asked: the saved answers on the debts were judged without
    this doubt.

    Args:
        filings: The company and its reports.
        days: The figure on every wanted day, as the answer gives it.
        answer: The answer.
    """
    spec = answer.spec
    if spec.place.side is Side.OWED:
        return []
    on_a_sheet = {day for report in filings.reports for day in report.view.balance_days}
    found = [
        each.day
        for each in days
        if each.state is DayState.READ
        and each.day not in on_a_sheet
        and all(part.value is not None for part in each.parts)
    ]
    in_pages = ", ".join(
        report.printed.report.filing for report in filings.reports if report.pages_only
    )
    return [
        Doubt(
            f"no_sheet:{day.isoformat()}",
            f"No tagged balance sheet shows {day.isoformat()}: the amount read there comes from "
            f"another statement, and other lines of {spec.name} may be missing. Find the day's "
            f"balance sheet in the report in pages ({in_pages or 'none is saved'}), quote every "
            f"number of {spec.name} in 'page_amounts' and let no line hold for the day, or say why "
            "the amount is whole.",
        )
        for day in found
    ]


def _assets_less_liabilities(report: Report, day: date) -> int | None:
    """Return what one report's balance sheet leaves its owners on a day.

    None where the report does not state both sums for the day. Total assets
    and the sum of the liabilities and equity are one amount, so either
    serves.
    """
    sums: dict[bool, int] = {}
    for (_, first_day, on), fact in report.facts.items():
        if first_day is not None or on != day:
            continue
        name = name_of(fact.tag)
        if name in LIABILITIES_TOTALS:
            sums[False] = fact.value
        elif name in ASSETS_TOTALS or name in BOTH_SIDES_TOTALS:
            sums[True] = fact.value
    return sums[True] - sums[False] if len(sums) == 2 else None


def _left_to_the_owners(filings: CompanyFilings, read_from: Report, day: date) -> int | None:
    """Return what the balance sheet of a day leaves the owners; None where no report says.

    That of the report the day is read from, else that of the newest report
    whose balance sheet shows the day.
    """
    left = _assets_less_liabilities(read_from, day)
    if left is not None or day in read_from.view.balance_days:
        return left
    on_a_sheet = (each for each in reversed(filings.reports) if day in each.view.balance_days)
    found = (_assets_less_liabilities(each, day) for each in on_a_sheet)
    return next((each for each in found if each is not None), None)


def off_balance(filings: CompanyFilings, days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
    """Refuse equity that is not total assets less total liabilities (ADR 0144).

    A total that leaves the minority shareholders out, two totals added up, a
    line between the liabilities and equity that is not named, or one named
    twice: each shows as a difference. Both sums are taken from the report
    the day is read from; where that report prints no balance sheet of the
    day, from the newest that does. A day is read from such a report only
    where the answer names a line no balance sheet states: ADP's equity of
    2017-06-30, 3,977 million on its balance sheet, was read as the 4,984 a
    note of a later year restates it to (the run `equity-picked-2`).

    No reason is taken, by the author's decision of 2026-12-28: that agent saw
    the difference and explained it away. The lines are mended, or the company
    goes to a person.

    Where no such report states a sum of its liabilities nothing is asked, nor
    of a day quoted from a page. Days that are read from the same lines are
    asked about together.

    Args:
        filings: The company and its reports.
        days: The figure on every wanted day, as the answer gives it.
        answer: The answer.
    """
    if answer.spec.place.side is not Side.OWNERS:
        return []
    reports = {report.printed.report.filing: report for report in filings.reports}
    off: dict[tuple[str, ...], list[tuple[date, int, int]]] = {}
    for each in days:
        report = reports.get(each.filing)
        if report is None or each.value is None or any(part.value is None for part in each.parts):
            continue
        left = _left_to_the_owners(filings, report, each.day)
        if left is not None and abs(left - each.value) > _ROUNDED_BY:
            lines = tuple(sorted(part.written for part in each.parts))
            off.setdefault(lines, []).append((each.day, each.value, left))
    return [
        Doubt(
            f"balance:{on[0][0].isoformat()}",
            f"On {listed([each[0] for each in on])} {answer.spec.name}, read from "
            f"{' + '.join(lines)}, is not total assets less total liabilities. On "
            f"{on[0][0].isoformat()} it is {millions(on[0][1])} million, and the day's "
            f"balance sheet leaves {millions(on[0][2])} million: "
            f"{millions(abs(on[0][2] - on[0][1]))} million "
            f"{'is missing' if on[0][2] > on[0][1] else 'is too much'}. A line is left out or "
            "counted twice, or a note's total is named in place of the balance sheet's. Mend "
            "the lines: no reason is taken for a difference.",
            refused=True,
        )
        for lines, on in sorted(off.items(), key=lambda each: each[1][0][0])
    ]
