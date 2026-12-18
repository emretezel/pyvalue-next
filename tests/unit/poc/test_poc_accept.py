"""Tests for ``pyvalue.poc.accept``: whether a row of the agent is kept.

The company is Alpha Corp, made up by hand (``tests/conftest.py``). Alpha
prints its capital expenditure under a standard tag in 2024 and under a tag
of its own in 2025, so the plain mapping finds none for 2025: the case every
test here starts from.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.accept import Change, try_rows, unknown_tags
from pyvalue.poc.cases import Case, cases
from pyvalue.poc.checks import ProblemKind
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import PlainMapping, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pipeline import checked
from pyvalue.statements.figures import Figure

type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000

_REVENUE: str = "us-gaap:Revenues"
_COST: str = "us-gaap:CostOfRevenue"
_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
_OWN_CAPEX: str = "alph:PurchasesOfEquipment"
# A line of the cash-flow statement that is not capital expenditure, and is
# negative: proceeds, tagged as a payment.
_PROCEEDS: str = "alph:PaymentsNetOfProceeds"
_DEPRECIATION: str = "us-gaap:Depreciation"
_AMORTIZATION: str = "us-gaap:AmortizationOfIntangibleAssets"

_CAPEX_FIGURE = Figure.CAPITAL_EXPENDITURE
_FROM_2025 = date(2025, 1, 1)


@pytest.fixture
def alpha(poc_year: PocYear, poc_filings: PocFilings) -> CompanyFilings:
    """Return Alpha with two years: its capital expenditure under a new tag in the second."""
    return poc_filings(
        [
            *poc_year(
                2024,
                {
                    _REVENUE: (100, 200, 300, 400),
                    _COST: (60, 120, 180, 240),
                    _CAPEX: (5, 10, 15, 20),
                },
            ),
            *poc_year(
                2025,
                {
                    _REVENUE: (100, 200, 300, 400),
                    _COST: (60, 120, 180, 240),
                    _OWN_CAPEX: (6, 12, 18, 24),
                    _PROCEEDS: (-1, -2, -3, -4),
                },
            ),
        ]
    )


def _case(filings: CompanyFilings, mapping: PlainMapping, figure: Figure) -> Case:
    """Return the case of one figure, as the check raises it."""
    found = cases(filings.company, checked(filings, mapping).problems)
    return next(case for case in found if case.figure is figure)


def _own_tag(since: date | None = _FROM_2025) -> AgentRow:
    """The right answer: from 2025 the company's own tag is its capital expenditure."""
    return AgentRow(_CAPEX_FIGURE, RowKind.READ_AS, (Term(_OWN_CAPEX, 1),), since)


def test_the_case_is_an_absent_year_and_no_trailing_twelve_months(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """What the agent is asked: capital expenditure has no amount from 2025."""
    case = _case(alpha, poc_mapping, _CAPEX_FIGURE)

    assert [(problem.kind, problem.last_day) for problem in case.problems] == [
        (ProblemKind.NO_TRAILING, date(2025, 12, 31)),
        (ProblemKind.ABSENT, date(2025, 12, 31)),
    ]


def test_a_row_that_mends_the_case_and_harms_nothing_is_kept(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """Nobody approves it: the check does."""
    case = _case(alpha, poc_mapping, _CAPEX_FIGURE)

    trial = try_rows(alpha, poc_mapping, (), case, [_own_tag()])

    assert trial.kept
    assert trial.refusals == ()
    assert {problem.key for problem in trial.difference.gone} == {
        problem.key for problem in case.problems
    }
    assert trial.difference.new == ()
    assert trial.changes == (
        Change(_CAPEX_FIGURE, "fiscal year", date(2025, 12, 31), None, 24 * _M),
        Change(_CAPEX_FIGURE, "newest period", date(2025, 12, 31), None, 24 * _M),
    )
    assert trial.after is not None


def test_a_tag_that_is_in_no_report_of_the_company_is_refused_before_anything_is_loaded(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """A tag the agent remembers from another company: an answer rests on the filings."""
    case = _case(alpha, poc_mapping, _CAPEX_FIGURE)
    row = AgentRow(
        _CAPEX_FIGURE, RowKind.READ_AS, (Term("us-gaap:PaymentsToAcquireProductiveAssets", 1),)
    )

    trial = try_rows(alpha, poc_mapping, (), case, [row])

    assert not trial.kept
    assert trial.refusals == (
        "us-gaap:PaymentsToAcquireProductiveAssets has no amount for the company as a whole "
        "in any report of Alpha",
    )
    assert trial.after is None
    assert unknown_tags(alpha, [_own_tag()]) == ()
    # A company's own tag is known under any prefix.
    assert (
        unknown_tags(
            alpha, [AgentRow(_CAPEX_FIGURE, RowKind.READ_AS, (Term("al:PurchasesOfEquipment", 1),))]
        )
        == ()
    )


def test_a_row_that_leaves_the_cases_problems_there_is_refused(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """A row for another figure that changes nothing about the case."""
    case = _case(alpha, poc_mapping, _CAPEX_FIGURE)
    row = AgentRow(Figure.REVENUE, RowKind.AS_LOADED)

    trial = try_rows(alpha, poc_mapping, (), case, [row])

    assert not trial.kept
    assert trial.refusals == (
        "still there: capital_expenditure no_trailing_twelve_months for the period to 2025-12-31",
        "still there: capital_expenditure absent for the period to 2025-12-31",
    )


def test_a_row_that_brings_a_new_problem_is_refused(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """The wrong line: negative amounts, which capital expenditure cannot be."""
    case = _case(alpha, poc_mapping, _CAPEX_FIGURE)
    row = AgentRow(_CAPEX_FIGURE, RowKind.READ_AS, (Term(_PROCEEDS, 1),), _FROM_2025)

    trial = try_rows(alpha, poc_mapping, (), case, [row])

    assert not trial.kept
    assert any(
        reason.startswith("new: capital_expenditure impossible") for reason in trial.refusals
    )
    assert any(reason.startswith("still there: capital_expenditure") for reason in trial.refusals)


def test_a_row_that_loses_an_amount_that_was_there_is_refused_and_says_which(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """Without its first day the row takes 2024 too, where the company used the standard tag."""
    case = _case(alpha, poc_mapping, _CAPEX_FIGURE)

    trial = try_rows(alpha, poc_mapping, (), case, [_own_tag(since=None)])

    assert not trial.kept
    assert trial.refusals == (
        "new: capital_expenditure absent for the period to 2024-12-31",
        "lost: capital_expenditure of 20000000 for the fiscal year to 2024-12-31; an amount may "
        "go only where a row says the figure is not printed for that period",
    )


def test_not_printed_takes_a_worked_out_figure_with_it_only_where_the_answer_says_so(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """A cost of revenue that is the cost of equipment: gross profit goes, and has to be named."""
    # A case with no problem of its own, to judge the loss alone.
    case = Case(alpha.company, Figure.COST_OF_REVENUE, (), ())
    cost = AgentRow(Figure.COST_OF_REVENUE, RowKind.NOT_PRINTED)
    gross = AgentRow(Figure.GROSS_PROFIT, RowKind.NOT_PRINTED)

    alone = try_rows(alpha, poc_mapping, (), case, [cost])
    together = try_rows(alpha, poc_mapping, (), case, [cost, gross])

    assert not alone.kept
    assert any(reason.startswith("lost: gross_profit of 160000000") for reason in alone.refusals)
    assert not any(reason.startswith("lost: cost_of_revenue") for reason in alone.refusals)
    # With both rows gross profit is settled as not printed, and nothing is new.
    assert together.kept
    assert {change.figure for change in together.changes} == {
        Figure.COST_OF_REVENUE,
        Figure.GROSS_PROFIT,
    }


def test_right_as_loaded_settles_a_doubt_and_not_an_absent_figure(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Depreciation read from a note: the agent looked, and it is right. Nothing to check it by."""
    flows = {_REVENUE: (100, 200, 300, 400), _CAPEX: (5, 10, 15, 20)}
    in_notes = {_DEPRECIATION: (3, 6, 9, 12), _AMORTIZATION: (1, 2, 3, 4)}
    filings = poc_filings(poc_year(2025, flows, notes=in_notes))
    doubt = _case(filings, poc_mapping, Figure.DEPRECIATION_AMORTIZATION)
    looked = AgentRow(Figure.DEPRECIATION_AMORTIZATION, RowKind.AS_LOADED)

    assert [problem.kind for problem in doubt.problems] == [ProblemKind.OFF_STATEMENT]
    assert try_rows(filings, poc_mapping, (), doubt, [looked]).kept
    # Operating cash flow is absent: saying "right as loaded" does not make it be there.
    absent = _case(filings, poc_mapping, Figure.OPERATING_CASH_FLOW)
    refused = try_rows(
        filings, poc_mapping, (), absent, [AgentRow(Figure.OPERATING_CASH_FLOW, RowKind.AS_LOADED)]
    )
    assert not refused.kept


def test_a_row_is_tried_on_top_of_the_rows_already_kept(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """The second case of a company starts from what the first left."""
    kept = [_own_tag()]
    before = checked(alpha, poc_mapping, kept)
    case = Case(alpha.company, Figure.REVENUE, (), ())

    trial = try_rows(
        alpha, poc_mapping, kept, case, [AgentRow(Figure.REVENUE, RowKind.AS_LOADED)], before
    )

    assert trial.kept
    assert trial.changes == ()
    assert trial.after is not None
    assert trial.after.loaded == before.loaded


# Every row an agent could write for Alpha's capital expenditure and its cost
# of revenue: any kind, any of the lines of its cash-flow statement with
# either sign, from the first year or from 2025.
_ROWS = st.builds(
    lambda figure, kind, tags, since: AgentRow(
        figure, kind, tuple(tags) if kind is RowKind.READ_AS else (), since
    ),
    st.sampled_from([_CAPEX_FIGURE, Figure.COST_OF_REVENUE, Figure.GROSS_PROFIT]),
    st.sampled_from(list(RowKind)),
    st.lists(
        st.builds(
            Term, st.sampled_from([_CAPEX, _OWN_CAPEX, _PROCEEDS, _COST]), st.sampled_from([1, -1])
        ),
        min_size=1,
        max_size=2,
        unique_by=lambda term: term.tag,
    ),
    st.sampled_from([None, _FROM_2025]),
)


@settings(max_examples=120, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(proposed=st.lists(_ROWS, min_size=1, max_size=3))
def test_a_row_that_makes_anything_worse_is_never_kept(
    alpha: CompanyFilings, poc_mapping: PlainMapping, proposed: list[AgentRow]
) -> None:
    """Whatever the agent writes: a kept answer mends the case, adds no problem, loses no amount."""
    case = _case(alpha, poc_mapping, _CAPEX_FIGURE)
    before = checked(alpha, poc_mapping)

    trial = try_rows(alpha, poc_mapping, (), case, proposed, before)

    if not trial.kept:
        assert trial.refusals
        return
    assert trial.after is not None
    now = {problem.key for problem in trial.after.problems}
    was = {problem.key for problem in before.problems}
    # The case is mended.
    assert not {problem.key for problem in case.problems} & now
    # No problem the agent would be asked about is new.
    assert not [p for p in trial.after.problems if p.asked and p.key not in was]
    # Every amount that went is one a row of the answer says is not printed.
    for change in trial.changes:
        if change.after is None:
            assert any(
                row.figure is change.figure
                and row.kind is RowKind.NOT_PRINTED
                and row.covers(change.last_day)
                for row in proposed
            )


# --- A line the reports give only by a breakdown (ADR 0070) -------------------------------------

_MACHINES: str = "srt:ConsolidationItemsAxis=alph:MachinesMember"
_FINANCE: str = "srt:ConsolidationItemsAxis=alph:FinanceMember"


@pytest.fixture
def by_business(poc_year: PocYear, poc_filings: PocFilings) -> CompanyFilings:
    """Return Alpha with its capital expenditure stated only by business from 2025."""
    return poc_filings(
        [
            *poc_year(2024, {_REVENUE: (100, 200, 300, 400), _CAPEX: (5, 10, 15, 20)}),
            *poc_year(
                2025,
                {_REVENUE: (100, 200, 300, 400)},
                parts={(_CAPEX, _MACHINES): (4, 8, 12, 16), (_CAPEX, _FINANCE): (2, 4, 6, 8)},
            ),
        ]
    )


def test_a_row_that_reads_a_line_by_its_parts_is_kept(
    by_business: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """The two businesses together are the company's capital expenditure."""
    case = _case(by_business, poc_mapping, _CAPEX_FIGURE)
    row = AgentRow(
        _CAPEX_FIGURE,
        RowKind.READ_AS,
        (Term(_CAPEX, 1, _MACHINES), Term(_CAPEX, 1, _FINANCE)),
        _FROM_2025,
    )

    trial = try_rows(by_business, poc_mapping, (), case, [row])

    assert trial.kept
    assert trial.changes == (
        Change(_CAPEX_FIGURE, "fiscal year", date(2025, 12, 31), None, 24 * _M),
        Change(_CAPEX_FIGURE, "newest period", date(2025, 12, 31), None, 24 * _M),
    )


def test_a_part_no_report_states_is_refused_before_anything_is_loaded(
    by_business: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """A part the agent made up, or one of another tag, is told back by its name."""
    case = _case(by_business, poc_mapping, _CAPEX_FIGURE)
    made_up = "srt:ConsolidationItemsAxis=alph:ShipsMember"
    row = AgentRow(
        _CAPEX_FIGURE,
        RowKind.READ_AS,
        (Term(_CAPEX, 1, _MACHINES), Term(_CAPEX, 1, made_up), Term(_REVENUE, 1, _FINANCE)),
        _FROM_2025,
    )

    trial = try_rows(by_business, poc_mapping, (), case, [row])

    assert not trial.kept
    assert trial.refusals == (
        f"{_CAPEX} has no amount for the part {made_up} in any report of Alpha",
        f"{_REVENUE} has no amount for the part {_FINANCE} in any report of Alpha",
    )
    assert trial.after is None
    assert unknown_tags(by_business, [row]) == row.terms[1:]
