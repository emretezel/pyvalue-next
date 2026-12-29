"""The second proof of concept: the agent works out a figure, code reads it (ADR 0138, 0139, 0141).

A second trial beside the first (``pyvalue.poc``), which stays as it is and
is the yardstick. Here no plain mapping makes a first reading: the agent is
shown every saved report of a company and names the lines a figure is read
from, and code reads the amounts, raises its doubts and keeps the answer.

The first phase is one figure, short-term debt, and a second conversation
that decides what kind of company it is: one whose invested capital says
nothing is left out whole (ADR 0139). A figure is a description the code is
handed (``figures``), so that a second figure is no second copy of the code.
The second is total debt, which the gates of the screen read, asked directly
(ADR 0141). Cash, equity and operating profit follow, the last the first figure
of a period (ADR 0143, 0144, 0145), pretax income (ADR 0146) and income tax
(ADR 0148), the last of the six figures the first gate reads. It is still a
proof of concept, kept plain, until the author merges it into the production
part of the tree.

Author: Emre Tezel
"""

from pyvalue.poc2.cash import CASH
from pyvalue.poc2.companies import DRAWN, KNOWN, PICKED, SAMPLE, named, picked_for
from pyvalue.poc2.equity import EQUITY
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.figures import FIGURES, SHORT_TERM_DEBT, TOTAL_DEBT
from pyvalue.poc2.income_tax import INCOME_TAX
from pyvalue.poc2.operating_profit import OPERATING_PROFIT
from pyvalue.poc2.output import RunFiles, write_run
from pyvalue.poc2.pretax_income import PRETAX_INCOME
from pyvalue.poc2.run import (
    AGENTS_SIDE_BY_SIDE,
    DEFAULT_LIMIT,
    DEFAULT_POC2_DIR,
    LEDGER_FILE,
    RUNS_FOLDER,
    CompanyWorked,
    RunOutcome,
    run_companies,
)
from pyvalue.poc2.score import Agreement, score_figure, score_kinds, write_score
from pyvalue.poc2.spec import FigureSpec

__all__ = [
    "AGENTS_SIDE_BY_SIDE",
    "CASH",
    "DEFAULT_LIMIT",
    "DEFAULT_POC2_DIR",
    "DRAWN",
    "EQUITY",
    "FIGURES",
    "INCOME_TAX",
    "KNOWN",
    "OPERATING_PROFIT",
    "LEDGER_FILE",
    "PICKED",
    "PRETAX_INCOME",
    "RUNS_FOLDER",
    "SAMPLE",
    "SHORT_TERM_DEBT",
    "TOTAL_DEBT",
    "Agreement",
    "CompanyWorked",
    "FigureSpec",
    "Poc2Error",
    "RunFiles",
    "RunOutcome",
    "named",
    "picked_for",
    "run_companies",
    "score_figure",
    "score_kinds",
    "write_run",
    "write_score",
]
