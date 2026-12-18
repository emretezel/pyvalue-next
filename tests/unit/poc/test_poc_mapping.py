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
from pyvalue.statements.figures import Figure
from pyvalue.statements.rules import RULES, SECOND_WAYS

_HEADER: str = "figure,order,tag,weight,at_least\n"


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
            "depreciation_amortization,2,us-gaap:Depreciation,1,2\n"
            "depreciation_amortization,2,us-gaap:AmortizationOfIntangibleAssets,1,2\n"
            "depreciation_amortization,1,us-gaap:DepreciationDepletionAndAmortization,1,1\n"
            "revenue,1,us-gaap:Revenues,1,1\n",
        )
    )

    assert mapping[Figure.REVENUE] == (Reading((Term("us-gaap:Revenues", 1),), 1),)
    assert mapping[Figure.DEPRECIATION_AMORTIZATION] == (
        Reading((Term("us-gaap:DepreciationDepletionAndAmortization", 1),), 1),
        Reading(
            (Term("us-gaap:Depreciation", 1), Term("us-gaap:AmortizationOfIntangibleAssets", 1)), 2
        ),
    )


def test_a_tag_may_be_taken_away(tmp_path: Path) -> None:
    """Net interest income is the reverse of net interest expense."""
    mapping = read_plain_mapping(
        _file(tmp_path, "net_interest_expense,1,us-gaap:InterestIncomeExpenseNet,-1,1\n")
    )

    assert mapping[Figure.NET_INTEREST_EXPENSE][0].terms == (
        Term("us-gaap:InterestIncomeExpenseNet", -1),
    )


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ("sales,1,us-gaap:Revenues,1,1\n", "'sales' is not a figure"),
        ("shares_outstanding,1,dei:Shares,1,1\n", "a share count is not read"),
        ("revenue,first,us-gaap:Revenues,1,1\n", "order must be a whole number"),
        ("revenue,0,us-gaap:Revenues,1,1\n", "must be at least 1"),
        ("revenue,1,us-gaap:Revenues,2,1\n", "weight must be one of 1, -1"),
        ("revenue,1,Revenues,1,1\n", "is not a tag with its vocabulary"),
        ("revenue,1,us-gaap:Revenues,1,2\n", "asks for 2 tags and names 1"),
        (
            "revenue,1,us-gaap:Revenues,1,1\nrevenue,1,us-gaap:Revenues,-1,1\n",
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


def test_the_shipped_mapping_leaves_out_the_rows_that_need_a_statement() -> None:
    """Net interest and the debt totals count only on a statement (ADR 0056, ADR 0060)."""
    mapping = packaged_plain_mapping()

    assert Figure.NET_INTEREST_EXPENSE not in mapping
    assert Figure.TOTAL_DEBT not in mapping
    assert all(
        term.tag.startswith("us-gaap:")
        for readings in mapping.values()
        for reading in readings
        for term in reading.terms
    )


def test_the_shipped_mapping_keeps_the_reviewed_order_of_short_term_debt() -> None:
    """One total line first; then the lines a company may print apart, any of them."""
    first, parts = packaged_plain_mapping()[Figure.SHORT_TERM_DEBT]

    assert first == Reading((Term("us-gaap:DebtCurrent", 1),), 1)
    assert parts.at_least == 1
    assert Term("us-gaap:CommercialPaper", 1) in parts.terms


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
