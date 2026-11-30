"""A payload's interim rows: from what a provider reports to what is stored (ADR 0034).

The provider's interim list holds quarters, half-years and year-to-date rows
alike and never says which. What it is can be known only from the fiscal
year a row belongs to. So the interim rows are read after the fiscal years
(``yearly``), and against them:

1. **Which years.** Every proven fiscal year of the window whose currency is
   settled, for a statement whose yearly row of that year is stored, and the
   running year after the latest fiscal year.
2. **The dates.** A finished year's interim dates must be four quarters or
   two halves ending on the year end (``interim_grid``). A year without any
   is a statement reported yearly only; any other shape is left out. A row
   that holds no figure, or none but the provider's placeholder capital
   expenditure, is not counted: it has nothing to read.
3. **The currency.** A row without a label takes its fiscal year's; a row
   labelled otherwise leaves the year's rows of the statement out.
4. **The length.** For an income or cash-flow statement, each figure is
   tested against the year: its values add up to it, build up to it, or make
   it in two halves (``interim_build``). The build most figures fit is the
   statement's, and gives every row its length. A figure that fits no build
   is offered to the rules of ADR 0035 (``rules.read_by_rule``), which read
   the provider's known patterns: a half-year written into the second row,
   a first quarter that copies it, empty quarters in which nothing was paid.
   A figure no rule reads is still stored by the statement's build, with a
   warning: a mismatch does not say whether the quarters or the year are
   wrong, and corrections come later (ADR 0033).
5. **The running year.** Its dates must go on with the latest year's cadence,
   and each figure is read the way it was built in the latest year.
6. **The corrections** of the file (ADR 0036). A value is corrected once its
   length is known: a row of the file names the value stored on a date with
   a length. A figure's year whose corrected values add up to the year loses
   its warning. A row of the file can also leave an interim row out.
7. **The checks.** Every value that is stored goes through the same checks
   as a yearly row (``rows``), and none empties a value a rule or a
   correction set. A row left with no figure is not stored.

A balance sheet needs no length: its interim dates are stored on the same
date rule, and a year end keeps its yearly balance sheet. The module reads
no file, no database and no clock.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from types import MappingProxyType

from pyvalue.fundamentals.checks import Check, Finding
from pyvalue.fundamentals.corrected import (
    NO_CORRECTIONS,
    NOTHING_TO_KEEP,
    Corrections,
    corrected,
    not_applied,
    out_of_date,
)
from pyvalue.fundamentals.corrections import Correction
from pyvalue.fundamentals.fiscal_years import FiscalYear
from pyvalue.fundamentals.interim_build import (
    Build,
    Reading,
    build_reading,
    fitting_builds,
    statement_build,
    stored_months,
)
from pyvalue.fundamentals.interim_grid import Cadence, Grid, running_grid, within, year_grid
from pyvalue.fundamentals.rows import (
    BalanceSheetRow,
    FlowRow,
    Period,
    Place,
    StatementRow,
    clean_figures,
    figure_warnings,
    holds_nothing,
    rounded,
    row_order,
    sub_unit_warning,
    whole,
)
from pyvalue.fundamentals.rules import read_by_rule
from pyvalue.fundamentals.yearly import YearlyStatements
from pyvalue.providers.eodhd import currency_of
from pyvalue.providers.statements import (
    FIGURES,
    Figure,
    Other,
    ReportedRow,
    ReportedStatements,
    Statement,
)

# The key of one row to store: its statement, date and length (``None`` for
# a balance sheet).
type _Key = tuple[Statement, date, int | None]


@dataclass(frozen=True, slots=True)
class InterimStatements:
    """What is stored and found for a payload's interim rows.

    Attributes:
        periods: The interim dates that have at least one stored row, oldest
            first. A fiscal year end is not among them: its period is the
            year's, and a last quarter's row on it is stored with the year.
        rows: The rows to store, by date, statement and length.
        findings: Everything found, in the order it was found.
    """

    periods: tuple[Period, ...]
    rows: tuple[StatementRow, ...]
    findings: tuple[Finding, ...]


@dataclass(frozen=True, slots=True)
class _Reading:
    """How a statement's interim rows of a finished year were read.

    The running year is read the same way as the latest year was.

    Attributes:
        cadence: Quarters or halves.
        build: The statement's build, or ``None`` for a balance sheet.
        builds: The build each figure was stored by.
    """

    cadence: Cadence
    build: Build | None
    builds: Mapping[Figure, Build]


def _amounts(values: Sequence[int | None]) -> str:
    """Return interim values as text, ``none`` where a row gives none."""
    return ", ".join("none" if value is None else str(value) for value in values)


def _stored(reading: Reading) -> str:
    """Return what a rule stores of a figure's year, as text, ``none`` where nothing."""
    return ", ".join(
        "none" if each is None else f"{each[1]} as {each[0]} months" for each in reading.stored
    )


def _mismatch(values: Sequence[int | None], year: int | None) -> str:
    """Return the detail of a figure that does not fit its statement's build."""
    told = f"the interim values {_amounts(values)}"
    known = [value for value in values if value is not None]
    if len(known) == len(values):
        told += f" add up to {sum(known)}"
    return f"{told}; the year {'gives none' if year is None else f'is {year}'}"


class _Reader:
    """The interim rows of one payload, worked through once.

    A class only to keep the payload's rows, the values to store and the
    findings at hand while the statements are read; it is used once and
    thrown away.
    """

    def __init__(
        self,
        isin: str,
        reported: ReportedStatements,
        yearly: YearlyStatements,
        country: str,
        corrections: Corrections,
    ) -> None:
        """Index the payload's rows by statement and date."""
        self._isin = isin
        self._yearly = yearly
        self._country = country
        self._corrections = corrections
        # An empty row is no row: the provider writes such rows on the quarter
        # ends between a half-year reporter's halves (BHP), and counting their
        # dates would make the halves irregular.
        self._interim: dict[Statement, dict[date, ReportedRow]] = {each: {} for each in Statement}
        for row in reported.interim:
            if not holds_nothing(row):
                self._interim[row.statement][row.period_end] = row
        self._reported_yearly: dict[Statement, dict[date, ReportedRow]] = {
            each: {} for each in Statement
        }
        for row in reported.yearly:
            self._reported_yearly[row.statement][row.period_end] = row
        self.findings: list[Finding] = []
        # The values to store, by row; and the currency of each date.
        self._values: dict[_Key, dict[Figure, int]] = {}
        # The figures of each row whose value a rule or a correction set,
        # which no check empties (ADR 0035, ADR 0036).
        self._fixed: dict[_Key, set[Figure]] = {}
        # The rows of the corrections file applied, by the row they correct.
        self._applied: list[Correction] = []
        self._currency: dict[date, str] = {}
        # The reported rows something was read from, for the sub-unit warning.
        self._read: set[tuple[Statement, date]] = set()

    def _find(
        self,
        check: Check,
        detail: str,
        statement: Statement,
        period_end: date,
        figure: Figure | None = None,
    ) -> None:
        """Record one finding about a year's or the running year's interim rows."""
        self.findings.append(
            Finding(
                isin=self._isin,
                check=check,
                statement=statement,
                period_end=period_end,
                figure=figure,
                detail=detail,
            )
        )

    def _qualifies(self, statement: Statement, year: FiscalYear) -> bool:
        """Say whether a year's interim rows of a statement are read at all.

        The year must be proven, in a settled currency, with its yearly row of
        the statement stored. Otherwise a yearly finding already says why.
        """
        return (
            year.proven
            and year.period_end in self._yearly.currency
            and (statement, year.period_end) in self._yearly.stored
        )

    def _currency_holds(self, statement: Statement, dates: Sequence[date], currency: str) -> bool:
        """Say whether these rows are in the year's currency; report the first that is not."""
        for day in dates:
            label = self._interim[statement][day].currency
            if label is None:
                continue
            read = currency_of(label)
            if read is None:
                self._find(
                    Check.NO_CURRENCY,
                    f"the label {label!r} is not a currency; the interim rows of the year are "
                    "not stored",
                    statement,
                    day,
                )
                return False
            if read != currency:
                self._find(
                    Check.CURRENCIES_DIFFER,
                    f"labelled {read}, the fiscal year is in {currency}; the interim rows of the "
                    "year are not stored",
                    statement,
                    day,
                )
                return False
        return True

    def _place_flow(
        self,
        statement: Statement,
        grid: Grid,
        currency: str,
        figure: Figure,
        reading: Reading,
    ) -> None:
        """Put one figure's values into the rows to store, each with its length.

        A position the reading does not store (a made-up quarter, a year to
        date that is the whole year, a row that does not give the figure) is
        skipped.
        """
        for position, (day, stored) in enumerate(zip(grid.dates, reading.stored, strict=False)):
            if stored is None:
                continue
            length, value = stored
            key = (statement, day, length)
            self._values.setdefault(key, {})[figure] = value
            if position in reading.fixed:
                self._fixed.setdefault(key, set()).add(figure)
            self._currency[day] = currency
            self._read.add((statement, day))

    def _place_balance_sheets(
        self, dates: Sequence[date], currency: str, rows: Sequence[Mapping[Figure, int]]
    ) -> None:
        """Put whole balance sheets into the rows to store, corrected: a snapshot has no length."""
        for day, row in zip(dates, rows, strict=True):
            key: _Key = (Statement.BALANCE_SHEET, day, None)
            values = dict(row)
            for figure, correction in self._corrections.figures_of(key).items():
                if not self._applies(correction, values.get(figure)):
                    continue
                if correction.value is None:
                    values.pop(figure, None)
                else:
                    values[figure] = correction.value
                self._fixed.setdefault(key, set()).add(figure)
            self._values[key] = values
            self._currency[day] = currency
            self._read.add((Statement.BALANCE_SHEET, day))

    def _applies(self, correction: Correction, read: int | None) -> bool:
        """Say whether a row of the corrections file applies to the value the load reads.

        It applies when the load reads the value it replaces. Otherwise it is
        reported out of date, and the value read is kept (ADR 0036).
        """
        if correction.replaces != read:
            self.findings.append(out_of_date(correction, read))
            return False
        self._applied.append(correction)
        return True

    def _correct(
        self,
        statement: Statement,
        dates: Sequence[date],
        figure: Figure,
        reading: Reading,
        lengths: Sequence[int | None],
    ) -> tuple[Reading, frozenset[int]]:
        """Apply the corrections file to one figure's reading of a year (ADR 0036).

        A row of the file names a value by its date and length, so it can be
        applied only once the reading has given each value its length.

        Args:
            statement: The statement.
            dates: The year's interim dates, oldest first.
            figure: The figure.
            reading: How its values are stored, by a build or a rule.
            lengths: The length each position is stored with when it has a
                value: a build's for every position, so that a row of the
                file can fill a value the provider lacks; a rule's only where
                it stores one.

        Returns:
            The reading with the corrections applied, and the positions they
            changed. A position a correction set is fixed: no check empties it.
        """
        stored = list(reading.stored)
        fixed = set(reading.fixed)
        changed: set[int] = set()
        for position, (day, length) in enumerate(zip(dates, lengths, strict=False)):
            if length is None:
                continue
            correction = self._corrections.figure((statement, day, length), figure)
            now = stored[position]
            if correction is None or not self._applies(correction, None if now is None else now[1]):
                continue
            value = correction.value
            stored[position] = None if value is None else (length, value)
            fixed.add(position)
            changed.add(position)
        return Reading(stored=tuple(stored), fixed=frozenset(fixed)), frozenset(changed)

    def _finished(self, statement: Statement, year: FiscalYear) -> _Reading | None:
        """Read a statement's interim rows of one finished year that has some.

        Returns:
            How they were read, or ``None`` when they are left out.
        """
        day, year_before = year.period_end, year.year_before
        if year_before is None:
            return None
        dates = set(self._interim[statement])
        if statement is Statement.BALANCE_SHEET:
            # The yearly balance sheet stands on the year end, so the grid has
            # that date whether or not the provider repeats it as an interim row.
            dates.add(day)
        grid = year_grid(year_before, day, dates)
        if grid is None:
            inside = within(year_before, day, self._interim[statement])
            self._find(
                Check.INTERIM_DATES_IRREGULAR,
                f"the interim dates {', '.join(each.isoformat() for each in inside)} are not four "
                "quarters or two halves ending on the year end",
                statement,
                day,
            )
            return None
        currency = self._yearly.currency[day]
        if statement is Statement.BALANCE_SHEET:
            # The year end keeps its yearly balance sheet, so the interim one of
            # that day is not read, and its label decides nothing.
            inside = grid.dates[:-1]
            if not self._currency_holds(statement, inside, currency):
                return None
            rows = [rounded(self._interim[statement][each]) for each in inside]
            self._place_balance_sheets(inside, currency, rows)
            return _Reading(cadence=grid.cadence, build=None, builds=MappingProxyType({}))
        if not self._currency_holds(statement, grid.dates, currency):
            return None
        rows = [rounded(self._interim[statement][each]) for each in grid.dates]
        year_figures = rounded(self._reported_yearly[statement][day])
        values = {
            figure: [row.get(figure) for row in rows]
            for figure in FIGURES[statement]
            if any(figure in row for row in rows)
        }
        fits = {
            figure: fitting_builds(grid.cadence, year_figures.get(figure), each)
            for figure, each in values.items()
        }
        build = statement_build(fits.values())
        if build is None:
            self._find(
                Check.INTERIM_LENGTH_UNKNOWN,
                "no figure of the interim rows adds up to the year, builds up to it, or makes it "
                "in two halves",
                statement,
                day,
            )
            return None
        builds: dict[Figure, Build] = {}
        for figure, each in values.items():
            fit = fits[figure]
            # A figure that one build fits is read by it; any other figure by
            # the statement's build, which the running year goes on with.
            builds[figure] = next(iter(fit)) if len(fit) == 1 else build
            reading = self._reading(
                statement, day, grid, figure, each, year_figures.get(figure), fit, builds[figure]
            )
            self._place_flow(statement, grid, currency, figure, reading)
        return _Reading(cadence=grid.cadence, build=build, builds=MappingProxyType(builds))

    def _reading(
        self,
        statement: Statement,
        day: date,
        grid: Grid,
        figure: Figure,
        values: Sequence[int | None],
        year: int | None,
        fit: frozenset[Build],
        build: Build,
    ) -> Reading:
        """Return how a figure's values of a finished year are stored, and report it.

        A figure that fits no build is offered to the rules of ADR 0035 first;
        a rule that reads it replaces the warning with its own finding. The
        corrections file is applied next, on the values whose length is then
        known (ADR 0036). A figure stored by a build its values do not fit,
        corrected, gets the warning of ADR 0034.

        Args:
            statement: The statement.
            day: The year's end.
            grid: The year's interim dates.
            figure: The figure.
            values: Its value in each interim row, oldest first.
            year: The year's figure as reported, or ``None``.
            fit: The builds its values fit.
            build: The build it is stored by when no rule reads it.
        """
        ruled = None if fit else read_by_rule(self._country, figure, grid.cadence, year, values)
        if ruled is not None:
            check, reading = ruled
            self._find(
                check,
                f"{_mismatch(values, year)}; stored: {_stored(reading)}",
                statement,
                day,
                figure,
            )
            # A rule gives the length of the values it stores, and only those.
            lengths = tuple(None if each is None else each[0] for each in reading.stored)
            return self._correct(statement, grid.dates, figure, reading, lengths)[0]
        reading, changed = self._correct(
            statement,
            grid.dates,
            figure,
            build_reading(grid.cadence, build, values),
            stored_months(grid.cadence, build),
        )
        # The values with the corrections in them: a figure they make add up
        # has nothing left to warn about.
        now = list(values)
        for position in changed:
            stored = reading.stored[position]
            now[position] = None if stored is None else stored[1]
        if build not in (fitting_builds(grid.cadence, year, now) if changed else fit):
            self._find(
                Check.INTERIM_DOES_NOT_ADD_UP, _mismatch(values, year), statement, day, figure
            )
        return reading

    def _running(self, statement: Statement, latest: FiscalYear, reading: _Reading | None) -> None:
        """Read a statement's interim rows after the latest fiscal year, when it has some.

        Args:
            statement: The statement.
            latest: The latest fiscal year, which qualifies for the statement.
            reading: How its interim rows were read, or ``None`` when it had
                none: there is then no cadence to go on with.
        """
        dates = sorted(each for each in self._interim[statement] if each > latest.period_end)
        if not dates:
            return
        grid = (
            None
            if reading is None
            else running_grid(reading.cadence, latest.period_end, self._interim[statement])
        )
        if reading is None or grid is None:
            self._find(
                Check.INTERIM_DATES_IRREGULAR,
                f"the interim dates {', '.join(each.isoformat() for each in dates)} after the "
                f"latest fiscal year, {latest.period_end.isoformat()}, do not go on with its "
                "interim rows",
                statement,
                dates[-1],
            )
            return
        currency = self._yearly.currency[latest.period_end]
        if not self._currency_holds(statement, grid.dates, currency):
            return
        rows = [rounded(self._interim[statement][each]) for each in grid.dates]
        if reading.build is None:
            self._place_balance_sheets(grid.dates, currency, rows)
            return
        for figure in FIGURES[statement]:
            if any(figure in row for row in rows):
                build = reading.builds.get(figure, reading.build)
                values = [row.get(figure) for row in rows]
                corrected_reading, _ = self._correct(
                    statement,
                    grid.dates,
                    figure,
                    build_reading(reading.cadence, build, values),
                    stored_months(reading.cadence, build),
                )
                self._place_flow(statement, grid, currency, figure, corrected_reading)

    def _statement(self, statement: Statement) -> None:
        """Read every year's interim rows of one statement, then the running year's."""
        years = self._yearly.years
        latest_reading: _Reading | None = None
        latest_left_out = False
        for year in years:
            if not self._qualifies(statement, year) or year.year_before is None:
                continue
            if not within(year.year_before, year.period_end, self._interim[statement]):
                continue
            reading = self._finished(statement, year)
            if year is years[-1]:
                latest_reading = reading
                latest_left_out = reading is None
        # The running year is read only when the latest year is, and only
        # when its interim rows were not left out: their finding says why.
        if years and self._qualifies(statement, years[-1]) and not latest_left_out:
            self._running(statement, years[-1], latest_reading)

    def _balance_sheet_of(self, day: date) -> dict[Figure, int]:
        """Return the balance sheet of a date as reported: the yearly one on a year end."""
        row = self._reported_yearly[Statement.BALANCE_SHEET].get(day) or self._interim[
            Statement.BALANCE_SHEET
        ].get(day)
        return {} if row is None else rounded(row)

    def read(self) -> InterimStatements:
        """Work through the payload's interim rows and return what is stored."""
        for statement in Statement:
            self._statement(statement)
        rows: list[StatementRow] = []
        stored: set[date] = set()
        for (statement, day, months), values in self._values.items():
            key: _Key = (statement, day, months)
            left_out = self._corrections.leaves_out(key)
            if left_out is not None:
                self.findings.append(corrected(left_out))
                continue
            kept = self._corrections.keeps(key)
            if kept is not None:
                # No check leaves out an interim row on its own (ADR 0036).
                self.findings.append(not_applied(kept, NOTHING_TO_KEEP))
            place = Place(isin=self._isin, statement=statement, period_end=day, months=months)
            fixed = frozenset(self._fixed.get(key, ()))
            figures, found = clean_figures(place, values, fixed)
            self.findings.extend(found)
            if not figures:
                # The findings that emptied it are its report.
                continue
            reported = self._interim[statement][day]
            total = reported.other.get(Other.LIABILITIES_AND_EQUITY)
            other = None if total is None else whole(total)
            balance_sheet = self._balance_sheet_of(day) if statement is Statement.INCOME else {}
            self.findings.extend(figure_warnings(place, figures, other, balance_sheet))
            frozen = MappingProxyType(figures)
            if months is None:
                rows.append(BalanceSheetRow(period_end=day, figures=frozen))
            else:
                rows.append(
                    FlowRow(statement=statement, period_end=day, months=months, figures=frozen)
                )
            stored.add(day)
        # A row of the file applied is reported whether or not its row is
        # stored: a row it emptied of its last figure is not.
        self.findings.extend(corrected(each) for each in self._applied)
        for statement, day in sorted(
            self._read, key=lambda each: (each[1], list(Statement).index(each[0]))
        ):
            sub_unit = sub_unit_warning(
                Place(isin=self._isin, statement=statement, period_end=day, months=None),
                self._interim[statement][day].currency,
            )
            if sub_unit is not None:
                self.findings.append(sub_unit)
        year_ends = {year.period_end for year in self._yearly.years}
        periods = tuple(
            Period(period_end=day, currency=self._currency[day], fiscal_year_end=False)
            for day in sorted(stored - year_ends)
        )
        return InterimStatements(
            periods=periods, rows=tuple(sorted(rows, key=row_order)), findings=tuple(self.findings)
        )


def read_interim(
    isin: str,
    reported: ReportedStatements,
    yearly: YearlyStatements,
    country: str,
    corrections: Corrections = NO_CORRECTIONS,
) -> InterimStatements:
    """Work out what is stored for a payload's interim rows, and what was found.

    Args:
        isin: The security the payload was downloaded for.
        reported: What the payload reports, with the rules on reported
            figures and the corrections of the fiscal years' figures applied.
            Its interim rows are read, and its yearly rows are what they are
            proven against.
        yearly: What was settled for the payload's fiscal years.
        country: The country of the exchange the security's listing trades
            on (ISO 3166). Some rules of ADR 0035 hold in one market only.
        corrections: The rows of the corrections file about this payload
            that still stand. Those about an interim value are applied once
            its length is known, and those about an interim row may leave it
            out (ADR 0036).

    Returns:
        The interim periods and rows to store, and the findings, a finding
        for each row of the file applied or found out of date among them.
    """
    return _Reader(isin, reported, yearly, country, corrections).read()
