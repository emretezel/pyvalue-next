"""Regression: a line of cash that a report states below zero passed with no question (ADR 0152).

McDonald's reports state the cash of its businesses held for sale as 174.0
million below zero at the end of 2016 and as 134.8 below zero a quarter
later. Added like any other line, cash read 1,049.4 and 2,277.4 million,
above zero and a quarter and a tenth too low, and nothing asked. The agent
of the run `cash-4` took the line away for those two days, which gives
1,397.4 and 2,547.0; the run's file wrote the line with a plus all the same.

Here the same shape on made-up reports, in whole millions: the line is asked
about whichever sign the answer gives it, and the file writes the sign.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest

from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.cash import CASH
from pyvalue.poc2.judgement import Judgement, judge
from pyvalue.poc2.output import write_run
from pyvalue.poc2.reading import Answer
from pyvalue.poc2.run import CompanyWorked
from pyvalue.poc2.tools import desk_of
from pyvalue.poc2.work import FigureOutcome

pytestmark = pytest.mark.regression

MONEY: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
HELD_FOR_SALE: str = "us-gaap:DisposalGroupIncludingDiscontinuedOperationCashAndCashEquivalents"
TOTAL_ASSETS: str = "us-gaap:Assets"
BELOW: str = f"below:{HELD_FOR_SALE}"

type MakeCompany = Callable[..., CompanyFilings]


@pytest.fixture
def filings(poc2_company: MakeCompany) -> CompanyFilings:
    """Alpha over 2024 and 2025, whose note states cash held for sale below zero on two days."""
    return poc2_company(
        {
            2024: {MONEY: (2000, 2100, 2200, 1223), TOTAL_ASSETS: (30000,) * 4},
            2025: {MONEY: (2412, 2300, 2400, 2500), TOTAL_ASSETS: (30000,) * 4},
        },
        notes={
            2024: {HELD_FOR_SALE: (None, None, None, -174)},
            2025: {HELD_FOR_SALE: (-135, None, None, None)},
        },
        labels={
            MONEY: "Cash and equivalents",
            HELD_FOR_SALE: "Cash of businesses held for sale",
        },
        sums={TOTAL_ASSETS: (MONEY,)},
    )


def _answer(sign: int) -> Answer:
    """Cash alone, but for the two days: there with the cash held for sale, by the sign given."""
    money = Term(MONEY, 1)

    def row(*terms: Term, since: date | None, until: date | None) -> AgentRow:
        return AgentRow(CASH.figure, RowKind.READ_ANY, terms, since, until)

    return Answer(
        CASH,
        (
            row(money, since=None, until=date(2024, 9, 30)),
            row(
                money,
                Term(HELD_FOR_SALE, sign),
                since=date(2024, 12, 31),
                until=date(2025, 3, 31),
            ),
            row(money, since=date(2025, 6, 30), until=None),
        ),
    )


def _judge(filings: CompanyFilings, answer: Answer, reasons: dict[str, str]) -> Judgement:
    desk = desk_of(filings)
    return judge(desk.filings, desk.listed(CASH), desk.days, answer, reasons, Pages())


def _the_two_days(judgement: Judgement) -> list[int | None]:
    return [each.value for each in judgement.days[3:5]]


def test_the_line_added_as_stated_is_asked_about_though_cash_stays_above_zero(
    filings: CompanyFilings,
) -> None:
    """What passed with no question: 1,223 and 174 below zero read as 1,049."""
    judgement = _judge(filings, _answer(1), {})

    assert _the_two_days(judgement) == [1_049_000_000, 2_277_000_000]
    assert judgement.refusals == ()
    assert BELOW in [doubt.key for doubt in judgement.doubts]
    assert not judgement.kept


def test_the_line_taken_away_is_kept_once_the_agent_says_why_and_is_written_with_its_minus(
    filings: CompanyFilings, tmp_path: Path
) -> None:
    """What the agent did at McDonald's: the sign turned for the two days alone."""
    answer = _answer(-1)
    asked = _judge(filings, answer, {})
    reasons = {doubt.key: "the page prints 174 as cash of the businesses" for doubt in asked.doubts}
    judgement = _judge(filings, answer, reasons)

    assert _the_two_days(judgement) == [1_397_000_000, 2_547_000_000]
    assert BELOW in reasons and not asked.kept
    assert judgement.kept

    desk = desk_of(filings)
    outcome = FigureOutcome(CASH, Verdict.KEPT, answer, reasons, judgement)
    files = write_run(
        tmp_path, [CASH], [CompanyWorked(filings.company, desk.days, None, (outcome,))]
    )
    rows = files.days["cash"].read_text(encoding="utf-8").splitlines()

    assert rows[4].startswith(
        f"Alpha,0000001001,2024-12-31,read,1397000000,{MONEY} - {HELD_FOR_SALE},"
    )
    assert rows[5].startswith(
        f"Alpha,0000001001,2025-03-31,read,2547000000,{MONEY} - {HELD_FOR_SALE},"
    )
    # A day read from cash alone is written as before.
    assert rows[6].startswith(f"Alpha,0000001001,2025-06-30,read,2300000000,{MONEY},")
