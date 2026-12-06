"""Tests for what ``pyvalue.universe.load`` records: the ``fund`` and ``holding`` rows.

The rules that decide which lines become companies and instruments are tested
in ``test_load.py``. These tests pin ADR 0017 and ADR 0021: which lines get a
holding row (the loaded ones), what the row says (ADR 0022 took the filer's
label and the issuer type out of it, ADR 0044 the ticker and the country),
which instrument it points at, and that a fund's rows are replaced as a whole.

Author: Emre Tezel
"""

from dataclasses import replace
from datetime import date

import pytest

from pyvalue.db import ConstraintError, Database, Fund, Holding, Instrument
from pyvalue.universe import (
    Exclusion,
    FundDefinition,
    FundHoldings,
    HoldingLine,
    OrdinaryShare,
    Sponsor,
    load_holdings,
)

# Made-up identifiers with correct check digits.
_ALPHA_LEI: str = "549300ALPHA000000003"
_ISIN: str = "US00000A0014"
_SECOND_ISIN: str = "GB00000D0016"
_RECEIPT_ISIN: str = "US00000Z0015"
_ORDINARY_ISIN: str = "KYG0000Z0015"

# Two made-up SEDOLs with correct check digits.
_SEDOL: str = "B000010"
_SECOND_SEDOL: str = "B000021"

# Two made-up funds. The load's rules do not care how many funds there are.
_NORTH: FundDefinition = FundDefinition(
    code="NORTH",
    name="Sample North Stock Fund",
    sponsor=Sponsor.ISHARES,
    series_id="S000000011",
    registrant_cik=11,
    filing_number="0000000011-26-000480",
    holdings_date=date(2026, 6, 30),
)
_WEST: FundDefinition = FundDefinition(
    code="WEST",
    name="Sample West Stock Fund",
    sponsor=Sponsor.ISHARES,
    series_id="S000000022",
    registrant_cik=22,
    filing_number="0000000022-26-000275",
    holdings_date=date(2026, 7, 31),
)


def _line(
    issuer_name: str = "ALPHA CORP",
    isin: str | None = _ISIN,
    *,
    title: str = "ALPHA CORP COM",
    lei: str | None = None,
    cusip: str | None = None,
    category: str = "EC",
    label: str | None = None,
    currency: str = "USD",
    sedol: str | None = None,
) -> HoldingLine:
    """Build a common holding line; ``_fund`` numbers it.

    A SEDOL given here has to be a valid one: the adapter promises as much
    for every line it hands the load, and the load stores it as given.
    """
    return HoldingLine(
        number=0,
        issuer_name=issuer_name,
        title=title,
        lei=lei,
        isin=isin,
        cusip=cusip,
        category=category,
        category_label=label,
        currency=currency,
        sedol=sedol,
    )


def _fund(definition: FundDefinition, *lines: HoldingLine) -> FundHoldings:
    """Build a fund's holdings from lines, numbering them from 1 as a filing does."""
    return FundHoldings(
        fund=definition,
        lines=tuple(replace(line, number=number) for number, line in enumerate(lines, start=1)),
    )


def _row(
    fund: str = "NORTH",
    number: int = 1,
    instrument_id: int = 1,
    *,
    isin: str = _ISIN,
    issuer_name: str = "ALPHA CORP",
    title: str | None = "ALPHA CORP COM",
    lei: str | None = None,
    cusip: str | None = None,
    sedol: str | None = None,
    category: str = "EC",
    currency: str = "USD",
) -> Holding:
    """Build the row a line built by ``_line`` with the same arguments is stored as."""
    return Holding(
        fund_code=fund,
        line_number=number,
        instrument_id=instrument_id,
        isin=isin,
        issuer_name=issuer_name,
        title=title,
        lei=lei,
        cusip=cusip,
        sedol=sedol,
        asset_category=category,
        currency=currency,
    )


def _funds(database: Database) -> tuple[Fund, ...]:
    """Read every fund."""
    with database.unit_of_work() as work:
        return work.funds.all()


def _holdings(database: Database) -> tuple[Holding, ...]:
    """Read every holding line."""
    with database.unit_of_work() as work:
        return work.holdings.all()


def _instruments(database: Database) -> tuple[Instrument, ...]:
    """Read every instrument."""
    with database.unit_of_work() as work:
        return work.instruments.all()


def _exclusion(isin: str) -> Exclusion:
    """Build a decision that keeps the security out of the universe."""
    return Exclusion(
        isin=isin, company="Sample Co", decided_on=date(2026, 11, 21), evidence="Made up for a test"
    )


def _ordinary_share(isin: str, ordinary_isin: str) -> OrdinaryShare:
    """Build a decision that the first security is a receipt of the second."""
    return OrdinaryShare(
        isin=isin,
        ordinary_isin=ordinary_isin,
        company="Sample Co",
        decided_on=date(2026, 11, 21),
        evidence="Made up for a test",
    )


# --- The fund row ----------------------------------------------------------------------------


def test_each_fund_gets_a_row_that_says_which_filing_was_loaded(database: Database) -> None:
    """The filing number and its date are the record of where the lines come from."""
    load_holdings(
        database, [_fund(_NORTH, _line()), _fund(_WEST, _line("DELTA PLC", _SECOND_ISIN))]
    )

    assert _funds(database) == (
        Fund(
            fund_code="NORTH",
            name="Sample North Stock Fund",
            sec_series_id="S000000011",
            sec_filing_number="0000000011-26-000480",
            holdings_date=date(2026, 6, 30),
        ),
        Fund(
            fund_code="WEST",
            name="Sample West Stock Fund",
            sec_series_id="S000000022",
            sec_filing_number="0000000022-26-000275",
            holdings_date=date(2026, 7, 31),
        ),
    )


def test_a_fund_whose_lines_are_all_left_out_still_gets_its_row(database: Database) -> None:
    """The fund was loaded; it happens to hold nothing that is recorded."""
    result = load_holdings(database, [_fund(_NORTH, _line(isin=None), _line(category="DBT"))])

    assert [fund.fund_code for fund in _funds(database)] == ["NORTH"]
    assert _holdings(database) == ()
    assert result.holdings_stored == 0


# --- The row of a loaded line ----------------------------------------------------------------


def test_a_loaded_line_is_recorded_with_everything_its_filing_says(database: Database) -> None:
    """Identifiers, names, category, currency and SEDOL."""
    line = _line(lei=_ALPHA_LEI, cusip="00000A001", sedol=_SEDOL, currency="USD")

    result = load_holdings(database, [_fund(_NORTH, line)])

    assert _holdings(database) == (_row(lei=_ALPHA_LEI, cusip="00000A001", sedol=_SEDOL),)
    assert (result.holdings_stored, result.holdings_with_sedol) == (1, 1)
    assert result.instruments_left_over == 0


def test_a_line_held_in_another_currency_keeps_it_and_its_sedol(database: Database) -> None:
    """Together they say on which market the fund holds the share (ADR 0044)."""
    line = _line("ZETA LTD", _ORDINARY_ISIN, title="ZETA LTD", currency="HKD", sedol=_SEDOL)

    load_holdings(database, [_fund(_WEST, line)])

    (row,) = _holdings(database)
    assert (row.currency, row.sedol) == ("HKD", _SEDOL)


def test_two_funds_that_hold_one_security_point_at_one_instrument(database: Database) -> None:
    """The second fund's line adds no instrument; its row points at the first's."""
    funds = [
        _fund(_NORTH, _line()),
        _fund(_WEST, _line("Alpha Corp", title="ALPHA")),
    ]

    load_holdings(database, funds)

    assert _instruments(database) == (Instrument(1, 1, _ISIN),)
    assert _holdings(database) == (
        _row("NORTH", 1, 1),
        # Each row keeps its own fund's spelling; the company keeps the first.
        _row("WEST", 1, 1, issuer_name="Alpha Corp", title="ALPHA"),
    )


def test_two_lines_of_one_fund_for_one_security_both_point_at_it(database: Database) -> None:
    """A share held on two markets is two lines and one instrument.

    The currency and the SEDOL are what tells the two lines apart.
    """
    funds = [
        _fund(
            _WEST,
            _line(currency="CAD", sedol=_SEDOL),
            _line(currency="USD"),
        )
    ]

    load_holdings(database, funds)

    rows = _holdings(database)
    assert [(row.line_number, row.instrument_id, row.currency, row.sedol) for row in rows] == [
        (1, 1, "CAD", _SEDOL),
        (2, 1, "USD", None),
    ]


def test_the_row_keeps_what_was_filed_not_what_was_decided(database: Database) -> None:
    """A filed name with stray spaces is stored trimmed, but still as the fund's own."""
    load_holdings(database, [_fund(_NORTH, _line("  ALPHA   CORP ", title=" ALPHA "))])

    (row,) = _holdings(database)
    assert (row.issuer_name, row.title) == ("ALPHA   CORP", "ALPHA")


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        pytest.param(_line(title=""), _row(title=None), id="no title"),
        pytest.param(_line(lei="549300ALPHA000000004"), _row(), id="identifier with a wrong check"),
        pytest.param(_line(lei="NOT AN IDENTIFIER"), _row(), id="identifier of the wrong shape"),
        pytest.param(_line(cusip="12345"), _row(), id="CUSIP too short"),
        pytest.param(_line(cusip="00000a001"), _row(), id="CUSIP in lower case"),
    ],
)
def test_a_value_that_is_no_value_is_recorded_as_empty(
    database: Database, line: HoldingLine, expected: Holding
) -> None:
    """A placeholder or a typing error must not sit in the table as if it were an identifier.

    A SEDOL is not among them: the adapter hands over a valid one or none
    (ADR 0044), so the load has nothing to filter.
    """
    load_holdings(database, [_fund(_NORTH, line)])

    assert _holdings(database) == (expected,)


def test_a_line_in_the_conditional_category_is_recorded_without_its_label(
    database: Database,
) -> None:
    """Units are loaded like any share; the row keeps the category, not the filer's label."""
    line = _line("MU PROPERTY TRUST", _SECOND_ISIN, title="MU", category="OTHER", label="UNITS")

    load_holdings(database, [_fund(_WEST, line)])

    assert _holdings(database) == (
        _row(
            "WEST",
            isin=_SECOND_ISIN,
            issuer_name="MU PROPERTY TRUST",
            title="MU",
            category="OTHER",
        ),
    )


# --- Lines that were not loaded --------------------------------------------------------------


def test_a_line_kept_out_by_a_decision_gets_no_row(database: Database) -> None:
    """ADR 0021: the line is in the result and in the output file, not in the table."""
    funds = [_fund(_NORTH, _line(), _line("BETA INC", _SECOND_ISIN, title="BETA"))]

    result = load_holdings(database, funds, exclusions=[_exclusion(_SECOND_ISIN)])

    assert _holdings(database) == (_row("NORTH", 1, 1),)
    assert result.holdings_stored == 1
    assert [(entry.fund, entry.line.number, entry.reason.value) for entry in result.not_loaded] == [
        ("NORTH", 2, "excluded_by_decision")
    ]
    assert [instrument.isin for instrument in _instruments(database)] == [_ISIN]


def test_a_receipt_whose_company_is_already_loaded_gets_no_row(database: Database) -> None:
    """ADR 0006 and ADR 0021: the receipt adds nothing to the universe, so it is not recorded."""
    funds = [
        _fund(
            _WEST,
            _line("ZETA LTD", _RECEIPT_ISIN, title="ZETA LTD ADR", lei=_ALPHA_LEI),
            _line("ZETA LTD", _ORDINARY_ISIN, title="ZETA LTD", lei=_ALPHA_LEI, currency="HKD"),
        )
    ]

    result = load_holdings(database, funds)

    rows = _holdings(database)
    assert [(row.line_number, row.instrument_id, row.isin) for row in rows] == [
        (2, 1, _ORDINARY_ISIN)
    ]
    assert [(entry.line.number, entry.reason.value) for entry in result.not_loaded] == [
        (1, "receipt_company_already_loaded")
    ]


def test_a_receipt_that_is_the_companys_only_line_is_recorded_with_its_instrument(
    database: Database,
) -> None:
    """A kept receipt is an instrument like any other, and its row points at it."""
    load_holdings(database, [_fund(_WEST, _line("ETA LTD", _RECEIPT_ISIN, title="ETA LTD ADR"))])

    (row,) = _holdings(database)
    assert (row.instrument_id, row.isin) == (1, _RECEIPT_ISIN)


def test_a_receipt_read_as_its_ordinary_share_keeps_its_filed_isin(database: Database) -> None:
    """ADR 0015: the row points at the share and still shows the receipt the fund holds."""
    funds = [_fund(_WEST, _line("ZETA LTD", _RECEIPT_ISIN, title="ZETA LTD ADR"))]

    load_holdings(database, funds, ordinary_shares=[_ordinary_share(_RECEIPT_ISIN, _ORDINARY_ISIN)])

    assert _instruments(database) == (Instrument(1, 1, _ORDINARY_ISIN),)
    (row,) = _holdings(database)
    assert (row.instrument_id, row.isin) == (1, _RECEIPT_ISIN)


@pytest.mark.parametrize(
    "line",
    [
        pytest.param(_line(isin=None), id="no ISIN"),
        pytest.param(_line(isin="US00000X0018"), id="an ISIN with a wrong check digit"),
        pytest.param(_line(category="DBT"), id="debt"),
        pytest.param(_line(category="DFE"), id="a derivative"),
    ],
)
def test_a_line_that_is_no_share_line_gets_no_row(database: Database, line: HoldingLine) -> None:
    """Such a line stays in the output file; the table holds the lines that were loaded."""
    result = load_holdings(database, [_fund(_NORTH, _line(), line)])

    assert [row.line_number for row in _holdings(database)] == [1]
    assert len(result.not_loaded) == 1
    assert result.holdings_stored == 1


# --- Counting --------------------------------------------------------------------------------


def test_the_result_counts_the_rows_and_what_they_carry(database: Database) -> None:
    """What the command line reports about the holding lines."""
    funds = [
        _fund(
            _NORTH,
            _line(sedol=_SEDOL),
            _line("BETA INC", _SECOND_ISIN, title="BETA", sedol=_SECOND_SEDOL),
            _line("GAMMA INC", None, title="GAMMA"),
        ),
        _fund(_WEST, _line("ZETA LTD", _ORDINARY_ISIN, title="ZETA", currency="HKD")),
    ]

    result = load_holdings(database, funds)

    assert (result.holdings_stored, result.holdings_with_sedol) == (3, 2)
    assert result.instruments_left_over == 0


# --- Running again, and newer filings --------------------------------------------------------


def _mixed() -> list[FundHoldings]:
    """Two funds with three lines that can be loaded and one line with no ISIN."""
    return [
        _fund(
            _NORTH,
            _line(lei=_ALPHA_LEI, sedol=_SEDOL),
            _line("BETA INC", _SECOND_ISIN, title="BETA"),
            _line("GAMMA INC", None, title="GAMMA"),
        ),
        _fund(_WEST, _line("ZETA LTD", _ORDINARY_ISIN, title="ZETA", currency="HKD")),
    ]


def test_a_second_run_leaves_both_tables_exactly_as_they_were(database: Database) -> None:
    """ADR 0009 and ADR 0017: the same documents give the same rows, however often."""
    exclusions = [_exclusion(_SECOND_ISIN)]
    first = load_holdings(database, _mixed(), exclusions=exclusions)
    before = (_funds(database), _holdings(database), _instruments(database))

    second = load_holdings(database, _mixed(), exclusions=exclusions)

    assert (_funds(database), _holdings(database), _instruments(database)) == before
    assert (second.companies_added, second.instruments_added) == (0, 0)
    assert second.holdings_stored == first.holdings_stored == 2


def test_a_newer_filing_replaces_the_funds_lines_and_keeps_the_instruments(
    database: Database,
) -> None:
    """A line the newer filing no longer has does not linger; its instrument does."""
    load_holdings(
        database,
        [_fund(_NORTH, _line(), _line("BETA INC", _SECOND_ISIN, title="BETA"))],
    )
    newer = replace(_NORTH, filing_number="0000000011-26-000611", holdings_date=date(2026, 9, 30))

    result = load_holdings(database, [_fund(newer, _line(title="ALPHA CORP ORD"))])

    (fund,) = _funds(database)
    assert (fund.sec_filing_number, fund.holdings_date) == (
        "0000000011-26-000611",
        date(2026, 9, 30),
    )
    assert _holdings(database) == (_row(title="ALPHA CORP ORD"),)
    # ADR 0006: nothing is ever deleted from the universe itself. The security
    # the newer filing no longer has is left over, which is the sign that the
    # database has to be rebuilt.
    assert [instrument.isin for instrument in _instruments(database)] == [_ISIN, _SECOND_ISIN]
    assert result.instruments_left_over == 1


def test_loading_one_fund_leaves_the_lines_of_another_alone(database: Database) -> None:
    """Only the funds of the run are replaced."""
    load_holdings(database, _mixed())

    load_holdings(database, [_fund(_NORTH, _line(lei=_ALPHA_LEI))])

    assert [(row.fund_code, row.line_number) for row in _holdings(database)] == [
        ("NORTH", 1),
        ("WEST", 1),
    ]
    assert [fund.fund_code for fund in _funds(database)] == ["NORTH", "WEST"]


def test_an_instrument_no_line_points_at_is_counted(database: Database) -> None:
    """A security that an earlier filing held, or a row put in outside the load.

    It is in no fund's holdings and not on the hand-kept list, so it is left
    over. The securities of that list are counted apart; ``test_load.py``
    has their tests.
    """
    with database.unit_of_work() as work:
        company = work.companies.add("Left Over Co", None)
        work.instruments.add(company.company_id, _SECOND_ISIN)

    result = load_holdings(database, [_fund(_NORTH, _line())])

    assert (result.instruments, result.instruments_left_over) == (2, 1)


def test_a_row_the_database_refuses_undoes_the_whole_load(database: Database) -> None:
    """One unit of work: no company, instrument, fund or line of a failed load is kept."""
    funds = [_fund(_NORTH, _line(), _line("BETA INC", _SECOND_ISIN, currency="dollars"))]

    with pytest.raises(ConstraintError, match="the holding table refused a row"):
        load_holdings(database, funds)

    assert _funds(database) == ()
    assert _holdings(database) == ()
    assert _instruments(database) == ()
