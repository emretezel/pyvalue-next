"""Tests for ``FundRepository``: every statement on the ``fund`` table.

Author: Emre Tezel
"""

from dataclasses import replace
from datetime import date

import pytest

from pyvalue.db import ConstraintError, Database, Fund, Holding

# Two made-up funds. The ids have the shapes the table asks for.
_ALPHA: Fund = Fund(
    fund_code="ALPHA",
    name="Alpha World Index Fund",
    sec_series_id="S000000011",
    sec_filing_number="0000000011-26-000480",
    holdings_date=date(2026, 6, 30),
)
_OMEGA: Fund = Fund(
    fund_code="OMEGA",
    name="Omega International Index Fund",
    sec_series_id="S000000022",
    sec_filing_number="0000000022-26-000275",
    holdings_date=date(2026, 7, 31),
)

# A made-up ISIN with a correct check digit.
_ISIN: str = "US00000A0014"


def test_all_is_empty_on_a_new_database(database: Database) -> None:
    """A migrated database holds no fund."""
    with database.unit_of_work() as work:
        assert work.funds.all() == ()


def test_save_adds_a_fund_and_all_reads_it_back(database: Database) -> None:
    """Every column survives the round trip, the dates as dates."""
    with database.unit_of_work() as work:
        work.funds.save(_ALPHA)

    with database.unit_of_work() as work:
        assert work.funds.all() == (_ALPHA,)


def test_all_orders_the_funds_by_code(database: Database) -> None:
    """The order does not depend on which fund was saved first."""
    with database.unit_of_work() as work:
        work.funds.save(_OMEGA)
        work.funds.save(_ALPHA)

    with database.unit_of_work() as work:
        assert work.funds.all() == (_ALPHA, _OMEGA)


def test_save_brings_an_existing_fund_up_to_date(database: Database) -> None:
    """A newer filing changes the fund's row; it does not add a second one."""
    newer = replace(
        _ALPHA,
        sec_filing_number="0000000011-26-000611",
        holdings_date=date(2026, 9, 30),
    )
    with database.unit_of_work() as work:
        work.funds.save(_ALPHA)
        work.funds.save(newer)

    with database.unit_of_work() as work:
        assert work.funds.all() == (newer,)


def test_save_updates_a_fund_whose_holding_lines_point_at_it(database: Database) -> None:
    """The row is changed in place, so the lines that point at it never lose their fund."""
    line = Holding(
        fund_code="ALPHA",
        line_number=1,
        instrument_id=1,
        isin=_ISIN,
        issuer_name="ALPHA CORP",
        title=None,
        lei=None,
        cusip=None,
        sedol=None,
        asset_category="EC",
        currency="USD",
    )
    renamed = replace(_ALPHA, name="Alpha World ETF")
    with database.unit_of_work() as work:
        company = work.companies.add("Alpha Corp", None)
        work.instruments.add(company.company_id, _ISIN)
        work.funds.save(_ALPHA)
        work.holdings.add(line)
        work.funds.save(renamed)

    with database.unit_of_work() as work:
        assert work.funds.all() == (renamed,)
        assert work.holdings.all() == (line,)


def test_save_twice_with_the_same_values_changes_nothing(database: Database) -> None:
    """Loading the same filing again leaves the fund as it was."""
    with database.unit_of_work() as work:
        work.funds.save(_ALPHA)
        work.funds.save(_ALPHA)

    with database.unit_of_work() as work:
        assert work.funds.all() == (_ALPHA,)


@pytest.mark.parametrize(
    "fund",
    [
        pytest.param(replace(_ALPHA, fund_code="alpha"), id="lower-case code"),
        pytest.param(replace(_ALPHA, name=""), id="empty name"),
        pytest.param(replace(_ALPHA, sec_series_id="11"), id="series id of the wrong shape"),
        pytest.param(
            replace(_ALPHA, sec_filing_number="480"), id="filing number of the wrong shape"
        ),
    ],
)
def test_save_refuses_a_value_of_the_wrong_shape(database: Database, fund: Fund) -> None:
    """The schema's check reaches the caller as pyvalue's own error."""
    with database.unit_of_work() as work:
        with pytest.raises(ConstraintError, match="the fund table refused a row"):
            work.funds.save(fund)

        assert work.funds.all() == ()


def test_save_refuses_a_second_fund_for_one_sec_series(database: Database) -> None:
    """One SEC series is one fund, whatever code it is given."""
    with database.unit_of_work() as work:
        work.funds.save(_ALPHA)

        with pytest.raises(ConstraintError, match="UNIQUE constraint failed: fund.sec_series_id"):
            work.funds.save(
                replace(_ALPHA, fund_code="ALPHB", sec_filing_number="0000000011-26-000999")
            )


def test_save_refuses_one_filing_loaded_as_two_funds(database: Database) -> None:
    """A filing states the holdings of one fund."""
    with database.unit_of_work() as work:
        work.funds.save(_ALPHA)

        with pytest.raises(
            ConstraintError, match="UNIQUE constraint failed: fund.sec_filing_number"
        ):
            work.funds.save(replace(_OMEGA, sec_filing_number=_ALPHA.sec_filing_number))
