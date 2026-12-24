"""Tests for ``pyvalue.poc.accept``: whether a row of the agent is kept.

The company is Alpha Corp, made up by hand (``tests/conftest.py``). Alpha
prints its capital expenditure under a standard tag in 2024 and under a tag
of its own in 2025, so the plain mapping finds none for 2025: the case every
test here starts from.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.accept import Change, page_refusals, try_rows, unknown_tags
from pyvalue.poc.cases import Case, cases
from pyvalue.poc.checks import ProblemKind
from pyvalue.poc.filings import CompanyFilings, Report, pages_only_report
from pyvalue.poc.mapping import PlainMapping, Reading, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, Scale
from pyvalue.poc.pages import Pages
from pyvalue.poc.pipeline import checked
from pyvalue.poc.section import PrintedSection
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


def test_quarters_missing_settles_the_twelve_months_and_not_an_absent_year(
    alpha: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """The answer for a line printed once a year: kept beside the row that mends the year."""
    case = _case(alpha, poc_mapping, _CAPEX_FIGURE)
    newest = date(2025, 12, 31)
    missing = AgentRow(_CAPEX_FIGURE, RowKind.QUARTERS_MISSING, (), newest, newest)

    alone = try_rows(alpha, poc_mapping, (), case, [missing])

    # The year 2025 is still absent: the answer says nothing about a year.
    assert not alone.kept
    assert alone.refusals == (
        "still there: capital_expenditure absent for the period to 2025-12-31",
    )
    assert alone.changes == ()
    # With the row that reads the year, nothing is left of the case.
    assert try_rows(alpha, poc_mapping, (), case, [_own_tag(), missing]).kept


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
        figure,
        kind,
        tuple(tags) if kind in (RowKind.READ_AS, RowKind.READ_ALL) else (),
        since,
        # A row that says quarters are missing names its last day (ADR 0092).
        date(2025, 12, 31) if kind is RowKind.QUARTERS_MISSING else None,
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


# --- A figure read from a report's page (ADR 0070) ----------------------------------------------

# The yearly report of 2025 that ``poc_year`` makes, and its third quarterly one.
_YEARLY: str = "0001001001-26-010100"
_THIRD_QUARTER: str = "0001001001-25-100100"
_YEAR_2025 = (date(2025, 1, 1), date(2025, 12, 31))
# Two of the sample pages (``tests/fixtures/pages``): an annual report without
# tags, and a report tagged inside its page.
_OLD_PAGE: str = "annual-report-2015.htm"
_TAGGED_PAGE: str = "alph-20251231.htm"


@pytest.fixture
def unprinted(poc_year: PocYear, poc_filings: PocFilings, saved_pages: Path) -> CompanyFilings:
    """Return Alpha with no cost of revenue in its tagged data, and pages for its yearly report."""
    reports = poc_year(2025, {_REVENUE: (250, 500, 750, 1000)})
    reports[-1] = replace(reports[-1], path=saved_pages)
    return poc_filings(reports)


def _from_page(
    *numbers: PrintedNumber,
    figure: Figure = Figure.COST_OF_REVENUE,
    filing: str = _YEARLY,
    period: tuple[date | None, date] = _YEAR_2025,
) -> PageAmount:
    """A page amount in millions."""
    return PageAmount(figure, filing, period[0], period[1], numbers, Scale.MILLIONS)


_EQUIPMENT_AND_OTHER = (
    PrintedNumber(_OLD_PAGE, 7, "190", 1),
    PrintedNumber(_OLD_PAGE, 8, "350", 1),
)


def test_a_page_amount_that_mends_the_case_is_kept(
    unprinted: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """No tag gives the cost of revenue; two lines of the page do, and code adds them."""
    case = _case(unprinted, poc_mapping, Figure.GROSS_PROFIT)

    trial = try_rows(
        unprinted, poc_mapping, (), case, [], proposed_amounts=[_from_page(*_EQUIPMENT_AND_OTHER)]
    )

    assert trial.kept
    assert trial.refusals == ()
    assert Change(Figure.COST_OF_REVENUE, "fiscal year", date(2025, 12, 31), None, 540 * _M) in (
        trial.changes
    )
    assert Change(Figure.GROSS_PROFIT, "fiscal year", date(2025, 12, 31), None, 460 * _M) in (
        trial.changes
    )
    assert {problem.key for problem in case.problems} <= {
        problem.key for problem in trial.difference.gone
    }


def test_a_number_without_a_tag_is_quoted_from_a_page_that_tags_others(
    unprinted: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """The column of 2024 of the tagged page has no tags: its numbers can be quoted."""
    case = _case(unprinted, poc_mapping, Figure.GROSS_PROFIT)
    amount = _from_page(
        PrintedNumber(_TAGGED_PAGE, 6, "380", 1), PrintedNumber(_TAGGED_PAGE, 7, "190", 1)
    )

    trial = try_rows(unprinted, poc_mapping, (), case, [], proposed_amounts=[amount])

    assert trial.kept


@pytest.mark.parametrize(
    ("amount", "reason"),
    [
        (
            _from_page(PrintedNumber(_OLD_PAGE, 7, "191", 1)),
            f"cost_of_revenue of {_YEARLY} for 2025-01-01 to 2025-12-31: line 7 of {_OLD_PAGE}: "
            "'191' does not stand in the line as a number of its own",
        ),
        (
            _from_page(PrintedNumber(_OLD_PAGE, 9, "41", -1), figure=Figure.INTEREST_EXPENSE),
            f"line 9 of {_OLD_PAGE}: the line prints (41): quote the number with its brackets",
        ),
        (
            _from_page(PrintedNumber(_TAGGED_PAGE, 7, "200", 1)),
            f"line 7 of {_TAGGED_PAGE} tags this number as us-gaap:OtherCostOfOperatingRevenue: "
            "name the tag in a row",
        ),
        (
            _from_page(PrintedNumber(_TAGGED_PAGE, 6, "400", 1)),
            "tags this number as us-gaap:CostOfGoodsAndServicesSold for the part "
            "srt:ProductOrServiceAxis=us-gaap:ProductMember",
        ),
        (
            _from_page(PrintedNumber("ex99.htm", 7, "190", 1)),
            f"The report {_YEARLY} has no saved page named 'ex99.htm'",
        ),
        (
            _from_page(PrintedNumber(_OLD_PAGE, 99, "190", 1)),
            f"the page {_OLD_PAGE} has the lines 1 to 15, and no 99",
        ),
        (
            _from_page(*_EQUIPMENT_AND_OTHER, filing="0009999999-26-000001"),
            "Alpha has no report with the filing number 0009999999-26-000001",
        ),
        (
            _from_page(*_EQUIPMENT_AND_OTHER, period=(date(2024, 1, 1), date(2024, 12, 31))),
            "the report's statements show no such period; they show: 2025-01-01 to 2025-12-31",
        ),
        (
            _from_page(PrintedNumber(_OLD_PAGE, 5, "$800", 1), figure=Figure.REVENUE),
            "the tagged data gives 1,000,000,000 for it; a number from a page is only for a "
            "report and period the tagged data gives nothing for",
        ),
        (
            _from_page(
                *_EQUIPMENT_AND_OTHER,
                filing=_THIRD_QUARTER,
                period=(date(2025, 1, 1), date(2025, 9, 30)),
            ),
            f"No page is saved for the report {_THIRD_QUARTER}",
        ),
    ],
)
def test_a_page_amount_that_is_not_where_the_answer_says_is_refused(
    unprinted: CompanyFilings, poc_mapping: PlainMapping, amount: PageAmount, reason: str
) -> None:
    """Each before anything is loaded, with the reason in words the model can act on."""
    case = _case(unprinted, poc_mapping, Figure.GROSS_PROFIT)

    trial = try_rows(unprinted, poc_mapping, (), case, [], proposed_amounts=[amount])

    assert not trial.kept
    assert trial.after is None
    assert len(trial.refusals) == 1
    assert reason in trial.refusals[0]


def test_a_row_of_a_table_called_net_is_not_quoted_as_an_interest_line(
    unprinted: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """Strategy's 2025: "Total interest expense, net" was quoted as its interest expense.

    The old page prints a row "Other income (expense) - net" with a 12 in
    it. Quoted as interest income it is refused, whatever else holds; as the
    non-operating line, which is a net line by its meaning, it is not.
    """
    lines = Pages().lines(unprinted.reports[-1], _OLD_PAGE)
    line = next(
        number
        for number, each in enumerate(lines, start=1)
        if each.text.startswith("Other income (expense)")
    )
    case = _case(unprinted, poc_mapping, Figure.GROSS_PROFIT)

    def refusals(figure: Figure) -> tuple[str, ...]:
        quoted = _from_page(PrintedNumber(_OLD_PAGE, line, "12", 1), figure=figure)
        return try_rows(unprinted, poc_mapping, (), case, [], proposed_amounts=[quoted]).refusals

    (reason,) = refusals(Figure.INTEREST_INCOME)
    assert "a net line is not interest_income" in reason
    assert "it is net_interest_expense, and this figure is not printed" in reason
    # Quoted as the non-operating line the number is taken: what is refused
    # then is only that the answer does not mend the case it was given for.
    assert not [each for each in refusals(Figure.NONOPERATING_INCOME) if "net line" in each]


def test_a_row_that_reads_the_net_interest_tag_as_interest_expense_is_refused(
    unprinted: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """Ferguson: "Interest expense, net" under the net tag, read with a minus as interest expense.

    The plain mapping names the tag for net interest expense, so a row that
    reads it alone for interest expense or interest income gives a net line
    as one of its two sides. A row for the net figure itself is not refused
    for it.
    """
    net = "us-gaap:InterestIncomeExpenseNet"
    mapping = {**poc_mapping, Figure.NET_INTEREST_EXPENSE: (Reading((Term(net, -1),)),)}
    case = _case(unprinted, mapping, Figure.GROSS_PROFIT)

    def refusals(figure: Figure) -> list[str]:
        row = AgentRow(figure, RowKind.READ_AS, (Term(net, -1),))
        trial = try_rows(unprinted, mapping, (), case, [row])
        return [each for each in trial.refusals if "net interest line" in each]

    (reason,) = refusals(Figure.INTEREST_EXPENSE)
    assert f"reads {net}, which is the company's net interest line" in reason
    assert len(refusals(Figure.INTEREST_INCOME)) == 1
    assert refusals(Figure.NET_INTEREST_EXPENSE) == []


def test_a_row_for_debt_held_for_sale_holds_for_the_days_named_and_no_other(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """EQT: asked about the end of 2017, the agent also changed the debt "from 2018".

    Its second row added a credit facility that the debt of six later years
    already held. A row for this doubt is for the day the doubt names: the
    lines of a note on a business held for sale belong to that day. "Right
    as loaded" names no day and is not refused for it.
    """
    short, long = "us-gaap:DebtCurrent", "us-gaap:LongTermDebtNoncurrent"
    held = "us-gaap:LiabilitiesOfDisposalGroupIncludingDiscontinuedOperationCurrent"
    day = date(2025, 12, 31)
    filings = poc_filings(
        poc_year(
            2025,
            {_REVENUE: (100, 200, 300, 400)},
            balance={short: (50,) * 4, long: (200,) * 4, held: (60,) * 4},
        )
    )
    case = _case(filings, poc_mapping, Figure.TOTAL_DEBT)
    assert {problem.kind for problem in case.problems} == {ProblemKind.DEBT_HELD_FOR_SALE}
    lines = (Term(short, 1), Term(long, 1))

    def refused(row: AgentRow) -> list[str]:
        trial = try_rows(filings, poc_mapping, (), case, [row])
        return [each for each in trial.refusals if "days the doubt does not name" in each]

    onwards = AgentRow(Figure.TOTAL_DEBT, RowKind.READ_ALL, lines, day)
    (reason,) = refused(onwards)
    assert reason.startswith("the row of total_debt holds for days the doubt does not name")
    assert len(refused(AgentRow(Figure.TOTAL_DEBT, RowKind.READ_ALL, lines))) == 1

    that_day = AgentRow(Figure.TOTAL_DEBT, RowKind.READ_ALL, lines, day, day)
    assert refused(that_day) == []
    assert try_rows(filings, poc_mapping, (), case, [that_day]).kept
    assert refused(AgentRow(Figure.TOTAL_DEBT, RowKind.AS_LOADED)) == []


def test_a_balance_is_quoted_for_a_day_beside_the_balance_sheet(
    unprinted: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """The last day of a year the report's income statement shows, and its balance sheet not.

    A company's first yearly report prints such a balance among its selected
    data of five years, or in its statement of equity (ADR 0097).
    """
    case = _case(unprinted, poc_mapping, Figure.GROSS_PROFIT)
    last_day = date(2025, 12, 31)
    debt = _from_page(
        PrintedNumber(_OLD_PAGE, 7, "190", 1), figure=Figure.LONG_TERM_DEBT, period=(None, last_day)
    )

    trial = try_rows(unprinted, poc_mapping, (), case, [], proposed_amounts=[debt])

    # Taken and loaded: nothing refuses the day, and the amount is there.
    assert trial.after is not None
    assert Change(Figure.LONG_TERM_DEBT, "fiscal year", last_day, None, 190 * _M) in trial.changes
    assert not [reason for reason in trial.refusals if "no such day" in reason]

    # A day that neither opens nor closes a period of the report is refused.
    elsewhere = _from_page(
        PrintedNumber(_OLD_PAGE, 7, "190", 1),
        figure=Figure.LONG_TERM_DEBT,
        period=(None, date(2023, 12, 31)),
    )
    refused = try_rows(unprinted, poc_mapping, (), case, [], proposed_amounts=[elsewhere])
    assert refused.after is None
    assert refused.refusals == (
        f"long_term_debt of {_YEARLY} for 2023-12-31: the report's statements show no such day; "
        "they show: 2024-12-31, 2025-12-31",
    )


# --- what code holds a row for working capital against (ADR 0119) ------------------------------

type PocReport = Callable[..., Report]

_OPERATING: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_INVENTORY: str = "us-gaap:IncreaseDecreaseInInventories"
_PAYABLES: str = "us-gaap:IncreaseDecreaseInAccountsPayable"
_WORKING_TOTAL: str = "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet"
_PENSION: str = "us-gaap:IncreaseDecreaseInPensionPlanObligations"
_TAXES: str = "us-gaap:IncreaseDecreaseInDeferredIncomeTaxes"


def _working_capital_refused(
    poc_report: PocReport, poc_filings: PocFilings, *terms: Term
) -> list[str]:
    """Why code refuses a row for working capital with some terms; nothing where it does not.

    Alpha's statement takes an increase in inventories of 30 away and adds
    an increase in payables of 10. A line of other working capital is the
    sum of two parts.
    """
    part = "us-gaap:IncreaseDecreaseInAccruedLiabilities"
    year = (date(2025, 1, 1), date(2025, 12, 31))
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {
            year: {
                _REVENUE: 400,
                _OPERATING: 60,
                _INVENTORY: 30,
                _PAYABLES: 10,
                _WORKING_TOTAL: 5,
                part: 5,
                _PENSION: 4,
                _TAXES: 6,
            }
        },
        sums={
            _OPERATING: (f"-{_INVENTORY}", _PAYABLES, _WORKING_TOTAL, _PENSION, _TAXES),
            _WORKING_TOTAL: (part,),
        },
        on_cash_flow=(_OPERATING,),
    )
    filings = poc_filings([report])
    # A row that adds some lines and takes others away counts where every one is stated.
    row = AgentRow(Figure.WORKING_CAPITAL_ADDED, RowKind.READ_ALL, terms)
    case = Case(filings.company, Figure.WORKING_CAPITAL_ADDED, (), ())
    trial = try_rows(filings, {}, (), case, [row])
    return [each for each in trial.refusals if "working_capital_added" in each]


def test_a_row_for_working_capital_is_not_held_to_the_sign_of_the_statements_sum(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """Starbucks tags an increase in prepaid expenses with a minus, against the tag's meaning.

    The row that gives what the page prints takes that line with the sign
    the statement's own sum adds it with. Code cannot tell a filer's wrong
    sign from the agent's, so it holds no row to the sum's signs.
    """
    as_the_sum_has_it = (Term(_INVENTORY, 1), Term(_PAYABLES, 1))

    assert _working_capital_refused(poc_report, poc_filings, *as_the_sum_has_it) == []


def test_a_row_for_working_capital_names_no_line_twice_and_no_pension_line(
    poc_report: PocReport, poc_filings: PocFilings
) -> None:
    """A line with one it is a part of counts twice; a pension line is never working capital."""
    part = "us-gaap:IncreaseDecreaseInAccruedLiabilities"

    (twice,) = _working_capital_refused(
        poc_report, poc_filings, Term(_WORKING_TOTAL, -1), Term(part, -1)
    )
    (never,) = _working_capital_refused(
        poc_report, poc_filings, Term(_INVENTORY, 1), Term(_PENSION, -1)
    )

    assert "is a part of it: the amount would count twice" in twice
    assert never.startswith(f"the row of working_capital_added names {_PENSION}, which is never")


def test_a_deferred_tax_tag_is_taken_where_a_page_sets_the_line_in_its_section(
    poc_report: PocReport, poc_filings: PocFilings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Lumentum prints "Income taxes, net" in its section under a tag for deferred income taxes.

    The author's rule counts a line of the section whatever its tag (ADR
    0119), and the page says which lines those are (ADR 0121). Without the
    page's word the tag is a deferred tax, which is never working capital.
    """
    terms = (Term(_INVENTORY, 1), Term(_TAXES, -1))
    (refused,) = _working_capital_refused(poc_report, poc_filings, *terms)
    assert refused.startswith(f"the row of working_capital_added names {_TAXES}, which is never")

    monkeypatch.setattr(
        "pyvalue.poc.accept.printed_section",
        lambda _: PrintedSection(frozenset({_INVENTORY, _TAXES}), frozenset()),
    )

    assert _working_capital_refused(poc_report, poc_filings, *terms) == []
    # Micron: where the page itself names the line a deferred tax, it stays refused.
    monkeypatch.setattr(
        "pyvalue.poc.accept.printed_section",
        lambda _: PrintedSection(frozenset({_INVENTORY, _TAXES}), frozenset(), frozenset({_TAXES})),
    )
    assert len(_working_capital_refused(poc_report, poc_filings, *terms)) == 1
    # A pension line stays refused, whatever a page sets in its section.
    (never,) = _working_capital_refused(
        poc_report, poc_filings, Term(_INVENTORY, 1), Term(_PENSION, -1)
    )
    assert never.startswith(f"the row of working_capital_added names {_PENSION}, which is never")


# --- a yearly report without tagged statements (ADR 0120) --------------------------------------

type SavePagesOnly = Callable[[Path, str], Path]

_LONG_DEBT: str = "us-gaap:LongTermDebtNoncurrent"


@pytest.fixture
def first_report_untagged(
    poc_year: PocYear, poc_filings: PocFilings, save_pages_only: SavePagesOnly, tmp_path: Path
) -> CompanyFilings:
    """Alpha with tagged reports of 2025, and its yearly report of 2024 saved as pages alone."""
    first = pages_only_report(save_pages_only(tmp_path, "10-K"), "Alpha")
    assert first is not None
    tagged = poc_year(2025, {_REVENUE: (250, 500, 750, 1000)}, balance={_LONG_DEBT: (200,) * 4})
    return poc_filings([first, *tagged])


def _from_first(figure: Figure, first_day: date | None, last_day: date) -> PageAmount:
    """A number of line 7 of the untagged report's page, in millions."""
    numbers = (PrintedNumber(_OLD_PAGE, 7, "190", 1),)
    return PageAmount(figure, "0001001001-25-000001", first_day, last_day, numbers, Scale.MILLIONS)


def test_a_year_end_balance_is_quoted_from_a_report_without_tagged_statements(
    first_report_untagged: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """Samsara: cash at the end of fiscal 2021 stands only in its first yearly report.

    That report carries no tagged statements, so the load reads nothing from
    it. Alpha's debt at the end of 2024, the day before its tagged year
    begins, is quoted from its page and stands on that day.
    """
    filings = first_report_untagged
    day = date(2024, 12, 31)
    debt = _from_first(Figure.LONG_TERM_DEBT, None, day)

    assert filings.reports[0].pages_only
    assert page_refusals(filings, poc_mapping, (), (), [debt], Pages()) == ()
    amount = checked(filings, poc_mapping, (), [debt]).loaded.on_day(Figure.LONG_TERM_DEBT, day)
    assert amount is not None
    assert amount.value == 190 * _M
    # Without the page amount the day has nothing, and the report changes no other figure.
    assert checked(filings, poc_mapping).loaded.on_day(Figure.LONG_TERM_DEBT, day) is None


def test_a_report_without_tagged_statements_is_quoted_for_nothing_else(
    first_report_untagged: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """Not a flow, not a day that ends no fiscal year, not a day a tagged report has."""
    filings = first_report_untagged

    def refused(figure: Figure, first_day: date | None, last_day: date) -> str:
        amount = _from_first(figure, first_day, last_day)
        (reason,) = page_refusals(filings, poc_mapping, (), (), [amount], Pages())
        return reason.partition(": ")[2]

    assert refused(Figure.REVENUE, date(2024, 1, 1), date(2024, 12, 31)) == (
        "the report carries no tagged statements, and is quoted only for a balance on the last "
        "day of a fiscal year"
    )
    assert refused(Figure.LONG_TERM_DEBT, None, date(2024, 6, 30)) == (
        "the day is not the last day of a fiscal year of the company's tagged yearly reports; "
        "those are: 2024-12-31, 2025-12-31"
    )
    assert refused(Figure.LONG_TERM_DEBT, None, date(2025, 12, 31)) == (
        "the tagged data of 0001001001-26-010100 gives 200,000,000 for it; a number from a "
        "report without tagged statements is only for a day no tagged report gives the figure for"
    )


def test_one_report_figure_and_period_has_one_page_amount(
    unprinted: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """Twice in one answer, or once more beside one already kept."""
    case = _case(unprinted, poc_mapping, Figure.GROSS_PROFIT)
    amount = _from_page(*_EQUIPMENT_AND_OTHER)
    other = _from_page(PrintedNumber(_OLD_PAGE, 7, "190", 1))
    twice = "a page amount is already given for it"

    in_one_answer = try_rows(unprinted, poc_mapping, (), case, [], proposed_amounts=[amount, other])
    beside_a_kept_one = try_rows(
        unprinted, poc_mapping, (), case, [], kept_amounts=[amount], proposed_amounts=[other]
    )

    assert [twice in each for each in in_one_answer.refusals] == [True]
    assert [twice in each for each in beside_a_kept_one.refusals] == [True]


def test_a_row_and_a_page_amount_are_tried_as_one_answer(
    unprinted: CompanyFilings, poc_mapping: PlainMapping
) -> None:
    """A tag no report states refuses the answer, and so does its page amount, each by name."""
    case = _case(unprinted, poc_mapping, Figure.GROSS_PROFIT)
    row = AgentRow(Figure.INTEREST_EXPENSE, RowKind.READ_AS, (Term("us-gaap:Nothing", 1),))

    trial = try_rows(
        unprinted,
        poc_mapping,
        (),
        case,
        [row],
        proposed_amounts=[_from_page(PrintedNumber(_OLD_PAGE, 7, "191", 1))],
        pages=Pages(),
    )

    assert [each.partition(" has no amount")[0] for each in trial.refusals[:1]] == [
        "us-gaap:Nothing"
    ]
    assert "does not stand in the line" in trial.refusals[1]
