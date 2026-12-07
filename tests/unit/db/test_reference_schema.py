"""Tests for ``company`` and ``instrument``, and for what the schema holds as a whole.

They pin what ADR 0001 (company) and ADR 0003 (instrument) promise: which
rows the database accepts, which it refuses and by which constraint, and
which index each lookup uses.

Author: Emre Tezel
"""

import sqlite3
from collections.abc import Iterator

import pytest

# Valid rows, the examples the ADRs use. Ids are assigned in insertion order:
#   company    1 Berkshire, 2 Alphabet, 3 SAP, 4 Toyota, 5 and 6 without an LEI
#   instrument 1 Berkshire B, 2 Alphabet A, 3 Alphabet C, 4 SAP, 5 Toyota, 6 SK hynix
_SEED: tuple[str, ...] = (
    "INSERT INTO company (name, lei) VALUES "
    "('Berkshire Hathaway Inc', '5493000C01ZX7D35SD85'), ('Alphabet Inc', '5493006MHB84DD0ZWV18'), "
    "('SAP SE', '529900D6BF99LW9R2E68'), ('Toyota Motor Corp', '5493006W3QUS5LMH6R84'), "
    "('No LEI Co', NULL), ('Other No LEI Co', NULL)",
    "INSERT INTO instrument (company_id, isin) VALUES "
    "(1, 'US0846707026'), (2, 'US02079K3059'), (2, 'US02079K1079'), "
    "(3, 'DE0007164600'), (4, 'JP3633400001'), (5, 'KR7000660001')",
)

_CHECK = "CHECK constraint failed"
_FOREIGN_KEY = "FOREIGN KEY constraint failed"
_STRICT = "cannot store"


@pytest.fixture
def seeded(migrated_db: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Yield a migrated database holding the valid example rows."""
    for statement in _SEED:
        migrated_db.execute(statement)
    yield migrated_db


def test_schema_has_exactly_the_agreed_tables(migrated_db: sqlite3.Connection) -> None:
    """The migrations create the tables of ADR 0042, ADR 0041 and ADR 0052, their indexes and views.

    The constraints of ``fund`` and ``holding`` are tested in
    ``universe/test_fund_holding_schema.py``, those of the documents and the
    statements in ``documents/`` and ``statements/``.
    """
    rows = migrated_db.execute(
        "SELECT type, name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ).fetchall()

    assert rows == [
        ("index", "company_source_company_id"),
        ("index", "document_filer"),
        ("index", "figure_source_fact_id"),
        ("index", "fiscal_year_running"),
        ("index", "holding_instrument_id"),
        ("index", "instrument_company_id"),
        ("index", "reported_fact_once"),
        ("index", "share_count_fact_id"),
        ("index", "share_count_once"),
        ("table", "company"),
        ("table", "company_source"),
        ("table", "document"),
        ("table", "figure_source"),
        ("table", "fiscal_year"),
        ("table", "fund"),
        ("table", "holding"),
        ("table", "instrument"),
        ("table", "reported_fact"),
        ("table", "schema_migration"),
        ("table", "share_count"),
        ("table", "source"),
        ("table", "statement_figure"),
        ("view", "balance_sheet"),
        ("view", "cash_flow_statement"),
        ("view", "fiscal_year_figure"),
        ("view", "income_statement"),
    ]


def test_every_table_is_strict(migrated_db: sqlite3.Connection) -> None:
    """No table stores a value of the wrong kind as it came (ADR 0043).

    The history table is among them: the migration run creates it, not a
    migration file.
    """
    tables = migrated_db.execute(
        "SELECT name, strict FROM pragma_table_list "
        "WHERE schema = 'main' AND type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()

    assert len(tables) == 13
    assert [name for name, strict in tables if not strict] == []


def test_a_whole_number_written_as_a_fraction_is_stored_as_a_whole_number(
    seeded: sqlite3.Connection,
) -> None:
    """Strict refuses a loss, not a spelling: 1.0 is the company with id 1."""
    seeded.execute("INSERT INTO instrument (company_id, isin) VALUES (1.0, 'US0846701086')")

    row = seeded.execute(
        "SELECT typeof(company_id), company_id FROM instrument WHERE isin = 'US0846701086'"
    ).fetchone()
    assert row == ("integer", 1)


def _company(values: str) -> str:
    return f"INSERT INTO company (name, lei) VALUES ({values})"


def _instrument(values: str) -> str:
    return f"INSERT INTO instrument (company_id, isin) VALUES ({values})"


def _unique(columns: str) -> str:
    return f"UNIQUE constraint failed: {columns}"


def _not_null(column: str) -> str:
    return f"NOT NULL constraint failed: {column}"


# Each case: what is wrong, the statement the database must refuse, and the
# constraint that refuses it.
_REFUSED: list[tuple[str, str, str]] = [
    # company
    (
        "company: repeated legal-entity identifier",
        _company("'Copy', '5493000C01ZX7D35SD85'"),
        _unique("company.lei"),
    ),
    ("company: identifier of 19 characters", _company("'Short', '5493000C01ZX7D35SD8'"), _CHECK),
    ("company: identifier of 21 characters", _company("'Long', '5493000C01ZX7D35SD855'"), _CHECK),
    ("company: lower-case identifier", _company("'Lower', '5493000c01zx7d35sd85'"), _CHECK),
    (
        "company: identifier not ending in two digits",
        _company("'Letters', '5493000C01ZX7D35SDAB'"),
        _CHECK,
    ),
    ("company: empty identifier in place of none", _company("'Empty', ''"), _CHECK),
    ("company: empty name", _company("'', NULL"), _CHECK),
    ("company: padded name", _company("'  Padded ', NULL"), _CHECK),
    (
        "company: no name",
        "INSERT INTO company (lei) VALUES ('529900T8BM49AURSDO55')",
        _not_null("company.name"),
    ),
    # instrument
    (
        "instrument: repeated ISIN, same company",
        _instrument("1, 'US0846707026'"),
        _unique("instrument.isin"),
    ),
    (
        "instrument: repeated ISIN, another company",
        _instrument("5, 'US0846707026'"),
        _unique("instrument.isin"),
    ),
    ("instrument: ISIN of 11 characters", _instrument("1, 'US084670108'"), _CHECK),
    ("instrument: ISIN of 13 characters", _instrument("1, 'US08467010860'"), _CHECK),
    ("instrument: ISIN starting with a digit", _instrument("1, '0S0846701086'"), _CHECK),
    ("instrument: ISIN ending in a letter", _instrument("1, 'US084670108X'"), _CHECK),
    ("instrument: lower-case ISIN", _instrument("1, 'us0846701086'"), _CHECK),
    ("instrument: ISIN with a space", _instrument("1, 'US08467 01086'"), _CHECK),
    ("instrument: unknown company", _instrument("99, 'US0846701086'"), _FOREIGN_KEY),
    ("instrument: company in words", _instrument("'one', 'US0846701086'"), _STRICT),
    ("instrument: company with a fraction", _instrument("1.5, 'US0846701086'"), _STRICT),
    ("company: name as bytes", _company("x'4142', NULL"), _STRICT),
    (
        "instrument: no ISIN",
        "INSERT INTO instrument (company_id) VALUES (1)",
        _not_null("instrument.isin"),
    ),
    (
        "instrument: no company",
        "INSERT INTO instrument (isin) VALUES ('US0846701086')",
        _not_null("instrument.company_id"),
    ),
    (
        "instrument: moved to an unknown company",
        "UPDATE instrument SET company_id = 99 WHERE instrument_id = 1",
        _FOREIGN_KEY,
    ),
    (
        "instrument: ISIN changed to one in use",
        "UPDATE instrument SET isin = 'US02079K3059' WHERE instrument_id = 1",
        _unique("instrument.isin"),
    ),
    # nothing is deleted implicitly
    (
        "delete: company that still has instruments",
        "DELETE FROM company WHERE company_id = 1",
        _FOREIGN_KEY,
    ),
]


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [pytest.param(statement, constraint, id=case) for case, statement, constraint in _REFUSED],
)
def test_invalid_row_is_refused(
    seeded: sqlite3.Connection, statement: str, constraint: str
) -> None:
    """The database refuses the row, and by the constraint the ADR names."""
    with pytest.raises(sqlite3.IntegrityError, match=constraint):
        seeded.execute(statement)


def test_company_can_have_several_instruments(seeded: sqlite3.Connection) -> None:
    """Alphabet's two share classes are two instruments of one company."""
    rows = seeded.execute(
        "SELECT isin FROM instrument WHERE company_id = 2 ORDER BY instrument_id"
    ).fetchall()

    assert rows == [("US02079K3059",), ("US02079K1079",)]


def test_several_companies_may_lack_a_legal_entity_identifier(seeded: sqlite3.Connection) -> None:
    """UNIQUE on the identifier does not stop more than one company having none."""
    (count,) = seeded.execute("SELECT count(*) FROM company WHERE lei IS NULL").fetchone()

    assert count == 2


def test_isin_can_change_in_place(seeded: sqlite3.Connection) -> None:
    """A new ISIN after a corporate action keeps the instrument's id and its company."""
    seeded.execute("UPDATE instrument SET isin = 'US0846701086' WHERE instrument_id = 1")

    row = seeded.execute(
        "SELECT instrument_id, company_id FROM instrument WHERE isin = 'US0846701086'"
    ).fetchone()
    assert row == (1, 1)


def test_an_instrument_nothing_points_at_can_be_deleted(seeded: sqlite3.Connection) -> None:
    """RESTRICT guards rows that are referenced, not every row."""
    seeded.execute("DELETE FROM instrument WHERE instrument_id = 6")

    (count,) = seeded.execute("SELECT count(*) FROM instrument").fetchone()
    assert count == 5


def test_ids_are_never_reused(seeded: sqlite3.Connection) -> None:
    """An id in an old output file can never come to mean a different company."""
    seeded.execute("DELETE FROM company WHERE company_id = 6")
    cursor = seeded.execute("INSERT INTO company (name) VALUES ('Newcomer')")

    assert cursor.lastrowid == 7


# Each case: a lookup an ADR names as the reason for an index, and the index it must use.
_LOOKUPS: list[tuple[str, str, tuple[str | int, ...], str]] = [
    (
        "instrument by ISIN",
        "SELECT instrument_id, company_id FROM instrument WHERE isin = ?",
        ("US0846707026",),
        "sqlite_autoindex_instrument_1",
    ),
    (
        "instruments of a company",
        "SELECT instrument_id, isin FROM instrument WHERE company_id = ?",
        (2,),
        "instrument_company_id",
    ),
    (
        "company by legal-entity identifier",
        "SELECT company_id FROM company WHERE lei = ?",
        ("5493000C01ZX7D35SD85",),
        "sqlite_autoindex_company_1",
    ),
]


@pytest.mark.parametrize(
    ("query", "parameters", "index"),
    [
        pytest.param(query, parameters, index, id=case)
        for case, query, parameters, index in _LOOKUPS
    ],
)
def test_lookup_uses_its_index(
    seeded: sqlite3.Connection, query: str, parameters: tuple[str | int, ...], index: str
) -> None:
    """Every index in the ADRs is justified by a query; this checks the query uses it."""
    plan = [str(row[3]) for row in seeded.execute(f"EXPLAIN QUERY PLAN {query}", parameters)]

    assert len(plan) == 1
    assert plan[0].startswith("SEARCH"), plan
    assert index in plan[0], plan
