"""Tests for the repositories of the statements layer: four tables, written by the load.

Each repository adds what the statements load writes and removes it all
again (ADR 0055). The rows are read back with ``sqlite3``, as the tests of
``pyvalue.db`` alone may.

Author: Emre Tezel
"""

from datetime import date

import pytest

from pyvalue.db import (
    CompanySource,
    Consolidation,
    ConstraintError,
    Database,
    Document,
    DocumentKind,
    FigureSource,
    FiscalYear,
    FoundAs,
    ReportedFact,
    ShareCount,
    Source,
    StatementFigure,
)
from pyvalue.db.connection import connect

_M: int = 1_000_000


@pytest.fixture
def filled(database: Database) -> Database:
    """Return Lockheed's year 2025, its cost of sales from two facts, and a share count."""
    with database.unit_of_work() as work:
        lockheed = work.companies.add("Lockheed Martin Corp", None).company_id
        work.sources.add(Source("SEC", "The SEC's EDGAR"))
        work.company_sources.add_many([CompanySource("SEC", "0000936468", lockheed)])
        work.documents.add_many(
            [
                Document(
                    1,
                    "SEC",
                    "0000936468",
                    "0000936468-26-000010",
                    True,
                    DocumentKind.YEARLY,
                    date(2025, 12, 31),
                    date(2026, 1, 29),
                    "https://www.sec.gov/lmt-20251231_htm.xml",
                    date(2026, 12, 7),
                    "d" * 64,
                    "xbrl-instance/1",
                )
            ]
        )
        work.reported_facts.add_many(
            ReportedFact(
                fact_id,
                1,
                tag,
                None,
                start,
                date(2025, 12, 31),
                unit,
                value,
                _M,
                Consolidation.GROUP,
                breakdown,
                None,
            )
            for fact_id, tag, start, unit, value, breakdown in (
                (
                    1,
                    "us-gaap:CostOfGoodsAndServicesSold",
                    date(2025, 1, 1),
                    "USD",
                    57020 * _M,
                    "srt:ProductOrServiceAxis=us-gaap:ProductMember",
                ),
                (
                    2,
                    "us-gaap:CostOfGoodsAndServicesSold",
                    date(2025, 1, 1),
                    "USD",
                    11339 * _M,
                    "srt:ProductOrServiceAxis=us-gaap:ServiceMember",
                ),
                (3, "us-gaap:CommonStockSharesOutstanding", None, "shares", 231 * _M, None),
            )
        )
        work.fiscal_years.add_many(
            [
                FiscalYear(lockheed, date(2025, 1, 1), date(2025, 12, 31)),
                FiscalYear(lockheed, date(2026, 1, 1), None),
            ]
        )
        work.statement_figures.add_many(
            [
                StatementFigure(
                    lockheed,
                    "cost_of_revenue",
                    date(2025, 1, 1),
                    date(2025, 12, 31),
                    68359 * _M,
                    "USD",
                    FoundAs.SUM_OF_PARTS,
                )
            ]
        )
        work.figure_sources.add_many(
            FigureSource(lockheed, "cost_of_revenue", date(2025, 12, 31), fact_id)
            for fact_id in (1, 2)
        )
        work.share_counts.add_many(
            [
                ShareCount(
                    lockheed, "shares_outstanding", None, date(2025, 12, 31), None, 231 * _M, 3
                )
            ]
        )
    return database


def _rows(database: Database, query: str) -> list[tuple[str | int | None, ...]]:
    """Read rows back."""
    connection = connect(database.path)
    try:
        return connection.execute(query).fetchall()
    finally:
        connection.close()


def test_the_rows_are_stored_as_given(filled: Database) -> None:
    """Days as ISO dates; a running year without a last day; how a figure was found."""
    assert _rows(filled, "SELECT * FROM fiscal_year ORDER BY first_day") == [
        (1, "2025-01-01", "2025-12-31"),
        (1, "2026-01-01", None),
    ]
    assert _rows(filled, "SELECT * FROM statement_figure") == [
        (1, "cost_of_revenue", "2025-01-01", "2025-12-31", 68359 * _M, "USD", "sum_of_parts")
    ]
    assert _rows(filled, "SELECT fact_id FROM figure_source ORDER BY fact_id") == [(1,), (2,)]
    assert _rows(filled, "SELECT * FROM share_count") == [
        (1, "shares_outstanding", None, "2025-12-31", None, 231 * _M, 3)
    ]
    assert _rows(filled, "SELECT amount FROM fiscal_year_figure") == [(68359 * _M,)]


def test_a_figure_the_schema_forbids_is_refused(filled: Database) -> None:
    """A stated negative capital expenditure: a sign error is left out by the load, not stored."""
    with pytest.raises(ConstraintError, match="statement_figure"), filled.unit_of_work() as work:
        work.statement_figures.add_many(
            [
                StatementFigure(
                    1,
                    "capital_expenditure",
                    date(2025, 1, 1),
                    date(2025, 12, 31),
                    -5,
                    "USD",
                    FoundAs.STATED,
                )
            ]
        )


def test_removing_everything_in_order_empties_the_four_tables(filled: Database) -> None:
    """The load empties them before it works the figures out again (ADR 0055)."""
    with filled.unit_of_work() as work:
        work.figure_sources.remove_all()
        work.share_counts.remove_all()
        work.statement_figures.remove_all()
        work.fiscal_years.remove_all()

    for table in ("figure_source", "share_count", "statement_figure", "fiscal_year"):
        assert _rows(filled, f"SELECT count(*) FROM {table}") == [(0,)]


def test_a_traced_figure_cannot_be_removed_before_its_trace(filled: Database) -> None:
    """Nothing is deleted implicitly."""
    with pytest.raises(ConstraintError, match="statement_figure"), filled.unit_of_work() as work:
        work.statement_figures.remove_all()
