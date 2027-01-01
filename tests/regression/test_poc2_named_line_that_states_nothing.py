"""Regression: a line named for days on which no report states it dropped out in silence.

In the run `picked-2` of 2026-12-25 the agent named Amazon's term loan for
the three quarter ends of 2023, as a part of its short-term borrowings. The
part matched nothing on those days. A row read as a sum adds whichever of
its lines a report states, so the 8,000 million was left out with no word,
code kept the answer, and short-term debt read 10,900 million where the
page gives 18,900. The next run named the part as the reports write it.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

import pytest

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.figures import TOTAL_DEBT
from pyvalue.poc2.judgement import judge
from pyvalue.poc2.lines import census
from pyvalue.poc2.reading import Answer, wanted_days, years_of

CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"
TERM_LOAN: str = "alph:TermLoan"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
CURRENT_TOTAL: str = "us-gaap:LiabilitiesCurrent"


def _row(*tags: str, since: date | None = None, until: date | None = None) -> AgentRow:
    return AgentRow(
        TOTAL_DEBT.figure, RowKind.READ_ANY, tuple(Term(tag, 1) for tag in tags), since, until
    )


@pytest.mark.regression
def test_a_line_that_states_nothing_on_the_days_it_is_named_for_refuses_the_answer(
    poc2_company: Callable[..., CompanyFilings],
) -> None:
    """The term loan is stated in 2024 only, and the answer names it for 2025."""
    filings = poc2_company(
        {
            2024: {
                CURRENT_PART: (20, 20, 20, 20),
                TERM_LOAN: (80, 80, 80, 80),
                PAYABLES: (50, 50, 50, 50),
                CURRENT_TOTAL: (150, 150, 150, 150),
            },
            2025: {
                CURRENT_PART: (25, 25, 25, 25),
                PAYABLES: (60, 60, 60, 60),
                CURRENT_TOTAL: (85, 85, 85, 85),
            },
        },
        sums={CURRENT_TOTAL: (CURRENT_PART, TERM_LOAN, PAYABLES)},
    )
    days = wanted_days(filings, years_of(filings))
    lines = census(filings)
    wrong = Answer(
        TOTAL_DEBT,
        (
            _row(CURRENT_PART, until=date(2024, 12, 31)),
            _row(CURRENT_PART, TERM_LOAN, since=date(2025, 1, 1)),
        ),
    )
    right = Answer(
        TOTAL_DEBT,
        (
            _row(CURRENT_PART, TERM_LOAN, until=date(2024, 12, 31)),
            _row(CURRENT_PART, since=date(2025, 1, 1)),
        ),
    )

    refused = judge(filings, lines, days, wrong, {}, Pages())
    kept = judge(filings, lines, days, right, {}, Pages())

    assert not refused.kept
    assert any(
        f"The answer names {TERM_LOAN} for 2025-03-31 to 2025-12-31, and no report states it "
        "on any of those days" in reason
        for reason in refused.refusals
    )
    assert kept.kept
    assert [each.value for each in kept.days] == [100_000_000] * 4 + [25_000_000] * 4


@pytest.mark.regression
def test_a_line_stated_on_some_of_its_days_is_no_mistake(
    poc2_alpha: CompanyFilings,
) -> None:
    """Commercial paper is printed in 2024 only, and one line may name it for both years."""
    days = wanted_days(poc2_alpha, years_of(poc2_alpha))
    answer = Answer(TOTAL_DEBT, (_row("us-gaap:CommercialPaper", CURRENT_PART, LONG_TERM),))

    assert judge(poc2_alpha, census(poc2_alpha), days, answer, {}, Pages()).kept
