"""The rows the statements load stores, and the checks every one of them goes through.

A fiscal year's row and an interim row are stored in the same tables
(ADR 0029, ADR 0034) and checked by the same rules (ADR 0030): a figure that
cannot be true is emptied, and an odd row is stored with a warning. Those
rules live here once, as functions, so that ``yearly`` and ``interim`` cannot
drift apart. What only one kind of row has stays with it: the scale checks
compare fiscal years, and the proof against the year is the interim rows'.

The module is pure: it reads no file, no database and no clock.

Author: Emre Tezel
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

from pyvalue.fundamentals.checks import (
    Check,
    Finding,
    balance_sides_differ,
    gross_profit_mismatch,
    is_absurd,
    is_impossible,
    is_placeholder_capex,
    is_zero_interest_with_debt,
)
from pyvalue.providers.eodhd import currency_of
from pyvalue.providers.statements import Figure, ReportedRow, Statement

# The length of a fiscal year's income and cash-flow rows.
YEAR_MONTHS: int = 12

# The statements whose rows cover a period, and so need a length.
FLOWS: frozenset[Statement] = frozenset({Statement.INCOME, Statement.CASH_FLOW})

_ONE: Decimal = Decimal(1)


@dataclass(frozen=True, slots=True)
class Period:
    """A date a company's statements are drawn up to, with their currency.

    Attributes:
        period_end: The date.
        currency: The currency of every statement of the date.
        fiscal_year_end: Whether the date ends one of the company's fiscal
            years; otherwise it ends a quarter or a half-year (ADR 0034).
    """

    period_end: date
    currency: str
    fiscal_year_end: bool


@dataclass(frozen=True, slots=True)
class FlowRow:
    """An income or cash-flow statement to store: it covers a period.

    Attributes:
        statement: ``Statement.INCOME`` or ``Statement.CASH_FLOW``.
        period_end: The last day of the period.
        months: How many months the row covers: 12 for a fiscal year, 3, 6
            or 9 for an interim row.
        figures: The figures, in whole units of the period's currency. A
            figure not reported, or emptied by a check, is absent.
    """

    statement: Statement
    period_end: date
    months: int
    figures: Mapping[Figure, int]


@dataclass(frozen=True, slots=True)
class BalanceSheetRow:
    """A balance sheet to store: a snapshot, so it has no length.

    Attributes:
        period_end: The day of the snapshot.
        figures: The figures, in whole units of the period's currency. A
            figure not reported, or emptied by a check, is absent.
    """

    period_end: date
    figures: Mapping[Figure, int]

    @property
    def statement(self) -> Statement:
        """The statement the row is of: always the balance sheet."""
        return Statement.BALANCE_SHEET


# One row to store.
type StatementRow = FlowRow | BalanceSheetRow


def row_order(row: StatementRow) -> tuple[date, int, int]:
    """Return the key that orders stored rows: by date, statement and length."""
    months = row.months if isinstance(row, FlowRow) else 0
    return row.period_end, list(Statement).index(row.statement), months


@dataclass(frozen=True, slots=True)
class Place:
    """Where a row to store is: what a finding about it names.

    Attributes:
        isin: The security whose payload is read.
        statement: The row's statement.
        period_end: The row's date.
        months: The row's length, or ``None`` for a balance sheet.
    """

    isin: str
    statement: Statement
    period_end: date
    months: int | None

    def finding(self, check: Check, detail: str, figure: Figure | None = None) -> Finding:
        """Return a finding about this row."""
        return Finding(
            isin=self.isin,
            check=check,
            statement=self.statement,
            period_end=self.period_end,
            months=self.months,
            figure=figure,
            detail=detail,
        )


def whole(amount: Decimal) -> int:
    """Round an amount to a whole unit, a half to the even one (ADR 0029)."""
    return int(amount.quantize(_ONE, rounding=ROUND_HALF_EVEN))


def rounded(row: ReportedRow) -> dict[Figure, int]:
    """Return a reported row's figures in whole units."""
    return {figure: whole(amount) for figure, amount in row.figures.items()}


def holds_nothing(row: ReportedRow) -> bool:
    """Say whether a reported interim row holds nothing to read.

    It holds nothing when it has no figure, or none but a capital expenditure
    of zero beside no operating cash flow: the provider's placeholder of
    ADR 0030. The provider fills the quarter ends between BHP's halves with
    such rows, so their dates are not counted (ADR 0034).
    """
    figures = rounded(row)
    if row.statement is Statement.CASH_FLOW and is_placeholder_capex(figures):
        del figures[Figure.CAPITAL_EXPENDITURE]
    return not figures


def clean_figures(
    place: Place, figures: Mapping[Figure, int], fixed: frozenset[Figure] = frozenset()
) -> tuple[dict[Figure, int], list[Finding]]:
    """Empty the figures of a row that cannot be true, and report each (ADR 0030).

    Args:
        place: The row.
        figures: Its figures, in whole units.
        fixed: The figures whose value a rule or a correction set against
            what the provider reports, such as a sign a rule restored or a
            value read in the company's report. A check never undoes a rule
            or a correction (ADR 0035, ADR 0036), so these are not emptied;
            the schema allows every value a rule or a correction sets.

    Returns:
        The figures that are kept, and a finding for each that is not.
    """
    kept: dict[Figure, int] = {}
    found: list[Finding] = []
    for figure, amount in figures.items():
        if figure in fixed:
            kept[figure] = amount
        elif is_absurd(amount):
            found.append(place.finding(Check.ABSURD_VALUE, str(amount), figure))
        elif is_impossible(figure, amount):
            found.append(place.finding(Check.IMPOSSIBLE_NEGATIVE, str(amount), figure))
        else:
            kept[figure] = amount
    if (
        place.statement is Statement.CASH_FLOW
        and Figure.CAPITAL_EXPENDITURE not in fixed
        and is_placeholder_capex(kept)
    ):
        del kept[Figure.CAPITAL_EXPENDITURE]
        found.append(
            place.finding(
                Check.PLACEHOLDER_CAPEX,
                "capital expenditure 0 in a row without operating cash flow",
                Figure.CAPITAL_EXPENDITURE,
            )
        )
    return kept, found


def figure_warnings(
    place: Place,
    figures: Mapping[Figure, int],
    liabilities_and_equity: int | None,
    balance_sheet: Mapping[Figure, int],
) -> list[Finding]:
    """Report what is odd about the figures of a row that is stored (ADR 0030).

    Args:
        place: The row.
        figures: The figures that are stored.
        liabilities_and_equity: On a balance sheet, the provider's own total
            of liabilities and equity, in whole units, or ``None``.
        balance_sheet: The figures of the balance sheet of the same date, as
            reported, or an empty mapping when there is none. An income
            statement's zero interest is judged against its debt.
    """
    found: list[Finding] = []
    if place.statement is Statement.INCOME and is_zero_interest_with_debt(figures, balance_sheet):
        found.append(
            place.finding(
                Check.ZERO_INTEREST_WITH_DEBT,
                "interest expense 0 with debt on the balance sheet",
                Figure.INTEREST_EXPENSE,
            )
        )
    if place.statement is Statement.INCOME and gross_profit_mismatch(figures):
        found.append(
            place.finding(
                Check.GROSS_PROFIT_MISMATCH,
                f"revenue {figures[Figure.REVENUE]} minus cost of revenue "
                f"{figures[Figure.COST_OF_REVENUE]}, gross profit {figures[Figure.GROSS_PROFIT]}",
                Figure.GROSS_PROFIT,
            )
        )
    if place.statement is Statement.BALANCE_SHEET:
        total = figures.get(Figure.TOTAL_ASSETS)
        if balance_sides_differ(total, liabilities_and_equity):
            found.append(
                place.finding(
                    Check.BALANCE_SIDES_DIFFER,
                    f"total assets {total}, liabilities and equity {liabilities_and_equity}",
                    Figure.TOTAL_ASSETS,
                )
            )
    return found


def sub_unit_warning(place: Place, label: str | None) -> Finding | None:
    """Report a row labelled with a sub-unit, read as its currency (ADR 0029).

    Args:
        place: The reported row.
        label: Its currency label, as the provider gives it.

    Returns:
        The finding, or ``None`` when the label is a currency or absent.
    """
    if label is None or currency_of(label) == label:
        return None
    return place.finding(
        Check.SUB_UNIT_LABEL,
        f"labelled {label}, read as {currency_of(label)} with the amounts unchanged",
    )
