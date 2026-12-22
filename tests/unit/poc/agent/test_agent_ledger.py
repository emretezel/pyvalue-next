"""Tests for ``pyvalue.poc.agent.ledger`` and the prices: what was spent, and when to stop.

Author: Emre Tezel
"""

import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from pyvalue.poc.agent.conversation import Usage
from pyvalue.poc.agent.ledger import DEFAULT_LIMIT, LEDGER_FILE, Ledger
from pyvalue.poc.agent.model import HAIKU, LONG_PROMPT_PRICES, OPUS, PRICES, SONNET, cost
from pyvalue.poc.errors import PocError

_USAGE = Usage(input=1_000, output=100, cache_read=4_000, cache_write=500)


def _fixed() -> datetime:
    """The time every line of a test's ledger is written at."""
    return datetime(2026, 12, 17, 9, 30, tzinfo=UTC)


def test_a_request_costs_its_tokens_at_the_models_prices() -> None:
    """Per million tokens: read, written, written to the cache and read from it."""
    # 1,000 x 4 + 100 x 20 + 500 x 5 + 4,000 x 0.20, over a million.
    assert cost(OPUS, _USAGE) == Decimal("0.0093")
    assert cost(SONNET, _USAGE) == Decimal("0.00465")
    # The cheapest model's smallest request is still not nothing.
    assert cost(HAIKU, Usage(input=1)) == Decimal("0.0000001")


def test_a_long_prompt_of_haiku_costs_five_times_as_much_for_every_token() -> None:
    """The length of the prompt chooses the list, and the tokens written follow it (ADR 0074)."""
    # 90,000 read from the cache at 0.01 and 1,000 written at 0.50, over a million.
    assert cost(HAIKU, Usage(output=1_000, cache_read=90_000)) == Decimal("0.0014")
    # 110,000 read from the cache at 0.05 and 1,000 written at 2.50.
    assert cost(HAIKU, Usage(output=1_000, cache_read=110_000)) == Decimal("0.008")
    # Read at the full price, from the cache and written to it count alike.
    long = Usage(input=40_000, output=1_000, cache_read=40_000, cache_write=40_000)
    assert long.prompt == 120_000
    # 40,000 x 0.50 + 1,000 x 2.50 + 40,000 x 0.625 + 40,000 x 0.05, over a million.
    assert cost(HAIKU, long) == Decimal("0.0495")


def test_a_prompt_of_exactly_100000_tokens_is_not_a_long_one() -> None:
    """Anthropic's words: up to 100,000 tokens, and over 100,000."""
    at = Usage(cache_read=100_000)
    over = Usage(input=1, cache_read=100_000)

    assert cost(HAIKU, at) == Decimal("0.001")
    assert cost(HAIKU, over) == Decimal("0.0050005")
    # The tokens written are no part of the prompt.
    assert cost(HAIKU, Usage(output=64_000, cache_read=100_000)) == Decimal("0.033")


def test_only_haiku_has_a_second_list_of_prices() -> None:
    """Opus and Sonnet cost the same however long the prompt."""
    assert set(LONG_PROMPT_PRICES) == {HAIKU}
    long = Usage(input=1_000_000)

    assert cost(OPUS, long) == Decimal(4)
    assert cost(SONNET, long) == Decimal(2)


def test_the_three_models_of_the_trial_have_prices_and_no_other() -> None:
    """A model whose cost cannot be counted would not know when to stop."""
    assert set(PRICES) == {OPUS, SONNET, HAIKU}
    with pytest.raises(PocError, match="no price is known for the model gpt"):
        cost("gpt", _USAGE)


def test_a_request_is_one_line_of_the_ledger(tmp_path: Path) -> None:
    """With the run, the case, the model, the turn, the tokens and the cost."""
    ledger = Ledger(tmp_path / "poc" / LEDGER_FILE, now=_fixed)

    spent = ledger.record("trial", "0000001001-cash", OPUS, 1, _USAGE)

    assert spent == Decimal("0.0093")
    assert ledger.path.read_text(encoding="utf-8").splitlines() == [
        "at,run,case,model,turn,input,output,cache_read,cache_write,cost_usd",
        "2026-12-17T09:30:00+00:00,trial,0000001001-cash,claude-opus-5-5,1,1000,100,4000,500,"
        "0.00930000",
    ]


def test_the_ledger_adds_up_over_runs(tmp_path: Path) -> None:
    """A second run reads what the first spent: the limit cannot be spent twice."""
    path = tmp_path / LEDGER_FILE
    first = Ledger(path, now=_fixed)
    first.record("trial", "a", OPUS, 1, _USAGE)
    first.record("trial", "a", OPUS, 2, _USAGE)

    second = Ledger(path, now=_fixed)
    second.record("again", "b", SONNET, 1, _USAGE)

    assert first.spent == Decimal("0.0186")
    assert second.spent == Decimal("0.02325")
    assert len(path.read_text(encoding="utf-8").splitlines()) == 4


def test_no_request_may_be_made_once_the_ledger_is_at_its_limit(tmp_path: Path) -> None:
    """Asked before every request (ADR 0038)."""
    ledger = Ledger(tmp_path / LEDGER_FILE, Decimal("0.0100"), now=_fixed)

    may_ask = [ledger.open]
    for turn in (1, 2):
        ledger.record("trial", "a", OPUS, turn, _USAGE)
        may_ask.append(ledger.open)

    # 0, then 0.0093, then 0.0186 against a limit of 0.0100.
    assert may_ask == [True, True, False]
    assert Decimal(60) == DEFAULT_LIMIT


def test_a_file_that_is_not_a_ledger_is_refused(tmp_path: Path) -> None:
    """Counting from a file of something else would count wrong."""
    path = tmp_path / LEDGER_FILE
    path.write_text("company,amount\nAlpha,1\n", encoding="utf-8")

    with pytest.raises(PocError, match="is not a ledger"):
        Ledger(path)


def test_a_ledger_whose_cost_is_no_number_is_refused(tmp_path: Path) -> None:
    """The message names the file."""
    path = tmp_path / LEDGER_FILE
    Ledger(path, now=_fixed).record("trial", "a", OPUS, 1, _USAGE)
    path.write_text(
        path.read_text(encoding="utf-8").replace("0.00930000", "a lot"), encoding="utf-8"
    )

    with pytest.raises(PocError, match="cannot read the ledger"):
        Ledger(path)


def test_agents_that_write_at_the_same_time_leave_whole_lines_and_one_total(
    tmp_path: Path,
) -> None:
    """Eight agents share one ledger (ADR 0089): no line is torn, and none is left out."""
    ledger = Ledger(tmp_path / LEDGER_FILE, now=_fixed)
    agents, requests = 8, 200

    def work(agent: int) -> Decimal:
        return sum(
            (
                ledger.record("trial", f"case-{agent}", HAIKU, turn, _USAGE)
                for turn in range(1, requests + 1)
            ),
            Decimal(0),
        )

    with ThreadPoolExecutor(max_workers=agents) as pool:
        counted = sum(pool.map(work, range(agents)), Decimal(0))

    with ledger.path.open(encoding="utf-8", newline="") as handle:
        header, *lines = list(csv.reader(handle))
    assert len(lines) == agents * requests
    assert header[0] == "at" and all(len(line) == len(header) for line in lines)
    # Every agent's every request is there once.
    assert sorted((line[2], int(line[4])) for line in lines) == sorted(
        (f"case-{agent}", turn) for agent in range(agents) for turn in range(1, requests + 1)
    )
    assert ledger.spent == counted == agents * requests * cost(HAIKU, _USAGE)
    # A run started afterwards reads the same total from the file.
    assert Ledger(ledger.path).spent == ledger.spent
