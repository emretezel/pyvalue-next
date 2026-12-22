"""A proof of concept: a plain load, a check, and an agent that repairs what the check finds.

A trial on a few US companies, beside the statements load and without
changing it (ADR 0068). It reads a company's yearly and quarterly reports
into one row per quarter from a plain list of tags, checks what the screen's
gates read, and gives each problem to an agent, whose answer is a row that
names lines of the company's own filings and holds no amount. Code keeps a
row only when its check holds.

It writes only under ``data/poc/`` and opens no database itself. A run of the
agent on every US company asks the sources which companies those are, and
they read the universe (ADR 0091). If the trial is taken further, what stays
moves to where it belongs; if not, this package goes.

Author: Emre Tezel
"""

from pyvalue.poc.answer_key import Mark
from pyvalue.poc.checks import ProblemKind
from pyvalue.poc.companies import COMPANIES, Company, us_companies
from pyvalue.poc.errors import PocError
from pyvalue.poc.output import DEFAULT_POC_DIR
from pyvalue.poc.pipeline import CheckOutcome, ScoreOutcome, check_companies, score_companies

__all__ = [
    "COMPANIES",
    "DEFAULT_POC_DIR",
    "CheckOutcome",
    "Company",
    "Mark",
    "PocError",
    "ProblemKind",
    "ScoreOutcome",
    "check_companies",
    "score_companies",
    "us_companies",
]
