"""EODHD's financial statements: the yearly and interim rows of a saved fundamentals payload.

A payload holds a company's statements under ``Financials``: one section per
statement (``Income_Statement``, ``Cash_Flow``, ``Balance_Sheet``), each with
a ``currency_symbol`` and the lists ``yearly`` and ``quarterly``. A list is
an object keyed by the period's end date; one entry holds ``date``,
``filing_date``, ``currency_symbol`` and the figures, written as decimal
text (``"331839000000.00"``). Despite its name, the ``quarterly`` list holds
whatever interim rows EODHD has: quarters, half-years or year-to-date rows,
which it does not tell apart.

This module turns both lists into the common shape of
``pyvalue.providers.statements``, and it alone knows EODHD's field names.
Beside the stored figures it reads a few that the load uses for a check or a
rule and never stores, and the month ``General.FiscalYearEnd`` names as the
end of the company's fiscal year (ADR 0035).
It reports what the payload says and decides nothing: which rows are a
company's fiscal years, how long an interim row is, in which currency, and
what is wrong with them is decided by ``pyvalue.fundamentals`` (ADR 0029,
ADR 0030, ADR 0034).

The reader is strict about the shape, as the readers of the lists are
(ADR 0027): a value that is not what it should be stops the payload with a
message that names the field, instead of becoming a row that silently lacks
a figure. What is absent is simply absent: EODHD writes ``null`` for a
figure it does not have, an empty text for a missing currency label, and an
empty ``yearly`` list for a company it has no statements for. The shape was
checked against all 8,309 payloads saved on 2026-11-27, and the ``quarterly``
lists against all 8,374 payloads on 2026-11-30.

Author: Emre Tezel
"""

import json
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, InvalidOperation
from types import MappingProxyType

from pyvalue.providers.errors import ProviderError
from pyvalue.providers.statements import (
    FIGURES,
    OTHERS,
    Figure,
    Other,
    ReportedRow,
    ReportedStatements,
    Statement,
)

# The section of ``Financials`` each statement is in.
_SECTIONS: Mapping[Statement, str] = MappingProxyType(
    {
        Statement.INCOME: "Income_Statement",
        Statement.CASH_FLOW: "Cash_Flow",
        Statement.BALANCE_SHEET: "Balance_Sheet",
    }
)

# The field each figure is read from. Income tax is not here: it has two
# fields, read below.
_FIELDS: Mapping[Figure, str] = MappingProxyType(
    {
        Figure.REVENUE: "totalRevenue",
        Figure.COST_OF_REVENUE: "costOfRevenue",
        Figure.GROSS_PROFIT: "grossProfit",
        # ``operatingIncome`` is the reported operating profit. EODHD's
        # ``ebit`` is another measure: the two are equal on a quarter of the
        # rows that have both (ADR 0029).
        Figure.OPERATING_INCOME: "operatingIncome",
        Figure.PRETAX_INCOME: "incomeBeforeTax",
        Figure.NET_INCOME: "netIncome",
        Figure.INTEREST_EXPENSE: "interestExpense",
        Figure.OPERATING_CASH_FLOW: "totalCashFromOperatingActivities",
        Figure.CAPITAL_EXPENDITURE: "capitalExpenditures",
        Figure.DEPRECIATION_AMORTIZATION: "depreciation",
        Figure.DIVIDENDS_PAID: "dividendsPaid",
        Figure.NET_SHARE_SALES: "salePurchaseOfStock",
        Figure.TOTAL_ASSETS: "totalAssets",
        Figure.TOTAL_LIABILITIES: "totalLiab",
        Figure.EQUITY: "totalStockholderEquity",
        Figure.MINORITY_INTEREST: "noncontrollingInterestInConsolidatedEntity",
        Figure.CASH: "cash",
        Figure.SHORT_TERM_INVESTMENTS: "shortTermInvestments",
        Figure.CASH_AND_SHORT_TERM_INVESTMENTS: "cashAndShortTermInvestments",
        Figure.SHORT_TERM_DEBT: "shortTermDebt",
        Figure.LONG_TERM_DEBT: "longTermDebt",
        Figure.TOTAL_DEBT_STATED: "shortLongTermDebtTotal",
        Figure.LEASE_OBLIGATIONS: "capitalLeaseObligations",
        Figure.CURRENT_ASSETS: "totalCurrentAssets",
        Figure.CURRENT_LIABILITIES: "totalCurrentLiabilities",
        Figure.NONCURRENT_LIABILITIES: "nonCurrentLiabilitiesTotal",
        Figure.SHARES_OUTSTANDING: "commonStockSharesOutstanding",
    }
)

# EODHD gives income tax twice, as two names for one fact. They differ on a
# tenth of the rows that have both, and where they do, the first is nearer to
# pre-tax income minus net income on 70% of them. So it is read first, and
# the second only where the first is missing (ADR 0029).
_TAX_FIELDS: tuple[str, str] = ("incomeTaxExpense", "taxProvision")

# The field each other figure is read from: figures read for a check or a
# rule of the load and never stored (ADR 0030, ADR 0035).
_OTHER_FIELDS: Mapping[Other, str] = MappingProxyType(
    {
        # The provider's own total of the right-hand side of the balance sheet.
        Other.LIABILITIES_AND_EQUITY: "liabilitiesAndStockholdersEquity",
        # "Short/current long-term debt": the borrowings due within a year.
        # EODHD's ``shortTermDebt`` sometimes has the current deferred revenue
        # subtracted from it, and this field has not (ADR 0035).
        Other.SHORT_TERM_BORROWINGS: "shortLongTermDebt",
        Other.CURRENT_DEFERRED_REVENUE: "currentDeferredRevenue",
        # In Korean quarters ``operatingIncome`` is sometimes gross profit,
        # while ``ebit`` holds the reported operating profit (ADR 0035).
        Other.EBIT: "ebit",
        Other.OPERATING_EXPENSES: "totalOperatingExpenses",
    }
)

# The months as ``General.FiscalYearEnd`` names them, in English. Every one of
# the 8,374 payloads saved on 2026-11-30 gives one of these names or nothing.
# Spelled out, not taken from ``calendar``, whose names follow the locale.
_MONTHS: Mapping[str, int] = MappingProxyType(
    {
        name: number
        for number, name in enumerate(
            (
                "January",
                "February",
                "March",
                "April",
                "May",
                "June",
                "July",
                "August",
                "September",
                "October",
                "November",
                "December",
            ),
            start=1,
        )
    }
)

_WHAT: str = "an EODHD fundamentals payload"


def _text(value: object, where: str) -> str | None:
    """Read a text field that may be absent: ``null`` and an empty text are."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ProviderError(f"{where} is not a text")
    text = value.strip()
    return text or None


def _amount(value: object, where: str) -> Decimal | None:
    """Read an amount exactly, as EODHD writes it.

    EODHD writes amounts as decimal text. A plain JSON number is read too,
    and exactly: the payload is parsed with every fraction as a decimal.
    """
    if value is None or value == "":
        return None
    # A bool is an int to Python, and never an amount.
    if isinstance(value, bool) or not isinstance(value, str | int | Decimal):
        raise ProviderError(f"{where} is not an amount")
    try:
        amount = Decimal(value)
    except InvalidOperation as error:
        raise ProviderError(f"{where} is not an amount: {str(value)[:40]!r}") from error
    if not amount.is_finite():
        raise ProviderError(f"{where} is not a finite amount")
    return amount


def _date(value: object, where: str) -> date:
    """Read a date written as ``YYYY-MM-DD``, and nothing else."""
    if isinstance(value, str):
        try:
            day = date.fromisoformat(value)
        except ValueError:
            pass
        else:
            # fromisoformat also takes ``20251231``; the payload never does.
            if day.isoformat() == value:
                return day
    raise ProviderError(f"{where} is not a date written as YYYY-MM-DD")


def _object(value: object, where: str) -> dict[str, object]:
    """Return a JSON object, or say that the value is not one."""
    if not isinstance(value, dict):
        raise ProviderError(f"{where} is not an object")
    return value


def _row(statement: Statement, entry: dict[str, object], where: str) -> ReportedRow:
    """Read one entry of a yearly or interim list."""
    figures: dict[Figure, Decimal] = {}
    for figure in FIGURES[statement]:
        # Income tax has no single field: the first of its two that is given.
        fields = _TAX_FIELDS if figure is Figure.INCOME_TAX else (_FIELDS[figure],)
        for field in fields:
            amount = _amount(entry.get(field), f"{where} {field}")
            if amount is not None:
                figures[figure] = amount
                break
    other: dict[Other, Decimal] = {}
    for each in OTHERS[statement]:
        field = _OTHER_FIELDS[each]
        amount = _amount(entry.get(field), f"{where} {field}")
        if amount is not None:
            other[each] = amount
    return ReportedRow(
        statement=statement,
        period_end=_date(entry.get("date"), f"{where} date"),
        currency=_text(entry.get("currency_symbol"), f"{where} currency_symbol"),
        figures=MappingProxyType(figures),
        other=MappingProxyType(other),
    )


def _month(value: object, where: str) -> int | None:
    """Read the month a fiscal year ends in, written as its English name."""
    name = _text(value, where)
    if name is None:
        return None
    if name not in _MONTHS:
        raise ProviderError(f"{where} is not the name of a month: {name[:20]!r}")
    return _MONTHS[name]


def _list(
    statement: Statement, section: dict[str, object], key: str, where: str
) -> list[ReportedRow]:
    """Read one list of a statement's section, ``yearly`` or ``quarterly``, oldest first.

    Args:
        statement: The statement the section is of.
        section: The section.
        key: Which list to read.
        where: The section's place, for a message.

    Returns:
        The list's rows, by date. A list that is not there gives none.

    Raises:
        ProviderError: If the list or an entry is not an object, a value is
            not of its kind, or two entries have the same date.
    """
    entries = section.get(key)
    if entries is None:
        return []
    entries = _object(entries, f"{where}.{key}")
    read = sorted(
        (
            _row(statement, _object(entry, place), place)
            for name, entry in entries.items()
            for place in (f"{where}.{key} {name}",)
        ),
        key=lambda row: row.period_end,
    )
    for earlier, later in zip(read, read[1:], strict=False):
        if earlier.period_end == later.period_end:
            raise ProviderError(f"{where}.{key} has two rows for {later.period_end.isoformat()}")
    return read


def read_statements(body: bytes, source: str) -> ReportedStatements:
    """Read the statements of one saved fundamentals payload.

    Args:
        body: The payload as it was saved, unpacked.
        source: What to call it in a message, such as its file name.

    Returns:
        The payload's ISIN, the month its fiscal year ends in, each
        statement's own currency label, and every yearly and every interim
        row of the three statements, each ordered by statement and date. A
        payload without statements gives no rows.

    Raises:
        ProviderError: If the payload is not JSON, or a section, an entry, a
            date, a currency label, an amount or the month of the fiscal year
            end is not of its expected kind, or a list of a statement has two
            rows for one date.
    """
    try:
        # Every fraction as an exact decimal: an amount must never pass
        # through a binary floating-point number.
        document: object = json.loads(body, parse_float=Decimal)
    except ValueError as error:
        # The parser's message gives a position, never the content.
        raise ProviderError(f"{source} is not {_WHAT}: {error}") from error
    payload = _object(document, f"{source} is not {_WHAT}: the payload")
    general = _object(payload.get("General"), f"{source}: General")
    isin = _text(general.get("ISIN"), f"{source}: General.ISIN")
    fiscal_year_end_month = _month(general.get("FiscalYearEnd"), f"{source}: General.FiscalYearEnd")

    statement_currency: dict[Statement, str | None] = dict.fromkeys(Statement)
    yearly: list[ReportedRow] = []
    interim: list[ReportedRow] = []
    financials = payload.get("Financials")
    if financials is not None:
        financials = _object(financials, f"{source}: Financials")
        for statement, name in _SECTIONS.items():
            if financials.get(name) is None:
                continue
            where = f"{source}: {name}"
            section = _object(financials[name], where)
            statement_currency[statement] = _text(
                section.get("currency_symbol"), f"{where}.currency_symbol"
            )
            yearly.extend(_list(statement, section, "yearly", where))
            interim.extend(_list(statement, section, "quarterly", where))
    return ReportedStatements(
        isin=isin,
        statement_currency=MappingProxyType(statement_currency),
        yearly=tuple(yearly),
        interim=tuple(interim),
        fiscal_year_end_month=fiscal_year_end_month,
    )
