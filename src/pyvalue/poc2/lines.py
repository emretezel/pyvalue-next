"""Every line a company states a balance for, across all its reports (ADR 0139, 0140, 0141).

The agent decides which lines a figure is read from. It can decide well only
from the whole list: a search finds what it thinks to look for, and a
balance sheet shows 29 to 45 of the 208 to 307 balance lines a company
states, the others standing in the notes. Amazon states the current part of
its debt there and nowhere else.

A line is one tag for the company as a whole. Its amount on a day is what
the newest report whose balance sheet shows the day gives, as the load reads
it (``Amounts``): what a later statement of equity says of the day counts
only where no balance sheet shows it (ADR 0097, ADR 0144).

Some balance sheets print a line by parts of the company only: Ford its debt
payable within one year, for its car business and for Ford Credit. Such a
line states no balance for the company as a whole, so it is listed once for
each part, the part written as an answer names it (``printed_by_parts``).
Left out of the list, it made the agent open the balance sheets one by one
(ADR 0140).

A line also says whether a balance sheet adds it into its assets or its
equity. Such a line is never money owed, so the opening of a conversation on
a debt need not list it (ADR 0141): the list of every line was most of what
a conversation read, and most of that list was assets, equity and notes.

Which of its sides a balance sheet prints a line on is told by its sums: what
the company owes, what it owns, and what belongs to its owners (``Side``).
Between the liabilities and equity a company may print a line that is in
neither sum, such as redeemable minority interests (ADR 0144).

Author: Emre Tezel
"""

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum

from pyvalue.poc.filings import CompanyFilings, Report, label_of, statement_labels
from pyvalue.poc.mapping import tag_key
from pyvalue.sources.sec import StatementKind

# What a balance sheet calls the sum of its current liabilities, by the
# tag's name without its vocabulary: the US one and the international one.
CURRENT_TOTALS: frozenset[str] = frozenset({"LiabilitiesCurrent", "CurrentLiabilities"})

# The sum of all liabilities, for a balance sheet that has no current part:
# a bank's, a broker's, an insurer's.
LIABILITIES_TOTALS: frozenset[str] = frozenset({"Liabilities"})

# The sum of everything a company owns.
ASSETS_TOTALS: frozenset[str] = frozenset({"Assets"})

# The sums of the owners' share, with and without the minority shareholders',
# in the US vocabulary and the international one.
_EQUITY_TOTALS: frozenset[str] = frozenset(
    {
        "StockholdersEquity",
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        "Equity",
        "EquityAttributableToOwnersOfParent",
    }
)

# Neither these sums nor a line added into them is money owed.
_ASSET_OR_EQUITY_TOTALS: frozenset[str] = ASSETS_TOTALS | _EQUITY_TOTALS

# The sum of everything owed and of the owners' share: the foot of a balance
# sheet, which is the sum of its assets.
BOTH_SIDES_TOTALS: frozenset[str] = frozenset(
    {"LiabilitiesAndStockholdersEquity", "EquityAndLiabilities"}
)


class Side(StrEnum):
    """A side of the balance sheet, as a figure stands on one; or none, for a figure of a period."""

    # What the company owes.
    OWED = "owed"
    # What it owns.
    OWNED = "owned"
    # What belongs to its owners.
    OWNERS = "owners"
    # No side of it: an amount of a period, on the income statement (ADR
    # 0145) or on the cash-flow statement (ADR 0157). Which of the two a
    # figure's place says (``spec.Place.statement``). Its lines are in
    # ``flows``.
    EARNED = "earned"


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
        part: The part of the company the line is stated for, as the newest
            report writes it; None for the company as a whole.
        part_key: What the part is matched by (``mapping.breakdown_key``).
        asset_or_equity: Whether a balance sheet adds it into its assets or
            its equity, or it is one of those sums: never money owed. False
            where no balance sheet's sums say so, as for a line of a note.
        in_equity: Whether a balance sheet adds it into its equity, or it is
            a total of equity.
        beside_equity: Whether a balance sheet adds it straight into the sum
            of its liabilities and equity, and into neither of the two:
            redeemable minority interests. Where a sheet prints no sum of
            all its liabilities, its long-term debt stands so too.
    """

    key: str
    tag: str
    label: str
    on_sheet: bool
    under_current: bool
    by_day: Mapping[date, Stated]
    part: str | None = None
    part_key: str | None = None
    asset_or_equity: bool = False
    in_equity: bool = False
    beside_equity: bool = False

    @property
    def is_current_total(self) -> bool:
        """Whether the line is the sum of the current liabilities itself."""
        return name_of(self.tag) in CURRENT_TOTALS

    @property
    def is_liabilities_total(self) -> bool:
        """Whether the line is the sum of all the liabilities."""
        return name_of(self.tag) in LIABILITIES_TOTALS

    @property
    def is_assets_total(self) -> bool:
        """Whether the line is the sum of everything the company owns."""
        return name_of(self.tag) in ASSETS_TOTALS

    @property
    def is_equity_total(self) -> bool:
        """Whether the line is a total of equity, with or without the minority shareholders'."""
        return name_of(self.tag) in _EQUITY_TOTALS

    @property
    def is_both_sides_total(self) -> bool:
        """Whether the line is the sum of the liabilities and equity."""
        return name_of(self.tag) in BOTH_SIDES_TOTALS

    @property
    def stands(self) -> str:
        """Where the line stands, in words, and whether it is one part of the company's."""
        if self.under_current:
            where = "current liabilities"
        else:
            where = "balance sheet" if self.on_sheet else "note only"
        return where if self.part is None else f"{where}, by part"

    @property
    def written(self) -> str:
        """The line as a tool shows it: its tag, with its part in square brackets."""
        return self.tag if self.part is None else f"{self.tag}[{self.part}]"

    @property
    def text(self) -> str:
        """The words a search looks in: the printed name, the tag and the part, in small letters."""
        return f"{self.label} {self.written}".lower()


class Amounts[Key]:
    """The amount of each line on each day, as the load would read it.

    Reports are put in the oldest first, and a newer one has the last word,
    but a report whose balance sheet shows the day goes before one that
    states the day elsewhere (ADR 0097). A 2019 report of McDonald's tags its
    equity of 2018-03-31 as 4,718.8 million; the balance sheet of that day,
    which is what is read, says 4,718.8 below zero. Shown the later amount,
    an agent turned the sign of the right one (ADR 0144).
    """

    def __init__(self) -> None:
        """Start with no amount."""
        self._by_day: dict[Key, dict[date, Stated]] = {}
        self._on_a_sheet: set[tuple[Key, date]] = set()

    def put(self, key: Key, day: date, value: int, report: Report) -> None:
        """Put in what a report states for a line on a day, no older than those before it."""
        if day in report.view.balance_days:
            self._on_a_sheet.add((key, day))
        elif (key, day) in self._on_a_sheet:
            return
        filing = report.printed.report.filing
        self._by_day.setdefault(key, {})[day] = Stated(value, filing)

    def of(self, key: Key) -> Mapping[date, Stated]:
        """Return a line's amount on each day a report states it for."""
        return self._by_day.get(key, {})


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
    added = _added_into(report, CURRENT_TOTALS) or _added_into(report, LIABILITIES_TOTALS)
    return frozenset(tag_key(tag) for tag in added)


def assets_and_equity(report: Report) -> frozenset[str]:
    """Return the lines one report's balance sheet counts among its assets or its equity.

    Those two sums and every line added into one of them, however deep,
    each by what its tag is matched by.
    """
    return _with_its_totals(report, _ASSET_OR_EQUITY_TOTALS)


def _with_its_totals(report: Report, totals: frozenset[str]) -> frozenset[str]:
    """Return some totals a report's balance sheet states, and every line added into one."""
    stated = {tag for tag in report.view.signed if name_of(tag) in totals}
    return frozenset(tag_key(tag) for tag in (*stated, *_added_into(report, totals)))


def in_equity(report: Report) -> frozenset[str]:
    """Return the lines one report's balance sheet adds into its equity, and its totals of equity.

    A total no sum explains is one all the same: a company may tag the total
    with the minority shareholders' part without printing how it adds up.
    """
    totals = {
        tag_key(fact.tag) for fact in report.facts.values() if name_of(fact.tag) in _EQUITY_TOTALS
    }
    return _with_its_totals(report, _EQUITY_TOTALS) | totals


def beside_equity(report: Report) -> frozenset[str]:
    """Return the lines one report's balance sheet prints between its liabilities and its equity.

    Those added straight into the sum of both, and into no sum of the
    liabilities or of equity. A sheet without a sum of all its liabilities
    adds its long-term debt so too: a figure that reads these lines tells
    them by their names.
    """
    signed = report.view.signed
    straight = {
        tag_key(part)
        for total, parts in signed.items()
        if name_of(total) in BOTH_SIDES_TOTALS
        for part, _ in parts
    }
    owed = _with_its_totals(report, CURRENT_TOTALS | LIABILITIES_TOTALS)
    return frozenset(straight - owed - in_equity(report))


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
    not_owed: set[str] = set()
    equity: set[str] = set()
    beside: set[str] = set()
    amounts = Amounts[str]()
    # The oldest report first, so that a newer one has the last word on a
    # line's name and on a day two reports state.
    for report in filings.reports:
        sheet = statement_labels(report, StatementKind.BALANCE_SHEET)
        shown = report.view.lines.get(StatementKind.BALANCE_SHEET, frozenset())
        current.update(under_current(report))
        not_owed.update(assets_and_equity(report))
        equity.update(in_equity(report))
        beside.update(beside_equity(report))
        for (key, first_day, day), fact in report.facts.items():
            if first_day is not None:
                continue
            tags[key] = fact.tag
            labels[key] = sheet.get(fact.tag) or label_of(report, fact.tag)
            if fact.tag in shown:
                on_sheet.add(key)
            amounts.put(key, day, fact.value, report)
    return in_order(
        Line(
            key,
            tags[key],
            labels[key],
            key in on_sheet,
            key in current,
            amounts.of(key),
            # A line some balance sheet adds into its liabilities is owed,
            # whatever another report's sums make of it.
            asset_or_equity=key in not_owed and key not in current,
            in_equity=key in equity and key not in current,
            beside_equity=key in beside and key not in current and key not in equity,
        )
        for key in tags
    )


def in_order(lines: Iterable[Line]) -> tuple[Line, ...]:
    """Put lines in the order of the list: where they stand first, then their printed name."""
    return tuple(
        sorted(
            lines,
            key=lambda line: (
                not line.under_current,
                not line.on_sheet,
                line.label.lower(),
                line.key,
                line.part_key or "",
            ),
        )
    )


def _lines_by_part(
    filings: CompanyFilings, wanted: Callable[[Report], Callable[[str, date], bool]]
) -> tuple[Line, ...]:
    """Gather balances the reports state for a part of the company, as lines.

    Args:
        filings: The company and its reports, the oldest first.
        wanted: For a report, what says whether a tag's parts on a day are
            gathered: by what the tag is matched by, and the day.
    """
    tags: dict[tuple[str, str], str] = {}
    labels: dict[tuple[str, str], str] = {}
    parts: dict[tuple[str, str], str] = {}
    on_sheet: set[tuple[str, str]] = set()
    current: set[tuple[str, str]] = set()
    amounts = Amounts[tuple[str, str]]()
    # The oldest report first, as in ``census``.
    for report in filings.reports:
        sheet = statement_labels(report, StatementKind.BALANCE_SHEET)
        shown = report.view.lines.get(StatementKind.BALANCE_SHEET, frozenset())
        under = under_current(report)
        keep = wanted(report)
        for (key, part_key, first_day, day), fact in report.parts.items():
            if first_day is not None or fact.breakdown is None or not keep(key, day):
                continue
            line = (key, part_key)
            tags[line] = fact.tag
            labels[line] = sheet.get(fact.tag) or label_of(report, fact.tag)
            parts[line] = fact.breakdown
            if fact.tag in shown:
                on_sheet.add(line)
            if key in under:
                current.add(line)
            amounts.put(line, day, fact.value, report)
    return in_order(
        Line(
            line[0],
            tags[line],
            labels[line],
            line in on_sheet,
            line in current,
            amounts.of(line),
            parts[line],
            line[1],
        )
        for line in tags
    )


def _assets(report: Report) -> frozenset[str]:
    """Return the lines one report's balance sheet adds into its assets, by their keys."""
    return frozenset(tag_key(tag) for tag in _added_into(report, ASSETS_TOTALS))


def _owners(report: Report) -> frozenset[str]:
    """Return the lines one report's balance sheet prints as its owners', by their keys."""
    return in_equity(report) | beside_equity(report)


# The lines of each side of one report's balance sheet.
_LINES_OF: Mapping[Side, Callable[[Report], frozenset[str]]] = {
    Side.OWED: under_current,
    Side.OWNED: _assets,
    Side.OWNERS: _owners,
}


def printed_by_parts(filings: CompanyFilings, side: Side = Side.OWED) -> tuple[Line, ...]:
    """List the parts of every liability a balance sheet prints by parts of the company only.

    One line for each part, on the days a balance sheet shows the line and
    states no amount for the company as a whole. Only a line some balance
    sheet adds into its current liabilities is listed, or into all its
    liabilities where it has no current part: short-term debt is such a
    line, and Ford prints 27 lines by parts, its common stock by class
    among them, which would add 97 rows where 19 are of use.

    A balance stated by a part in a note, beside the line's amount for the
    whole company, is not here either: a company states hundreds of those
    (Ford 328), and a search finds them.

    Args:
        filings: The company and its reports, the oldest first.
        side: The side of the balance sheet whose lines are listed. PACCAR
            prints its cash for its trucks and for its financial services,
            and no amount for the company (ADR 0143); a company may print
            its preferred stock by series only (ADR 0144).
    """
    # By the tag and not by the report: Ford's balance sheets before 2018
    # have no current part, and print the same line by the same parts.
    on_the_side = {key for report in filings.reports for key in _LINES_OF[side](report)}

    def wanted(report: Report) -> Callable[[str, date], bool]:
        shown = {
            tag_key(tag) for tag in report.view.lines.get(StatementKind.BALANCE_SHEET, frozenset())
        }
        only = {
            (key, day)
            for (key, first_day, day) in report.only_by_part
            if first_day is None and key in shown and key in on_the_side
        }
        return lambda key, day: (key, day) in only

    parts = _lines_by_part(filings, wanted)
    if side is Side.OWED:
        return parts
    if side is Side.OWNED:
        return tuple(replace(part, asset_or_equity=True) for part in parts)
    equity = {key for report in filings.reports for key in in_equity(report)}
    return tuple(
        replace(
            part,
            asset_or_equity=part.key in equity,
            in_equity=part.key in equity,
            beside_equity=part.key not in equity,
        )
        for part in parts
    )


def never_whole(
    parts: Sequence[Line], whole: Sequence[Line], days: Collection[date]
) -> tuple[Line, ...]:
    """Keep the parts of a line that lacks an amount for the company as a whole on a wanted day.

    A report may print a line by parts only and another state the same day
    whole. Sempra's reports print the cash of its two utilities, and of what
    a new accounting rule moved, under 24 parts; its own cash is stated on
    every day. Listed, they were two thirds of its opening on cash (ADR 0143).

    Args:
        parts: The parts (``printed_by_parts``).
        whole: The lines of the company as a whole.
        days: The wanted days.
    """
    stated = {line.key: line.by_day.keys() for line in whole}
    lacking = {
        part.key
        for part in parts
        if any(day in days and day not in stated.get(part.key, ()) for day in part.by_day)
    }
    return tuple(part for part in parts if part.key in lacking)


def parts_of(filings: CompanyFilings, keys: Collection[str]) -> tuple[Line, ...]:
    """List every part some tags are stated for, on a statement or in a note.

    Args:
        filings: The company and its reports.
        keys: The tags, each by what it is matched by (``mapping.tag_key``).
    """
    return _lines_by_part(filings, lambda report: lambda key, day: key in keys)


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


def found[Found: Line](lines: Sequence[Found], words: str) -> tuple[Found, ...]:
    """Return the lines whose printed name or tag matches a search."""
    wanted = alternatives(words)
    return tuple(line for line in lines if matches(line.text, wanted))
