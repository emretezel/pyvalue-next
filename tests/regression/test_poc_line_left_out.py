"""A short-term debt that leaves out a line stated by business is raised (ADR 0072).

Caterpillar's balance sheet prints "Long-term debt due within one year" by
business only: 35 million for the machinery business and 7,085 for Financial
Products at the end of 2025, and no amount for the company. The plain load
reads amounts for the whole company, and its sum of short-term debt takes
whichever of its tags a report states. So short-term debt was the short-term
borrowings alone, 5,514 million where the report prints 12,634, and the debt
total was short by the same 7,120. The figure was there and plausible, and no
check raised it in any run of the trial: the two answers of the key that
stayed wrong.

The load is not changed. The check now says that the amount leaves out a
line, where the balance sheet's own sum holds only with that line's parts
added, and the agent's row by business makes the figure whole.

The check first raised every such line that a sum of the report names beside
a line that was read. Measured on every company with a 10-K, that was a
false alarm far more often than not: a combined report of a parent and its
subsidiaries has one list of sums for every company in it, and a line stated
by legal entity is a subsidiary's own. Exelon's report states "Members'
equity" for Pepco Holdings only, and Exelon's total equity holds without it.
The check now does the sum's arithmetic before it raises a line (ADR 0073).

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

import pytest

from pyvalue.poc.checks import ProblemKind, check
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import Term, packaged_plain_mapping
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_REVENUE: str = "us-gaap:Revenues"
_PAYABLE: str = "us-gaap:AccountsPayableCurrent"
_BORROWINGS: str = "us-gaap:ShortTermBorrowings"
_DUE_WITHIN_A_YEAR: str = "us-gaap:LongTermDebtAndCapitalLeaseObligationsCurrent"
_CURRENT_LIABILITIES: str = "us-gaap:LiabilitiesCurrent"
_LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"

_MACHINERY: str = "srt:ProductOrServiceAxis=alph:MachineryMember"
_FINANCE: str = "srt:ProductOrServiceAxis=alph:FinancialProductsMember"

_DAY = date(2025, 12, 31)
_YEAR = (date(2025, 1, 1), _DAY)


@pytest.mark.regression
def test_a_short_term_debt_without_the_line_stated_by_business_is_raised_and_mended(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Borrowings of 5,514 and a line of 35 and 7,085 by business are 12,634."""
    mapping = packaged_plain_mapping()
    filings = poc_filings(
        [
            poc_report(
                "10-K",
                date(2026, 2, 1),
                {
                    _YEAR: {_REVENUE: 400},
                    (None, _DAY): {
                        _PAYABLE: 8968,
                        _BORROWINGS: 5514,
                        _CURRENT_LIABILITIES: 21602,
                        _LONG_TERM: 30696,
                    },
                },
                parts={(None, _DAY): {_DUE_WITHIN_A_YEAR: {_MACHINERY: 35, _FINANCE: 7085}}},
                # The balance sheet's own sum: 8,968 + 5,514 + 7,120 = 21,602.
                sums={_CURRENT_LIABILITIES: (_PAYABLE, _BORROWINGS, _DUE_WITHIN_A_YEAR)},
            )
        ]
    )

    loaded = load(filings, mapping)
    found = check(filings, loaded, mapping)

    # The load reads what it read before: the borrowings alone.
    (year,) = loaded.closed
    short_term = loaded.in_year(Figure.SHORT_TERM_DEBT, year)
    assert short_term is not None and short_term.value == 5514 * _M
    # Nothing raised it. Now the check says which line is left out.
    (raised,) = [problem for problem in found if problem.kind is ProblemKind.LINE_LEFT_OUT]
    assert raised.figure is Figure.SHORT_TERM_DEBT
    assert raised.asked
    assert _DUE_WITHIN_A_YEAR in raised.detail

    # The agent's row names the line for each business.
    row = AgentRow(
        Figure.SHORT_TERM_DEBT,
        RowKind.READ_ALL,
        (
            Term(_BORROWINGS, 1),
            Term(_DUE_WITHIN_A_YEAR, 1, _MACHINERY),
            Term(_DUE_WITHIN_A_YEAR, 1, _FINANCE),
        ),
    )
    mended = load(filings, mapping, [row])
    whole = mended.in_year(Figure.SHORT_TERM_DEBT, year)
    total = mended.in_year(Figure.TOTAL_DEBT, year)
    assert whole is not None and whole.value == 12634 * _M
    # The debt total follows: it was 36,210.
    assert total is not None and total.value == 43330 * _M
    assert not any(
        problem.kind is ProblemKind.LINE_LEFT_OUT
        for problem in check(filings, mended, mapping, [row])
    )


_STOCKHOLDERS: str = "us-gaap:StockholdersEquity"
_MEMBERS: str = "us-gaap:MembersEquity"
_MINORITY: str = "us-gaap:MinorityInterest"
_TOTAL_EQUITY: str = (
    "us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
)
_SUBSIDIARY: str = "dei:LegalEntityAxis=alph:SubsidiaryHoldingsLlcMember"


@pytest.mark.regression
def test_a_subsidiarys_line_in_a_combined_report_is_not_raised(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Total equity of 34,795 is 34,393 and 402: it holds without the subsidiary's 10,585."""
    mapping = packaged_plain_mapping()
    filings = poc_filings(
        [
            poc_report(
                "10-K",
                date(2026, 2, 1),
                {
                    _YEAR: {_REVENUE: 400},
                    (None, _DAY): {
                        _STOCKHOLDERS: 34393,
                        _MINORITY: 402,
                        _TOTAL_EQUITY: 34795,
                    },
                },
                # One list of sums serves the parent and the subsidiary.
                parts={(None, _DAY): {_MEMBERS: {_SUBSIDIARY: 10585}}},
                sums={_TOTAL_EQUITY: (_STOCKHOLDERS, _MINORITY, _MEMBERS)},
            )
        ]
    )

    loaded = load(filings, mapping)

    (year,) = loaded.closed
    equity = loaded.in_year(Figure.EQUITY, year)
    assert equity is not None and equity.value == 34393 * _M
    # It was raised as a line left out of equity.
    assert not any(
        problem.kind is ProblemKind.LINE_LEFT_OUT for problem in check(filings, loaded, mapping)
    )
