"""Tests for what a report's own sums say of its operating cash flow (ADR 0157).

``pyvalue.poc2.cash_flow_sums``: the operating lines a cash-flow statement
adds its change in cash up from, by period. No test makes a request.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.cash_flow_sums import OperatingSum, operating_sums

type MakeEarner = Callable[..., CompanyFilings]

OPERATING: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
CONTINUING: str = "us-gaap:NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"
SOLD: str = "us-gaap:CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations"
INVESTING: str = "us-gaap:NetCashProvidedByUsedInInvestingActivities"
SOLD_INVESTING: str = "us-gaap:CashProvidedByUsedInInvestingActivitiesDiscontinuedOperations"
FINANCING: str = "us-gaap:NetCashProvidedByUsedInFinancingActivities"
CHANGE: str = "us-gaap:CashAndCashEquivalentsPeriodIncreaseDecrease"
# The cash of the business that is left and of the one sold, each a sum of
# sections of its own.
OF_CONTINUING: str = "us-gaap:NetCashProvidedByUsedInContinuingOperations"
OF_SOLD: str = "us-gaap:NetCashProvidedByUsedInDiscontinuedOperations"
NET: str = "own:NetIncomeOnTheCashFlowStatement"
ADJUSTMENTS: str = (
    "us-gaap:AdjustmentsToReconcileNetIncomeLossToCashProvidedByUsedInOperatingActivities"
)
# A company's own tags, which only their printed names tell.
BEFORE: str = "own:CashBeforeWorkingCapital"
WORKING_CAPITAL: str = "own:WorkingCapitalTiedUp"
OWN: str = "own:CashFromTheBusiness"

_LABELS: dict[str, str] = {
    OPERATING: "Net cash provided by operating activities",
    CONTINUING: "Net cash provided by operating activities",
    SOLD: "Cash from operating activities, sold business",
    INVESTING: "Net cash used in investing activities",
    SOLD_INVESTING: "Cash from investing activities, sold business",
    FINANCING: "Net cash used in financing activities",
    CHANGE: "Change in cash",
    OF_CONTINUING: "Cash provided by continuing operations",
    OF_SOLD: "Cash provided by discontinued operations",
    NET: "Net income",
    ADJUSTMENTS: "Adjustments to reconcile net income to cash from operating activities",
    BEFORE: "Cash from operating activities before changes in working capital",
    WORKING_CAPITAL: "Changes in working capital",
    OWN: "Net cash provided by operating activities",
}
_ON_CASH_FLOW: tuple[str, ...] = tuple(_LABELS)
_YEAR: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_FIRST_QUARTER: tuple[date, date] = (date(2025, 1, 1), date(2025, 3, 31))
_HALF_YEAR: tuple[date, date] = (date(2025, 1, 1), date(2025, 6, 30))
_SECOND_QUARTER: tuple[date, date] = (date(2025, 4, 1), date(2025, 6, 30))
_MILLION: int = 1_000_000
_THREE_SECTIONS: tuple[str, ...] = (OPERATING, INVESTING, FINANCING)


def _said(filings: CompanyFilings, place: int = -1) -> dict[tuple[date, date], OperatingSum]:
    """Return what the sums of one report say, the yearly one where none is named."""
    return dict(operating_sums(filings.reports[place]))


def _one(tag: str, millions: int) -> OperatingSum:
    """Return what the sums say of a period whose figure is one line."""
    return OperatingSum(frozenset({tag}), millions * _MILLION)


def test_the_operating_line_of_the_change_in_cash_is_the_figure(poc2_earner: MakeEarner) -> None:
    """25 from operating, 10 into investing, 6 into financing: the cash rose by 9."""
    filings = poc2_earner(
        {
            2025: {
                OPERATING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (9,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings)[_YEAR] == _one(OPERATING, 100)
    assert _said(filings, 0)[_FIRST_QUARTER] == _one(OPERATING, 25)
    # A cash-flow statement states the year to date, and no quarter after
    # the first: the sums speak of the half year.
    second = _said(filings, 1)
    assert second[_HALF_YEAR] == _one(OPERATING, 50)
    assert _SECOND_QUARTER not in second


def test_one_total_tagged_as_that_of_continuing_operations_is_the_figure(
    poc2_earner: MakeEarner,
) -> None:
    """Deere tags its one operating total so in seven reports: the sum tells it all the same."""
    filings = poc2_earner(
        {
            2025: {
                CONTINUING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (9,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: (CONTINUING, INVESTING, FINANCING)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings)[_YEAR] == _one(CONTINUING, 100)


def test_a_sold_business_added_apart_belongs_to_the_figure(poc2_earner: MakeEarner) -> None:
    """90 of the business that is left and 10 of the one sold: 100 (the author's choice).

    S&P Global adds its change in cash up from the cash of its continuing
    operations and that of its discontinued ones, each a sum of its own.
    """
    filings = poc2_earner(
        {
            2025: {
                CONTINUING: (90,) * 4,
                INVESTING: (-40,) * 4,
                FINANCING: (-25,) * 4,
                OF_CONTINUING: (25,) * 4,
                SOLD: (10,) * 4,
                SOLD_INVESTING: (-3,) * 4,
                OF_SOLD: (7,) * 4,
                CHANGE: (32,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            CHANGE: (OF_CONTINUING, OF_SOLD),
            OF_CONTINUING: (CONTINUING, INVESTING, FINANCING),
            OF_SOLD: (SOLD, SOLD_INVESTING),
        },
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings)[_YEAR] == OperatingSum(frozenset({CONTINUING, SOLD}), 400 * _MILLION)


def test_a_sold_business_with_operating_cash_alone_belongs_to_the_figure(
    poc2_earner: MakeEarner,
) -> None:
    """The sum of the sold business has one line: it is no change in cash by itself."""
    filings = poc2_earner(
        {
            2025: {
                CONTINUING: (90,) * 4,
                INVESTING: (-40,) * 4,
                FINANCING: (-25,) * 4,
                OF_CONTINUING: (25,) * 4,
                SOLD: (10,) * 4,
                OF_SOLD: (10,) * 4,
                CHANGE: (35,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            CHANGE: (OF_CONTINUING, OF_SOLD),
            OF_CONTINUING: (CONTINUING, INVESTING, FINANCING),
            OF_SOLD: (SOLD,),
        },
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings)[_YEAR] == OperatingSum(frozenset({CONTINUING, SOLD}), 400 * _MILLION)


def test_a_total_that_holds_the_sold_business_is_not_looked_into(poc2_earner: MakeEarner) -> None:
    """Coeur Mining prints the two parts and their total: the total is the figure, once."""
    filings = poc2_earner(
        {
            2025: {
                CONTINUING: (90,) * 4,
                SOLD: (10,) * 4,
                OPERATING: (100,) * 4,
                INVESTING: (-40,) * 4,
                FINANCING: (-25,) * 4,
                CHANGE: (35,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS, OPERATING: (CONTINUING, SOLD)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings)[_YEAR] == _one(OPERATING, 400)


def test_a_subtotal_before_working_capital_is_no_part_of_the_change_in_cash(
    poc2_earner: MakeEarner,
) -> None:
    """30 before working capital, 5 tied up: the 25 is what the change in cash adds."""
    filings = poc2_earner(
        {
            2025: {
                NET: (20,) * 4,
                ADJUSTMENTS: (10,) * 4,
                BEFORE: (30,) * 4,
                WORKING_CAPITAL: (5,) * 4,
                OPERATING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (9,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            CHANGE: _THREE_SECTIONS,
            OPERATING: (BEFORE, f"-{WORKING_CAPITAL}"),
            BEFORE: (NET, ADJUSTMENTS),
        },
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings)[_YEAR] == _one(OPERATING, 100)


def test_a_companys_own_tag_is_told_by_its_printed_name(poc2_earner: MakeEarner) -> None:
    """The tag says nothing; the page prints 'Net cash provided by operating activities'."""
    filings = poc2_earner(
        {2025: {OWN: (25,) * 4, INVESTING: (-10,) * 4, FINANCING: (-6,) * 4, CHANGE: (9,) * 4}},
        labels=_LABELS,
        sums={CHANGE: (OWN, INVESTING, FINANCING)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings)[_YEAR] == _one(OWN, 100)


def test_amounts_that_do_not_add_up_say_nothing(poc2_earner: MakeEarner) -> None:
    """A sum is believed only where the company's own amounts add up by it."""
    filings = poc2_earner(
        {
            2025: {
                OPERATING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (50,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings) == {}


def test_a_report_without_a_sum_of_the_change_in_cash_says_nothing(
    poc2_earner: MakeEarner,
) -> None:
    """The sum of the operating section alone is no change in cash."""
    filings = poc2_earner(
        {2025: {NET: (20,) * 4, ADJUSTMENTS: (5,) * 4, OPERATING: (25,) * 4}},
        labels=_LABELS,
        sums={OPERATING: (NET, ADJUSTMENTS)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings) == {}


def test_an_operating_line_that_is_taken_away_says_nothing(poc2_earner: MakeEarner) -> None:
    """A sum that takes the operating cash off tells no figure."""
    filings = poc2_earner(
        {
            2025: {
                OPERATING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (-41,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: (f"-{OPERATING}", INVESTING, FINANCING)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings) == {}


def test_two_changes_in_cash_in_one_report_say_nothing(poc2_earner: MakeEarner) -> None:
    """A report with the cash-flow statements of two companies names no one line."""
    filings = poc2_earner(
        {
            2025: {
                OPERATING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (9,) * 4,
                OWN: (7,) * 4,
                SOLD_INVESTING: (-3,) * 4,
                OF_SOLD: (4,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS, OF_SOLD: (OWN, SOLD_INVESTING)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings) == {}


@settings(
    max_examples=25, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    operating=st.integers(min_value=-500, max_value=500).filter(lambda amount: amount != 0),
    investing=st.integers(min_value=-500, max_value=500),
    financing=st.integers(min_value=-500, max_value=500),
)
def test_the_figure_is_the_operating_amount_whatever_the_sections_are(
    poc2_earner: MakeEarner, operating: int, investing: int, financing: int
) -> None:
    """Whatever the three sections come to, the operating one is named with its amount."""
    filings = poc2_earner(
        {
            2025: {
                OPERATING: (operating,) * 4,
                INVESTING: (investing,) * 4,
                FINANCING: (financing,) * 4,
                CHANGE: (operating + investing + financing,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS},
        on_cash_flow=_ON_CASH_FLOW,
    )

    assert _said(filings)[_YEAR] == _one(OPERATING, 4 * operating)
