"""What code doubts about an answer, after it has read the lines named (ADR 0139, 0140).

An agent's wrong line is as silent as a mapping's: the amount it gives looks
like any other. So every answer is read first and then looked at the way a
reader of the balance sheet would look at it. Nothing here asks a model: the
doubts cost no request.

- **Some doubts refuse the answer.** A day left empty, a line no report
  states, a line that states nothing on the days it is named for, a line
  counted twice through its own sum or beside a part of itself, a number
  quoted for a day said to have none, more debt than there are current
  liabilities. No reason can make these right.
- **The others ask for a reason.** A line that speaks of borrowing and is
  not named, a line named from outside the current liabilities, a line whose
  name speaks of something else too, a hole in the series or a stretch far
  below the days beside it. Each may be right, and the agent says why; the
  reasons are kept for whoever checks the run.
- **Three of them look at parts of the company** (ADR 0140), which a line
  may be stated for: a part the report states beside one the answer reads,
  a part that states more than the line as a whole, and a line named for
  other days that states more on a day than all that is read there. Ford's
  debt is printed by parts only, and an answer that read the smallest part
  alone on eight days was kept (the run `third`).

Which lines speak of borrowing is told by their printed names and the names
of their tags, not by a list of tags: a list holds for one vocabulary, and
the trial is meant for every market (ADR 0138).

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.accept import page_refusals
from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.lines import Line
from pyvalue.poc2.parts import amounts_on, by_tag_and_day, is_part_of, of_one_kind
from pyvalue.poc2.reading import NO_MAPPING, Answer, DayRead, DayState, Part, read_days
from pyvalue.sources.xbrl import Fact

# What a line that is borrowed money is called, in small letters: in its
# printed name, or in its tag's name, which is written without spaces.
_BORROWING: tuple[str, ...] = (
    "borrow",
    "debt",
    "notes payable",
    "note payable",
    "notespayable",
    "loan",
    "commercial paper",
    "commercialpaper",
    "debenture",
    "bonds",
    "credit facilit",
    "line of credit",
    "lines of credit",
    "lineofcredit",
    "overdraft",
    "current maturities",
)

# What makes such a name something else: money lent or invested, not owed.
_NOT_OWED: tuple[str, ...] = (
    "receivable",
    "securities",
    "investment",
    "asset",
    "held for sale",
    "heldforsale",
)

# What says a borrowing is due within a year.
_WITHIN_A_YEAR: tuple[str, ...] = (
    "current",
    "short-term",
    "short term",
    "shortterm",
    "within one year",
    "withinoneyear",
    "next twelve months",
    "nexttwelvemonths",
    "commercial paper",
    "commercialpaper",
)

# What says a borrowing is due later than a year. A balance sheet without a
# current part prints its long-term borrowings among all its liabilities, and
# they are not asked about.
_LATER: tuple[str, ...] = ("long-term", "long term", "longterm", "noncurrent", "non-current")

# What a note's line about debt is called when it is not the debt itself: its
# long-term part, its fair value, what is left to draw, its interest.
_NOT_THE_DEBT: tuple[str, ...] = (
    "noncurrent",
    "non-current",
    "excluding current",
    "net of current",
    "less current",
    "fair value",
    "fairvalue",
    "unamortized",
    "discount",
    "premium",
    "issuance cost",
    "interest",
    "capacity",
    "available",
    "unused",
    "maximum",
    "weighted",
    "repayment",
    "proceeds",
)

# What a printed name speaks of that is no borrowing: a line that joins debt
# with one of these is read whole only on purpose.
_SOMETHING_ELSE: tuple[str, ...] = (
    "lease",
    "accrued",
    "other",
    "deferred",
    "accounts payable",
    "trade",
    "deposit",
    "derivative",
    "customer",
)

# How many lines of the notes are asked about at the most: the largest first.
MOST_NOTE_DOUBTS: int = 8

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


@dataclass(frozen=True, slots=True)
class Judgement:
    """An answer, read and looked at.

    Attributes:
        days: Short-term debt on every wanted day, as the answer gives it.
        refusals: Why the answer cannot be kept, each in words; empty where
            nothing refuses it.
        doubts: The doubts the agent may answer with a reason.
        unanswered: Those of them it has given no reason for.
    """

    days: tuple[DayRead, ...]
    refusals: tuple[str, ...]
    doubts: tuple[Doubt, ...]
    unanswered: tuple[Doubt, ...]

    @property
    def kept(self) -> bool:
        """Whether code keeps the answer: nothing refuses it, and every doubt has a reason."""
        return not self.refusals and not self.unanswered


def speaks_of_borrowing(text: str) -> bool:
    """Say whether a line's name, in small letters, is that of money owed to a lender."""
    return any(word in text for word in _BORROWING) and not any(word in text for word in _NOT_OWED)


def due_within_a_year(text: str) -> bool:
    """Say whether a line's name, in small letters, says it is due within a year.

    `noncurrent` holds the word `current` and means the opposite, so it is
    taken out before the words are looked for.
    """
    cleared = text.replace("noncurrent", "").replace("non-current", "")
    return any(word in cleared for word in _WITHIN_A_YEAR)


def _due_later(text: str) -> bool:
    """Say whether a line's name says it is due after a year, and nothing of it within one."""
    return any(word in text for word in _LATER) and not due_within_a_year(text)


def _listed(days: Sequence[date]) -> str:
    """Write some days, the first twelve and how many more."""
    shown = ", ".join(day.isoformat() for day in days[:_MOST_DAYS])
    more = len(days) - _MOST_DAYS
    return f"{shown} and {more} more" if more > 0 else shown


def _holds(filings: CompanyFilings) -> dict[str, set[str]]:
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


def _named(rows: Sequence[AgentRow]) -> set[str]:
    """Return the lines some rows name for the company as a whole."""
    return {tag_key(term.tag) for row in rows for term in row.terms if term.breakdown is None}


def _empty(filings: CompanyFilings, days: Sequence[DayRead]) -> list[Doubt]:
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
        f"{len(empty)} wanted days have no amount: {_listed(empty)}. Name a line a report states "
        "for them, quote the number from a page, say the company has none (a row 'none'), or "
        "say no report states it ('not_stated')."
    )
    if cover:
        words += f" Reports whose balance sheet shows such a day: {', '.join(cover[:_MOST_DAYS])}."
    if in_pages:
        words += f" Reports in pages only: {', '.join(in_pages)}."
    return [Doubt("empty", words, refused=True)]


def _said_and_read(days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
    """Refuse a day answered 'not stated' that the lines named give an amount for."""
    said = {each.day for each in answer.not_stated}
    both = [each.day for each in days if each.state is DayState.READ and each.day in said]
    if not both:
        return []
    return [
        Doubt(
            "stated",
            f"'not_stated' names {_listed(both)}, and a line of the answer gives an amount "
            "there. Take the days out of 'not_stated'.",
            refused=True,
        )
    ]


def _quoted_and_none(answer: Answer) -> list[Doubt]:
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


def _unknown(filings: CompanyFilings, lines: Sequence[Line], answer: Answer) -> list[Doubt]:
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


def _twice(holds: Mapping[str, set[str]], answer: Answer) -> list[Doubt]:
    """Refuse a row that counts money twice.

    A line written twice in one row is added twice. So is a sum of the
    balance sheet named beside a line added into it.
    """
    doubts: list[Doubt] = []
    for row in answer.rows:
        written = [(tag_key(term.tag), term.breakdown) for term in row.terms]
        for key, breakdown in sorted({each for each in written if written.count(each) > 1}):
            doubts.append(
                Doubt(
                    f"twice:{key}",
                    f"One row names {key}{'' if breakdown is None else f'[{breakdown}]'} more "
                    "than once: the amount would count twice.",
                    refused=True,
                )
            )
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


def _part_twice(days: Sequence[DayRead]) -> list[Doubt]:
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
            f"On {_listed(found)} the answer reads {whole} and {part}, which is a part of it: "
            "the amount counts twice. Take the smaller part out of the line.",
            refused=True,
        )
        for (whole, part), found in sorted(twice.items())
    ]


def _names_nothing(filings: CompanyFilings, days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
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


def _above(lines: Sequence[Line], days: Sequence[DayRead]) -> list[Doubt]:
    """Refuse more short-term debt than the balance sheet has current liabilities."""
    totals = [line for line in lines if line.is_current_total]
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
            f"Short-term debt is more than the current liabilities on {_listed(above)}. A line "
            "named is not a part of them, or is counted twice.",
            refused=True,
        )
    ]


def _on_a_wanted_day(line: Line, wanted: set[date]) -> int:
    """Return a line's newest amount on a wanted day; 0 where it states none there."""
    stated = [(day, each.value) for day, each in line.by_day.items() if day in wanted]
    return max(stated)[1] if stated else 0


def _unnamed(
    lines: Sequence[Line], holds: Mapping[str, set[str]], days: Sequence[DayRead], answer: Answer
) -> list[Doubt]:
    """Ask about a line that speaks of borrowing due within a year and is not named.

    A line under the current liabilities needs only to speak of borrowing: it
    is due within a year by where it stands. A line of the notes has to say
    so itself, and must not be something about the debt, such as its fair
    value. A line that a named sum already holds, or that is the sum of
    named lines, is counted, and is not asked about.
    """
    wanted = {each.day for each in days}
    named = _named(answer.rows)
    counted = set(named)
    for total in named:
        counted |= holds.get(total, set())
    counted |= {total for total, parts in holds.items() if parts & named}
    under: list[Doubt] = []
    notes: list[tuple[int, Doubt]] = []
    for line in lines:
        if line.key in counted or line.is_current_total or not speaks_of_borrowing(line.text):
            continue
        newest = _on_a_wanted_day(line, wanted)
        if not any(each.value for day, each in line.by_day.items() if day in wanted):
            continue
        told = f"{line.label} ({line.tag}), newest amount {millions(newest)} million"
        if line.under_current:
            if _due_later(line.text):
                continue
            under.append(
                Doubt(
                    f"unnamed:{line.tag}",
                    f"The balance sheet prints {told} under its current liabilities, its name "
                    "speaks of borrowing, and the answer does not name it.",
                )
            )
        elif (
            not line.on_sheet
            and due_within_a_year(line.text)
            and not any(word in line.text for word in _NOT_THE_DEBT)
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


def _unnamed_by_parts(
    parts: Sequence[Line], holds: Mapping[str, set[str]], days: Sequence[DayRead], answer: Answer
) -> list[Doubt]:
    """Ask about a borrowing the balance sheet prints by parts only, of which no part is named.

    Such a line states nothing for the company as a whole, so the doubt
    about a line under the current liabilities never sees it: an answer of
    'none' for Ford would be kept.
    """
    wanted = {each.day for each in days}
    named = {tag_key(term.tag) for row in answer.rows for term in row.terms}
    counted = set(named)
    for total in _named(answer.rows):
        counted |= holds.get(total, set())
    by_tag: dict[str, list[Line]] = {}
    for line in parts:
        by_tag.setdefault(line.key, []).append(line)
    doubts: list[Doubt] = []
    for key, of_tag in sorted(by_tag.items()):
        first = of_tag[0]
        text = f"{first.label} {first.tag}".lower()
        if key in counted or not speaks_of_borrowing(text) or _due_later(text):
            continue
        if not any(line.under_current for line in of_tag):
            continue
        largest = max(_on_a_wanted_day(line, wanted) for line in of_tag)
        if not largest:
            continue
        doubts.append(
            Doubt(
                f"unnamed:{first.tag}",
                f"The balance sheet prints {first.label} ({first.tag}) by parts of the company "
                f"only, {len(of_tag)} of them in the list of lines, the largest newest amount "
                f"{millions(largest)} million. Its name speaks of borrowing, and the answer "
                "names none of its parts.",
            )
        )
    return doubts


def _parts_not_read(filings: CompanyFilings, days: Sequence[DayRead]) -> list[Doubt]:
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
      the company as a whole states 1,100.
    """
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
                    if _is_beside_the_whole(fact, part.value):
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
                f"On {_listed(sorted(on))} the report the day is read from states {written}, "
                f"{millions(on[first])} million on {first.isoformat()}, and the answer does "
                f"not read it. {why} Name it in the line for those days where it is "
                "short-term debt as well, or say why it is not.",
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
    return not any(word in fact.breakdown.lower() for word in _NOT_THE_DEBT)


_BESIDE_A_PART_READ: str = (
    "It is a part of the same kind as one the answer reads there, so the line as a whole is "
    "more than what is read."
)
_MORE_THAN_THE_WHOLE: str = (
    "That is more than {whole} states for the company as a whole, so the part is not inside "
    "the line the answer names."
)


def _left_out(filings: CompanyFilings, days: Sequence[DayRead], answer: Answer) -> list[Doubt]:
    """Ask about a line named for other days that states more on a day than all read there.

    The agent of the run `third` named Ford Credit's debt payable within one
    year, about 51,000 million, for some days, and for eight others a line
    that reads the "Other" part alone, 130 million. A line the answer itself
    takes for short-term debt, stated on a day and larger than everything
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
            and stated.get(each.day, 0) > (each.value or 0)
        ]
        if not left:
            continue
        written = _written(term.tag, term.breakdown)
        day, amount, read = left[0]
        doubts.append(
            Doubt(
                f"left:{written}",
                f"The answer names {written} for other days. A report states it on "
                f"{_listed([each[0] for each in left])} too, {millions(amount)} million on "
                f"{day.isoformat()}, which is more than the {millions(read)} million the answer "
                "reads there. Put it into the line that holds for those days, or say why it is "
                "no short-term debt on them.",
            )
        )
    return doubts


def _named_oddly(lines: Sequence[Line], answer: Answer) -> list[Doubt]:
    """Ask about a named line that stands outside the current liabilities, or is two things."""
    by_key = {line.key: line for line in lines}
    doubts: list[Doubt] = []
    for key in sorted(_named(answer.rows)):
        line = by_key.get(key)
        if line is None:
            continue
        if not line.under_current:
            where = "on the balance sheet outside" if line.on_sheet else "in a note, not under"
            doubts.append(
                Doubt(
                    f"outside:{line.tag}",
                    f"The answer names {line.label} ({line.tag}), which stands {where} the "
                    "current liabilities. Say which line of the balance sheet holds this money, "
                    "and that the answer does not count it twice. Where that line is the "
                    "long-term debt, take the line out of the answer: the screen adds short-term "
                    "and long-term debt.",
                )
            )
        if any(word in line.label.lower() for word in _SOMETHING_ELSE):
            doubts.append(
                Doubt(
                    f"mixed:{line.tag}",
                    f"The answer names {line.label} ({line.tag}), whose name speaks of "
                    "something besides borrowing. Say why the whole line is short-term debt.",
                )
            )
    return doubts


def _holes(days: Sequence[DayRead]) -> list[Doubt]:
    """Ask about days without debt that stand between two days with debt.

    A tag a company stopped using shows as such a hole: the line is there
    before and after, under two names, and the answer names one.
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
                f"Short-term debt is {millions(days[before].value)} million on "
                f"{days[before].day.isoformat()}, nothing from {between[0].day.isoformat()} to "
                f"{between[-1].day.isoformat()}, and {millions(days[after].value)} million on "
                f"{days[after].day.isoformat()}. Say whether the company had none in between, "
                "or a line is missing.",
            )
        )
    return doubts


def _read_from(parts: Sequence[Part]) -> str:
    """Write the lines a day is read from, for a doubt."""
    return " + ".join(part.written for part in parts) or "no line"


def _lows(days: Sequence[DayRead]) -> list[Doubt]:
    """Ask about a stretch of days far below the days on both sides of it.

    A sum adds whichever of its lines a report states. So a report that tags
    one part of a line and prints the other untagged gives the one part
    alone, with no word: Ford's report for the first quarter of 2016 tags
    1,941 million of the 47,741 its page prints. Such a day stands under a
    tenth of the days beside it. A stretch of nothing but zero is a hole,
    which is asked about already.
    """
    stated = [each for each in days if each.value is not None]
    doubts: list[Doubt] = []
    place = 1
    while place < len(stated) - 1:
        before = stated[place - 1]
        end = place
        while end < len(stated) - 1 and (stated[end].value or 0) * _TIMES_BELOW < (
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
                f"Short-term debt is {millions(before.value)} million on "
                f"{before.day.isoformat()}, {millions(first.value)} million on "
                f"{first.day.isoformat()} and under a tenth of the days beside them from "
                f"{low[0].day.isoformat()} to {low[-1].day.isoformat()}, and "
                f"{millions(after.value)} million on {after.day.isoformat()}. On "
                f"{first.day.isoformat()} it is read from {_read_from(first.parts)}; on "
                f"{before.day.isoformat()} from {_read_from(before.parts)}. Say whether the "
                "borrowings fell so, or a line or a part is missing on those days. A report "
                "may tag one part of a line and print the rest untagged: then let no line hold "
                "for that day, with 'until' the day before it and 'since' the day after, and "
                "quote the whole figure from the report's page in 'page_amounts'. Look at the "
                f"report {first.filing}.",
            )
        )
        place = end
    return doubts


def doubts_of(
    filings: CompanyFilings, lines: Sequence[Line], days: Sequence[DayRead], answer: Answer
) -> tuple[Doubt, ...]:
    """Look at an answer that has been read, and say what is doubted about it.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list: those the company
            states a balance for as a whole (``lines.census``), and the
            parts of those a balance sheet prints by parts only
            (``lines.printed_by_parts``), where there are any.
        days: Short-term debt on every wanted day, as the answer gives it.
        answer: The answer.

    Returns:
        The doubts that refuse the answer first, then those the agent may
        answer with a reason.
    """
    holds = _holds(filings)
    # The checks of a line are of the company as a whole; the parts of a
    # line printed by parts only have checks of their own.
    whole = [line for line in lines if line.part is None]
    by_parts = [line for line in lines if line.part is not None]
    found = [
        *_empty(filings, days),
        *_said_and_read(days, answer),
        *_quoted_and_none(answer),
        *_unknown(filings, whole, answer),
        *_twice(holds, answer),
        *_part_twice(days),
        *_names_nothing(filings, days, answer),
        *_above(whole, days),
        *_unnamed(whole, holds, days, answer),
        *_unnamed_by_parts(by_parts, holds, days, answer),
        *_parts_not_read(filings, days),
        *_left_out(filings, days, answer),
        *_named_oddly(whole, answer),
        *_holes(days),
        *_lows(days),
    ]
    return tuple(sorted(found, key=lambda doubt: not doubt.refused))


def judge(
    filings: CompanyFilings,
    lines: Sequence[Line],
    days: Sequence[date],
    answer: Answer,
    reasons: Mapping[str, str],
    pages: Pages,
) -> Judgement:
    """Read an answer, look at it, and say whether code keeps it.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list (``doubts_of``).
        days: The wanted days.
        answer: The answer.
        reasons: The agent's reason for a doubt, by the doubt's key.
        pages: The company's saved pages, where a quoted number is looked up.

    Returns:
        The reading, why the answer is refused, the doubts that ask for a
        reason, and those still without one.
    """
    read = read_days(filings, days, answer)
    found = doubts_of(filings, lines, read, answer)
    quotes = page_refusals(filings, NO_MAPPING, answer.rows, (), answer.amounts, pages)
    asked = tuple(doubt for doubt in found if not doubt.refused)
    return Judgement(
        days=read,
        refusals=(*quotes, *(doubt.words for doubt in found if doubt.refused)),
        doubts=asked,
        unanswered=tuple(doubt for doubt in asked if not reasons.get(doubt.key, "").strip()),
    )
