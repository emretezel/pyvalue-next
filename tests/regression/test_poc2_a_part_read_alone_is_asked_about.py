"""Regression: an answer that read the smallest part of a line alone was kept without a word.

In the run `third` of 2026-12-26 Ford's short-term debt read 130, 0 and 180
million on eight quarter ends of 2019 and 2020, between 53,493 and 49,471:
the "Other" part of its debt payable within one year alone, with the car
business's 2,300 and Ford Credit's 51,000 left out. Code raised one doubt,
about the two days of zero, and kept the answer. No check looked at a part
of the company (ADR 0140).

Author: Emre Tezel
"""

from datetime import date

import pytest

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.judgement import judge
from pyvalue.poc2.lines import census, in_order, printed_by_parts
from pyvalue.poc2.reading import Answer, wanted_days, years_of

DEBT: str = "us-gaap:DebtCurrent"
_BY_SEGMENT: str = "us-gaap:StatementBusinessSegmentsAxis"
_SEGMENTS: str = "srt:ConsolidationItemsAxis=us-gaap:OperatingSegmentsMember"
MAKER_2024: str = f"{_BY_SEGMENT}=alph:MakerMember"
BANK_2024: str = f"{_BY_SEGMENT}=alph:BankMember"
MAKER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:MakerMember"
BANK_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:BankMember"
OTHER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=us-gaap:AllOtherSegmentsMember"


def _parts(*parts: str, since: date | None = None, until: date | None = None) -> AgentRow:
    return AgentRow(
        SHORT_TERM_DEBT.figure,
        RowKind.READ_ANY,
        tuple(Term(DEBT, 1, part) for part in parts),
        since,
        until,
    )


@pytest.mark.regression
def test_the_small_part_read_alone_where_the_large_parts_are_stated_is_not_kept(
    poc2_by_parts: CompanyFilings,
) -> None:
    """The third part alone from the third quarter of 2025: 5 million where the page has 1,065."""
    days = wanted_days(poc2_by_parts, years_of(poc2_by_parts))
    listed = in_order((*census(poc2_by_parts), *printed_by_parts(poc2_by_parts)))
    answer = Answer(
        SHORT_TERM_DEBT,
        (
            _parts(MAKER_2024, BANK_2024, until=date(2024, 12, 31)),
            _parts(MAKER_2025, BANK_2025, since=date(2025, 1, 1), until=date(2025, 6, 30)),
            _parts(OTHER_2025, since=date(2025, 7, 1)),
        ),
    )

    judgement = judge(poc2_by_parts, listed, days, answer, {}, Pages())

    assert [each.value for each in judgement.days][-2:] == [5_000_000, 5_000_000]
    assert not judgement.kept
    keys = [doubt.key for doubt in judgement.doubts]
    # The line the answer itself names for the half year before states 950
    # on those days, and the report states the line for two more parts.
    assert f"left:{DEBT}[{BANK_2025}]" in keys
    assert f"left:{DEBT}[{MAKER_2025}]" in keys
    assert f"part:{DEBT}[{BANK_2025}]" in keys
    left = next(doubt for doubt in judgement.doubts if doubt.key == f"left:{DEBT}[{BANK_2025}]")
    assert "950 million on 2025-09-30, which is more than the 5 million the answer reads there" in (
        left.words
    )
