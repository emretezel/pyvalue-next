"""What everything read from the SEC shares: its names, its fetch, its pace.

Author: Emre Tezel
"""

from collections.abc import Callable

from pyvalue import sec_site
from pyvalue.sources.errors import NotAtSourceError, SourceError

# The SEC's code as a source (ADR 0041). It is what a saved filing says of
# itself, and what the table of sources will hold.
SOURCE_CODE: str = "SEC"

# The SEC's folder under `data/sources` (ADR 0045).
SOURCE_FOLDER: str = "sec"

# Where the SEC keeps its filings and its lists of them.
ARCHIVES: str = f"https://{sec_site.SEC_HOST}/Archives/"

# The SEC allows ten requests a second. Half of that leaves room for whatever
# else on this machine asks it, and keeps a long run well inside the rule.
SECONDS_BETWEEN_REQUESTS: float = 0.2

# A request that failed is made again after these waits. The second is long
# enough for a server that asked for a pause to have forgotten the client.
WAITS_BEFORE_ANOTHER_TRY: tuple[float, ...] = (5.0, 60.0)

# What fetches an address of the SEC: (address, contact string) -> the bytes
# of the answer. A parameter of this type lets tests stand in for the network.
type Fetch = Callable[[str, str], bytes]


def fetch(url: str, user_agent: str) -> bytes:
    """Fetch one document from ``www.sec.gov`` for the sources component.

    Args:
        url: An ``https://www.sec.gov/`` address.
        user_agent: The contact string the SEC asks for.

    Raises:
        NotAtSourceError: If the SEC answers that it has no such document.
        SourceError: If the download fails for any other reason. No message
            carries the contact string.
    """
    return sec_site.fetch_from_sec(url, user_agent, SourceError, not_found=NotAtSourceError)
