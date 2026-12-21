"""Tests for the tables of the statements: what the schema accepts, refuses, and gives back.

They pin ADR 0052's tables and views, with the cases its SQL was first run
on: Home Depot's quarters and running year, Lockheed's cost of sales from two
parts, Disney's corrected sign, Meta's counts by class. The figures are real
where the ADR gives them; the ids are made up.

Author: Emre Tezel
"""

import re
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from pyvalue.db import migrate, packaged_migrations
from pyvalue.db.connection import connect
from pyvalue.statements.figures import (
    ABOVE_ZERO,
    BALANCE_SHEET_FIGURES,
    NEVER_NEGATIVE,
    SHARE_COUNTS,
    STATEMENT_FIGURES,
    Figure,
)

_M: int = 1_000_000

_SEED: tuple[str, ...] = (
    "INSERT INTO company (company_id, name) VALUES (1, 'Home Depot'), (2, 'Lockheed Martin'), "
    "(3, 'Walt Disney'), (4, 'Meta Platforms')",
    "INSERT INTO source VALUES ('SEC', 'The SEC''s EDGAR')",
    "INSERT INTO company_source VALUES ('SEC', '0000354950', 1), ('SEC', '0000936468', 2), "
    "('SEC', '0001744489', 3), ('SEC', '0001326801', 4)",
    "INSERT INTO document VALUES "
    "(10, 'SEC', '0000936468', '0000936468-26-000010', 1, 'yearly', '2025-12-31', '2026-01-29', "
    "'https://www.sec.gov/a.xml', '2026-12-07', '" + "a" * 64 + "', 'xbrl-instance/1'), "
    "(11, 'SEC', '0001326801', '0001326801-26-000011', 1, 'yearly', '2025-12-31', '2026-01-29', "
    "'https://www.sec.gov/b.xml', '2026-12-07', '" + "b" * 64 + "', 'xbrl-instance/1'), "
    "(12, 'SEC', '0001326801', '0001326801-26-000012', 1, 'interim', '2026-09-30', '2026-10-29', "
    "'https://www.sec.gov/c.xml', '2026-12-07', '" + "c" * 64 + "', 'xbrl-instance/1')",
    # Home Depot: a closed year and the running year; net income by quarter.
    "INSERT INTO fiscal_year VALUES (1, '2025-02-03', '2026-02-01'), (1, '2026-02-02', NULL)",
    f"INSERT INTO statement_figure VALUES "
    f"(1, 'net_income', '2025-02-03', '2025-05-04', {3433 * _M}, 'USD', 'stated'), "
    f"(1, 'net_income', '2025-05-05', '2025-08-03', {4551 * _M}, 'USD', 'stated'), "
    f"(1, 'net_income', '2025-08-04', '2025-11-02', {3601 * _M}, 'USD', 'stated'), "
    f"(1, 'net_income', '2025-11-03', '2026-02-01', {2571 * _M}, 'USD', 'subtracted'), "
    f"(1, 'net_income', '2026-02-02', '2026-05-03', {3289 * _M}, 'USD', 'stated'), "
    f"(1, 'net_income', '2026-05-04', '2026-08-02', {4766 * _M}, 'USD', 'stated'), "
    f"(1, 'net_income', '2026-08-03', '2026-11-01', {3713 * _M}, 'USD', 'stated'), "
    # Interest income known for the whole year only: one longer row.
    f"(1, 'interest_income', '2025-02-03', '2026-02-01', {200 * _M}, 'USD', 'stated'), "
    f"(1, 'total_assets', NULL, '2026-02-01', {97000 * _M}, 'USD', 'stated'), "
    # A row made by subtraction may be negative.
    f"(1, 'capital_expenditure', '2026-08-03', '2026-11-01', {-20 * _M}, 'USD', 'subtracted')",
    # Lockheed Martin: cost of sales from two parts, with their trace.
    "INSERT INTO fiscal_year VALUES (2, '2025-01-01', '2025-12-31')",
    f"INSERT INTO statement_figure VALUES "
    f"(2, 'cost_of_revenue', '2025-01-01', '2025-12-31', {68359 * _M}, 'USD', 'sum_of_parts')",
    f"INSERT INTO reported_fact VALUES "
    f"(100, 10, 'us-gaap:CostOfGoodsAndServicesSold', NULL, '2025-01-01', '2025-12-31', 'USD', "
    f"{57020 * _M}, {_M}, 'group', 'srt:ProductOrServiceAxis=us-gaap:ProductMember', NULL), "
    f"(101, 10, 'us-gaap:CostOfGoodsAndServicesSold', NULL, '2025-01-01', '2025-12-31', 'USD', "
    f"{11339 * _M}, {_M}, 'group', 'srt:ProductOrServiceAxis=us-gaap:ServiceMember', NULL)",
    "INSERT INTO figure_source VALUES (2, 'cost_of_revenue', '2025-12-31', 100), "
    "(2, 'cost_of_revenue', '2025-12-31', 101)",
    # Disney: a sign turned by a row of the mapping file.
    f"INSERT INTO statement_figure VALUES "
    f"(3, 'interest_expense', '2022-10-02', '2023-09-30', {1973 * _M}, 'USD', 'sign_corrected')",
    # Meta: counts by class; an average of three and of nine months.
    "INSERT INTO reported_fact VALUES "
    "(200, 11, 'dei:EntityCommonStockSharesOutstanding', NULL, NULL, '2026-01-27', 'shares', "
    "2180000000, NULL, 'group', 'us-gaap:StatementClassOfStockAxis=us-gaap:CommonClassAMember', "
    "NULL), "
    "(201, 11, 'dei:EntityCommonStockSharesOutstanding', NULL, NULL, '2026-01-27', 'shares', "
    "343000000, NULL, 'group', 'us-gaap:StatementClassOfStockAxis=us-gaap:CommonClassBMember', "
    "NULL), "
    "(202, 12, 'us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding', NULL, '2026-07-01', "
    "'2026-09-30', 'shares', 2560000000, NULL, 'group', NULL, NULL), "
    "(203, 12, 'us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding', NULL, '2026-01-01', "
    "'2026-09-30', 'shares', 2570000000, NULL, 'group', NULL, NULL)",
    "INSERT INTO share_count VALUES "
    "(4, 'shares_outstanding_cover', NULL, '2026-01-27', 'us-gaap:CommonClassAMember', "
    "2180000000, 200), "
    "(4, 'shares_outstanding_cover', NULL, '2026-01-27', 'us-gaap:CommonClassBMember', "
    "343000000, 201), "
    "(4, 'diluted_shares_average', '2026-07-01', '2026-09-30', NULL, 2560000000, 202), "
    "(4, 'diluted_shares_average', '2026-01-01', '2026-09-30', NULL, 2570000000, 203)",
)


@pytest.fixture
def seeded(migrated_db: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Yield a migrated database holding the valid example rows."""
    for statement in _SEED:
        migrated_db.execute(statement)
    yield migrated_db


def _figure(values: str) -> str:
    """Return an insert of one row of statement_figure."""
    return f"INSERT INTO statement_figure VALUES ({values})"


def _count(values: str) -> str:
    """Return an insert of one row of share_count."""
    return f"INSERT INTO share_count VALUES ({values})"


@pytest.mark.parametrize(
    "statement",
    [
        pytest.param(
            _figure("1, 'cash', '2025-02-03', '2026-02-01', 1, 'USD', 'stated'"),
            id="balance with a first day",
        ),
        pytest.param(
            _figure("1, 'revenue', NULL, '2026-02-01', 1, 'USD', 'stated'"),
            id="flow without a first day",
        ),
        pytest.param(
            _figure("1, 'ebitda', '2025-02-03', '2026-02-01', 1, 'USD', 'worked_out'"),
            id="unknown figure",
        ),
        pytest.param(
            _figure("1, 'capital_expenditure', '2025-02-03', '2026-02-01', -5, 'USD', 'stated'"),
            id="stated negative capex",
        ),
        pytest.param(
            _figure("1, 'cash', NULL, '2025-11-02', -5, 'USD', 'worked_out'"),
            id="worked-out negative cash",
        ),
        pytest.param(
            _figure("1, 'total_assets', NULL, '2025-11-02', 0, 'USD', 'stated'"),
            id="total assets of zero",
        ),
        pytest.param(
            _figure("1, 'revenue', '2025-02-03', '2025-05-04', 1, 'usd', 'stated'"),
            id="currency in lower case",
        ),
        pytest.param(
            _figure("1, 'revenue', '2025-02-03', '2025-05-04', 1, 'USD', 'guessed'"),
            id="unknown way of finding",
        ),
        pytest.param(
            _figure("1, 'revenue', '2025-05-04', '2025-02-03', 1, 'USD', 'stated'"),
            id="period ends before it starts",
        ),
        pytest.param(
            _figure("1, 'revenue', '2025-02-03', '2025-02-30', 1, 'USD', 'stated'"),
            id="day that does not exist",
        ),
        pytest.param(
            _figure("1, 'goodwill', NULL, '2025-11-02', 5, 'USD', 'subtracted'"),
            id="balance made by subtraction",
        ),
        pytest.param(
            _figure("1, 'net_income', '2026-08-03', '2026-11-01', 1, 'USD', 'stated'"),
            id="same figure and day twice",
        ),
        pytest.param(
            _figure("99, 'revenue', '2025-02-03', '2025-05-04', 1, 'USD', 'stated'"),
            id="company that does not exist",
        ),
        pytest.param(
            "INSERT INTO fiscal_year VALUES (1, '2027-02-01', NULL)", id="second running year"
        ),
        pytest.param(
            "INSERT INTO fiscal_year VALUES (2, '2026-12-31', '2026-01-01')",
            id="year ends before it starts",
        ),
        pytest.param(
            "INSERT INTO fiscal_year VALUES (2, '2025-06-30', '2025-12-31')",
            id="two years ending on one day",
        ),
        pytest.param(
            _count("4, 'shares_outstanding', NULL, '2025-12-31', NULL, 0, 200"),
            id="count of zero",
        ),
        pytest.param(
            _count("4, 'diluted_shares_average', NULL, '2026-09-30', NULL, 5, 202"),
            id="average without a period",
        ),
        pytest.param(
            _count("4, 'shares_outstanding', '2026-01-01', '2026-09-30', NULL, 5, 202"),
            id="count on a day with a period",
        ),
        pytest.param(
            _count(
                "4, 'shares_outstanding_cover', NULL, '2026-01-27', "
                "'us-gaap:CommonClassAMember', 5, 200"
            ),
            id="same count twice",
        ),
        pytest.param(
            _count("4, 'shares_outstanding', NULL, '2025-12-31', NULL, 5, 999"),
            id="count of an unknown fact",
        ),
        pytest.param(
            "INSERT INTO figure_source VALUES (2, 'revenue', '2025-12-31', 100)",
            id="trace to a missing figure",
        ),
        pytest.param(
            "INSERT INTO figure_source VALUES (2, 'cost_of_revenue', '2025-12-31', 999)",
            id="trace to a missing fact",
        ),
        pytest.param(
            "INSERT INTO figure_source VALUES (2, 'cost_of_revenue', '2025-12-31', 100)",
            id="same trace twice",
        ),
        pytest.param(
            "DELETE FROM statement_figure WHERE company_id = 2 AND figure = 'cost_of_revenue'",
            id="delete a traced figure",
        ),
        pytest.param(
            "DELETE FROM reported_fact WHERE fact_id = 100", id="delete a fact a figure rests on"
        ),
    ],
)
def test_the_schema_refuses_what_adr_0052_forbids(
    seeded: sqlite3.Connection, statement: str
) -> None:
    """Each statement is refused by the constraint meant for it."""
    with pytest.raises(sqlite3.IntegrityError):
        seeded.execute(statement)


def test_an_amount_with_a_fraction_is_refused(seeded: sqlite3.Connection) -> None:
    """A strict table does not store 1.5 as an amount (ADR 0043)."""
    with pytest.raises(sqlite3.Error, match="cannot store"):
        seeded.execute(_figure("1, 'revenue', '2025-02-03', '2025-05-04', 1.5, 'USD', 'stated'"))


def test_a_fiscal_year_figure_adds_the_years_rows_and_takes_a_balance_on_its_last_day(
    seeded: sqlite3.Connection,
) -> None:
    """Home Depot's net income of 2025 from four rows; the running year gives nothing."""
    rows = seeded.execute(
        "SELECT company_id, last_day, figure, amount, currency, rows FROM fiscal_year_figure "
        "ORDER BY company_id, figure"
    ).fetchall()

    assert rows == [
        (1, "2026-02-01", "interest_income", 200 * _M, "USD", 1),
        (1, "2026-02-01", "net_income", 14156 * _M, "USD", 4),
        (1, "2026-02-01", "total_assets", 97000 * _M, "USD", 1),
        (2, "2025-12-31", "cost_of_revenue", 68359 * _M, "USD", 1),
    ]


def test_a_year_with_a_gap_or_two_currencies_gives_no_flow_figure(
    seeded: sqlite3.Connection,
) -> None:
    """Rows that do not cover the whole year, in one currency, make no year."""
    seeded.execute("DELETE FROM statement_figure WHERE company_id = 1 AND last_day = '2025-08-03'")
    seeded.execute(
        "UPDATE statement_figure SET currency = 'EUR' "
        "WHERE company_id = 2 AND figure = 'cost_of_revenue'"
    )
    seeded.execute("DELETE FROM figure_source")
    seeded.execute(
        _figure(f"2, 'revenue', '2025-01-01', '2025-06-30', {37000 * _M}, 'USD', 'stated'")
    )
    seeded.execute(
        _figure(f"2, 'revenue', '2025-07-01', '2025-12-31', {38048 * _M}, 'EUR', 'subtracted'")
    )

    figures = {
        (company, figure)
        for company, figure in seeded.execute("SELECT company_id, figure FROM fiscal_year_figure")
    }

    assert (1, "net_income") not in figures
    assert (2, "revenue") not in figures
    assert (2, "cost_of_revenue") in figures


def test_the_statement_views_lay_the_figures_out_by_period(seeded: sqlite3.Connection) -> None:
    """A figure whose row covers another period is on its own line."""
    lines = seeded.execute(
        "SELECT first_day, last_day, net_income, interest_income FROM income_statement "
        "WHERE company_id = 1 ORDER BY last_day, first_day"
    ).fetchall()
    balance = seeded.execute(
        "SELECT company_id, last_day, total_assets FROM balance_sheet"
    ).fetchall()
    cash_flows = seeded.execute(
        "SELECT last_day, capital_expenditure FROM cash_flow_statement"
    ).fetchall()

    assert ("2025-02-03", "2026-02-01", None, 200 * _M) in lines
    assert ("2025-11-03", "2026-02-01", 2571 * _M, None) in lines
    assert len(lines) == 8
    assert balance == [(1, "2026-02-01", 97000 * _M)]
    assert cash_flows == [("2026-11-01", -20 * _M)]


@pytest.mark.parametrize(
    ("query", "index"),
    [
        (
            "SELECT amount FROM statement_figure WHERE company_id = 1 AND figure = 'net_income' "
            "ORDER BY last_day",
            "sqlite_autoindex_statement_figure_1",
        ),
        ("SELECT * FROM figure_source WHERE fact_id = 100", "figure_source_fact_id"),
        ("SELECT * FROM share_count WHERE fact_id = 200", "share_count_fact_id"),
    ],
)
def test_each_lookup_searches_the_index_named_for_it(
    seeded: sqlite3.Connection, query: str, index: str
) -> None:
    """ADR 0052's indexes serve the lookups they were made for."""
    plan = " ".join(row[3] for row in seeded.execute(f"EXPLAIN QUERY PLAN {query}"))

    assert f"USING INDEX {index}" in plan or f"USING COVERING INDEX {index}" in plan


def _listed(connection: sqlite3.Connection, table: str, marker: str) -> set[str]:
    """Return the quoted names of the list that follows a marker in a table's SQL."""
    sql = connection.execute("SELECT sql FROM sqlite_schema WHERE name = ?", (table,)).fetchone()[0]
    start = sql.index(marker) + len(marker)
    return set(re.findall(r"'([^']+)'", sql[start : sql.index(")", start)]))


def test_the_figures_of_the_code_are_the_figures_of_the_schema(
    migrated_db: sqlite3.Connection,
) -> None:
    """ADR 0052: a test holds the code's list of figures and the schema's together."""
    figure = _listed(migrated_db, "statement_figure", "CHECK (figure IN")
    balance = _listed(migrated_db, "statement_figure", "CHECK ((first_day IS NULL) = (figure IN")
    negative = _listed(
        migrated_db, "statement_figure", "OR found_as = 'subtracted' OR figure NOT IN"
    )
    positive = _listed(migrated_db, "statement_figure", "CHECK (amount > 0 OR figure NOT IN")
    counts = _listed(migrated_db, "share_count", "CHECK (figure IN")

    assert figure == {each.value for each in STATEMENT_FIGURES}
    assert balance == {each.value for each in BALANCE_SHEET_FIGURES}
    assert negative == {each.value for each in NEVER_NEGATIVE}
    assert positive == {each.value for each in ABOVE_ZERO}
    assert counts == {each.value for each in SHARE_COUNTS}


# --- migration 0004: one more figure (ADR 0076) -------------------------------

# The row the schema of migration 0003 refuses and that of migration 0004
# takes: Home Depot's non-operating line of a year, a net expense.
_NONOPERATING: str = (
    f"1, 'nonoperating_income', '2025-02-03', '2026-02-01', {-5 * _M}, 'USD', 'stated'"
)


def test_the_new_figure_is_a_flow_that_may_be_negative() -> None:
    """ADR 0076: the non-operating line adds to profit or takes away, period by period."""
    assert Figure.NONOPERATING_INCOME in STATEMENT_FIGURES
    assert Figure.NONOPERATING_INCOME not in BALANCE_SHEET_FIGURES
    assert Figure.NONOPERATING_INCOME not in NEVER_NEGATIVE


def test_migration_0004_keeps_every_row_and_takes_the_new_figure(database_path: Path) -> None:
    """The table is built again for one more name, and nothing in it is lost."""
    migrations = packaged_migrations()
    migrate(database_path, migrations[:3])
    connection = connect(database_path)
    try:
        for statement in _SEED:
            connection.execute(statement)
        figures = connection.execute(
            "SELECT company_id, figure, first_day, last_day, amount, currency, found_as "
            "FROM statement_figure ORDER BY company_id, figure, last_day"
        ).fetchall()
        traces = connection.execute(
            "SELECT company_id, figure, last_day, fact_id FROM figure_source ORDER BY fact_id"
        ).fetchall()
        # The schema before the migration does not know the figure.
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            connection.execute(_figure(_NONOPERATING))
    finally:
        connection.close()

    report = migrate(database_path, migrations[:4])

    assert [each.label for each in report.applied] == [
        "0004_statement_figure_takes_nonoperating_income"
    ]
    connection = connect(database_path)
    try:
        assert (
            connection.execute(
                "SELECT company_id, figure, first_day, last_day, amount, currency, found_as "
                "FROM statement_figure ORDER BY company_id, figure, last_day"
            ).fetchall()
            == figures
        )
        assert (
            connection.execute(
                "SELECT company_id, figure, last_day, fact_id FROM figure_source ORDER BY fact_id"
            ).fetchall()
            == traces
        )
        assert len(figures) == 12
        assert len(traces) == 2
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        # The rebuilt table is strict, takes the new name, and still refuses another.
        assert connection.execute(
            "SELECT strict FROM pragma_table_list WHERE name = 'statement_figure'"
        ).fetchall() == [(1,)]
        connection.execute(_figure(_NONOPERATING))
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            connection.execute(
                _figure("1, 'made_up', '2025-02-03', '2026-02-01', 1, 'USD', 'stated'")
            )
        # A trace still holds its figure's row in place: the reference survived the rebuild.
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            connection.execute("DELETE FROM statement_figure WHERE figure = 'cost_of_revenue'")
    finally:
        connection.close()


def test_the_income_statement_view_shows_the_new_figure(seeded: sqlite3.Connection) -> None:
    """The view lays the non-operating line out beside the other figures of its period."""
    seeded.execute(_figure(_NONOPERATING))

    line = seeded.execute(
        "SELECT nonoperating_income, interest_income, net_income FROM income_statement "
        "WHERE company_id = 1 AND first_day = '2025-02-03' AND last_day = '2026-02-01'"
    ).fetchall()
    year = seeded.execute(
        "SELECT amount, rows FROM fiscal_year_figure "
        "WHERE company_id = 1 AND figure = 'nonoperating_income'"
    ).fetchall()

    assert line == [(-5 * _M, 200 * _M, None)]
    assert year == [(-5 * _M, 1)]


# --- migration 0005: working capital added (ADR 0085) ---------------------------

# The row the schema of migration 0004 refuses and that of migration 0005
# takes: Home Depot's working capital of a year, money it released.
_WORKING_CAPITAL: str = (
    f"1, 'working_capital_added', '2025-02-03', '2026-02-01', {-7 * _M}, 'USD', 'sum_of_parts'"
)


def test_working_capital_added_is_a_flow_that_may_be_negative() -> None:
    """ADR 0085: a business ties working capital up in one year and releases it in another."""
    assert Figure.WORKING_CAPITAL_ADDED in STATEMENT_FIGURES
    assert Figure.WORKING_CAPITAL_ADDED not in BALANCE_SHEET_FIGURES
    assert Figure.WORKING_CAPITAL_ADDED not in NEVER_NEGATIVE


def test_migration_0005_keeps_every_row_and_takes_working_capital_added(
    database_path: Path,
) -> None:
    """The table is built again for one more name, and nothing in it is lost."""
    migrations = packaged_migrations()
    migrate(database_path, migrations[:4])
    connection = connect(database_path)
    try:
        for statement in _SEED:
            connection.execute(statement)
        connection.execute(_figure(_NONOPERATING))
        figures = connection.execute(
            "SELECT company_id, figure, first_day, last_day, amount, currency, found_as "
            "FROM statement_figure ORDER BY company_id, figure, last_day"
        ).fetchall()
        traces = connection.execute(
            "SELECT company_id, figure, last_day, fact_id FROM figure_source ORDER BY fact_id"
        ).fetchall()
        # The schema before the migration does not know the figure.
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            connection.execute(_figure(_WORKING_CAPITAL))
    finally:
        connection.close()

    report = migrate(database_path, migrations[:5])

    assert [each.label for each in report.applied] == [
        "0005_statement_figure_takes_working_capital_added"
    ]
    connection = connect(database_path)
    try:
        assert (
            connection.execute(
                "SELECT company_id, figure, first_day, last_day, amount, currency, found_as "
                "FROM statement_figure ORDER BY company_id, figure, last_day"
            ).fetchall()
            == figures
        )
        assert (
            connection.execute(
                "SELECT company_id, figure, last_day, fact_id FROM figure_source ORDER BY fact_id"
            ).fetchall()
            == traces
        )
        assert len(figures) == 13
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        # The rebuilt table is strict, takes the new name, and still refuses another.
        assert connection.execute(
            "SELECT strict FROM pragma_table_list WHERE name = 'statement_figure'"
        ).fetchall() == [(1,)]
        connection.execute(_figure(_WORKING_CAPITAL))
        with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
            connection.execute(
                _figure("1, 'made_up', '2025-02-03', '2026-02-01', 1, 'USD', 'stated'")
            )
        # A trace still holds its figure's row in place: the reference survived the rebuild.
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY constraint failed"):
            connection.execute("DELETE FROM statement_figure WHERE figure = 'cost_of_revenue'")
    finally:
        connection.close()


def test_the_cash_flow_statement_view_shows_working_capital_added(
    seeded: sqlite3.Connection,
) -> None:
    """The view lays the figure out beside the other cash-flow figures of its period."""
    seeded.execute(_figure(_WORKING_CAPITAL))

    line = seeded.execute(
        "SELECT working_capital_added FROM cash_flow_statement "
        "WHERE company_id = 1 AND first_day = '2025-02-03' AND last_day = '2026-02-01'"
    ).fetchall()
    year = seeded.execute(
        "SELECT amount, rows FROM fiscal_year_figure "
        "WHERE company_id = 1 AND figure = 'working_capital_added'"
    ).fetchall()

    assert line == [(-7 * _M,)]
    assert year == [(-7 * _M, 1)]
