"""Tests for operating cash flow, as printed (ADR 0157).

Its description (``pyvalue.poc2.operating_cash_flow``), its opening, its
doubts (``pyvalue.poc2.operating_cash_flow_doubts``) and a conversation on
it with a scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.flow_views import flow_census_text
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.operating_cash_flow import OPERATING_CASH_FLOW, speaks_of_operating_cash
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer, DayRead
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure
from pyvalue.sources.sec import StatementKind

OPERATING: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
CONTINUING: str = "us-gaap:NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"
SOLD: str = "us-gaap:CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations"
INVESTING: str = "us-gaap:NetCashProvidedByUsedInInvestingActivities"
SOLD_INVESTING: str = "us-gaap:CashProvidedByUsedInInvestingActivitiesDiscontinuedOperations"
FINANCING: str = "us-gaap:NetCashProvidedByUsedInFinancingActivities"
CHANGE: str = "us-gaap:CashAndCashEquivalentsPeriodIncreaseDecrease"
OF_CONTINUING: str = "us-gaap:NetCashProvidedByUsedInContinuingOperations"
OF_SOLD: str = "us-gaap:NetCashProvidedByUsedInDiscontinuedOperations"
# A subtotal on the way to the operating cash, and what follows it.
BEFORE: str = "own:CashBeforeWorkingCapital"
WORKING_CAPITAL: str = "us-gaap:IncreaseDecreaseInOperatingCapital"
# What a company collects on receivables it sold, and what it pays into them.
COLLECTED: str = "us-gaap:ProceedsFromCollectionOfRetainedInterestInSecuritizedReceivables"
PAID_IN: str = "us-gaap:PaymentsToAcquireRetainedInterestInSecuritizedReceivables"
OTHER_INVESTING: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
# The operating cash of one business, which a note states.
OF_A_BUSINESS: str = "own:OperatingCashOfTheLendingArm"

# The two parts Yum! Brands states every line of its cash-flow statement by.
_STILL_RUN: str = (
    "us-gaap:StatementOperatingActivitiesSegmentAxis=us-gaap:SegmentContinuingOperationsMember"
)
_SOLD_OFF: str = (
    "us-gaap:StatementOperatingActivitiesSegmentAxis=us-gaap:SegmentDiscontinuedOperationsMember"
)

type MakeEarner = Callable[..., CompanyFilings]
type MakeReport = Callable[..., Report]
type MakeFilings = Callable[[Sequence[Report]], CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    OPERATING: "Net cash provided by operating activities",
    CONTINUING: "Net cash provided by operating activities, continuing operations",
    SOLD: "Net cash provided by operating activities, discontinued operations",
    INVESTING: "Net cash used in investing activities",
    SOLD_INVESTING: "Net cash used in investing activities, discontinued operations",
    FINANCING: "Net cash used in financing activities",
    CHANGE: "Change in cash",
    OF_CONTINUING: "Cash provided by continuing operations",
    OF_SOLD: "Cash provided by discontinued operations",
    BEFORE: "Cash from operating activities before changes in working capital",
    WORKING_CAPITAL: "Changes in working capital",
    COLLECTED: "Proceeds related to beneficial interests in securitization transactions",
    PAID_IN: "Investments in retained interests in securitized receivables",
    OTHER_INVESTING: "Purchases of property and equipment",
    OF_A_BUSINESS: "Net cash provided by operating activities of the lending arm",
}
_ON_CASH_FLOW: tuple[str, ...] = tuple(tag for tag in _LABELS if tag != OF_A_BUSINESS)
_THREE_SECTIONS: tuple[str, ...] = (OPERATING, INVESTING, FINANCING)
_MILLION: int = 1_000_000
_FIGURE = OPERATING_CASH_FLOW.figure

# What the words sent to the model, and the forms of its tools, hash to.
_SYSTEM_HASH: str = "afafdf3fbfa1e7d9d3010d4f6010a85e5228ad4a41426679b4e95791fd2cba2c"
_TOOLS_HASH: str = "5d0cb07af839595b04383be9b5bdda54c49a2c2cf4d621b115ce44e1c16379b1"


def _row(*tags: str, weight: int = 1, kind: RowKind = RowKind.READ_ANY) -> AgentRow:
    return AgentRow(_FIGURE, kind, tuple(Term(tag, weight, None) for tag in tags))


def _judge(
    filings: CompanyFilings, *rows: AgentRow, reasons: Mapping[str, str] | None = None
) -> Judgement:
    desk = desk_of(filings, (OPERATING_CASH_FLOW,))
    return desk.judge(Answer(OPERATING_CASH_FLOW, rows), reasons or {}, Pages())


def _quarters(judgement: Judgement) -> list[int | None]:
    """The quarters' amounts, in millions."""
    assert judgement.periods is not None
    return [_millions(each) for each in judgement.periods.quarters]


def _years(judgement: Judgement) -> list[int | None]:
    """The fiscal years' amounts, in millions."""
    assert judgement.periods is not None
    return [_millions(each) for each in judgement.periods.years]


def _millions(each: DayRead) -> int | None:
    return None if each.value is None else each.value // _MILLION


def _opening(filings: CompanyFilings) -> str:
    """The tables of the opening words, without the list of every tag."""
    desk = desk_of(filings, (OPERATING_CASH_FLOW,))
    flows = desk.flows_of(OPERATING_CASH_FLOW)
    opening = period_opening(
        OPERATING_CASH_FLOW, desk.filings, flows.lines, flows.calendar, desk.tags, 12
    )
    return opening.partition(TAGS_HEAD)[0]


@pytest.fixture
def one_total(poc2_earner: MakeEarner) -> CompanyFilings:
    """25 a quarter from operating activities, 10 into investing and 6 into financing."""
    return poc2_earner(
        {
            2025: {
                BEFORE: (30,) * 4,
                WORKING_CAPITAL: (5,) * 4,
                OPERATING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (9,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS, OPERATING: (BEFORE, f"-{WORKING_CAPITAL}")},
        on_cash_flow=_ON_CASH_FLOW,
    )


@pytest.fixture
def sold_apart(poc2_earner: MakeEarner) -> CompanyFilings:
    """S&P Global's form: 90 a quarter of the business that is left, 10 of the one sold.

    The change in cash is added up from the cash of the continuing
    operations and that of the discontinued ones, and the statement prints
    no total of the two operating lines.
    """
    return poc2_earner(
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


@pytest.fixture
def with_a_total(poc2_earner: MakeEarner) -> CompanyFilings:
    """Coeur Mining's form: the two operating lines and their total, 100 a quarter."""
    return poc2_earner(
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


@pytest.fixture
def sells_receivables(poc2_earner: MakeEarner) -> CompanyFilings:
    """20 a quarter as printed, and 80 collected on sold receivables under investing."""
    return poc2_earner(
        {
            2025: {
                OPERATING: (20,) * 4,
                COLLECTED: (80,) * 4,
                OTHER_INVESTING: (30,) * 4,
                INVESTING: (50,) * 4,
                FINANCING: (-60,) * 4,
                CHANGE: (10,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS, INVESTING: (COLLECTED, f"-{OTHER_INVESTING}")},
        on_cash_flow=_ON_CASH_FLOW,
    )


def test_the_words_on_operating_cash_flow_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(OPERATING_CASH_FLOW)
        ],
        sort_keys=True,
    )

    assert OPERATING_CASH_FLOW.version == "1"
    assert hashlib.sha256(OPERATING_CASH_FLOW.system.encode()).hexdigest() == _SYSTEM_HASH
    assert hashlib.sha256(told.encode()).hexdigest() == _TOOLS_HASH


def test_it_is_a_figure_a_run_can_ask_for_on_thirty_companies() -> None:
    """Those of revenue, and two that collect on receivables they sold (ADR 0157).

    They were net income's too when the two were added; net income is read
    on the same thirty since ADR 0158.
    """
    picked = picked_for(["operating_cash_flow"])

    assert FIGURES["operating_cash_flow"] is OPERATING_CASH_FLOW
    assert picked[:23] == picked_for(["revenue"])
    assert [company.name for company in picked[23:]] == ["T-Mobile", "Archer-Daniels-Midland"]
    assert len(set(picked + DRAWN)) == 30


def test_it_is_a_figure_of_a_period_on_the_cash_flow_statement() -> None:
    """The first of the second trial that stands there; the others' is the income statement."""
    assert OPERATING_CASH_FLOW.of_a_period
    assert OPERATING_CASH_FLOW.place.statement is StatementKind.CASH_FLOW
    on_the_income_statement = {
        spec.key
        for spec in FIGURES.values()
        if spec.of_a_period and spec.place.statement is StatementKind.INCOME
    }
    assert on_the_income_statement == {
        "operating_income",
        "pretax_income",
        "income_tax",
        "revenue",
        "net_income",
        "interest_expense",
        "cost_of_revenue",
        # At the foot of the income statement (ADR 0168).
        "diluted_shares_average",
    }


def test_operating_cash_flow_can_be_below_zero() -> None:
    """A company that used cash in its operations has a figure below zero."""
    assert not OPERATING_CASH_FLOW.never_below_zero


@pytest.mark.parametrize(
    ("name", "is_one"),
    [
        (f"net cash provided by operating activities {OPERATING.lower()}", True),
        (f"net cash used in operating activities {OPERATING.lower()}", True),
        # Kimberly-Clark's name speaks of operations; its tag of the section.
        (f"cash provided by operations {OPERATING.lower()}", True),
        ("cash provided by operations own:cashfromthebusiness", True),
        (f"net cash flows from operating activities {CONTINUING.lower()}", True),
        (f"cash provided by operating activities, discontinued operations {SOLD.lower()}", True),
        (f"net cash used in investing activities {INVESTING.lower()}", False),
        (f"net cash used in financing activities {FINANCING.lower()}", False),
        (
            "adjustments to reconcile net income to net cash provided by operating activities "
            "us-gaap:adjustmentstoreconcilenetincomelosstocashprovidedbyusedinoperatingactivities",
            False,
        ),
        (f"cash from operating activities before changes in working capital {BEFORE}", False),
        (
            "other operating activities, net us-gaap:otheroperatingactivitiescashflowstatement",
            False,
        ),
        # A change in an operating asset, whose tag names the section.
        (
            "segregated investments "
            "us-gaap:increasedecreaseinrestrictedcashandinvestmentsforoperatingactivities",
            False,
        ),
        # One line of the section, whose tag ends in the section's name.
        (
            "excess tax benefit from share-based compensation "
            "us-gaap:excesstaxbenefitfromsharebasedcompensationoperatingactivities",
            False,
        ),
        ("operating income us-gaap:operatingincomeloss", False),
        ("free cash flow own:freecashflow", False),
        (f"change in cash {CHANGE.lower()}", False),
    ],
)
def test_a_name_tells_the_cash_of_operating_activities(name: str, is_one: bool) -> None:
    """And not a line on the way to it, another section, or a change in an asset."""
    assert speaks_of_operating_cash(name.lower()) is is_one


def test_the_opening_shows_the_operating_lines_of_the_cash_flow_statement(
    one_total: CompanyFilings,
) -> None:
    """The total is shown by quarter, each worked out of the years to date; no other section."""
    tables = _opening(one_total)

    assert "THE LINES OF THE CASH-FLOW STATEMENTS THAT CAN BE OPERATING CASH FLOW." in tables
    assert f"| {OPERATING} | cash-flow statement | 25 | 25 | 25 | 25" in tables
    assert f"| {OPERATING} | cash-flow statement | 100" in tables
    for other in (INVESTING, FINANCING, CHANGE, BEFORE, WORKING_CAPITAL):
        assert other not in tables


def test_the_opening_shows_the_lines_code_adds_for_sold_receivables(
    sells_receivables: CompanyFilings,
) -> None:
    """The agent sees what is added to the printed total, and is told never to name it."""
    tables = _opening(sells_receivables)

    more = tables.partition("MORE LINES THAT CAN BE OPERATING CASH FLOW OR A PART OF IT")[2]

    assert "which code adds by itself and you never name" in more
    assert f"| {COLLECTED} | cash-flow statement | 80 | 80 | 80 | 80" in more
    assert OTHER_INVESTING not in tables


def test_the_one_total_is_kept(one_total: CompanyFilings) -> None:
    """25 a quarter and 100 a year, with no question."""
    judgement = _judge(one_total, _row(OPERATING))

    assert judgement.kept and judgement.doubts == ()
    assert _quarters(judgement) == [25] * 4 and _years(judgement) == [100]


def test_every_quarter_after_the_first_is_two_years_to_date(one_total: CompanyFilings) -> None:
    """A cash-flow statement states no quarter: 50 for the half year less 25."""
    periods = _judge(one_total, _row(OPERATING)).periods

    assert periods is not None
    first, second = periods.quarters[:2]
    assert [(each.first_day, each.last_day) for each in first.stretches] == [
        (date(2025, 1, 1), date(2025, 3, 31))
    ]
    assert sorted((each.first_day, each.last_day) for each in second.stretches) == [
        (date(2025, 1, 1), date(2025, 3, 31)),
        (date(2025, 1, 1), date(2025, 6, 30)),
    ]
    assert {each.filing for each in second.stretches} == {
        report.printed.report.filing for report in one_total.reports[:2]
    }


def test_one_total_tagged_as_that_of_continuing_operations_is_kept(
    poc2_earner: MakeEarner,
) -> None:
    """Deere's form: go by the printed name and by the sum, not by the tag's name."""
    filings = poc2_earner(
        {
            2025: {
                CONTINUING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (9,) * 4,
            }
        },
        labels=_LABELS | {CONTINUING: "Net cash provided by operating activities"},
        sums={CHANGE: (CONTINUING, INVESTING, FINANCING)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    judgement = _judge(filings, _row(CONTINUING))

    assert judgement.kept and judgement.doubts == ()
    assert _years(judgement) == [100]


def test_a_sold_business_printed_apart_is_in_the_figure(sold_apart: CompanyFilings) -> None:
    """90 and 10 are 100 (the author's choice): both lines in one row of the answer."""
    judgement = _judge(sold_apart, _row(CONTINUING, SOLD))

    assert judgement.kept and judgement.doubts == ()
    assert _quarters(judgement) == [100] * 4 and _years(judgement) == [400]


def test_the_cash_of_the_continuing_business_alone_is_refused(
    sold_apart: CompanyFilings,
) -> None:
    """90 leaves the sold business out, in every year to date."""
    (refusal,) = _judge(sold_apart, _row(CONTINUING)).refusals

    assert f"that is {SOLD} + {CONTINUING}" in refusal
    assert "change in cash is added up from" in refusal
    for day in ("2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31"):
        assert day in refusal


def test_the_investing_cash_of_the_sold_business_is_refused(sold_apart: CompanyFilings) -> None:
    """Of discontinued operations only the operating cash belongs to the figure."""
    judgement = _judge(sold_apart, _row(CONTINUING, OF_SOLD))

    assert not judgement.kept and any("that is" in each for each in judgement.refusals)


def test_a_total_with_the_sold_business_in_it_is_kept(with_a_total: CompanyFilings) -> None:
    """Coeur Mining's form: the total is the figure."""
    judgement = _judge(with_a_total, _row(OPERATING))

    assert judgement.kept and judgement.doubts == ()
    assert _years(judgement) == [400]


def test_a_total_named_beside_its_part_is_refused(with_a_total: CompanyFilings) -> None:
    """100 and the 90 inside it would be added up."""
    judgement = _judge(with_a_total, _row(OPERATING, CONTINUING))

    assert not judgement.kept
    assert any("counts twice" in each or "that is" in each for each in judgement.refusals)


def test_the_continuing_line_is_refused_where_a_total_follows(
    with_a_total: CompanyFilings,
) -> None:
    """90 is not the 100 the change in cash is added up from."""
    (refusal,) = _judge(with_a_total, _row(CONTINUING)).refusals

    assert f"that is {OPERATING}" in refusal


@pytest.fixture
def stated_by_parts(poc2_earner: MakeEarner) -> CompanyFilings:
    """Yum! Brands' form of 2016: 90 and 10 a quarter, each line stated by the two parts only."""
    return poc2_earner(
        {2025: {INVESTING: (-40,) * 4}},
        parts={2025: {OPERATING: {_STILL_RUN: (90,) * 4, _SOLD_OFF: (10,) * 4}}},
        labels=_LABELS,
        on_cash_flow=_ON_CASH_FLOW,
    )


def test_a_line_stated_by_the_two_parts_only_is_read_from_both(
    stated_by_parts: CompanyFilings,
) -> None:
    """90 of continuing and 10 of discontinued operations are 100, as printed."""
    both = AgentRow(
        _FIGURE,
        RowKind.READ_ANY,
        (Term(OPERATING, 1, _STILL_RUN), Term(OPERATING, 1, _SOLD_OFF)),
    )

    judgement = _judge(stated_by_parts, both)

    assert judgement.kept and _years(judgement) == [400]


def test_the_continuing_part_without_the_discontinued_one_is_refused(
    stated_by_parts: CompanyFilings,
) -> None:
    """No sum of the report speaks of a line stated by parts: the part left out is told."""
    alone = AgentRow(_FIGURE, RowKind.READ_ANY, (Term(OPERATING, 1, _STILL_RUN),))

    (refusal,) = _judge(stated_by_parts, alone).refusals

    assert f"{OPERATING}[{_SOLD_OFF}]" in refusal
    assert "Discontinued operations are in the figure" in refusal


def test_a_subtotal_before_working_capital_is_refused(one_total: CompanyFilings) -> None:
    """30 before the 5 tied up is not the 25."""
    (refusal,) = _judge(one_total, _row(BEFORE)).refusals

    assert f"that is {OPERATING}" in refusal


def test_a_turned_sign_is_refused(one_total: CompanyFilings) -> None:
    """Cash provided is above zero, whatever the page calls the line."""
    (refusal,) = _judge(one_total, _row(OPERATING, weight=-1)).refusals

    assert f"that is {OPERATING}" in refusal


def test_none_is_refused(one_total: CompanyFilings) -> None:
    """Every cash-flow statement prints the cash of its operating activities."""
    none = AgentRow(_FIGURE, RowKind.NOT_PRINTED, ())

    (refusal,) = _judge(one_total, none).refusals

    assert "says 'none'" in refusal and "Every cash-flow statement prints" in refusal


def test_a_line_on_no_cash_flow_statement_is_asked_about(poc2_earner: MakeEarner) -> None:
    """A note's operating cash of one business is no line of the statement."""
    filings = poc2_earner(
        {
            2025: {
                OPERATING: (25,) * 4,
                INVESTING: (-10,) * 4,
                FINANCING: (-6,) * 4,
                CHANGE: (9,) * 4,
            }
        },
        notes={2025: {OF_A_BUSINESS: (25,) * 4}},
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS},
        on_cash_flow=_ON_CASH_FLOW,
    )

    judgement = _judge(filings, _row(OF_A_BUSINESS))

    asked = {doubt.key: doubt.words for doubt in judgement.doubts}
    assert "stands on no cash-flow statement (note only)" in asked[f"outside:{OF_A_BUSINESS}"]


def test_collections_on_sold_receivables_are_added_by_code(
    sells_receivables: CompanyFilings,
) -> None:
    """The author's rule (ADR 0137): 20 as printed and 80 collected are 100."""
    judgement = _judge(sells_receivables, _row(OPERATING))

    assert judgement.kept and judgement.doubts == ()
    assert _quarters(judgement) == [100] * 4 and _years(judgement) == [400]
    assert judgement.periods is not None
    (year,) = judgement.periods.years
    assert {(part.tag, part.value, part.weight) for part in year.parts} == {
        (OPERATING, 80 * _MILLION, 1),
        (COLLECTED, 320 * _MILLION, 1),
    }


def test_what_is_paid_into_sold_receivables_is_taken_away(poc2_earner: MakeEarner) -> None:
    """20 as printed, 80 collected and 10 paid in are 90, and the line reads with a minus."""
    filings = poc2_earner(
        {
            2025: {
                OPERATING: (20,) * 4,
                COLLECTED: (80,) * 4,
                PAID_IN: (10,) * 4,
                INVESTING: (70,) * 4,
                FINANCING: (-80,) * 4,
                CHANGE: (10,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS, INVESTING: (COLLECTED, f"-{PAID_IN}")},
        on_cash_flow=_ON_CASH_FLOW,
    )

    judgement = _judge(filings, _row(OPERATING))

    assert judgement.kept and _years(judgement) == [360]
    assert judgement.periods is not None
    (year,) = judgement.periods.years
    assert {(part.tag, part.weight) for part in year.parts} == {
        (OPERATING, 1),
        (COLLECTED, 1),
        (PAID_IN, -1),
    }


def test_a_line_for_sold_receivables_named_by_the_agent_is_refused(
    sells_receivables: CompanyFilings,
) -> None:
    """Code adds it by itself: named too, the 80 would count twice."""
    judgement = _judge(sells_receivables, _row(OPERATING, COLLECTED))

    assert not judgement.kept
    assert any(
        f"names {COLLECTED}" in each and "counts twice" in each for each in judgement.refusals
    )


def test_a_line_code_adds_of_the_amount_of_the_named_line_is_no_fault_of_the_answer(
    poc2_earner: MakeEarner,
) -> None:
    """80 as printed and 80 collected are two amounts, not one under two tags.

    Two lines an answer names with one amount in one report are refused as
    one line named twice (``same``). A line code adds is not the answer's.
    """
    filings = poc2_earner(
        {
            2025: {
                OPERATING: (80,) * 4,
                COLLECTED: (80,) * 4,
                INVESTING: (80,) * 4,
                FINANCING: (-60,) * 4,
                CHANGE: (100,) * 4,
            }
        },
        labels=_LABELS,
        sums={CHANGE: _THREE_SECTIONS, INVESTING: (COLLECTED,)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    judgement = _judge(filings, _row(OPERATING))

    assert judgement.kept and judgement.doubts == ()
    assert _years(judgement) == [640]


def test_the_list_of_lines_names_the_statement_that_prints_by_parts(
    stated_by_parts: CompanyFilings,
) -> None:
    """A line of the cash-flow statement printed by parts is said to stand there."""
    desk = desk_of(stated_by_parts, (OPERATING_CASH_FLOW,))
    flows = desk.flows_of(OPERATING_CASH_FLOW)

    listed = flow_census_text(flows.lines, flows.calendar)

    assert "the parts of lines a cash-flow statement prints by parts of the company only" in listed
    assert f"{OPERATING}[{_STILL_RUN}] | cash-flow statement, by part" in listed


def test_a_line_code_adds_for_one_stretch_only_is_not_asked_about(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """T-Mobile's form: the collections inside the operating cash at first, on a line later.

    The reports of the first nine months print 100 a quarter, the
    collections in it. The yearly report prints 80 for the year and 320
    collected under investing: 400. The last quarter is 100, and the line
    code adds for the year alone is no question to the agent.
    """
    start = date(2025, 1, 1)

    def report(form: str, filed_on: date, last: date, stated: Mapping[str, int]) -> Report:
        return poc_report(
            form,
            filed_on,
            {(start, last): {"us-gaap:Revenues": 100, **stated}},
            labels=_LABELS,
            on_cash_flow=_ON_CASH_FLOW,
        )

    filings = poc_filings(
        [
            report("10-Q", date(2025, 5, 1), date(2025, 3, 31), {OPERATING: 100}),
            report("10-Q", date(2025, 8, 1), date(2025, 6, 30), {OPERATING: 200}),
            report("10-Q", date(2025, 11, 1), date(2025, 9, 30), {OPERATING: 300}),
            report("10-K", date(2026, 2, 1), date(2025, 12, 31), {OPERATING: 80, COLLECTED: 320}),
        ]
    )

    judgement = _judge(filings, _row(OPERATING))

    assert judgement.kept and judgement.doubts == ()
    assert _quarters(judgement) == [100] * 4 and _years(judgement) == [400]


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    continuing=st.integers(min_value=-500, max_value=500),
    sold=st.integers(min_value=-100, max_value=100),
    collected=st.integers(min_value=0, max_value=300),
)
def test_only_the_whole_operating_cash_is_kept_and_collections_are_added(
    poc2_earner: MakeEarner, continuing: int, sold: int, collected: int
) -> None:
    """Whatever the amounts and their signs: both operating lines, and the collections on top.

    The continuing line alone is kept only where the sold business's cash is
    within the rounding of the total, and a turned sign only on a total of
    zero.
    """
    # Two lines of one report with one amount are taken for one line under
    # two tags (``same``), whatever the figure: no two real lines are so.
    assume(continuing != sold)
    total = continuing + sold
    filings = poc2_earner(
        {
            2025: {
                CONTINUING: (continuing,) * 4,
                COLLECTED: (collected,) * 4,
                INVESTING: (collected,) * 4,
                FINANCING: (-25,) * 4,
                OF_CONTINUING: (continuing + collected - 25,) * 4,
                SOLD: (sold,) * 4,
                OF_SOLD: (sold,) * 4,
                CHANGE: (total + collected - 25,) * 4,
            }
        },
        labels=_LABELS,
        sums={
            CHANGE: (OF_CONTINUING, OF_SOLD),
            OF_CONTINUING: (CONTINUING, INVESTING, FINANCING),
            OF_SOLD: (SOLD,),
            INVESTING: (COLLECTED,),
        },
        on_cash_flow=_ON_CASH_FLOW,
    )

    right = _judge(filings, _row(CONTINUING, SOLD))
    turned = _judge(filings, _row(CONTINUING, SOLD, weight=-1))
    alone = _judge(filings, _row(CONTINUING))

    assert right.kept and _years(right) == [4 * (total + collected)]
    assert turned.kept is (total == 0)
    assert alone.kept is (abs(sold) <= 0.005 * abs(total))


def test_a_conversation_is_mended(
    tmp_path: Path, sold_apart: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer names the continuing business alone, and is told both lines."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        tags = [CONTINUING] if turn == 1 else [CONTINUING, SOLD]
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [
                {
                    "read": "sum",
                    "tags": [{"tag": tag, "sign": "+", "part": ""} for tag in tags],
                    "since": "",
                    "until": "",
                }
            ],
            "page_amounts": [],
            "not_stated": [],
            "reasons": [],
            "reason": "the cash-flow statement",
        }
        return Reply("", (ToolCall("call", SUBMIT, answer),), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))
    desk = desk_of(sold_apart, (OPERATING_CASH_FLOW,))

    outcome = work_figure(OPERATING_CASH_FLOW, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert f"that is {SOLD} + {CONTINUING}" in sent[0]
