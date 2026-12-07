"""The rules that turn holdings lines into companies and instruments (ADR 0006).

The load has three parts. Sorting is pure: it decides for every line whether
it is left out, is an ordinary security or is a depositary receipt, and needs
no database. Placing writes: it finds or adds the company of each line and
adds the instrument. Recording writes what the funds' documents say: one
``fund`` row per fund and one ``holding`` row per line that was loaded, each
pointing at the instrument its line was loaded as (ADR 0017, ADR 0021). Placing
and recording share
one unit of work, so a load is saved whole or not at all (ADR 0009).

Two kinds of decision overrule the filings, each for the security it names.
Where the funds disagree about a company's legal-entity identifier, a decision
says which one holds (ADR 0010, ADR 0011). Where a fund files a placeholder
instead of a company name, a decision gives the name (ADR 0012). In both cases
the decided value is what a line of that security is read as carrying, and
what its company is given.

A third kind of decision keeps a security out of the universe altogether
(ADR 0013): its lines are left out like debt, and reported with their own
reason. A fourth says that a security is a depositary receipt and names the
ordinary share it stands for (ADR 0015): its lines are read as lines of that
share, so the company stays in the universe through the share pyvalue
analyses. The load never deletes, so it refuses a database that already holds
a security of either kind.

A fifth adds a security that no fund holds (ADR 0039, ADR 0044). It is placed
after every line of the funds, by the same joins, and gets a company and an
instrument but no holding line.

Where each part is (ADR 0047): ``sorting`` and ``receipts`` hold the first,
``placing`` the second, ``recording`` the third. ``run`` joins them in one unit
of work, and ``result`` is what a load reports.

Author: Emre Tezel
"""

from pyvalue.universe.load.result import (
    AgentCase,
    AgentCaseReason,
    LoadResult,
    NotLoadedLine,
    NotLoadedReason,
)
from pyvalue.universe.load.run import load_holdings
from pyvalue.universe.load.sorting import name_key

__all__ = [
    "AgentCase",
    "AgentCaseReason",
    "LoadResult",
    "NotLoadedLine",
    "NotLoadedReason",
    "load_holdings",
    "name_key",
]
