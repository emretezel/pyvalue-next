"""Regression: an answer code kept was replaced by a second answer of the same reply.

In the run `debt-3` of 2026-12-30 the agent's last reply on McDonald's total
debt held two calls of ``submit``: its answer, which code kept, and then one
with no line at all and the reason "placeholder". Code carries out every
call of a reply, and took the last answer given as the conversation's end:
the conversation ended refused, McDonald's had no total debt, and its three
gates were not worked out where the run before had passed all three.

The first answer code can keep is the conversation's answer, wherever it
stands in the reply.

Author: Emre Tezel
"""

from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import pytest

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.figures import TOTAL_DEBT
from pyvalue.poc2.tools import SUBMIT, desk_of
from pyvalue.poc2.work import work_figure

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"


def _answer(*tags: str, reason: str) -> dict[str, object]:
    """An answer that adds some tags up; with no tag, an answer that names nothing."""
    line = {
        "read": "sum",
        "tags": [{"tag": tag, "sign": "+", "part": ""} for tag in tags],
        "since": "",
        "until": "",
    }
    return {
        "answer": "lines",
        "lines": [line] if tags else [],
        "page_amounts": [],
        "not_stated": [],
        "reasons": [],
        "reason": reason,
    }


@pytest.mark.regression
def test_a_kept_answer_is_not_replaced_by_an_empty_answer_of_the_same_reply(
    tmp_path: Path, poc2_alpha: CompanyFilings, scripted: Callable[..., Model]
) -> None:
    """One reply, two answers: the one code keeps, and a placeholder after it."""
    kept = _answer(COMMERCIAL_PAPER, CURRENT_PART, LONG_TERM, reason="the balance sheet")
    placeholder = _answer(reason="placeholder")
    reply = Reply(
        "",
        (ToolCall("first", SUBMIT, kept), ToolCall("second", SUBMIT, placeholder)),
        "tool_use",
        Usage(1_000, 100, 0, 0),
    )
    model = scripted(lambda *_: reply)
    ledger = Ledger(tmp_path / "ledger.csv", Decimal(55))

    outcome = work_figure(TOTAL_DEBT, desk_of(poc2_alpha), model, ledger, "trial")

    assert outcome.verdict is Verdict.KEPT
    assert outcome.arguments == kept
    assert outcome.note == "the balance sheet"
    # The conversation ended with that reply: nothing was asked again.
    assert outcome.spent.turns == 1
