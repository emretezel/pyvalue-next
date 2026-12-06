"""Ask ``www.sec.gov`` for one document, with the contact string it wants.

The SEC asks automated clients to identify themselves with a contact string in
the ``User-Agent`` header. That string names a person, so there is one function
that sends it, here, and every part of pyvalue that reads from the SEC goes
through it: the universe load for a fund's holdings filing, and the download of
companies' yearly reports (ADR 0045). The string goes to ``www.sec.gov`` over
HTTPS and nowhere else, is never followed along a redirect, and never appears
in a message.

The module lives outside every component, like ``pyvalue.http``, so that each
component can ask the SEC without depending on another, and names its own
error.

Author: Emre Tezel
"""

from pyvalue.errors import PyvalueError
from pyvalue.http import fetch_https

# The one host a contact string may be sent to. A change of this constant is a
# change of where personal data may go.
SEC_HOST: str = "www.sec.gov"


def fetch_from_sec(
    url: str,
    user_agent: str,
    error: type[PyvalueError],
    *,
    not_found: type[PyvalueError] | None = None,
) -> bytes:
    """Fetch one document from ``www.sec.gov``.

    Args:
        url: An ``https://www.sec.gov/`` address.
        user_agent: The contact string the SEC asks for.
        error: The error to raise. Each component has its own.
        not_found: The error to raise when the SEC answers that it has no
            document at the address. Without it, that is a failed download
            like any other.

    Returns:
        The document's bytes, decompressed.

    Raises:
        PyvalueError: Of the class given as ``error`` (or as ``not_found``),
            if the address is not on ``www.sec.gov`` over HTTPS, or the
            download fails. The message never carries the contact string.
    """
    # The shared fetch refuses every other host and every redirect, which is
    # what keeps the contact string where it belongs.
    return fetch_https(url, SEC_HOST, {"User-Agent": user_agent}, error, not_found=not_found)
