"""Tests for ``HoldingRepository``: every statement on the ``holding`` table.

Author: Emre Tezel
"""

from dataclasses import replace
from datetime import date

import pytest

from pyvalue.db import ConstraintError, Database, Fund, Holding, UnitOfWork

# Made-up ISINs with correct check digits.
_ISIN: str = "US00000A0014"
_SECOND_ISIN: str = "GB00000D0016"
_RECEIPT_ISIN: str = "US00000A0022"

# Two made-up funds. The ids have the shapes the table asks for.
_ALPHA_FUND: Fund = Fund(
    fund_code="ALPHA",
    name="Alpha World Index Fund",
    sec_series_id="S000000011",
    sec_filing_number="0000000011-26-000480",
    holdings_date=date(2026, 6, 30),
)
_OMEGA_FUND: Fund = Fund(
    fund_code="OMEGA",
    name="Omega International Index Fund",
    sec_series_id="S000000022",
    sec_filing_number="0000000022-26-000275",
    holdings_date=date(2026, 7, 31),
)

# A loaded line that carries every optional value.
_FULL: Holding = Holding(
    fund_code="ALPHA",
    line_number=1,
    instrument_id=1,
    isin=_ISIN,
    issuer_name="ALPHA CORP",
    title="ALPHA CORP COM",
    lei="5493000C01ZX7D35SD85",
    cusip="00000A001",
    sedol="B000001",
    asset_category="EC",
    currency="USD",
)
# A loaded line that carries none of them.
_BARE: Holding = Holding(
    fund_code="OMEGA",
    line_number=2,
    instrument_id=2,
    isin=_SECOND_ISIN,
    issuer_name="DELTA PLC",
    title=None,
    lei=None,
    cusip=None,
    sedol=None,
    asset_category="EP",
    currency="GBP",
)
# A receipt read as its ordinary share: it points at the share's instrument and
# keeps the ISIN its fund filed.
_RECEIPT: Holding = Holding(
    fund_code="OMEGA",
    line_number=1,
    instrument_id=2,
    isin=_RECEIPT_ISIN,
    issuer_name="DELTA PLC",
    title="DELTA PLC ADR",
    lei=None,
    cusip=None,
    sedol=None,
    asset_category="OTHER",
    currency="USD",
)


def _seed(work: UnitOfWork) -> None:
    """Add the two funds and the two instruments the lines above point at."""
    alpha = work.companies.add("Alpha Corp", None)
    delta = work.companies.add("Delta PLC", None)
    work.instruments.add(alpha.company_id, _ISIN)
    work.instruments.add(delta.company_id, _SECOND_ISIN)
    work.funds.save(_ALPHA_FUND)
    work.funds.save(_OMEGA_FUND)


def test_all_is_empty_on_a_new_database(database: Database) -> None:
    """A migrated database holds no holding line."""
    with database.unit_of_work() as work:
        assert work.holdings.all() == ()


def test_add_stores_every_column_of_a_line(database: Database) -> None:
    """A line reads back as it was stored, with every optional value."""
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.add(_FULL)

    with database.unit_of_work() as work:
        assert work.holdings.all() == (_FULL,)


def test_an_empty_value_reads_back_as_none(database: Database) -> None:
    """A missing title or identifier is an empty column, not an empty text."""
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.add(_BARE)

    with database.unit_of_work() as work:
        assert work.holdings.all() == (_BARE,)


def test_a_line_keeps_the_isin_its_fund_filed(database: Database) -> None:
    """The filed ISIN may differ from the instrument's: a receipt read as its ordinary share."""
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.add(_RECEIPT)

    with database.unit_of_work() as work:
        assert work.holdings.all() == (_RECEIPT,)
        instrument = work.instruments.all()[1]
    assert (instrument.instrument_id, instrument.isin) == (2, _SECOND_ISIN)


def test_all_orders_the_lines_by_fund_and_then_by_position(database: Database) -> None:
    """The order is the order of the filings, whatever order the rows were added in."""
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.add(_BARE)
        work.holdings.add(_RECEIPT)
        work.holdings.add(_FULL)

    with database.unit_of_work() as work:
        assert work.holdings.all() == (_FULL, _RECEIPT, _BARE)


def test_two_lines_may_point_at_one_instrument(database: Database) -> None:
    """A security held by both funds, or on two lines of one, is one instrument."""
    second = replace(_FULL, fund_code="OMEGA", line_number=7)
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.add(_FULL)
        work.holdings.add(second)

    with database.unit_of_work() as work:
        assert work.holdings.all() == (_FULL, second)


def test_remove_of_fund_removes_that_funds_lines_only(database: Database) -> None:
    """Replacing one fund's copy of its filing leaves the other fund's alone."""
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.add(_FULL)
        work.holdings.add(_RECEIPT)
        work.holdings.add(_BARE)

        work.holdings.remove_of_fund("OMEGA")

    with database.unit_of_work() as work:
        assert work.holdings.all() == (_FULL,)
        # The fund itself and the instruments stay.
        assert work.funds.all() == (_ALPHA_FUND, _OMEGA_FUND)
        assert len(work.instruments.all()) == 2


def test_remove_of_fund_accepts_a_fund_without_lines(database: Database) -> None:
    """The first load of a fund has nothing to replace."""
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.remove_of_fund("ALPHA")
        work.holdings.remove_of_fund("NOT_A_FUND")

        assert work.holdings.all() == ()


def test_lines_can_be_added_again_after_they_were_removed(database: Database) -> None:
    """Remove and add in one unit of work is how a fund's lines are replaced."""
    changed = replace(_FULL, title="ALPHA CORP ORD")
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.add(_FULL)

    with database.unit_of_work() as work:
        work.holdings.remove_of_fund("ALPHA")
        work.holdings.add(changed)

    with database.unit_of_work() as work:
        assert work.holdings.all() == (changed,)


def test_add_refuses_a_fund_that_does_not_exist(database: Database) -> None:
    """A line always belongs to a fund that is there."""
    with database.unit_of_work() as work:
        _seed(work)

        with pytest.raises(ConstraintError, match="FOREIGN KEY constraint failed"):
            work.holdings.add(replace(_FULL, fund_code="GAMMA"))

        assert work.holdings.all() == ()


def test_add_refuses_an_instrument_that_does_not_exist(database: Database) -> None:
    """A loaded line points at an instrument that is there."""
    with database.unit_of_work() as work:
        _seed(work)

        with pytest.raises(ConstraintError, match="FOREIGN KEY constraint failed"):
            work.holdings.add(replace(_FULL, instrument_id=99))


def test_add_refuses_a_second_line_with_the_same_number(database: Database) -> None:
    """A fund and a position name one line of one filing."""
    with database.unit_of_work() as work:
        _seed(work)
        work.holdings.add(_FULL)

        with pytest.raises(
            ConstraintError,
            match="UNIQUE constraint failed: holding.fund_code, holding.line_number",
        ):
            work.holdings.add(replace(_BARE, fund_code="ALPHA", line_number=1))


@pytest.mark.parametrize(
    "holding",
    [
        pytest.param(replace(_FULL, isin="N/A"), id="placeholder ISIN"),
        pytest.param(replace(_FULL, lei="N/A"), id="placeholder identifier"),
        pytest.param(replace(_FULL, cusip="N/A"), id="placeholder CUSIP"),
        pytest.param(replace(_FULL, sedol="B0001"), id="short SEDOL"),
        pytest.param(replace(_FULL, title=""), id="empty title"),
        pytest.param(replace(_FULL, asset_category="DBT"), id="debt category"),
        pytest.param(replace(_FULL, currency="US"), id="two-letter currency"),
        pytest.param(replace(_FULL, line_number=0), id="line zero"),
    ],
)
def test_add_refuses_a_line_that_breaks_a_rule(database: Database, holding: Holding) -> None:
    """The schema's check reaches the caller as pyvalue's own error."""
    with database.unit_of_work() as work:
        _seed(work)

        with pytest.raises(ConstraintError, match="the holding table refused a row"):
            work.holdings.add(holding)

        assert work.holdings.all() == ()
