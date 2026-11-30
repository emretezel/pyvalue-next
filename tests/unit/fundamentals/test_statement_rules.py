"""Tests for ``pyvalue.fundamentals.rules``: the nine rules of ADR 0035.

Each rule is tested where it fires and where it must not, on its own and
through the readers (``company_statements``), which decide where each rule
runs. The cases the companies' reports were read for are in the regression
tests; the values here are made up.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.fundamentals.checks import OUTCOME_OF, Check, Finding, Outcome
from pyvalue.fundamentals.fiscal_years import FiscalYear
from pyvalue.fundamentals.interim_build import Reading
from pyvalue.fundamentals.interim_grid import Cadence
from pyvalue.fundamentals.rows import FlowRow
from pyvalue.fundamentals.rules import (
    apply_to_reported,
    chinese_interest_year,
    first_year_twelve_months,
    korean_operating_income,
    read_by_rule,
    same,
    short_term_debt_beside_deferred_revenue,
)
from pyvalue.fundamentals.statements import CompanyStatements, Payload, company_statements
from pyvalue.providers.statements import (
    Figure,
    Other,
    ReportedRow,
    ReportedStatements,
    Statement,
)

_ISIN: str = "KR7000000001"
_INCOME, _CASH, _BALANCE = Statement.INCOME, Statement.CASH_FLOW, Statement.BALANCE_SHEET
_QUARTER_ENDS: tuple[str, ...] = ("03-31", "06-30", "09-30", "12-31")


def _row(
    statement: Statement,
    day: str,
    other: Mapping[Other, int] | None = None,
    currency: str | None = "USD",
    **figures: int | None,
) -> ReportedRow:
    """Return one reported row; a figure is named by its column, ``None`` leaves it out."""
    return _made(statement, day, figures, other, currency)


def _made(
    statement: Statement,
    day: str,
    figures: Mapping[str, int | None],
    other: Mapping[Other, int] | None = None,
    currency: str | None = "USD",
) -> ReportedRow:
    """Return one reported row of figures given by column, ``None`` leaving one out."""
    return ReportedRow(
        statement=statement,
        period_end=date.fromisoformat(day),
        currency=currency,
        figures={
            Figure(name): Decimal(value) for name, value in figures.items() if value is not None
        },
        other={each: Decimal(value) for each, value in (other or {}).items()},
    )


def _quarters(
    statement: Statement, year: int = 2025, **series: Sequence[int | None]
) -> list[ReportedRow]:
    """Return a year's four quarterly rows of one statement, each figure given as four values.

    Every row also gives revenue or operating cash flow of 250, so that the
    statement's build is parts and no row is empty.
    """
    anchor = "revenue" if statement is _INCOME else "operating_cash_flow"
    return [
        _made(
            statement,
            f"{year}-{end}",
            {anchor: 250, **{name: values[index] for name, values in series.items()}},
        )
        for index, end in enumerate(_QUARTER_ENDS)
    ]


def _years(
    years: Sequence[int] = (2023, 2024, 2025), **changes: Mapping[str, int | None]
) -> list[ReportedRow]:
    """Return fiscal years of the three statements, ending on 31 December.

    Each income statement has revenue 1,000, each cash flow operating cash
    flow 1,000, each balance sheet total assets 5,000. A keyword
    ``income_2025`` and the like adds figures to a row.
    """
    plain = {
        _INCOME: {"revenue": 1000},
        _CASH: {"operating_cash_flow": 1000},
        _BALANCE: {"total_assets": 5000},
    }
    rows: list[ReportedRow] = []
    for year in years:
        for statement, figures in plain.items():
            key = f"{statement.value.split('_')[0]}_{year}"
            rows.append(_made(statement, f"{year}-12-31", {**figures, **changes.get(key, {})}))
    return rows


def _reported(
    yearly: Sequence[ReportedRow],
    interim: Sequence[ReportedRow] = (),
    fiscal_year_end_month: int | None = None,
) -> ReportedStatements:
    """Return a payload's statements of these rows, ordered as a reader gives them."""

    def order(row: ReportedRow) -> tuple[int, date]:
        return list(Statement).index(row.statement), row.period_end

    return ReportedStatements(
        isin=None,
        statement_currency=dict.fromkeys(Statement),
        yearly=tuple(sorted(yearly, key=order)),
        interim=tuple(sorted(interim, key=order)),
        fiscal_year_end_month=fiscal_year_end_month,
    )


def _read(
    yearly: Sequence[ReportedRow],
    interim: Sequence[ReportedRow] = (),
    country: str = "US",
    fiscal_year_end_month: int | None = None,
) -> CompanyStatements:
    """Return what is stored for a company with one payload of these rows."""
    reported = _reported(yearly, interim, fiscal_year_end_month)
    return company_statements(
        [Payload(isin=_ISIN, preferred=False, country=country, reported=reported)]
    )


def _stored(
    result: CompanyStatements, statement: Statement, figure: Figure
) -> list[tuple[str, int | None, int]]:
    """Return a figure's stored values: date, length (``None`` for a balance sheet), value."""
    found: list[tuple[str, int | None, int]] = []
    for row in result.rows:
        if row.statement is statement and figure in row.figures:
            months = row.months if isinstance(row, FlowRow) else None
            found.append((row.period_end.isoformat(), months, row.figures[figure]))
    return found


def _found(result: CompanyStatements, check: Check) -> list[Finding]:
    """Return the findings of one check or rule."""
    return [each for each in result.findings if each.check is check]


# --- The tolerance --------------------------------------------------------------------------


def test_a_rule_takes_amounts_within_two_per_mille_for_equal() -> None:
    """Step 1's shape tests compared within 0.2%, so that a coincidence does not pass."""
    assert same(1000, 1002)
    assert not same(1000, 1003)
    assert same(-500, -501)
    assert same(0, 0)
    assert not same(0, 1)


def test_the_nine_rules_report_the_outcome_changed_by_rule() -> None:
    """The report names a rule in the column of the checks (ADR 0035)."""
    rules = {check for check in Check if OUTCOME_OF[check] is Outcome.CHANGED_BY_RULE}
    assert {check.value for check in rules} == {
        "korean_operating_income",
        "chinese_interest_year",
        "short_term_debt_beside_deferred_revenue",
        "first_year_twelve_months",
        "half_year_and_year",
        "dividends_first_quarter_copy",
        "none_paid_in_empty_quarters",
        "chinese_depreciation_half_year",
        "chinese_capex_quarter_negative",
    }


# --- Korean operating income ----------------------------------------------------------------


def _korean_quarter(
    operating: int = 500, gross: int = 500, expenses: int | None = 300, ebit: int | None = 200
) -> ReportedRow:
    """Return a Korean interim income row."""
    other = {Other.OPERATING_EXPENSES: expenses, Other.EBIT: ebit}
    return _row(
        _INCOME,
        "2025-03-31",
        other={key: value for key, value in other.items() if value is not None},
        operating_income=operating,
        gross_profit=gross,
    )


def test_korean_operating_income_equal_to_gross_profit_takes_the_ebit() -> None:
    """With operating expenses, an operating profit equal to gross profit cannot be true."""
    assert korean_operating_income(_korean_quarter()) == Decimal(200)
    assert korean_operating_income(_korean_quarter(operating=1001, gross=1000)) == Decimal(200)


@pytest.mark.parametrize(
    "row",
    [
        _korean_quarter(operating=300),
        _korean_quarter(operating=1003, gross=1000),
        _korean_quarter(expenses=0),
        _korean_quarter(expenses=None),
        _korean_quarter(ebit=None),
    ],
    ids=["differs", "just_outside_tolerance", "no_expenses", "expenses_not_given", "no_ebit"],
)
def test_korean_operating_income_is_left_alone_outside_the_pattern(row: ReportedRow) -> None:
    """Only the pattern the payload itself shows is changed."""
    assert korean_operating_income(row) is None


def test_the_korean_rule_holds_for_korean_interim_rows_only() -> None:
    """Not a yearly row, and not a company listed elsewhere (ADR 0035)."""
    quarter = _korean_quarter()
    yearly = _row(
        _INCOME,
        "2025-12-31",
        other={Other.OPERATING_EXPENSES: 300, Other.EBIT: 200},
        operating_income=500,
        gross_profit=500,
    )
    reported = _reported([yearly], [quarter])

    korean, found = apply_to_reported(_ISIN, reported, "KR")
    american, nothing = apply_to_reported(_ISIN, reported, "US")

    assert korean.interim[0].figures[Figure.OPERATING_INCOME] == Decimal(200)
    assert korean.yearly[0].figures[Figure.OPERATING_INCOME] == Decimal(500)
    assert [(each.check, each.period_end, each.months, each.figure) for each in found] == [
        (Check.KOREAN_OPERATING_INCOME, date(2025, 3, 31), None, Figure.OPERATING_INCOME)
    ]
    assert american == reported
    assert nothing == ()


def test_korean_quarters_read_by_ebit_add_up_to_the_year_without_a_warning() -> None:
    """The fixed quarters prove their length as any other quarters do."""
    other = {Other.OPERATING_EXPENSES: 100, Other.EBIT: 50}
    interim = [
        _row(
            _INCOME,
            f"2025-{end}",
            other=other if end in ("03-31", "09-30") else {},
            revenue=250,
            gross_profit=150,
            operating_income=150 if end in ("03-31", "09-30") else 50,
        )
        for end in _QUARTER_ENDS
    ]
    result = _read(
        _years(income_2025={"gross_profit": 600, "operating_income": 200}), interim, country="KR"
    )

    assert [
        value
        for _, months, value in _stored(result, _INCOME, Figure.OPERATING_INCOME)
        if months == 3
    ] == [50, 50, 50, 50]
    assert len(_found(result, Check.KOREAN_OPERATING_INCOME)) == 2
    assert _found(result, Check.INTERIM_DOES_NOT_ADD_UP) == []


# --- Short-term debt beside deferred revenue ------------------------------------------------


def _balance_sheet(
    debt: int = -30, deferred: int | None = 30, borrowings: int | None = None
) -> ReportedRow:
    """Return a yearly balance sheet with a short-term debt beside deferred revenue."""
    other = {Other.CURRENT_DEFERRED_REVENUE: deferred, Other.SHORT_TERM_BORROWINGS: borrowings}
    return _row(
        _BALANCE,
        "2025-12-31",
        other={key: value for key, value in other.items() if value is not None},
        total_assets=5000,
        short_term_debt=debt,
    )


@pytest.mark.parametrize(
    ("row", "read"),
    [
        (_balance_sheet(debt=-10, borrowings=20), Decimal(20)),
        (_balance_sheet(debt=-10, borrowings=0), Decimal(0)),
        (_balance_sheet(debt=-30, deferred=30), Decimal(0)),
        (_balance_sheet(debt=-30, deferred=30, borrowings=-5), Decimal(0)),
    ],
    ids=["borrowings", "no_borrowings_given_as_zero", "minus_the_revenue", "negative_borrowings"],
)
def test_a_negative_short_term_debt_beside_deferred_revenue_is_the_borrowings_or_none(
    row: ReportedRow, read: Decimal
) -> None:
    """The provider subtracted the deferred revenue; the borrowings are the report's figure."""
    assert short_term_debt_beside_deferred_revenue(row) == read


@pytest.mark.parametrize(
    "row",
    [
        _balance_sheet(debt=-10, deferred=30),
        _balance_sheet(debt=5),
        _balance_sheet(deferred=0),
        _balance_sheet(deferred=None),
    ],
    ids=["neither_reading_fits", "not_negative", "no_deferred_revenue", "deferred_not_given"],
)
def test_short_term_debt_is_left_alone_outside_the_pattern(row: ReportedRow) -> None:
    """The check of ADR 0030 then empties a negative, as before."""
    assert short_term_debt_beside_deferred_revenue(row) is None


def test_the_short_term_debt_rule_replaces_the_check_that_emptied_it() -> None:
    """One finding per fact: the rule's, not ``impossible_negative`` (ADR 0035)."""
    yearly = [
        row for row in _years() if not (row.statement is _BALANCE and row.period_end.year == 2025)
    ]
    result = _read([*yearly, _balance_sheet(debt=-10, borrowings=20)])

    assert _stored(result, _BALANCE, Figure.SHORT_TERM_DEBT) == [("2025-12-31", None, 20)]
    assert len(_found(result, Check.SHORT_TERM_DEBT_BESIDE_DEFERRED_REVENUE)) == 1
    assert _found(result, Check.IMPOSSIBLE_NEGATIVE) == []


# --- Chinese interest -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("year", "quarters", "read"),
    [
        (101, [25, 25, 25, 25], 100),
        (115, [25, 25, 25, 25], 100),
        (108, [20, 30, 25, 25], 100),
        (100, [25, 25, 25, 25], None),
        (116, [25, 25, 25, 25], None),
        (110, [25, 25, None, 25], None),
        (110, [-25, 75, 25, 25], None),
        (0, [0, 0, 0, 0], None),
        (110, [25, 25, 25], None),
    ],
    ids=[
        "one_percent",
        "fifteen_percent",
        "uneven",
        "adds_up",
        "too_far",
        "a_quarter_missing",
        "a_negative_quarter",
        "zero",
        "three_quarters",
    ],
)
def test_chinese_interest_is_the_sum_when_the_year_is_one_to_fifteen_percent_above(
    year: int, quarters: list[int | None], read: int | None
) -> None:
    """The quarters are the statement's interest line; the provider's year is another."""
    assert chinese_interest_year(year, quarters) == read


def _chinese_interest(year: int = 2025) -> tuple[list[ReportedRow], list[ReportedRow]]:
    """Return a year whose interest is 8% above its quarters, with those quarters."""
    yearly = _years((year - 2, year - 1, year), **{f"income_{year}": {"interest_expense": 108}})
    return yearly, _quarters(_INCOME, year, interest_expense=[20, 30, 25, 25])


def test_the_chinese_interest_rule_changes_the_year_and_both_readers_see_it() -> None:
    """The year is stored as the sum, and its quarters then add up without a warning."""
    yearly, interim = _chinese_interest()

    result = _read(yearly, interim, country="CN")

    assert ("2025-12-31", 12, 100) in _stored(result, _INCOME, Figure.INTEREST_EXPENSE)
    (finding,) = _found(result, Check.CHINESE_INTEREST_YEAR)
    assert (finding.statement, finding.period_end, finding.months) == (
        _INCOME,
        date(2025, 12, 31),
        12,
    )
    assert _found(result, Check.INTERIM_DOES_NOT_ADD_UP) == []


@pytest.mark.parametrize(
    ("country", "year"), [("US", 2025), ("CN", 2018)], ids=["another_market", "before_2019"]
)
def test_the_chinese_interest_rule_holds_in_china_from_2019_only(country: str, year: int) -> None:
    """In 2018 the reports print no interest line in the first quarter and the half-year."""
    yearly, interim = _chinese_interest(year)

    result = _read(yearly, interim, country=country)

    assert (f"{year}-12-31", 12, 108) in _stored(result, _INCOME, Figure.INTEREST_EXPENSE)
    assert _found(result, Check.CHINESE_INTEREST_YEAR) == []


def test_the_chinese_interest_rule_needs_other_figures_to_prove_the_quarters() -> None:
    """The interest adds up once the rule has changed it, so it proves nothing about the rows."""
    yearly = _years(income_2025={"revenue": 1300, "interest_expense": 108})
    interim = _quarters(_INCOME, interest_expense=[20, 30, 25, 25])

    ruled, found = apply_to_reported(_ISIN, _reported(yearly, interim), "CN")

    assert found == ()
    result = _read(yearly, interim, country="CN")
    assert _found(result, Check.INTERIM_LENGTH_UNKNOWN) != []


def test_the_chinese_interest_rule_reads_no_quarter_in_another_currency() -> None:
    """Such a quarter leaves the year's rows out of the interim reader, so the year stays."""
    yearly, interim = _chinese_interest()
    interim[1] = _row(_INCOME, "2025-06-30", currency="HKD", revenue=250, interest_expense=30)

    ruled, found = apply_to_reported(_ISIN, _reported(yearly, interim), "CN")

    assert found == ()
    assert ruled.yearly == _reported(yearly, interim).yearly


# --- The first year -------------------------------------------------------------------------


def _first_year(
    yearly: Sequence[ReportedRow] | None = None,
    interim: Sequence[ReportedRow] = (),
    month: int | None = 12,
) -> bool:
    """Say whether the rule proves the payload's year ending 2023-12-31."""
    reported = _reported(_years() if yearly is None else yearly, interim, month)
    return first_year_twelve_months(FiscalYear(date(2023, 12, 31), year_before=None), reported)


def test_a_first_year_ending_in_the_month_of_the_fiscal_year_end_is_twelve_months() -> None:
    """Seven of the eight read (ADR 0035)."""
    assert _first_year()


@pytest.mark.parametrize(
    "case",
    ["another_month", "no_month", "a_year_before", "an_interim_row"],
)
def test_a_first_year_is_left_unproven_outside_the_pattern(case: str) -> None:
    """Another month, no month named, a year after a change of year end, or interim rows."""
    if case == "another_month":
        assert not _first_year(month=9)
    elif case == "no_month":
        assert not _first_year(month=None)
    elif case == "a_year_before":
        assert not _first_year(yearly=[*_years(), _row(_BALANCE, "2023-06-30", total_assets=1)])
    else:
        assert not _first_year(interim=[_row(_CASH, "2023-06-30", operating_cash_flow=5)])


def test_a_year_whose_year_before_was_found_is_not_the_rules() -> None:
    """The walk proves it already."""
    year = FiscalYear(date(2024, 12, 31), year_before=date(2023, 12, 31))

    assert not first_year_twelve_months(year, _reported(_years(), (), 12))


def test_the_first_year_rule_stores_the_flows_and_replaces_length_not_proven() -> None:
    """One finding per flow statement, with a length of 12 months."""
    result = _read(_years(), fiscal_year_end_month=12)

    assert ("2023-12-31", 12, 1000) in _stored(result, _INCOME, Figure.REVENUE)
    assert ("2023-12-31", 12, 1000) in _stored(result, _CASH, Figure.OPERATING_CASH_FLOW)
    assert [
        (each.statement, each.months) for each in _found(result, Check.FIRST_YEAR_TWELVE_MONTHS)
    ] == [(_INCOME, 12), (_CASH, 12)]
    assert _found(result, Check.LENGTH_NOT_PROVEN) == []


# --- How a figure's interim values of a year are read ---------------------------------------


def _ruled(
    figure: Figure, year: int | None, values: Sequence[int | None], country: str = "CN"
) -> tuple[Check, Reading] | None:
    """Return the rule that reads a figure's quarters, and its reading."""
    return read_by_rule(country, figure, Cadence.QUARTERS, year, values)


def test_none_a_half_year_minus_it_and_the_year_store_the_half_year_only() -> None:
    """The provider had the half-year and the year; the third value is its artefact."""
    assert _ruled(Figure.INCOME_TAX, 90, [None, 40, -40, 90], "US") == (
        Check.HALF_YEAR_AND_YEAR,
        Reading(stored=(None, (6, 40), None, None)),
    )


@pytest.mark.parametrize(
    "values",
    [[None, 0, 0, 90], [None, 40, -30, 90], [None, 40, -40, 80], [5, 40, -40, 90]],
    ids=["half_year_zero", "third_not_minus_it", "fourth_not_the_year", "first_given"],
)
def test_the_half_year_shape_is_left_alone_otherwise(values: list[int | None]) -> None:
    """Each part of the shape is needed."""
    result = _ruled(Figure.INCOME_TAX, 90, values, "US")
    assert result is None or result[0] is not Check.HALF_YEAR_AND_YEAR


def test_the_half_year_shape_comes_before_empty_quarters() -> None:
    """Its given values also add up to the year; it is the half-year that is right."""
    result = _ruled(Figure.DIVIDENDS_PAID, 90, [None, 40, -40, 90], "US")

    assert result is not None and result[0] is Check.HALF_YEAR_AND_YEAR


def test_dividends_whose_first_quarter_copies_the_half_year_store_it_as_six_months() -> None:
    """The copy is not stored; the third and fourth quarters are."""
    assert _ruled(Figure.DIVIDENDS_PAID, 100, [40, 40, 25, 35], "US") == (
        Check.DIVIDENDS_FIRST_QUARTER_COPY,
        Reading(stored=(None, (6, 40), (3, 25), (3, 35))),
    )


@pytest.mark.parametrize(
    ("figure", "values"),
    [
        (Figure.NET_SHARE_SALES, [40, 40, 25, 35]),
        (Figure.DIVIDENDS_PAID, [0, 0, 60, 40]),
        (Figure.DIVIDENDS_PAID, [40, 40, 25, 30]),
        (Figure.DIVIDENDS_PAID, [40, 30, 25, 35]),
    ],
    ids=["not_dividends", "first_zero", "not_the_year", "not_equal"],
)
def test_the_dividend_copy_is_left_alone_otherwise(figure: Figure, values: list[int]) -> None:
    """Dividends only, a first quarter that is not zero, and the last three adding up."""
    result = _ruled(figure, 100, values, "US")
    assert result is None or result[0] is not Check.DIVIDENDS_FIRST_QUARTER_COPY


def test_empty_quarters_whose_given_values_add_up_were_quarters_with_none_paid() -> None:
    """They are stored as zero, which a rule set, every quarter as three months."""
    assert _ruled(Figure.NET_SHARE_SALES, -70, [-30, None, -40, None], "US") == (
        Check.NONE_PAID_IN_EMPTY_QUARTERS,
        Reading(stored=((3, -30), (3, 0), (3, -40), (3, 0)), set_by_rule=frozenset({1, 3})),
    )


@pytest.mark.parametrize(
    ("figure", "values"),
    [
        (Figure.DIVIDENDS_PAID, [None, None, None, 70]),
        (Figure.DIVIDENDS_PAID, [30, None, 30, None]),
        (Figure.OPERATING_CASH_FLOW, [30, None, 40, None]),
    ],
    ids=["a_lone_value_equal_to_the_year", "not_the_year", "not_a_payment"],
)
def test_empty_quarters_are_left_alone_otherwise(figure: Figure, values: list[int | None]) -> None:
    """A lone value equal to the year was read as the year in 1 of 4 cases: not a rule."""
    assert _ruled(figure, 70, values, "US") is None


@pytest.mark.parametrize(
    ("values", "half"),
    [([20, 20, 33, 33], 40), ([50, 50, 0, 50], 50)],
    ids=["split_evenly", "copied_into_both"],
)
def test_chinese_depreciation_whose_first_two_quarters_are_equal_is_the_half_year(
    values: list[int], half: int
) -> None:
    """Under a third of the year the half-year was split, above it copied."""
    assert _ruled(Figure.DEPRECIATION_AMORTIZATION, 106, values) == (
        Check.CHINESE_DEPRECIATION_HALF_YEAR,
        Reading(stored=(None, (6, half), None, None)),
    )


@pytest.mark.parametrize(
    ("country", "values"),
    [("US", [20, 20, 33, 33]), ("CN", [20, 25, 33, 33]), ("CN", [None, 20, 33, 33])],
    ids=["another_market", "not_equal", "first_missing"],
)
def test_chinese_depreciation_is_left_alone_otherwise(
    country: str, values: list[int | None]
) -> None:
    """China only, and the first two quarters given and equal."""
    assert _ruled(Figure.DEPRECIATION_AMORTIZATION, 106, values, country) is None


def test_a_chinese_capex_quarter_whose_sign_makes_the_year_add_up_is_negative() -> None:
    """The year to date was revised down; the rule set the sign, so no check empties it."""
    assert _ruled(Figure.CAPITAL_EXPENDITURE, 80, [30, 20, 10, 40]) == (
        Check.CHINESE_CAPEX_QUARTER_NEGATIVE,
        Reading(stored=((3, 30), (3, 20), (3, -10), (3, 40)), set_by_rule=frozenset({2})),
    )


@pytest.mark.parametrize(
    ("country", "year", "values"),
    [
        ("US", 80, [30, 20, 10, 40]),
        ("CN", -80, [-30, -20, 10, -40]),
        ("CN", 80, [30, 20, -10, 40]),
        ("CN", 50, [10, 25, 25, 40]),
        ("CN", 40, [30, 20, 10, 40]),
        ("CN", 50, [20, 10, 15, 25]),
    ],
    ids=[
        "another_market",
        "a_year_below_zero",
        "a_quarter_below_zero",
        "two_quarters_could_turn",
        "the_last_is_the_year",
        "a_running_total",
    ],
)
def test_the_capex_sign_is_left_alone_otherwise(country: str, year: int, values: list[int]) -> None:
    """Only the shape read: one quarter, positive, in an otherwise plain series."""
    assert _ruled(Figure.CAPITAL_EXPENDITURE, year, values, country) is None


@pytest.mark.parametrize(
    ("cadence", "year", "values"),
    [
        (Cadence.HALVES, 90, [40, 50]),
        (Cadence.QUARTERS, None, [None, 40, -40, 90]),
        (Cadence.QUARTERS, 0, [None, 40, -40, 0]),
        (Cadence.QUARTERS, 70, [None, 0, None, 0]),
    ],
    ids=["halves", "no_year", "a_year_of_zero", "only_zeros"],
)
def test_no_rule_reads_halves_a_missing_or_zero_year_or_only_zeros(
    cadence: Cadence, year: int | None, values: list[int | None]
) -> None:
    """Step 1 read quarters against a year that gives the figure, and no series of zeros."""
    assert read_by_rule("CN", Figure.DIVIDENDS_PAID, cadence, year, values) is None


# --- The readings, through the reader -------------------------------------------------------


def test_a_reading_rule_replaces_the_warning_and_stores_a_six_month_row() -> None:
    """The dividend copy: a 6-month row on the second quarter's date, beside its 3-month row."""
    result = _read(
        _years(cash_2025={"dividends_paid": 100}),
        _quarters(_CASH, dividends_paid=[40, 40, 25, 35]),
    )

    assert _stored(result, _CASH, Figure.DIVIDENDS_PAID) == [
        ("2025-06-30", 6, 40),
        ("2025-09-30", 3, 25),
        ("2025-12-31", 3, 35),
        ("2025-12-31", 12, 100),
    ]
    (finding,) = _found(result, Check.DIVIDENDS_FIRST_QUARTER_COPY)
    assert (finding.period_end, finding.months, finding.figure) == (
        date(2025, 12, 31),
        None,
        Figure.DIVIDENDS_PAID,
    )
    assert "stored: none, 40 as 6 months, 25 as 3 months, 35 as 3 months" in finding.detail
    assert _found(result, Check.INTERIM_DOES_NOT_ADD_UP) == []


def test_a_negative_capex_quarter_set_by_the_rule_is_not_emptied() -> None:
    """A check never undoes a rule (ADR 0035); the schema allows it on an interim row."""
    result = _read(
        _years(cash_2025={"capital_expenditure": 80}),
        _quarters(_CASH, capital_expenditure=[30, 20, 10, 40]),
        country="CN",
    )

    assert ("2025-09-30", 3, -10) in _stored(result, _CASH, Figure.CAPITAL_EXPENDITURE)
    assert _found(result, Check.IMPOSSIBLE_NEGATIVE) == []
    assert len(_found(result, Check.CHINESE_CAPEX_QUARTER_NEGATIVE)) == 1


def test_a_negative_capex_quarter_the_provider_gives_is_still_emptied() -> None:
    """Only the rule stores one; the check of ADR 0030 is unchanged."""
    result = _read(
        _years(cash_2025={"capital_expenditure": 80}),
        _quarters(_CASH, capital_expenditure=[30, 20, -10, 40]),
        country="CN",
    )

    assert [each.period_end for each in _found(result, Check.IMPOSSIBLE_NEGATIVE)] == [
        date(2025, 9, 30)
    ]


def test_a_figure_that_fits_a_build_is_never_offered_to_the_rules() -> None:
    """Chinese depreciation with equal first quarters that add up stays four quarters."""
    result = _read(
        _years(cash_2025={"depreciation_amortization": 100}),
        _quarters(_CASH, depreciation_amortization=[25, 25, 25, 25]),
        country="CN",
    )

    assert [
        months for _, months, _ in _stored(result, _CASH, Figure.DEPRECIATION_AMORTIZATION)
    ] == [3, 3, 3, 3, 12]
    assert _found(result, Check.CHINESE_DEPRECIATION_HALF_YEAR) == []


def test_the_running_year_is_read_by_the_statements_build_as_before() -> None:
    """A reading rule needs the year, so the quarters after the latest year stay quarters."""
    interim = [
        *_quarters(_CASH, dividends_paid=[40, 40, 25, 35]),
        _row(_CASH, "2026-03-31", operating_cash_flow=250, dividends_paid=45),
        _row(_CASH, "2026-06-30", operating_cash_flow=250, dividends_paid=45),
    ]

    result = _read(_years(cash_2025={"dividends_paid": 100}), interim)

    assert _stored(result, _CASH, Figure.DIVIDENDS_PAID)[-2:] == [
        ("2026-03-31", 3, 45),
        ("2026-06-30", 3, 45),
    ]


# --- Properties -----------------------------------------------------------------------------

_amounts = st.integers(min_value=1, max_value=10**12)


@given(
    values=st.lists(st.one_of(st.none(), _amounts), min_size=4, max_size=4).filter(
        lambda each: 2 <= sum(value is not None for value in each) < 4
    )
)
def test_quarters_with_none_paid_add_up_to_the_year(values: list[int | None]) -> None:
    """The zeros a rule sets never change the sum of what was paid."""
    year = sum(value for value in values if value is not None)

    result = _ruled(Figure.DIVIDENDS_PAID, year, values, "US")

    assert result is not None
    _, reading = result
    assert sum(each[1] for each in reading.stored if each is not None) == year


@given(values=st.lists(_amounts, min_size=4, max_size=4), turned=st.integers(0, 3))
def test_a_capex_quarter_turned_negative_makes_the_four_add_up(
    values: list[int], turned: int
) -> None:
    """Whenever the rule fires, the stored quarters are exactly the year."""
    year = sum(values) - 2 * values[turned]

    result = _ruled(Figure.CAPITAL_EXPENDITURE, year, values)

    if result is not None:
        _, reading = result
        assert sum(each[1] for each in reading.stored if each is not None) == year


@given(
    figure=st.sampled_from(sorted(Figure, key=lambda each: each.value)),
    year=st.integers(min_value=-(10**9), max_value=10**9),
    values=st.lists(
        st.one_of(st.none(), st.integers(min_value=-(10**9), max_value=10**9)),
        min_size=4,
        max_size=4,
    ),
)
def test_no_chinese_rule_reads_a_company_listed_elsewhere(
    figure: Figure, year: int, values: list[int | None]
) -> None:
    """The Chinese rules were read on Shanghai and Shenzhen only."""
    result = read_by_rule("US", figure, Cadence.QUARTERS, year, values)

    assert result is None or result[0] not in (
        Check.CHINESE_DEPRECIATION_HALF_YEAR,
        Check.CHINESE_CAPEX_QUARTER_NEGATIVE,
    )
