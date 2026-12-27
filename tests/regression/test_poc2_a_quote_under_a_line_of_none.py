"""Regression: a number quoted from a page for a day a line 'none' holds for was read by nothing.

In the run `hard-1` of 2026-12-26 PayPal's agent quoted the 800 million it
had drawn under a credit agreement on 2017-09-30, which the report states
in a sentence, and let its line 'none' run from 2015-12-31 to 2017-09-30.
Code read the day as zero and kept the answer. The two runs before ended
the line a quarter earlier and read 800.

Author: Emre Tezel
"""

from datetime import date

import pytest

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.poc.pages import Pages
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.judgement import judge
from pyvalue.poc2.lines import census
from pyvalue.poc2.reading import Answer, wanted_days, years_of

CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"


@pytest.mark.regression
def test_a_quote_for_a_day_a_line_of_none_holds_for_refuses_the_answer(
    poc2_alpha: CompanyFilings,
) -> None:
    """The day reads zero, so the quote is told to be read by nothing."""
    days = wanted_days(poc2_alpha, years_of(poc2_alpha))
    filing = poc2_alpha.reports[0].printed.report.filing
    quote = PageAmount(
        SHORT_TERM_DEBT.figure,
        filing,
        None,
        date(2024, 3, 31),
        (PrintedNumber("alpha.htm", 12, "800", 1),),
        Scale.MILLIONS,
    )
    rows = (
        AgentRow(SHORT_TERM_DEBT.figure, RowKind.NOT_PRINTED, (), None, date(2024, 3, 31)),
        AgentRow(
            SHORT_TERM_DEBT.figure,
            RowKind.READ_ANY,
            (Term(COMMERCIAL_PAPER, 1), Term(CURRENT_PART, 1)),
            date(2024, 4, 1),
        ),
    )

    judgement = judge(
        poc2_alpha, census(poc2_alpha), days, Answer(SHORT_TERM_DEBT, rows, (quote,)), {}, Pages()
    )

    assert judgement.days[0].value == 0
    assert not judgement.kept
    assert any(
        "'page_amounts' quotes a number for 2024-03-31, and a line read as 'none' holds for "
        "that day: the day reads zero and the quote is not read." in reason
        for reason in judgement.refusals
    )
