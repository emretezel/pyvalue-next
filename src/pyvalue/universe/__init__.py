"""The universe load: a fund's SEC holdings filing into ``company`` and ``instrument``.

Which fund, and what is kept out and added by hand, is ADR 0039. How its
filing is read is ADR 0044. The rules of the load are ADR 0006. How it is run,
where its files go and what it leaves for an agent is ADR 0009. How a decision
on a company's legal-entity identifier is applied is ADR 0010, and which
identifier it may name is ADR 0011. How a decision on a company's name is
applied is ADR 0012, and how a security is kept out of the universe is
ADR 0013. How a depositary receipt is read as its ordinary share is ADR 0015.

Author: Emre Tezel
"""

from pyvalue.universe.decisions.added import Addition
from pyvalue.universe.decisions.excluded import Exclusion
from pyvalue.universe.decisions.lei import LeiDecision
from pyvalue.universe.decisions.name import NameDecision
from pyvalue.universe.decisions.ordinary_share import OrdinaryShare
from pyvalue.universe.errors import FilingError, UniverseError
from pyvalue.universe.filing.holdings import FundHoldings, HoldingLine, SponsorAdapter
from pyvalue.universe.filing.ishares import ishares_holdings
from pyvalue.universe.filing.nport import FiledLine
from pyvalue.universe.funds import FUNDS, FundDefinition, Sponsor
from pyvalue.universe.load import (
    AgentCase,
    AgentCaseReason,
    LoadResult,
    NotLoadedLine,
    NotLoadedReason,
    load_holdings,
)
from pyvalue.universe.output import OutputFiles
from pyvalue.universe.pipeline import (
    ADAPTERS,
    DEFAULT_FILINGS_DIR,
    DEFAULT_OUTPUT_DIR,
    UniverseLoad,
    load_universe,
)

__all__ = [
    "ADAPTERS",
    "DEFAULT_FILINGS_DIR",
    "DEFAULT_OUTPUT_DIR",
    "FUNDS",
    "Addition",
    "AgentCase",
    "AgentCaseReason",
    "Exclusion",
    "FiledLine",
    "FilingError",
    "FundDefinition",
    "FundHoldings",
    "HoldingLine",
    "LeiDecision",
    "LoadResult",
    "NameDecision",
    "NotLoadedLine",
    "NotLoadedReason",
    "OrdinaryShare",
    "OutputFiles",
    "Sponsor",
    "SponsorAdapter",
    "UniverseError",
    "UniverseLoad",
    "ishares_holdings",
    "load_holdings",
    "load_universe",
]
