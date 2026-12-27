"""What code doubts about an answer, after it has read the lines named (ADR 0139).

An agent's wrong line is as silent as a mapping's: the amount it gives looks
like any other. So every answer is read first and then looked at the way a
reader of the balance sheet would look at it. Nothing here asks a model: the
doubts cost no request.

- **Some doubts refuse the answer.** A day left empty, a line no report
  states, a line that states nothing on the days it is named for, a line
  counted twice through its own sum, more debt than there are current
  liabilities. No reason can make these right.
- **The others ask for a reason.** A line that speaks of borrowing and is
  not named, a line named from outside the current liabilities, a line whose
  name speaks of something else too, a hole in the series. Each may be
  right, and the agent says why; the reasons are kept for whoever checks
  the run.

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
from pyvalue.poc.mapping import Term, breakdown_key, tag_key
from pyvalue.poc.overrides import AgentRow
from pyvalue.poc.pages import Pages
from pyvalue.poc2.lines import Line
from pyvalue.poc2.reading import NO_MAPPING, Answer, DayRead, DayState, read_days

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


def _stated_on(filings: CompanyFilings, term: Term) -> set[date]:
    """Return the days some report states a balance on, for one line an answer names."""
    key = tag_key(term.tag)
    if term.breakdown is None:
        return {
            day
            for report in filings.reports
            for (stated, first_day, day) in report.facts
            if stated == key and first_day is None
        }
    part = breakdown_key(term.breakdown)
    return {
        day
        for report in filings.reports
        for (stated, of_part, first_day, day) in report.parts
        if stated == key and of_part == part and first_day is None
    }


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
            if _stated_on(filings, term) & set(mine):
                continue
            written = term.tag if term.breakdown is None else f"{term.tag}[{term.breakdown}]"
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


def doubts_of(
    filings: CompanyFilings, lines: Sequence[Line], days: Sequence[DayRead], answer: Answer
) -> tuple[Doubt, ...]:
    """Look at an answer that has been read, and say what is doubted about it.

    Args:
        filings: The company and its reports.
        lines: Every line the company states a balance for (``lines.census``).
        days: Short-term debt on every wanted day, as the answer gives it.
        answer: The answer.

    Returns:
        The doubts that refuse the answer first, then those the agent may
        answer with a reason.
    """
    holds = _holds(filings)
    found = [
        *_empty(filings, days),
        *_said_and_read(days, answer),
        *_unknown(filings, lines, answer),
        *_twice(holds, answer),
        *_names_nothing(filings, days, answer),
        *_above(lines, days),
        *_unnamed(lines, holds, days, answer),
        *_named_oddly(lines, answer),
        *_holes(days),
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
        lines: Every line the company states a balance for.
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
