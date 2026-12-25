"""Every line a company states a balance for, across all its reports (ADR 0139).

The agent decides which lines a figure is read from. It can decide well only
from the whole list: a search finds what it thinks to look for, and a
balance sheet shows 29 to 45 of the 208 to 307 balance lines a company
states, the others standing in the notes. Amazon states the current part of
its debt there and nowhere else.

A line is one tag for the company as a whole. Its amount on a day is what
the newest report that states the day gives, as the load reads it.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.filings import CompanyFilings, Report, label_of, statement_labels
from pyvalue.poc.mapping import tag_key
from pyvalue.sources.sec import StatementKind

# What a balance sheet calls the sum of its current liabilities, by the
# tag's name without its vocabulary: the US one and the international one.
CURRENT_TOTALS: frozenset[str] = frozenset({"LiabilitiesCurrent", "CurrentLiabilities"})

# The sum of all liabilities, for a balance sheet that has no current part:
# a bank's, a broker's, an insurer's.
_ALL_TOTALS: frozenset[str] = frozenset({"Liabilities"})


@dataclass(frozen=True, slots=True)
class Stated:
    """A line's amount on one day.

    Attributes:
        value: The amount.
        filing: The newest report that states it for the day.
    """

    value: int
    filing: str


@dataclass(frozen=True, slots=True)
class Line:
    """One line of a company: a tag, with everything its reports state for it.

    Attributes:
        key: What the tag is matched by (``mapping.tag_key``).
        tag: The tag as the newest report that states it writes it.
        label: The words that report prints for it: those of its balance
            sheet where it stands there.
        on_sheet: Whether a balance sheet of the company shows it.
        under_current: Whether a balance sheet adds it into its current
            liabilities; into all its liabilities where the sheet has no
            current part.
        by_day: Its amount on each day a report states it for.
    """

    key: str
    tag: str
    label: str
    on_sheet: bool
    under_current: bool
    by_day: Mapping[date, Stated]

    @property
    def is_current_total(self) -> bool:
        """Whether the line is the sum of the current liabilities itself."""
        return name_of(self.tag) in CURRENT_TOTALS

    @property
    def text(self) -> str:
        """The words a search looks in: the printed name and the tag, in small letters."""
        return f"{self.label} {self.tag}".lower()


def name_of(tag: str) -> str:
    """Return a tag's name without its vocabulary: `LiabilitiesCurrent`."""
    return tag.rpartition(":")[2]


def _added_into(report: Report, totals: frozenset[str]) -> set[str]:
    """Return every line a report's balance sheet adds into one of some totals, however deep."""
    signed = report.view.signed
    found: set[str] = set()
    waiting = [total for total in signed if name_of(total) in totals]
    while waiting:
        for part, _ in signed.get(waiting.pop(), ()):
            if part not in found:
                found.add(part)
                # A part may be a sum itself: debt due within a year, of
                # commercial paper and the current part of long-term debt.
                waiting.append(part)
    return found


def under_current(report: Report) -> frozenset[str]:
    """Return the lines one report's balance sheet adds into its current liabilities.

    Where the sheet has no current part, the lines it adds into all its
    liabilities. Each by what its tag is matched by.
    """
    added = _added_into(report, CURRENT_TOTALS) or _added_into(report, _ALL_TOTALS)
    return frozenset(tag_key(tag) for tag in added)


def census(filings: CompanyFilings) -> tuple[Line, ...]:
    """List every line the company's reports state a balance for.

    Args:
        filings: The company and its reports, the oldest first.

    Returns:
        The lines under current liabilities first, then the others of a
        balance sheet, then those of the notes; each group by its printed
        name. A report in pages only has no tags and adds nothing.
    """
    tags: dict[str, str] = {}
    labels: dict[str, str] = {}
    on_sheet: set[str] = set()
    current: set[str] = set()
    by_day: dict[str, dict[date, Stated]] = {}
    # The oldest report first, so that a newer one has the last word on a
    # line's name and on a day two reports state.
    for report in filings.reports:
        filing = report.printed.report.filing
        sheet = statement_labels(report, StatementKind.BALANCE_SHEET)
        shown = report.view.lines.get(StatementKind.BALANCE_SHEET, frozenset())
        current.update(under_current(report))
        for (key, first_day, day), fact in report.facts.items():
            if first_day is not None:
                continue
            tags[key] = fact.tag
            labels[key] = sheet.get(fact.tag) or label_of(report, fact.tag)
            if fact.tag in shown:
                on_sheet.add(key)
            by_day.setdefault(key, {})[day] = Stated(fact.value, filing)
    lines = [
        Line(key, tags[key], labels[key], key in on_sheet, key in current, by_day[key])
        for key in tags
    ]
    return tuple(
        sorted(
            lines,
            key=lambda line: (
                not line.under_current,
                not line.on_sheet,
                line.label.lower(),
                line.key,
            ),
        )
    )


def current_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Return the lines a balance sheet adds into its current liabilities, the sum last.

    Where no balance sheet states such a sum, every line a balance sheet
    shows: the agent is told which case it is by what it sees.
    """
    under = [line for line in lines if line.under_current or line.is_current_total]
    if not under:
        return tuple(line for line in lines if line.on_sheet)
    return tuple(sorted(under, key=lambda line: line.is_current_total))


def alternatives(words: str) -> tuple[tuple[str, ...], ...]:
    """Read what a search is given: alternatives separated by `|`, each some words.

    `commercial paper | current portion debt` is two alternatives, of two
    and of three words. An empty alternative is passed over.
    """
    read = (tuple(each.lower().split()) for each in words.split("|"))
    return tuple(each for each in read if each)


def matches(text: str, wanted: Sequence[Sequence[str]]) -> bool:
    """Say whether a text in small letters holds every word of one of the alternatives.

    A word is found inside a longer one: `borrow` finds `borrowings` and
    `shorttermborrowings`. So no wildcard sign is needed, and none is read.
    """
    return any(all(word in text for word in each) for each in wanted)


def found(lines: Sequence[Line], words: str) -> tuple[Line, ...]:
    """Return the lines whose printed name or tag matches a search."""
    wanted = alternatives(words)
    return tuple(line for line in lines if matches(line.text, wanted))
