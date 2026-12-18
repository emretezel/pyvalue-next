"""A row of the agent never gives a part of its sum (found by the run of 2026-12-18, ADR 0070).

The run ``claude-haiku-5-5-amounts`` kept a row that read AT&T's gross
profit of 2016 to 2018 as revenue less three cost tags for the company as a
whole. The yearly report filed in 2020 states 2017 again, and gives only one
of the three cost lines for the company as a whole: the other two by
product. A row then added whichever of its tags a report stated, and the
newest report wins, so the gross profit of 2017 was revenue less one cost
line of three: 122,604 million, where the report prints lines that give
82,736. Nothing raised it: the amount was there and plausible.

A row now says which it means. ``read_all`` counts in a report only where
the report states every one of its tags, and an answer that gives a
difference as ``read_as``, which adds whichever tags are there, is refused.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

import pytest

from pyvalue.poc.accept import try_rows
from pyvalue.poc.cases import cases
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pipeline import checked
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_REVENUE: str = "us-gaap:Revenues"
_EQUIPMENT: str = "us-gaap:CostOfGoodsSoldExcludingDepreciationDepletionAndAmortization"
_BROADCAST: str = "us-gaap:CostOfServicesExcludingDepreciationDepletionAndAmortization"
_OTHER: str = "us-gaap:OtherCostOfOperatingRevenue"
_BY_PRODUCT: str = "us-gaap:CostOfGoodsAndServicesSold"
_PRODUCT: str = "srt:ProductOrServiceAxis=us-gaap:EquipmentMember"

_2017 = (date(2017, 1, 1), date(2017, 12, 31))
_2018 = (date(2018, 1, 1), date(2018, 12, 31))


_COSTS = (Term(_REVENUE, 1), Term(_EQUIPMENT, -1), Term(_BROADCAST, -1), Term(_OTHER, -1))


@pytest.fixture
def restated(poc_report: PocReport, poc_filings: PocFilings) -> CompanyFilings:
    """Return two yearly reports in the shape of AT&T's, in billions."""
    return poc_filings(
        [
            # The report of the year states every cost line for the company as a whole.
            poc_report(
                "10-K",
                date(2018, 2, 20),
                {_2017: {_REVENUE: 160, _EQUIPMENT: 19, _BROADCAST: 21, _OTHER: 38}},
            ),
            # The next report states 2017 again, and from here on two of the
            # three cost lines only by product.
            poc_report(
                "10-K",
                date(2019, 2, 20),
                {_2018: {_REVENUE: 171, _OTHER: 33}, _2017: {_REVENUE: 160, _OTHER: 38}},
                parts={
                    _2018: {_BY_PRODUCT: {_PRODUCT: 20}},
                    _2017: {_BY_PRODUCT: {_PRODUCT: 19}},
                },
            ),
        ]
    )


@pytest.mark.regression
def test_a_newer_report_that_states_one_of_a_rows_tags_does_not_give_a_part_of_the_sum(
    restated: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """With a row of all its tags, 2017 stays whole and 2018 has no amount."""
    row = AgentRow(Figure.GROSS_PROFIT, RowKind.READ_ALL, _COSTS, until=date(2018, 12, 31))

    loaded = load(restated, poc_mapping, [row])

    first, second = loaded.closed
    of_2017 = loaded.in_year(Figure.GROSS_PROFIT, first)
    assert of_2017 is not None
    # 160 less 19, 21 and 38, as the report that states all four lines gives
    # it: never 160 less 38, which the newer report's tags alone would give.
    assert of_2017.value == 82 * _M
    # For 2018 no report states every line of the row: the figure is absent,
    # which a check sees, and not 171 less 33.
    assert loaded.in_year(Figure.GROSS_PROFIT, second) is None


@pytest.mark.regression
def test_a_difference_given_as_whichever_tags_are_there_is_refused(
    restated: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """The row the run kept: as ``read_as`` it gave 122 and 138, and nothing raised it."""
    as_the_run_wrote_it = AgentRow(
        Figure.GROSS_PROFIT, RowKind.READ_AS, _COSTS, until=date(2018, 12, 31)
    )
    state = checked(restated, poc_mapping)
    case = next(
        each
        for each in cases(restated.company, state.problems)
        if each.figure is Figure.GROSS_PROFIT
    )
    # What the row gave, and still gives where a file of an earlier run holds it.
    loaded = load(restated, poc_mapping, [as_the_run_wrote_it])
    wrong = loaded.in_year(Figure.GROSS_PROFIT, loaded.closed[0])
    assert wrong is not None
    assert wrong.value == 122 * _M

    trial = try_rows(restated, poc_mapping, (), case, [as_the_run_wrote_it], state)

    assert not trial.kept
    assert trial.refusals == (
        "the row of gross_profit adds some tags and takes others away, so it has to count only "
        "where a report states every one of them: give it as read_all, not read_as",
    )
    assert trial.after is None
