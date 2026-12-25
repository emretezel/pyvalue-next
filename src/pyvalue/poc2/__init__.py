"""The second proof of concept: the agent works out a figure, code reads it (ADR 0138, ADR 0139).

A second trial beside the first (``pyvalue.poc``), which stays as it is and
is the yardstick. Here no plain mapping makes a first reading: the agent is
shown every saved report of a company and names the lines a figure is read
from, and code reads the amounts, raises its doubts and keeps the answer.

The first phase is one figure, short-term debt, and a second conversation
that decides what kind of company it is: one whose invested capital says
nothing is left out whole (ADR 0139). It is still a proof of concept, kept
plain, until the author merges it into the production part of the tree.

Author: Emre Tezel
"""

from pyvalue.poc2.companies import DRAWN, KNOWN, PICKED, SAMPLE, named
from pyvalue.poc2.errors import Poc2Error
from pyvalue.poc2.output import RunFiles, write_run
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
from pyvalue.poc2.score import Agreement, score_debt, score_kinds, write_score

__all__ = [
    "AGENTS_SIDE_BY_SIDE",
    "DEFAULT_LIMIT",
    "DEFAULT_POC2_DIR",
    "DRAWN",
    "KNOWN",
    "LEDGER_FILE",
    "PICKED",
    "RUNS_FOLDER",
    "SAMPLE",
    "Agreement",
    "CompanyWorked",
    "Poc2Error",
    "RunFiles",
    "RunOutcome",
    "named",
    "run_companies",
    "score_debt",
    "score_kinds",
    "write_run",
    "write_score",
]
