"""Tests for the doubts of ``pyvalue.poc2.doubts`` that look at parts of a company (ADR 0140).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import date

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.judgement import Judgement, judge
from pyvalue.poc2.lines import census, in_order, printed_by_parts
from pyvalue.poc2.reading import Answer, wanted_days, years_of

DEBT: str = "us-gaap:DebtCurrent"
BORROWINGS: str = "us-gaap:ShortTermBorrowings"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
CURRENT_TOTAL: str = "us-gaap:LiabilitiesCurrent"
_BY_SEGMENT: str = "us-gaap:StatementBusinessSegmentsAxis"
_SEGMENTS: str = "srt:ConsolidationItemsAxis=us-gaap:OperatingSegmentsMember"
MAKER_2024: str = f"{_BY_SEGMENT}=alph:MakerMember"
BANK_2024: str = f"{_BY_SEGMENT}=alph:BankMember"
MAKER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:MakerMember"
BANK_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:BankMember"
OTHER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=us-gaap:AllOtherSegmentsMember"
OTHER_UNSECURED: str = f"us-gaap:LongtermDebtTypeAxis=us-gaap:UnsecuredDebtMember|{OTHER_2025}"
TERM_LOAN: str = "us-gaap:DebtInstrumentAxis=alph:TermLoanMember"
FAIR_VALUE: str = (
    "us-gaap:FairValueByFairValueHierarchyLevelAxis=us-gaap:FairValueInputsLevel2Member"
)

type MakeCompany = Callable[..., CompanyFilings]


def _parts(*parts: str, since: date | None = None, until: date | None = None) -> AgentRow:
    """A line of an answer: the debt by some parts of the company, added up."""
    return AgentRow(
        SHORT_TERM_DEBT.figure,
        RowKind.READ_ANY,
        tuple(Term(DEBT, 1, part) for part in parts),
        since,
        until,
    )


def _sum(*tags: str, since: date | None = None, until: date | None = None) -> AgentRow:
    return AgentRow(
        SHORT_TERM_DEBT.figure, RowKind.READ_ANY, tuple(Term(tag, 1) for tag in tags), since, until
    )


def _judge(
    filings: CompanyFilings, answer: Answer, reasons: Mapping[str, str] | None = None
) -> Judgement:
    """Judge an answer as a conversation does: with the parts of lines printed by parts only."""
    days = wanted_days(filings, years_of(filings))
    listed = in_order((*census(filings), *printed_by_parts(filings)))
    return judge(filings, listed, days, answer, reasons or {}, Pages())


def _keys(judgement: Judgement) -> list[str]:
    return [doubt.key for doubt in judgement.doubts]


def test_every_part_in_every_spelling_in_one_line_is_kept(poc2_by_parts: CompanyFilings) -> None:
    """Nothing refuses it and nothing is doubted: what Ford's answer should look like."""
    judgement = _judge(
        poc2_by_parts,
        Answer(
            SHORT_TERM_DEBT, (_parts(MAKER_2024, BANK_2024, MAKER_2025, BANK_2025, OTHER_2025),)
        ),
    )

    assert judgement.kept
    assert judgement.doubts == ()
    assert [each.value for each in judgement.days][-1] == 1_065_000_000


def test_a_part_the_report_states_beside_one_the_answer_reads_is_asked_about(
    poc2_by_parts: CompanyFilings,
) -> None:
    """The bank is spelled otherwise from 2025 on, and the answer names its old spelling only."""
    answer = Answer(SHORT_TERM_DEBT, (_parts(MAKER_2024, BANK_2024, MAKER_2025, OTHER_2025),))

    judgement = _judge(poc2_by_parts, answer)
    answered = _judge(
        poc2_by_parts, answer, {f"part:{DEBT}[{BANK_2025}]": "the bank was sold in January"}
    )

    assert not judgement.kept
    assert _keys(judgement) == [f"part:{DEBT}[{BANK_2025}]"]
    words = judgement.doubts[0].words
    assert words.startswith(
        "On 2025-03-31, 2025-06-30, 2025-09-30, 2025-12-31 the report the day is read from "
        f"states {DEBT}[{BANK_2025}], 950 million on 2025-03-31, and the answer does not read it."
    )
    assert "a part of the same kind as one the answer reads there" in words
    assert answered.kept


def test_a_day_that_reads_a_part_and_a_part_of_that_part_refuses_the_answer(
    poc_report: Callable[..., Report], poc2_by_parts: CompanyFilings
) -> None:
    """The third part is stated again by its kind of debt, and both would count."""
    newest = poc_report(
        "10-K",
        date(2026, 2, 2),
        {
            (date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 400},
            (None, date(2025, 12, 31)): {PAYABLES: 60, CURRENT_TOTAL: 1125},
        },
        parts={
            (None, date(2025, 12, 31)): {
                DEBT: {MAKER_2025: 110, BANK_2025: 950, OTHER_2025: 5, OTHER_UNSECURED: 5}
            }
        },
        sums={CURRENT_TOTAL: (DEBT, PAYABLES)},
    )
    filings = replace(poc2_by_parts, reports=(*poc2_by_parts.reports[:-1], newest))
    spellings = (MAKER_2024, BANK_2024, MAKER_2025, BANK_2025, OTHER_2025)

    twice = _judge(filings, Answer(SHORT_TERM_DEBT, (_parts(*spellings, OTHER_UNSECURED),)))
    once = _judge(filings, Answer(SHORT_TERM_DEBT, (_parts(*spellings),)))

    assert not twice.kept
    assert any(
        f"On 2025-12-31 the answer reads {DEBT}[{OTHER_2025}] and {DEBT}[{OTHER_UNSECURED}], "
        "which is a part of it: the amount counts twice." in reason
        for reason in twice.refusals
    )
    assert once.refusals == ()
    # The two spellings of the maker differ by one axis, and no report states
    # both: naming both is no part counted beside a part of itself.
    assert [each.value for each in once.days][-1] == 1_065_000_000


def test_a_part_that_states_far_more_than_the_line_as_a_whole_is_asked_about(
    poc2_company: MakeCompany,
) -> None:
    """Amazon's term loan under the tag of its short-term borrowings; a fair value is no part."""
    sheets = {
        2025: {
            BORROWINGS: (11, 11, 11, 11),
            PAYABLES: (50, 50, 50, 50),
            CURRENT_TOTAL: (141, 141, 141, 141),
        }
    }
    sums = {CURRENT_TOTAL: (BORROWINGS, PAYABLES)}
    loan = poc2_company(
        sheets, parts={2025: {BORROWINGS: {TERM_LOAN: (None, 80, 80, None)}}}, sums=sums
    )
    inside = poc2_company(
        sheets, parts={2025: {BORROWINGS: {TERM_LOAN: (20, 20, 20, 20)}}}, sums=sums
    )
    valued = poc2_company(
        sheets, parts={2025: {BORROWINGS: {FAIR_VALUE: (80, 80, 80, 80)}}}, sums=sums
    )
    answer = Answer(SHORT_TERM_DEBT, (_sum(BORROWINGS),))
    both = Answer(
        SHORT_TERM_DEBT,
        (
            AgentRow(
                SHORT_TERM_DEBT.figure,
                RowKind.READ_ANY,
                (Term(BORROWINGS, 1), Term(BORROWINGS, 1, TERM_LOAN)),
            ),
        ),
    )

    asked = _judge(loan, answer)

    assert _keys(asked) == [f"part:{BORROWINGS}[{TERM_LOAN}]"]
    assert "80 million on 2025-06-30" in asked.doubts[0].words
    assert f"That is more than {BORROWINGS} states for the company as a whole" in (
        asked.doubts[0].words
    )
    assert [each.value for each in _judge(loan, both).days] == [
        amount * 1_000_000 for amount in (11, 91, 91, 11)
    ]
    assert _judge(loan, both).kept
    # Under twice the line it may be inside it; a fair value is not the debt.
    assert _judge(inside, answer).kept
    assert _judge(valued, answer).kept


def test_a_line_named_for_other_days_that_states_more_than_is_read_is_asked_about(
    poc2_alpha: CompanyFilings,
) -> None:
    """Commercial paper of 30 is named for the first half of 2024 and left out of the second."""
    answer = Answer(
        SHORT_TERM_DEBT,
        (
            _sum(COMMERCIAL_PAPER, CURRENT_PART, until=date(2024, 6, 30)),
            _sum(CURRENT_PART, since=date(2024, 7, 1)),
        ),
    )
    turned = Answer(
        SHORT_TERM_DEBT,
        (
            _sum(COMMERCIAL_PAPER, CURRENT_PART, until=date(2024, 6, 30)),
            _sum(COMMERCIAL_PAPER, since=date(2024, 7, 1), until=date(2024, 12, 31)),
            _sum(CURRENT_PART, since=date(2025, 1, 1)),
        ),
    )

    judgement = _judge(poc2_alpha, answer)

    left = next(doubt for doubt in judgement.doubts if doubt.key == f"left:{COMMERCIAL_PAPER}")
    assert left.words.startswith(
        f"The answer names {COMMERCIAL_PAPER} for other days. A report states it on 2024-09-30, "
        "2024-12-31 too, 30 million on 2024-09-30, which is more than the 20 million the answer "
        "reads there."
    )
    # A line that states less than what is read may be the same money under
    # another tag, and is not asked about: 20 of the current part beside 30.
    assert not any(key.startswith("left:") for key in _keys(_judge(poc2_alpha, turned)))


def test_a_borrowing_printed_by_parts_only_of_which_no_part_is_named_is_asked_about(
    poc2_by_parts: CompanyFilings,
) -> None:
    """An answer of 'none' for a company like Ford would be kept without a word."""
    none = Answer(SHORT_TERM_DEBT, (AgentRow(SHORT_TERM_DEBT.figure, RowKind.NOT_PRINTED),))

    judgement = _judge(poc2_by_parts, none)
    named = _judge(
        poc2_by_parts,
        Answer(SHORT_TERM_DEBT, (_parts(MAKER_2024, BANK_2024, MAKER_2025, BANK_2025),)),
    )

    assert _keys(judgement) == [f"unnamed:{DEBT}"]
    assert judgement.doubts[0].words.startswith(
        f"The balance sheet prints Debt payable within one year ({DEBT}) by parts of the "
        "company only, 5 of them in the list of lines, the largest newest amount 950 million."
    )
    assert f"unnamed:{DEBT}" not in _keys(named)


def test_a_stretch_far_below_the_days_beside_it_is_asked_about(poc2_company: MakeCompany) -> None:
    """Under a tenth of both sides; a stretch of nothing but zero is a hole, and the edges none."""
    low = poc2_company(
        {
            2024: {CURRENT_PART: (500, 500, 500, 500), PAYABLES: (1, 1, 1, 1)},
            2025: {CURRENT_PART: (20, 0, 450, 30), PAYABLES: (1, 1, 1, 1)},
        }
    )
    swing = poc2_company(
        {2025: {CURRENT_PART: (500, 60, 500, 500), PAYABLES: (1, 1, 1, 1)}},
    )
    answer = Answer(SHORT_TERM_DEBT, (_sum(CURRENT_PART),))

    judgement = _judge(low, answer)

    assert [key for key in _keys(judgement) if key.startswith("low:")] == ["low:2025-03-31"]
    words = next(doubt.words for doubt in judgement.doubts if doubt.key == "low:2025-03-31")
    assert words.startswith(
        "Short-term debt is 500 million on 2024-12-31, 20 million on 2025-03-31 and under a "
        "tenth of the days beside them from 2025-03-31 to 2025-06-30, and 450 million on "
        "2025-09-30."
    )
    assert f"On 2025-03-31 it is read from {CURRENT_PART}; on 2024-12-31 from {CURRENT_PART}." in (
        words
    )
    assert "quote the whole figure from the report's page in 'page_amounts'" in words
    # The last day stands under a tenth of the day before it, and has no day after.
    assert "low:2025-12-31" not in _keys(judgement)
    # A fall to an eighth is a swing, and not asked about.
    assert not any(key.startswith("low:") for key in _keys(_judge(swing, answer)))
