"""A debt total is not made from the short-term part alone (found by the census of 2026-12-18).

The debt total is worked out as short-term plus long-term debt, where at
least one of them is there. Adobe's balance sheet prints "Debt, current
portion" and "Debt", and tags the second `us-gaap:LongTermDebt`. The plain
mapping did not read that tag: the reviewed mapping reads it only on a
balance sheet, and the plain file had no way to say so (ADR 0068). So the
long-term part was absent, and the total was the short-term part alone:
1,597 million for the quarter to August 2026, where the page prints 1,597
and 4,766. In the saved quarterly reports this happened in 172 reports of 20
companies, the short-term part a median tenth of the line that was missing.

The file now names the tag (ADR 0071), and names `ConvertibleDebtCurrent`
among the lines of short-term debt. Nvidia's balance sheet of January 2018
prints both: "Convertible short-term debt" of 15 million and "Long-term
debt" of 1,985. With the first tag alone its total would be 15.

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
_CURRENT_PORTION: str = "us-gaap:DebtCurrent"
_CONVERTIBLE: str = "us-gaap:ConvertibleDebtCurrent"
_LONG_TERM_LINE: str = "us-gaap:LongTermDebt"

_DAY = date(2025, 12, 31)
_YEAR = (date(2025, 1, 1), _DAY)


def _total_debt(report: Report, poc_filings: PocFilings) -> int | None:
    """Load one yearly report with the shipped mapping, and return its debt total."""
    loaded = load(poc_filings([report]), packaged_plain_mapping())
    (year,) = loaded.closed
    total = loaded.in_year(Figure.TOTAL_DEBT, year)
    return None if total is None else total.value


@pytest.mark.regression
def test_the_balance_sheets_long_term_debt_line_is_part_of_the_total(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Adobe's shape: 1,597 due within a year and 4,766 after it are 6,363, not 1,597."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {_REVENUE: 20_000},
            (None, _DAY): {_CURRENT_PORTION: 1_597, _LONG_TERM_LINE: 4_766},
        },
    )

    assert _total_debt(report, poc_filings) == 6_363 * _M


@pytest.mark.regression
def test_a_new_short_term_line_does_not_stand_for_the_whole_debt(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Nvidia's shape: convertible debt of 15 and long-term debt of 1,985 are 2,000, not 15."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            _YEAR: {_REVENUE: 9_000},
            (None, _DAY): {_CONVERTIBLE: 15, _LONG_TERM_LINE: 1_985},
        },
    )

    assert _total_debt(report, poc_filings) == 2_000 * _M
