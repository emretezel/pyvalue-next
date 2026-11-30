"""The rules of the statements load: the provider's big patterns, fixed at once (ADR 0035).

Step 1 of ADR 0033 read the provider's biggest patterns in the companies' own
reports, in 365 cases. Nine of them have a cause the payload itself shows,
and a rule that gives the report's figure in the cases read. Each rule is a
small pure function here, as each check is in ``checks``; which runs where
is decided by the readers. There are three kinds:

1. **On the figures as reported** (``apply_to_reported``). They run before
   the fiscal years and the interim rows are read, so every reader and every
   check sees the fixed figure: a Korean quarter's operating income, the
   Chinese yearly interest, and a short-term debt that is minus the deferred
   revenue.
2. **On a year's length** (``first_year_twelve_months``), applied by
   ``yearly``: a payload's first year is twelve months when it ends in the
   month of the company's fiscal year end.
3. **On how a figure's interim values of a year are read** (``read_by_rule``),
   applied by ``interim`` to a figure that fits no build of ADR 0034: what the
   values hold, and how long each one is.

A rule compares within 0.2% of the larger amount, as the shape tests of step
1 did, so that a coincidence does not pass where the 1% of ADR 0030 would.
Every change is reported, with the values before, under the rule's name and
the outcome ``changed_by_rule``.

The module reads no file, no database and no clock.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from types import MappingProxyType

from pyvalue.fundamentals.checks import Check, Finding
from pyvalue.fundamentals.fiscal_years import FiscalYear, fiscal_years
from pyvalue.fundamentals.interim_build import Build, Reading, fitting_builds, statement_build
from pyvalue.fundamentals.interim_grid import Cadence, year_grid
from pyvalue.fundamentals.rows import YEAR_MONTHS, Place, holds_nothing, whole
from pyvalue.providers.eodhd import currency_of
from pyvalue.providers.statements import (
    FIGURES,
    Figure,
    Other,
    ReportedRow,
    ReportedStatements,
    Statement,
)

# The countries some rules are limited to: those of the exchanges they were
# read on (ISO 3166). The provider's patterns differ by market.
KOREA: str = "KR"
CHINA: str = "CN"

# How far apart two amounts a rule takes for equal may be: 2 per mille of the
# larger, the tolerance of step 1's shape tests.
_PER_MILLE: int = 2

# Chinese interest: the first fiscal year the rule holds for. In 2018 the
# reports of the first quarter and the half-year print no interest line, and
# the provider's quarters are other figures (3 of 3 cases read).
_CHINESE_INTEREST_FROM: int = 2019

# Chinese interest: the provider's year is 1% to 15% above the four quarters,
# as a share of their sum, in hundredths.
_INTEREST_ABOVE_LOW: int = 101
_INTEREST_ABOVE_HIGH: int = 115

# A payload's first year has no interim row in this many days up to its end.
_FIRST_YEAR_DAYS: int = 366

# The half-year and the year of 6 months in a year of quarters.
_HALF: int = 6
_QUARTER: int = 3


def same(one: int, other: int) -> bool:
    """Say whether a rule takes two amounts for equal: within 0.2% of the larger."""
    return abs(one - other) * 1000 <= _PER_MILLE * max(abs(one), abs(other))


# --- On the figures as reported -------------------------------------------------------------


def _with(row: ReportedRow, figure: Figure, amount: Decimal) -> ReportedRow:
    """Return a reported row with one figure replaced."""
    return replace(row, figures=MappingProxyType({**row.figures, figure: amount}))


def korean_operating_income(row: ReportedRow) -> Decimal | None:
    """Return the operating income of a Korean interim income row, when the provider's is wrong.

    In some Korean quarters the provider's operating income is revenue minus
    cost of sales, which is its gross profit, while its EBIT holds the
    operating profit the company reports (19 of 19 quarters read). A company
    with operating expenses cannot have an operating profit equal to its
    gross profit, so the row shows the error itself.

    Args:
        row: An interim income row of a company listed in Korea.

    Returns:
        The EBIT to read instead, or ``None`` when the row is not of the
        pattern.
    """
    operating = row.figures.get(Figure.OPERATING_INCOME)
    gross = row.figures.get(Figure.GROSS_PROFIT)
    expenses = row.other.get(Other.OPERATING_EXPENSES)
    ebit = row.other.get(Other.EBIT)
    if operating is None or gross is None or expenses is None or ebit is None:
        return None
    if whole(expenses) == 0 or not same(whole(operating), whole(gross)):
        return None
    return ebit


def short_term_debt_beside_deferred_revenue(row: ReportedRow) -> Decimal | None:
    """Return the short-term debt of a yearly balance sheet, when the provider's is minus a revenue.

    The provider subtracts the current deferred revenue from the short-term
    debt in some balance sheets, which leaves it below zero. Its short-term
    borrowings are then the report's figure; without them, a debt that is
    exactly minus the deferred revenue means no borrowings (8 of 8 read).

    Args:
        row: A yearly balance sheet.

    Returns:
        The short-term debt to read instead, or ``None`` when the row is not
        of the pattern or neither reading fits: the check of ADR 0030 then
        empties the negative as before.
    """
    debt = row.figures.get(Figure.SHORT_TERM_DEBT)
    deferred = row.other.get(Other.CURRENT_DEFERRED_REVENUE)
    if debt is None or deferred is None or whole(debt) >= 0 or whole(deferred) == 0:
        return None
    borrowings = row.other.get(Other.SHORT_TERM_BORROWINGS)
    if borrowings is not None and whole(borrowings) >= 0:
        return borrowings
    if same(whole(debt), -whole(deferred)):
        return Decimal(0)
    return None


def chinese_interest_year(year: int, quarters: Sequence[int | None]) -> int | None:
    """Return the interest expense of a Chinese fiscal year, when the provider's is too large.

    The quarters are the statement's interest line (利息费用); the provider's
    year is another figure, 1% to 15% above their sum. The rule holds from
    2019 (18 of 19 cases read); the caller sees to the year.

    Args:
        year: The year's interest expense as reported, in whole units.
        quarters: The interest expense of the year's four quarters, oldest
            first, or ``None`` where a quarter does not give it.

    Returns:
        The sum of the quarters, or ``None`` when the year is not of the
        pattern.
    """
    if len(quarters) != Cadence.QUARTERS.per_year or None in quarters:
        return None
    known = [each for each in quarters if each is not None]
    total = sum(known)
    if year <= 0 or total <= 0 or any(each < 0 for each in known):
        return None
    if not _INTEREST_ABOVE_LOW * total <= 100 * year <= _INTEREST_ABOVE_HIGH * total:
        return None
    return total


class _Reported:
    """The rules on reported figures, applied to one payload once.

    A class only to keep the payload's rows and the findings at hand; it is
    used once and thrown away.
    """

    def __init__(self, isin: str, reported: ReportedStatements, country: str) -> None:
        """Keep the payload and the country of its listing's exchange."""
        self._isin = isin
        self._reported = reported
        self._country = country
        self.findings: list[Finding] = []

    def _find(
        self, check: Check, row: ReportedRow, months: int | None, figure: Figure, detail: str
    ) -> None:
        """Record what a rule changed on a row."""
        place = Place(
            isin=self._isin, statement=row.statement, period_end=row.period_end, months=months
        )
        self.findings.append(place.finding(check, detail, figure))

    def _interim(self, row: ReportedRow) -> ReportedRow:
        """Apply the rules on one interim row."""
        if row.statement is not Statement.INCOME or self._country != KOREA:
            return row
        ebit = korean_operating_income(row)
        if ebit is None:
            return row
        operating = whole(row.figures[Figure.OPERATING_INCOME])
        # The finding is about the reported row: its length is not known yet.
        self._find(
            Check.KOREAN_OPERATING_INCOME,
            row,
            None,
            Figure.OPERATING_INCOME,
            f"operating income {operating} equals gross profit; EBIT {whole(ebit)} is read",
        )
        return _with(row, Figure.OPERATING_INCOME, ebit)

    def _balance_sheet(self, row: ReportedRow) -> ReportedRow:
        """Apply the rules on one yearly balance sheet."""
        debt = short_term_debt_beside_deferred_revenue(row)
        if debt is None:
            return row
        deferred = whole(row.other[Other.CURRENT_DEFERRED_REVENUE])
        self._find(
            Check.SHORT_TERM_DEBT_BESIDE_DEFERRED_REVENUE,
            row,
            None,
            Figure.SHORT_TERM_DEBT,
            f"short-term debt {whole(row.figures[Figure.SHORT_TERM_DEBT])} beside current "
            f"deferred revenue {deferred}; {whole(debt)} is read",
        )
        return _with(row, Figure.SHORT_TERM_DEBT, debt)

    def _quarters_of(
        self, year: FiscalYear, interim: Mapping[date, ReportedRow], yearly: ReportedRow
    ) -> list[ReportedRow] | None:
        """Return a year's interim income rows when they are proven quarters in its currency.

        The dates are found as ADR 0034 finds them, so the rule reads the
        quarters the interim reader will read. The rows must be quarters that
        add up to the year by the income statement's other figures: the
        interest the rule changes adds up by construction afterwards, so it
        proves nothing about the rows' length, and the rule's premise is that
        the rows are quarters.
        """
        if year.year_before is None:
            return None
        grid = year_grid(year.year_before, year.period_end, interim)
        if grid is None or grid.cadence is not Cadence.QUARTERS:
            return None
        rows = [interim[day] for day in grid.dates]
        currency = None if yearly.currency is None else currency_of(yearly.currency)
        for row in rows:
            if row.currency is not None and currency_of(row.currency) != currency:
                return None
        fits: list[frozenset[Build]] = []
        for figure in FIGURES[Statement.INCOME]:
            if figure is Figure.INTEREST_EXPENSE or not any(figure in row.figures for row in rows):
                continue
            amount = yearly.figures.get(figure)
            values = [row.figures.get(figure) for row in rows]
            fits.append(
                fitting_builds(
                    grid.cadence,
                    None if amount is None else whole(amount),
                    [None if each is None else whole(each) for each in values],
                )
            )
        if statement_build(fits) is not Build.PARTS:
            return None
        return rows

    def _yearly_income(self) -> dict[date, ReportedRow]:
        """Apply the Chinese interest rule; return the yearly income rows it changed, by date."""
        if self._country != CHINA:
            return {}
        rows = {
            row.period_end: row
            for row in self._reported.yearly
            if row.statement is Statement.INCOME
        }
        interim = {
            row.period_end: row
            for row in self._reported.interim
            if row.statement is Statement.INCOME and not holds_nothing(row)
        }
        dates = {row.period_end for row in self._reported.yearly}
        changed: dict[date, ReportedRow] = {}
        for year in fiscal_years(dates).years:
            row = rows.get(year.period_end)
            if row is None or year.period_end.year < _CHINESE_INTEREST_FROM:
                continue
            interest = row.figures.get(Figure.INTEREST_EXPENSE)
            quarters = self._quarters_of(year, interim, row)
            if interest is None or quarters is None:
                continue
            amounts = [each.figures.get(Figure.INTEREST_EXPENSE) for each in quarters]
            total = chinese_interest_year(
                whole(interest), [None if each is None else whole(each) for each in amounts]
            )
            if total is None:
                continue
            self._find(
                Check.CHINESE_INTEREST_YEAR,
                row,
                YEAR_MONTHS,
                Figure.INTEREST_EXPENSE,
                f"the year {whole(interest)} is 1% to 15% above its quarters "
                f"{', '.join(str(whole(each)) for each in amounts if each is not None)}; "
                f"their sum {total} is read",
            )
            # The exact sum of the quarters as reported, not of the rounded ones.
            exact = sum((each for each in amounts if each is not None), Decimal(0))
            changed[year.period_end] = _with(row, Figure.INTEREST_EXPENSE, exact)
        return changed

    def apply(self) -> ReportedStatements:
        """Return the payload's statements with the rules applied."""
        income = self._yearly_income()
        yearly = tuple(
            income.get(row.period_end, row)
            if row.statement is Statement.INCOME
            else self._balance_sheet(row)
            if row.statement is Statement.BALANCE_SHEET
            else row
            for row in self._reported.yearly
        )
        interim = tuple(self._interim(row) for row in self._reported.interim)
        return replace(self._reported, yearly=yearly, interim=interim)


def apply_to_reported(
    isin: str, reported: ReportedStatements, country: str
) -> tuple[ReportedStatements, tuple[Finding, ...]]:
    """Apply the rules on reported figures to one payload (ADR 0035).

    Args:
        isin: The security the payload was downloaded for.
        reported: What the payload reports.
        country: The country of the exchange the security's listing trades
            on (ISO 3166).

    Returns:
        The payload's statements with every rule applied, and a finding for
        each figure a rule changed.
    """
    rules = _Reported(isin, reported, country)
    return rules.apply(), tuple(rules.findings)


# --- On a year's length ---------------------------------------------------------------------


def first_year_twelve_months(year: FiscalYear, reported: ReportedStatements) -> bool:
    """Say whether a payload's first year is proven twelve months long by its date.

    A year whose year before is missing has no proven length (ADR 0029). When
    it is the payload's very first, has no interim row, and ends in the month
    the payload names as the company's fiscal year end, it is a full year (7
    of 8 read). A year dated on another month is left unproven, and so is a
    year after a change of year end, which has a yearly row before it. The
    one miss, Massimo, is a company whose years the provider dates on another
    month than its own, payload and year end alike: no rule can see that, and
    its other years are read the same way (ADR 0035).

    Args:
        year: A fiscal year whose year before was not found.
        reported: The payload it is from.
    """
    if year.year_before is not None or reported.fiscal_year_end_month is None:
        return False
    if year.period_end.month != reported.fiscal_year_end_month:
        return False
    if any(row.period_end < year.period_end for row in reported.yearly):
        return False
    return not any(
        row.statement is not Statement.BALANCE_SHEET
        and 0 <= (year.period_end - row.period_end).days < _FIRST_YEAR_DAYS
        for row in reported.interim
    )


# --- On how a figure's interim values of a year are read ------------------------------------


def _half_year_and_year(
    country: str, figure: Figure, year: int, values: Sequence[int | None]
) -> Reading | None:
    """Read none, a half-year, minus the half-year, the year (any figure).

    The provider had the half-year and the year only: it worked the third
    quarter out as nine months minus the half-year with no nine months, and
    wrote the year into the fourth. The half-year is stored; the year is the
    year itself, and the second half is not worked out (8 of 8 read).
    """
    first, second, third, fourth = values
    if first is not None or second is None or third is None or fourth is None or second == 0:
        return None
    if not same(third, -second) or not same(fourth, year):
        return None
    return Reading(stored=(None, (_HALF, second), None, None))


def _dividends_first_quarter_copy(
    country: str, figure: Figure, year: int, values: Sequence[int | None]
) -> Reading | None:
    """Read dividends whose first quarter repeats the six months to date.

    The first two values both hold the half-year, and the last three add up
    to the year: the second is stored as six months, the first is a copy and
    is not stored (9 of 9 read).
    """
    if figure is not Figure.DIVIDENDS_PAID or None in values:
        return None
    first, second, third, fourth = (each for each in values if each is not None)
    if first == 0 or not same(first, second) or not same(second + third + fourth, year):
        return None
    return Reading(stored=(None, (_HALF, second), (_QUARTER, third), (_QUARTER, fourth)))


def _none_paid_in_empty_quarters(
    country: str, figure: Figure, year: int, values: Sequence[int | None]
) -> Reading | None:
    """Read empty quarters of dividends or share sales as none paid.

    When the quarters given add up to the year, nothing was paid in the empty
    ones (11 of 11 read): they are stored as zero, every quarter as three
    months. A lone value equal to the year is not of this shape.
    """
    if figure not in (Figure.DIVIDENDS_PAID, Figure.NET_SHARE_SALES):
        return None
    given = [each for each in values if each is not None]
    if len(given) == len(values) or len(given) < 2 or not same(sum(given), year):
        return None
    empty = frozenset(index for index, each in enumerate(values) if each is None)
    return Reading(
        stored=tuple((_QUARTER, 0 if each is None else each) for each in values),
        set_by_rule=empty,
    )


def _chinese_depreciation_half_year(
    country: str, figure: Figure, year: int, values: Sequence[int | None]
) -> Reading | None:
    """Read a Chinese depreciation whose first two quarters are equal as the half-year.

    Chinese quarterly reports print no depreciation; the half-year report
    does. The provider spreads the half-year over the first two quarters,
    split evenly or copied into both. A copy is larger than a third of the
    year, a half of a split is not. The half-year is stored as six months on
    the second quarter's date; nothing else of the year is, since the other
    quarters are the provider's own (13 of 13 read).
    """
    if country != CHINA or figure is not Figure.DEPRECIATION_AMORTIZATION:
        return None
    first, second = values[0], values[1]
    if first is None or second is None or first == 0 or not same(first, second):
        return None
    half = first + second if 3 * abs(first) < abs(year) else first
    return Reading(stored=(None, (_HALF, half), None, None))


def _chinese_capex_quarter_negative(
    country: str, figure: Figure, year: int, values: Sequence[int | None]
) -> Reading | None:
    """Read a Chinese capital expenditure quarter that the provider stored without its sign.

    A Chinese company reports its cash flows year to date, and a quarter is
    one year-to-date figure minus the one before. When the company revised
    the year to date down, the quarter is negative; the provider drops the
    sign. Only by turning that one quarter negative do the four add up to the
    year (8 of 8 read). A series that is another shape of step 1 first, the
    year written into the last value or a running total, is left alone.
    """
    if country != CHINA or figure is not Figure.CAPITAL_EXPENDITURE or None in values:
        return None
    known = [each for each in values if each is not None]
    if year <= 0 or any(each < 0 for each in known) or same(known[-1], year):
        return None
    if any(same(sum(known[index:]), year) for index in range(1, len(known) - 1)):
        return None
    total = sum(known)
    flips = [index for index, each in enumerate(known) if each > 0 and same(total - 2 * each, year)]
    if len(flips) != 1:
        return None
    (flip,) = flips
    return Reading(
        stored=tuple(
            (_QUARTER, -each if index == flip else each) for index, each in enumerate(known)
        ),
        set_by_rule=frozenset({flip}),
    )


# The rules on a figure's interim values, in the order they are tried. The
# half-year shape comes first: its values also add up to the year, which the
# empty-quarters rule would read otherwise.
type _SeriesRule = Callable[[str, Figure, int, Sequence[int | None]], Reading | None]
_SERIES_RULES: tuple[tuple[Check, _SeriesRule], ...] = (
    (Check.HALF_YEAR_AND_YEAR, _half_year_and_year),
    (Check.DIVIDENDS_FIRST_QUARTER_COPY, _dividends_first_quarter_copy),
    (Check.NONE_PAID_IN_EMPTY_QUARTERS, _none_paid_in_empty_quarters),
    (Check.CHINESE_DEPRECIATION_HALF_YEAR, _chinese_depreciation_half_year),
    (Check.CHINESE_CAPEX_QUARTER_NEGATIVE, _chinese_capex_quarter_negative),
)


def read_by_rule(
    country: str,
    figure: Figure,
    cadence: Cadence,
    year: int | None,
    values: Sequence[int | None],
) -> tuple[Check, Reading] | None:
    """Read a figure's interim values of a finished year by the first rule that fits.

    The caller offers only a figure whose values fit no build of ADR 0034. The
    rules read quarters, against a year that gives the figure and is not
    zero, and values of which at least one is not zero: a series made of
    zeros says nothing, and step 1 read none.

    Args:
        country: The country of the exchange the security's listing trades
            on (ISO 3166).
        figure: The figure.
        cadence: The cadence of the year's interim rows.
        year: The year's figure as reported, in whole units, or ``None``.
        values: The figure in each interim row of the year, oldest first, or
            ``None`` where a row does not give it.

    Returns:
        The rule and its reading, or ``None`` when no rule fits.
    """
    if cadence is not Cadence.QUARTERS or len(values) != cadence.per_year:
        return None
    if year is None or year == 0 or not any(values):
        return None
    for check, rule in _SERIES_RULES:
        reading = rule(country, figure, year, values)
        if reading is not None:
            return check, reading
    return None
