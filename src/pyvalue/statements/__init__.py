"""pyvalue's own view of a company's financial statements.

The 43 figures pyvalue keeps, under its own names (``figures``); how a
figure's rows of a year are made from what each report states (``periods``);
the figures worked out from others (``rules``); the checks that judge a
figure by itself (``checks``); the mapping of tags to figures
(``decisions/mapping``); and the load that fills the tables of documents,
facts and figures from the saved reports (``pipeline``, ``load``). All of it
holds for any source a statement is read from (ADR 0048 to ADR 0055).

Author: Emre Tezel
"""

from pyvalue.statements.errors import StatementsError
from pyvalue.statements.load.result import FindingKind, LoadCounts, StatementsLoad
from pyvalue.statements.output import DEFAULT_REPORTS_DIR
from pyvalue.statements.pipeline import load_statements

__all__ = [
    "DEFAULT_REPORTS_DIR",
    "FindingKind",
    "LoadCounts",
    "StatementsError",
    "StatementsLoad",
    "load_statements",
]
