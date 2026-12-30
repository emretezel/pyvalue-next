"""Tests for what code doubts about an answer it has read, as ``judgement.judge`` raises it.

The doubts any figure has (``pyvalue.poc2.doubts``) and those of the place a
figure's lines stand in (``pyvalue.poc2.place_doubts``), on short-term debt.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.filings import CompanyFilings, Report, pages_only_report
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.poc.pages import Pages
from pyvalue.poc2.doubts import below_zero, stated_below_zero
from pyvalue.poc2.equity import EQUITY
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.judgement import Judgement, judge
from pyvalue.poc2.lines import census
from pyvalue.poc2.reading import (
    Answer,
    DayRead,
    DayState,
    NotStated,
    Part,
    Where,
    wanted_days,
    years_of,
)

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
CURRENT_TOTAL: str = "us-gaap:LiabilitiesCurrent"
LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"
DEBT_DUE: str = "alph:DebtDueWithinOneYear"
LIABILITIES: str = "us-gaap:Liabilities"
BORROWINGS: str = "us-gaap:ShortTermBorrowings"
FAIR_VALUE: str = "us-gaap:ShortTermDebtFairValue"
OLD_TAG: str = "alph:NotesPayableOld"
SUMS: Mapping[str, Sequence[str]] = {CURRENT_TOTAL: (COMMERCIAL_PAPER, CURRENT_PART, PAYABLES)}

type MakeCompany = Callable[..., CompanyFilings]


def _sum(*tags: str, since: date | None = None, until: date | None = None) -> AgentRow:
    return AgentRow(
        SHORT_TERM_DEBT.figure, RowKind.READ_ANY, tuple(Term(tag, 1) for tag in tags), since, until
    )


def _judge(
    filings: CompanyFilings, answer: Answer, reasons: Mapping[str, str] | None = None
) -> Judgement:
    """Judge an answer for a company made in memory, which has no pages."""
    days = wanted_days(filings, years_of(filings))
    return judge(filings, census(filings), days, answer, reasons or {}, Pages())


def _keys(judgement: Judgement) -> list[str]:
    return [doubt.key for doubt in judgement.doubts]


def test_an_answer_that_names_every_borrowing_under_current_liabilities_is_kept(
    poc2_alpha: CompanyFilings,
) -> None:
    """Nothing refuses it and nothing is doubted."""
    judgement = _judge(poc2_alpha, Answer(SHORT_TERM_DEBT, (_sum(COMMERCIAL_PAPER, CURRENT_PART),)))

    assert judgement.kept
    assert judgement.refusals == ()
    assert judgement.doubts == ()
    assert [each.value for each in judgement.days] == [50_000_000] * 4 + [25_000_000] * 4


def test_a_wanted_day_without_an_amount_and_without_a_word_refuses_the_answer(
    poc2_alpha: CompanyFilings,
) -> None:
    """The agent is told the days and the reports that show them."""
    judgement = _judge(poc2_alpha, Answer(SHORT_TERM_DEBT))

    assert not judgement.kept
    assert len(judgement.refusals) == 1
    assert "8 wanted days have no amount: 2024-03-31" in judgement.refusals[0]
    assert "Reports whose balance sheet shows such a day:" in judgement.refusals[0]
    assert poc2_alpha.reports[-1].printed.report.filing in judgement.refusals[0]


def test_a_day_said_to_be_not_stated_that_a_named_line_gives_refuses_the_answer(
    poc2_alpha: CompanyFilings,
) -> None:
    """The two contradict each other."""
    answer = Answer(
        SHORT_TERM_DEBT,
        (_sum(COMMERCIAL_PAPER, CURRENT_PART),),
        not_stated=(NotStated(date(2025, 3, 31), "not in the quarterly report"),),
    )

    judgement = _judge(poc2_alpha, answer)

    assert not judgement.kept
    assert any("'not_stated' names 2025-03-31" in reason for reason in judgement.refusals)


def test_a_line_no_report_states_refuses_the_answer(poc2_alpha: CompanyFilings) -> None:
    """A tag the model made up, or wrote wrongly."""
    judgement = _judge(
        poc2_alpha, Answer(SHORT_TERM_DEBT, (_sum(CURRENT_PART, "us-gaap:DebtCurent"),))
    )

    assert any(
        "No report states a balance for us-gaap:DebtCurent" in reason
        for reason in judgement.refusals
    )


def test_a_sum_named_beside_a_line_added_into_it_refuses_the_answer(
    poc2_company: MakeCompany,
) -> None:
    """Debt due within a year holds the commercial paper: the amount would count twice."""
    filings = poc2_company(
        {
            2025: {
                COMMERCIAL_PAPER: (30, 30, 30, 30),
                CURRENT_PART: (20, 20, 20, 20),
                DEBT_DUE: (50, 50, 50, 50),
                PAYABLES: (50, 50, 50, 50),
                CURRENT_TOTAL: (100, 100, 100, 100),
            }
        },
        sums={CURRENT_TOTAL: (DEBT_DUE, PAYABLES), DEBT_DUE: (COMMERCIAL_PAPER, CURRENT_PART)},
    )

    twice = _judge(filings, Answer(SHORT_TERM_DEBT, (_sum(DEBT_DUE, COMMERCIAL_PAPER),)))
    once = _judge(filings, Answer(SHORT_TERM_DEBT, (_sum(DEBT_DUE),)))

    assert any("the amount would count twice" in reason for reason in twice.refusals)
    # The sum alone is the figure, and its parts are not asked about.
    assert once.kept
    assert [each.value for each in once.days] == [50_000_000] * 4


def test_a_line_written_twice_in_one_row_refuses_the_answer(poc2_alpha: CompanyFilings) -> None:
    """It would be added twice."""
    judgement = _judge(poc2_alpha, Answer(SHORT_TERM_DEBT, (_sum(CURRENT_PART, CURRENT_PART),)))

    assert any("more than once" in reason for reason in judgement.refusals)


def test_more_debt_than_current_liabilities_refuses_the_answer(
    poc2_alpha: CompanyFilings,
) -> None:
    """Long-term debt named as short-term debt is larger than every current liability together."""
    judgement = _judge(poc2_alpha, Answer(SHORT_TERM_DEBT, (_sum(LONG_TERM),)))

    assert any("more than the current liabilities" in reason for reason in judgement.refusals)


def test_a_borrowing_under_current_liabilities_that_is_not_named_is_asked_about(
    poc2_alpha: CompanyFilings,
) -> None:
    """The agent mends it or says why; with a reason the answer is kept."""
    answer = Answer(SHORT_TERM_DEBT, (_sum(CURRENT_PART),))

    asked = _judge(poc2_alpha, answer)
    answered = _judge(
        poc2_alpha, answer, {f"unnamed:{COMMERCIAL_PAPER}": "it is counted in the current part"}
    )

    assert _keys(asked) == [f"unnamed:{COMMERCIAL_PAPER}"]
    assert not asked.kept
    assert asked.refusals == ()
    assert asked.unanswered == asked.doubts
    assert answered.kept
    assert answered.unanswered == ()


def test_long_term_debt_on_a_sheet_without_a_current_part_is_not_asked_about(
    poc2_company: MakeCompany,
) -> None:
    """Deere prints all its liabilities in one list: its long-term borrowings are among them."""
    filings = poc2_company(
        {
            2025: {
                BORROWINGS: (9, 9, 9, 9),
                LONG_TERM: (40, 40, 40, 40),
                LIABILITIES: (49, 49, 49, 49),
            }
        },
        sums={LIABILITIES: (BORROWINGS, LONG_TERM)},
    )

    assert _judge(filings, Answer(SHORT_TERM_DEBT, (_sum(BORROWINGS),))).kept


def test_a_note_that_states_a_borrowing_due_within_a_year_is_asked_about(
    poc2_company: MakeCompany,
) -> None:
    """Amazon's balance sheet prints no debt under current liabilities; a note states it."""
    filings = poc2_company(
        {2025: {PAYABLES: (60, 60, 60, 60), CURRENT_TOTAL: (60, 60, 60, 60)}},
        notes={
            2025: {
                CURRENT_PART: (7, 7, 7, 9),
                BORROWINGS: (1, 1, 1, 1),
                # Something about the debt, and not the debt.
                FAIR_VALUE: (8, 8, 8, 8),
                LONG_TERM: (90, 90, 90, 90),
            }
        },
        sums={CURRENT_TOTAL: (PAYABLES,)},
    )

    judgement = _judge(filings, Answer(SHORT_TERM_DEBT, (_sum(CURRENT_PART),)))

    # The other borrowing of the note is asked about, and the line named
    # from a note is asked about too: which line of the sheet holds it?
    assert _keys(judgement) == [f"note:{BORROWINGS}", f"outside:{CURRENT_PART}"]
    assert "stands in a note, not under the current liabilities" in judgement.doubts[1].words


def test_a_named_line_whose_name_speaks_of_something_else_is_asked_about(
    poc2_company: MakeCompany,
) -> None:
    """Whether the whole line is debt is for the agent to say."""
    filings = poc2_company(
        {2025: {BORROWINGS: (9, 9, 9, 9), CURRENT_TOTAL: (9, 9, 9, 9)}},
        labels={BORROWINGS: "Short-term borrowings and other"},
        sums={CURRENT_TOTAL: (BORROWINGS,)},
    )

    assert _keys(_judge(filings, Answer(SHORT_TERM_DEBT, (_sum(BORROWINGS),)))) == [
        f"mixed:{BORROWINGS}"
    ]


def test_days_without_debt_between_days_with_debt_are_asked_about(
    poc2_company: MakeCompany,
) -> None:
    """A tag the company stopped using for a while shows as a hole in the series."""
    filings = poc2_company(
        {
            2025: {
                BORROWINGS: (9, None, None, 9),
                OLD_TAG: (None, 9, 9, None),
                CURRENT_TOTAL: (9, 9, 9, 9),
            }
        },
        sums={CURRENT_TOTAL: (BORROWINGS, OLD_TAG)},
    )
    not_stated = (
        NotStated(date(2025, 6, 30), "looked"),
        NotStated(date(2025, 9, 30), "looked"),
    )

    holed = _judge(filings, Answer(SHORT_TERM_DEBT, (_sum(BORROWINGS),), not_stated=not_stated))
    whole = _judge(filings, Answer(SHORT_TERM_DEBT, (_sum(BORROWINGS, OLD_TAG),)))

    assert "hole:2025-06-30" in _keys(holed)
    assert "nothing from 2025-06-30 to 2025-09-30" in holed.doubts[-1].words
    # Both names of the line: no hole, and nothing left unnamed.
    assert whole.kept
    assert [each.value for each in whole.days] == [9_000_000] * 4


def test_a_year_end_only_a_report_in_pages_states_is_quoted_from_its_page(
    poc_report: Callable[..., Report],
    poc_filings: Callable[[Sequence[Report]], CompanyFilings],
    save_pages_only: Callable[[Path, str], Path],
    tmp_path: Path,
) -> None:
    """Airbnb's first yearly report carries no tags: the balance of its year-end is on its page."""
    first = pages_only_report(save_pages_only(tmp_path, "10-K"), "Alpha")
    assert first is not None
    tagged = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            (date(2024, 1, 1), date(2024, 12, 31)): {"us-gaap:Revenues": 4},
            (date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 5},
            (None, date(2025, 12, 31)): {CURRENT_PART: 25, CURRENT_TOTAL: 25},
        },
        sums={CURRENT_TOTAL: (CURRENT_PART,)},
    )
    filings = poc_filings([first, tagged])
    days = wanted_days(filings, years_of(filings))
    lines = census(filings)
    rows = (_sum(CURRENT_PART),)
    # Line 7 of the page prints 190, in millions.
    quote = PageAmount(
        SHORT_TERM_DEBT.figure,
        "0001001001-25-000001",
        None,
        date(2024, 12, 31),
        (PrintedNumber("annual-report-2015.htm", 7, "190", 1),),
        Scale.MILLIONS,
    )

    without = judge(filings, lines, days, Answer(SHORT_TERM_DEBT, rows), {}, Pages())
    quoted = judge(filings, lines, days, Answer(SHORT_TERM_DEBT, rows, (quote,)), {}, Pages())
    misquoted = judge(
        filings,
        lines,
        days,
        Answer(
            SHORT_TERM_DEBT,
            rows,
            (replace(quote, numbers=(PrintedNumber("annual-report-2015.htm", 7, "191", 1),)),),
        ),
        {},
        Pages(),
    )

    assert days == (date(2024, 12, 31), date(2025, 12, 31))
    # The agent is told which report is in pages only.
    assert (
        "Reports in pages only: 0001001001-25-000001 (10-K, filed 2025-02-01)."
        in (without.refusals[0])
    )
    assert quoted.kept
    first_day = quoted.days[0]
    assert (first_day.state, first_day.value) == (DayState.READ, 190_000_000)
    assert [(part.written, part.where) for part in first_day.parts] == [
        ("page:annual-report-2015.htm#7", Where.PAGE)
    ]
    # Code looks the number up where the answer says it is.
    assert not misquoted.kept
    assert any("191" in reason for reason in misquoted.refusals)


def test_a_line_stated_only_for_a_part_of_the_company_is_named_with_its_part(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """Commercial paper stated only by the kind of debt: the row names the part."""
    part = "us-gaap:ShortTermDebtTypeAxis=us-gaap:CommercialPaperMember"
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            (date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 5},
            (None, date(2025, 12, 31)): {PAYABLES: 60},
        },
        parts={(None, date(2025, 12, 31)): {BORROWINGS: {part: 12}}},
    )
    filings = poc_filings([report])

    def row(breakdown: str) -> AgentRow:
        return AgentRow(SHORT_TERM_DEBT.figure, RowKind.READ_ANY, (Term(BORROWINGS, 1, breakdown),))

    named = _judge(filings, Answer(SHORT_TERM_DEBT, (row(part),)))
    unknown = _judge(
        filings,
        Answer(SHORT_TERM_DEBT, (row("us-gaap:ShortTermDebtTypeAxis=us-gaap:LineOfCreditMember"),)),
    )

    assert named.kept
    assert [each.value for each in named.days] == [12_000_000]
    assert any(
        f"No report states a balance for {BORROWINGS}[us-gaap:ShortTermDebtTypeAxis=us-gaap:"
        "LineOfCreditMember]" in reason
        for reason in unknown.refusals
    )


def _with_paper(make: MakeCompany, paper: Sequence[int]) -> CompanyFilings:
    """Alpha in 2025: commercial paper as given, beside a current part of long-term debt of 20."""
    return make(
        {
            2025: {
                COMMERCIAL_PAPER: paper,
                CURRENT_PART: (20, 20, 20, 20),
                PAYABLES: (50, 50, 50, 50),
                CURRENT_TOTAL: (100, 100, 100, 100),
            }
        },
        sums=SUMS,
    )


def _signed(paper: int, part: int) -> Answer:
    """An answer that reads the two borrowings, each added (1) or taken away (-1)."""
    terms = (Term(COMMERCIAL_PAPER, paper), Term(CURRENT_PART, part))
    return Answer(SHORT_TERM_DEBT, (AgentRow(SHORT_TERM_DEBT.figure, RowKind.READ_ANY, terms),))


def test_a_debt_below_zero_refuses_the_answer_whatever_the_reason(
    poc2_company: MakeCompany,
) -> None:
    """A debt is an amount owed: it is never kept below zero (ADR 0152)."""
    filings = _with_paper(poc2_company, (-30, -30, -30, -30))

    judgement = _judge(filings, _signed(1, 1), {"below_zero": "the report states it so"})

    assert [each.value for each in judgement.days] == [-10_000_000] * 4
    assert not judgement.kept
    (refusal,) = [each for each in judgement.refusals if "cannot be below zero" in each]
    assert refusal.startswith(
        "Short-term debt cannot be below zero, and the answer gives it below zero on 4 wanted "
        "days: 2025-03-31, 2025-06-30, 2025-09-30, 2025-12-31. On 2025-03-31 it is -10 million, "
        f"read from {COMMERCIAL_PAPER} + {CURRENT_PART}."
    )
    # A refusal is no doubt the agent can answer.
    assert "below_zero" not in _keys(judgement)


def test_a_line_stated_below_zero_and_added_is_asked_about(poc2_company: MakeCompany) -> None:
    """The figure stays above zero and would hide it: 20 and 5 below zero read as 15."""
    filings = _with_paper(poc2_company, (-5, -5, 30, 30))
    key = f"below:{COMMERCIAL_PAPER}"

    asked = _judge(filings, _signed(1, 1))
    answered = _judge(filings, _signed(1, 1), {key: "the page prints it as a deduction"})

    assert [each.value for each in asked.days] == [15_000_000] * 2 + [50_000_000] * 2
    assert _keys(asked) == [key]
    assert asked.refusals == () and not asked.kept
    (doubt,) = asked.doubts
    assert doubt.words.startswith(
        f"A report states {COMMERCIAL_PAPER} below zero on 2 wanted days: 2025-03-31, "
        "2025-06-30. On 2025-03-31 it states -5 million and the answer adds it, which makes "
        "short-term debt smaller: short-term debt is 15 million there."
    )
    assert "say why under this key" in doubt.words
    assert answered.kept


def test_a_line_stated_below_zero_and_taken_away_is_asked_about_too(
    poc2_company: MakeCompany,
) -> None:
    """Turning the sign mends a wrong sign and counts a deduction as debt: the page tells."""
    filings = _with_paper(poc2_company, (-5, -5, -5, -5))

    judgement = _judge(filings, _signed(-1, 1))

    assert [each.value for each in judgement.days] == [25_000_000] * 4
    assert _keys(judgement) == [f"below:{COMMERCIAL_PAPER}"]
    assert (
        "the answer takes it away, which makes short-term debt larger: short-term debt is 25 "
        "million there." in judgement.doubts[0].words
    )


def test_a_part_of_the_company_stated_below_zero_is_a_line_of_its_own(
    poc_report: Callable[..., Report], poc_filings: Callable[[Sequence[Report]], CompanyFilings]
) -> None:
    """Borrowings stated by the kind of debt only: the part below zero is asked about."""
    paper = "us-gaap:ShortTermDebtTypeAxis=us-gaap:CommercialPaperMember"
    credit = "us-gaap:ShortTermDebtTypeAxis=us-gaap:LineOfCreditMember"
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            (date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 5},
            (None, date(2025, 12, 31)): {PAYABLES: 60},
        },
        parts={(None, date(2025, 12, 31)): {BORROWINGS: {paper: -12, credit: 40}}},
    )
    terms = (Term(BORROWINGS, 1, paper), Term(BORROWINGS, 1, credit))
    answer = Answer(SHORT_TERM_DEBT, (AgentRow(SHORT_TERM_DEBT.figure, RowKind.READ_ANY, terms),))

    judgement = _judge(poc_filings([report]), answer)

    assert [each.value for each in judgement.days] == [28_000_000]
    assert [key for key in _keys(judgement) if key.startswith("below:")] == [
        f"below:{BORROWINGS}[{paper}]"
    ]


def test_a_number_quoted_from_a_page_is_no_line_and_is_refused_below_zero() -> None:
    """It is one amount for the whole day: nothing to ask of a line, and never kept below zero."""
    quoted = (Part("annual-report.htm line 7", None, Where.PAGE),)
    above = (DayRead(date(2024, 12, 31), DayState.READ, 190_000_000, quoted, "f"),)
    below = (DayRead(date(2024, 12, 31), DayState.READ, -190_000_000, quoted, "f"),)

    assert stated_below_zero(above, SHORT_TERM_DEBT) == []
    assert below_zero(above, SHORT_TERM_DEBT) == []
    assert stated_below_zero(below, SHORT_TERM_DEBT) == []
    (refused,) = below_zero(below, SHORT_TERM_DEBT)
    assert refused.refused and refused.key == "below_zero"
    assert "read from annual-report.htm line 7." in refused.words


def test_a_figure_that_can_be_below_zero_is_neither_refused_nor_asked_about() -> None:
    """Equity falls below zero where a company buys back its shares (ADR 0144)."""
    line = Part("us-gaap:StockholdersEquity", -50_000_000, Where.BALANCE_SHEET)
    days = (DayRead(date(2024, 12, 31), DayState.READ, -50_000_000, (line,), "f"),)

    assert below_zero(days, EQUITY) == []
    assert stated_below_zero(days, EQUITY) == []


_FOUR_AMOUNTS = st.lists(st.integers(min_value=-(10**5), max_value=10**5), min_size=4, max_size=4)
_A_SIGN = st.sampled_from((1, -1))


@settings(max_examples=40, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(paper=_FOUR_AMOUNTS, part=_FOUR_AMOUNTS, signs=st.tuples(_A_SIGN, _A_SIGN))
def test_no_kept_answer_on_a_debt_has_a_day_or_an_unasked_line_below_zero(
    poc2_company: MakeCompany, paper: list[int], part: list[int], signs: tuple[int, int]
) -> None:
    """Whatever two lines state and whichever signs the answer gives them (ADR 0152)."""
    filings = poc2_company(
        {
            2025: {
                COMMERCIAL_PAPER: paper,
                CURRENT_PART: part,
                PAYABLES: (50, 50, 50, 50),
                CURRENT_TOTAL: (10**6,) * 4,
            }
        },
        sums=SUMS,
    )
    answer = _signed(*signs)
    # Every doubt is given a reason: what is left is what no reason mends.
    reasons = {doubt.key: "the page prints it so" for doubt in _judge(filings, answer).doubts}

    judgement = _judge(filings, answer, reasons)

    below = [each for each in judgement.days if each.value is not None and each.value < 0]
    assert not (judgement.kept and below)
    assert bool(below) == any("cannot be below zero" in each for each in judgement.refusals)
    stated = {
        line.written
        for each in judgement.days
        for line in each.parts
        if line.value is not None and line.value < 0
    }
    asked = {key for key in _keys(judgement) if key.startswith("below:")}
    assert asked == {f"below:{written}" for written in stated}
