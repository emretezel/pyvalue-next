"""The plain load: one company's figures, one row per quarter (ADR 0068, ADR 0071).

Three steps, with one rule of judgement in the first and none in the others:

1. **Each report states amounts.** For every period its statements show, a
   figure is read by the first way of the plain mapping that the report has
   the tags for (``mapping``). A way is read from the lines of the figure's
   own statement first, and from anywhere in the report where the statement
   does not show enough of its tags (ADR 0071). A row of the agent stands in
   the mapping's place for its figure and its periods (``overrides``), and
   is read as written.
2. **The reports are put together into rows.** A flow is stored by quarter,
   never for the year to date: a quarter a report prints is taken as printed,
   otherwise it is the difference of two years to date; the newest report
   that states a period wins. This is the statements load's own arithmetic,
   used as it is (``pyvalue.statements.periods``, ADR 0050), and so is the
   way a company's fiscal years are found (``load.years``).
3. **What no tag states is worked out** from the figures of the same period:
   gross profit, EBIT, the debt total, the equity lines. Again the load's own
   second pass (``pyvalue.statements.rules``, ADR 0049). One thing is the
   trial's own: where the agent has answered that a company prints no
   interest income, the pass reads it as none, so that EBIT is pretax income
   plus interest expense (ADR 0093).

Where a report's tags give a figure no amount for a period, an amount the
agent read from the report's page stands in its place (``page_amounts``,
ADR 0070): tags first, the page only where there is none.

**The one rule, on an example.** A balance sheet prints "Short-term
borrowings 50" and "Current part of long-term debt 20", and a note states
"Commercial paper 50", the same money as the first line. The sum of
short-term debt takes whichever of its tags a report states. Read from
anywhere it gives 120; read from the balance sheet first it gives 70. A
report whose balance sheet prints none of the lines is read from its notes,
as before. The rule works inside one way and never between the orders of the
mapping, so it changes an amount only for a sum of which one tag is enough.

What the statements load does beyond this is left out on purpose: no sign is
turned, no way is passed over for a later one because of where its line
stands, no company has rows of its own. What that leaves wrong is for the
check to raise and the agent to mend.

An amount that cannot be true is not hidden. Where a figure cannot be
negative, the period arithmetic leaves a negative year to date unused and
joins a quarter that would be negative with its neighbour (ADR 0064), so
that no impossible amount is stored; each such amount is returned beside the
rows, for the check to report.

Author: Emre Tezel
"""

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from functools import cache, partial

from pyvalue.db import FoundAs
from pyvalue.poc.companies import YEARLY_FORMS
from pyvalue.poc.filings import CompanyFilings, Report, statement_labels
from pyvalue.poc.mapping import PlainMapping, Reading, Term, breakdown_key, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind, says
from pyvalue.poc.page_amounts import FACTORS, PageAmount, PrintedNumber
from pyvalue.poc.section import printed_name
from pyvalue.poc.working_capital import (
    TAXES_INSIDE_ONE_LINE,
    is_change_line,
    is_lending,
    is_one_line,
    names_income_taxes,
    own_sum_reading,
    parts_under,
    sold_receivables_weight,
)
from pyvalue.sources.sec import StatementKind
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.figures import (
    BALANCE_SHEET_FIGURES,
    NEVER_NEGATIVE,
    SHARE_COUNTS,
    Figure,
)
from pyvalue.statements.load.report_view import STATEMENT_OF
from pyvalue.statements.load.years import Year, YearlyPeriods, fiscal_years
from pyvalue.statements.periods import Row, Stated, balance_rows, flow_rows
from pyvalue.statements.rules import work_out

_DAY: timedelta = timedelta(days=1)

# How many days twelve months of rows may have. A year of 52 or 53 weeks has
# 364 or 371 days; four quarters cut on other days stay inside these bounds,
# and three or five quarters do not.
_SHORTEST_TWELVE_MONTHS: int = 350
_LONGEST_TWELVE_MONTHS: int = 380

# How many days apart this year to date and the same stretch of the year
# before may be in length. A company whose quarters end on a Saturday counts
# 12 or 13 weeks to a quarter, so the two can differ by a week; a stretch one
# quarter longer or shorter differs by twelve.
_SAME_STRETCH_DAYS: int = 10

# How many lines of a fiscal year a quarterly report has to give the amount of
# a shorter period, for the year's column to be judged a repeated quarter's:
# with fewer, two lines of nothing in both periods would prove it.
_FEWEST_REPEATED: int = 5


@dataclass(frozen=True, slots=True)
class Source:
    """Where an amount comes from: one fact of one report, or one number of one of its pages.

    Attributes:
        report: The report's place among the company's, the oldest first.
        fact: The tagged fact; None for a number read from a page.
        printed: The number a page prints, where the agent read the amount
            from the report's page (ADR 0070); None for a tagged fact.
    """

    report: int
    fact: Fact | None = None
    printed: PrintedNumber | None = None

    @property
    def written(self) -> str:
        """What the amount rests on, as a file writes it.

        A tag, a tag with the part of the company it is read for in square
        brackets, or the page and line of a printed number: `page:ex13.htm#52`.
        """
        if self.fact is None:
            return "" if self.printed is None else self.printed.written
        if self.fact.breakdown is None:
            return self.fact.tag
        return f"{self.fact.tag}[{self.fact.breakdown}]"


@dataclass(frozen=True, slots=True)
class Negative:
    """A negative amount of a figure that cannot be negative, which no row holds.

    Attributes:
        figure: The figure.
        first_day: The first day of the period.
        last_day: Its last day.
        value: The amount.
        stated: Whether a report states it; otherwise it is what the
            difference of two years to date would give for a quarter.
    """

    figure: Figure
    first_day: date
    last_day: date
    value: int
    stated: bool


@dataclass(frozen=True, slots=True)
class Amount:
    """A figure's amount for a period, or on a day, made from its rows.

    Attributes:
        value: The amount: the rows added up.
        currency: Their currency.
        rows: The rows it is made of, in order.
    """

    value: int
    currency: str
    rows: tuple[Row, ...]

    @property
    def worked_out(self) -> bool:
        """Whether a rule of the second pass made it, and no tag states it."""
        return any(row.found_as is FoundAs.WORKED_OUT for row in self.rows)


def _amount(rows: Sequence[Row]) -> Amount | None:
    """Add rows up to an amount; None where they are in more than one currency."""
    if not rows or len({row.currency for row in rows}) != 1:
        return None
    return Amount(sum(row.value for row in rows), rows[0].currency, tuple(rows))


@dataclass(frozen=True, slots=True)
class Loaded:
    """One company's figures, as the plain load made them.

    Attributes:
        years: Its fiscal years in order, the running year last.
        rows: Each figure's rows in the order of their last days: one per
            quarter for a flow, or a longer one where no quarter can be
            made; one per day for a balance. Rows of a figure never overlap.
        sources: The facts the rows rest on; a row names them by their place
            here (``Row.facts``).
        negatives: The negative amounts of figures that cannot be negative,
            which no row holds.
        twelve_months: For a flow whose newest four quarters cannot be
            formed, its newest twelve months as one row: the newest fiscal
            year, plus this year to date, less the same stretch of the year
            before (ADR 0095). Such a row is beside the figure's rows and
            overlaps them; only ``trailing`` reads it.
        by_year_only: The flows whose newest closed fiscal year is read in
            a way no quarter can be: a row took a part out of one line, by
            a note only the yearly report gives (ADR 0131). They have no
            trailing twelve months.
        counts: For a share count, what each report states of it, in the
            order the reports were read: every period of every report, also
            one a newer report states again. No row is made of a share
            count (ADR 0052, ADR 0168): an average is neither a flow to
            subtract nor a balance, and two reports may count the same
            shares on two bases (ADR 0169). A statement names its facts by
            their place in ``sources``, as a row does.
    """

    years: tuple[Year, ...]
    rows: Mapping[Figure, tuple[Row, ...]]
    sources: tuple[Source, ...]
    negatives: tuple[Negative, ...]
    twelve_months: Mapping[Figure, Row] = field(default_factory=dict)
    by_year_only: frozenset[Figure] = frozenset()
    counts: Mapping[Figure, tuple[Stated, ...]] = field(default_factory=dict)

    @property
    def closed(self) -> tuple[Year, ...]:
        """The fiscal years a yearly report has closed, in order."""
        return tuple(year for year in self.years if year.last_day is not None)

    @property
    def as_of(self) -> date | None:
        """The last day of the newest period any flow has a row for."""
        ends = [
            row.last_day
            for figure, rows in self.rows.items()
            if figure not in BALANCE_SHEET_FIGURES
            for row in rows
        ]
        return max(ends, default=None)

    @property
    def balance_day(self) -> date | None:
        """The newest day any balance-sheet figure has a row for."""
        days = [
            row.last_day
            for figure, rows in self.rows.items()
            if figure in BALANCE_SHEET_FIGURES
            for row in rows
        ]
        return max(days, default=None)

    def on_day(self, figure: Figure, day: date) -> Amount | None:
        """Return a balance-sheet figure's amount on a day."""
        return _amount([row for row in self.rows.get(figure, ()) if row.last_day == day])

    def in_year(self, figure: Figure, year: Year) -> Amount | None:
        """Return a figure's amount for a closed fiscal year.

        A flow's is the sum of its rows that make the year up exactly: four
        quarters, or fewer and longer rows. A balance's is its amount on the
        year's last day. None where the rows leave a part of the year out: a
        quarter nobody states is not zero.
        """
        if year.last_day is None:
            return None
        if figure in BALANCE_SHEET_FIGURES:
            return self.on_day(figure, year.last_day)
        return self.between(figure, year.first_day, year.last_day)

    def trailing(self, figure: Figure) -> Amount | None:
        """Return a figure's amount for the trailing twelve months, or on the newest day.

        A flow's is the sum of its newest rows that make twelve months, back
        from the newest period any flow of the company has (``as_of``): four
        quarters, or one row of a year where the newest report is the yearly
        one and the figure is stated by year only. Where the rows do not
        make twelve months, it is the newest fiscal year plus this year to
        date less the same stretch of the year before, where the reports
        state those (``twelve_months``, ADR 0095). A balance's is its amount
        on the newest day of the balance sheet. None where the figure has no
        row for the newest period, or neither way gives twelve months.
        """
        if figure in BALANCE_SHEET_FIGURES:
            day = self.balance_day
            return None if day is None else self.on_day(figure, day)
        if figure in self.by_year_only:
            # The year and the quarters stand on different lines: General
            # Motors' year is without its lending, its quarters with it.
            return None
        by_quarters = self.four_quarters(figure)
        if by_quarters is not None:
            return by_quarters
        to_date = self.twelve_months.get(figure)
        return None if to_date is None else Amount(to_date.value, to_date.currency, (to_date,))

    def four_quarters(self, figure: Figure) -> Amount | None:
        """Return a flow's newest twelve months as the sum of its newest rows; None without them.

        The rows have to follow each other back from the newest period any
        flow of the company has, and make twelve months exactly: a row that
        holds two quarters, one of them older than the twelve months, makes
        none.
        """
        last_day = self.as_of
        if last_day is None:
            return None
        by_last_day = {row.last_day: row for row in self.rows.get(figure, ())}
        parts: list[Row] = []
        days = 0
        day = last_day
        while days < _SHORTEST_TWELVE_MONTHS:
            row = by_last_day.get(day)
            if row is None or row.first_day is None:
                return None
            parts.append(row)
            days += (row.last_day - row.first_day).days + 1
            day = row.first_day - _DAY
        return _amount(parts[::-1]) if days <= _LONGEST_TWELVE_MONTHS else None

    def newest(self, figure: Figure) -> Amount | None:
        """Return a figure's amount for the newest period a gate reads (ADR 0092).

        The trailing twelve months, or the amount on the newest day of the
        balance sheet. Where a flow's twelve months cannot be formed, its
        amount for the newest closed fiscal year: a company that prints a
        line once a year has no newer one, and the year is at most three
        quarters old. None where that has no amount either.
        """
        amount = self.trailing(figure)
        if amount is not None or figure in BALANCE_SHEET_FIGURES:
            return amount
        closed = self.closed
        return self.in_year(figure, closed[-1]) if closed else None

    def trailing_first_day(self) -> date | None:
        """The first day of the trailing twelve months, where revenue or any flow makes them.

        Used to tell the newest four quarters from older ones. Where no
        figure's rows make twelve months, a year before the newest period.
        """
        last_day = self.as_of
        if last_day is None:
            return None
        for figure in sorted(self.rows):
            amount = None if figure in BALANCE_SHEET_FIGURES else self.trailing(figure)
            if amount is not None and amount.rows[0].first_day is not None:
                return amount.rows[0].first_day
        return last_day - timedelta(days=364)

    def between(self, figure: Figure, first_day: date, last_day: date) -> Amount | None:
        """Add up a flow's rows that make a period up exactly, without a gap."""
        by_first_day = {
            row.first_day: row for row in self.rows.get(figure, ()) if row.first_day is not None
        }
        parts: list[Row] = []
        day = first_day
        while day <= last_day:
            row = by_first_day.get(day)
            if row is None or row.last_day > last_day:
                return None
            parts.append(row)
            day = row.last_day + _DAY
        return _amount(parts)


def _row_for(figure: Figure, last_day: date, rows: Sequence[AgentRow]) -> AgentRow | None:
    """Return the agent's row that says how a figure is read on a day: of two, the later one."""
    chosen: AgentRow | None = None
    for row in rows:
        # A row that says "right as loaded" changes no reading.
        if row.figure is figure and row.changes_reading and row.covers(last_day):
            chosen = row
    return chosen


def statement_of(figure: Figure) -> StatementKind:
    """Return the statement a figure stands on.

    The average share count stands at the foot of the income statement (ADR
    0168). It is no figure of the three statements' list, which holds
    amounts of money only (ADR 0052), so it is told here.
    """
    if figure is Figure.DILUTED_SHARES_AVERAGE:
        return StatementKind.INCOME
    return STATEMENT_OF[figure]


def _stated(report: Report, term: Term, first_day: date | None, last_day: date) -> Fact | None:
    """Return a report's amount for one tag of a reading and one period; None where it has none.

    For the company as a whole, or for the part of it the term names
    (ADR 0070).
    """
    if term.breakdown is None:
        return report.facts.get((tag_key(term.tag), first_day, last_day))
    return report.parts.get((tag_key(term.tag), breakdown_key(term.breakdown), first_day, last_day))


def _read(
    report: Report,
    readings: Sequence[Reading],
    first_day: date | None,
    last_day: date,
    lines: frozenset[str] | None = None,
    *,
    only_lines: bool = False,
) -> tuple[int, tuple[Fact, ...], FoundAs] | None:
    """Read a figure for one period of one report: the first way the report has the tags for.

    Args:
        report: The report.
        readings: The ways the figure is read, the first to try first.
        first_day: The first day of the period; None for a day.
        last_day: The last day of the period, or the day.
        lines: The lines the figure's own statement shows in this report,
            where the ways are the plain mapping's: a way is then read from
            those lines first (ADR 0071). None for a row of the agent, which
            is read as written.
        only_lines: Whether a way counts only where those lines are enough
            for it, and is never read from anywhere else: for a day beside
            the balance sheet (ADR 0097).

    Returns:
        The amount, the facts it rests on and how it was found; None where
        no way finds enough of its tags.
    """
    for reading in readings:
        found = [
            (term.weight, fact)
            for term in reading.terms
            if (fact := _stated(report, term, first_day, last_day)) is not None
        ]
        if lines is not None:
            # A note often states again, under another tag, money a line of
            # the statement already holds: commercial paper inside short-term
            # borrowings. So the statement's lines make the amount where they
            # are enough for the way, and the notes only where they are not.
            shown = [(weight, fact) for weight, fact in found if fact.tag in lines]
            if shown and len(shown) >= reading.at_least:
                found = shown
            elif only_lines:
                continue
        if found and len(found) >= reading.at_least:
            value = sum(weight * fact.value for weight, fact in found)
            found_as = FoundAs.STATED if len(reading.terms) == 1 else FoundAs.SUM_OF_PARTS
            return value, tuple(fact for _, fact in found), found_as
    return None


def _no_taxes() -> frozenset[str]:
    """No tax line is taken out: for a reading of one report without the company's pages."""
    return frozenset()


def _fullest(
    filings: CompanyFilings, rows: Sequence[AgentRow], figures: Sequence[Figure]
) -> dict[tuple[Figure, date | None, date], int]:
    """Return the most tags of a ``read_any`` row that one report states, for each period.

    A row of that kind adds whichever of its tags a report states (ADR
    0140). A later report states an earlier day again, in the column beside
    its own, and often with fewer lines: Amazon's yearly report for 2021
    gives the current part of its long-term debt on the last day of 2020,
    and not the commercial paper its report for 2020 states in a note. Read
    from the newest report that states any of the tags, such a day would be
    the one line alone, 1,155 million where the two make 1,880. So the row
    is read from the reports that state the most of its tags for the
    period, and of those from the newest.

    A period of a figure of the cash-flow statement is held against every
    longer one that ends on its last day too (ADR 0159). That statement
    states the year to date and no quarter, and a note may state one of a
    figure's lines for the quarter alone: Revolution Medicines' reports
    state the amortisation of its intangible assets for three months and
    its depreciation for nine. Read as stated, that quarter would be the
    one line, 0.3 million where the two make 3.0. So a period for which the
    reports state fewer of the row's tags than for the year to date that
    ends with it is not read as stated: it is worked out of the years to
    date. A figure of the income statement is stated by quarter, and is
    read as before.

    Empty where no row is of that kind, which is every load of the first
    trial.
    """
    fullest: dict[tuple[Figure, date | None, date], int] = {}
    if not any(row.kind is RowKind.READ_ANY for row in rows):
        return fullest
    for report in filings.reports:
        if report.view.currency is None:
            continue
        days = sorted({*report.view.balance_days, *report.days_beside})
        for figure in figures:
            periods: list[tuple[date | None, date]] = (
                [(None, day) for day in days]
                if figure in BALANCE_SHEET_FIGURES
                else sorted(report.flow_periods)
            )
            for first_day, last_day in periods:
                chosen = _row_for(figure, last_day, rows)
                if chosen is None or chosen.kind is not RowKind.READ_ANY:
                    continue
                count = sum(
                    _stated(report, term, first_day, last_day) is not None
                    for term in chosen.counted_terms
                )
                key = (figure, first_day, last_day)
                fullest[key] = max(fullest.get(key, 0), count)
    # The most tags stated for each period of a figure, by the period's last
    # day: a shorter period is held against the longer ones that end with it.
    ending: dict[tuple[Figure, date], list[tuple[date, int]]] = {}
    for (figure, first_day, last_day), count in fullest.items():
        if first_day is not None and statement_of(figure) is StatementKind.CASH_FLOW:
            ending.setdefault((figure, last_day), []).append((first_day, count))
    for figure, first_day, last_day in fullest:
        if first_day is not None and (figure, last_day) in ending:
            fullest[(figure, first_day, last_day)] = max(
                count for start, count in ending[(figure, last_day)] if start <= first_day
            )
    return fullest


def _read_figure(
    report: Report,
    figure: Figure,
    first_day: date | None,
    last_day: date,
    mapping: PlainMapping,
    rows: Sequence[AgentRow],
    taxes: Callable[[], frozenset[str]] = _no_taxes,
    fullest: Mapping[tuple[Figure, date | None, date], int] | None = None,
) -> tuple[int, tuple[Fact, ...], FoundAs] | None:
    """Read a figure for one period of one report, by the agent's row for it or by the mapping.

    A row of the agent for the figure and the day stands in the mapping's
    place, and is read as written: the agent named the tags it means. A row
    that says "not printed" leaves no way. The mapping's ways are read from
    the lines of the figure's own statement first (ADR 0071). A report in
    which that statement was not told apart shows no line of it, so every
    way is read from anywhere there.

    Working capital added is read first from the lines the report's own sum
    of operating cash flow adds, a company's own tags included, and from
    the mapping's rows only where that gives nothing (ADR 0086).

    On a day beside the balance sheet, which the report gives a balance for
    in its statement of equity or of cash flows only, the mapping reads the
    lines the report's balance sheet shows and nothing else: a note's amount
    for such a day is too often a part of the line (ADR 0097).

    A ``read_any`` row gives nothing in a report that states fewer of its
    tags for the period than another report does (``fullest``, ADR 0140).
    """
    chosen = _row_for(figure, last_day, rows)
    if chosen is None:
        lines = report.view.lines.get(statement_of(figure), frozenset())
        if figure is Figure.WORKING_CAPITAL_ADDED:
            labels = statement_labels(report, statement_of(figure))
            own = own_sum_reading(report.view.signed, lines, labels)
            found = None if own is None else _read(report, (own,), first_day, last_day)
            if found is None:
                found = _read(report, mapping.get(figure, ()), first_day, last_day, lines)
            found = _without_taxes_inside(report, found, first_day, last_day, taxes)
            return _with_sold_receivables_collected(report, figure, found, first_day, last_day)
        beside = first_day is None and last_day in report.days_beside
        found = _read(
            report, mapping.get(figure, ()), first_day, last_day, lines, only_lines=beside
        )
        return _with_sold_receivables_collected(report, figure, found, first_day, last_day)
    if chosen.kind is RowKind.NOT_PRINTED:
        return None
    found = _read(report, (chosen.reading,), first_day, last_day)
    if (
        chosen.kind is RowKind.READ_ANY
        and found is not None
        and fullest is not None
        and len(found[1]) < fullest.get((figure, first_day, last_day), 0)
    ):
        # Another report states more of the row's tags for the period: this
        # one would give a part of the figure.
        return None
    if figure is Figure.WORKING_CAPITAL_ADDED:
        found = _without_taxes_inside(report, found, first_day, last_day, taxes)
    return _with_sold_receivables_collected(report, figure, found, first_day, last_day)


def sold_receivables_lines(report: Report) -> dict[str, int]:
    """The lines of a report's cash-flow statement for receivables the company sold (ADR 0137).

    Returns:
        For each line whose printed name says cash collected on sold
        receivables, or cash paid into them, the weight it adds to
        operating cash with. A line of the changes in operating assets and
        liabilities is none: it is in operating cash already.
    """
    labels = statement_labels(report, STATEMENT_OF[Figure.OPERATING_CASH_FLOW])
    return {
        # A tag for payments states cash paid as a positive amount, whatever
        # the line is called: AT&T files its "Cash collections of deferred
        # purchase price" of 976 million under one for payments net of
        # proceeds, as -976.
        tag: -1 if tag.rpartition(":")[2].startswith("Payments") else weight
        for tag, label in labels.items()
        if not is_change_line(tag) and (weight := sold_receivables_weight(label))
    }


def _with_sold_receivables_collected(
    report: Report,
    figure: Figure,
    found: tuple[int, tuple[Fact, ...], FoundAs] | None,
    first_day: date | None,
    last_day: date,
) -> tuple[int, tuple[Fact, ...], FoundAs] | None:
    """Count what a company collected on receivables it sold as operating cash (ADR 0137).

    A company that sells its receivables is paid a part at once and the rest
    as its customers pay. Since 2018 a cash-flow statement shows that rest
    under investing, so operating cash flow lacks it and the changes in
    receivables read as cash tied up: T-Mobile's operating cash flow of 2018
    is 3,899 million as printed and 9,305 with the 5,406 it collected. The
    author's rule counts the collections as operating cash, less what the
    company paid into the receivables it sold: operating cash flow has them
    added, and working capital added has them taken off.

    The amounts are the report's own, for the same period, on the lines its
    cash-flow statement names so (``sold_receivables_lines``). A report
    that prints no such line is left as it is.
    """
    signs = {Figure.OPERATING_CASH_FLOW: 1, Figure.WORKING_CAPITAL_ADDED: -1}
    if found is None or first_day is None or figure not in signs:
        return found
    collected = [
        (weight, fact)
        for tag, weight in sold_receivables_lines(report).items()
        if (fact := report.facts.get((tag_key(tag), first_day, last_day))) is not None
        and fact.value
    ]
    if not collected:
        return found
    amount, facts, _ = found
    net = sum(weight * fact.value for weight, fact in collected)
    return (
        amount + signs[figure] * net,
        (*facts, *(fact for _, fact in collected)),
        FoundAs.SUM_OF_PARTS,
    )


def _taxes_named_alone(filings: CompanyFilings) -> frozenset[str]:
    """The standard income-tax tags whose line a company's page names income taxes alone.

    The newest yearly report whose page carries the tag says what the
    company calls the line, for every year: a company keeps the words of a
    note from year to year, and the reports from before the tags were in
    the page say nothing. A tag no page carries is not among them, so its
    amount stays where it is.
    """
    yearly = [each for each in filings.reports if each.printed.report.form in YEARLY_FORMS]
    named: set[str] = set()
    for tag in TAXES_INSIDE_ONE_LINE:
        for report in reversed(yearly):
            name = printed_name(report, tag)
            if name is not None:
                if names_income_taxes(name):
                    named.add(tag)
                break
    return frozenset(named)


def _without_taxes_inside(
    report: Report,
    found: tuple[int, tuple[Fact, ...], FoundAs] | None,
    first_day: date | None,
    last_day: date,
    taxes: Callable[[], frozenset[str]],
) -> tuple[int, tuple[Fact, ...], FoundAs] | None:
    """Take the income taxes out of working capital that was read as one line (ADR 0126).

    Income taxes are never working capital added (ADR 0123, the author's
    rule). A statement that prints one line for all its changes in
    operating assets and liabilities holds them inside that line, and its
    note gives the parts: Coca-Cola's line of 2016 was 225 million tied up,
    and 975 without the accrued income taxes of 750 in it. The note's tax
    line carries a standard tag, so it is taken out by the amount the
    report itself states for the same period.

    Only where the figure rests on that one line alone, and only a tax line
    the cash-flow statement does not print, or one the report's own sums
    make a part of the line: any other the statement prints stands beside
    the line and is no part of it. The note's name for the line has to be
    income taxes and nothing else: Chevron's "income and other taxes
    payable" under the same tag holds its excise taxes too, and stays. A
    report whose statement was not told apart shows no lines to tell that
    by, and is left as it is.

    ``taxes`` gives the tags whose line the company names so. It is asked
    only where a figure rests on one line and a tax amount stands beside
    it, since the answer takes reading the company's pages.
    """
    lines = report.view.lines.get(STATEMENT_OF[Figure.WORKING_CAPITAL_ADDED], frozenset())
    if found is None or not lines:
        return found
    amount, facts, _ = found
    # Lending a row takes out of the line stands beside it (ADR 0128).
    whole = [fact for fact in facts if not is_lending(fact.tag)]
    if len(whole) != 1 or not is_one_line(whole[0].tag):
        return found
    # A tax line is inside the one line where a note states it, or where
    # the report's own sums make it a part of the line: Darden prints the
    # parts of its "Change in current assets and liabilities" under the
    # statement, as lines of it.
    parts = parts_under(report.view.signed, whole[0].tag)
    inside = [
        (weight, fact)
        for tag, weight in TAXES_INSIDE_ONE_LINE.items()
        if (tag not in lines or tag in parts)
        and (fact := report.facts.get((tag_key(tag), first_day, last_day))) is not None
        and fact.value
    ]
    inside = [(weight, fact) for weight, fact in inside if fact.tag in taxes()] if inside else []
    if not inside:
        return found
    return (
        amount + sum(weight * fact.value for weight, fact in inside),
        (*facts, *(fact for _, fact in inside)),
        FoundAs.SUM_OF_PARTS,
    )


def tagged_amount(
    report: Report,
    figure: Figure,
    first_day: date | None,
    last_day: date,
    mapping: PlainMapping,
    rows: Sequence[AgentRow],
) -> int | None:
    """Return what a report's tags give a figure for one period; None where they give nothing.

    Read as the load reads it, with the agent's rows. A number from a page
    is taken only where this is None (ADR 0070).
    """
    found = _read_figure(report, figure, first_day, last_day, mapping, rows)
    return None if found is None else found[0]


def load(
    filings: CompanyFilings,
    mapping: PlainMapping,
    rows: Sequence[AgentRow] = (),
    amounts: Sequence[PageAmount] = (),
) -> Loaded:
    """Make one company's figures from its reports.

    Args:
        filings: The company and its reports, the oldest first.
        mapping: The plain mapping.
        rows: The agent's rows for this company, in the order of their file.
        amounts: The amounts the agent read from the pages of this company's
            reports. Each stands for one report, figure and period, and
            counts only where the report's tags give that figure no amount.

    Returns:
        The fiscal years, each figure's rows, where each amount comes from,
        and the negative amounts no row holds.
    """
    figures = sorted({*mapping, *(row.figure for row in rows), *(each.figure for each in amounts)})
    from_pages = {each.place: each for each in amounts}
    # What the company calls its income-tax lines, read from its pages once
    # and only when a figure asks (ADR 0126).
    taxes = cache(partial(_taxes_named_alone, filings))
    fullest = _fullest(filings, rows, figures)
    sources: list[Source] = []
    stated: dict[Figure, list[Stated]] = {}
    # The balances a report gives beside its balance sheet (ADR 0097).
    beside: dict[Figure, list[Stated]] = {}
    # The negative amounts reports state, each with its report's place.
    stated_negative: list[tuple[int, Negative]] = []

    own_years = _own_years(filings)
    years, _ = fiscal_years(
        [
            YearlyPeriods(rank, own_years[rank], report.flow_periods)
            for rank, report in enumerate(filings.reports)
            if report.printed.report.yearly
        ],
        [
            end
            for report in filings.reports
            if not report.printed.report.yearly
            for _, end in report.flow_periods
        ],
    )
    whole_years = {(year.first_day, year.last_day) for year in years if year.last_day is not None}
    # The currency of the company's newest tagged report: what a balance
    # quoted from a report without tags is in (ADR 0120).
    currencies = [each.view.currency for each in filings.reports if each.view.currency is not None]

    for rank, report in enumerate(filings.reports):
        view = report.view
        filing = report.printed.report.filing
        if view.currency is None:
            # A yearly report without tagged statements states nothing but
            # what the agent quoted from its pages: a balance on the last
            # day of a fiscal year. It stands like a balance beside a
            # balance sheet, only on a day no tagged report gives the figure
            # for (ADR 0120).
            for place, from_page in from_pages.items():
                on_a_day = from_page.figure in BALANCE_SHEET_FIGURES and from_page.first_day is None
                if not (report.pages_only and currencies and place[0] == filing and on_a_day):
                    continue
                resting_on = [Source(rank, printed=number) for number in from_page.numbers]
                ids = tuple(range(len(sources), len(sources) + len(resting_on)))
                sources.extend(resting_on)
                found_as = FoundAs.STATED if len(from_page.numbers) == 1 else FoundAs.SUM_OF_PARTS
                beside.setdefault(from_page.figure, []).append(
                    Stated(
                        rank,
                        None,
                        from_page.last_day,
                        from_page.value,
                        currencies[-1],
                        FACTORS[from_page.scale],
                        found_as,
                        ids,
                    )
                )
            continue
        # A quarter's column tagged as a fiscal year is not read (ADR 0096).
        repeated = quarters_tagged_as_years(report, whole_years)
        flows = sorted(period for period in report.flow_periods if period not in repeated)
        days = sorted({*view.balance_days, *report.days_beside})
        for figure in figures:
            periods: list[tuple[date | None, date]] = (
                [(None, day) for day in days] if figure in BALANCE_SHEET_FIGURES else [*flows]
            )
            for first_day, last_day in periods:
                found = _read_figure(
                    report, figure, first_day, last_day, mapping, rows, taxes, fullest
                )
                quoted = from_pages.get((filing, figure, first_day, last_day))
                if found is not None:
                    value, facts, found_as = found
                    rounding = max(fact.rounded_to or 1 for fact in facts)
                    resting_on = [Source(rank, fact) for fact in facts]
                elif quoted is not None:
                    # No tag gives the figure here: what the page prints
                    # stands for what the report states (ADR 0070).
                    value = quoted.value
                    found_as = FoundAs.STATED if len(quoted.numbers) == 1 else FoundAs.SUM_OF_PARTS
                    rounding = FACTORS[quoted.scale]
                    resting_on = [Source(rank, printed=number) for number in quoted.numbers]
                else:
                    continue
                ids = tuple(range(len(sources), len(sources) + len(resting_on)))
                sources.extend(resting_on)
                on_the_sheet = first_day is not None or last_day in view.balance_days
                # A report read in shares states numbers of shares (ADR 0168).
                unit = report.unit or view.currency
                (stated if on_the_sheet else beside).setdefault(figure, []).append(
                    Stated(rank, first_day, last_day, value, unit, rounding, found_as, ids)
                )
                if first_day is not None and figure in NEVER_NEGATIVE and value < 0:
                    stated_negative.append(
                        (rank, Negative(figure, first_day, last_day, value, True))
                    )

    # A negative amount is a problem where it is what the newest report gives
    # the period: the rows are made from the newest report's amount, so one a
    # later report states again as a positive amount is read by nothing
    # (ADR 0098).
    newest_rank: dict[tuple[Figure, date | None, date], int] = {}
    for figure, statements in stated.items():
        for each in statements:
            key = (figure, each.first_day, each.last_day)
            newest_rank[key] = max(newest_rank.get(key, each.rank), each.rank)
    negatives: list[Negative] = [
        each
        for rank, each in stated_negative
        if newest_rank[(each.figure, each.first_day, each.last_day)] == rank
    ]

    made: dict[Figure, list[Row]] = {}
    for figure, statements in sorted(stated.items()):
        if figure in SHARE_COUNTS:
            # Kept as the reports state it (``Loaded.counts``): a quarter of
            # an average is not one year to date less another.
            continue
        if figure in BALANCE_SHEET_FIGURES:
            made[figure] = list(balance_rows(statements)[0])
            continue
        made[figure] = []
        for year in years:
            year_rows, _, joined = flow_rows(
                statements, year.first_day, year.last_day, never_negative=figure in NEVER_NEGATIVE
            )
            made[figure].extend(year_rows)
            negatives.extend(
                Negative(figure, each.first_day, each.last_day, each.value, False)
                for each in joined
            )

    for figure, found_rows in _worked_out(made, rows).items():
        made.setdefault(figure, []).extend(found_rows)

    # A balance beside a balance sheet stands only on a day the figure has
    # no amount for, stated or worked out: what a balance sheet prints is
    # never replaced by the opening balance of a later statement of equity,
    # which a change of accounting rules may have adjusted (ADR 0097). The
    # second pass then runs once more, for what the new days allow: the
    # group's equity from the parent's on such a day.
    filled = False
    for figure, statements in sorted(beside.items()):
        there = {row.last_day for row in made.get(figure, ())}
        absent = [each for each in statements if each.last_day not in there]
        if absent:
            made.setdefault(figure, []).extend(balance_rows(absent)[0])
            filled = True
    if filled:
        for figure, found_rows in _worked_out(made, rows).items():
            made.setdefault(figure, []).extend(found_rows)

    loaded = Loaded(
        years=years,
        rows={
            figure: tuple(sorted(figure_rows, key=lambda row: row.last_day))
            for figure, figure_rows in sorted(made.items())
        },
        sources=tuple(sources),
        negatives=_told_once(negatives),
        counts={
            figure: tuple(statements)
            for figure, statements in sorted(stated.items())
            if figure in SHARE_COUNTS
        },
    )
    closed = loaded.closed
    newest_year = closed[-1].last_day if closed else None
    by_year_only = frozenset(
        row.figure
        for row in rows
        if newest_year is not None
        and row.covers(newest_year)
        and any(row.takes_out(term) for term in row.terms)
    )
    loaded = replace(loaded, by_year_only=by_year_only)
    return replace(loaded, twelve_months=_by_years_to_date(loaded, stated, rows))


# How many days a fiscal year has, counting both ends: 52 or 53 weeks, or a
# calendar year.
_DAYS_OF_A_YEAR: range = range(350, 381)


def _own_years(filings: CompanyFilings) -> dict[int, tuple[date, date] | None]:
    """Each yearly report's own year, by the report's place among the company's reports.

    A company's first yearly report may cover less than a year: a
    blank-check shell's months from its founding to the year's end. Where a
    newer yearly report prints a period of a year's length that ends on the
    same day, that period is the year (ADR 0130): Rocket Lab's report for
    2021 prints the whole of 2020, the operating company's, where the
    shell's report for 2020 begins on 28 July. Only the first report is so
    treated; a later short year is a change of the fiscal year's end.
    """
    yearly = [
        (rank, report)
        for rank, report in enumerate(filings.reports)
        if report.printed.report.yearly
    ]
    own = {rank: report.own_year for rank, report in yearly}
    first = next(((rank, year) for rank, year in own.items() if year is not None), None)
    if first is None:
        return own
    rank, stub = first
    if (stub[1] - stub[0]).days + 1 >= _DAYS_OF_A_YEAR.start:
        return own
    for newer, report in yearly:
        if newer <= rank:
            continue
        whole = next(
            (
                period
                for period in sorted(report.flow_periods)
                if period[1] == stub[1] and (period[1] - period[0]).days + 1 in _DAYS_OF_A_YEAR
            ),
            None,
        )
        if whole is not None:
            # The shell's amended report states the same months again.
            return {each: whole if year == stub else year for each, year in own.items()}
    return own


def stated_by_a_report(rank: int, fact: Fact, currency: str) -> Stated:
    """Return what one report states for a tag over a period, as the rows are made from it.

    Args:
        rank: The report's place among the company's, the oldest first. It
            is also what the rows made from it name as their source.
        fact: The amount the report tags.
        currency: The report's currency.
    """
    rounding = fact.rounded_to or 1
    return Stated(
        rank, fact.start, fact.end, fact.value, currency, rounding, FoundAs.STATED, (rank,)
    )


def quarters_tagged_as_years(
    report: Report, whole_years: Collection[tuple[date, date]]
) -> frozenset[tuple[date, date]]:
    """Return the fiscal years a quarterly report gives a quarter's amounts for (ADR 0096).

    A quarterly report prints a quarter and the year to date, beside the
    same periods of the year before. Comfort Systems' report of the first
    quarter of 2026 tags its column of the first quarter of 2025 twice: for
    the quarter, and for the whole year 2025. The newer report wins, so
    revenue of the year 2025 was 1,831 million, the quarter's, where the
    yearly report prints 9,102.

    Such a column is told by what it holds: the amounts it gives the year
    are the amounts the same report gives a shorter period that begins with
    the year, line for line. A year's revenue is not its first quarter's.
    The lines counted are those both periods have: Comfort's column holds
    ten lines of its first quarter and two amounts that are the year's, in
    a note. A quarterly report that states a year again with amounts of its
    own, as Axon's of the third quarter of 2024 revises 2021 to 2023, is
    read as before: the newer report wins.

    Args:
        report: The report.
        whole_years: The company's closed fiscal years.

    Returns:
        The closed fiscal years whose amounts in this report are a shorter
        period's; none for a yearly report.
    """
    if report.printed.report.yearly:
        return frozenset()
    by_period: dict[tuple[date, date], dict[str, int]] = {}
    for (tag, first_day, last_day), fact in report.facts.items():
        if first_day is not None:
            by_period.setdefault((first_day, last_day), {})[tag] = fact.value
    repeated: set[tuple[date, date]] = set()
    for year in report.view.flow_periods & frozenset(whole_years):
        of_year = by_period.get(year, {})
        for (first_day, last_day), shorter in by_period.items():
            if first_day != year[0] or last_day >= year[1]:
                continue
            both = [tag for tag in of_year if tag in shorter]
            same = sum(1 for tag in both if of_year[tag] == shorter[tag])
            if same >= _FEWEST_REPEATED and same * 10 >= len(both) * 9:
                repeated.add(year)
    return frozenset(repeated)


def _worked_out(
    made: Mapping[Figure, Sequence[Row]], rows: Sequence[AgentRow]
) -> dict[Figure, list[Row]]:
    """Run the second pass over some rows, and return what it works out (step 3).

    Twice: over the rows as they are, and then, for what that left absent,
    with interest income as none where the agent has answered that the
    company prints none (ADR 0093). An EBIT the first run made from the net
    interest line holds the company's interest income, and stays.

    "Not printed" means the figure has no amount: also not one worked out
    from other figures, for the periods the row holds for.
    """
    worked: dict[Figure, list[Row]] = {}

    def keep(found: Mapping[Figure, Sequence[Row]]) -> None:
        for figure, figure_rows in found.items():
            worked.setdefault(figure, []).extend(
                row
                for row in figure_rows
                if (chosen := _row_for(figure, row.last_day, rows)) is None
                or chosen.kind is not RowKind.NOT_PRINTED
            )

    keep(work_out(made))
    with_those = {
        figure: [*made.get(figure, ()), *worked.get(figure, ())] for figure in {*made, *worked}
    }
    without_income = _with_no_interest_income(with_those, rows)
    if without_income is not with_those:
        keep(work_out(without_income))
    return worked


def _by_years_to_date(
    loaded: Loaded, stated: Mapping[Figure, Sequence[Stated]], rows: Sequence[AgentRow]
) -> dict[Figure, Row]:
    """Form the newest twelve months of the flows whose four quarters cannot be formed (ADR 0095).

    The twelve months to the newest quarter are the newest fiscal year, plus
    this year to date, less the same stretch of the year before. The four
    quarters give the same sum where they can be formed, and need more: the
    quarter that is the fiscal year less its first nine months, by itself.
    That quarter cannot be cut out where a newer report states an earlier
    quarter again with another amount (ResMed, AutoZone), and has no row
    where it would be negative (West Pharmaceutical's interest of 2025 is
    0.5 million for the year and 0.7 for nine months). The sum of the three
    stretches needs neither.

    The fiscal year and this year to date are read from the figure's rows.
    The stretch of the year before is read as the newest report that states
    it gives it, which is nearly always the newest quarterly report, in the
    column beside this year's: both years to date are then on one basis.

    A figure no tag states is worked out for the twelve months from the
    figures of the twelve months, as the second pass works it out for any
    period: gross profit from revenue and a cost of revenue formed this way.

    Returns:
        For each such flow, one row of the twelve months, which rests on
        the facts of the three stretches. Nothing for a figure whose four
        quarters can be formed, and nothing where the newest report is the
        yearly one: the year is then the twelve months.
    """
    closed = loaded.closed
    last_day = loaded.as_of
    if not closed or last_day is None:
        return {}
    year = closed[-1]
    assert year.last_day is not None
    if last_day <= year.last_day:
        return {}
    running_from = year.last_day + _DAY
    length = (last_day - running_from).days

    found: dict[Figure, Row] = {}
    for figure, statements in stated.items():
        if figure in BALANCE_SHEET_FIGURES or figure in SHARE_COUNTS:
            continue
        if loaded.four_quarters(figure) is not None:
            continue
        whole_year = loaded.in_year(figure, year)
        to_date = loaded.between(figure, running_from, last_day)
        same_stretch = [
            each
            for each in statements
            if each.first_day == year.first_day
            and each.value is not None
            and abs((each.last_day - each.first_day).days - length) <= _SAME_STRETCH_DAYS
        ]
        if whole_year is None or to_date is None or not same_stretch:
            continue
        before = max(same_stretch, key=lambda each: each.rank)
        assert before.value is not None
        value = whole_year.value + to_date.value - before.value
        first_day = before.last_day + _DAY
        days = (last_day - first_day).days + 1
        if (
            len({whole_year.currency, to_date.currency, before.currency}) != 1
            or not _SHORTEST_TWELVE_MONTHS <= days <= _LONGEST_TWELVE_MONTHS
            # An amount that cannot be negative is not made from one that is.
            or (figure in NEVER_NEGATIVE and min(value, before.value) < 0)
        ):
            continue
        facts = tuple(
            dict.fromkeys(
                [
                    *(fact for row in (*whole_year.rows, *to_date.rows) for fact in row.facts),
                    *before.facts,
                ]
            )
        )
        found[figure] = Row(
            first_day, last_day, value, whole_year.currency, FoundAs.SUBTRACTED, facts
        )

    # The second pass over the twelve months, each figure as one row of them.
    # The four quarters of one figure and the three stretches of another can
    # start a few days apart, where a company's quarters end on a Saturday;
    # they are the same twelve months, and are given one first day here so
    # that the pass reads them as one period.
    starts_on = loaded.trailing_first_day()
    assert starts_on is not None
    whole: dict[Figure, list[Row]] = {}
    for figure in loaded.rows:
        amount = (
            None
            if figure in BALANCE_SHEET_FIGURES
            else loaded.four_quarters(figure) or _as_amount(found.get(figure))
        )
        if amount is not None:
            facts = tuple(dict.fromkeys(fact for row in amount.rows for fact in row.facts))
            how = FoundAs.WORKED_OUT if amount.worked_out else FoundAs.SUBTRACTED
            whole[figure] = [Row(starts_on, last_day, amount.value, amount.currency, how, facts)]
    for figure, worked in _worked_out(whole, rows).items():
        if figure not in whole and worked:
            found[figure] = worked[0]
    return found


def _as_amount(row: Row | None) -> Amount | None:
    """A row as an amount of one row; None for none."""
    return None if row is None else Amount(row.value, row.currency, (row,))


def _with_no_interest_income(
    made: Mapping[Figure, Sequence[Row]], rows: Sequence[AgentRow]
) -> Mapping[Figure, Sequence[Row]]:
    """Return what the second pass reads: the rows, with interest income as none where so answered.

    EBIT is pretax income plus interest expense less interest income, and
    the pass makes it only where all three are there: a line a report leaves
    out is not none. But where the agent has looked and answered that the
    company prints no interest income, there is nothing to take off, and
    without this the company has no operating profit at all (ADR 0093).

    So for each period interest expense has a row for, and the answer "not
    printed" holds for, interest income is given a row of nothing here. The
    row is for the pass alone: it is not stored, and the figure stays
    absent in every file. It carries no fact, so EBIT is traced to the two
    lines it was made of.

    The pass is run on this after it has run on the rows as they are, and
    never works out a figure that is there. So a period whose EBIT was made
    from the net interest line keeps it: that line is the company's own
    difference of the two, and none is assumed where one is printed.

    Returns:
        The rows with those of nothing added; the mapping it was given,
        itself, where the answer holds for no period.
    """
    income = made.get(Figure.INTEREST_INCOME, ())
    none = [
        Row(row.first_day, row.last_day, 0, row.currency, FoundAs.WORKED_OUT, ())
        for row in made.get(Figure.INTEREST_EXPENSE, ())
        if row.first_day is not None
        and says(rows, Figure.INTEREST_INCOME, row.last_day, RowKind.NOT_PRINTED)
        # A period interest income has an amount in is read as stated: a
        # page amount can stand where the answer says the tags give nothing.
        and not any(
            each.first_day is not None
            and each.first_day <= row.last_day
            and row.first_day <= each.last_day
            for each in income
        )
    ]
    if not none:
        return made
    return {**made, Figure.INTEREST_INCOME: [*income, *none]}


def _told_once(negatives: Sequence[Negative]) -> tuple[Negative, ...]:
    """Keep each negative amount once, and not the quarters inside a period stated negative.

    A company that types a figure with a minus states every year to date
    negative, and the quarters between them would be negative too. Those
    quarters say nothing new: the cause is the sign the reports state.
    """
    stated = [each for each in negatives if each.stated]
    return tuple(
        dict.fromkeys(
            each
            for each in negatives
            if each.stated
            or not any(
                other.figure is each.figure
                and other.first_day <= each.first_day
                and each.last_day <= other.last_day
                for other in stated
            )
        )
    )
