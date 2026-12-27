"""Regression: a sum read a later report's column of an earlier day, which states fewer lines.

Found on 2026-12-26 by judging the saved answers again, before any run:
with a sum that adds whichever of its lines a report states (ADR 0140),
Amazon's short-term debt on the last day of 2020 fell from 1,880 million to
1,155. Its yearly report for 2021 states that day again in the column
beside its own, with the current part of its long-term debt and without the
commercial paper that the report for 2020 states in a note. The newest
report that stated any of the lines was read, and gave the one line alone.

Author: Emre Tezel
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import date

import pytest

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.reading import Answer, read_days, wanted_days, years_of

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
MILLION: int = 1_000_000


@pytest.mark.regression
def test_a_day_is_read_from_the_report_that_states_the_most_of_the_lines(
    poc_report: Callable[..., Report], poc2_alpha: CompanyFilings
) -> None:
    """The report for 2025 states the last day of 2024 again, with the current part alone."""
    newest = poc_report(
        "10-K",
        date(2026, 2, 2),
        {
            (date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 400},
            (None, date(2025, 12, 31)): {CURRENT_PART: 25, PAYABLES: 60},
            # The column beside: restated to 22, and no commercial paper.
            (None, date(2024, 12, 31)): {CURRENT_PART: 22, PAYABLES: 50},
        },
    )
    filings = replace(poc2_alpha, reports=(*poc2_alpha.reports[:-1], newest))
    days = wanted_days(filings, years_of(filings))
    both = AgentRow(
        SHORT_TERM_DEBT.figure, RowKind.READ_ANY, (Term(COMMERCIAL_PAPER, 1), Term(CURRENT_PART, 1))
    )
    one = AgentRow(SHORT_TERM_DEBT.figure, RowKind.READ_ANY, (Term(CURRENT_PART, 1),))

    read = {each.day: each for each in read_days(filings, days, Answer(SHORT_TERM_DEBT, (both,)))}
    alone = {each.day: each for each in read_days(filings, days, Answer(SHORT_TERM_DEBT, (one,)))}

    # Both lines, from the report of the day itself: 30 and 20.
    assert read[date(2024, 12, 31)].value == 50 * MILLION
    assert read[date(2024, 12, 31)].filing == filings.reports[3].printed.report.filing
    # One line is stated by both reports, and the newer has the last word.
    assert alone[date(2024, 12, 31)].value == 22 * MILLION
    assert alone[date(2024, 12, 31)].filing == newest.printed.report.filing
