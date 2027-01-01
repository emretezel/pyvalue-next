"""A figure of a period: the quarters and years wanted, the lines, the reading (ADR 0145).

A balance is stated on a day. A profit is stated for a quarter and for the
year to date, and no report states a fourth quarter, so quarters have to be
worked out. That arithmetic is the statement load's, used as it is
(``pyvalue.statements.periods``, ADR 0050, through ``pyvalue.poc.load``).
This module is what the second trial adds around it:

- **A period is known by its last day**, so an answer's lines hold from a
  day to a day as they do for a balance. Every quarter end of the ten newest
  fiscal years and of the running year is wanted, and each of those years.
- **A line** is one tag with its amount for every quarter and fiscal year
  that can be made of it (``FlowLine``): 97 for the year less 70 for nine
  months is a fourth quarter of 27.
- **The lines are gathered for the statement a figure stands on**, the
  income statement or the cash-flow statement (ADR 0157): which lines that
  statement shows, and what it calls them.
- **A quarter inside a longer row has no amount and says so.** Where a later
  report restates a year without its quarters, the year is one row.
- **Each period says whether it is printed or worked out**, and what each
  stretch it is made of was read from.
- **A quarter worked out of two reports is on one basis** (``bases``,
  ADR 0147), and so are the newest twelve months. A fiscal year is what the
  newest report states.
- **A share count is read as stated** (``stated_periods``, ADR 0168): a
  fiscal year and a quarter where a report states that very period, nothing
  worked out and no twelve months, each count on the basis of the newest
  report (``share_basis``, ADR 0169).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from itertools import product

from pyvalue.poc.filings import CompanyFilings, Report, label_of, statement_labels
from pyvalue.poc.load import (
    Loaded,
    Negative,
    load,
    quarters_tagged_as_years,
    stated_by_a_report,
)
from pyvalue.poc.mapping import tag_key
from pyvalue.poc.overrides import RowKind
from pyvalue.poc2.bases import Read, Silent, Stretch, on_one_basis
from pyvalue.poc2.lines import Line
from pyvalue.poc2.lines import Stated as LineStated
from pyvalue.poc2.reading import (
    NO_MAPPING,
    YEARS,
    Answer,
    DayRead,
    DayState,
    Made,
    Part,
    StretchRead,
    Where,
    added_by_the_load,
    weight_of,
)
from pyvalue.poc2.share_basis import Basis, Counted, basis_of
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.stated_periods import counted_for, periods_as_stated
from pyvalue.sources.sec import StatementKind
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.load.years import Year
from pyvalue.statements.periods import NEAR, Row, Stated, cuts, flow_rows

_DAY: timedelta = timedelta(days=1)

# The longest a quarter is, in days: Kroger's first has sixteen weeks. A
# longer row is more than a quarter, whatever days are wanted inside it.
_LONGEST_QUARTER: int = 125

# A subsidiary that files its own statements inside the company's report is
# no part a figure of the company is printed by: Sempra's two utilities each
# print an operating income, and Sempra none.
_A_SUBSIDIARY: str = "legalentityaxis"

# Nor is what an older report stated, or what a new accounting rule changed.
_AS_RESTATED: tuple[str, ...] = (
    "restatement",
    "accountingpronouncements",
    "scenario",
)

# From how many stretches of a year an amount's lines are told apart: each
# may be added, taken away or passed over, and every choice is tried.
_MOST_STRETCHES: int = 7

# What the two statements of a period are called, in the words of a list.
STATEMENT_WORDS: Mapping[StatementKind, str] = {
    StatementKind.INCOME: "income statement",
    StatementKind.CASH_FLOW: "cash-flow statement",
}


def _other(statement: StatementKind) -> StatementKind:
    """Return the other of the two statements of a period."""
    if statement is StatementKind.INCOME:
        return StatementKind.CASH_FLOW
    return StatementKind.INCOME


@dataclass(frozen=True, slots=True)
class Calendar:
    """The periods a figure is wanted for.

    Attributes:
        years: The ten newest closed fiscal years, the oldest first.
        running: The year that is not closed yet; None where no report
            states a period after the last closed one.
        quarters: The last day of every quarter in them, the oldest first.
    """

    years: tuple[Year, ...]
    running: Year | None
    quarters: tuple[date, ...]

    @property
    def every_year(self) -> tuple[Year, ...]:
        """The closed years and the running one."""
        return self.years if self.running is None else (*self.years, self.running)

    @property
    def year_ends(self) -> tuple[date, ...]:
        """The last day of each closed year."""
        return tuple(year.last_day for year in self.years if year.last_day is not None)


@dataclass(frozen=True, slots=True)
class FlowLine(Line):
    """One line of a company with its amounts by period: ``by_day`` holds its quarters.

    The lines are gathered for a figure, which stands on the income
    statement or on the cash-flow statement (ADR 0157). ``on_sheet`` says
    whether a statement of that kind shows the line.

    Attributes:
        statement: The statement the line is gathered for.
        on_other: Whether the other statement of a period shows it, in a
            report whose statement of the figure's kind does not.
        by_year: Its amount for each closed fiscal year, by the year's last
            day.
    """

    statement: StatementKind = StatementKind.INCOME
    on_other: bool = False
    by_year: Mapping[date, LineStated] = field(default_factory=dict)

    @property
    def stands(self) -> str:
        """Where the line stands, in words, and whether it is one part of the company's."""
        if self.on_sheet:
            where = STATEMENT_WORDS[self.statement]
        else:
            where = STATEMENT_WORDS[_other(self.statement)] if self.on_other else "note only"
        return where if self.part is None else f"{where}, by part"


@dataclass(frozen=True, slots=True)
class PeriodsRead:
    """A figure for every wanted period, as an answer gives it.

    Attributes:
        quarters: The quarters, the oldest first.
        years: The closed fiscal years, the oldest first.
        twelve_months: The twelve months to the newest quarter; None where
            they cannot be made.
        negatives: For a figure that cannot be below zero, the periods the
            answer's lines give below zero, which the load reads nothing
            from (ADR 0064): a year to date a report states so, and a
            quarter the difference of two years to date would make so.
            Empty for any other figure.
        basis: For a share count, what each report's counts were multiplied
            by to stand on one basis, and what was found on the way (ADR
            0169). None for an amount of money.
    """

    quarters: tuple[DayRead, ...]
    years: tuple[DayRead, ...]
    twelve_months: DayRead | None
    negatives: tuple[Negative, ...] = ()
    basis: Basis | None = None


def _whole_years(years: Sequence[Year]) -> set[tuple[date, date]]:
    """Return the first and last day of each closed year."""
    return {(year.first_day, year.last_day) for year in years if year.last_day is not None}


def calendar_of(filings: CompanyFilings, loaded: Loaded) -> Calendar:
    """List the periods a figure of a period is wanted for.

    A quarter ends where a report states a period that ends: its own, or one
    in the column of the year before. Two reports may write one end a few
    days apart; the newer report's day is kept, as the rows keep it.

    Args:
        filings: The company and its reports.
        loaded: The company's fiscal years (``reading.years_of``).
    """
    closed = loaded.closed[-YEARS:]
    running = next((year for year in loaded.years if year.last_day is None), None)
    ends: list[date] = []
    for year in (*closed, *(() if running is None else (running,))):
        ranks: dict[date, int] = {}
        for rank, report in enumerate(filings.reports):
            for first, last in report.flow_periods:
                if first >= year.first_day and (year.last_day is None or last <= year.last_day):
                    ranks[last] = rank
        ends.extend(cuts(sorted(ranks), year.first_day, ranks))
    return Calendar(closed, running, tuple(ends))


def _near(one: date, other: date) -> bool:
    """Say whether two days are one end of a period, written a few days apart."""
    return abs(one - other) < NEAR


def _laid_out(
    rows: Sequence[Row], quarters: Sequence[date]
) -> tuple[dict[date, Row], frozenset[date]]:
    """Say which wanted quarter each row is, and which are inside a longer row.

    Returns:
        The rows that are one quarter, by the wanted day they end on; and
        the wanted days a longer row holds, its last one included.
    """
    single: dict[date, Row] = {}
    joined: set[date] = set()
    for row in rows:
        assert row.first_day is not None
        inside = [
            day for day in quarters if row.first_day + NEAR <= day and day <= row.last_day - NEAR
        ]
        ends = [day for day in quarters if _near(day, row.last_day)]
        if inside or (row.last_day - row.first_day).days >= _LONGEST_QUARTER:
            joined.update((*inside, *ends))
        elif ends:
            single[ends[0]] = row
    return single, frozenset(joined)


def _of_year(rows: Sequence[Row], year: Year) -> tuple[Row, ...]:
    """Return a figure's rows of one fiscal year, in order."""
    return tuple(
        row
        for row in rows
        if row.first_day is not None
        and row.first_day >= year.first_day
        and (year.last_day is None or row.last_day <= year.last_day)
    )


def _makes_the_year(rows: Sequence[Row], year: Year) -> bool:
    """Say whether some rows of a year, which follow each other, reach from its start to its end."""
    if not rows or year.last_day is None or rows[0].first_day != year.first_day:
        return False
    follow = all(
        after.first_day == before.last_day + _DAY
        for before, after in zip(rows, rows[1:], strict=False)
    )
    return follow and _near(rows[-1].last_day, year.last_day)


# --- The lines -----------------------------------------------------------------------------------


def _lines(
    filings: CompanyFilings,
    calendar: Calendar,
    statement: StatementKind,
    facts_of: Callable[[Report], Mapping[tuple[str, str | None, date, date], Fact]],
    as_stated: bool = False,
) -> tuple[FlowLine, ...]:
    """Gather amounts for periods, as lines.

    Args:
        filings: The company and its reports, the oldest first.
        calendar: The wanted periods.
        statement: The statement the lines are gathered for: a line is
            called what that statement prints for it.
        facts_of: What of a report is gathered: by what the tag is matched
            by, what the part is matched by, and the period.
        as_stated: Whether a line has an amount only for a period a report
            states it for, with no quarter worked out and no year added up:
            for a share count (ADR 0168). The amounts are then as the newest
            report states them, on no common basis.
    """
    newest: dict[tuple[str, str | None], tuple[str, str, str | None]] = {}
    on_own: set[tuple[str, str | None]] = set()
    on_other: set[tuple[str, str | None]] = set()
    stated: dict[tuple[str, str | None], list[Stated]] = {}
    whole_years = _whole_years(calendar.years)
    # The oldest report first, so that a newer one has the last word on a
    # line's name.
    for rank, report in enumerate(filings.reports):
        if report.view.currency is None:
            continue
        own = report.view.lines.get(statement, frozenset())
        other = report.view.lines.get(_other(statement), frozenset())
        printed = statement_labels(report, statement)
        # As the reading does: a quarter's column tagged as a year is no
        # year (ADR 0096).
        repeated = quarters_tagged_as_years(report, whole_years)
        for (key, part, first, last), fact in facts_of(report).items():
            if (first, last) in repeated:
                continue
            line = (key, part)
            label = printed.get(fact.tag) or label_of(report, fact.tag)
            newest[line] = (fact.tag, label, fact.breakdown)
            if fact.tag in own:
                on_own.add(line)
            elif fact.tag in other:
                on_other.add(line)
            unit = report.unit or report.view.currency
            stated.setdefault(line, []).append(stated_by_a_report(rank, fact, unit))
    found: list[FlowLine] = []
    for line, statements in stated.items():
        by_quarter: dict[date, LineStated] = {}
        by_year: dict[date, LineStated] = {}
        if as_stated:
            periods = periods_as_stated(statements, calendar.every_year, calendar.quarters)
            by_quarter = {
                day: _line_stated(filings, each) for day, each in periods.quarters.items()
            }
            by_year = {day: _line_stated(filings, each) for day, each in periods.years.items()}
        else:
            for year in calendar.every_year:
                rows = flow_rows(statements, year.first_day, year.last_day)[0]
                for day, row in _laid_out(rows, calendar.quarters)[0].items():
                    by_quarter[day] = LineStated(row.value, _filing(filings, row.facts))
                if year.last_day is not None and _makes_the_year(rows, year):
                    facts = tuple(fact for row in rows for fact in row.facts)
                    by_year[year.last_day] = LineStated(
                        sum(row.value for row in rows), _filing(filings, facts)
                    )
        if not by_quarter and not by_year:
            continue
        tag, label, part = newest[line]
        found.append(
            FlowLine(
                line[0],
                tag,
                label,
                line in on_own,
                False,
                by_quarter,
                part,
                line[1],
                statement=statement,
                on_other=line in on_other,
                by_year=by_year,
            )
        )
    return tuple(
        sorted(
            found,
            key=lambda each: (
                not each.on_sheet,
                each.on_other,
                each.label.lower(),
                each.key,
                each.part_key or "",
            ),
        )
    )


def _filing(filings: CompanyFilings, ranks: Sequence[int]) -> str:
    """Name the newest of some reports, each given by its place."""
    return filings.reports[max(ranks)].printed.report.filing


def _line_stated(filings: CompanyFilings, stated: Stated) -> LineStated:
    """Return what a line states for one period, as its report states it."""
    assert stated.value is not None
    return LineStated(stated.value, _filing(filings, (stated.rank,)))


def flow_census(
    filings: CompanyFilings,
    calendar: Calendar,
    statement: StatementKind,
    as_stated: bool = False,
) -> tuple[FlowLine, ...]:
    """List every line the company's reports state for a period, for the company as a whole.

    Those of the figure's statement first, then the notes', then those of
    the other statement of a period; each group by its printed name.

    Args:
        filings: The company and its reports, the oldest first.
        calendar: The wanted periods.
        statement: The statement the figure stands on.
        as_stated: Whether the lines are of a share count (``_lines``).
    """
    return _lines(
        filings,
        calendar,
        statement,
        lambda report: {
            (key, None, first, last): fact
            for (key, first, last), fact in report.facts.items()
            if first is not None
        },
        as_stated,
    )


def flows_printed_by_parts(
    filings: CompanyFilings,
    calendar: Calendar,
    statement: StatementKind,
    as_stated: bool = False,
) -> tuple[FlowLine, ...]:
    """List the parts of every line a statement prints by parts of the company only.

    PACCAR prints its interest expense in the block of its financial
    services, and no amount of it for the company.

    Args:
        filings: The company and its reports, the oldest first.
        calendar: The wanted periods.
        statement: The statement the figure stands on.
        as_stated: Whether the lines are of a share count (``_lines``).
    """

    def facts_of(report: Report) -> dict[tuple[str, str | None, date, date], Fact]:
        shown = {tag_key(tag) for tag in report.view.lines.get(statement, frozenset())}
        return {
            (key, part, first, last): fact
            for (key, part, first, last), fact in report.parts.items()
            if first is not None
            and key in shown
            and (key, first, last) in report.only_by_part
            and not any(word in part.lower() for word in (_A_SUBSIDIARY, *_AS_RESTATED))
        }

    return _lines(filings, calendar, statement, facts_of, as_stated)


def flow_parts_of(
    filings: CompanyFilings,
    calendar: Calendar,
    statement: StatementKind,
    keys: frozenset[str],
    as_stated: bool = False,
) -> tuple[FlowLine, ...]:
    """List every part some tags are stated for over a period, on a statement or in a note.

    Args:
        filings: The company and its reports.
        calendar: The wanted periods.
        statement: The statement the figure stands on.
        keys: The tags, each by what it is matched by (``mapping.tag_key``).
        as_stated: Whether the lines are of a share count (``_lines``).
    """
    return _lines(
        filings,
        calendar,
        statement,
        lambda report: {
            (key, part, first, last): fact
            for (key, part, first, last), fact in report.parts.items()
            if first is not None and key in keys
        },
        as_stated,
    )


def in_place(spec: FigureSpec, lines: Sequence[FlowLine]) -> tuple[FlowLine, ...]:
    """Pick the lines of a figure's statement that can be the figure, in the order of its place."""
    by_name = {line.written: line for line in lines}
    return tuple(by_name[line.written] for line in spec.place.lines(lines))


# --- The reading ---------------------------------------------------------------------------------


def _weights(
    stretches: Sequence[tuple[date, date]], first: date, last: date
) -> tuple[int, ...] | None:
    """Say how some stretches make up a period: each added, taken away or passed over.

    The year less its first nine months is the fourth quarter. Ends a few
    days apart are one end. None where they do not make it up.
    """
    if len(stretches) > _MOST_STRETCHES:
        return None
    ends: list[date] = []

    def end(day: date) -> int:
        for place, known in enumerate(ends):
            if _near(day, known):
                return place
        ends.append(day)
        return len(ends) - 1

    wanted = (end(first), end(last + _DAY))
    placed = [(end(start), end(stop + _DAY)) for start, stop in stretches]
    # The choice that passes over the fewest comes first.
    for chosen in sorted(product((1, -1, 0), repeat=len(placed)), key=lambda each: each.count(0)):
        total = [0] * len(ends)
        total[wanted[0]] += 1
        total[wanted[1]] -= 1
        for weight, (start, stop) in zip(chosen, placed, strict=True):
            total[start] -= weight
            total[stop] += weight
        if not any(total):
            return chosen
    return None


def _where(report: Report, tag: str) -> Where:
    """Say where a line of a period stands in one report."""
    if tag in report.view.lines.get(StatementKind.INCOME, frozenset()):
        return Where.INCOME_STATEMENT
    if tag in report.view.lines.get(StatementKind.CASH_FLOW, frozenset()):
        return Where.CASH_FLOW
    return Where.NOTE


def _is_the_printed_line(filings: CompanyFilings, answer: Answer, stretch: Stretch) -> bool:
    """Say whether one stretch is read from one line that is named as the figure is."""
    if len(stretch.lines) != 1:
        return False
    (line,) = stretch.lines
    fact = line.source.fact
    if fact is None:
        # One number quoted from a page is a line the page prints.
        return True
    report = filings.reports[stretch.report]
    label = statement_labels(report, answer.spec.place.statement).get(fact.tag)
    text = f"{label or label_of(report, fact.tag)} {fact.tag}".lower()
    return line.weight > 0 and answer.spec.naming.speaks(text)


def _stretches(
    filings: CompanyFilings, loaded: Loaded, answer: Answer, row: Row
) -> tuple[Stretch, ...]:
    """Return the stretches a row is made of, each of one report.

    The row itself, or the two years to date it is the difference of. A
    number quoted from a page is for the row's own period.
    """
    assert row.first_day is not None
    found: dict[tuple[int, date, date], list[Read]] = {}
    for place in row.facts:
        source = loaded.sources[place]
        fact = source.fact
        at = (row.first_day, row.last_day)
        weight = 1
        if fact is not None:
            # A period is read by the row that holds on its last day. A line
            # the load adds by itself has the load's sign (ADR 0157).
            added = added_by_the_load(filings.reports[source.report], answer.spec.figure)
            weight = weight_of(answer.row_for(fact.end), fact, added)
            if fact.start is not None:
                at = (fact.start, fact.end)
        found.setdefault((source.report, *at), []).append(Read(source, weight))
    return tuple(Stretch(*key, tuple(lines)) for key, lines in found.items())


def _period(
    filings: CompanyFilings,
    loaded: Loaded,
    answer: Answer,
    day: date,
    rows: Sequence[Row],
    one_basis: Silent | None = None,
) -> DayRead:
    """Say what one period came to: its amount, the lines that gave it, and how it was made.

    Args:
        filings: The company and its reports.
        loaded: The company read by the answer.
        answer: The answer.
        day: The wanted day that names the period.
        rows: The rows that make the period up, in order.
        one_basis: For a quarter and for the twelve months, the periods of
            each report that say nothing: a row worked out of two reports is
            then put on one basis (ADR 0147). None for a fiscal year, which
            is what the newest report states.
    """
    written: dict[tuple[str, Where], Part] = {}
    unknown: set[tuple[str, Where]] = set()
    made_of: list[StretchRead] = []
    printed = True
    first_reported = False
    filing = ""
    value = 0
    for row in rows:
        stretches = _stretches(filings, loaded, answer, row)
        weights = _weights([(each.first_day, each.last_day) for each in stretches], *_ends(row))
        value += row.value
        if one_basis is not None and weights is not None:
            mended = on_one_basis(filings, one_basis, stretches)
            if mended is not None:
                # The row's amount moves by what each mended stretch moves.
                value += sum(
                    weight * ((after.amount or 0) - (before.amount or 0))
                    for weight, before, after in zip(weights, stretches, mended, strict=True)
                )
                stretches = mended
                first_reported = True
        for index, stretch in enumerate(stretches):
            read_from = filings.reports[stretch.report].printed.report.filing
            filing = filing or read_from
            printed = printed and _is_the_printed_line(filings, answer, stretch)
            stated = tuple(_stated_part(filings, stretch.report, line) for line in stretch.lines)
            made_of.append(StretchRead(read_from, stretch.first_day, stretch.last_day, stated))
            for part in stated:
                line = (part.written, part.where)
                if part.value is None:
                    written[line] = part
                    continue
                if weights is None:
                    unknown.add(line)
                amount = 0 if weights is None else weights[index] * part.value
                before_it = written.get(line)
                so_far = 0 if before_it is None else before_it.value or 0
                written[line] = replace(part, value=so_far + amount)
    parts = tuple(
        replace(part, value=None) if line in unknown else part for line, part in written.items()
    )
    return DayRead(
        day,
        DayState.READ,
        value,
        parts,
        filing,
        rows[0].first_day,
        Made.PRINTED if printed else Made.WORKED_OUT,
        tuple(made_of),
        first_reported,
    )


def _stated_part(filings: CompanyFilings, report: int, line: Read) -> Part:
    """Return one line of one stretch, with the amount its report states."""
    fact = line.source.fact
    if fact is None:
        return Part(line.source.written, None, Where.PAGE)
    where = _where(filings.reports[report], fact.tag)
    return Part(line.source.written, fact.value, where, fact.tag, fact.breakdown, line.weight)


def _ends(row: Row) -> tuple[date, date]:
    """Return a row's first and last day."""
    assert row.first_day is not None
    return row.first_day, row.last_day


def _without(answer: Answer, day: date) -> DayRead:
    """Say what a period without an amount is: none, not stated, or left empty."""
    row = answer.row_for(day)
    if row is not None and row.kind is RowKind.NOT_PRINTED:
        return DayRead(day, DayState.NONE, 0)
    not_stated = any(each.day == day for each in answer.not_stated)
    return DayRead(day, DayState.NOT_STATED if not_stated else DayState.EMPTY, None)


def _once(loaded: Loaded, stated: Stated) -> Stated:
    """Read one count a report states under two tags once, and not twice.

    A statement prints one line for the basic and the diluted average where
    the two are the same, and some reports tag that one number under the
    tag of the diluted average too. An answer names both tags in one line,
    which adds up whichever a report states: the same count twice. Two
    lines that state one number of shares for one period are one line.
    """
    facts = [loaded.sources[place].fact for place in stated.facts]
    counts = {fact.value for fact in facts if fact is not None}
    if len(facts) < 2 or len(counts) != 1 or any(fact is None for fact in facts):
        return stated
    return replace(stated, value=counts.pop(), facts=stated.facts[:1])


def _read_counts(
    filings: CompanyFilings, loaded: Loaded, calendar: Calendar, answer: Answer
) -> PeriodsRead:
    """Read a share count for every wanted period, as the reports state it (ADR 0168).

    A period has a count where a report states the answer's lines for that
    very period: nothing is worked out of two periods. The newest report
    that states a period has the last word, and its count is put on the
    basis of the company's newest report (ADR 0169). The fourth quarter is
    inside its year, and there are no twelve months.

    Args:
        filings: The company and its reports, read in shares.
        loaded: The company read by the answer: what each report states of
            the count (``Loaded.counts``).
        calendar: The wanted periods.
        answer: The answer.
    """
    statements = [_once(loaded, each) for each in loaded.counts.get(answer.spec.figure, ())]
    basis = basis_of(
        [
            Counted(each.rank, each.first_day, each.last_day, each.value)
            for each in statements
            if each.first_day is not None and each.value is not None
        ]
    )
    found = periods_as_stated(statements, calendar.every_year, calendar.quarters)

    def read(day: date, stated: Stated) -> DayRead:
        assert stated.value is not None
        # One row, of the period as its report states it: the lines and the
        # report are told as for any period that is read and not worked out.
        row = Row(
            stated.first_day,
            stated.last_day,
            stated.value,
            stated.currency,
            stated.found_as,
            stated.facts,
        )
        as_its_report = _period(filings, loaded, answer, day, (row,))
        times = basis.factor(stated.rank)
        if times == 1:
            return as_its_report
        return replace(
            as_its_report,
            value=basis.on_it(stated.rank, stated.value),
            made=Made.WORKED_OUT,
            times=times,
        )

    def quarter(day: date) -> DayRead:
        if day in found.quarters:
            return read(day, found.quarters[day])
        # The fourth quarter is inside its year, and so is a quarter no
        # report counts shares for under any tag: neither is a gap.
        if day in found.inside or not counted_for(filings, *found.wanted[day]):
            return DayRead(day, DayState.JOINED, None)
        return _without(answer, day)

    years = tuple(
        read(day, found.years[day]) if day in found.years else _without(answer, day)
        for day in calendar.year_ends
    )
    return PeriodsRead(tuple(quarter(day) for day in calendar.quarters), years, None, (), basis)


def read_periods(filings: CompanyFilings, calendar: Calendar, answer: Answer) -> PeriodsRead:
    """Read a figure of a period for every wanted period, by the agent's answer to it.

    Args:
        filings: The company and its reports.
        calendar: The wanted periods.
        answer: The agent's answer.
    """
    loaded = load(filings, NO_MAPPING, answer.rows, answer.amounts)
    if answer.spec.is_a_count:
        return _read_counts(filings, loaded, calendar, answer)
    rows = loaded.rows.get(answer.spec.figure, ())
    # What no report is asked about when two stretches are put on one basis:
    # as the reading does, a quarter's column tagged as a year is no year.
    whole_years = _whole_years(calendar.years)
    silent = [quarters_tagged_as_years(report, whole_years) for report in filings.reports]

    def without(day: date) -> DayRead:
        return _without(answer, day)

    single: dict[date, Row] = {}
    joined: set[date] = set()
    years: list[DayRead] = []
    for year in calendar.every_year:
        of_year = _of_year(rows, year)
        found, longer = _laid_out(of_year, calendar.quarters)
        single.update(found)
        joined.update(longer)
        if year.last_day is None:
            continue
        years.append(
            _period(filings, loaded, answer, year.last_day, of_year)
            if _makes_the_year(of_year, year)
            else without(year.last_day)
        )
    quarters = tuple(
        _period(filings, loaded, answer, day, (single[day],), silent)
        if day in single
        else DayRead(day, DayState.JOINED, None)
        if day in joined
        else without(day)
        for day in calendar.quarters
    )
    newest = _twelve_months(filings, loaded, answer, calendar, silent)
    # The load says what it left unread for being below zero, of every
    # figure that cannot be (ADR 0152, ADR 0159).
    negatives = tuple(each for each in loaded.negatives if each.figure is answer.spec.figure)
    return PeriodsRead(quarters, tuple(years), newest, negatives)


def _twelve_months(
    filings: CompanyFilings, loaded: Loaded, answer: Answer, calendar: Calendar, silent: Silent
) -> DayRead | None:
    """Read the twelve months to the newest quarter; None where they cannot be made (ADR 0095)."""
    if not calendar.quarters or loaded.as_of is None:
        return None
    newest = calendar.quarters[-1]
    if not _near(loaded.as_of, newest):
        # The figure ends before the company's newest period.
        return None
    amount = loaded.trailing(answer.spec.figure)
    if amount is None:
        return None
    return _period(filings, loaded, answer, newest, amount.rows, silent)


def stated_for(
    filings: CompanyFilings, key: str, part: str | None, days: Sequence[date]
) -> frozenset[date]:
    """Return the wanted days on which some report states a line for a period that ends there.

    Args:
        filings: The company and its reports.
        key: What the line's tag is matched by.
        part: What its part is matched by; None for the company as a whole.
        days: The wanted days.
    """
    ends = {
        last
        for report in filings.reports
        for last in (
            [end for (tag, start, end) in report.facts if tag == key and start is not None]
            if part is None
            else [
                end
                for (tag, of, start, end) in report.parts
                if tag == key and of == part and start is not None
            ]
        )
    }
    return frozenset(day for day in days if any(_near(day, end) for end in ends))
