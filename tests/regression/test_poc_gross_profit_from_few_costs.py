"""A gross profit made with one or two lines of a company's costs passed gate 3 (2026-12-23).

After the gates open at the US companies were cleared, a look at every
company's two margins found four with a gross margin of 75% to 89% beside an
operating margin of 3% to 10%. Gate 3 asks for a gross margin of 35% and
passed all four. Nothing had raised them: the figure was there, on its
statement and steady. Each test here is one of the shapes, with the company
it was found at and its amounts in billions, made small:

- **UnitedHealth, Elevance.** A health insurer prints its medical costs on
  one line and the cost of the drugs its pharmacy sells on another. The
  plain mapping read the second and stopped. Cost of revenue is both
  (ADR 0102).
- **Cigna, to 2018.** Three lines: health care costs, other benefit
  expenses, and the pharmacy's cost of goods sold.
- **FedEx.** It lists salaries, purchased transportation, fuel and rentals,
  and its reports of 2017 to 2019 tag purchased transportation as a cost of
  goods and services sold. The plain mapping read that tag, rightly by its
  rows. A gross profit made with under 30% of the operating costs, where no
  line states it, is a doubt (ADR 0103), and "not printed" is the answer: the
  gates then read the operating margin (ADR 0083).
- **XPO.** A row of the agent built its cost from three lines of a list. A
  row that does so is now refused, until the answer says "right as loaded"
  or "not printed".

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

import pytest

from pyvalue.poc.accept import try_rows
from pyvalue.poc.cases import GateState, cases, scorecard
from pyvalue.poc.checks import Problem, ProblemKind, check
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Loaded, load
from pyvalue.poc.mapping import PlainMapping, Term, packaged_plain_mapping
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pipeline import checked
from pyvalue.statements.figures import Figure

type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_REVENUE: str = "us-gaap:Revenues"
_OPERATING: str = "us-gaap:OperatingIncomeLoss"
# The lines of a health insurer.
_MEDICAL_COSTS: str = "us-gaap:PolicyholderBenefitsAndClaimsIncurredNet"
_HEALTH_CARE_COSTS: str = "us-gaap:PolicyholderBenefitsAndClaimsIncurredHealthCare"
_OTHER_BENEFITS: str = "us-gaap:PolicyholderBenefitsAndClaimsIncurredOther"
_PRODUCTS_SOLD: str = "us-gaap:CostOfGoodsAndServicesSold"
_GOODS_SOLD: str = "us-gaap:CostOfGoodsSold"
# The lines of a carrier, by their nature. FedEx tagged the second as a cost
# of goods and services sold; XPO's are its own.
_SALARIES: str = "us-gaap:LaborAndRelatedExpense"
_FUEL: str = "us-gaap:FuelCosts"
_OWN_TRANSPORTATION: str = "alph:PurchasedTransportation"

# UnitedHealth in 2025, to date by quarter: revenue of 448, medical costs of
# 314, products sold for 51, and 19 left on the operating line.
_INSURER: Mapping[str, tuple[int, int, int, int]] = {
    _REVENUE: (112, 224, 336, 448),
    _MEDICAL_COSTS: (78, 157, 235, 314),
    _PRODUCTS_SOLD: (12, 25, 38, 51),
    _OPERATING: (5, 10, 14, 19),
}

# FedEx, made small: revenue of 400, of which 376 is spent to operate, and
# purchased transportation of 100 under the cost-of-sales tag.
_CARRIER: Mapping[str, tuple[int, int, int, int]] = {
    _REVENUE: (100, 200, 300, 400),
    _SALARIES: (45, 90, 135, 180),
    _PRODUCTS_SOLD: (25, 50, 75, 100),
    _FUEL: (24, 48, 72, 96),
    _OPERATING: (6, 12, 18, 24),
}


def _state(
    filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow] = ()
) -> tuple[Loaded, tuple[Problem, ...], dict[str, GateState]]:
    """Load and check a company, and return its figures, its problems and its gates by name."""
    loaded = load(filings, mapping, rows)
    problems = check(filings, loaded, mapping, rows)
    gates = {state.gate.key: state for state in scorecard(loaded, problems, rows)}
    return loaded, problems, gates


def _amount(loaded: Loaded, figure: Figure, year: int) -> int | None:
    """A figure's amount for a calendar year, in millions; None where it has none."""
    for each in loaded.closed:
        if each.last_day == date(year, 12, 31):
            amount = loaded.in_year(figure, each)
            return None if amount is None else amount.value // _M
    return None


def _of(problems: Sequence[Problem], figure: Figure, kind: ProblemKind) -> list[date]:
    """The last days of the periods a figure has a problem of one kind for."""
    return [
        problem.last_day
        for problem in problems
        if problem.figure is figure and problem.kind is kind
    ]


def _without_benefits(mapping: PlainMapping) -> PlainMapping:
    """The plain mapping as it was before ADR 0102: no way reads a benefit expense."""
    return {
        figure: tuple(
            reading
            for reading in readings
            if not any("PolicyholderBenefits" in term.tag for term in reading.terms)
        )
        for figure, readings in mapping.items()
    }


# --- A benefit expense is a cost of revenue (ADR 0102) ------------------------------------------


@pytest.mark.regression
def test_a_health_insurers_cost_of_revenue_is_its_medical_costs_and_its_products_sold(
    poc_year: PocYear, poc_filings: PocFilings
) -> None:
    """UnitedHealth: a gross margin of 19%, where the cost of products alone gave 89%."""
    filings = poc_filings(
        [each for year in (2023, 2024, 2025) for each in poc_year(year, _INSURER)]
    )
    mapping = packaged_plain_mapping()

    loaded, problems, _ = _state(filings, mapping)

    assert _amount(loaded, Figure.COST_OF_REVENUE, 2025) == 314 + 51
    assert _amount(loaded, Figure.GROSS_PROFIT, 2025) == 448 - 314 - 51
    assert _of(problems, Figure.GROSS_PROFIT, ProblemKind.SMALL_COST) == []

    # As it was: the cost of products sold alone, 51 of the 429 spent. The
    # check now raises that, where the mapping does not mend it (ADR 0103).
    before, raised, _ = _state(filings, _without_benefits(mapping))
    assert _amount(before, Figure.COST_OF_REVENUE, 2025) == 51
    assert _amount(before, Figure.GROSS_PROFIT, 2025) == 397
    assert _of(raised, Figure.GROSS_PROFIT, ProblemKind.SMALL_COST) == [
        date(2023, 12, 31),
        date(2024, 12, 31),
        date(2025, 12, 31),
    ]


@pytest.mark.regression
def test_three_lines_of_an_insurer_are_read_together(
    poc_year: PocYear, poc_filings: PocFilings
) -> None:
    """Cigna to 2018: health care costs, other benefit expenses and the pharmacy's cost."""
    flows = {
        _REVENUE: (10, 21, 31, 42),
        _HEALTH_CARE_COSTS: (5, 10, 15, 20),
        _OTHER_BENEFITS: (1, 2, 4, 5),
        _GOODS_SOLD: (1, 1, 2, 3),
        _OPERATING: (1, 2, 3, 4),
    }
    filings = poc_filings([each for year in (2016, 2017, 2018) for each in poc_year(year, flows)])

    loaded, _, _ = _state(filings, packaged_plain_mapping())

    assert _amount(loaded, Figure.COST_OF_REVENUE, 2018) == 20 + 5 + 3
    assert _amount(loaded, Figure.GROSS_PROFIT, 2018) == 14


@pytest.mark.regression
def test_a_benefit_expense_alone_is_left_to_the_agent(
    poc_year: PocYear, poc_filings: PocFilings
) -> None:
    """Humana prints no cost-of-sales line: the plain load gives no cost, and the agent is asked."""
    flows = {tag: amounts for tag, amounts in _INSURER.items() if tag != _PRODUCTS_SOLD}
    filings = poc_filings([each for year in (2023, 2024, 2025) for each in poc_year(year, flows)])

    loaded, problems, _ = _state(filings, packaged_plain_mapping())

    assert _amount(loaded, Figure.COST_OF_REVENUE, 2025) is None
    assert date(2025, 12, 31) in _of(problems, Figure.GROSS_PROFIT, ProblemKind.ABSENT)


@pytest.mark.regression
def test_a_benefit_expense_taken_from_a_note_is_a_doubt(
    poc_year: PocYear, poc_filings: PocFilings
) -> None:
    """The statement has the cost line alone: a note's benefits are added, and the agent asked."""
    flows = {tag: amounts for tag, amounts in _INSURER.items() if tag != _MEDICAL_COSTS}
    reports = [
        each
        for year in (2023, 2024, 2025)
        for each in poc_year(year, flows, notes={_MEDICAL_COSTS: _INSURER[_MEDICAL_COSTS]})
    ]
    filings = poc_filings(reports)

    loaded, problems, _ = _state(filings, packaged_plain_mapping())

    assert _amount(loaded, Figure.COST_OF_REVENUE, 2025) == 314 + 51
    assert date(2025, 12, 31) in _of(problems, Figure.COST_OF_REVENUE, ProblemKind.OFF_STATEMENT)


# --- A gross profit made with a small part of the costs is a doubt (ADR 0103) ---------------------


@pytest.fixture
def carrier(poc_year: PocYear, poc_filings: PocFilings) -> CompanyFilings:
    """Return ten years of a carrier whose purchased transportation is tagged as a cost of sales."""
    return poc_filings([each for year in range(2016, 2026) for each in poc_year(year, _CARRIER)])


@pytest.mark.regression
def test_one_line_of_a_carriers_costs_read_as_its_cost_of_revenue_is_a_doubt(
    carrier: CompanyFilings,
) -> None:
    """FedEx: a gross margin of 75% beside an operating margin of 6% no longer passes unasked."""
    mapping = packaged_plain_mapping()

    loaded, problems, gates = _state(carrier, mapping)

    # The mapping reads the tag, as its rows say: 100 of the 376 spent.
    assert _amount(loaded, Figure.GROSS_PROFIT, 2025) == 300
    assert _of(problems, Figure.GROSS_PROFIT, ProblemKind.SMALL_COST) == [
        date(year, 12, 31) for year in range(2016, 2026)
    ]
    assert gates["gross_margin"].why == "gross_profit is small_cost for the period to 2025-12-31"
    assert not gates["gross_margin_steadiness"].ready


@pytest.mark.regression
def test_not_printed_answers_a_carriers_small_cost_and_the_gates_read_the_operating_margin(
    carrier: CompanyFilings,
) -> None:
    """The answer for costs listed by their nature: no gross profit, for every period."""
    answered = [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)]

    loaded, problems, gates = _state(carrier, packaged_plain_mapping(), answered)

    assert _amount(loaded, Figure.GROSS_PROFIT, 2025) is None
    assert not [problem for problem in problems if problem.figure is Figure.GROSS_PROFIT]
    assert gates["gross_margin"].ready
    assert gates["gross_margin_steadiness"].ready


@pytest.mark.regression
def test_right_as_loaded_answers_a_small_cost_that_is_the_companys_own_cost_of_revenue(
    carrier: CompanyFilings,
) -> None:
    """A software company's answer: the line is its cost of revenue, and the gross margin stays."""
    answered = [AgentRow(Figure.GROSS_PROFIT, RowKind.AS_LOADED)]

    loaded, problems, gates = _state(carrier, packaged_plain_mapping(), answered)

    assert _amount(loaded, Figure.GROSS_PROFIT, 2025) == 300
    assert _of(problems, Figure.GROSS_PROFIT, ProblemKind.SMALL_COST) == []
    assert gates["gross_margin"].ready
    assert gates["gross_margin_steadiness"].ready


@pytest.mark.regression
def test_a_row_that_builds_a_gross_profit_from_one_line_of_a_list_is_refused(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """XPO: the agent's row made the figure the check now doubts; "not printed" is kept."""
    flows = {
        _REVENUE: (100, 200, 300, 400),
        _SALARIES: (45, 90, 135, 180),
        _OWN_TRANSPORTATION: (25, 50, 75, 100),
        _FUEL: (24, 48, 72, 96),
        _OPERATING: (6, 12, 18, 24),
    }
    filings = poc_filings([each for year in (2023, 2024, 2025) for each in poc_year(year, flows)])
    found = cases(filings.company, checked(filings, poc_mapping).problems)
    # No tag of the mapping is on the statement: gross profit is absent.
    case = next(each for each in found if each.figure is Figure.GROSS_PROFIT)
    one_line = AgentRow(
        Figure.GROSS_PROFIT,
        RowKind.READ_ALL,
        (Term(_REVENUE, 1), Term(_OWN_TRANSPORTATION, -1)),
    )

    built = try_rows(filings, poc_mapping, (), case, [one_line])

    assert not built.kept
    assert any(reason.startswith("new: gross_profit small_cost") for reason in built.refusals)

    answered = try_rows(
        filings, poc_mapping, (), case, [AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)]
    )
    assert answered.kept
