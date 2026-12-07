"""Tests for the ``fund`` and ``holding`` tables (ADR 0017, ADR 0021, ADR 0022, ADR 0044).

The tests pin which rows the database accepts, which it refuses and by which
constraint, what happens to holding lines when a fund or an instrument
changes, and which index a lookup uses.

Author: Emre Tezel
"""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from pyvalue.db import migrate, packaged_migrations
from pyvalue.db.connection import connect

_CHECK = "CHECK constraint failed"
_FOREIGN_KEY = "FOREIGN KEY constraint failed"
_UNIQUE = "UNIQUE constraint failed"
_NOT_NULL = "NOT NULL constraint failed"
_STRICT = "cannot store"

# Valid rows. Ids are assigned in insertion order:
#   company    1 SK Hynix, 2 Qfin Holdings
#   instrument 1 SK Hynix, 2 Qfin's ordinary share
#   holding    OMEGA 4 a line with a SEDOL,
#              OMEGA 5 a receipt read as the ordinary share (another ISIN than the instrument's),
#              OMEGA 6 a line in the filer's own category,
#              ALPHA 4 a line of the other fund
# The two funds are made up.
_SEED: tuple[str, ...] = (
    "INSERT INTO company (name, lei) VALUES "
    "('SK hynix Inc', '988400XAIK6XISWQV045'), ('Qfin Holdings Inc', '836800R59NKEPDR6I240')",
    "INSERT INTO instrument (company_id, isin) VALUES (1, 'KR7000660001'), (2, 'KYG8851G1001')",
    "INSERT INTO fund (fund_code, name, sec_series_id, sec_filing_number, holdings_date) VALUES "
    "('OMEGA', 'Omega International Index Fund', 'S000000022', '0000000022-26-000275', "
    "'2026-07-31'), "
    "('ALPHA', 'Alpha World Index Fund', 'S000000011', '0000000011-26-000480', '2026-06-30')",
    "INSERT INTO holding (fund_code, line_number, instrument_id, isin, issuer_name, title, lei, "
    "cusip, sedol, asset_category, currency) VALUES "
    "('OMEGA', 4, 1, 'KR7000660001', 'SK hynix Inc', 'SK HYNIX INC', '988400XAIK6XISWQV045', "
    "NULL, '6450267', 'EC', 'KRW'), "
    "('OMEGA', 5, 2, 'US88557W1018', 'Qfin Holdings Inc', NULL, NULL, '88557W101', NULL, "
    "'EC', 'USD'), "
    "('OMEGA', 6, 2, 'KYG8851G1001', 'Qfin Holdings Inc', NULL, NULL, NULL, NULL, "
    "'OTHER', 'HKD'), "
    "('ALPHA', 4, 1, 'KR7000660001', 'SK hynix Inc', NULL, NULL, NULL, NULL, 'EP', 'USD')",
)


@pytest.fixture
def seeded(migrated_db: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Yield a migrated database holding the valid example rows."""
    for statement in _SEED:
        migrated_db.execute(statement)
    yield migrated_db


def _fund(
    code: str = "'NEW'",
    name: str = "'A fund'",
    series: str = "'S000000001'",
    filing: str = "'0000000001-26-000001'",
    holdings_date: str = "'2026-07-31'",
) -> str:
    """Return an insert of one fund, valid unless an argument makes it otherwise.

    Every argument is a SQL literal, so a test can also pass ``NULL``.
    """
    return (
        "INSERT INTO fund (fund_code, name, sec_series_id, sec_filing_number, holdings_date) "
        f"VALUES ({code}, {name}, {series}, {filing}, {holdings_date})"
    )


def _holding(
    fund: str = "'OMEGA'",
    line: str = "9",
    instrument: str = "1",
    isin: str = "'KR7000660001'",
    name: str = "'SK hynix Inc'",
    title: str = "NULL",
    lei: str = "NULL",
    cusip: str = "NULL",
    sedol: str = "NULL",
    category: str = "'EC'",
    currency: str = "'KRW'",
) -> str:
    """Return an insert of one holding line, valid unless an argument makes it otherwise."""
    return (
        "INSERT INTO holding (fund_code, line_number, instrument_id, isin, issuer_name, title, "
        "lei, cusip, sedol, asset_category, currency) "
        f"VALUES ({fund}, {line}, {instrument}, {isin}, {name}, {title}, {lei}, {cusip}, {sedol}, "
        f"{category}, {currency})"
    )


def test_the_example_rows_are_accepted(seeded: sqlite3.Connection) -> None:
    """Every kind of row ADR 0017 and ADR 0044 describe fits the schema."""
    assert seeded.execute("SELECT COUNT(*) FROM fund").fetchone() == (2,)
    assert seeded.execute("SELECT COUNT(*) FROM holding").fetchone() == (4,)


def test_the_helpers_build_valid_rows(seeded: sqlite3.Connection) -> None:
    """Guard: a refusal below is caused by the one value its test changes."""
    seeded.execute(_fund())
    seeded.execute(_holding())


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        pytest.param(_fund(code="''"), _CHECK, id="empty code"),
        pytest.param(_fund(code="'alpha2'"), _CHECK, id="lower-case code"),
        pytest.param(_fund(code="'AL PHA'"), _CHECK, id="space in the code"),
        pytest.param(_fund(code="NULL"), _NOT_NULL, id="no code"),
        pytest.param(_fund(code="'ALPHA'"), _UNIQUE, id="a code that is taken"),
        # Bytes that spell a valid code pass the check on its shape; the strict
        # table refuses them (ADR 0043).
        pytest.param(_fund(code="x'4E4557'"), _STRICT, id="a code as bytes"),
        pytest.param(_fund(name="''"), _CHECK, id="empty name"),
        pytest.param(_fund(name="' A fund'"), _CHECK, id="padded name"),
        pytest.param(_fund(series="'22'"), _CHECK, id="series id too short"),
        pytest.param(_fund(series="'X000000001'"), _CHECK, id="series id without its S"),
        pytest.param(_fund(series="'S00000000A'"), _CHECK, id="letter in the series id"),
        pytest.param(_fund(series="'S000000011'"), _UNIQUE, id="a second fund for one series"),
        pytest.param(_fund(filing="'000000000126000001'"), _CHECK, id="filing without hyphens"),
        pytest.param(_fund(filing="'0000000001-26-00001'"), _CHECK, id="filing number too short"),
        pytest.param(
            _fund(filing="'0000000011-26-000480'"), _UNIQUE, id="one filing loaded as two funds"
        ),
        pytest.param(_fund(holdings_date="'31/07/2026'"), _CHECK, id="date in another order"),
        pytest.param(_fund(holdings_date="'2026-02-30'"), _CHECK, id="a day that does not exist"),
        pytest.param(_fund(holdings_date="'2026-07-31 00:00:00'"), _CHECK, id="date with a time"),
        pytest.param(_fund(holdings_date="NULL"), _NOT_NULL, id="no holdings date"),
    ],
)
def test_fund_refuses_a_row_that_breaks_a_rule(
    seeded: sqlite3.Connection, statement: str, constraint: str
) -> None:
    """Each rule of the ``fund`` table is enforced by the database itself."""
    with pytest.raises(sqlite3.IntegrityError, match=constraint):
        seeded.execute(statement)


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        pytest.param(_holding(fund="'NOPE'"), _FOREIGN_KEY, id="a fund that does not exist"),
        pytest.param(_holding(line="4"), _UNIQUE, id="the same line twice"),
        pytest.param(_holding(line="0"), _CHECK, id="line zero"),
        # The check alone lets a text through: SQLite orders any text above any
        # number. The strict table refuses it (ADR 0043).
        pytest.param(_holding(line="'nine'"), _STRICT, id="a line number in words"),
        pytest.param(_holding(line="9.5"), _STRICT, id="a line number with a fraction"),
        pytest.param(_holding(line="x'09'"), _STRICT, id="a line number as bytes"),
        pytest.param(_holding(instrument="'one'"), _STRICT, id="an instrument in words"),
        # Bytes are not a text, whatever they spell.
        pytest.param(_holding(currency="x'4B5257'"), _STRICT, id="a currency as bytes"),
        pytest.param(_holding(instrument="99"), _FOREIGN_KEY, id="an instrument that is not there"),
        pytest.param(_holding(instrument="NULL"), _NOT_NULL, id="a line that was not loaded"),
        pytest.param(_holding(isin="NULL"), _NOT_NULL, id="no ISIN"),
        pytest.param(_holding(isin="'N/A'"), _CHECK, id="a placeholder for the ISIN"),
        pytest.param(_holding(name="''"), _CHECK, id="empty issuer name"),
        pytest.param(_holding(title="''"), _CHECK, id="empty title"),
        pytest.param(_holding(lei="'N/A'"), _CHECK, id="a placeholder for the identifier"),
        pytest.param(_holding(cusip="'N/A'"), _CHECK, id="a placeholder for the CUSIP"),
        pytest.param(_holding(cusip="'03783310'"), _CHECK, id="CUSIP one character short"),
        pytest.param(_holding(sedol="'64502'"), _CHECK, id="SEDOL too short"),
        pytest.param(_holding(sedol="'645026-'"), _CHECK, id="punctuation in the SEDOL"),
        pytest.param(_holding(category="'DBT'"), _CHECK, id="a debt line"),
        pytest.param(_holding(category="'DE'"), _CHECK, id="a derivative line"),
        pytest.param(_holding(category="NULL"), _NOT_NULL, id="no category"),
        pytest.param(_holding(currency="'won'"), _CHECK, id="currency as a word"),
        pytest.param(_holding(currency="NULL"), _NOT_NULL, id="no currency"),
    ],
)
def test_holding_refuses_a_row_that_breaks_a_rule(
    seeded: sqlite3.Connection, statement: str, constraint: str
) -> None:
    """Each rule of the ``holding`` table is enforced by the database itself."""
    with pytest.raises(sqlite3.IntegrityError, match=constraint):
        seeded.execute(statement)


@pytest.mark.parametrize(
    "statement",
    [
        pytest.param(_holding(cusip="'38259P508'"), id="a CUSIP with letters"),
        pytest.param(_holding(cusip="'1234567*@'"), id="a CUSIP with its special characters"),
        pytest.param(_holding(sedol="'BP6MXD8'"), id="a SEDOL with letters"),
        pytest.param(_holding(category="'OTHER'"), id="the filer's own category"),
        pytest.param(_holding(category="'EP'"), id="a preferred share"),
        pytest.param(_holding(category="'STIV'"), id="a short-term investment vehicle"),
    ],
)
def test_holding_accepts_what_the_documents_really_carry(
    seeded: sqlite3.Connection, statement: str
) -> None:
    """The shapes are no narrower than the filings need."""
    seeded.execute(statement)


def test_a_fund_with_holding_lines_cannot_be_deleted(seeded: sqlite3.Connection) -> None:
    """Nothing is deleted implicitly: the lines would lose their fund."""
    with pytest.raises(sqlite3.IntegrityError, match=_FOREIGN_KEY):
        seeded.execute("DELETE FROM fund WHERE fund_code = 'OMEGA'")


def test_an_instrument_a_line_points_at_cannot_be_deleted(seeded: sqlite3.Connection) -> None:
    """The line would point at nothing."""
    seeded.execute("DELETE FROM holding WHERE instrument_id = 2")
    with pytest.raises(sqlite3.IntegrityError, match=_FOREIGN_KEY):
        seeded.execute("DELETE FROM instrument WHERE instrument_id = 1")
    # With no line left pointing at it, the instrument can go.
    seeded.execute("DELETE FROM instrument WHERE instrument_id = 2")


def test_a_corrected_fund_code_follows_through(seeded: sqlite3.Connection) -> None:
    """The lines of a renamed fund stay its lines."""
    seeded.execute("UPDATE fund SET fund_code = 'OMEGA2' WHERE fund_code = 'OMEGA'")

    rows = seeded.execute(
        "SELECT fund_code, COUNT(*) FROM holding GROUP BY fund_code ORDER BY fund_code"
    ).fetchall()
    assert rows == [("ALPHA", 1), ("OMEGA2", 3)]


def test_a_fund_can_be_deleted_once_its_lines_are_gone(seeded: sqlite3.Connection) -> None:
    """Replacing a fund's lines never needs its row to go, but it may."""
    seeded.execute("DELETE FROM holding WHERE fund_code = 'ALPHA'")
    seeded.execute("DELETE FROM fund WHERE fund_code = 'ALPHA'")

    assert seeded.execute("SELECT fund_code FROM fund").fetchall() == [("OMEGA",)]


def test_the_lines_of_a_security_are_found_through_the_index(seeded: sqlite3.Connection) -> None:
    """The holding lines of one security are found without scanning the table."""
    plan = seeded.execute(
        "EXPLAIN QUERY PLAN SELECT fund_code, line_number FROM holding WHERE instrument_id = 1"
    ).fetchall()

    assert [row[3] for row in plan] == [
        "SEARCH holding USING INDEX holding_instrument_id (instrument_id=?)"
    ]


def test_the_lines_of_a_fund_are_found_through_the_primary_key(seeded: sqlite3.Connection) -> None:
    """Reading or replacing one fund's lines uses the key, whose first column is the fund."""
    plan = seeded.execute(
        "EXPLAIN QUERY PLAN SELECT line_number FROM holding WHERE fund_code = 'OMEGA'"
    ).fetchall()

    assert len(plan) == 1
    assert plan[0][3].startswith("SEARCH holding USING")
    assert "(fund_code=?)" in plan[0][3]


# --- The columns (ADR 0021, ADR 0022, ADR 0044) -------------------------------------------------

_FUND_COLUMNS: list[str] = [
    "fund_code",
    "name",
    "sec_series_id",
    "sec_filing_number",
    "holdings_date",
]

_HOLDING_COLUMNS: list[str] = [
    "fund_code",
    "line_number",
    "instrument_id",
    "isin",
    "issuer_name",
    "title",
    "lei",
    "cusip",
    "sedol",
    "asset_category",
    "currency",
]


def test_fund_has_the_columns_of_its_record(migrated_db: sqlite3.Connection) -> None:
    """Five columns: the two a sponsor's file stood behind are gone (ADR 0044)."""
    columns = migrated_db.execute("PRAGMA table_info(fund)").fetchall()

    assert [column[1] for column in columns] == _FUND_COLUMNS


def test_holding_has_the_columns_of_its_record_and_requires_the_instrument(
    migrated_db: sqlite3.Connection,
) -> None:
    """Eleven columns: no reason, no label and no issuer type, and since ADR 0044 neither
    a ticker nor a country. The SEDOL stays, and the instrument is required.
    """
    columns = migrated_db.execute("PRAGMA table_info(holding)").fetchall()

    assert [column[1] for column in columns] == _HOLDING_COLUMNS
    assert {column[1]: column[3] for column in columns}["instrument_id"] == 1


# --- The second migration (ADR 0044) ------------------------------------------------------------


def test_the_second_migration_keeps_the_rows_and_drops_four_columns(database_path: Path) -> None:
    """A database made by the first file alone keeps its funds and lines.

    The only database that existed was empty, but the migration is written
    for any: the four columns go, and what the other columns hold stays.
    """
    first, second, *_ = packaged_migrations()
    migrate(database_path, [first])
    connection = connect(database_path)
    try:
        connection.execute("INSERT INTO company (name) VALUES ('SK hynix Inc')")
        connection.execute("INSERT INTO instrument (company_id, isin) VALUES (1, 'KR7000660001')")
        connection.execute(
            "INSERT INTO fund (fund_code, name, scope, sec_series_id, sec_filing_number, "
            "holdings_date, sponsor_file_date) VALUES ('OMEGA', 'Omega International Index Fund', "
            "'NON_US', 'S000000022', '0000000022-26-000275', '2026-07-31', '2026-10-31')"
        )
        connection.execute(
            "INSERT INTO holding (fund_code, line_number, instrument_id, isin, issuer_name, title, "
            "lei, cusip, sedol, ticker, asset_category, trading_country, currency) VALUES "
            "('OMEGA', 4, 1, 'KR7000660001', 'SK hynix Inc', 'SK HYNIX INC', "
            "'988400XAIK6XISWQV045', NULL, '6450267', '000660', 'EC', 'KR', 'KRW')"
        )
    finally:
        connection.close()

    report = migrate(database_path, [first, second])

    assert [migration.version for migration in report.applied] == [2]
    connection = connect(database_path)
    try:
        funds = connection.execute("SELECT * FROM fund").fetchall()
        lines = connection.execute("SELECT * FROM holding").fetchall()
        strict = connection.execute(
            "SELECT name, strict FROM pragma_table_list WHERE name IN ('fund', 'holding') "
            "ORDER BY name"
        ).fetchall()
    finally:
        connection.close()
    assert funds == [
        (
            "OMEGA",
            "Omega International Index Fund",
            "S000000022",
            "0000000022-26-000275",
            "2026-07-31",
        )
    ]
    assert lines == [
        (
            "OMEGA",
            4,
            1,
            "KR7000660001",
            "SK hynix Inc",
            "SK HYNIX INC",
            "988400XAIK6XISWQV045",
            None,
            "6450267",
            "EC",
            "KRW",
        )
    ]
    assert strict == [("fund", 1), ("holding", 1)]
