"""A payload's fiscal years: from the yearly rows a provider reports to what is stored.

``statements`` hands this module the one payload a company's statements are
read from. It works out the fiscal years from the dates, settles each year's
currency, and checks every yearly row (ADR 0029, ADR 0030):

1. **Which rows are fiscal years.** ``fiscal_years`` works out the chain from
   the dates. A date off the chain is left out. A payload's first year, which
   has no year before it, is proven twelve months long when a rule says so
   (``rules.first_year_twelve_months``, ADR 0035).
2. **The currency of each year.** One currency per year, for all three
   statements. Nothing is converted.
3. **The rows.** An income or cash-flow row is stored only for a year whose
   length is proven. A year's revenue and total assets are compared with the
   years around it in the same currency, and every row then goes through the
   checks of ``rows``.

The corrections file (ADR 0036) has already set or emptied the figures it
corrects (``corrected.correct_yearly``), so every test here reads them. This
module applies the rest of it: a row it leaves out is not stored, a row it
keeps is stored although its length is not proven or its scale is off, and
no check empties a figure it corrected.

What it settles is also what the interim rows are read against
(``interim``): the years, their currencies, and which yearly rows are stored.
The module reads no file, no database and no clock.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date
from types import MappingProxyType

from pyvalue.fundamentals.checks import Check, Finding, is_scale_outlier, is_scale_step
from pyvalue.fundamentals.corrected import (
    NO_CORRECTIONS,
    NOTHING_TO_KEEP,
    Corrections,
    corrected,
    fixed_figures,
    not_applied,
)
from pyvalue.fundamentals.fiscal_years import FiscalYear, fiscal_years
from pyvalue.fundamentals.rows import (
    FLOWS,
    YEAR_MONTHS,
    BalanceSheetRow,
    FlowRow,
    Period,
    Place,
    StatementRow,
    clean_figures,
    figure_warnings,
    rounded,
    sub_unit_warning,
    whole,
)
from pyvalue.fundamentals.rules import first_year_twelve_months
from pyvalue.providers.eodhd import currency_of
from pyvalue.providers.statements import Figure, Other, ReportedRow, ReportedStatements, Statement

# The one figure of a statement whose scale is checked against its
# neighbours: the total that a change of unit moves most visibly.
_SCALE_FIGURE: Mapping[Statement, Figure] = MappingProxyType(
    {Statement.INCOME: Figure.REVENUE, Statement.BALANCE_SHEET: Figure.TOTAL_ASSETS}
)


# What ``length_not_proven`` finds.
_NOT_PROVEN: str = "no fiscal year ends 350 to 380 days before it"


def _months(statement: Statement) -> int | None:
    """Return the length a fiscal year's row of a statement is stored with."""
    return YEAR_MONTHS if statement in FLOWS else None


@dataclass(frozen=True, slots=True)
class YearlyStatements:
    """What is stored and found for a payload's fiscal years.

    Attributes:
        years: The fiscal years of the window, oldest first.
        currency: The currency of each year that has one settled, by its end.
        periods: The fiscal years that have at least one stored row, oldest
            first.
        rows: The rows to store, by year and then by statement.
        findings: Everything the checks found, in the order they found it.
    """

    years: tuple[FiscalYear, ...]
    currency: Mapping[date, str]
    periods: tuple[Period, ...]
    rows: tuple[StatementRow, ...]
    findings: tuple[Finding, ...]

    @property
    def stored(self) -> frozenset[tuple[Statement, date]]:
        """The statements and years whose yearly row is stored."""
        return frozenset((row.statement, row.period_end) for row in self.rows)


class _Reader:
    """The yearly rows of one payload, worked through once.

    A class only to keep the payload's rows and the findings at hand while
    the steps run; it is used once and thrown away.
    """

    def __init__(self, isin: str, reported: ReportedStatements, corrections: Corrections) -> None:
        """Index the payload's yearly rows by date and statement."""
        self._isin = isin
        self._reported = reported
        self._corrections = corrections
        self._rows: dict[date, dict[Statement, ReportedRow]] = {}
        for row in reported.yearly:
            self._rows.setdefault(row.period_end, {})[row.statement] = row
        self.findings: list[Finding] = []
        # The rows that are no neighbour in the scale test: those left out as
        # off in scale, since the step back from a bad year is not news, and
        # those a correction leaves out, known from the start.
        self._not_neighbours: set[tuple[Statement, date]] = {
            (row.statement, row.period_end)
            for row in reported.yearly
            if corrections.leaves_out((row.statement, row.period_end, _months(row.statement)))
        }

    def _find(
        self,
        check: Check,
        detail: str,
        statement: Statement | None = None,
        period_end: date | None = None,
    ) -> None:
        """Record one finding about a whole year or a row whose length is not known."""
        self.findings.append(
            Finding(
                isin=self._isin,
                check=check,
                statement=statement,
                period_end=period_end,
                detail=detail,
            )
        )

    def _labels(self, day: date) -> tuple[set[str], list[str]]:
        """Return the currencies a year's rows carry, and the labels that are none."""
        currencies: set[str] = set()
        unreadable: list[str] = []
        for row in self._rows[day].values():
            if row.currency is not None:
                currency = currency_of(row.currency)
                if currency is None:
                    unreadable.append(row.currency)
                else:
                    currencies.add(currency)
        return currencies, unreadable

    def _currencies(self, years: Sequence[FiscalYear]) -> dict[date, str]:
        """Settle the currency of each year, and report a year that has none.

        A year's own rows decide when they carry one currency between them.
        A year whose rows carry none takes the one currency the other years
        carry. When no row of any year carries a label, it takes the one
        currency the statements name in their own header. Anything else
        leaves the year out: a year without a label among years in two
        currencies could be in either.
        """
        own: dict[date, str] = {}
        silent: list[date] = []
        labelled = False
        for year in years:
            day = year.period_end
            currencies, unreadable = self._labels(day)
            labelled = labelled or bool(currencies or unreadable)
            if unreadable:
                self._find(
                    Check.NO_CURRENCY,
                    f"the label {unreadable[0]!r} is not a currency",
                    period_end=day,
                )
            elif len(currencies) > 1:
                self._find(
                    Check.CURRENCIES_DIFFER,
                    f"the statements are labelled {' and '.join(sorted(currencies))}",
                    period_end=day,
                )
            elif currencies:
                own[day] = currencies.pop()
            else:
                silent.append(day)
        others = set(own.values())
        headers = {
            currency_of(label)
            for label in self._reported.statement_currency.values()
            if label is not None
        }
        settled = dict(own)
        for day in silent:
            if len(others) == 1:
                settled[day] = next(iter(others))
            elif not labelled and len(headers) == 1 and None not in headers:
                settled[day] = str(next(iter(headers)))
            else:
                self._find(
                    Check.NO_CURRENCY,
                    "no row of the year carries a currency, and the other years and the "
                    f"statements settle none ({', '.join(sorted(others)) or 'none'})",
                    period_end=day,
                )
        return settled

    def _scale(
        self,
        statement: Statement,
        index: int,
        years: Sequence[FiscalYear],
        currency: Mapping[date, str],
    ) -> tuple[int | None, int | None, int | None]:
        """Return the scale figure of a year and of its neighbours in the same currency."""
        figure = _SCALE_FIGURE[statement]

        def value(position: int) -> int | None:
            if not 0 <= position < len(years):
                return None
            day = years[position].period_end
            row = self._rows[day].get(statement)
            if (
                row is None
                or (statement, day) in self._not_neighbours
                or currency.get(day) != currency[years[index].period_end]
            ):
                return None
            amount = row.figures.get(figure)
            return None if amount is None else whole(amount)

        return value(index - 1), value(index), value(index + 1)

    def read(self) -> YearlyStatements:
        """Work through the payload's yearly rows and return what is stored."""
        chain = fiscal_years(self._rows)
        for day in chain.off_chain:
            self._find(
                Check.OFF_CHAIN, "the date is not one of the company's fiscal years", None, day
            )
        years = tuple(
            replace(year, twelve_months_by_rule=True)
            if not year.proven and first_year_twelve_months(year, self._reported)
            else year
            for year in chain.years
        )
        currency = self._currencies(years)
        periods: list[Period] = []
        rows: list[StatementRow] = []
        for index, year in enumerate(years):
            day = year.period_end
            if day not in currency:
                continue
            stored = self._year(index, years, currency)
            if stored:
                periods.append(Period(period_end=day, currency=currency[day], fiscal_year_end=True))
                rows.extend(stored)
        for earlier, later in zip(periods, periods[1:], strict=False):
            if earlier.currency != later.currency:
                self._find(
                    Check.CURRENCY_CHANGED,
                    f"{later.currency} after {earlier.currency} on "
                    f"{earlier.period_end.isoformat()}",
                    period_end=later.period_end,
                )
        return YearlyStatements(
            years=years,
            currency=MappingProxyType(currency),
            periods=tuple(periods),
            rows=tuple(rows),
            findings=tuple(self.findings),
        )

    def _year(
        self, index: int, years: Sequence[FiscalYear], currency: Mapping[date, str]
    ) -> list[StatementRow]:
        """Return the rows stored for one fiscal year, and report the rest."""
        year = years[index]
        day = year.period_end
        stored: list[StatementRow] = []
        for statement in Statement:
            row = self._rows[day].get(statement)
            if row is None:
                continue
            key = (statement, day, _months(statement))
            left_out = self._corrections.leaves_out(key)
            if left_out is not None:
                self.findings.append(corrected(left_out))
                continue
            keep = self._corrections.keeps(key)
            # What a ``keep`` overrode, in the words of the checks.
            overridden: list[str] = []
            if statement in FLOWS and not year.proven:
                if keep is None:
                    # The length is the thing not known, so the finding names none.
                    self._find(Check.LENGTH_NOT_PROVEN, _NOT_PROVEN, statement, day)
                    continue
                # The company's report shows the year is twelve months long.
                overridden.append(_NOT_PROVEN)
            if statement in FLOWS and year.twelve_months_by_rule:
                self.findings.append(
                    Finding(
                        isin=self._isin,
                        check=Check.FIRST_YEAR_TWELVE_MONTHS,
                        statement=statement,
                        period_end=day,
                        months=YEAR_MONTHS,
                        detail="the payload's first year has no interim row and ends in month "
                        f"{self._reported.fiscal_year_end_month}, the company's fiscal year end: "
                        "read as twelve months",
                    )
                )
            place = Place(isin=self._isin, statement=statement, period_end=day, months=key[2])
            before: int | None = None
            if statement in _SCALE_FIGURE:
                before, value, after = self._scale(statement, index, years, currency)
                if is_scale_outlier(before, value, after):
                    off = (
                        f"{_SCALE_FIGURE[statement].value} {value} between {before} "
                        f"the year before and {after} the year after"
                    )
                    if keep is None:
                        self.findings.append(
                            place.finding(Check.SCALE_OUTLIER, off, _SCALE_FIGURE[statement])
                        )
                        self._not_neighbours.add((statement, day))
                        continue
                    overridden.append(off)
            if keep is not None:
                self.findings.append(
                    corrected(keep, "; and ".join(overridden))
                    if overridden
                    else not_applied(keep, NOTHING_TO_KEEP)
                )
            figures, found = clean_figures(
                place, rounded(row), fixed_figures(self._corrections, key)
            )
            self.findings.extend(found)
            self.findings.extend(
                corrected(each) for each in self._corrections.figures_of(key).values()
            )
            if not figures:
                self.findings.append(
                    place.finding(
                        Check.NO_FIGURE,
                        "the row has no figure" if not row.figures else "no figure is left",
                    )
                )
                continue
            self._warn(place, row, figures, before)
            stored.append(
                FlowRow(
                    statement=statement,
                    period_end=day,
                    months=YEAR_MONTHS,
                    figures=MappingProxyType(figures),
                )
                if statement in FLOWS
                else BalanceSheetRow(period_end=day, figures=MappingProxyType(figures))
            )
        return stored

    def _warn(
        self, place: Place, row: ReportedRow, figures: Mapping[Figure, int], before: int | None
    ) -> None:
        """Report what is odd about a yearly row that is stored."""
        total = row.other.get(Other.LIABILITIES_AND_EQUITY)
        other = None if total is None else whole(total)
        # An income statement's zero interest is judged against the debt on
        # the balance sheet of the same date, as reported.
        balance_row = self._rows[place.period_end].get(Statement.BALANCE_SHEET)
        balance_sheet = {} if balance_row is None else rounded(balance_row)
        self.findings.extend(figure_warnings(place, figures, other, balance_sheet))
        if place.statement in _SCALE_FIGURE:
            figure = _SCALE_FIGURE[place.statement]
            value = figures.get(figure)
            if is_scale_step(before, value):
                self.findings.append(
                    place.finding(
                        Check.SCALE_STEP,
                        f"{figure.value} {value} after {before} the year before",
                        figure,
                    )
                )
        sub_unit = sub_unit_warning(place, row.currency)
        if sub_unit is not None:
            self.findings.append(sub_unit)


def read_yearly(
    isin: str, reported: ReportedStatements, corrections: Corrections = NO_CORRECTIONS
) -> YearlyStatements:
    """Work out what is stored for a payload's fiscal years, and what was found.

    Args:
        isin: The security the payload was downloaded for.
        reported: What the payload reports, with the rules of ADR 0035 and
            the corrections of its fiscal years' figures applied. Only its
            yearly rows are read.
        corrections: The rows of the corrections file about this payload
            that still stand: a figure they set or empty is not undone by a
            check, and they leave rows out or keep them (ADR 0036).

    Returns:
        The fiscal years, their currencies, the periods and rows to store,
        and the findings, a finding for each row of the file applied among
        them.
    """
    return _Reader(isin, reported, corrections).read()
