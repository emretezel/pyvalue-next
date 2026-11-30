"""Tests for ``pyvalue.fundamentals.corrected``: the corrections file applied (ADR 0036).

Each test builds a company with fiscal years 2023 to 2025 (2023 is the oldest,
so its length is not proven) and, where it needs them, interim rows, and
reads it through ``company_statements`` with a few rows of the file, as the
load does.

Author: Emre Tezel
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st

from pyvalue.fundamentals.checks import Check, Finding
from pyvalue.fundamentals.corrected import (
    CORRECTION_CHECKS,
    NO_PAYLOAD,
    NO_SUCH_ROW,
    NOTHING_TO_KEEP,
    Corrections,
    split_by_payload,
    unsettled,
)
from pyvalue.fundamentals.corrections import Action, Correction
from pyvalue.fundamentals.rows import FlowRow
from pyvalue.fundamentals.statements import CompanyStatements, Payload, company_statements
from pyvalue.providers.statements import Figure, ReportedRow, ReportedStatements, Statement

_ISIN: str = "US0378331005"
_OTHER: str = "US5949181045"
_INCOME, _CASH, _BALANCE = Statement.INCOME, Statement.CASH_FLOW, Statement.BALANCE_SHEET
_QUARTER_ENDS: tuple[str, ...] = ("03-31", "06-30", "09-30", "12-31")
_BILLION: int = 1_000_000_000


def _row(statement: Statement, day: str, **figures: int) -> ReportedRow:
    """Return one reported row in dollars; a figure is named by its column."""
    return ReportedRow(
        statement=statement,
        period_end=date.fromisoformat(day),
        currency="USD",
        figures={Figure(name): Decimal(value) for name, value in figures.items()},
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
            rows.append(_row(statement, f"{year}-12-31", **changes.get(key, figures)))
    return rows


def _quarters(
    statement: Statement, year: int = 2025, **series: Sequence[int | None]
) -> list[ReportedRow]:
    """Return a year's four quarterly rows of one statement, each figure given as four values."""
    return [
        _row(
            statement,
            f"{year}-{end}",
            **{
                name: value
                for name, values in series.items()
                if (value := values[index]) is not None
            },
        )
        for index, end in enumerate(_QUARTER_ENDS)
    ]


def _payload(
    yearly: list[ReportedRow], interim: Sequence[ReportedRow] = (), isin: str = _ISIN
) -> Payload:
    """Return a payload of these rows."""

    def order(row: ReportedRow) -> tuple[int, date]:
        return list(Statement).index(row.statement), row.period_end

    return Payload(
        isin=isin,
        preferred=False,
        country="US",
        reported=ReportedStatements(
            isin=None,
            statement_currency=dict.fromkeys(Statement),
            yearly=tuple(sorted(yearly, key=order)),
            interim=tuple(sorted(interim, key=order)),
        ),
    )


def _read(
    yearly: list[ReportedRow], interim: Sequence[ReportedRow] = (), *corrections: Correction
) -> CompanyStatements:
    """Return what is stored for a company with one payload of these rows, corrected."""
    return company_statements([_payload(yearly, interim)], corrections)


def _fix(
    statement: Statement,
    day: str,
    months: int | None,
    action: Action,
    figure: str | None = None,
    value: int | None = None,
    replaces: int | None = None,
    isin: str = _ISIN,
) -> Correction:
    """Return a row of the corrections file."""
    return Correction(
        isin=isin,
        statement=statement,
        period_end=date.fromisoformat(day),
        months=months,
        action=action,
        figure=None if figure is None else Figure(figure),
        value=value,
        replaces=replaces,
        company="Apple Inc",
        decided_on=date(2026, 12, 28),
        decided_by="agent",
        evidence="10-K p. 31",
    )


def _stored(
    result: CompanyStatements, statement: Statement, day: str, months: int | None
) -> dict[str, int] | None:
    """Return the figures of one stored row by column, or ``None`` when it is not stored."""
    for row in result.rows:
        length = row.months if isinstance(row, FlowRow) else None
        if row.statement is statement and row.period_end.isoformat() == day and length == months:
            return {figure.value: amount for figure, amount in row.figures.items()}
    return None


def _about_corrections(result: CompanyStatements) -> list[tuple[Check, str]]:
    """Return the findings about the file's rows: check and detail."""
    return [
        (each.check, each.detail) for each in result.findings if each.check in CORRECTION_CHECKS
    ]


def _checks(result: CompanyStatements) -> set[Check]:
    """Return the checks that found something."""
    return {each.check for each in result.findings}


# --- A fiscal year's row ---------------------------------------------------------------------


def test_a_set_replaces_a_yearly_figure_and_no_check_empties_it() -> None:
    """A short-term investment written negative is set to the report's figure."""
    years = _years(balance_2024={"total_assets": 5000, "short_term_investments": -300})
    fix = _fix(_BALANCE, "2024-12-31", None, Action.SET, "short_term_investments", 300, -300)

    result = _read(years, (), fix)

    assert _stored(result, _BALANCE, "2024-12-31", None) == {
        "total_assets": 5000,
        "short_term_investments": 300,
    }
    assert Check.IMPOSSIBLE_NEGATIVE not in _checks(result)
    assert _about_corrections(result) == [(Check.CORRECTED, "-300 set to 300 (agent, 2026-12-28)")]


def test_the_finding_names_the_row_and_figure_the_correction_is_about() -> None:
    """So the report puts it beside the row in the tables."""
    fix = _fix(_INCOME, "2024-12-31", 12, Action.SET, "revenue", 1100, 1000)

    (finding,) = [
        each for each in _read(_years(), (), fix).findings if each.check is Check.CORRECTED
    ]

    assert finding == Finding(
        isin=_ISIN,
        check=Check.CORRECTED,
        statement=_INCOME,
        period_end=date(2024, 12, 31),
        months=12,
        figure=Figure.REVENUE,
        detail="1000 set to 1100 (agent, 2026-12-28)",
    )


def test_a_set_can_keep_a_value_a_check_would_empty() -> None:
    """A capital expenditure of zero the report confirms is not taken for the placeholder."""
    years = _years(cash_2024={"capital_expenditure": 0})
    fix = _fix(_CASH, "2024-12-31", 12, Action.SET, "capital_expenditure", 0, 0)

    assert _stored(_read(years), _CASH, "2024-12-31", 12) is None
    assert _stored(_read(years, (), fix), _CASH, "2024-12-31", 12) == {"capital_expenditure": 0}


def test_a_set_with_nothing_to_replace_fills_a_figure_the_payload_lacks() -> None:
    """An empty ``replaces`` says the load reads no value."""
    fix = _fix(_INCOME, "2024-12-31", 12, Action.SET, "interest_expense", 40)

    result = _read(_years(), (), fix)

    assert _stored(result, _INCOME, "2024-12-31", 12) == {
        "revenue": 1000,
        "net_income": 100,
        "interest_expense": 40,
    }


def test_an_empty_removes_a_yearly_figure() -> None:
    """The figure is stored as unknown."""
    fix = _fix(_INCOME, "2024-12-31", 12, Action.EMPTY, "net_income", replaces=100)

    result = _read(_years(), (), fix)

    assert _stored(result, _INCOME, "2024-12-31", 12) == {"revenue": 1000}
    assert _about_corrections(result) == [(Check.CORRECTED, "100 emptied (agent, 2026-12-28)")]


def test_a_row_whose_value_changed_is_out_of_date_and_the_payload_is_stored() -> None:
    """After a refresh, a revised figure is read again rather than overwritten."""
    fix = _fix(_INCOME, "2024-12-31", 12, Action.SET, "revenue", 1100, 990)

    result = _read(_years(), (), fix)

    assert _stored(result, _INCOME, "2024-12-31", 12) == {"revenue": 1000, "net_income": 100}
    assert _about_corrections(result) == [
        (
            Check.CORRECTION_NOT_APPLIED,
            "out of date: the load reads 1000 where the row replaces 990; the set "
            "(agent, 2026-12-28) is not applied",
        )
    ]


def test_the_scale_test_reads_the_corrected_figure() -> None:
    """A revenue written in thousands, corrected, is no outlier."""
    revenue = {"income_2023": {"revenue": _BILLION}, "income_2025": {"revenue": _BILLION}}
    years = _years(**revenue, income_2024={"revenue": 1000 * _BILLION})
    fix = _fix(_INCOME, "2024-12-31", 12, Action.SET, "revenue", _BILLION, 1000 * _BILLION)

    assert Check.SCALE_OUTLIER in _checks(_read(years))
    result = _read(years, (), fix)
    assert Check.SCALE_OUTLIER not in _checks(result)
    assert _stored(result, _INCOME, "2024-12-31", 12) == {"revenue": _BILLION}


def test_a_keep_stores_a_year_whose_length_is_not_proven() -> None:
    """The report shows the oldest year is twelve months; each statement needs its own row."""
    fix = _fix(_INCOME, "2023-12-31", 12, Action.KEEP)

    result = _read(_years(), (), fix)

    assert _stored(result, _INCOME, "2023-12-31", 12) == {"revenue": 1000, "net_income": 100}
    assert _stored(result, _CASH, "2023-12-31", 12) is None
    assert [
        each.statement for each in result.findings if each.check is Check.LENGTH_NOT_PROVEN
    ] == [_CASH]
    assert _about_corrections(result) == [
        (
            Check.CORRECTED,
            "the row is kept although no fiscal year ends 350 to 380 days before it "
            "(agent, 2026-12-28)",
        )
    ]


def test_a_kept_scale_outlier_is_stored_and_is_a_neighbour_of_the_year_after() -> None:
    """The year after is then measured against it."""
    years = _years(
        income_2023={"revenue": _BILLION},
        income_2024={"revenue": 1000 * _BILLION},
        income_2025={"revenue": _BILLION},
    )
    fix = _fix(_INCOME, "2024-12-31", 12, Action.KEEP)

    result = _read(years, (), fix)

    assert _stored(result, _INCOME, "2024-12-31", 12) == {"revenue": 1000 * _BILLION}
    assert Check.SCALE_OUTLIER not in _checks(result)
    # The kept year is a step from the year before, and the year after one from it.
    assert [each.period_end for each in result.findings if each.check is Check.SCALE_STEP] == [
        date(2024, 12, 31),
        date(2025, 12, 31),
    ]


def test_a_keep_of_a_row_no_check_leaves_out_is_not_applied() -> None:
    """There is nothing to keep, and the row is stored as it is."""
    fix = _fix(_INCOME, "2024-12-31", 12, Action.KEEP)

    result = _read(_years(), (), fix)

    assert _stored(result, _INCOME, "2024-12-31", 12) == {"revenue": 1000, "net_income": 100}
    assert _about_corrections(result) == [
        (
            Check.CORRECTION_NOT_APPLIED,
            f"{NOTHING_TO_KEEP}; the keep (agent, 2026-12-28) is not applied",
        )
    ]


def test_a_yearly_row_left_out_is_not_stored_and_is_no_neighbour() -> None:
    """Without it, the years around it are compared with each other."""
    years = _years(
        income_2023={"revenue": _BILLION},
        income_2024={"revenue": 1000 * _BILLION},
        income_2025={"revenue": _BILLION},
    )
    fix = _fix(_INCOME, "2024-12-31", 12, Action.LEAVE_OUT)

    result = _read(years, (), fix)

    assert _stored(result, _INCOME, "2024-12-31", 12) is None
    assert not {Check.SCALE_OUTLIER, Check.SCALE_STEP} & _checks(result)
    assert _about_corrections(result) == [
        (Check.CORRECTED, "the row is left out (agent, 2026-12-28)")
    ]


def test_a_yearly_row_left_out_leaves_its_interim_rows_unread() -> None:
    """Nothing proves them, as when a check leaves the yearly row out."""
    interim = _quarters(_INCOME, revenue=[240, 250, 245, 265])
    fix = _fix(_INCOME, "2025-12-31", 12, Action.LEAVE_OUT)

    assert _stored(_read(_years(), interim, fix), _INCOME, "2025-03-31", 3) is None


def test_a_correction_of_a_row_the_payload_lacks_is_not_applied() -> None:
    """The report says the load stores no such row."""
    fix = _fix(_INCOME, "2022-12-31", 12, Action.SET, "revenue", 900, 1000)

    result = _read(_years(), (), fix)

    assert _about_corrections(result) == [
        (Check.CORRECTION_NOT_APPLIED, f"{NO_SUCH_ROW}; the set (agent, 2026-12-28) is not applied")
    ]


def test_a_correction_of_a_row_a_check_leaves_out_is_not_applied() -> None:
    """The oldest year's cash flow is left out for its length; a set cannot bring it back."""
    fix = _fix(_CASH, "2023-12-31", 12, Action.SET, "operating_cash_flow", 210, 200)

    result = _read(_years(), (), fix)

    assert _stored(result, _CASH, "2023-12-31", 12) is None
    assert _about_corrections(result) == [
        (Check.CORRECTION_NOT_APPLIED, f"{NO_SUCH_ROW}; the set (agent, 2026-12-28) is not applied")
    ]


# --- An interim value ------------------------------------------------------------------------


def test_a_quarter_is_corrected_once_its_length_is_known_and_the_year_then_adds_up() -> None:
    """The third quarter is wrong in the payload; corrected, the warning has nothing left."""
    # Net income adds up, so the statement's build is parts and revenue is the misfit.
    interim = _quarters(_INCOME, revenue=[240, 250, 200, 265], net_income=[25, 25, 25, 25])
    fix = _fix(_INCOME, "2025-09-30", 3, Action.SET, "revenue", 245, 200)

    assert Check.INTERIM_DOES_NOT_ADD_UP in _checks(_read(_years(), interim))
    result = _read(_years(), interim, fix)
    assert _stored(result, _INCOME, "2025-09-30", 3) == {"revenue": 245, "net_income": 25}
    assert Check.INTERIM_DOES_NOT_ADD_UP not in _checks(result)
    assert _about_corrections(result) == [(Check.CORRECTED, "200 set to 245 (agent, 2026-12-28)")]


def test_a_correction_that_does_not_make_the_year_add_up_keeps_the_warning() -> None:
    """The warning compares the stored values with the year."""
    # Net income adds up, so the statement's build is parts and revenue is the misfit.
    interim = _quarters(_INCOME, revenue=[240, 250, 200, 265], net_income=[25, 25, 25, 25])
    fix = _fix(_INCOME, "2025-09-30", 3, Action.SET, "revenue", 210, 200)

    assert Check.INTERIM_DOES_NOT_ADD_UP in _checks(_read(_years(), interim, fix))


def test_the_interim_proof_reads_the_corrected_year() -> None:
    """A year written wrongly, corrected, is what its quarters add up to."""
    years = _years(income_2025={"revenue": 1100, "net_income": 100})
    interim = _quarters(_INCOME, revenue=[240, 250, 245, 265], net_income=[25, 25, 25, 25])
    fix = _fix(_INCOME, "2025-12-31", 12, Action.SET, "revenue", 1000, 1100)

    assert Check.INTERIM_DOES_NOT_ADD_UP in _checks(_read(years, interim))
    assert Check.INTERIM_DOES_NOT_ADD_UP not in _checks(_read(years, interim, fix))


def test_a_value_stored_with_another_length_is_not_corrected() -> None:
    """The quarters are three months each; a row about nine months names no stored value."""
    interim = _quarters(_INCOME, revenue=[240, 250, 245, 265])
    fix = _fix(_INCOME, "2025-09-30", 9, Action.SET, "revenue", 735, 245)

    result = _read(_years(), interim, fix)

    assert _stored(result, _INCOME, "2025-09-30", 3) == {"revenue": 245}
    assert _about_corrections(result) == [
        (Check.CORRECTION_NOT_APPLIED, f"{NO_SUCH_ROW}; the set (agent, 2026-12-28) is not applied")
    ]


def test_an_interim_value_that_changed_is_out_of_date() -> None:
    """As for a fiscal year's figure."""
    interim = _quarters(_INCOME, revenue=[240, 250, 245, 265])
    fix = _fix(_INCOME, "2025-09-30", 3, Action.SET, "revenue", 250, 240)

    result = _read(_years(), interim, fix)

    assert _stored(result, _INCOME, "2025-09-30", 3) == {"revenue": 245}
    assert [check for check, _ in _about_corrections(result)] == [Check.CORRECTION_NOT_APPLIED]


def test_a_negative_quarter_of_capex_set_by_a_correction_is_not_emptied() -> None:
    """The company's year-to-date figure revised down: the tables allow it (ADR 0035)."""
    years = _years(cash_2025={"operating_cash_flow": 200, "capital_expenditure": 60})
    interim = _quarters(
        _CASH, operating_cash_flow=[50, 50, 50, 50], capital_expenditure=[30, 30, 10, 10]
    )
    fix = _fix(_CASH, "2025-09-30", 3, Action.SET, "capital_expenditure", -10, 10)

    result = _read(years, interim, fix)

    assert _stored(result, _CASH, "2025-09-30", 3) == {
        "operating_cash_flow": 50,
        "capital_expenditure": -10,
    }
    assert Check.IMPOSSIBLE_NEGATIVE not in _checks(result)


def test_a_value_a_rule_read_is_corrected_against_the_rules_value() -> None:
    """A half-year the rule stored on the second quarter's date, as six months (ADR 0035)."""
    interim = _quarters(_INCOME, revenue=[240, 250, 245, 265], net_income=[None, 60, -60, 100])
    six = _fix(_INCOME, "2025-06-30", 6, Action.SET, "net_income", 55, 60)
    three = _fix(_INCOME, "2025-06-30", 3, Action.SET, "net_income", 30, 60)

    result = _read(_years(), interim, six, three)

    assert _stored(result, _INCOME, "2025-06-30", 6) == {"net_income": 55}
    assert Check.HALF_YEAR_AND_YEAR in _checks(result)
    assert set(_about_corrections(result)) == {
        (Check.CORRECTED, "60 set to 55 (agent, 2026-12-28)"),
        (
            Check.CORRECTION_NOT_APPLIED,
            f"{NO_SUCH_ROW}; the set (agent, 2026-12-28) is not applied",
        ),
    }


def test_an_interim_balance_sheet_is_corrected() -> None:
    """A snapshot has no length, so it is corrected when it is placed."""
    interim = _quarters(_BALANCE, total_assets=[4800, 4900, 9_999_000, 5000])
    fix = _fix(_BALANCE, "2025-09-30", None, Action.SET, "total_assets", 4950, 9_999_000)

    result = _read(_years(), interim, fix)

    assert _stored(result, _BALANCE, "2025-09-30", None) == {"total_assets": 4950}
    assert [check for check, _ in _about_corrections(result)] == [Check.CORRECTED]


def test_an_interim_row_can_be_left_out() -> None:
    """The quarter is not stored; the others are."""
    interim = _quarters(_INCOME, revenue=[240, 250, 245, 265])
    fix = _fix(_INCOME, "2025-06-30", 3, Action.LEAVE_OUT)

    result = _read(_years(), interim, fix)

    assert _stored(result, _INCOME, "2025-06-30", 3) is None
    assert _stored(result, _INCOME, "2025-09-30", 3) == {"revenue": 245}
    assert [check for check, _ in _about_corrections(result)] == [Check.CORRECTED]


def test_a_keep_of_an_interim_balance_sheet_has_nothing_to_keep() -> None:
    """No check leaves out an interim row on its own."""
    interim = _quarters(_BALANCE, total_assets=[4800, 4900, 4950, 5000])
    fix = _fix(_BALANCE, "2025-06-30", None, Action.KEEP)

    result = _read(_years(), interim, fix)

    assert _stored(result, _BALANCE, "2025-06-30", None) == {"total_assets": 4900}
    assert [check for check, _ in _about_corrections(result)] == [Check.CORRECTION_NOT_APPLIED]


def test_the_running_year_is_corrected_too() -> None:
    """Its values are read the way the latest year's were, and then corrected."""
    interim = [
        *_quarters(_INCOME, revenue=[240, 250, 245, 265]),
        _row(_INCOME, "2026-03-31", revenue=2600),
    ]
    fix = _fix(_INCOME, "2026-03-31", 3, Action.SET, "revenue", 260, 2600)

    result = _read(_years(), interim, fix)

    assert _stored(result, _INCOME, "2026-03-31", 3) == {"revenue": 260}
    assert [check for check, _ in _about_corrections(result)] == [Check.CORRECTED]


# --- Which payload ---------------------------------------------------------------------------


def test_a_row_about_another_security_of_the_company_is_not_applied() -> None:
    """The company is read from one payload; the other is only compared with it."""
    fix = _fix(_INCOME, "2024-12-31", 12, Action.SET, "revenue", 1100, 1000, isin=_OTHER)
    payloads = [_payload(_years()), _payload(_years()[:6], isin=_OTHER)]

    result = company_statements(payloads, [fix])

    assert result.isin == _ISIN
    assert _stored(result, _INCOME, "2024-12-31", 12) == {"revenue": 1000, "net_income": 100}
    assert _about_corrections(result) == [
        (
            Check.CORRECTION_NOT_APPLIED,
            f"the company's statements are read from the payload of {_ISIN}; the set "
            "(agent, 2026-12-28) is not applied",
        )
    ]
    assert [each.isin for each in result.findings if each.check in CORRECTION_CHECKS] == [_OTHER]


def test_a_row_about_a_company_with_no_fiscal_year_is_not_applied() -> None:
    """No payload of the security is read."""
    payload = _payload([], _quarters(_INCOME, revenue=[240, 250, 245, 265]))
    fix = _fix(_INCOME, "2025-03-31", 3, Action.SET, "revenue", 250, 240)

    result = company_statements([payload], [fix])

    assert _about_corrections(result) == [
        (Check.CORRECTION_NOT_APPLIED, f"{NO_PAYLOAD}; the set (agent, 2026-12-28) is not applied")
    ]


# --- The pieces on their own -----------------------------------------------------------------


def test_the_rows_of_a_payload_are_found_by_the_row_they_name() -> None:
    """Figure rows by figure; a whole-row action on its own."""
    set_revenue = _fix(_INCOME, "2024-12-31", 12, Action.SET, "revenue", 1100, 1000)
    keep = _fix(_INCOME, "2024-12-31", 12, Action.KEEP)
    leave = _fix(_CASH, "2024-12-31", 12, Action.LEAVE_OUT)
    rows = Corrections([set_revenue, keep, leave])
    income = (_INCOME, date(2024, 12, 31), 12)
    cash = (_CASH, date(2024, 12, 31), 12)

    assert dict(rows.figures_of(income)) == {Figure.REVENUE: set_revenue}
    assert rows.figure(income, Figure.NET_INCOME) is None
    assert (rows.keeps(income), rows.leaves_out(income)) == (keep, None)
    assert (rows.keeps(cash), rows.leaves_out(cash)) == (None, leave)
    assert list(rows.without([keep])) == [set_revenue, leave]
    assert len(rows) == 3


def test_a_row_no_reader_reached_is_reported_as_not_applied() -> None:
    """Matched by its row and figure, which are unique for a security."""
    reached = _fix(_INCOME, "2024-12-31", 12, Action.SET, "revenue", 1100, 1000)
    missed = _fix(_INCOME, "2024-12-31", 12, Action.SET, "net_income", 90, 100)
    found = [
        Finding(
            isin=_ISIN,
            check=Check.CORRECTED,
            statement=_INCOME,
            period_end=date(2024, 12, 31),
            months=12,
            figure=Figure.REVENUE,
        )
    ]

    assert [each.figure for each in unsettled([reached, missed], found)] == [Figure.NET_INCOME]


def test_the_rows_are_split_by_the_payload_that_is_read() -> None:
    """Those of the payload read are applied; the others are reported with the reason."""
    mine = _fix(_INCOME, "2024-12-31", 12, Action.KEEP)
    other = _fix(_INCOME, "2024-12-31", 12, Action.KEEP, isin=_OTHER)

    applied, reported = split_by_payload([mine, other], _ISIN, [_ISIN, _OTHER])
    assert list(applied) == [mine]
    assert "read from the payload of" in reported[0].detail

    applied, reported = split_by_payload([mine, other], None, [])
    assert list(applied) == []
    assert all(NO_PAYLOAD in each.detail for each in reported)


# --- Properties ------------------------------------------------------------------------------

# The rows a property draws corrections for: fiscal years and the 2025
# quarters, with a length the load stores them with and one it does not.
_ROWS: tuple[tuple[Statement, str, int | None], ...] = (
    (_INCOME, "2023-12-31", 12),
    (_INCOME, "2024-12-31", 12),
    (_CASH, "2024-12-31", 12),
    (_BALANCE, "2024-12-31", None),
    (_INCOME, "2025-06-30", 3),
    (_INCOME, "2025-06-30", 6),
    (_CASH, "2025-09-30", 3),
    (_BALANCE, "2025-03-31", None),
)
_FIGURES: Mapping[Statement, tuple[str, ...]] = {
    _INCOME: ("revenue", "net_income"),
    _CASH: ("operating_cash_flow", "capital_expenditure"),
    _BALANCE: ("total_assets", "cash"),
}


def _property_company() -> tuple[list[ReportedRow], list[ReportedRow]]:
    """Return a company whose quarters add up, for the properties."""
    years = _years(cash_2025={"operating_cash_flow": 200, "capital_expenditure": 40})
    interim = [
        *_quarters(_INCOME, revenue=[240, 250, 245, 265], net_income=[25, 25, 25, 25]),
        *_quarters(
            _CASH, operating_cash_flow=[50, 50, 50, 50], capital_expenditure=[10, 10, 10, 10]
        ),
        *_quarters(_BALANCE, total_assets=[4800, 4900, 4950, 5000]),
    ]
    return years, interim


def _values_read() -> dict[tuple[Statement, str, int | None, str], int]:
    """Return the value the load reads for each stored figure of the property company."""
    years, interim = _property_company()
    read: dict[tuple[Statement, str, int | None, str], int] = {}
    for row in _read(years, interim).rows:
        months = row.months if isinstance(row, FlowRow) else None
        for figure, amount in row.figures.items():
            read[(row.statement, row.period_end.isoformat(), months, figure.value)] = amount
    return read


# Its figures pass every check, so what is stored is what the load reads.
_READ: Mapping[tuple[Statement, str, int | None, str], int] = _values_read()


@st.composite
def _corrections(draw: st.DrawFn) -> list[Correction]:
    """Draw a valid file for the property company: one row per figure, no clash on a row."""
    found: list[Correction] = []
    for statement, day, months in draw(st.lists(st.sampled_from(_ROWS), unique=True, max_size=5)):
        whole = [Action.LEAVE_OUT] + ([Action.KEEP] if months in (None, 12) else [])
        if draw(st.booleans()):
            found.append(_fix(statement, day, months, draw(st.sampled_from(whole))))
            continue
        for figure in draw(st.lists(st.sampled_from(_FIGURES[statement]), unique=True, min_size=1)):
            action = draw(st.sampled_from([Action.SET, Action.EMPTY]))
            # Mostly the value the load reads, so that rows are applied;
            # sometimes another, so that they are out of date.
            read = _READ.get((statement, day, months, figure))
            replaces = draw(st.one_of(st.just(read), st.just(read), st.integers(0, 5000)))
            if action is Action.EMPTY and replaces is None:
                replaces = 0
            value = draw(st.integers(1, 10_000)) if action is Action.SET else None
            found.append(_fix(statement, day, months, action, figure, value, replaces))
    return found


@given(_corrections())
def test_every_row_of_the_file_ends_in_exactly_one_finding(corrections: list[Correction]) -> None:
    """Applied or not, with the reason: a row is never silently dropped (ADR 0036)."""
    years, interim = _property_company()

    result = _read(years, interim, *corrections)

    named = Counter(
        (each.statement, each.period_end, each.months, each.figure)
        for each in result.findings
        if each.check in CORRECTION_CHECKS
    )
    assert named == Counter(
        (each.statement, each.period_end, each.months, each.figure) for each in corrections
    )


@given(_corrections())
def test_a_set_that_is_applied_is_stored_with_its_value(corrections: list[Correction]) -> None:
    """Whatever the checks would say of the value."""
    years, interim = _property_company()

    result = _read(years, interim, *corrections)

    applied = {
        (each.statement, each.period_end, each.months, each.figure)
        for each in result.findings
        if each.check is Check.CORRECTED
    }
    for each in corrections:
        if (
            each.action is Action.SET
            and (each.statement, each.period_end, each.months, each.figure) in applied
        ):
            stored = _stored(result, each.statement, each.period_end.isoformat(), each.months)
            assert stored is not None and each.figure is not None
            assert stored[each.figure.value] == each.value


def test_no_rows_leave_the_statements_as_they_were() -> None:
    """The file starts empty, and the load must then store what it stored before."""
    years, interim = _property_company()

    assert _read(years, interim) == company_statements([_payload(years, interim)])
    assert not _checks(_read(years, interim)) & CORRECTION_CHECKS
