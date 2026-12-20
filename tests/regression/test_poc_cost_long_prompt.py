"""Regression: a request of Claude Haiku 5.5 with a long prompt was priced a fifth of its cost.

Claude Haiku 5.5 has two lists of prices, chosen by the length of the prompt:
a request whose prompt is over 100,000 tokens costs five times as much, for
every kind of token, and what is read from the cache and written to it counts
toward the length. The ledger knew one list. When the prices were written a
case stayed far below 100,000 tokens; since the agent reads pages (ADR 0070)
it does not. Seven requests of the runs to 2026-12-20 were over it, and the
ledger is USD 0.09 too low for them (ADR 0074).

The case here is one of them, as the ledger wrote it: AT&T's interest income
in the run ``claude-haiku-5-5-left-out`` of 2026-12-20, the thirteenth
request of the case, with a prompt of 104,614 tokens.

Author: Emre Tezel
"""

from decimal import Decimal

import pytest

from pyvalue.poc.agent.conversation import Usage
from pyvalue.poc.agent.model import HAIKU, cost

pytestmark = pytest.mark.regression

# The request's tokens, as the ledger holds them.
_REQUEST = Usage(input=2, output=1_221, cache_read=97_924, cache_write=6_688)

# What the ledger wrote for it, at the prices of a prompt of up to 100,000 tokens.
_WRITTEN = Decimal("0.00242594")


def test_a_request_with_a_prompt_over_100000_tokens_costs_the_second_lists_prices() -> None:
    """Five times what the ledger wrote: 1.2 cents and not a quarter of a cent."""
    assert _REQUEST.prompt == 104_614

    assert cost(HAIKU, _REQUEST) == 5 * _WRITTEN == Decimal("0.0121297")
