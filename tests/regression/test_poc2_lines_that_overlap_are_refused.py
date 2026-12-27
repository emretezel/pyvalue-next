"""Regression: of two lines that held for a day, the later was read alone, and the answer kept.

In the run `third` of 2026-12-26 the agent named Ford's two large parts of
debt payable within one year for 2017-12-31 to 2020-12-31, and a small third
part in a line of its own for 2019-03-31 to 2020-12-31. It meant the third
to be added. Code read the later of two lines that hold for a day, so eight
quarter ends read 130, 0 or 180 million in place of about 54,000, and code
said "Code would keep this answer" (ADR 0140).

Author: Emre Tezel
"""

import pytest

from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.form import parse_answer

DEBT: str = "us-gaap:DebtCurrent"

# The parts the made-up maker's short-term debt is printed by, as its reports
# of 2024 spell them and as those of 2025 do (``conftest.poc2_by_parts``).
_BY_SEGMENT: str = "us-gaap:StatementBusinessSegmentsAxis"
_SEGMENTS: str = "srt:ConsolidationItemsAxis=us-gaap:OperatingSegmentsMember"
MAKER_2024: str = f"{_BY_SEGMENT}=alph:MakerMember"
BANK_2024: str = f"{_BY_SEGMENT}=alph:BankMember"
MAKER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:MakerMember"
BANK_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:BankMember"
OTHER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=us-gaap:AllOtherSegmentsMember"


def _line(since: str, until: str, *parts: str) -> dict[str, object]:
    """A line of the form: short-term debt by some parts, added up, for some days."""
    return {
        "read": "sum",
        "tags": [{"tag": DEBT, "sign": "+", "part": part} for part in parts],
        "since": since,
        "until": until,
    }


def _answer(*lines: dict[str, object]) -> dict[str, object]:
    return {"lines": list(lines), "page_amounts": [], "not_stated": [], "reasons": []}


@pytest.mark.regression
def test_a_line_meant_to_be_added_to_another_is_refused_and_told_why() -> None:
    """The two lines and the days they share are named, and what to do about it."""
    both = _line("2025-01-01", "2025-12-31", MAKER_2025, BANK_2025)
    other = _line("2025-09-30", "2025-12-31", OTHER_2025)

    with pytest.raises(ToolError) as refused:
        parse_answer(SHORT_TERM_DEBT, _answer(both, other))

    words = str(refused.value)
    assert "Lines 1 and 2 both hold for 2025-09-30 to 2025-12-31" in words
    assert "put every tag that makes short-term debt on those days into one line" in words
    assert "neither adds to another nor replaces it" in words


@pytest.mark.regression
def test_the_same_parts_in_one_line_are_an_answer() -> None:
    """What the agent meant, written as the form asks."""
    whole = _line("2025-01-01", "2025-12-31", MAKER_2025, BANK_2025, OTHER_2025)

    answer, _ = parse_answer(SHORT_TERM_DEBT, _answer(whole))

    assert len(answer.rows) == 1
    assert len(answer.rows[0].terms) == 3
