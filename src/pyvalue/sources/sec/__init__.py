"""The SEC as a source of companies' yearly and quarterly reports (ADR 0045, ADR 0054, ADR 0055).

The download saves them (``download``); the load reads what is saved
(``saved``, ``reading``) without a request. The pages a person reads, where
they are saved with a report, have a reader of their own (``documents``,
ADR 0070).

Author: Emre Tezel
"""

from pyvalue.sources.sec.companies import (
    Finding,
    FoundBy,
    Security,
    is_us_company,
    report_of_a_us_company,
)
from pyvalue.sources.sec.documents import (
    Industry,
    SavedDocument,
    document_lines,
    filer_industry,
    report_documents,
    saved_documents,
)
from pyvalue.sources.sec.download import SecDownload, download_sec
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import saved_packages
from pyvalue.sources.sec.reading import (
    READER,
    PrintedReport,
    SavedReport,
    Statement,
    StatementKind,
    read_printed_report,
    read_saved_report,
)
from pyvalue.sources.sec.report import FilingOutcome, FilingStatus, ReportFiles
from pyvalue.sources.sec.saved import SavedAtSec, SavedCompany, SavedFiling, saved_at_sec
from pyvalue.sources.sec.source import SOURCE_CODE, SOURCE_NAME

__all__ = [
    "READER",
    "SOURCE_CODE",
    "SOURCE_NAME",
    "Filing",
    "FilingOutcome",
    "FilingStatus",
    "Finding",
    "FoundBy",
    "Industry",
    "PrintedReport",
    "ReportFiles",
    "SavedAtSec",
    "SavedCompany",
    "SavedDocument",
    "SavedFiling",
    "SavedReport",
    "SecDownload",
    "Security",
    "Statement",
    "StatementKind",
    "document_lines",
    "download_sec",
    "filer_industry",
    "is_us_company",
    "read_printed_report",
    "read_saved_report",
    "report_documents",
    "report_of_a_us_company",
    "saved_at_sec",
    "saved_documents",
    "saved_packages",
]
