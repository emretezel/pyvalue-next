"""Download a pinned filing from the SEC.

The request itself is made by ``pyvalue.sec_site``, the one place that sends
the contact string the SEC asks for. This module adds what the universe load
needs around it: its own error, and a filing that is kept only if it is the
pinned one.

Author: Emre Tezel
"""

import contextlib
from collections.abc import Callable
from pathlib import Path

from pyvalue import sec_site
from pyvalue.universe.errors import FilingError
from pyvalue.universe.funds import FundDefinition, read_pinned_filing

# What fetches a URL: (url, contact string) -> the bytes of the response. A
# parameter of this type lets tests stand in for the network.
type Fetch = Callable[[str, str], bytes]


def fetch_from_sec(url: str, user_agent: str) -> bytes:
    """Fetch one document from ``www.sec.gov``.

    Args:
        url: An ``https://www.sec.gov/`` address.
        user_agent: The contact string the SEC asks for.

    Returns:
        The document's bytes, decompressed.

    Raises:
        FilingError: If the address is not on ``www.sec.gov`` over HTTPS, or
            the download fails.
    """
    return sec_site.fetch_from_sec(url, user_agent, FilingError)


def download_filing(
    fund: FundDefinition, destination: Path, user_agent: str, fetch: Fetch = fetch_from_sec
) -> None:
    """Download a fund's pinned filing and keep it only if it is that filing.

    The document is written under a temporary name, read back and checked
    against the pin, and only then given its final name. So a file with the
    final name is always a complete, verified filing, even if the download was
    interrupted or the SEC answered with an error page.

    Args:
        fund: The fund whose pinned filing is downloaded.
        destination: Where to keep it.
        user_agent: The contact string the SEC asks for.
        fetch: What performs the request. Tests pass their own.

    Raises:
        FilingError: If the download fails, the file cannot be written, or
            what arrived is not the pinned filing.
    """
    body = fetch(fund.filing_url, user_agent)
    partial = destination.with_name(destination.name + ".part")
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        partial.write_bytes(body)
        try:
            read_pinned_filing(partial, fund)
        except FilingError as error:
            # The reader's message names the temporary file, which is about to
            # be removed. Say where the document came from instead.
            raise FilingError(
                f"{fund.filing_url} did not return the pinned {fund.code} filing; nothing was kept"
            ) from error
        partial.replace(destination)
    except OSError as error:
        raise FilingError(
            f"cannot save the {fund.code} filing to {destination}: {error}"
        ) from error
    finally:
        # The temporary file must not stay, whatever happened. If it cannot be
        # removed either, the error already on its way is the one to report.
        with contextlib.suppress(OSError):
            partial.unlink(missing_ok=True)
