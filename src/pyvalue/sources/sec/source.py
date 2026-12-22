"""What everything read from the SEC shares: its host, its names, its fetch, its pace.

The SEC asks automated clients to identify themselves with a contact string in
the ``User-Agent`` header. That string names a person, so there is one
function that sends it, here, and every part of pyvalue that reads from the
SEC goes through it: the download of companies' yearly reports (ADR 0045),
and the universe load for a fund's holdings filing (ADR 0047). The string goes
to ``www.sec.gov`` over HTTPS and nowhere else, is never followed along a
redirect, and never appears in a message.

Author: Emre Tezel
"""

from collections.abc import Callable

from pyvalue.sources.http import fetch_https

# The one host a contact string may be sent to. A change of this constant is a
# change of where personal data may go.
SEC_HOST: str = "www.sec.gov"

# The SEC's code as a source (ADR 0041). It is what a saved filing says of
# itself, and what the table of sources will hold.
SOURCE_CODE: str = "SEC"

# The SEC's folder under `data/sources` (ADR 0045).
SOURCE_FOLDER: str = "sec"

# What the SEC is called in the table of sources (ADR 0041).
SOURCE_NAME: str = "The SEC's EDGAR"

# Where the SEC keeps its filings and its lists of them.
ARCHIVES: str = f"https://{SEC_HOST}/Archives/"

# The SEC allows ten requests a second. Eight, the author's choice (ADR 0088),
# leaves room for a request that starts a little late and falls next to the
# one after it.
SECONDS_BETWEEN_REQUESTS: float = 0.125

# How many filings are downloaded side by side. One at a time waits for each
# answer and never reaches the pace above; so many fill it, and share it. More
# would only wait for each other.
DOWNLOADS_SIDE_BY_SIDE: int = 8

# A request that failed is made again after these waits. The second is long
# enough for a server that asked for a pause to have forgotten the client.
WAITS_BEFORE_ANOTHER_TRY: tuple[float, ...] = (5.0, 60.0)

# What fetches an address of the SEC: (address, contact string) -> the bytes
# of the answer. A parameter of this type lets tests stand in for the network.
type Fetch = Callable[[str, str], bytes]


def fetch(url: str, user_agent: str) -> bytes:
    """Fetch one document from ``www.sec.gov``.

    Args:
        url: An ``https://www.sec.gov/`` address.
        user_agent: The contact string the SEC asks for.

    Returns:
        The document's bytes, decompressed.

    Raises:
        NotAtSourceError: If the SEC answers that it has no such document.
        SourceError: If the address is not on ``www.sec.gov`` over HTTPS, or
            the download fails for any other reason. No message carries the
            contact string.
    """
    # The shared fetch refuses every other host and every redirect, which is
    # what keeps the contact string where it belongs.
    return fetch_https(url, SEC_HOST, {"User-Agent": user_agent})
