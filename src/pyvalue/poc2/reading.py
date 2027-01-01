"""A figure as the agent's lines give it, on every day that is wanted (ADR 0139, 0140, 0141).

The agent names lines and types no amount (ADR 0070). This module is the
other half: which days a figure is wanted on, and what the lines named give
on each.

- **The days wanted** are the balance-sheet days of the ten newest fiscal
  years: each year's last day, the day the oldest year opens on, and every
  quarter end between them.
- **The reading is the first trial's** (``pyvalue.poc.load``), handed no
  mapping at all, so that nothing but the agent's rows reads the figure. The
  newest report that states a day is the one read, and a number quoted from
  a page stands where no tag gives the day.
- **A day is read from one line of the answer.** Two lines that hold for the
  same day are refused: the first trial reads the later of two, and an agent
  that meant the second to be added to the first got the second alone, with
  no word from code (Ford, the run `third`; ADR 0140).
- **A day without an amount is one of three things**, and they are never
  mixed up: the company has no such debt (zero), no report states the figure
  for the day (no amount, and counted), or the answer is not finished.
- **An answer is an answer to one figure** (ADR 0141), and holds which: the
  rows it is read by are rows of that figure, and nothing else has to be
  told which figure is read.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from fractions import Fraction

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Loaded, Source, load, sold_receivables_lines
from pyvalue.poc.mapping import PlainMapping, breakdown_key, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.spec import FigureSpec
from pyvalue.sources.sec import StatementKind
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.figures import Figure

# No plain mapping: every amount is read by a row of the agent (ADR 0138).
NO_MAPPING: PlainMapping = {}

# How many fiscal years a gate of the screen reads at the most.
YEARS: int = 10

# Two balance-sheet days closer than this are one day written twice: no
# company closes its books twice within a week.
_DAYS_APART: int = 7

# The kinds of row an answer may hold. A sum is ``read_any``, which adds
# whichever of its lines a report states also where a line is named for a
# part of the company (ADR 0140); the first trial's ``read_as`` does not.
# Its two kinds that settle a question speak of a plain load, which the
# second trial does not have.
_KINDS: frozenset[RowKind] = frozenset({RowKind.READ_ANY, RowKind.READ_ALL, RowKind.NOT_PRINTED})


class DayState(StrEnum):
    """What a wanted day came to."""

    # The lines named give an amount.
    READ = "read"
    # The agent says the company has no such debt on the day: zero.
    NONE = "none"
    # The agent says no report states the figure for the day: no amount.
    NOT_STATED = "not_stated"
    # Nothing is read and nothing is said: the answer is not finished.
    EMPTY = "empty"
    # The quarter is inside a longer period that a later report restated
    # without its quarters: it has no amount of its own (ADR 0145).
    JOINED = "joined"


class Where(StrEnum):
    """Where a line that gave a part of an amount stands in its report."""

    BALANCE_SHEET = "balance sheet"
    INCOME_STATEMENT = "income statement"
    CASH_FLOW = "cash-flow statement"
    NOTE = "note"
    PAGE = "page"


class Made(StrEnum):
    """How a period's amount came about: the two are never blended unseen (ADR 0145)."""

    # The line the company prints for the figure.
    PRINTED = "printed"
    # Put together from other lines.
    WORKED_OUT = "worked out"


@dataclass(frozen=True, slots=True)
class NotStated:
    """A day the agent says no report states the figure for.

    Attributes:
        day: The day.
        reason: Why, in the agent's words: what it looked at.
    """

    day: date
    reason: str


@dataclass(frozen=True, slots=True)
class Answer:
    """What the agent says a figure is read from.

    Attributes:
        spec: The figure the answer is of.
        rows: The lines, as rows of the first trial's kind: tags added up
            (``read_any``), tags that are only together the figure
            (``read_all``), or that the company has none (``not_printed``).
            No two of them hold for the same day.
        amounts: Numbers quoted from a report's page by page and line, for a
            day no tag gives.
        not_stated: The days no report states the figure for.
    """

    spec: FigureSpec
    rows: tuple[AgentRow, ...] = ()
    amounts: tuple[PageAmount, ...] = ()
    not_stated: tuple[NotStated, ...] = ()

    def __post_init__(self) -> None:
        """Refuse what is no answer: another figure, a kind not used here, lines that overlap."""
        figure = self.spec.figure
        for row in self.rows:
            if row.figure is not figure or row.kind not in _KINDS:
                raise Poc2Error(
                    f"a row of {row.figure.value} of the kind {row.kind.value} is no answer for "
                    f"{figure.value}"
                )
        for place, row in enumerate(self.rows, start=1):
            for other_place, other in enumerate(self.rows[place:], start=place + 1):
                shared = _shared_days(row, other)
                if shared is not None:
                    raise Poc2Error(
                        f"Lines {place} and {other_place} both hold for {shared}. Each day is "
                        f"read from one line: put every tag that makes {self.spec.name} on those "
                        "days into one line, or end one line before the other starts. A line "
                        "neither adds to another nor replaces it."
                    )
        for amount in self.amounts:
            if amount.figure is not figure:
                raise Poc2Error(
                    f"a page amount of {amount.figure.value} is no answer for {figure.value}"
                )

    def row_for(self, day: date) -> AgentRow | None:
        """Return the row that says how the figure is read on a day; None where none holds."""
        return next((row for row in self.rows if row.covers(day)), None)


def _shared_days(row: AgentRow, other: AgentRow) -> str | None:
    """Say which days two rows both hold for, in words; None where they share none."""
    since = max(row.since or date.min, other.since or date.min)
    until = min(row.until or date.max, other.until or date.max)
    if since > until:
        return None
    first = "the first day" if since == date.min else since.isoformat()
    last = "the newest day" if until == date.max else until.isoformat()
    return first if first == last else f"{first} to {last}"


@dataclass(frozen=True, slots=True)
class Part:
    """One line that gave a part of a day's amount.

    Attributes:
        written: The line: a tag, a tag with its part of the company in
            square brackets, or the page and line of a quoted number.
        value: Its amount; None for a quoted number, whose amount is the
            day's as a whole.
        where: Where it stands in the report.
        tag: The tag as the report writes it; empty for a quoted number.
        breakdown: The part of the company the amount is stated for, as the
            report writes it; None for the company as a whole and for a
            quoted number.
        weight: 1 where the answer adds the line, -1 where it takes it
            away. A quoted number is added: its own sign is in its amount.
    """

    written: str
    value: int | None
    where: Where
    tag: str = ""
    breakdown: str | None = None
    weight: int = 1


@dataclass(frozen=True, slots=True)
class StretchRead:
    """One stretch a period is made of: a period one report states, with its lines.

    A fourth quarter has two, the year and its first nine months. A figure
    of the cash-flow statement, which states the year to date only, has two
    for every quarter but the first (ADR 0157).

    Attributes:
        filing: The report the stretch is read from.
        first_day: The first day of the period the report states.
        last_day: Its last day.
        parts: The lines read for it, with the amounts the report states.
    """

    filing: str
    first_day: date
    last_day: date
    parts: tuple[Part, ...]


@dataclass(frozen=True, slots=True)
class DayRead:
    """A figure on one wanted day, or for one wanted period, which its last day names.

    Attributes:
        day: The day.
        state: What the day came to.
        value: The amount: what the lines give, zero where the company has
            none, None where nothing is read.
        parts: The lines that gave it.
        filing: The report it was read from; empty where nothing is read.
        first_day: For a period with an amount, its first day; None else.
        made: For a period with an amount, whether it is printed or worked
            out; None else.
        stretches: For a period with an amount, each stretch it is made of,
            with the amounts a report states for that stretch: a fourth
            quarter has two, the year and its first nine months.
        first_reported: For a quarter and for the twelve months, whether a
            stretch is taken as its first report states it, and not as a
            later report restated it: the other stretch it is worked out
            with was never restated (ADR 0147).
        times: For a share count, what the report's count was multiplied by
            to stand on the basis of the company's newest report: a split's
            ratio, or a power of a thousand where the report states its
            counts off in scale (ADR 0169). ``value`` is the count after
            it, and the lines of ``parts`` hold what the report states.
            None where it was multiplied by nothing.
    """

    day: date
    state: DayState
    value: int | None
    parts: tuple[Part, ...] = ()
    filing: str = ""
    first_day: date | None = None
    made: Made | None = None
    stretches: tuple[StretchRead, ...] = ()
    first_reported: bool = False
    times: Fraction | None = None


def years_of(filings: CompanyFilings) -> Loaded:
    """Read a company's fiscal years, and no figure: the load with nothing to read."""
    return load(filings, NO_MAPPING)


def wanted_days(filings: CompanyFilings, loaded: Loaded) -> tuple[date, ...]:
    """List the days a balance is wanted on, the oldest first.

    Every day a balance sheet of the company shows, and the last day of
    every closed fiscal year, from the day the oldest of the ten newest
    fiscal years opens on. A year-end that only a report in pages states is
    wanted too: its balance is quoted from the page (ADR 0120). The opening
    day itself is wanted only where a balance sheet shows it.

    Args:
        filings: The company and its reports.
        loaded: The company's fiscal years (``years_of``).
    """
    on_a_sheet = {day for report in filings.reports for day in report.view.balance_days}
    closed = loaded.closed[-YEARS:]
    if not closed:
        return tuple(sorted(on_a_sheet))
    opens_on = closed[0].first_day - timedelta(days=1)
    year_ends = {year.last_day for year in closed if year.last_day is not None}
    return _one_day_each(filings, [day for day in on_a_sheet | year_ends if day >= opens_on])


def _one_day_each(filings: CompanyFilings, days: Sequence[date]) -> tuple[date, ...]:
    """Keep one day where two reports write the same balance sheet under days a few apart.

    Deere's report for 2016 dates its year-end 31 October, and the next
    year's report, which counts in weeks, dates the same balance sheet 30
    October. They are one day of the company's books, and the newer report's
    date is the one its later reports go on with.
    """
    newest: dict[date, date] = {}
    for report in filings.reports:
        for day in report.view.balance_days:
            newest[day] = max(newest.get(day, date.min), report.printed.report.filed_on)
    kept: list[date] = []
    for day in sorted(days):
        if kept and (day - kept[-1]).days < _DAYS_APART:
            # A year-end no balance sheet shows gives way to one a sheet shows.
            if newest.get(day, date.min) >= newest.get(kept[-1], date.min):
                kept[-1] = day
            continue
        kept.append(day)
    return tuple(kept)


def added_by_the_load(report: Report, figure: Figure) -> Mapping[str, int]:
    """Return the lines the load adds to a figure by itself, in one report, each with its sign.

    Only operating cash flow has any: what a company collects on receivables
    it sold, added, and what it pays into them, taken away (the author's
    rule, ADR 0137; carried out by code in the second trial too, ADR 0157).
    The load tells them by the names the report's cash-flow statement
    prints, whatever lines an answer names.

    Args:
        report: The report.
        figure: The figure that is read.

    Returns:
        For each such line, by what its tag is matched by: 1 or -1.
    """
    if figure is not Figure.OPERATING_CASH_FLOW:
        return {}
    return {tag_key(tag): weight for tag, weight in sold_receivables_lines(report).items()}


def weight_of(row: AgentRow | None, fact: Fact, added: Mapping[str, int] | None = None) -> int:
    """Return whether a line is added to a figure or taken away: 1 or -1.

    Args:
        row: The row that holds for the day, or for the day the period ends
            on; None where none holds.
        fact: The line's amount, as a report states it.
        added: The lines the load adds by itself in the fact's report, each
            with its sign (``added_by_the_load``); None where it adds none.

    Returns:
        The sign the row names the line with. Where the row does not name
        it: the sign the load adds it with by itself, and 1 for any other
        line read by no row.
    """
    part = None if fact.breakdown is None else breakdown_key(fact.breakdown)
    for term in () if row is None else row.terms:
        named = None if term.breakdown is None else breakdown_key(term.breakdown)
        if tag_key(term.tag) == tag_key(fact.tag) and named == part:
            return term.weight
    if added is not None and part is None:
        return added.get(tag_key(fact.tag), 1)
    return 1


def written_lines(parts: Sequence[Part]) -> str:
    """Write the lines of a reading in one row, with a minus before one that is taken away.

    The same words stand in a run's files and in a doubt, for a day and for
    a period: `a + b - c`. A line the answer takes away was written with a
    plus on a day before ADR 0152, so that McDonald's cash of 2016-12-31
    read `1,223.4 + (174.0 below zero) = 1,397.4`.
    """
    lines = "".join(f" {'-' if part.weight < 0 else '+'} {part.written}" for part in parts)
    return lines.removeprefix(" + ").strip()


def _part(filings: CompanyFilings, source: Source, row: AgentRow | None) -> Part:
    """Say which line one source of an amount is, where it stands, and with which sign."""
    fact = source.fact
    if fact is None:
        return Part(source.written, None, Where.PAGE)
    shown = filings.reports[source.report].view.lines.get(StatementKind.BALANCE_SHEET, frozenset())
    where = Where.BALANCE_SHEET if fact.tag in shown else Where.NOTE
    return Part(source.written, fact.value, where, fact.tag, fact.breakdown, weight_of(row, fact))


def read_days(filings: CompanyFilings, days: Sequence[date], answer: Answer) -> tuple[DayRead, ...]:
    """Read a figure on every wanted day by the agent's answer to it.

    Args:
        filings: The company and its reports.
        days: The wanted days (``wanted_days``).
        answer: The agent's answer.

    Returns:
        One reading a day, in the order of the days.
    """
    loaded = load(filings, NO_MAPPING, answer.rows, answer.amounts)
    not_stated = {each.day for each in answer.not_stated}
    read: list[DayRead] = []
    for day in days:
        row = answer.row_for(day)
        if row is not None and row.kind is RowKind.NOT_PRINTED:
            # The company has no such debt: zero, and not a missing amount.
            read.append(DayRead(day, DayState.NONE, 0))
            continue
        amount = loaded.on_day(answer.spec.figure, day)
        if amount is None:
            state = DayState.NOT_STATED if day in not_stated else DayState.EMPTY
            read.append(DayRead(day, state, None))
            continue
        sources = [loaded.sources[place] for each in amount.rows for place in each.facts]
        filing = filings.reports[sources[0].report].printed.report.filing if sources else ""
        parts = tuple(_part(filings, source, row) for source in sources)
        read.append(DayRead(day, DayState.READ, amount.value, parts, filing))
    return tuple(read)
