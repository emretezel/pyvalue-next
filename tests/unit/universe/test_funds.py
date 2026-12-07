"""Tests for ``pyvalue.universe.funds``: the fund of ADR 0039 and the pin of its filing.

Author: Emre Tezel
"""

import re
from datetime import date

import pytest

from pyvalue.universe import ADAPTERS, FUNDS, FundDefinition, Sponsor


def test_the_fund_is_the_one_of_adr_0039() -> None:
    """One fund is read: the iShares MSCI World fund, by its SEC series."""
    assert [(fund.code, fund.name, fund.series_id) for fund in FUNDS] == [
        ("URTH", "iShares MSCI World ETF", "S000035395")
    ]


def test_every_fund_names_a_sponsor_that_has_an_adapter() -> None:
    """A fund without an adapter could not be read: a slip to catch here, not in a run."""
    assert [fund.sponsor for fund in FUNDS] == [Sponsor.ISHARES]
    assert all(fund.sponsor in ADAPTERS for fund in FUNDS)


def test_the_pin_is_the_filing_of_the_latest_move() -> None:
    """Changing the pin changes the universe (ADR 0039), so the current one is spelled out here."""
    assert [(fund.filing_number, fund.holdings_date) for fund in FUNDS] == [
        ("0001004726-26-010092", date(2026, 8, 31)),
    ]


@pytest.mark.parametrize("fund", FUNDS, ids=lambda fund: str(fund.code))
def test_a_definition_has_the_shape_the_sec_uses(fund: FundDefinition) -> None:
    """A mistyped number would only show up as a failed download."""
    assert re.fullmatch(r"S[0-9]{9}", fund.series_id)
    assert re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", fund.filing_number)
    assert fund.registrant_cik > 0
    # The code is the key of the ``fund`` table: upper-case letters and digits.
    assert re.fullmatch(r"[A-Z0-9]+", fund.code)


def test_the_local_file_is_named_by_code_and_filing_number() -> None:
    """A newer pin gets a new file name, so an old download is never mistaken for it."""
    assert FUNDS[0].filing_file_name == "URTH_0001004726-26-010092.xml"
    assert len({fund.filing_file_name for fund in FUNDS}) == len(FUNDS)
