"""Every tag of a company's reports, each once (ADR 0151).

A conversation used to open with the lines that can be the figure, picked by
words in their names. Nothing proved those were all there are: Northern
Trust prints the money it keeps with the central bank under a name that does
not say "cash", and the opening on cash did not show it. So the opening now
ends with this list, which no name and no figure picks: every tag the
reports state, on any statement and in any note, the same for every figure
(the author's decision of 2026-12-30).

**What a tag of the list is.** An amount of money in a report's currency,
for a day or a period that a statement of the report shows: what a report's
``facts`` and ``parts`` hold, which is all an answer can be read from. A
share count or an amount per share is not among them, and a report in pages
only has no tags. For the conversation on the share count the reports are
read in shares (ADR 0168, ``stated_periods.in_shares``): the list is then
of the tags that count shares, and holds no tag of money.

**One row a tag.** A company's own tag written under two prefixes is one
tag, as it is one line everywhere (``mapping.tag_key``). The one exception
is a tag that states a balance on a day in some reports and an amount for a
period in others, which a company's own tags do: Sempra has six such. An
answer reads the two differently, a balance on a day and an amount by
quarter, so each is a row and says which it is.

**A tag stated only for parts of the company is a row too** (decision 4):
Amazon states its commercial paper by instrument and gives no amount of it
for the company. Such a tag has no amount of its own, and says how many
parts it is stated for.

Author: Emre Tezel
"""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from pyvalue.poc.filings import CompanyFilings, Report, label_of, statement_labels
from pyvalue.sources.sec import StatementKind
from pyvalue.sources.xbrl import Fact


class Stands(StrEnum):
    """Where a tag stands: on the first of the three statements that shows it, or in notes."""

    BALANCE_SHEET = "balance sheet"
    INCOME_STATEMENT = "income statement"
    CASH_FLOW = "cash-flow statement"
    NOTE = "note only"


# The statements in the order a tag is looked for on them. The cash-flow
# statement shows net income and the cash of the balance sheet again: such a
# tag stands where it is printed first.
_STATEMENTS: tuple[tuple[StatementKind, Stands], ...] = (
    (StatementKind.BALANCE_SHEET, Stands.BALANCE_SHEET),
    (StatementKind.INCOME, Stands.INCOME_STATEMENT),
    (StatementKind.CASH_FLOW, Stands.CASH_FLOW),
)

# The places in the order of the list.
_PLACE: dict[Stands, int] = {stands: place for place, stands in enumerate(Stands)}

# A tag by what it is matched by, and whether it states an amount for a period.
type _Key = tuple[str, bool]


@dataclass(frozen=True, slots=True)
class Newest:
    """The newest amount a tag states for the company as a whole.

    Attributes:
        value: The amount.
        months: For a period, how many months it is long; None for a
            balance. A quarterly report states a quarter and the year to
            date for the same last day: the longer of the two is the one
            kept, so the months say which amount this is.
    """

    value: int
    months: int | None


@dataclass(frozen=True, slots=True)
class Tag:
    """One tag of a company, with what its reports say of it.

    Attributes:
        key: What the tag is matched by (``mapping.tag_key``).
        tag: The tag as the newest report that states it writes it.
        label: The words that report prints for it.
        stands: Where it stands, by the first statement that shows it in
            any report.
        of_a_period: Whether it states an amount for a period, and not a
            balance on a day.
        first: The first day it is stated for: of a period, its first day.
        last: The last day it is stated for.
        newest: Its newest amount for the company as a whole; None where no
            report states one, only amounts for parts of the company.
        parts: How many parts of the company it is stated for, each
            spelling counted.
    """

    key: str
    tag: str
    label: str
    stands: Stands
    of_a_period: bool
    first: date
    last: date
    newest: Newest | None
    parts: int

    @property
    def by_parts_only(self) -> bool:
        """Whether the reports state the tag for parts of the company and never as a whole."""
        return self.newest is None


@dataclass(slots=True)
class _Seen:
    """What the reports read so far say of one tag.

    Attributes:
        tag: The tag as the newest report so far writes it.
        label: The words that report prints for it.
        first: The first day it is stated for.
        last: The last day it is stated for.
        newest: The newest amount so far.
        chosen_by: What that amount was chosen by: its last day, its length
            in days, and the place of its report. The greatest wins.
    """

    tag: str
    label: str
    first: date
    last: date
    newest: Newest
    chosen_by: tuple[date, int, int]


def _months(days: int) -> int:
    """Say how many months a period of some days is: 91 days are 3, 371 are 12."""
    return (days * 12 + 182) // 365


def _see(seen: dict[_Key, _Seen], line: _Key, fact: Fact, label: str, rank: int) -> None:
    """Take one amount into what is known of its tag.

    The reports are read the oldest first, so the newest has the last word
    on how a tag is written and what it is called.
    """
    first = fact.end if fact.start is None else fact.start
    days = (fact.end - first).days + 1
    chosen_by = (fact.end, days, rank)
    newest = Newest(fact.value, None if fact.start is None else _months(days))
    known = seen.get(line)
    if known is None:
        seen[line] = _Seen(fact.tag, label, first, fact.end, newest, chosen_by)
        return
    known.tag, known.label = fact.tag, label
    known.first, known.last = min(known.first, first), max(known.last, fact.end)
    if chosen_by >= known.chosen_by:
        known.newest, known.chosen_by = newest, chosen_by


def _places(report: Report) -> tuple[dict[str, Stands], dict[str, str]]:
    """Say where each tag of one report stands, and what its statement calls it.

    A tag two statements show stands on the first of them, and is called
    what that one calls it.
    """
    stands: dict[str, Stands] = {}
    printed: dict[str, str] = {}
    for kind, where in _STATEMENTS:
        for tag in report.view.lines.get(kind, frozenset()):
            stands.setdefault(tag, where)
        for tag, label in statement_labels(report, kind).items():
            printed.setdefault(tag, label)
    return stands, printed


def every_tag(filings: CompanyFilings) -> tuple[Tag, ...]:
    """List every tag the company's reports state, each once.

    Args:
        filings: The company and its reports, the oldest first.

    Returns:
        The tags stated for the company as a whole first: those of a balance
        sheet, of an income statement, of a cash-flow statement, and those
        only a note states. Then the tags stated for parts of the company
        only. Each group by its printed name. The same reports give the
        same list.
    """
    whole: dict[_Key, _Seen] = {}
    by_part: dict[_Key, _Seen] = {}
    parts: dict[_Key, set[str]] = {}
    shown: dict[_Key, Stands] = {}

    def stand(line: _Key, where: Stands) -> None:
        # A statement of any report is enough: a company moves a line from
        # its balance sheet into a note, and it is still a line of the sheet.
        if _PLACE[where] < _PLACE[shown.get(line, Stands.NOTE)]:
            shown[line] = where

    for rank, report in enumerate(filings.reports):
        stands, printed = _places(report)
        for (key, first_day, _), fact in report.facts.items():
            line = (key, first_day is not None)
            _see(whole, line, fact, printed.get(fact.tag) or label_of(report, fact.tag), rank)
            stand(line, stands.get(fact.tag, Stands.NOTE))
        for (key, part_key, first_day, _), fact in report.parts.items():
            line = (key, first_day is not None)
            _see(by_part, line, fact, printed.get(fact.tag) or label_of(report, fact.tag), rank)
            parts.setdefault(line, set()).add(part_key)
            stand(line, stands.get(fact.tag, Stands.NOTE))

    found = [
        Tag(
            line[0],
            seen.tag,
            seen.label,
            shown.get(line, Stands.NOTE),
            line[1],
            seen.first,
            seen.last,
            seen.newest,
            len(parts.get(line, ())),
        )
        for line, seen in whole.items()
    ]
    found.extend(
        Tag(
            line[0],
            seen.tag,
            seen.label,
            shown.get(line, Stands.NOTE),
            line[1],
            seen.first,
            seen.last,
            None,
            len(parts[line]),
        )
        for line, seen in by_part.items()
        if line not in whole
    )
    return tuple(
        sorted(
            found,
            key=lambda each: (
                each.by_parts_only,
                _PLACE[each.stands],
                each.label.lower(),
                each.key,
                each.of_a_period,
            ),
        )
    )
