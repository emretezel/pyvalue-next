"""Tests for ``pyvalue.universe.funds``: the fund of ADR 0039 and its pinned filing.

Author: Emre Tezel
"""

import re
from datetime import date
from pathlib import Path

import pytest

from pyvalue.universe import ADAPTERS, FUNDS, FilingError, FundDefinition, Sponsor
from pyvalue.universe.funds import read_pinned_filing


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


def test_the_address_is_the_permanent_one_at_the_sec() -> None:
    """Registrant number without leading zeros, filing number without dashes.

    The number of a filing begins with the number of whoever sent it in, which
    for this fund is a filing agent and not the registrant. The address needs
    the registrant's.
    """
    (fund,) = FUNDS

    assert fund.filing_url == (
        "https://www.sec.gov/Archives/edgar/data/930667/000100472626010092/primary_doc.xml"
    )


def test_the_local_file_is_named_by_code_and_filing_number() -> None:
    """A newer pin gets a new file name, so an old download is never mistaken for it."""
    assert FUNDS[0].filing_file_name == "URTH_0001004726-26-010092.xml"
    assert len({fund.filing_file_name for fund in FUNDS}) == len(FUNDS)


def test_a_file_that_is_the_pinned_filing_is_read(filings_dir: Path) -> None:
    """The sample filing carries the series id and the date of the pin."""
    (fund,) = FUNDS

    assert len(read_pinned_filing(filings_dir / fund.filing_file_name, fund)) == 31


def test_a_file_of_another_fund_is_refused(filings_dir: Path) -> None:
    """A filing saved under the wrong name must not be loaded as that fund."""
    (fund,) = FUNDS
    path = filings_dir / fund.filing_file_name
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "<seriesId>S000035395</seriesId>", "<seriesId>S000099999</seriesId>"
        ),
        encoding="utf-8",
    )

    with pytest.raises(
        FilingError, match="is not the pinned URTH filing: it states fund S000099999"
    ):
        read_pinned_filing(path, fund)


def test_a_file_for_another_holdings_date_is_refused(filings_dir: Path) -> None:
    """An older or newer filing of the right fund is still not the pinned one."""
    (fund,) = FUNDS
    path = filings_dir / fund.filing_file_name
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "<repPdDate>2026-08-31</repPdDate>", "<repPdDate>2026-05-31</repPdDate>"
        ),
        encoding="utf-8",
    )

    with pytest.raises(FilingError, match="holdings date 2026-05-31, where .* 2026-08-31"):
        read_pinned_filing(path, fund)


def test_a_file_that_is_no_filing_is_refused(tmp_path: Path) -> None:
    """The reader's own refusal passes through unchanged."""
    path = tmp_path / "page.xml"
    path.write_text("<html><body>Not found</body></html>", encoding="utf-8")

    with pytest.raises(FilingError, match="is not an N-PORT filing"):
        read_pinned_filing(path, FUNDS[0])
