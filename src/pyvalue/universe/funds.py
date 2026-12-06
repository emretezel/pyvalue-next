"""The fund the universe is built from, and the filing it is read from.

The fund is fixed by ADR 0039 and the exact filing is pinned here by its SEC
filing number (ADR 0009). To load newer holdings, change the filing number
and the date here: the fund moves to its newest filing once a quarter, by the
steps in ``CLAUDE.md``. To use another fund company, add its funds here and
give the company an adapter.

Author: Emre Tezel
"""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

from pyvalue.universe.errors import FilingError
from pyvalue.universe.nport import FiledLine, read_filing


class Sponsor(StrEnum):
    """The company that runs a fund, which decides how its filing is read.

    Each sponsor has one adapter that turns the lines of its filings into
    the common holding line (ADR 0016, ADR 0044).
    """

    ISHARES = "ishares"


@dataclass(frozen=True, slots=True)
class FundDefinition:
    """One fund, and its holdings filing named precisely enough to fetch it again.

    Attributes:
        code: pyvalue's own code for the fund: its ticker. It names the fund
            in files, in output and in the ``fund`` table.
        name: The fund's name.
        sponsor: The company that runs the fund.
        series_id: The SEC's id of the fund. A filing states it, which is how
            a downloaded file is checked against this definition.
        registrant_cik: The SEC's number of the registrant, without leading
            zeros. It is part of the filing's address.
        filing_number: The SEC's number of the pinned filing (its accession
            number).
        holdings_date: The day that filing states the holdings for.
    """

    code: str
    name: str
    sponsor: Sponsor
    series_id: str
    registrant_cik: int
    filing_number: str
    holdings_date: date

    @property
    def filing_url(self) -> str:
        """The permanent address of the filing's holdings document at the SEC."""
        folder = self.filing_number.replace("-", "")
        return f"https://www.sec.gov/Archives/edgar/data/{self.registrant_cik}/{folder}/primary_doc.xml"

    @property
    def filing_file_name(self) -> str:
        """The name the filing is kept under locally, such as ``URTH_<number>.xml``."""
        return f"{self.code}_{self.filing_number}.xml"


# One fund today (ADR 0039). It stays a list, because the load reads any
# number of funds: the order is the order of loading, and the first fund that
# names a company decides how its name is spelled in the database (ADR 0006).
FUNDS: tuple[FundDefinition, ...] = (
    FundDefinition(
        code="URTH",
        name="iShares MSCI World ETF",
        sponsor=Sponsor.ISHARES,
        series_id="S000035395",
        # The registrant is iShares, Inc.
        registrant_cik=930667,
        filing_number="0001004726-26-010092",
        holdings_date=date(2026, 8, 31),
    ),
)


def read_pinned_filing(path: Path, fund: FundDefinition) -> tuple[FiledLine, ...]:
    """Read a filing file and make sure it is the fund's pinned filing.

    Args:
        path: The local file.
        fund: The fund whose pinned filing the file is supposed to be.

    Returns:
        Every line of the filing.

    Raises:
        FilingError: If the file cannot be read as a filing, or it states
            another fund or another holdings date than the definition. That
            catches a file saved under the wrong name and an error page saved
            in place of a filing.
    """
    filing = read_filing(path)
    if filing.series_id != fund.series_id or filing.holdings_date != fund.holdings_date:
        raise FilingError(
            f"{path} is not the pinned {fund.code} filing: it states fund "
            f"{filing.series_id} and holdings date {filing.holdings_date.isoformat()}, where "
            f"{fund.series_id} and {fund.holdings_date.isoformat()} are expected"
        )
    return filing.lines
