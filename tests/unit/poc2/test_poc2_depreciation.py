"""Tests for depreciation and amortisation, of property and intangible assets (ADR 0159).

Its description (``pyvalue.poc2.depreciation``), its opening, its doubts
(``pyvalue.poc2.depreciation_doubts``), the doubts of a figure of a period
that cannot be below zero (``pyvalue.poc2.flow_doubts``, ADR 0152), and a
conversation on it with a scripted model. No test makes a request.

Author: Emre Tezel
"""

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

from pyvalue.poc.agent.conversation import Model, Reply, ToolCall, ToolResult, Usage
from pyvalue.poc.agent.fixer import Verdict
from pyvalue.poc.agent.ledger import Ledger
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.depreciation import (
    DEPRECIATION,
    named_as_the_figure,
    speaks_of_something_else,
)
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.flow_doubts import lines_below_zero, negative_quarters, periods_below_zero
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.operating_cash_flow import OPERATING_CASH_FLOW
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD
from pyvalue.poc2.work import work_figure
from pyvalue.sources.sec import StatementKind

BOTH: str = "us-gaap:DepreciationDepletionAndAmortization"
DEPRECIATION_ALONE: str = "us-gaap:Depreciation"
INTANGIBLES: str = "us-gaap:AmortizationOfIntangibleAssets"
# What decision 7 leaves out: a selling cost paid earlier, and a cost of
# borrowing.
CONTRACT_COSTS: str = "us-gaap:CapitalizedContractCostAmortization"
DEBT_COSTS: str = "us-gaap:AmortizationOfFinancingCosts"
# Ford's form: a line the page takes off.
OTHER_AMORTIZATION: str = "own:OtherAmortization"
# What is no depreciation and no amortisation by any name.
STOCK_PAY: str = "us-gaap:ShareBasedCompensation"
OPERATING: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
# The depreciation of one business, which a note states.
OF_A_BUSINESS: str = "own:DepreciationOfTheLendingArm"

type MakeEarner = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    BOTH: "Depreciation and amortization",
    DEPRECIATION_ALONE: "Depreciation",
    INTANGIBLES: "Amortization of purchased intangibles",
    CONTRACT_COSTS: "Amortization of deferred contract costs",
    DEBT_COSTS: "Amortization of debt issuance costs",
    OTHER_AMORTIZATION: "Other amortization",
    STOCK_PAY: "Stock-based compensation",
    OPERATING: "Net cash provided by operating activities",
    OF_A_BUSINESS: "Depreciation of the lending arm",
}
_ON_CASH_FLOW: tuple[str, ...] = tuple(tag for tag in _LABELS if tag != OF_A_BUSINESS)
_MILLION: int = 1_000_000
_FIGURE = DEPRECIATION.figure

# What the words sent to the model, and the forms of its tools, hash to.
_SYSTEM_HASH: str = "0b98fd8986d10dcce39c1326fcc4be15af080039223f8820271a578808db5b80"
_TOOLS_HASH: str = "9711fa7709cbfc261b89e4a9ca508e1f5cff69838d777e5832f92c6020941871"


def _row(*tags: str, weight: int = 1, kind: RowKind = RowKind.READ_ANY) -> AgentRow:
    return AgentRow(_FIGURE, kind, tuple(Term(tag, weight, None) for tag in tags))


def _judge(
    filings: CompanyFilings, *rows: AgentRow, reasons: Mapping[str, str] | None = None
) -> Judgement:
    desk = desk_of(filings, (DEPRECIATION,))
    return desk.judge(Answer(DEPRECIATION, rows), reasons or {}, Pages())


def _millions(each: DayRead) -> int | None:
    return None if each.value is None else each.value // _MILLION


def _quarters(judgement: Judgement) -> list[int | None]:
    """The quarters' amounts, in millions."""
    assert judgement.periods is not None
    return [_millions(each) for each in judgement.periods.quarters]


def _years(judgement: Judgement) -> list[int | None]:
    """The fiscal years' amounts, in millions."""
    assert judgement.periods is not None
    return [_millions(each) for each in judgement.periods.years]


def _asked(judgement: Judgement) -> dict[str, str]:
    """The doubts that ask for a reason, by their key."""
    return {doubt.key: doubt.words for doubt in judgement.doubts}


def _opening(filings: CompanyFilings) -> str:
    """The tables of the opening words, without the list of every tag."""
    desk = desk_of(filings, (DEPRECIATION,))
    flows = desk.flows_of(DEPRECIATION)
    opening = period_opening(DEPRECIATION, desk.filings, flows.lines, flows.calendar, desk.tags, 12)
    return opening.partition(TAGS_HEAD)[0]


def _company(poc2_earner: MakeEarner, lines: Mapping[str, Sequence[int]]) -> CompanyFilings:
    """A company whose cash-flow statement adds some lines back, each by quarter of 2025.

    Its cash of operating activities is 100 a quarter, and its statement's
    own sum adds every line up to it.
    """
    return poc2_earner(
        {2025: {**lines, OPERATING: (100,) * 4}},
        labels=_LABELS,
        sums={OPERATING: tuple(lines)},
        on_cash_flow=_ON_CASH_FLOW,
    )


@pytest.fixture
def one_line(poc2_earner: MakeEarner) -> CompanyFilings:
    """25 a quarter of depreciation and amortisation, on one line, beside the stock pay."""
    return _company(poc2_earner, {BOTH: (25,) * 4, STOCK_PAY: (7,) * 4})


@pytest.fixture
def two_lines(poc2_earner: MakeEarner) -> CompanyFilings:
    """S&P Global's form: depreciation 10 a quarter and the amortisation of intangibles 20."""
    return _company(poc2_earner, {DEPRECIATION_ALONE: (10,) * 4, INTANGIBLES: (20,) * 4})


@pytest.fixture
def a_second_line(poc2_earner: MakeEarner) -> CompanyFilings:
    """CME Group's form: "Depreciation and amortization" 10, and 20 of intangibles beside it."""
    return _company(poc2_earner, {BOTH: (10,) * 4, INTANGIBLES: (20,) * 4})


@pytest.fixture
def with_contract_costs(poc2_earner: MakeEarner) -> CompanyFilings:
    """ADP's form: 25 of the figure, and 30 of contract costs and 5 of debt costs beside it."""
    return _company(poc2_earner, {BOTH: (25,) * 4, CONTRACT_COSTS: (30,) * 4, DEBT_COSTS: (5,) * 4})


def test_the_words_on_depreciation_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(DEPRECIATION)
        ],
        sort_keys=True,
    )

    assert DEPRECIATION.version == "1"
    assert hashlib.sha256(DEPRECIATION.system.encode()).hexdigest() == _SYSTEM_HASH
    assert hashlib.sha256(told.encode()).hexdigest() == _TOOLS_HASH


def test_it_is_a_figure_a_run_can_ask_for_on_thirty_two_companies() -> None:
    """Those of operating cash flow, and two that print a form none of them has (ADR 0159)."""
    picked = picked_for(["depreciation_amortization"])

    assert FIGURES["depreciation_amortization"] is DEPRECIATION
    assert picked[:25] == picked_for(["operating_cash_flow"])
    assert [company.name for company in picked[25:]] == ["CME Group", "Netflix"]
    assert len(set(picked + DRAWN)) == 32


def test_it_is_a_figure_of_a_period_on_the_cash_flow_statement() -> None:
    """It stands where the operating cash flow does."""
    assert DEPRECIATION.of_a_period
    assert DEPRECIATION.place.statement is StatementKind.CASH_FLOW


def test_it_is_the_first_figure_of_a_period_that_cannot_be_below_zero() -> None:
    """A cost charged is never less than none (ADR 0052, ADR 0152); two more followed it."""
    cannot = [key for key, spec in FIGURES.items() if spec.of_a_period and spec.never_below_zero]

    assert cannot == ["depreciation_amortization", "interest_expense", "cost_of_revenue"]


@pytest.mark.parametrize(
    ("name", "tag", "is_one"),
    [
        ("depreciation and amortization", BOTH, True),
        ("depreciation, depletion and amortization", BOTH, True),
        ("amortization of purchased intangibles", INTANGIBLES, True),
        ("amortization of acquired intangible assets", "us-gaap:AdjustmentForAmortization", True),
        # Coherent's and CoStar Group's: the amortisation of their intangibles.
        ("amortization", "us-gaap:OtherAmortizationOfDeferredCharges", True),
        ("depreciation and tooling amortization", DEPRECIATION_ALONE, True),
        # One line that holds more is the figure all the same (decision 6).
        ("depreciation, amortization and impairment", BOTH, True),
        (
            "depreciation and amortization of property and equipment and capitalized content "
            "costs, operating lease assets, and other",
            BOTH,
            True,
        ),
        # PACCAR depreciates the trucks it leases out.
        (
            "depreciation and amortization, equipment on operating leases and other",
            "us-gaap:OtherDepreciationAndAmortization",
            True,
        ),
        # A plain name under a standard tag that says more than the line does.
        (
            "depreciation and amortization",
            "us-gaap:DepreciationAmortizationAndAccretionNet",
            True,
        ),
        # What decision 7 leaves out, each a line of its own.
        ("amortization of deferred contract costs", CONTRACT_COSTS, False),
        (
            "amortization of deferred commissions costs",
            "us-gaap:AmortizationOfDeferredSalesCommissions",
            False,
        ),
        ("amortization of debt issuance costs", DEBT_COSTS, False),
        (
            "amortization of discount on convertible debt and debt issuance costs",
            "us-gaap:AmortizationOfFinancingCostsAndDiscounts",
            False,
        ),
        (
            "net amortization of premium or discount on marketable securities",
            "us-gaap:AccretionAmortizationOfDiscountsAndPremiumsInvestments",
            False,
        ),
        (
            "operating lease asset amortization",
            "us-gaap:OperatingLeaseRightOfUseAssetAmortizationExpense",
            False,
        ),
        (
            "amortization of content assets",
            "nflx:CostofServicesAmortizationofStreamingContentAssets",
            False,
        ),
        (
            "amortization of previously unearned revenue",
            "us-gaap:RecognitionOfDeferredRevenue",
            False,
        ),
        ("accretion", "us-gaap:AccretionExpense", False),
        # A charge of another kind with some depreciation inside it: Ford's.
        (
            "ev asset impairment/program cancellation asset write-downs (including depreciation "
            "of $8,140)",
            "us-gaap:AssetImpairmentCharges",
            False,
        ),
        (
            "restructuring charges, including accelerated depreciation",
            "us-gaap:RestructuringCharges",
            False,
        ),
        # What stands in brackets is not what the line is: Ford's again.
        (
            "brazil manufacturing exit non-cash charges (excluding accelerated depreciation "
            "of $145)",
            "us-gaap:RestructuringCharges",
            False,
        ),
        # A fall in the price of an investment is no charge for wear.
        (
            "unrealized (appreciation) depreciation on investments",
            "bx:UnrealizedDepreciationAppreciationOnInvestments",
            False,
        ),
        ("stock-based compensation", STOCK_PAY, False),
        ("net cash provided by operating activities", OPERATING, False),
    ],
)
def test_a_name_tells_the_depreciation_and_amortisation(name: str, tag: str, is_one: bool) -> None:
    """Depreciation whatever else the line holds; an amortisation only of nothing else."""
    assert named_as_the_figure(name, tag.lower()) is is_one


@pytest.mark.parametrize(
    ("name", "holds_more"),
    [
        ("depreciation and amortization", False),
        ("amortization of purchased intangibles", False),
        ("depreciation, amortization and impairment", True),
        ("depreciation, depletion and accretion", True),
        ("amortization of deferred contract costs", True),
        ("amortization of debt issuance costs", True),
        ("operating lease asset amortization", True),
    ],
)
def test_a_name_tells_what_a_line_holds_besides_the_figure(name: str, holds_more: bool) -> None:
    """A line named so is read only on purpose."""
    assert speaks_of_something_else(name) is holds_more


def test_the_opening_shows_the_lines_of_the_figure_and_those_left_out_apart(
    with_contract_costs: CompanyFilings,
) -> None:
    """The figure by quarter in the first table; the other amortisations in the second."""
    tables = _opening(with_contract_costs)

    first, _, more = tables.partition(
        "MORE LINES THAT CAN BE DEPRECIATION AND AMORTISATION OR A PART OF IT"
    )

    assert "THE LINES OF THE CASH-FLOW STATEMENTS THAT CAN BE DEPRECIATION AND" in first
    assert f"| {BOTH} | cash-flow statement | 25 | 25 | 25 | 25" in first
    assert CONTRACT_COSTS not in first and DEBT_COSTS not in first
    assert "which are not the figure and which you never name" in more
    assert f"| {CONTRACT_COSTS} | cash-flow statement | 30 | 30 | 30 | 30" in more
    assert f"| {DEBT_COSTS} | cash-flow statement | 5 | 5 | 5 | 5" in more
    assert OPERATING not in tables


def test_what_is_no_depreciation_by_any_name_is_in_no_table(one_line: CompanyFilings) -> None:
    """The stock pay a statement adds back beside the figure is not shown."""
    assert STOCK_PAY not in _opening(one_line)


def test_the_one_line_is_kept(one_line: CompanyFilings) -> None:
    """25 a quarter and 100 a year, with no question."""
    judgement = _judge(one_line, _row(BOTH))

    assert judgement.kept and judgement.doubts == ()
    assert _quarters(judgement) == [25] * 4 and _years(judgement) == [100]


def test_two_lines_printed_apart_are_added(two_lines: CompanyFilings) -> None:
    """Depreciation 10 and the amortisation of intangibles 20 are 30 a quarter."""
    judgement = _judge(two_lines, _row(DEPRECIATION_ALONE, INTANGIBLES))

    assert judgement.kept and judgement.doubts == ()
    assert _quarters(judgement) == [30] * 4 and _years(judgement) == [120]


def test_one_of_two_lines_printed_apart_is_asked_about(two_lines: CompanyFilings) -> None:
    """The depreciation alone leaves the amortisation of the intangibles out."""
    judgement = _judge(two_lines, _row(DEPRECIATION_ALONE))

    assert not judgement.kept
    assert list(_asked(judgement)) == [f"beside:{INTANGIBLES}"]


def test_a_second_line_beside_one_that_says_amortization_is_asked_about(
    a_second_line: CompanyFilings,
) -> None:
    """CME Group's form: the first trial read 10 where 30 is right (ADR 0109)."""
    judgement = _judge(a_second_line, _row(BOTH))

    words = _asked(judgement)[f"beside:{INTANGIBLES}"]
    assert not judgement.kept and _years(judgement) == [40]
    assert "prints Amortization of purchased intangibles" in words
    assert f"adds it up beside {BOTH}" in words
    assert "20 million for 2025-01-01 to 2025-03-31" in words
    for day in ("2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31"):
        assert day in words


def test_both_lines_of_that_form_are_kept(a_second_line: CompanyFilings) -> None:
    """10 and 20 are 30 a quarter (the author's rule of 2026-12-09, ADR 0062)."""
    judgement = _judge(a_second_line, _row(BOTH, INTANGIBLES))

    assert judgement.kept and judgement.doubts == ()
    assert _years(judgement) == [120]


def test_a_second_line_is_kept_out_with_a_reason(a_second_line: CompanyFilings) -> None:
    """The agent may say why a line that can be the figure is no part of it."""
    reasons = {f"beside:{INTANGIBLES}": "the page shows it inside the first line"}

    judgement = _judge(a_second_line, _row(BOTH), reasons=reasons)

    assert judgement.kept and _years(judgement) == [40]


def test_the_lines_left_out_are_not_asked_about(with_contract_costs: CompanyFilings) -> None:
    """ADP's form: 25, and not 60 with its contract costs and debt costs (decision 7)."""
    judgement = _judge(with_contract_costs, _row(BOTH))

    assert judgement.kept and judgement.doubts == ()
    assert _quarters(judgement) == [25] * 4 and _years(judgement) == [100]


@pytest.mark.parametrize("left_out", [CONTRACT_COSTS, DEBT_COSTS])
def test_a_line_left_out_that_the_answer_names_is_asked_about(
    with_contract_costs: CompanyFilings, left_out: str
) -> None:
    """A selling cost paid earlier and a cost of borrowing are no part of the figure."""
    judgement = _judge(with_contract_costs, _row(BOTH, left_out))

    words = _asked(judgement)[f"other:{left_out}"]
    assert not judgement.kept
    assert "speaks of something besides" in words and "take this one out" in words


def test_one_line_that_holds_more_is_read_whole_with_a_reason(poc2_earner: MakeEarner) -> None:
    """HP's form: "Depreciation, amortization and impairment" is the figure, as printed."""
    filings = poc2_earner(
        {2025: {BOTH: (25,) * 4, OPERATING: (100,) * 4}},
        labels=_LABELS | {BOTH: "Depreciation, amortization and impairment"},
        sums={OPERATING: (BOTH,)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    asked = _judge(filings, _row(BOTH))
    answered = _judge(
        filings, _row(BOTH), reasons={f"other:{BOTH}": "the statement prints the one line"}
    )

    assert not asked.kept and list(_asked(asked)) == [f"other:{BOTH}"]
    assert answered.kept and _years(answered) == [100]


def test_none_is_refused(one_line: CompanyFilings) -> None:
    """A company that owns anything depreciates it; a gap is 'not_stated'."""
    none = AgentRow(_FIGURE, RowKind.NOT_PRINTED, ())

    (refusal,) = _judge(one_line, none).refusals

    assert "says 'none'" in refusal and "'not_stated', never none" in refusal


def test_a_line_on_no_cash_flow_statement_is_asked_about(poc2_earner: MakeEarner) -> None:
    """A note's depreciation of one business is no line of the statement."""
    filings = poc2_earner(
        {2025: {BOTH: (25,) * 4, OPERATING: (100,) * 4}},
        notes={2025: {OF_A_BUSINESS: (9,) * 4}},
        labels=_LABELS,
        sums={OPERATING: (BOTH,)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    judgement = _judge(filings, _row(OF_A_BUSINESS))

    words = _asked(judgement)[f"outside:{OF_A_BUSINESS}"]
    assert "stands on no cash-flow statement (note only)" in words


def test_a_year_to_date_below_zero_is_refused(poc2_earner: MakeEarner) -> None:
    """The figure is never kept below zero, whatever reason is given (ADR 0152)."""
    filings = _company(poc2_earner, {BOTH: (-25,) * 4})

    judgement = _judge(filings, _row(BOTH), reasons={"below_zero": "the report states it so"})

    assert not judgement.kept
    (refusal,) = [each for each in judgement.refusals if "cannot be below zero" in each]
    assert "Depreciation and amortisation cannot be below zero" in refusal
    assert "2025-01-01 to 2025-03-31" in refusal and "-25 million" in refusal
    assert all(value is None for value in _years(judgement))


def test_a_turned_sign_is_refused(one_line: CompanyFilings) -> None:
    """A line taken away where it is added gives the figure below zero."""
    judgement = _judge(one_line, _row(BOTH, weight=-1))

    assert not judgement.kept
    assert any("cannot be below zero" in each for each in judgement.refusals)


def test_a_line_stated_below_zero_is_asked_about(poc2_earner: MakeEarner) -> None:
    """Ford's form: "Other amortization" below zero beside the depreciation (ADR 0152).

    The figure stays above zero and hides it: 30 less 5 is 25. Code turns no
    sign and takes no line out; the agent does, from the page.
    """
    filings = _company(poc2_earner, {BOTH: (30,) * 4, OTHER_AMORTIZATION: (-5,) * 4})

    asked = _judge(filings, _row(BOTH, OTHER_AMORTIZATION))
    answered = _judge(
        filings,
        _row(BOTH, OTHER_AMORTIZATION),
        reasons={f"below:{OTHER_AMORTIZATION}": "the page takes it off the depreciation"},
    )

    words = _asked(asked)[f"below:{OTHER_AMORTIZATION}"]
    assert not asked.kept and list(_asked(asked)) == [f"below:{OTHER_AMORTIZATION}"]
    assert "-5 million" in words and "adds it, which makes" in words
    assert answered.kept and _years(answered) == [100]


def test_a_quarter_two_years_to_date_make_negative_is_asked_about(
    poc2_earner: MakeEarner,
) -> None:
    """Nine months of 90 and a year of 80: no fourth quarter is written (ADR 0064, 0099)."""
    filings = _company(poc2_earner, {BOTH: (30, 30, 30, -10)})

    asked = _judge(filings, _row(BOTH))
    answered = _judge(
        filings, _row(BOTH), reasons={"negative_quarter": "both reports print the one line"}
    )

    words = _asked(asked)["negative_quarter"]
    assert not asked.kept and list(_asked(asked)) == ["negative_quarter"]
    assert "2025-10-01 to 2025-12-31" in words and "10 million below the one before" in words
    assert answered.kept and _years(answered) == [80]
    assert answered.periods is not None
    assert answered.periods.quarters[-1].state is DayState.JOINED
    assert all(value is None or value >= 0 for value in _quarters(answered))


def test_a_quarter_a_note_states_for_one_line_alone_is_worked_out_of_the_years_to_date(
    poc2_earner: MakeEarner,
) -> None:
    """Revolution Medicines' form: the quarter is both lines, as its year to date is.

    The cash-flow statement states both lines for the year to date, and a
    note states the amortisation of the intangibles for each quarter alone.
    Read as stated, a quarter after the first would be the 20 of the note
    without the 10 of depreciation.
    """
    filings = poc2_earner(
        {2025: {BOTH: (10,) * 4, INTANGIBLES: (20,) * 4, OPERATING: (100,) * 4}},
        notes={2025: {INTANGIBLES: (20,) * 4}},
        labels=_LABELS,
        sums={OPERATING: (BOTH, INTANGIBLES)},
        on_cash_flow=_ON_CASH_FLOW,
    )

    judgement = _judge(filings, _row(BOTH, INTANGIBLES))

    assert judgement.kept and judgement.doubts == ()
    assert _quarters(judgement) == [30] * 4 and _years(judgement) == [120]


def test_a_figure_that_can_be_below_zero_is_not_asked_these(poc2_earner: MakeEarner) -> None:
    """An operating cash flow below zero is cash the company used: nothing is doubted."""
    filings = poc2_earner(
        {2025: {OPERATING: (30, 30, 30, -200)}}, labels=_LABELS, on_cash_flow=_ON_CASH_FLOW
    )
    desk = desk_of(filings, (OPERATING_CASH_FLOW,))
    row = AgentRow(OPERATING_CASH_FLOW.figure, RowKind.READ_ANY, (Term(OPERATING, 1, None),))

    judgement = desk.judge(Answer(OPERATING_CASH_FLOW, (row,)), {}, Pages())

    assert judgement.periods is not None
    assert judgement.kept and _years(judgement) == [-110]
    assert periods_below_zero(judgement.periods, OPERATING_CASH_FLOW) == []
    assert lines_below_zero(judgement.periods, OPERATING_CASH_FLOW) == []
    assert negative_quarters(judgement.periods, OPERATING_CASH_FLOW) == []


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    both=st.integers(min_value=1, max_value=500),
    intangibles=st.integers(min_value=0, max_value=300),
    contract_costs=st.integers(min_value=1, max_value=300),
)
def test_only_the_lines_of_the_figure_are_kept_and_never_below_zero(
    poc2_earner: MakeEarner, both: int, intangibles: int, contract_costs: int
) -> None:
    """Whatever the amounts: both lines of the figure, without the contract costs.

    The first line alone is kept only where the statement prints nothing
    beside it, an answer with the contract costs never, and no answer that
    gives the figure below zero.
    """
    # Two lines of one report with one amount are taken for one line under
    # two tags (``same``), whatever the figure: no two real lines are so.
    assume(len({both, intangibles, contract_costs}) == 3)
    filings = _company(
        poc2_earner,
        {
            BOTH: (both,) * 4,
            INTANGIBLES: (intangibles,) * 4,
            CONTRACT_COSTS: (contract_costs,) * 4,
        },
    )

    right = _judge(filings, _row(BOTH, INTANGIBLES))
    alone = _judge(filings, _row(BOTH))
    with_more = _judge(filings, _row(BOTH, INTANGIBLES, CONTRACT_COSTS))
    turned = _judge(filings, _row(BOTH, INTANGIBLES, weight=-1))

    assert right.kept and _years(right) == [4 * (both + intangibles)]
    assert alone.kept is (intangibles == 0)
    assert not with_more.kept
    assert not turned.kept
    for judgement in (right, alone, with_more):
        assert all(value is None or value >= 0 for value in _quarters(judgement))


def test_a_conversation_is_mended(
    tmp_path: Path, a_second_line: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer names the first line alone, and is told of the second."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        tags = [BOTH] if turn == 1 else [BOTH, INTANGIBLES]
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
    desk = desk_of(a_second_line, (DEPRECIATION,))

    outcome = work_figure(DEPRECIATION, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert f"beside:{INTANGIBLES}" in sent[0]
    assert outcome.judgement is not None and _years(outcome.judgement) == [120]
