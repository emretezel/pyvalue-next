"""The SEC as a source of companies' yearly and quarterly reports (ADR 0045, ADR 0054).

Author: Emre Tezel
"""

from pyvalue.sources.sec.companies import Finding, FoundBy, Security
from pyvalue.sources.sec.download import SecDownload, download_sec
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.report import FilingOutcome, FilingStatus, ReportFiles

__all__ = [
    "Filing",
    "FilingOutcome",
    "FilingStatus",
    "Finding",
    "FoundBy",
    "ReportFiles",
    "SecDownload",
    "Security",
    "download_sec",
]
