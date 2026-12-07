"""Tests for the repositories of the documents layer: four tables, written by the load.

Each repository adds what the statements load writes and removes it all
again (ADR 0055). The rows are read back with ``sqlite3``, as the tests of
``pyvalue.db`` alone may.

Author: Emre Tezel
"""

from dataclasses import replace
from datetime import date

import pytest

from pyvalue.db import (
    CompanySource,
    Consolidation,
    ConstraintError,
    Database,
    Document,
    DocumentKind,
    ReportedFact,
    Source,
)
from pyvalue.db.connection import connect


def _document(document_id: int, checksum: str) -> Document:
    """Return a made-up yearly report of Apple."""
    return Document(
        document_id=document_id,
        source_code="SEC",
        source_identifier="0000320193",
        source_document_id=f"0000320193-26-00002{document_id}",
        tagged=True,
        kind=DocumentKind.YEARLY,
        period_end=date(2026, 9, 26),
        published_on=date(2026, 11, 3),
        address="https://www.sec.gov/Archives/edgar/data/320193/aapl-20260926_htm.xml",
        fetched_on=date(2026, 12, 7),
        checksum=checksum * 64,
        read_by="xbrl-instance/1",
    )


def _fact(fact_id: int, tag: str, breakdown: str | None = None) -> ReportedFact:
    """Return a made-up fact of the first document."""
    return ReportedFact(
        fact_id=fact_id,
        document_id=1,
        tag=tag,
        label=None,
        period_start=date(2025, 9, 28),
        period_end=date(2026, 9, 26),
        unit="USD",
        value=478834000000,
        rounded_to=1000000,
        consolidation=Consolidation.GROUP,
        breakdown=breakdown,
        page=None,
    )


@pytest.fixture
def filled(database: Database) -> Database:
    """Return a database holding a source, Apple's number, a document and two facts."""
    with database.unit_of_work() as work:
        apple = work.companies.add("Apple Inc", None)
        work.sources.add(Source("SEC", "The SEC's EDGAR"))
        work.company_sources.add_many([CompanySource("SEC", "0000320193", apple.company_id)])
        work.documents.add_many([_document(1, "a")])
        work.reported_facts.add_many(
            [
                _fact(1, "us-gaap:Revenues"),
                _fact(2, "us-gaap:Revenues", "srt:ProductOrServiceAxis=us-gaap:ProductMember"),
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
    """Days as ISO dates, a yes as 1, the kind and the consolidation as their words."""
    assert _rows(filled, "SELECT * FROM source") == [("SEC", "The SEC's EDGAR")]
    assert _rows(filled, "SELECT * FROM company_source") == [("SEC", "0000320193", 1)]
    assert _rows(filled, "SELECT document_id, tagged, kind, period_end, read_by FROM document") == [
        (1, 1, "yearly", "2026-09-26", "xbrl-instance/1")
    ]
    assert _rows(
        filled,
        "SELECT fact_id, period_start, period_end, consolidation, breakdown FROM reported_fact",
    ) == [
        (1, "2025-09-28", "2026-09-26", "group", None),
        (2, "2025-09-28", "2026-09-26", "group", "srt:ProductOrServiceAxis=us-gaap:ProductMember"),
    ]


def test_a_figure_stated_twice_by_one_document_is_refused(filled: Database) -> None:
    """ADR 0041: a document states a figure once."""
    with pytest.raises(ConstraintError, match="reported_fact"), filled.unit_of_work() as work:
        work.reported_facts.add_many([_fact(3, "us-gaap:Revenues")])


def test_a_document_of_a_filer_no_company_stands_behind_is_refused(filled: Database) -> None:
    """The filer must be an identifier of a company."""
    stranger = replace(_document(2, "b"), source_identifier="0000000001")
    with pytest.raises(ConstraintError, match="document"), filled.unit_of_work() as work:
        work.documents.add_many([stranger])


def test_the_same_file_twice_is_refused(filled: Database) -> None:
    """Two documents never stand for one file: the checksum is unique."""
    with pytest.raises(ConstraintError, match="document"), filled.unit_of_work() as work:
        work.documents.add_many([_document(2, "a")])


def test_removing_everything_in_order_empties_the_four_tables(filled: Database) -> None:
    """The load empties them before it reads the files again (ADR 0055)."""
    with filled.unit_of_work() as work:
        work.reported_facts.remove_all()
        work.documents.remove_all()
        work.company_sources.remove_all()
        work.sources.remove_all()

    for table in ("reported_fact", "document", "company_source", "source"):
        assert _rows(filled, f"SELECT count(*) FROM {table}") == [(0,)]


def test_a_document_with_facts_cannot_be_removed_before_them(filled: Database) -> None:
    """Nothing is deleted implicitly."""
    with pytest.raises(ConstraintError, match="document"), filled.unit_of_work() as work:
        work.documents.remove_all()
