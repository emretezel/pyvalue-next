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

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from pyvalue.db import FoundAs
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import PlainMapping, Reading, Term, breakdown_key, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind, says
from pyvalue.poc.page_amounts import FACTORS, PageAmount, PrintedNumber
from pyvalue.poc.working_capital import own_sum_reading
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, NEVER_NEGATIVE, Figure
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
    """

    years: tuple[Year, ...]
    rows: Mapping[Figure, tuple[Row, ...]]
    sources: tuple[Source, ...]
    negatives: tuple[Negative, ...]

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
        return self._between(figure, year.first_day, year.last_day)

    def trailing(self, figure: Figure) -> Amount | None:
        """Return a figure's amount for the trailing twelve months, or on the newest day.

        A flow's is the sum of its newest rows that make twelve months, back
        from the newest period any flow of the company has (``as_of``): four
        quarters, or one row of a year where the newest report is the yearly
        one and the figure is stated by year only. A balance's is its amount
        on the newest day of the balance sheet. None where the figure has no
        row for the newest period, or its rows do not make twelve months.
        """
        if figure in BALANCE_SHEET_FIGURES:
            day = self.balance_day
            return None if day is None else self.on_day(figure, day)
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

    def _between(self, figure: Figure, first_day: date, last_day: date) -> Amount | None:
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
        if found and len(found) >= reading.at_least:
            value = sum(weight * fact.value for weight, fact in found)
            found_as = FoundAs.STATED if len(reading.terms) == 1 else FoundAs.SUM_OF_PARTS
            return value, tuple(fact for _, fact in found), found_as
    return None


def _read_figure(
    report: Report,
    figure: Figure,
    first_day: date | None,
    last_day: date,
    mapping: PlainMapping,
    rows: Sequence[AgentRow],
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
    """
    chosen = _row_for(figure, last_day, rows)
    if chosen is None:
        lines = report.view.lines.get(STATEMENT_OF[figure], frozenset())
        if figure is Figure.WORKING_CAPITAL_ADDED:
            own = own_sum_reading(report.view.signed, lines)
            found = None if own is None else _read(report, (own,), first_day, last_day)
            if found is not None:
                return found
        return _read(report, mapping.get(figure, ()), first_day, last_day, lines)
    if chosen.kind is RowKind.NOT_PRINTED:
        return None
    return _read(report, (chosen.reading,), first_day, last_day)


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
    sources: list[Source] = []
    stated: dict[Figure, list[Stated]] = {}
    negatives: list[Negative] = []

    for rank, report in enumerate(filings.reports):
        view = report.view
        if view.currency is None:
            continue
        filing = report.printed.report.filing
        flows = sorted(view.flow_periods)
        days = sorted(view.balance_days)
        for figure in figures:
            periods: list[tuple[date | None, date]] = (
                [(None, day) for day in days] if figure in BALANCE_SHEET_FIGURES else [*flows]
            )
            for first_day, last_day in periods:
                found = _read_figure(report, figure, first_day, last_day, mapping, rows)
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
                stated.setdefault(figure, []).append(
                    Stated(rank, first_day, last_day, value, view.currency, rounding, found_as, ids)
                )
                if first_day is not None and figure in NEVER_NEGATIVE and value < 0:
                    negatives.append(Negative(figure, first_day, last_day, value, True))

    years, _ = fiscal_years(
        [
            YearlyPeriods(rank, report.view.own_year, report.view.flow_periods)
            for rank, report in enumerate(filings.reports)
            if report.printed.report.yearly
        ],
        [
            end
            for report in filings.reports
            if not report.printed.report.yearly
            for _, end in report.view.flow_periods
        ],
    )

    made: dict[Figure, list[Row]] = {}
    for figure, statements in sorted(stated.items()):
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

    def keep(worked: Mapping[Figure, Sequence[Row]]) -> None:
        # "Not printed" means the figure has no amount: also not one worked
        # out from other figures, for the periods the row holds for.
        for figure, found in worked.items():
            made.setdefault(figure, []).extend(
                row
                for row in found
                if (chosen := _row_for(figure, row.last_day, rows)) is None
                or chosen.kind is not RowKind.NOT_PRINTED
            )

    keep(work_out(made))
    # Only then, over what the pass left absent: interest income answered
    # "not printed" is none (ADR 0093). An EBIT the pass made from the net
    # interest line holds the company's interest income, and stays.
    without_income = _with_no_interest_income(made, rows)
    if without_income is not made:
        keep(work_out(without_income))

    return Loaded(
        years=years,
        rows={
            figure: tuple(sorted(figure_rows, key=lambda row: row.last_day))
            for figure, figure_rows in sorted(made.items())
        },
        sources=tuple(sources),
        negatives=_told_once(negatives),
    )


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
