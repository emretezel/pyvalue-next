"""Tests for cost of revenue, which the gross profit is worked out from (ADR 0165).

Its description (``pyvalue.poc2.cost_of_revenue``), its opening, its doubts
(``pyvalue.poc2.cost_of_revenue_doubts``), and a conversation on it with a
scripted model. No test makes a request.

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
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.companies import DRAWN, picked_for
from pyvalue.poc2.cost_of_revenue import (
    COST_OF_REVENUE,
    called_a_cost_of_sales,
    is_a_franchise_expense,
    is_a_lending_arms,
    is_never_the_figure,
    is_of_staff_or_upkeep,
    is_wear_alone,
    named_as_the_figure,
)
from pyvalue.poc2.figures import FIGURES
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.lines import Line
from pyvalue.poc2.prompt import period_opening
from pyvalue.poc2.reading import Answer, DayRead, DayState
from pyvalue.poc2.revenue import REVENUE
from pyvalue.poc2.tools import SUBMIT, desk_of, figure_specs
from pyvalue.poc2.views import TAGS_HEAD, judgement_text
from pyvalue.poc2.work import work_figure
from pyvalue.sources.sec import StatementKind

REVENUES: str = "us-gaap:Revenues"
COST: str = "us-gaap:CostOfGoodsAndServicesSold"
GROSS: str = "us-gaap:GrossProfit"
EXCISE: str = "us-gaap:ExciseAndSalesTaxes"
SELLING: str = "us-gaap:SellingGeneralAndAdministrativeExpense"
RESEARCH: str = "us-gaap:ResearchAndDevelopmentExpense"
WEAR: str = "us-gaap:DepreciationDepletionAndAmortization"
# Darden's form: the costs of its restaurants one by one.
FOOD: str = "own:FoodAndBeverage"
LABOR: str = "own:RestaurantLabor"
SITES: str = "own:RestaurantExpenses"
MARKETING: str = "us-gaap:MarketingExpense"
# A health insurer's form: what it pays for its members' care.
MEDICAL: str = "us-gaap:PolicyholderBenefitsAndClaimsIncurredNet"
# Caterpillar's form: the interest of the lending arm, among the costs.
ARM: str = "us-gaap:FinancingInterestExpense"
# Deere's form: one interest line for the whole company, among the costs.
INTEREST: str = "us-gaap:InterestExpense"
# PACCAR's form: the arm's interest, stated for the arm as a part only.
BORROWING: str = "own:InterestAndOtherBorrowingExpense"
OF_THE_ARM: str = "srt:ProductOrServiceAxis=own:FinancialServicesMember"
# A utility's form.
FUEL: str = "own:FuelAndPurchasedPower"
UPKEEP: str = "own:OperationAndMaintenance"
# A carrier's form.
SALARIES: str = "us-gaap:LaborAndRelatedExpense"
TRANSPORT: str = "own:PurchasedTransportation"
RENTALS: str = "own:RentalsAndLandingFees"
# A fee business's form.
TECHNOLOGY: str = "own:TechnologyAndOccupancy"
OTHER_INCOME: str = "us-gaap:OtherNonoperatingIncomeExpense"
COSTS: str = "us-gaap:CostsAndExpenses"
OPERATING: str = "us-gaap:OperatingIncomeLoss"
PRETAX: str = (
    "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
    "ExtraordinaryItemsNoncontrollingInterest"
)
TAX: str = "us-gaap:IncomeTaxExpenseBenefit"
PROFIT: str = "us-gaap:ProfitLoss"

type MakeEarner = Callable[..., CompanyFilings]
type Scripted = Callable[[Callable[[str, int, str | Sequence[ToolResult]], Reply]], Model]

_LABELS: dict[str, str] = {
    REVENUES: "Total revenues",
    COST: "Cost of sales",
    GROSS: "Gross profit",
    EXCISE: "Excise taxes",
    SELLING: "Selling, general and administrative",
    RESEARCH: "Research and development",
    WEAR: "Depreciation and amortization",
    FOOD: "Food and beverage",
    LABOR: "Restaurant labor",
    SITES: "Restaurant expenses",
    MARKETING: "Marketing",
    MEDICAL: "Medical costs",
    ARM: "Interest expense of the lending arm",
    INTEREST: "Interest expense",
    BORROWING: "Interest and other borrowing expenses",
    FUEL: "Fuel and purchased power",
    UPKEEP: "Operation and maintenance",
    SALARIES: "Salaries and employee benefits",
    TRANSPORT: "Purchased transportation",
    RENTALS: "Rentals and landing fees",
    TECHNOLOGY: "Technology and occupancy",
    OTHER_INCOME: "Other income, net",
    COSTS: "Total costs and expenses",
    OPERATING: "Operating income",
    PRETAX: "Income before income taxes",
    TAX: "Provision for income taxes",
    PROFIT: "Net income",
}
_MILLION: int = 1_000_000
_FIGURE = COST_OF_REVENUE.figure
# What every made-up statement sells in a quarter, and the tax it pays.
_SOLD: int = 100
_TAXED: int = 5

# What the words sent to the model, and the forms of its tools, hash to.
_SYSTEM_HASH: str = "6e4a2b9e44c92b6bc5f8a432586a81e17f2bd7ec8b53710fde7929ff7f3adcc8"
_TOOLS_HASH: str = "e800589d5f82c2e53e6f1fc8c2c75f1d25a584d0d612160773e964498df253f2"


def _row(
    *tags: str,
    weight: int = 1,
    part: str | None = None,
    since: date | None = None,
    until: date | None = None,
) -> AgentRow:
    terms = tuple(Term(tag, weight, part) for tag in tags)
    return AgentRow(_FIGURE, RowKind.READ_ANY, terms, since=since, until=until)


def _none() -> AgentRow:
    return AgentRow(_FIGURE, RowKind.NOT_PRINTED, ())


def _judge(
    filings: CompanyFilings, *rows: AgentRow, reasons: Mapping[str, str] | None = None
) -> Judgement:
    desk = desk_of(filings, (COST_OF_REVENUE,))
    return desk.judge(Answer(COST_OF_REVENUE, rows), reasons or {}, Pages())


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


def _asked(judgement: Judgement) -> set[str]:
    """The keys of the doubts that ask for a reason."""
    return {doubt.key for doubt in judgement.doubts}


def _refused_for(judgement: Judgement, words: str) -> bool:
    """Whether the answer is refused with some words."""
    return any(words in refusal for refusal in judgement.refusals)


def _line(label: str, tag: str, *, on_sheet: bool = True, part: str | None = None) -> Line:
    """A line of a statement with no amounts, to be told by its name."""
    return Line(tag_key(tag), tag, label, on_sheet, False, {}, part, part)


def _opening(filings: CompanyFilings) -> str:
    """The tables of the opening words, without the list of every tag."""
    desk = desk_of(filings, (COST_OF_REVENUE,))
    flows = desk.flows_of(COST_OF_REVENUE)
    opening = period_opening(
        COST_OF_REVENUE, desk.filings, flows.lines, flows.calendar, desk.tags, 12
    )
    return opening.partition(TAGS_HEAD)[0]


def _company(
    poc2_earner: MakeEarner,
    above: Mapping[str, int],
    below: Mapping[str, int] | None = None,
    *,
    gross: bool = False,
    after: Mapping[str, int] | None = None,
    parts: Mapping[str, Mapping[str, Sequence[int | None]]] | None = None,
    labels: Mapping[str, str] | None = None,
) -> CompanyFilings:
    """A company whose income statement of 2025 takes some costs off 100 of revenue a quarter.

    Args:
        poc2_earner: What builds the reports.
        above: The costs the statement prints first, each with its amount a
            quarter.
        below: The costs it prints after them; 20 of selling costs where
            none are given.
        gross: Whether the statement prints a gross profit between the two,
            and takes the costs above off its revenue to reach it. Without
            one it adds all its costs up and takes the total off.
        after: What it adds to its operating income to reach its income
            before tax.
        parts: Lines it states by part of the company only.
        labels: What the statement calls a line, where that differs.
    """
    below = {SELLING: 20} if below is None else below
    after = after or {}
    operating = _SOLD - sum(above.values()) - sum(below.values())
    pretax = operating + sum(after.values())
    lines: dict[str, tuple[int, ...]] = {
        tag: (amount,) * 4 for tag, amount in {**above, **below, **after}.items()
    }
    lines |= {
        OPERATING: (operating,) * 4,
        PRETAX: (pretax,) * 4,
        TAX: (_TAXED,) * 4,
        PROFIT: (pretax - _TAXED,) * 4,
    }
    sums: dict[str, tuple[str, ...]] = {
        PRETAX: (OPERATING, *after),
        PROFIT: (PRETAX, f"-{TAX}"),
    }
    if gross:
        lines[GROSS] = (_SOLD - sum(above.values()),) * 4
        sums[GROSS] = (REVENUES, *(f"-{tag}" for tag in above))
        sums[OPERATING] = (GROSS, *(f"-{tag}" for tag in below))
    else:
        lines[COSTS] = (sum(above.values()) + sum(below.values()),) * 4
        sums[COSTS] = (*above, *below)
        sums[OPERATING] = (REVENUES, f"-{COSTS}")
    return poc2_earner(
        {2025: lines},
        parts={2025: parts or {}},
        labels={**_LABELS, **(labels or {})},
        sums=sums,
    )


@pytest.fixture
def a_gross_profit(poc2_earner: MakeEarner) -> CompanyFilings:
    """Revenue 100, "Cost of sales" 60, "Gross profit" 40, a quarter."""
    return _company(poc2_earner, {COST: 60}, gross=True)


@pytest.fixture
def an_excise_tax(poc2_earner: MakeEarner) -> CompanyFilings:
    """Altria's form: a cost of sales of 30 and excise taxes of 15 above a gross profit of 55."""
    return _company(poc2_earner, {COST: 30, EXCISE: 15}, gross=True)


@pytest.fixture
def a_restaurant(poc2_earner: MakeEarner) -> CompanyFilings:
    """Darden's form: food 30, labor 28 and restaurant expenses 15, then marketing and the rest."""
    return _company(poc2_earner, {FOOD: 30, LABOR: 28, SITES: 15}, {MARKETING: 5, SELLING: 8})


@pytest.fixture
def a_health_insurer(poc2_earner: MakeEarner) -> CompanyFilings:
    """Medical costs of 75 beside a cost of products sold of 8."""
    return _company(poc2_earner, {MEDICAL: 75, COST: 8}, {SELLING: 10})


@pytest.fixture
def a_lending_arm(poc2_earner: MakeEarner) -> CompanyFilings:
    """Caterpillar's form: a cost of sales of 70, and 6 of the lending arm's interest."""
    return _company(poc2_earner, {COST: 70, ARM: 6}, {SELLING: 14})


@pytest.fixture
def a_utility(poc2_earner: MakeEarner) -> CompanyFilings:
    """Fuel and purchased power 40, operation and maintenance 30, depreciation 10."""
    return _company(poc2_earner, {FUEL: 40, UPKEEP: 30}, {WEAR: 10})


@pytest.fixture
def a_carrier(poc2_earner: MakeEarner) -> CompanyFilings:
    """FedEx's form: salaries 45, purchased transportation 25, rentals 10, and the rest."""
    return _company(poc2_earner, {SALARIES: 45, TRANSPORT: 25, RENTALS: 10}, {SELLING: 14})


def test_the_words_on_cost_of_revenue_are_held_to_their_version() -> None:
    """A change of the words, or of the tools' forms, is a change of their version (ADR 0141)."""
    told = json.dumps(
        [
            [tool.name, tool.description, tool.schema, tool.strict]
            for tool in figure_specs(COST_OF_REVENUE)
        ],
        sort_keys=True,
    )

    assert COST_OF_REVENUE.version == "1"
    assert hashlib.sha256(COST_OF_REVENUE.system.encode()).hexdigest() == _SYSTEM_HASH
    assert hashlib.sha256(told.encode()).hexdigest() == _TOOLS_HASH


def test_it_is_a_figure_a_run_can_ask_for_on_thirty_companies() -> None:
    """Revenue's, which the cost is taken off, a health insurer and a carrier (ADR 0165)."""
    picked = picked_for(["cost_of_revenue"])

    assert FIGURES["cost_of_revenue"] is COST_OF_REVENUE
    assert picked[:23] == picked_for(["revenue"])
    assert [company.name for company in picked[23:]] == ["UnitedHealth", "FedEx"]
    assert len(set(picked + DRAWN)) == 30


def test_it_is_a_figure_of_a_period_on_the_income_statement_that_cannot_be_below_zero() -> None:
    """A cost is never less than none (ADR 0052, ADR 0152)."""
    assert COST_OF_REVENUE.of_a_period
    assert COST_OF_REVENUE.place.statement is StatementKind.INCOME
    assert COST_OF_REVENUE.never_below_zero


def test_the_form_says_that_none_is_never_a_cost_of_zero() -> None:
    """For every other figure 'none' is zero; here it says that no cost can be read."""
    told = json.dumps([tool.schema for tool in figure_specs(COST_OF_REVENUE)])
    of_revenue = json.dumps([tool.schema for tool in figure_specs(REVENUE)])

    assert "it is never a cost of zero" in told and "which is zero" not in told
    assert "the company has no revenue in these days, which is zero" in of_revenue


@pytest.mark.parametrize(
    ("name", "is_one"),
    [
        ("cost of sales", True),
        ("costs of revenues", True),
        ("cost of goods sold", True),
        ("cost of products sold", True),
        ("cost of sales and services", True),
        ("cost of net revenues", True),
        ("total costs of revenues", True),
        ("cost of sales (note 13)", True),
        ("cost of merchandise sold", True),
        # A utility's lines, and a lessor's: a cost, of something else.
        ("cost of natural gas", False),
        ("cost of electric fuel and purchased power", False),
        ("cost of leasing", False),
        ("merchandise costs, including advertising, warehousing, and transportation", False),
        ("product and distribution costs", False),
        ("purchased transportation", False),
        ("total costs and expenses", False),
    ],
)
def test_a_cost_of_sales_is_told_by_what_the_page_calls_it(name: str, is_one: bool) -> None:
    """Sales, revenue, goods, products, services or merchandise: what is sold (ADR 0105)."""
    assert called_a_cost_of_sales(name) is is_one


@pytest.mark.parametrize(
    ("name", "tag", "is_one"),
    [
        ("cost of sales", COST, True),
        # Under a standard tag of the figure, whatever the page calls it:
        # Chevron's, Kroger's and Yum! Brands' lines.
        ("purchased crude oil and products", COST, True),
        (
            "merchandise costs, including advertising, warehousing, and transportation",
            "us-gaap:CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization",
            True,
        ),
        ("company restaurant expenses", COST, True),
        # ADP's depreciation inside its costs of revenues.
        (
            "depreciation and amortization",
            "us-gaap:CostOfGoodsAndServicesSoldDepreciationAndAmortization",
            True,
        ),
        # What an insurer pays for those it covers (ADR 0102, ADR 0105).
        ("medical costs", MEDICAL, True),
        ("benefit expense", "own:BenefitExpense", True),
        (
            "insurance losses and loss adjustment expenses",
            "us-gaap:LiabilityForUnpaidClaimsAndClaimsAdjustmentExpenseIncurredClaims1",
            True,
        ),
        # Not called a cost of what is sold.
        ("food and beverage", FOOD, False),
        ("purchased transportation", TRANSPORT, False),
        ("selling, general and administrative", SELLING, False),
        ("interest expense of the lending arm", ARM, False),
        # What was put into an asset, and what stands outside the profit.
        (
            "real estate inventory, capitalized interest costs, cost of sales",
            "us-gaap:RealEstateInventoryCapitalizedInterestCostsCostOfSales1",
            False,
        ),
        ("cost of sales, discontinued operations", "own:CostOfSalesDiscontinued", False),
    ],
)
def test_a_line_that_can_be_the_figure_is_told_by_its_name_and_its_tag(
    name: str, tag: str, is_one: bool
) -> None:
    """A company's tags do not define the figure, and a standard tag still says what a line is."""
    assert named_as_the_figure(name, tag.lower()) is is_one


@pytest.mark.parametrize(
    ("name", "alone"),
    [
        ("depreciation and amortization", True),
        ("depreciation, depletion and amortization", True),
        ("amortization of intangible assets", True),
        ("amortization of acquired intangibles", True),
        # A lessor's line says more, and is asked about.
        ("depreciation and other expenses", False),
        ("cost of sales, excluding depreciation", False),
        ("occupancy and depreciation", False),
    ],
)
def test_the_wear_on_a_line_of_its_own_is_told_by_its_name(name: str, alone: bool) -> None:
    """Depreciation printed by itself is never a cost of what is sold (ADR 0078)."""
    assert is_wear_alone(name) is alone


@pytest.mark.parametrize(
    ("label", "tag", "never"),
    [
        ("Selling, general and administrative", SELLING, True),
        ("Marketing, administration and research costs", "own:MarketingAndResearch", True),
        ("Research and development", RESEARCH, True),
        ("Operating, general and administrative", "own:OperatingGeneralAdministrative", True),
        ("Depreciation and amortization", WEAR, True),
        ("Provision for income taxes", TAX, True),
        ("Cost of sales", COST, False),
        # Inside the costs of revenues by its tag: ADP's.
        (
            "Depreciation and amortization",
            "us-gaap:CostOfGoodsAndServicesSoldDepreciationAndAmortization",
            False,
        ),
        ("Restaurant labor", LABOR, False),
        ("Franchise advertising and other services expense", "own:FranchiseAdvertising", False),
        ("Interest expense", INTEREST, False),
    ],
)
def test_what_is_never_a_cost_of_what_is_sold(label: str, tag: str, never: bool) -> None:
    """Selling, administration, research, taxes and depreciation alone (ADR 0078)."""
    assert is_never_the_figure(_line(label, tag)) is never


@pytest.mark.parametrize(
    ("label", "is_one"),
    [
        ("Salaries and employee benefits", True),
        ("Total compensation and benefits", True),
        ("Salaries, wages and benefits", True),
        ("Operation and maintenance", True),
        ("Operations and maintenance", True),
        ("Other operation and maintenance", True),
        ("Operating and maintenance", True),
        # Pay in shares, and a tax, are no line of the company's staff (ADR 0105).
        ("Stock-based compensation", False),
        ("Share-based compensation expense", False),
        ("Taxes other than payroll and income taxes", False),
        ("Maintenance and repairs", False),
        ("Restaurant labor", False),
    ],
)
def test_a_line_of_staff_or_of_upkeep_is_told_by_its_name(label: str, is_one: bool) -> None:
    """A statement with such a line lists its costs by their nature (ADR 0105)."""
    assert is_of_staff_or_upkeep(_line(label, "own:Line")) is is_one


def test_a_lending_arms_line_is_told_by_its_name_or_its_part() -> None:
    """Caterpillar's by the name of the line, PACCAR's by the part it is stated for."""
    assert is_a_lending_arms(_line("Interest expense of Financial Products", ARM))
    assert is_a_lending_arms(
        _line("Interest and other borrowing expenses", BORROWING, part=OF_THE_ARM)
    )
    assert not is_a_lending_arms(_line("Interest expense", INTEREST))
    # The rest of the company, named after the arm it leaves out: Caterpillar's second line.
    assert not is_a_lending_arms(
        _line("Interest expense excluding Financial Products", "own:InterestOfTheRest")
    )


def test_the_opening_shows_the_cost_of_sales_and_the_other_costs_apart(
    a_gross_profit: CompanyFilings,
) -> None:
    """The cost of sales in the first table; selling costs and the gross profit in the second."""
    first, _, more = _opening(a_gross_profit).partition(
        "MORE LINES THAT CAN BE COST OF REVENUE OR A PART OF IT"
    )

    assert "THE LINES OF THE INCOME STATEMENTS THAT ARE A COST OF WHAT IS SOLD" in first
    assert f"| {COST} | income statement | 60 | 60 | 60 | 60" in first
    assert SELLING not in first and GROSS not in first
    assert "the gross profit, which you never name" in more
    assert f"| {SELLING} | income statement | 20 | 20 | 20 | 20" in more
    assert f"| {GROSS} | income statement | 40 | 40 | 40 | 40" in more
    # The revenue, the profits and the tax are no cost.
    for tag in (REVENUES, OPERATING, PRETAX, TAX, PROFIT):
        assert f"| {tag} |" not in first and f"| {tag} |" not in more


def test_the_cost_of_sales_above_a_gross_profit_is_kept(a_gross_profit: CompanyFilings) -> None:
    """60 a quarter: by the report's own sum, 100 less 60 is the printed 40."""
    judgement = _judge(a_gross_profit, _row(COST))

    assert judgement.kept and not judgement.doubts
    assert _quarters(judgement) == [60, 60, 60, 60] and _years(judgement) == [240]


def test_a_cost_that_is_not_what_the_statement_takes_off_is_refused(
    an_excise_tax: CompanyFilings,
) -> None:
    """The cost of sales alone is 30, and the statement takes 45 off to its gross profit."""
    judgement = _judge(an_excise_tax, _row(COST))

    assert not judgement.kept
    assert _refused_for(judgement, "the income statement prints a gross profit there")
    assert _refused_for(judgement, f"it takes {COST} + {EXCISE} off")


def test_an_excise_tax_above_the_gross_profit_is_named_with_the_cost(
    an_excise_tax: CompanyFilings,
) -> None:
    """45 a quarter, and the excise tax is not asked about: the statement's sum makes it a cost."""
    judgement = _judge(an_excise_tax, _row(COST, EXCISE))

    assert judgement.kept and not judgement.doubts
    assert _years(judgement) == [180]


def test_none_is_refused_where_a_gross_profit_is_printed(a_gross_profit: CompanyFilings) -> None:
    """The company tells its cost of revenue itself."""
    judgement = _judge(a_gross_profit, _none(), reasons={"no_cost": "sells nothing at a cost"})

    assert not judgement.kept
    assert _refused_for(judgement, "the income statement prints a gross profit for them")


def test_a_cost_named_with_a_minus_is_refused(a_gross_profit: CompanyFilings) -> None:
    """The report takes the line away from its income before tax: it is added here."""
    judgement = _judge(a_gross_profit, _row(COST, weight=-1))

    assert not judgement.kept
    assert _refused_for(
        judgement, f"takes away from its income before tax what it states under {COST}"
    )


@pytest.mark.parametrize("weight", [1, -1])
def test_an_income_is_no_cost_with_either_sign(poc2_earner: MakeEarner, weight: int) -> None:
    """Taken away, an income would make the cost smaller than it is."""
    filings = _company(poc2_earner, {COST: 60}, gross=True, after={OTHER_INCOME: 3})
    less = AgentRow(
        _FIGURE, RowKind.READ_ANY, (Term(COST, 1, None), Term(OTHER_INCOME, weight, None))
    )

    judgement = _judge(filings, less)

    assert not judgement.kept
    assert _refused_for(
        judgement, f"adds to its income before tax what it states under {OTHER_INCOME}"
    )


def test_the_revenue_is_never_named(a_gross_profit: CompanyFilings) -> None:
    """The figure is the cost, and never the revenue less the gross profit."""
    by_subtraction = AgentRow(
        _FIGURE, RowKind.READ_ANY, (Term(REVENUES, 1, None), Term(GROSS, -1, None))
    )

    judgement = _judge(a_gross_profit, by_subtraction)

    assert not judgement.kept
    assert _refused_for(judgement, f"adds to its income before tax what it states under {REVENUES}")


@pytest.mark.parametrize("tag", [SELLING, MARKETING])
def test_selling_and_marketing_costs_are_refused(a_restaurant: CompanyFilings, tag: str) -> None:
    """Never a cost of what is sold (ADR 0078)."""
    judgement = _judge(a_restaurant, _row(FOOD, LABOR, SITES, tag))

    assert not judgement.kept
    assert _refused_for(judgement, "are never a cost of what is sold")


def test_depreciation_on_a_line_of_its_own_is_refused(a_utility: CompanyFilings) -> None:
    """Never a cost of what is sold (ADR 0078)."""
    judgement = _judge(a_utility, _row(FUEL, WEAR))

    assert not judgement.kept
    assert _refused_for(judgement, f"names Depreciation and amortization ({WEAR})")


def test_depreciation_the_statement_takes_off_to_its_gross_profit_is_a_cost(
    poc2_earner: MakeEarner,
) -> None:
    """As printed: what stands above the gross profit is the cost, whatever it is called."""
    filings = _company(poc2_earner, {COST: 50, WEAR: 10}, gross=True)

    both = _judge(filings, _row(COST, WEAR))
    alone = _judge(filings, _row(COST))

    assert both.kept and not both.doubts and _years(both) == [240]
    assert not alone.kept and _refused_for(alone, "prints a gross profit there")


def test_costs_printed_one_by_one_are_asked_about_and_kept_with_reasons(
    a_restaurant: CompanyFilings,
) -> None:
    """Food, labor and restaurant expenses: 73 a quarter, each with why it is a cost."""
    unanswered = _judge(a_restaurant, _row(FOOD, LABOR, SITES))
    reasons = {f"other:{tag}": "wholly a cost of the restaurants" for tag in (FOOD, LABOR, SITES)}
    answered = _judge(a_restaurant, _row(FOOD, LABOR, SITES), reasons=reasons)

    assert not unanswered.kept and not unanswered.refusals
    assert _asked(unanswered) == set(reasons)
    assert answered.kept and _years(answered) == [292]


def test_a_cost_built_from_one_line_of_several_is_asked_about_the_rest(
    a_restaurant: CompanyFilings,
) -> None:
    """Darden's food without its labor gave a margin of 69% where 22% is right (ADR 0078)."""
    judgement = _judge(a_restaurant, _row(FOOD), reasons={f"other:{FOOD}": "the food"})

    assert not judgement.kept
    rest = next(doubt for doubt in judgement.doubts if doubt.key == "rest")
    # The first period found is the fiscal year: four quarters of 28 and of 15.
    assert f"Restaurant labor ({LABOR}), 112 million" in rest.words
    assert f"Restaurant expenses ({SITES}), 60 million" in rest.words
    # What is never the figure is not listed: it has no part in the question.
    assert MARKETING not in rest.words and SELLING not in rest.words


def test_a_health_insurers_cost_of_products_alone_is_asked_about_its_medical_costs(
    a_health_insurer: CompanyFilings,
) -> None:
    """UnitedHealth's gross margin was 89% with the one line, and is 19% with both (ADR 0102)."""
    judgement = _judge(a_health_insurer, _row(COST))

    assert not judgement.kept
    assert {f"named:{MEDICAL}", "small"} <= _asked(judgement)


def test_a_health_insurers_two_lines_are_kept(a_health_insurer: CompanyFilings) -> None:
    """83 a quarter: what it pays for its members' care, and the cost of what it sells."""
    judgement = _judge(a_health_insurer, _row(COST, MEDICAL))

    assert judgement.kept and not judgement.doubts
    assert _years(judgement) == [332]


def test_a_lending_arms_interest_left_out_is_asked_about(a_lending_arm: CompanyFilings) -> None:
    """It is a cost of the arm's finance income (the author's choice of 2027-01-01)."""
    judgement = _judge(a_lending_arm, _row(COST))

    assert not judgement.kept
    assert _asked(judgement) == {f"arm:{ARM}"}


def test_a_lending_arms_interest_is_named_with_the_cost_of_sales(
    a_lending_arm: CompanyFilings,
) -> None:
    """76 a quarter, and nothing is asked: the line is the arm's own by its name."""
    judgement = _judge(a_lending_arm, _row(COST, ARM))

    assert judgement.kept and not judgement.doubts
    assert _years(judgement) == [304]


def test_a_lending_arms_interest_stated_for_the_arm_is_asked_about(
    poc2_earner: MakeEarner,
) -> None:
    """PACCAR's form: the line is printed for the part Financial Services only."""
    filings = _company(
        poc2_earner, {COST: 70}, {SELLING: 14}, parts={BORROWING: {OF_THE_ARM: (6,) * 4}}
    )

    left_out = _judge(filings, _row(COST))
    both = AgentRow(
        _FIGURE, RowKind.READ_ANY, (Term(COST, 1, None), Term(BORROWING, 1, OF_THE_ARM))
    )
    named = _judge(filings, both)

    assert _asked(left_out) == {f"arm:{BORROWING}[{OF_THE_ARM}]"}
    assert named.kept and not named.doubts and _years(named) == [304]


def test_one_interest_line_for_the_whole_company_is_asked_about(
    poc2_earner: MakeEarner,
) -> None:
    """Deere's form: it holds the interest on the company's own debt too, and is left out."""
    filings = _company(poc2_earner, {COST: 70, INTEREST: 6}, {SELLING: 14})

    named = _judge(filings, _row(COST, INTEREST))
    left_out = _judge(filings, _row(COST))

    assert not named.kept and _asked(named) == {f"interest:{INTEREST}"}
    assert left_out.kept and not left_out.doubts and _years(left_out) == [280]


def test_a_utility_has_no_cost_of_revenue_and_says_why(a_utility: CompanyFilings) -> None:
    """Whichever of its lines is the larger (the author's choice of 2027-01-01)."""
    unanswered = _judge(a_utility, _none())
    answered = _judge(a_utility, _none(), reasons={"no_cost": "a utility"})

    assert not unanswered.kept and _asked(unanswered) == {"no_cost"}
    assert answered.kept
    assert answered.periods is not None
    assert all(each.state is DayState.NONE for each in answered.periods.years)
    assert all(each.state is DayState.NONE for each in answered.periods.quarters)


def test_a_utilitys_fuel_named_as_its_cost_is_asked_about_its_upkeep(
    a_utility: CompanyFilings,
) -> None:
    """Operation and maintenance is left out: the costs are listed by their nature (ADR 0105)."""
    judgement = _judge(a_utility, _row(FUEL))

    assert not judgement.kept
    assert {f"other:{FUEL}", f"nature:{UPKEEP}"} <= _asked(judgement)


def test_a_utility_that_calls_its_fuel_a_cost_of_sales_is_asked_about_it(
    poc2_earner: MakeEarner,
) -> None:
    """WEC Energy's form: the answer is still 'none', and says so (ADR 0105)."""
    filings = _company(poc2_earner, {COST: 40, UPKEEP: 30}, {WEAR: 10})

    judgement = _judge(filings, _none())

    assert _asked(judgement) == {"no_cost", f"named:{COST}"}


def test_a_carrier_has_no_cost_of_revenue(a_carrier: CompanyFilings) -> None:
    """The salaries of all its staff are the larger part, and are left out (ADR 0103)."""
    judgement = _judge(a_carrier, _none(), reasons={"no_cost": "costs by their nature"})

    assert judgement.kept


def test_a_carriers_purchased_transportation_alone_is_asked_about(
    a_carrier: CompanyFilings,
) -> None:
    """FedEx's gross margin was 75% by that line, beside an operating margin of 6% (ADR 0103)."""
    judgement = _judge(a_carrier, _row(TRANSPORT))

    assert not judgement.kept
    assert _asked(judgement) == {f"other:{TRANSPORT}", f"nature:{SALARIES}", "rest", "small"}


def test_a_small_cost_of_revenue_a_company_prints_is_asked_once_and_kept(
    poc2_earner: MakeEarner,
) -> None:
    """A software company's cost of revenue of 20 beside 50 of research and selling (ADR 0103)."""
    filings = _company(poc2_earner, {COST: 20}, {RESEARCH: 30, SELLING: 20})

    unanswered = _judge(filings, _row(COST))
    answered = _judge(filings, _row(COST), reasons={"small": "its cost of revenue, as printed"})

    assert _asked(unanswered) == {"small"} and not unanswered.kept
    assert answered.kept and _years(answered) == [80]


def test_a_cost_that_is_most_of_what_is_spent_is_not_asked_about(
    poc2_earner: MakeEarner,
) -> None:
    """A retailer's cost of sales of 70 beside 25 of selling costs."""
    filings = _company(poc2_earner, {COST: 70}, {SELLING: 25})

    judgement = _judge(filings, _row(COST))

    assert judgement.kept and not judgement.doubts


def test_a_period_answered_none_is_never_shown_as_a_zero(a_utility: CompanyFilings) -> None:
    """The view of an answer says 'none', where every other figure's says 0."""
    judgement = _judge(a_utility, _none(), reasons={"no_cost": "a utility"})

    shown = judgement_text("cost of revenue", judgement, {}, none_is_zero=False)
    as_any_other = judgement_text("cost of revenue", judgement, {})

    assert "2025-12-31 | none (never a zero)" in shown and "0 (the company has none)" not in shown
    assert "2025-12-31 | 0 (the company has none)" in as_any_other


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    cost=st.integers(min_value=1, max_value=60),
    more=st.integers(min_value=0, max_value=30),
)
def test_the_cost_is_what_stands_above_the_gross_profit_whatever_the_amounts(
    poc2_earner: MakeEarner, cost: int, more: int
) -> None:
    """Whatever the amounts: the revenue less the figure is the gross profit the page prints.

    The cost of sales alone is kept only where the statement takes nothing
    else off above its gross profit, and no answer gives the figure below
    zero.
    """
    # Two lines of one report with one amount are taken for one line under
    # two tags (``same``), whatever the figure: no two real lines are so.
    assume(cost != more)
    filings = _company(poc2_earner, {COST: cost, EXCISE: more}, gross=True)

    whole = _judge(filings, _row(COST, EXCISE))
    alone = _judge(filings, _row(COST))

    assert whole.kept and _years(whole) == [4 * (cost + more)]
    assert alone.kept is (more == 0)
    for judgement in (whole, alone):
        assert all(value is None or value >= 0 for value in _quarters(judgement))


def test_a_conversation_is_mended(
    tmp_path: Path, a_health_insurer: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer names the cost of products alone, and is told of the medical costs.

    The second names both.
    """
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        tags = [COST] if turn == 1 else [COST, MEDICAL]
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
            "reason": "the income statement",
        }
        return Reply("", (ToolCall("call", SUBMIT, answer),), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))
    desk = desk_of(a_health_insurer, (COST_OF_REVENUE,))

    outcome = work_figure(COST_OF_REVENUE, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert f"named:{MEDICAL}" in sent[0]
    assert outcome.judgement is not None and _years(outcome.judgement) == [332]


def test_a_conversation_that_answers_none_is_told_that_it_is_no_zero(
    tmp_path: Path, a_utility: CompanyFilings, scripted: Scripted
) -> None:
    """The first answer gives no reason; what comes back shows 'none', and never a zero."""
    sent: list[str] = []

    def play(opening: str, turn: int, told: str | Sequence[ToolResult]) -> Reply:
        if not isinstance(told, str):
            sent.append(told[0].text)
        reasons = [] if turn == 1 else [{"doubt": "no_cost", "reason": "a utility"}]
        answer: dict[str, object] = {
            "answer": "lines",
            "lines": [{"read": "none", "tags": [], "since": "", "until": ""}],
            "page_amounts": [],
            "not_stated": [],
            "reasons": reasons,
            "reason": "the income statement",
        }
        return Reply("", (ToolCall("call", SUBMIT, answer),), "tool_use", Usage(10, 10, 0, 0))

    ledger = Ledger(tmp_path / "ledger.csv", Decimal(1))
    desk = desk_of(a_utility, (COST_OF_REVENUE,))

    outcome = work_figure(COST_OF_REVENUE, desk, scripted(play), ledger, "trial")

    assert outcome.verdict is Verdict.KEPT and outcome.spent.turns == 2
    assert "none (never a zero)" in sent[0] and "the company has none" not in sent[0]


@pytest.mark.parametrize(
    ("label", "tag", "is_one"),
    [
        # Yum! Brands' three lines and McDonald's one (ADR 0166).
        ("Franchise and property expenses", "us-gaap:FranchisorCosts", True),
        ("Franchise and license expenses", "us-gaap:FranchiseCosts", True),
        (
            "Franchise advertising and other services expense",
            "us-gaap:CooperativeAdvertisingExpense",
            True,
        ),
        ("Franchised restaurants-occupancy expenses", "own:FranchisedOccupancyExpenses", True),
        # What the franchisees pay is a revenue.
        ("Franchise and property revenues", "us-gaap:FranchiseRevenue", False),
        ("Franchise contributions for advertising and other services", "own:Contributions", False),
        # The sale of restaurants to franchisees, and a state's tax, are no
        # expense of a franchise business.
        ("Refranchising (gain) loss", "own:RefranchisingGainLoss", False),
        ("Franchise taxes", "us-gaap:TaxesOther", False),
        # A cost that names no franchise.
        ("Company restaurant expenses", "us-gaap:CostOfGoodsAndServicesSold", False),
    ],
)
def test_an_expense_of_a_franchise_business_is_told_by_its_printed_name(
    label: str, tag: str, is_one: bool
) -> None:
    """ADR 0166: the line the page names after a franchise, where it is an expense."""
    assert is_a_franchise_expense(_line(label, tag)) is is_one


def test_a_franchise_expense_is_one_on_an_income_statement_for_the_whole_company() -> None:
    """A note's line and a part's line are not asked for."""
    label, tag = "Franchise and property expenses", "us-gaap:FranchisorCosts"

    assert not is_a_franchise_expense(_line(label, tag, on_sheet=False))
    assert not is_a_franchise_expense(_line(label, tag, part="own:SegmentAxis=own:EastMember"))
    # A line no page names is not told by its tag.
    assert not is_a_franchise_expense(_line("", tag))
