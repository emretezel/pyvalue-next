"""The fund's pinned filing: where it is, its download, and the check that a file is it.

The request and the save are made by ``pyvalue.sources``, the one package
that downloads (ADR 0047): its SEC module sends the contact string, and its
store keeps a file whole or not at all. What is the universe load's own is
here: which filing is the pinned one, and that nothing else is ever kept or
read under its name.

Author: Emre Tezel
"""

from pathlib import Path

from pyvalue.sources.sec.folder import folder_address
from pyvalue.sources.sec.source import Fetch
from pyvalue.sources.sec.source import fetch as fetch_from_sec
from pyvalue.sources.store import save_whole
from pyvalue.universe.errors import FilingError
from pyvalue.universe.filing.nport import FiledLine, Filing, parse_filing, read_filing
from pyvalue.universe.funds import FundDefinition

# The name of the holdings document in the folder of every filing of the form.
_HOLDINGS_DOCUMENT: str = "primary_doc.xml"


def filing_address(fund: FundDefinition) -> str:
    """Return the permanent address of the pinned filing's holdings document.

    The number of a filing begins with the number of whoever sent it in, which
    may be a filing agent. The address needs the registrant's number.
    """
    return folder_address(str(fund.registrant_cik), fund.filing_number) + _HOLDINGS_DOCUMENT


def _pinned_lines(filing: Filing, fund: FundDefinition, where: str) -> tuple[FiledLine, ...]:
    """Return the lines of a filing, having made sure it is the fund's pinned one.

    Raises:
        FilingError: If the filing states another fund or another holdings
            date than the definition.
    """
    if filing.series_id != fund.series_id or filing.holdings_date != fund.holdings_date:
        raise FilingError(
            f"{where} is not the pinned {fund.code} filing: it states fund "
            f"{filing.series_id} and holdings date {filing.holdings_date.isoformat()}, where "
            f"{fund.series_id} and {fund.holdings_date.isoformat()} are expected"
        )
    return filing.lines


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
    return _pinned_lines(read_filing(path), fund, str(path))


def download_filing(
    fund: FundDefinition, destination: Path, user_agent: str, fetch: Fetch = fetch_from_sec
) -> None:
    """Download a fund's pinned filing and keep it only if it is that filing.

    What arrives is checked against the pin before anything is written, and
    then saved whole or not at all. So a file with the final name is always a
    complete, verified filing, even if the download was interrupted or the SEC
    answered with an error page.

    Args:
        fund: The fund whose pinned filing is downloaded.
        destination: Where to keep it.
        user_agent: The contact string the SEC asks for.
        fetch: What performs the request. Tests pass their own.

    Raises:
        SourceError: If the download fails or the file cannot be written.
        FilingError: If what arrived is not the pinned filing.
    """
    address = filing_address(fund)
    body = fetch(address, user_agent)
    try:
        _pinned_lines(parse_filing(body, address), fund, address)
    except FilingError as error:
        # The reader says what is wrong with the document. What the person
        # running the load needs to know first is that nothing was kept.
        raise FilingError(
            f"{address} did not return the pinned {fund.code} filing; nothing was kept"
        ) from error
    save_whole(body, destination)
