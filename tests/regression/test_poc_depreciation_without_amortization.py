"""Depreciation alone is not depreciation and amortisation (found by the census of 2026-12-18).

Some companies print two lines in their cash-flow statement, "Depreciation"
and "Amortization", and tag the second `us-gaap:AdjustmentForAmortization`.
The plain mapping knew depreciation with `AmortizationOfIntangibleAssets`,
and then depreciation alone. So for these companies it read the first line
by itself: Merck's nine months of 2026 came to 1,906 million, where the two
lines are 1,906 and 2,972. In the saved quarterly reports 326 reports of 17
companies were read so, Gilead, Danaher and Honeywell among them, and
nothing raised it: the figure was there and plausible.

The file now has the two lines as a way of their own, before depreciation
alone (ADR 0071). The same census found cost of goods and cost of services
printed as two lines, which the file held as alternatives: 116 quarterly
reports of 17 companies read the cost of goods alone.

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
_DEPRECIATION: str = "us-gaap:Depreciation"
_AMORTIZATION: str = "us-gaap:AdjustmentForAmortization"
_GOODS: str = "us-gaap:CostOfGoodsSold"
_SERVICES: str = "us-gaap:CostOfServices"

_YEAR = (date(2025, 1, 1), date(2025, 12, 31))


@pytest.mark.regression
def test_depreciation_and_amortization_printed_as_two_lines_are_added(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Merck's shape: 1,906 of depreciation and 2,972 of amortization are 4,878."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: {_REVENUE: 48_000, _DEPRECIATION: 1_906, _AMORTIZATION: 2_972}},
        on_cash_flow={_AMORTIZATION},
    )

    loaded = load(poc_filings([report]), packaged_plain_mapping())

    (year,) = loaded.closed
    amount = loaded.in_year(Figure.DEPRECIATION_AMORTIZATION, year)
    assert amount is not None
    # It was 1,906.
    assert amount.value == 4_878 * _M


@pytest.mark.regression
def test_cost_of_goods_and_cost_of_services_printed_as_two_lines_are_added(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Goods of 60 and services of 40 are a cost of 100, and a gross profit of 300."""
    report = poc_report(
        "10-K", date(2026, 2, 1), {_YEAR: {_REVENUE: 400, _GOODS: 60, _SERVICES: 40}}
    )

    loaded = load(poc_filings([report]), packaged_plain_mapping())

    (year,) = loaded.closed
    cost = loaded.in_year(Figure.COST_OF_REVENUE, year)
    gross = loaded.in_year(Figure.GROSS_PROFIT, year)
    assert cost is not None and gross is not None
    # They were 60 and 340.
    assert cost.value == 100 * _M
    assert gross.value == 300 * _M
