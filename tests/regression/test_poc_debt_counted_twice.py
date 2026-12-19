"""Short-term debt never counts one amount twice (found by the census of 2026-12-18, ADR 0071).

The plain mapping reads short-term debt as the sum of whichever of its tags
a report states: lines a company may print apart, such as commercial paper
and the current part of long-term debt. The load took a tag wherever the
report states it. A note often states again, under another tag, money a line
of the balance sheet already holds: the balance sheet prints "Short-term
borrowings", and the debt note says that they are commercial paper. The sum
then held that amount twice. In the saved quarterly reports a note's amount
was exactly a balance-sheet line's amount in 416 reports of 58 companies,
and nothing raised it: the figure was there and plausible.

A way of the mapping is now read from the lines of the figure's own
statement first, and from the notes only where the statement shows none of
them.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

import pytest

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import packaged_plain_mapping
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_REVENUE: str = "us-gaap:Revenues"
_BORROWINGS: str = "us-gaap:ShortTermBorrowings"
_CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
_COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
_LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"

_DAY = date(2025, 12, 31)
_YEAR = (date(2025, 1, 1), _DAY)


@pytest.mark.regression
def test_a_notes_line_is_not_added_to_the_balance_sheet_line_that_holds_it(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Borrowings 50 and a current part of 20 are 70: the note's 50 is the borrowings again."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {_REVENUE: 400},
            (None, _DAY): {_BORROWINGS: 50, _CURRENT_PART: 20, _LONG_TERM: 200},
        },
        notes={(None, _DAY): {_COMMERCIAL_PAPER: 50}},
    )

    loaded = load(poc_filings([report]), packaged_plain_mapping())

    (year,) = loaded.closed
    short_term = loaded.in_year(Figure.SHORT_TERM_DEBT, year)
    total = loaded.in_year(Figure.TOTAL_DEBT, year)
    assert short_term is not None and total is not None
    # It was 120, and the debt total 320.
    assert short_term.value == 70 * _M
    assert total.value == 270 * _M


@pytest.mark.regression
def test_a_balance_sheet_without_any_of_the_lines_is_still_read_from_the_notes(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """The mending loses nothing: where no line is on the balance sheet, the note is read."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: {_REVENUE: 400}, (None, _DAY): {_LONG_TERM: 200}},
        notes={(None, _DAY): {_CURRENT_PART: 20}},
    )

    loaded = load(poc_filings([report]), packaged_plain_mapping())

    (year,) = loaded.closed
    short_term = loaded.in_year(Figure.SHORT_TERM_DEBT, year)
    assert short_term is not None
    assert short_term.value == 20 * _M
