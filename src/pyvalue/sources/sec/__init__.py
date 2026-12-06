"""The SEC as a source of companies' yearly reports (ADR 0045).

Author: Emre Tezel
"""

from pyvalue.sources.sec.companies import Finding, FoundBy, Security
from pyvalue.sources.sec.download import SecDownload, download_sec
from pyvalue.sources.sec.index import YearlyFiling
from pyvalue.sources.sec.report import FilingOutcome, FilingStatus, ReportFiles

__all__ = [
    "FilingOutcome",
    "FilingStatus",
    "Finding",
    "FoundBy",
    "ReportFiles",
    "SecDownload",
    "Security",
    "YearlyFiling",
    "download_sec",
]
