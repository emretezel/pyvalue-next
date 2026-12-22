"""The agent of the proof of concept: the fixer, and what it is run with (ADR 0068).

Code owns the order of work, and the model decides only inside a case. This
package holds the one module that asks a model (``model``), the words of a
conversation in a form no library owns (``conversation``), the ledger of what
every call cost (``ledger``), the bounded loop (``loop``), what the agent is
shown of the tagged data (``views``) and of the pages a person reads
(``pages``, ADR 0070), the fixer's tools (``tools``), its prompt
(``prompt``), the handling of one case from start to finish (``fixer``), the
saved answers (``answers``), the work of one company from its saved reports
to what a run keeps of it (``company``, ADR 0089), the run over the companies
(``run``) and the files it writes (``output``).

Author: Emre Tezel
"""

from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import DEFAULT_LIMIT, LEDGER_FILE, Ledger
from pyvalue.poc.agent.model import (
    DEFAULT_EFFORT,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    EFFORTS,
    PRICES,
    ClaudeModel,
)
from pyvalue.poc.agent.run import (
    AGENTS_SIDE_BY_SIDE,
    FAILURES_IN_A_ROW_THAT_STOP_A_RUN,
    FixOutcome,
    fix_companies,
)

__all__ = [
    "AGENTS_SIDE_BY_SIDE",
    "DEFAULT_EFFORT",
    "DEFAULT_LIMIT",
    "DEFAULT_MAX_TOKENS",
    "DEFAULT_MODEL",
    "EFFORTS",
    "FAILURES_IN_A_ROW_THAT_STOP_A_RUN",
    "LEDGER_FILE",
    "PRICES",
    "ClaudeModel",
    "FixOutcome",
    "Ledger",
    "Verdict",
    "fix_companies",
]
