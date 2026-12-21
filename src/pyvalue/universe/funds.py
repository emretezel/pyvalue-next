"""The fund the universe is built from, and the filing it is read from.

The fund is fixed by ADR 0039 and the exact filing is pinned here by its SEC
filing number (ADR 0009). To load newer holdings, change the filing number
and the date here: the fund moves to its newest filing once a quarter, by the
steps in ``docs/operations.md``. To use another fund company, add its funds here and
give the company an adapter.

The module holds definitions and nothing else, and depends on no other
(ADR 0047): where the filing is at the SEC, how it is downloaded and how a
file is checked against the pin is in ``pyvalue.universe.filing.pinned``.

Author: Emre Tezel
"""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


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
