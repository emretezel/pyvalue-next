"""Regression: a line whose name did not say what it is was not in the opening of a conversation.

Northern Trust prints the money it keeps with the central bank apart from
its cash. The name of that line did not say "cash", so the opening of its
conversation on cash did not show it, and the run read the bank's cash
without it. The blind reading of 2026-12-28 found it (ADR 0143). A word was
added to the names that tell cash, which mends that name and not the next.

Since ADR 0151 the opening lists every tag of the company's reports,
whatever a line is called.

Author: Emre Tezel
"""

from collections.abc import Callable

import pytest

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.cash import CASH, can_be_cash
from pyvalue.poc2.prompt import figure_opening
from pyvalue.poc2.tools import desk_of

MONEY: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
# A line of money that no word of the names that tell cash speaks of.
RESERVE: str = "alph:BalancesAtReserveBank"
TOTAL_ASSETS: str = "us-gaap:Assets"


@pytest.mark.regression
def test_a_line_its_name_does_not_tell_is_in_the_opening_on_cash(
    poc2_company: Callable[..., CompanyFilings],
) -> None:
    """The balance sheet prints 40 at the reserve bank beside cash of 110."""
    filings = poc2_company(
        {
            2025: {
                MONEY: (110, 110, 110, 110),
                RESERVE: (40, 40, 40, 40),
                TOTAL_ASSETS: (150, 150, 150, 150),
            }
        },
        labels={MONEY: "Cash and cash equivalents", RESERVE: "Balances at the reserve bank"},
        sums={TOTAL_ASSETS: (MONEY, RESERVE)},
    )
    desk = desk_of(filings)
    reserve = next(line for line in desk.lines if line.tag == RESERVE)

    opening = figure_opening(CASH, desk.filings, desk.listed(CASH), desk.days, desk.tags, 32)

    # Its name still does not say cash: no table of amounts picks it.
    assert not can_be_cash(reserve)
    assert f"Balances at the reserve bank | {RESERVE} |" in opening
