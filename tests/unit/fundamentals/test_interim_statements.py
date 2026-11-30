"""Tests for ``pyvalue.fundamentals.interim``: a payload's interim rows, read against its years.

Each test builds a company with fiscal years 2023 to 2025 (2023 is the oldest,
so not proven) and interim rows in EODHD's shape, and reads it through
``company_statements``, as the load does (ADR 0034).

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal

from pyvalue.fundamentals.checks import Check, Finding
from pyvalue.fundamentals.rows import BalanceSheetRow, FlowRow, Period
from pyvalue.fundamentals.statements import CompanyStatements, Payload, company_statements
from pyvalue.providers.statements import (
    Figure,
    Other,
    ReportedRow,
    ReportedStatements,
    Statement,
)

_ISIN: str = "US0000000001"
_INCOME, _CASH, _BALANCE = Statement.INCOME, Statement.CASH_FLOW, Statement.BALANCE_SHEET
_QUARTER_ENDS: tuple[str, ...] = ("03-31", "06-30", "09-30", "12-31")


def _row(
    statement: Statement,
    day: str,
    currency: str | None = "USD",
    liabilities_and_equity: int | None = None,
    **figures: int,
) -> ReportedRow:
    """Return one reported row; a figure is named by its column."""
    return ReportedRow(
        statement=statement,
        period_end=date.fromisoformat(day),
        currency=currency,
        figures={Figure(name): Decimal(value) for name, value in figures.items()},
        other=(
            {}
            if liabilities_and_equity is None
            else {Other.LIABILITIES_AND_EQUITY: Decimal(liabilities_and_equity)}
        ),
    )


def _years(**changes: Mapping[str, int]) -> list[ReportedRow]:
    """Return the fiscal years 2023 to 2025 of the three statements.

    Each income statement has revenue 1,000 and net income 100, each cash flow
    operating cash flow 200, each balance sheet total assets 5,000. A keyword
    ``income_2025`` and the like replaces a row's figures.
    """
    plain = {
        _INCOME: {"revenue": 1000, "net_income": 100},
        _CASH: {"operating_cash_flow": 200},
        _BALANCE: {"total_assets": 5000},
    }
    rows: list[ReportedRow] = []
    for year in (2023, 2024, 2025):
        for statement, figures in plain.items():
            key = f"{statement.value.split('_')[0]}_{year}"
            rows.append(_row(statement, f"{year}-12-31", "USD", None, **changes.get(key, figures)))
    return rows


def _quarters(
    statement: Statement, year: int = 2025, currency: str | None = "USD", **series: Sequence[int]
) -> list[ReportedRow]:
    """Return a year's four quarterly rows of one statement, each figure given as four values."""
    return [
        _row(
            statement,
            f"{year}-{end}",
            currency,
            **{name: values[index] for name, values in series.items()},
        )
        for index, end in enumerate(_QUARTER_ENDS)
    ]


def _read(yearly: list[ReportedRow], interim: list[ReportedRow]) -> CompanyStatements:
    """Return what is stored for a company with one payload of these rows."""

    def order(row: ReportedRow) -> tuple[int, date]:
        return list(Statement).index(row.statement), row.period_end

    reported = ReportedStatements(
        isin=None,
        statement_currency=dict.fromkeys(Statement),
        yearly=tuple(sorted(yearly, key=order)),
        interim=tuple(sorted(interim, key=order)),
    )
    return company_statements(
        [Payload(isin=_ISIN, preferred=False, country="US", reported=reported)]
    )


def _interim_rows(result: CompanyStatements) -> list[tuple[str, str, int | None, dict[str, int]]]:
    """Return the interim rows stored: statement, date, length and figures by column."""
    year_ends = {period.period_end for period in result.periods if period.fiscal_year_end}
    found: list[tuple[str, str, int | None, dict[str, int]]] = []
    for row in result.rows:
        figures = {figure.value: amount for figure, amount in row.figures.items()}
        if isinstance(row, FlowRow) and row.months != 12:
            found.append((row.statement.value, row.period_end.isoformat(), row.months, figures))
        elif isinstance(row, BalanceSheetRow) and row.period_end not in year_ends:
            found.append((row.statement.value, row.period_end.isoformat(), None, figures))
    return found


def _interim_findings(result: CompanyStatements) -> list[Finding]:
    """Return the findings that are not about the oldest year's unproven length."""
    return [each for each in result.findings if each.check is not Check.LENGTH_NOT_PROVEN]


def test_quarters_that_add_up_are_stored_as_three_month_rows_on_interim_periods() -> None:
    """The last quarter sits on the year end; the others get periods of their own."""
    result = _read(_years(), _quarters(_INCOME, revenue=[240, 250, 245, 265]))

    assert _interim_rows(result) == [
        ("income_statement", "2025-03-31", 3, {"revenue": 240}),
        ("income_statement", "2025-06-30", 3, {"revenue": 250}),
        ("income_statement", "2025-09-30", 3, {"revenue": 245}),
        ("income_statement", "2025-12-31", 3, {"revenue": 265}),
    ]
    assert [period for period in result.periods if not period.fiscal_year_end] == [
        Period(date(2025, month, day), "USD", fiscal_year_end=False)
        for month, day in ((3, 31), (6, 30), (9, 30))
    ]
    assert _interim_findings(result) == []


def test_a_figure_that_does_not_add_up_is_kept_by_its_statements_build_with_a_warning() -> None:
    """A mismatch does not say whether the quarters or the year are wrong (ADR 0034)."""
    interim = _quarters(_INCOME, revenue=[250, 250, 250, 250], net_income=[30, 25, 25, 25])

    result = _read(_years(), interim)

    assert [row[3] for row in _interim_rows(result)] == [
        {"revenue": 250, "net_income": 30},
        *[{"revenue": 250, "net_income": 25}] * 3,
    ]
    assert _interim_findings(result) == [
        Finding(
            isin=_ISIN,
            check=Check.INTERIM_DOES_NOT_ADD_UP,
            statement=_INCOME,
            period_end=date(2025, 12, 31),
            figure=Figure.NET_INCOME,
            detail="the interim values 30, 25, 25, 25 add up to 105; the year is 100",
        )
    ]


def test_a_figure_missing_from_the_year_or_a_row_is_kept_with_a_warning() -> None:
    """Nothing can be proven for it, but the rows' length is known from revenue."""
    interim = _quarters(_INCOME, revenue=[250] * 4, net_income=[25] * 4)
    interim[1] = _row(_INCOME, "2025-06-30", revenue=250)
    interim += _quarters(_CASH, operating_cash_flow=[50] * 4, dividends_paid=[1] * 4)

    result = _read(_years(), interim)

    details = {each.figure: each.detail for each in _interim_findings(result)}
    assert details == {
        Figure.NET_INCOME: "the interim values 25, none, 25, 25; the year is 100",
        Figure.DIVIDENDS_PAID: "the interim values 1, 1, 1, 1 add up to 4; the year gives none",
    }
    assert ("income_statement", "2025-06-30", 3, {"revenue": 250}) in _interim_rows(result)


def test_when_no_figure_adds_up_the_length_is_not_known_and_the_rows_are_left_out() -> None:
    """Neither quarters, nor a year to date, nor halves: what a row covers cannot be told."""
    result = _read(_years(), _quarters(_INCOME, revenue=[100, 100, 100, 100]))

    assert _interim_rows(result) == []
    assert [(each.check, each.period_end) for each in _interim_findings(result)] == [
        (Check.INTERIM_LENGTH_UNKNOWN, date(2025, 12, 31))
    ]


def test_irregular_dates_leave_the_years_rows_of_that_statement_out() -> None:
    """A quarter missing: the cash flow is left out, the income statement is read."""
    cash = _quarters(_CASH, operating_cash_flow=[50, 50, 50, 50])
    del cash[1]

    result = _read(_years(), [*_quarters(_INCOME, revenue=[250] * 4), *cash])

    assert {row[0] for row in _interim_rows(result)} == {"income_statement"}
    (finding,) = _interim_findings(result)
    assert (finding.check, finding.statement, finding.period_end) == (
        Check.INTERIM_DATES_IRREGULAR,
        _CASH,
        date(2025, 12, 31),
    )
    assert "2025-03-31, 2025-09-30, 2025-12-31" in finding.detail


def test_a_year_to_date_cash_flow_is_stored_as_three_six_and_nine_months() -> None:
    """The last row is the year itself and is not stored again."""
    result = _read(_years(), _quarters(_CASH, operating_cash_flow=[40, 90, 150, 200]))

    assert _interim_rows(result) == [
        ("cash_flow_statement", "2025-03-31", 3, {"operating_cash_flow": 40}),
        ("cash_flow_statement", "2025-06-30", 6, {"operating_cash_flow": 90}),
        ("cash_flow_statement", "2025-09-30", 9, {"operating_cash_flow": 150}),
    ]


def test_quarters_with_the_year_in_the_last_row_are_not_read_as_year_to_date() -> None:
    """They fall on the way: stored as quarters, with a warning (SHE 000975's dividends)."""
    yearly = _years(cash_2025={"operating_cash_flow": 200, "dividends_paid": 1013})
    interim = _quarters(_CASH, operating_cash_flow=[50] * 4, dividends_paid=[8, 1022, 27, 1013])

    result = _read(yearly, interim)

    assert {row[2] for row in _interim_rows(result)} == {3}
    assert [each.figure for each in _interim_findings(result)] == [Figure.DIVIDENDS_PAID]


def test_rows_without_a_figure_between_a_half_year_reporters_halves_are_not_dates() -> None:
    """BHP: the provider writes empty rows on the quarter ends between the halves."""
    interim = [
        _row(_INCOME, "2025-03-31"),
        _row(_INCOME, "2025-06-30", revenue=450),
        _row(_INCOME, "2025-09-30"),
        _row(_INCOME, "2025-12-31", revenue=550),
    ]

    result = _read(_years(), interim)

    assert _interim_rows(result) == [
        ("income_statement", "2025-06-30", 6, {"revenue": 450}),
        ("income_statement", "2025-12-31", 6, {"revenue": 550}),
    ]
    assert _interim_findings(result) == []


def test_rows_with_nothing_but_a_placeholder_capex_are_not_dates_either() -> None:
    """BHP's cash flow: the rows between its halves hold a capital expenditure of 0 only."""
    interim = [
        _row(_CASH, "2025-03-31", capital_expenditure=0),
        _row(_CASH, "2025-06-30", operating_cash_flow=90, capital_expenditure=4),
        _row(_CASH, "2025-09-30", capital_expenditure=0),
        _row(_CASH, "2025-12-31", operating_cash_flow=110, capital_expenditure=5),
    ]

    result = _read(_years(), interim)

    assert [row[1:3] for row in _interim_rows(result)] == [("2025-06-30", 6), ("2025-12-31", 6)]
    assert [each.check for each in _interim_findings(result)] == [Check.INTERIM_DOES_NOT_ADD_UP]


def test_halves_inside_quarters_are_stored_as_two_half_years() -> None:
    """BAMNB.AS: the first and third rows are made up and are not stored."""
    yearly = _years(income_2025={"revenue": 6270, "net_income": 100})

    result = _read(yearly, _quarters(_INCOME, revenue=[1484, 2969, 1651, 3302]))

    assert _interim_rows(result) == [
        ("income_statement", "2025-06-30", 6, {"revenue": 2969}),
        ("income_statement", "2025-12-31", 6, {"revenue": 3302}),
    ]
    assert [period.period_end for period in result.periods if not period.fiscal_year_end] == [
        date(2025, 6, 30)
    ]


def test_a_half_year_reporters_own_halves_are_six_month_rows() -> None:
    """Two rows, six months apart, ending on the year end."""
    interim = [_row(_INCOME, "2025-06-30", revenue=450), _row(_INCOME, "2025-12-31", revenue=550)]

    result = _read(_years(), interim)

    assert _interim_rows(result) == [
        ("income_statement", "2025-06-30", 6, {"revenue": 450}),
        ("income_statement", "2025-12-31", 6, {"revenue": 550}),
    ]


def test_one_date_can_hold_a_three_month_and_a_six_month_row() -> None:
    """Operating cash flow by quarter beside depreciation to date: each figure keeps its build."""
    yearly = _years(
        cash_2025={
            "operating_cash_flow": 200,
            "depreciation_amortization": 80,
            "capital_expenditure": 20,
        }
    )
    interim = _quarters(
        _CASH,
        operating_cash_flow=[50, 50, 50, 50],
        depreciation_amortization=[20, 40, 60, 80],
        capital_expenditure=[5, 5, 5, 5],
    )

    result = _read(yearly, interim)

    assert [row for row in _interim_rows(result) if row[1] == "2025-06-30"] == [
        (
            "cash_flow_statement",
            "2025-06-30",
            3,
            {"operating_cash_flow": 50, "capital_expenditure": 5},
        ),
        ("cash_flow_statement", "2025-06-30", 6, {"depreciation_amortization": 40}),
    ]
    assert _interim_findings(result) == []


def test_the_running_year_is_read_the_way_the_latest_year_was() -> None:
    """Quarters stay quarters, a year to date stays one, and nothing is reported twice."""
    yearly = _years(cash_2025={"operating_cash_flow": 200, "depreciation_amortization": 80})
    interim = [
        *_quarters(_INCOME, revenue=[250] * 4, net_income=[30, 25, 25, 25]),
        *_quarters(_CASH, operating_cash_flow=[50] * 4, depreciation_amortization=[20, 40, 60, 80]),
        *_quarters(_INCOME, 2026, revenue=[260, 270, 280, 0], net_income=[26, 27, 28, 0])[:3],
        *_quarters(
            _CASH, 2026, operating_cash_flow=[60, 0, 0, 0], depreciation_amortization=[21, 0, 0, 0]
        )[:1],
    ]

    result = _read(yearly, interim)

    running = [row for row in _interim_rows(result) if row[1] >= "2026"]
    assert running == [
        ("income_statement", "2026-03-31", 3, {"revenue": 260, "net_income": 26}),
        (
            "cash_flow_statement",
            "2026-03-31",
            3,
            {"operating_cash_flow": 60, "depreciation_amortization": 21},
        ),
        ("income_statement", "2026-06-30", 3, {"revenue": 270, "net_income": 27}),
        ("income_statement", "2026-09-30", 3, {"revenue": 280, "net_income": 28}),
    ]
    assert [each.period_end for each in _interim_findings(result)] == [date(2025, 12, 31)]


def test_running_rows_that_do_not_go_on_with_the_latest_year_are_left_out() -> None:
    """A lone row nine months after the year end, as in the sample payloads."""
    interim = [*_quarters(_INCOME, revenue=[250] * 4), _row(_INCOME, "2026-09-30", revenue=300)]

    result = _read(_years(), interim)

    assert all(row[1] < "2026" for row in _interim_rows(result))
    (finding,) = _interim_findings(result)
    assert (finding.check, finding.period_end) == (
        Check.INTERIM_DATES_IRREGULAR,
        date(2026, 9, 30),
    )


def test_running_rows_after_a_year_without_interim_rows_have_nothing_to_go_on_with() -> None:
    """The latest year was reported yearly only: no cadence, no length."""
    result = _read(_years(), [_row(_INCOME, "2026-03-31", revenue=300)])

    assert _interim_rows(result) == []
    assert [each.check for each in _interim_findings(result)] == [Check.INTERIM_DATES_IRREGULAR]


def test_running_rows_after_a_year_left_out_are_left_out_without_a_second_finding() -> None:
    """The latest year's finding already says why."""
    interim = [*_quarters(_INCOME, revenue=[100] * 4), _row(_INCOME, "2026-03-31", revenue=300)]

    result = _read(_years(), interim)

    assert _interim_rows(result) == []
    assert [each.check for each in _interim_findings(result)] == [Check.INTERIM_LENGTH_UNKNOWN]


def test_interim_balance_sheets_are_stored_and_a_year_end_keeps_its_yearly_one() -> None:
    """A snapshot needs no length: only its date has to fit the year's grid."""
    interim = [
        *_quarters(_BALANCE, total_assets=[5100, 5200, 5300, 9999]),
        _row(_BALANCE, "2026-03-31", total_assets=5400),
    ]

    result = _read(_years(), interim)

    assert _interim_rows(result) == [
        ("balance_sheet", "2025-03-31", None, {"total_assets": 5100}),
        ("balance_sheet", "2025-06-30", None, {"total_assets": 5200}),
        ("balance_sheet", "2025-09-30", None, {"total_assets": 5300}),
        ("balance_sheet", "2026-03-31", None, {"total_assets": 5400}),
    ]
    year_end = [
        row
        for row in result.rows
        if isinstance(row, BalanceSheetRow)
        and row.period_end.year == 2025
        and row.period_end.month == 12
    ]
    assert [dict(row.figures) for row in year_end] == [{Figure.TOTAL_ASSETS: 5000}]


def test_a_balance_sheet_year_needs_no_interim_row_on_its_year_end() -> None:
    """The yearly balance sheet stands on that date; the provider's copy may be empty or absent."""
    interim = [
        *_quarters(_BALANCE, total_assets=[5100, 5200, 5300, 0])[:3],
        _row(_BALANCE, "2025-12-31"),
    ]

    result = _read(_years(), interim)

    assert [row[1] for row in _interim_rows(result)] == ["2025-03-31", "2025-06-30", "2025-09-30"]
    assert _interim_findings(result) == []


def test_a_row_without_a_label_takes_its_years_currency() -> None:
    """6% of interim rows carry no label."""
    result = _read(_years(), _quarters(_INCOME, currency=None, revenue=[250] * 4))

    assert {period.currency for period in result.periods} == {"USD"}
    assert len(_interim_rows(result)) == 4


def test_a_row_in_another_currency_leaves_the_years_rows_out() -> None:
    """Nothing is converted, and a year in two currencies cannot be read."""
    interim = _quarters(_INCOME, revenue=[250] * 4)
    interim[2] = _row(_INCOME, "2025-09-30", "EUR", revenue=250)

    result = _read(_years(), interim)

    assert _interim_rows(result) == []
    (finding,) = _interim_findings(result)
    assert (finding.check, finding.period_end) == (Check.CURRENCIES_DIFFER, date(2025, 9, 30))


def test_a_label_that_is_not_a_currency_leaves_the_years_rows_out() -> None:
    """As for a fiscal year."""
    interim = _quarters(_INCOME, revenue=[250] * 4)
    interim[0] = _row(_INCOME, "2025-03-31", "XX1", revenue=250)

    result = _read(_years(), interim)

    assert [each.check for each in _interim_findings(result)] == [Check.NO_CURRENCY]


def test_a_sub_unit_label_is_reported_once_per_reported_row_without_a_length() -> None:
    """A pence label on a pound amount, as on the yearly rows of 15 payloads."""
    yearly = [
        _row(
            row.statement,
            row.period_end.isoformat(),
            "GBP",
            **{figure.value: int(amount) for figure, amount in row.figures.items()},
        )
        for row in _years()
    ]
    interim = _quarters(_INCOME, currency="GBX", revenue=[250] * 4)

    result = _read(yearly, interim)

    found = [each for each in _interim_findings(result) if each.check is Check.SUB_UNIT_LABEL]
    assert [(str(each.period_end), each.months) for each in found] == [
        ("2025-03-31", None),
        ("2025-06-30", None),
        ("2025-09-30", None),
        ("2025-12-31", None),
    ]


def test_zero_interest_is_judged_against_the_balance_sheet_of_the_same_date() -> None:
    """An interim balance sheet for a quarter, the yearly one on the year end."""
    yearly = _years(
        income_2025={"revenue": 1000, "net_income": 100, "interest_expense": 0},
        balance_2025={"total_assets": 5000, "long_term_debt": 700},
    )
    interim = [
        *_quarters(_INCOME, revenue=[250] * 4, interest_expense=[0, 0, 0, 0]),
        *_quarters(_BALANCE, total_assets=[5000] * 4, long_term_debt=[0, 500, 0, 0]),
    ]

    result = _read(yearly, interim)

    warned = sorted(
        (str(each.period_end), each.months)
        for each in result.findings
        if each.check is Check.ZERO_INTEREST_WITH_DEBT and each.months is not None
    )
    assert warned == [("2025-06-30", 3), ("2025-12-31", 3), ("2025-12-31", 12)]
    # Kept, not emptied (ADR 0035): the year and its four quarters.
    kept = [
        row.figures.get(Figure.INTEREST_EXPENSE)
        for row in result.rows
        if row.statement is _INCOME and row.period_end.year == 2025
    ]
    assert kept == [0] * 5


def test_a_row_emptied_by_the_checks_is_not_stored_and_not_reported_again() -> None:
    """The impossible negative is its report; there is no ``no_figure`` for it."""
    interim = [
        _row(_BALANCE, "2025-03-31", short_term_investments=-5),
        *_quarters(_BALANCE, total_assets=[5000] * 4)[1:],
    ]

    result = _read(_years(), interim)

    assert [row[1] for row in _interim_rows(result)] == ["2025-06-30", "2025-09-30"]
    assert [(each.check, each.period_end) for each in _interim_findings(result)] == [
        (Check.IMPOSSIBLE_NEGATIVE, date(2025, 3, 31))
    ]


def test_the_interim_rows_of_a_year_that_is_not_proven_are_not_read() -> None:
    """2023 has no year before it: its quarters have nothing to be proven against."""
    result = _read(_years(), _quarters(_INCOME, 2023, revenue=[1, 2, 3, 4]))

    assert _interim_rows(result) == []
    assert _interim_findings(result) == []
