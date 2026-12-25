"""Tests for ``pyvalue.poc.mapping``: the plain mapping and its file.

Author: Emre Tezel
"""

from pathlib import Path

import pytest

from pyvalue.poc.errors import PocError
from pyvalue.poc.mapping import (
    Reading,
    Term,
    breakdown_key,
    packaged_plain_mapping,
    read_plain_mapping,
    tag_key,
)
from pyvalue.poc.screen import needs
from pyvalue.poc.working_capital import is_left_out
from pyvalue.statements.figures import Figure
from pyvalue.statements.rules import RULES, SECOND_WAYS

_HEADER: str = "figure,order,tag,at_least\n"


def _file(tmp_path: Path, rows: str) -> Path:
    """Write a plain mapping file with some rows."""
    path = tmp_path / "mapping.csv"
    path.write_text(_HEADER + rows, encoding="utf-8")
    return path


def test_a_figure_is_read_from_one_tag_or_the_sum_of_several_in_an_order(tmp_path: Path) -> None:
    """Rows with one figure and one order are one way; the orders say which is tried first."""
    mapping = read_plain_mapping(
        _file(
            tmp_path,
            "depreciation_amortization,2,us-gaap:Depreciation,2\n"
            "depreciation_amortization,2,us-gaap:AmortizationOfIntangibleAssets,2\n"
            "depreciation_amortization,1,us-gaap:DepreciationDepletionAndAmortization,1\n"
            "revenue,1,us-gaap:Revenues,1\n",
        )
    )

    assert mapping[Figure.REVENUE] == (Reading((Term("us-gaap:Revenues", 1),), 1),)
    assert mapping[Figure.DEPRECIATION_AMORTIZATION] == (
        Reading((Term("us-gaap:DepreciationDepletionAndAmortization", 1),), 1),
        Reading(
            (Term("us-gaap:Depreciation", 1), Term("us-gaap:AmortizationOfIntangibleAssets", 1)), 2
        ),
    )


def test_a_tag_with_a_minus_before_it_is_taken_away(tmp_path: Path) -> None:
    """Net interest income is the reverse of net interest expense; a tag alone is added."""
    mapping = read_plain_mapping(
        _file(
            tmp_path,
            "net_interest_expense,1,-us-gaap:InterestIncomeExpenseNet,1\n"
            "interest_expense,1,us-gaap:InterestExpense,1\n",
        )
    )

    assert mapping[Figure.NET_INTEREST_EXPENSE][0].terms == (
        Term("us-gaap:InterestIncomeExpenseNet", -1),
    )
    assert mapping[Figure.INTEREST_EXPENSE][0].terms == (Term("us-gaap:InterestExpense", 1),)


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ("sales,1,us-gaap:Revenues,1\n", "'sales' is not a figure"),
        ("shares_outstanding,1,dei:Shares,1\n", "a share count is not read"),
        ("revenue,first,us-gaap:Revenues,1\n", "order must be a whole number"),
        ("revenue,1,us-gaap:Revenues,one\n", "at_least must be a whole number"),
        ("revenue,0,us-gaap:Revenues,1\n", "must be at least 1"),
        ("revenue,1,Revenues,1\n", "is not a tag with its vocabulary"),
        # Only a minus stands before a tag: the agent's rows write a plus, this file none.
        ("revenue,1,+us-gaap:Revenues,1\n", "'\\+us-gaap:Revenues' is not a tag"),
        ("revenue,1,--us-gaap:Revenues,1\n", "is not a tag with its vocabulary"),
        ("revenue,1,-,1\n", "is not a tag with its vocabulary"),
        ("revenue,1,us-gaap:Revenues,2\n", "asks for 2 tags and names 1"),
        (
            "revenue,1,us-gaap:Revenues,1\nrevenue,1,-us-gaap:Revenues,1\n",
            "is named twice in one way",
        ),
    ],
)
def test_a_row_that_cannot_be_meant_is_refused(tmp_path: Path, rows: str, message: str) -> None:
    """The file is checked like every committed file: the message names the row."""
    with pytest.raises(PocError, match=message):
        read_plain_mapping(_file(tmp_path, rows))


def test_a_companys_own_tag_is_matched_by_its_name_whatever_its_prefix() -> None:
    """Meta's prefix went from `fb` to `meta`; a standard tag is itself."""
    assert tag_key("fb:CostOfRevenue") == tag_key("meta:CostOfRevenue") == "own:CostOfRevenue"
    assert tag_key("us-gaap:Revenues") == "us-gaap:Revenues"


def test_the_shipped_mapping_reads_or_works_out_every_input_of_the_screen() -> None:
    """An input no way of the mapping and no rule gives would be absent in every company."""
    mapping = packaged_plain_mapping()
    worked_out = {figure for figure, _ in (*RULES, *SECOND_WAYS)}

    for need in needs():
        assert any(figure in mapping or figure in worked_out for figure in need.any_of), need.name


def test_the_shipped_mapping_names_standard_tags_and_takes_away_where_its_sign_says() -> None:
    """A company's own tag is the agent's; only two figures take a line away.

    The net-interest lines are income less expense. Working capital added
    takes away a liability's increase and adds an asset's (ADR 0085).
    """
    terms = [
        (figure, term)
        for figure, readings in packaged_plain_mapping().items()
        for reading in readings
        for term in reading.terms
    ]

    assert all(term.tag.startswith("us-gaap:") for _, term in terms)
    assert {figure for figure, term in terms if term.weight < 0} == {
        Figure.NET_INTEREST_EXPENSE,
        Figure.WORKING_CAPITAL_ADDED,
    }
    assert all(term.weight < 0 for figure, term in terms if figure is Figure.NET_INTEREST_EXPENSE)


def test_working_capital_added_reads_the_total_first_and_then_its_lines_by_their_sign() -> None:
    """ADR 0085: receivables up 8 and payables up 3 are 5 of working capital added.

    The total is read where a report tags it; otherwise the lines are added
    up, an asset's increase added and a liability's taken away.
    """
    total, lines = packaged_plain_mapping()[Figure.WORKING_CAPITAL_ADDED]
    weights = {term.tag: term.weight for term in lines.terms}

    assert [term.tag for term in total.terms] == ["us-gaap:IncreaseDecreaseInOperatingCapital"]
    assert total.terms[0].weight == 1
    assert lines.at_least == 1
    assert weights["us-gaap:IncreaseDecreaseInAccountsReceivable"] == 1
    assert weights["us-gaap:IncreaseDecreaseInInventories"] == 1
    assert weights["us-gaap:IncreaseDecreaseInAccountsPayable"] == -1
    assert weights["us-gaap:IncreaseDecreaseInAccruedLiabilities"] == -1
    assert weights["us-gaap:IncreaseDecreaseInContractWithCustomerLiability"] == -1
    assert all(tag.startswith("us-gaap:IncreaseDecrease") for tag in weights)
    assert (
        8 * weights["us-gaap:IncreaseDecreaseInAccountsReceivable"]
        + 3 * weights["us-gaap:IncreaseDecreaseInAccountsPayable"]
        == 5
    )


def test_the_shipped_mapping_holds_the_rows_the_reviewed_one_reads_only_on_a_statement() -> None:
    """ADR 0071: left out before for want of a statement condition; the load's rule stands in."""
    mapping = packaged_plain_mapping()

    def tags(figure: Figure) -> list[str]:
        return [term.tag for reading in mapping[figure] for term in reading.terms]

    assert tags(Figure.LONG_TERM_DEBT)[-1] == "us-gaap:LongTermDebt"
    assert tags(Figure.CASH)[-2:] == [
        "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        "us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"
        "IncludingDisposalGroupAndDiscontinuedOperations",
    ]
    assert len(mapping[Figure.NET_INTEREST_EXPENSE]) == 3


def test_the_shipped_mapping_states_no_debt_total() -> None:
    """A note's total would take the place of the one the balance sheet's lines give (ADR 0071)."""
    assert Figure.TOTAL_DEBT not in packaged_plain_mapping()


def test_the_shipped_mapping_reads_a_wider_income_line_only_after_the_interest_lines() -> None:
    """ADR 0071: interest income from a wider line, where a company prints no interest line."""
    ways = packaged_plain_mapping()[Figure.INTEREST_INCOME]

    assert [len(way.terms) for way in ways] == [1] * 7
    assert [way.terms[0].tag for way in ways] == [
        "us-gaap:InvestmentIncomeInterest",
        "us-gaap:InterestIncomeOther",
        "us-gaap:InterestIncomeOperating",
        "us-gaap:InvestmentIncomeInterestAndDividend",
        "us-gaap:InvestmentIncomeNet",
        "us-gaap:InvestmentIncomeNonoperating",
        "us-gaap:InterestAndOtherIncome",
    ]


def test_the_shipped_mapping_keeps_the_reviewed_order_of_short_term_debt() -> None:
    """One total line first; then the lines a company may print apart, any of them."""
    first, parts = packaged_plain_mapping()[Figure.SHORT_TERM_DEBT]

    assert first == Reading((Term("us-gaap:DebtCurrent", 1),), 1)
    assert parts.at_least == 1
    assert Term("us-gaap:CommercialPaper", 1) in parts.terms
    assert Term("us-gaap:ConvertibleDebtCurrent", 1) in parts.terms


def test_the_shipped_mapping_adds_two_lines_before_it_reads_the_first_alone() -> None:
    """ADR 0071: goods and services, depreciation and amortization, each printed as two lines."""
    mapping = packaged_plain_mapping()

    def place(figure: Figure, *tags: str) -> int:
        wanted = tuple(f"us-gaap:{tag}" for tag in tags)
        return next(
            index
            for index, way in enumerate(mapping[figure])
            if tuple(term.tag for term in way.terms) == wanted
        )

    cost = Figure.COST_OF_REVENUE
    both = place(cost, "CostOfGoodsSold", "CostOfServices")
    assert mapping[cost][both].at_least == 2
    assert both < place(cost, "CostOfGoodsSold")
    wear = Figure.DEPRECIATION_AMORTIZATION
    two_lines = place(wear, "Depreciation", "AdjustmentForAmortization")
    assert mapping[wear][two_lines].at_least == 2
    assert two_lines < place(wear, "Depreciation")


def test_a_breakdown_is_matched_whatever_prefix_a_report_gives_a_companys_own_names() -> None:
    """ADR 0070: a company's own member, like its own tag, is matched by its name."""
    standard = "srt:ProductOrServiceAxis=us-gaap:ProductMember"

    assert breakdown_key(standard) == standard
    assert breakdown_key("srt:ConsolidationItemsAxis=cat:FinancialProductsMember") == (
        breakdown_key("srt:ConsolidationItemsAxis=caterpillar:FinancialProductsMember")
    )
    assert breakdown_key("srt:ConsolidationItemsAxis=cat:FinancialProductsMember") != (
        breakdown_key("srt:ConsolidationItemsAxis=cat:MachineryMember")
    )


def test_a_breakdown_of_several_members_has_one_order_and_a_value_is_itself() -> None:
    """Two members are one part whichever is written first; a year is a value, not a name."""
    assert breakdown_key(
        "us-gaap:DebtAxis=2030|srt:ProductOrServiceAxis=us-gaap:ProductMember"
    ) == ("srt:ProductOrServiceAxis=us-gaap:ProductMember|us-gaap:DebtAxis=2030")


def test_a_tag_read_for_a_part_is_written_with_the_part() -> None:
    """As the row file and a message write it."""
    assert Term("us-gaap:CostOfRevenue", 1).written == "us-gaap:CostOfRevenue"
    assert Term("us-gaap:CostOfRevenue", 1, "srt:Axis=us-gaap:ProductMember").written == (
        "us-gaap:CostOfRevenue[srt:Axis=us-gaap:ProductMember]"
    )


def test_working_capital_added_leaves_out_what_its_meaning_leaves_out() -> None:
    """ADR 0085: no non-cash item, restricted cash, investment or loan among its lines.

    Costco prints its deferred income taxes among its adjustments and tags them
    with an `IncreaseDecrease` tag; read as working capital, its fiscal 2026
    was 306 million too low (2,626 released where the page gives 2,320).
    """
    tags = {
        term.tag
        for reading in packaged_plain_mapping()[Figure.WORKING_CAPITAL_ADDED]
        for term in reading.terms
    }
    assert [tag for tag in tags if is_left_out(tag)] == []
    # Three rows for a pension plan's obligations went with ADR 0119, four
    # for income taxes with ADR 0123, and the one for a receivable from a
    # securitization with ADR 0136.
    assert len(tags) == 125


def test_cost_of_revenue_adds_a_benefit_expense_only_beside_a_cost_line() -> None:
    """ADR 0102: a health insurer's medical costs count with the cost line its statement prints.

    Five ways, each one cost tag with the benefit tags that stand beside it
    in some report, and each counts only where every tag is stated: benefit
    tags alone would add a note's total to the statement's line.
    """
    ways = packaged_plain_mapping()[Figure.COST_OF_REVENUE]
    with_benefits = [
        way for way in ways if any("PolicyholderBenefits" in term.tag for term in way.terms)
    ]

    assert len(with_benefits) == 5
    for way in with_benefits:
        assert way.at_least == len(way.terms)
        assert sum(1 for term in way.terms if "PolicyholderBenefits" not in term.tag) == 1
    # After the tag for a total cost of revenue, and before a cost line alone.
    assert [term.tag for term in ways[0].terms] == ["us-gaap:CostOfRevenue"]
    assert list(ways[1:6]) == with_benefits
    # Cigna's three lines are tried before two of them.
    assert [len(way.terms) for way in with_benefits] == [2, 2, 3, 2, 2]
