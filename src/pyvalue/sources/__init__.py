"""The sources of companies' statements, and what is downloaded from them.

A source is a place statements are read from: a regulator's tagged data, an
official store of filed reports, a company's own website (ADR 0038). This
package finds a company at a source, lists its filings and saves them as
files under ``data/sources`` (ADR 0045). The files are the lasting layer:
every table is built from them by a load, and a download never writes the
database (ADR 0041).

The SEC is the first source. What every source will share is here from the
start: the folder layout (``store``), the pace of the requests (``pace``),
and the decisions file for what code cannot find (``identifier_decisions``).
The common interface of ADR 0038 is written when a second source gives it a
second case.

Author: Emre Tezel
"""

from pyvalue.sources.decisions.identifier import (
    IdentifierDecision,
    packaged_identifier_decisions,
    read_identifier_decisions,
)
from pyvalue.sources.errors import NotAtSourceError, SourceError
from pyvalue.sources.sec import FilingStatus, SecDownload, download_sec
from pyvalue.sources.store import DEFAULT_REPORTS_DIR, DEFAULT_SOURCES_DIR

__all__ = [
    "DEFAULT_REPORTS_DIR",
    "DEFAULT_SOURCES_DIR",
    "FilingStatus",
    "IdentifierDecision",
    "NotAtSourceError",
    "SecDownload",
    "SourceError",
    "download_sec",
    "packaged_identifier_decisions",
    "read_identifier_decisions",
]
