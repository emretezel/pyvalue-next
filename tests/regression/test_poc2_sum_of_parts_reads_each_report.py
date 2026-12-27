"""Regression: a sum that named a part read nothing unless a report stated every tag of it.

Ford prints its debt payable within one year for its car business and for
Ford Credit, never for the company as a whole, and has spelled the two parts
five ways since 2015. In the runs `third` and `fourth` of 2026-12-26 the
agent first gave the natural answer: one line, read as a sum, that names
every spelling. The form said a sum is "whichever of the tags a report
states, added up". Code read a row that names a part only from a report
that states every one of its tags, which no report does, so the line read
none of the 44 wanted days. Both agents then cut the answer into seven to
nine stretches of days, and one of them got a stretch wrong (ADR 0140).

Author: Emre Tezel
"""

import pytest

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.judgement import judge
from pyvalue.poc2.lines import census
from pyvalue.poc2.reading import Answer, DayState, read_days, wanted_days, years_of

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
MILLION: int = 1_000_000


def _one_line(*parts: str) -> Answer:
    """An answer of one line: short-term debt by some parts, added up, for every day."""
    return Answer(
        SHORT_TERM_DEBT,
        (
            AgentRow(
                SHORT_TERM_DEBT.figure,
                RowKind.READ_ANY,
                tuple(Term(DEBT, 1, part) for part in parts),
            ),
        ),
    )


@pytest.mark.regression
def test_one_line_that_names_every_spelling_of_the_parts_reads_every_day(
    poc2_by_parts: CompanyFilings,
) -> None:
    """Each report states its own spelling, and the line adds what the report states."""
    days = wanted_days(poc2_by_parts, years_of(poc2_by_parts))
    answer = _one_line(MAKER_2024, BANK_2024, MAKER_2025, BANK_2025, OTHER_2025)

    read = read_days(poc2_by_parts, days, answer)

    assert all(each.state is DayState.READ for each in read)
    assert [each.value for each in read] == [
        amount * MILLION for amount in (1000, 1000, 1000, 1000, 1060, 1060, 1065, 1065)
    ]
    # The third part is printed from the third quarter of 2025 on, and is
    # read from then on: no line of its own, and no stretch of days.
    assert [len(each.parts) for each in read] == [2, 2, 2, 2, 2, 2, 3, 3]


@pytest.mark.regression
def test_a_part_no_report_states_is_the_only_one_told_so(poc2_by_parts: CompanyFilings) -> None:
    """Code said of every part that no report states it, the stated ones too."""
    days = wanted_days(poc2_by_parts, years_of(poc2_by_parts))
    mistyped = "us-gaap:StatementBusinessSegmentsAxis=alph:LenderMember"
    answer = _one_line(MAKER_2024, BANK_2024, MAKER_2025, BANK_2025, mistyped)

    judgement = judge(poc2_by_parts, census(poc2_by_parts), days, answer, {}, Pages())

    told = [reason for reason in judgement.refusals if "no report states it" in reason]
    assert len(told) == 1
    assert mistyped in told[0]
