"""Tests for ``pyvalue.statements.decisions.mapping``: the mapping file (ADR 0049, 0055, 0056).

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.statements import StatementsError
from pyvalue.statements.decisions.mapping import (
    Direction,
    Kind,
    MappingRow,
    Shown,
    Sign,
    company_mapping,
    packaged_mapping,
    read_mapping,
)
from pyvalue.statements.figures import Figure

_HEADER: str = "tag,figure,kind,order,at_least,direction,company,sign,shown,note,date,evidence\n"


def _file(tmp_path: Path, *rows: str) -> Path:
    """Write a mapping file with the given rows."""
    path = tmp_path / "mapping.csv"
    path.write_text(_HEADER + "".join(f"{row}\n" for row in rows), encoding="utf-8")
    return path


def test_the_rows_are_read_with_their_defaults(tmp_path: Path) -> None:
    """An empty at_least is 1, an empty direction is `same`, an empty company is a standard row."""
    path = _file(
        tmp_path,
        "us-gaap:Revenues,revenue,states,1,,,,,,,2026-12-07,census: 2312 reports",
        "us-gaap:InterestIncomeExpenseNonoperatingNet,net_interest_expense,states,2,,opposite,,,,"
        "income less expense,2026-12-07,census",
        "us-gaap:Depreciation,depreciation_amortization,part,5,2,,,,,,2026-12-07,census",
        "dge:PurchaseOfPropertyPlantAndEquipmentAndComputerSoftware,capital_expenditure,states,1,,,"
        "SEC:0000835403,,,,2026-12-07,Diageo 2025: Purchase of property and computer software",
        "us-gaap:InterestExpense,interest_expense,states,1,,,SEC:0001744489,negative_is_error,,,"
        "2026-12-07,Disney 2023 to 2026: the right size with the wrong sign",
        "us-gaap:LongTermDebt,long_term_debt,states,5,,,,,on_statement,,2026-12-07,census",
    )

    rows = read_mapping(path)

    assert rows[0] == MappingRow(
        "us-gaap:Revenues",
        Figure.REVENUE,
        Kind.STATES,
        1,
        1,
        Direction.SAME,
        None,
        None,
        None,
        "",
        date(2026, 12, 7),
        "census: 2312 reports",
    )
    assert rows[1].direction is Direction.OPPOSITE
    assert (rows[2].kind, rows[2].at_least) == (Kind.PART, 2)
    assert (
        rows[3].is_own_tag
        and rows[3].name == "PurchaseOfPropertyPlantAndEquipmentAndComputerSoftware"
    )
    assert (rows[4].company, rows[4].sign) == ("SEC:0001744489", Sign.NEGATIVE_IS_ERROR)
    assert not rows[4].is_own_tag
    assert rows[5].shown is Shown.ON_STATEMENT


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("Revenues,revenue,states,1,,,,,,,2026-12-07,census", "not a tag"),
        ("us-gaap:Revenues,sales,states,1,,,,,,,2026-12-07,census", "figure"),
        ("us-gaap:Revenues,revenue,maybe,1,,,,,,,2026-12-07,census", "kind"),
        ("us-gaap:Revenues,revenue,states,,,,,,,,2026-12-07,census", "order is required"),
        ("us-gaap:Revenues,revenue,states,0,,,,,,,2026-12-07,census", "order"),
        ("us-gaap:Revenues,revenue,states,1,2,,,,,,2026-12-07,census", "parts only"),
        (
            "us-gaap:AmortizationOfIntangibleAssets,depreciation_amortization,beside,1,2,,,,,,"
            "2026-12-09,ADR 0062",
            "parts only",
        ),
        ("us-gaap:Revenues,revenue,states,1,,sideways,,,,,2026-12-07,census", "direction"),
        ("us-gaap:Revenues,revenue,states,1,,,0000320193,,,,2026-12-07,census", "ten-digit"),
        ("aapl:Things,revenue,states,1,,,,,,,2026-12-07,census", "needs the company"),
        (
            "us-gaap:Revenues,revenue,states,1,,,SEC:0000320193,negative_is_error,,,2026-12-07,x",
            "sign",
        ),
        (
            "us-gaap:InterestExpense,interest_expense,states,1,,,,negative_is_error,,,2026-12-07,x",
            "sign",
        ),
        ("us-gaap:Revenues,revenue,states,1,,,,,somewhere,,2026-12-07,census", "shown"),
        (
            "dei:EntityCommonStockSharesOutstanding,shares_outstanding_cover,states,1,,,,,"
            "on_statement,,2026-12-07,census",
            "no statement",
        ),
        ("us-gaap:Revenues,revenue,states,1,,,,,,,07/12/2026,census", "date"),
        ("us-gaap:Revenues,revenue,states,1,,,,,,,2026-12-07,", "why"),
    ],
)
def test_a_row_that_is_not_valid_is_refused_with_its_place(
    tmp_path: Path, row: str, message: str
) -> None:
    """The message names the file and the row."""
    with pytest.raises(StatementsError, match=message) as refused:
        read_mapping(_file(tmp_path, row))
    assert "row 2" in str(refused.value) or "mapping.csv" in str(refused.value)


def test_a_tag_named_twice_for_one_figure_in_one_order_is_refused(tmp_path: Path) -> None:
    """A part may stand in two groups; within one order it is named once."""
    part = "us-gaap:AmortizationOfIntangibleAssets,depreciation_amortization,part"
    rows = read_mapping(
        _file(tmp_path, f"{part},5,2,,,,,,2026-12-07,census", f"{part},6,2,,,,,,2026-12-07,census")
    )
    assert [row.order for row in rows] == [5, 6]

    with pytest.raises(StatementsError, match="twice in one order"):
        read_mapping(
            _file(tmp_path, f"{part},5,2,,,,,,2026-12-07,census", f"{part},5,2,,,,,,2026-12-07,x")
        )


def test_the_shipped_file_reads() -> None:
    """The file beside the reader, shipped with the package, is a valid mapping."""
    for row in packaged_mapping():
        assert row.evidence


def _part(company: str | None, sign: Sign | None) -> MappingRow:
    """A part of intangible purchases, standard or a company's sign row in its place."""
    return MappingRow(
        "us-gaap:PaymentsToAcquireIntangibleAssets",
        Figure.INTANGIBLE_PURCHASES,
        Kind.PART,
        1,
        1,
        Direction.SAME,
        company,
        sign,
        None,
        "",
        date(2026, 12, 7),
        "test",
    )


def test_a_companys_sign_row_stands_in_its_standard_rows_place_once() -> None:
    """ADR 0056: FTAI's purchases of intangibles; a part placed twice would be added twice."""
    standard = _part(None, None)
    ftai = _part("SEC:0001590364", Sign.NEGATIVE_IS_ERROR)

    mapping = company_mapping((standard, ftai), ["0001590364"])
    other = company_mapping((standard, ftai), ["0000320193"])

    assert mapping.parts[Figure.INTANGIBLE_PURCHASES] == ((ftai,),)
    assert mapping.typed_wrong("us-gaap:PaymentsToAcquireIntangibleAssets")
    assert other.parts[Figure.INTANGIBLE_PURCHASES] == ((standard,),)
    assert not other.typed_wrong("us-gaap:PaymentsToAcquireIntangibleAssets")


_EDISON: str = "0000827052"
_NET_INCOME: str = "us-gaap:NetIncomeLoss"
_FOR_COMMON: str = "us-gaap:NetIncomeLossAvailableToCommonStockholdersBasic"
_OWN_PREFERRED: str = "eix:PreferredStockDividendsIncomeStatementImpactAttributableToParent"


def _parents_share(
    tag: str, kind: Kind, order: int, *, at_least: int = 1, company: str | None = None
) -> MappingRow:
    """A row of the parent's share of net income, standard or a company's."""
    return MappingRow(
        tag,
        Figure.NET_INCOME_TO_PARENT,
        kind,
        order,
        at_least,
        Direction.SAME,
        None if company is None else f"SEC:{company}",
        None,
        None,
        "",
        date(2026, 12, 8),
        "test",
    )


def test_a_companys_part_row_takes_the_place_of_the_standard_row_that_states() -> None:
    """ADR 0057: Edison's net-income tag is the income for common, a part of the parent's share."""
    standard = _parents_share(_NET_INCOME, Kind.STATES, 1)
    with_dividends = _parents_share(_NET_INCOME, Kind.PART, 1, at_least=2, company=_EDISON)
    dividends = _parents_share(_OWN_PREFERRED, Kind.PART, 1, at_least=2, company=_EDISON)
    alone = _parents_share(_NET_INCOME, Kind.PART, 4, company=_EDISON)
    rows = (standard, with_dividends, dividends, alone)

    edison = company_mapping(rows, [_EDISON])
    other = company_mapping(rows, ["0000320193"])

    assert Figure.NET_INCOME_TO_PARENT not in edison.states
    assert edison.parts[Figure.NET_INCOME_TO_PARENT] == ((dividends, with_dividends), (alone,))
    assert edison.places(_NET_INCOME)
    assert other.states[Figure.NET_INCOME_TO_PARENT] == (standard,)
    assert Figure.NET_INCOME_TO_PARENT not in other.parts


def test_a_companys_part_row_leaves_a_standard_part_row_of_another_group() -> None:
    """ADR 0056: the income for common alone stays the fall-back of a company's add-back group."""
    standard = _parents_share(_FOR_COMMON, Kind.PART, 3)
    added_back = _parents_share(_FOR_COMMON, Kind.PART, 2, at_least=2, company=_EDISON)

    mapping = company_mapping((standard, added_back), [_EDISON])

    assert mapping.parts[Figure.NET_INCOME_TO_PARENT] == ((added_back,), (standard,))


def test_a_row_of_the_kind_beside_is_kept_apart_from_the_parts(tmp_path: Path) -> None:
    """ADR 0062: a tag may be a part where no tag states the figure, and beside one that does."""
    intangibles = "us-gaap:AmortizationOfIntangibleAssets,depreciation_amortization"
    states, beside, part, depreciation = read_mapping(
        _file(
            tmp_path,
            "us-gaap:DepreciationAndAmortization,depreciation_amortization,states,2,,,,,,,"
            "2026-12-07,census",
            f"{intangibles},beside,1,,,,,,,2026-12-09,ADR 0062",
            f"{intangibles},part,5,2,,,,,,2026-12-07,census",
            "us-gaap:Depreciation,depreciation_amortization,part,5,2,,,,,,2026-12-07,census",
        )
    )

    mapping = company_mapping((states, beside, part, depreciation), ["0000320193"])

    assert beside.kind is Kind.BESIDE
    assert mapping.states == {Figure.DEPRECIATION_AMORTIZATION: (states,)}
    assert mapping.beside == {Figure.DEPRECIATION_AMORTIZATION: (beside,)}
    assert mapping.parts == {Figure.DEPRECIATION_AMORTIZATION: ((part, depreciation),)}


def test_the_shipped_rows_add_the_amortization_of_intangibles_beside_depreciation() -> None:
    """ADR 0062: the one row of the kind, for every company."""
    mapping = company_mapping(packaged_mapping(), ["0000320193"])

    assert {figure: [row.tag for row in rows] for figure, rows in mapping.beside.items()} == {
        Figure.DEPRECIATION_AMORTIZATION: ["us-gaap:AmortizationOfIntangibleAssets"]
    }


def test_a_row_gives_its_tags_amount_in_the_figures_sign(tmp_path: Path) -> None:
    """A tag that means income less expense states net interest expense with the reverse sign."""
    as_typed, reversed_tag = read_mapping(
        _file(
            tmp_path,
            "us-gaap:InterestExpenseNet,net_interest_expense,states,4,,,,,,,2026-12-07,census",
            "us-gaap:InterestIncomeExpenseNet,net_interest_expense,states,1,,opposite,,,,,"
            "2026-12-07,census",
        )
    )

    assert (as_typed.as_figure(-80), reversed_tag.as_figure(-80)) == (-80, 80)


def test_the_shipped_rows_read_net_interest_only_from_the_income_statement() -> None:
    """ADR 0060: in a note a net-interest tag is often another interest line."""
    rows = [row for row in packaged_mapping() if row.figure is Figure.NET_INTEREST_EXPENSE]

    assert len(rows) == 5
    assert all(row.shown is Shown.ON_STATEMENT for row in rows)


@pytest.mark.parametrize(
    ("number", "tag"),
    [
        # NetApp's quarterly reports of fiscal 2025, and ICL's yearly report for 2020.
        ("0001002047", "us-gaap:InterestExpenseNonoperating"),
        ("0000941221", "ifrs-full:InterestExpense"),
    ],
)
def test_the_shipped_rows_turn_an_interest_expense_two_companies_type_with_a_minus(
    number: str, tag: str
) -> None:
    """Approved by the author on 2026-12-09, from the first full run (ADR 0056, answer 15)."""
    company = company_mapping(packaged_mapping(), [number])
    other = company_mapping(packaged_mapping(), ["0000320193"])

    assert company.typed_wrong(tag)
    assert not other.typed_wrong(tag)


def test_the_shipped_rows_read_edisons_own_preferred_dividends_first() -> None:
    """ADR 0057: the net-income tag with Edison's own dividends, before any other way."""
    edison = company_mapping(packaged_mapping(), [_EDISON])
    other = company_mapping(packaged_mapping(), ["0000320193"])

    assert _NET_INCOME not in {row.tag for row in edison.states[Figure.NET_INCOME_TO_PARENT]}
    assert [[row.tag for row in group] for group in edison.parts[Figure.NET_INCOME_TO_PARENT]] == [
        [_OWN_PREFERRED, _NET_INCOME],
        [_FOR_COMMON, "us-gaap:PreferredStockDividendsIncomeStatementImpact"],
        [_FOR_COMMON],
        [_NET_INCOME],
    ]
    assert _NET_INCOME in {row.tag for row in other.states[Figure.NET_INCOME_TO_PARENT]}
