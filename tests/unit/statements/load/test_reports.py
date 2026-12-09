"""Tests for ``pyvalue.statements.load.reports``: one report's first pass (ADR 0049, 0055, 0056).

The report is the sample of ``tests/fixtures/xbrl``: Alpha Corp's year 2025,
described case by case in its README.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date
from pathlib import Path

import pytest

from pyvalue.db import FoundAs
from pyvalue.sources.sec import SavedReport, read_saved_report
from pyvalue.statements.decisions.mapping import (
    Direction,
    Kind,
    MappingRow,
    Shown,
    Sign,
    company_mapping,
)
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.lines import OWN_TAG_PATTERNS
from pyvalue.statements.load.reports import ReadReport, read_report
from pyvalue.statements.load.result import FindingKind
from pyvalue.statements.load.tags import Counted

# The helper of tests/conftest.py that saves the sample report as a zip.
type SaveSample = Callable[[Path, str, date, str, Mapping[bytes, bytes]], Path]

# The helper of tests/conftest.py that builds a small report by hand.
type MadeUpReport = Callable[
    [str, date, Mapping[int, Mapping[str, int]], Sequence[Mapping[str, Mapping[str, int]]]],
    SavedReport,
]

_ALPHA: str = "0000001001"
_FY2025: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_FY2024: tuple[date, date] = (date(2024, 1, 1), date(2024, 12, 31))
_END: date = date(2025, 12, 31)
_M: int = 1_000_000


def _row(
    tag: str,
    figure: Figure,
    *,
    order: int = 1,
    company: str | None = None,
    sign: Sign | None = None,
    direction: Direction = Direction.SAME,
    kind: Kind = Kind.STATES,
    at_least: int = 1,
    shown: Shown | None = None,
) -> MappingRow:
    """A row of the mapping file."""
    return MappingRow(
        tag,
        figure,
        kind,
        order,
        at_least,
        direction,
        company,
        sign,
        shown,
        "",
        date(2026, 12, 7),
        "test",
    )


_ROWS: tuple[MappingRow, ...] = (
    _row("us-gaap:Revenues", Figure.REVENUE),
    _row("us-gaap:CostOfGoodsAndServicesSold", Figure.COST_OF_REVENUE),
    _row("us-gaap:GrossProfit", Figure.GROSS_PROFIT),
    _row("us-gaap:Assets", Figure.TOTAL_ASSETS),
    _row("us-gaap:CashAndCashEquivalentsAtCarryingValue", Figure.CASH),
    _row("dei:EntityCommonStockSharesOutstanding", Figure.SHARES_OUTSTANDING_COVER),
)
_CAPEX: MappingRow = _row(
    "alph:PurchaseOfEquipmentAndSoftware", Figure.CAPITAL_EXPENDITURE, company=f"SEC:{_ALPHA}"
)


def _read(
    tmp_path: Path,
    save_sample: SaveSample,
    rows: tuple[MappingRow, ...],
    change: Mapping[bytes, bytes] | None = None,
) -> ReadReport:
    """Save the sample, read it, and run its first pass with some rows."""
    path = save_sample(tmp_path, "10-K", date(2026, 2, 20), "0001001001-26-000001", change or {})
    report = read_saved_report(path)
    assert report is not None
    return read_report(report, company_mapping(rows, [_ALPHA]), "Alpha Corp")


def _figures(
    read: ReadReport,
) -> dict[tuple[Figure, date | None, date], tuple[int | None, FoundAs]]:
    """The report's figures, by figure and period."""
    return {
        (each.figure, each.first_day, each.last_day): (each.value, each.found_as)
        for each in read.figures
    }


def test_the_figures_of_the_periods_its_statements_show(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """Revenue of two years; cost of sales added from its two parts; a balance on its day."""
    read = _read(tmp_path, save_sample, (*_ROWS, _CAPEX))

    assert read.currency == "USD"
    assert read.flow_periods == {_FY2024, _FY2025}
    assert read.balance_days == {_END}
    assert (read.period_end, read.own_year) == (_END, _FY2025)
    assert _figures(read) == {
        (Figure.REVENUE, *_FY2025): (1000 * _M, FoundAs.STATED),
        (Figure.REVENUE, *_FY2024): (900 * _M, FoundAs.STATED),
        (Figure.COST_OF_REVENUE, *_FY2025): (600 * _M, FoundAs.SUM_OF_PARTS),
        (Figure.GROSS_PROFIT, *_FY2025): (400 * _M, FoundAs.STATED),
        (Figure.CAPITAL_EXPENDITURE, *_FY2025): (150 * _M, FoundAs.STATED),
        (Figure.TOTAL_ASSETS, None, _END): (5000 * _M, FoundAs.STATED),
        (Figure.CASH, None, _END): (100_123_000, FoundAs.STATED),
    }
    (cost,) = [each for each in read.figures if each.figure is Figure.COST_OF_REVENUE]
    assert sorted(read.kept[fact].breakdown or "" for fact in cost.facts) == [
        "srt:ProductOrServiceAxis=us-gaap:ProductMember",
        "srt:ProductOrServiceAxis=us-gaap:ServiceMember",
    ]


def test_the_facts_kept_are_the_companys_and_the_parts_of_a_split_line(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """ADR 0051: no other breakdown is kept, such as a typed one or two at once."""
    read = _read(tmp_path, save_sample, _ROWS)

    breakdowns = {fact.breakdown for fact in read.kept if fact.breakdown is not None}
    assert breakdowns == {
        "srt:ProductOrServiceAxis=us-gaap:ProductMember",
        "srt:ProductOrServiceAxis=us-gaap:ServiceMember",
    }
    # Eight figures of the company as a whole, and the two parts.
    assert len(read.kept) == 10


def test_the_cover_pages_count_is_a_share_count(tmp_path: Path, save_sample: SaveSample) -> None:
    """On its own day, a few weeks after the year end."""
    read = _read(tmp_path, save_sample, _ROWS)

    assert [(each.figure, each.last_day, each.shares) for each in read.counts] == [
        (Figure.SHARES_OUTSTANDING_COVER, date(2026, 2, 1), 2_500_000_000)
    ]
    assert isinstance(read.counts[0], Counted)


def test_a_figure_found_only_under_a_companys_own_tag_is_reported(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """Without the company's row: capital expenditure is absent, and its line is named."""
    read = _read(tmp_path, save_sample, _ROWS)

    assert Figure.CAPITAL_EXPENDITURE not in {each.figure for each in read.figures}
    own = [each for each in read.findings if each.kind is FindingKind.OWN_TAG_ONLY]
    assert [(each.figure, each.detail) for each in own] == [
        ("capital_expenditure", "alph:PurchaseOfEquipmentAndSoftware")
    ]


@pytest.mark.parametrize(
    ("rows", "unplaced"), [(_ROWS, ["alph:PurchaseOfEquipmentAndSoftware"]), ((*_ROWS, _CAPEX), [])]
)
def test_a_line_no_row_places_and_no_sum_holds_is_reported(
    tmp_path: Path,
    save_sample: SaveSample,
    rows: tuple[MappingRow, ...],
    unplaced: list[str],
) -> None:
    """ADR 0053: the company's own capital expenditure line, until a row places it."""
    read = _read(tmp_path, save_sample, rows)

    found = [each for each in read.findings if each.kind is FindingKind.UNPLACED_LINE]
    assert [(each.figure, each.last_day) for each in found] == [(tag, _END) for tag in unplaced]


@pytest.mark.parametrize(
    ("assets", "differs"),
    [(b">5000000000</gaap:Assets>", True), (b">100123000</gaap:Assets>", False)],
)
def test_a_sum_of_the_reports_own_that_does_not_hold_is_reported(
    tmp_path: Path, save_sample: SaveSample, assets: bytes, differs: bool
) -> None:
    """The sample's sums say total assets is cash; at 5,000 against 100.123 that does not hold."""
    read = _read(tmp_path, save_sample, _ROWS, {b">5000000000</gaap:Assets>": assets})

    found = [
        (each.amount, each.other)
        for each in read.findings
        if each.kind is FindingKind.FILING_SUM_DIFFERS and each.figure == "us-gaap:Assets"
    ]
    assert found == ([(5000 * _M, 100_123_000)] if differs else [])


@pytest.mark.parametrize("sign", [None, Sign.NEGATIVE_IS_ERROR])
def test_a_negative_that_cannot_be_is_left_out_unless_a_sign_row_turns_it(
    tmp_path: Path, save_sample: SaveSample, sign: Sign | None
) -> None:
    """ADR 0049: Disney's interest expense; here a capital expenditure typed negative."""
    row = _row(
        "alph:PurchaseOfEquipmentAndSoftware",
        Figure.CAPITAL_EXPENDITURE,
        company=f"SEC:{_ALPHA}",
        sign=sign,
    )
    change = {b">150000000<": b">-150000000<"}

    read = _read(tmp_path, save_sample, (*_ROWS, row), change)

    capex = _figures(read)[(Figure.CAPITAL_EXPENDITURE, *_FY2025)]
    impossible = [each for each in read.findings if each.kind is FindingKind.IMPOSSIBLE_NEGATIVE]
    if sign is None:
        assert capex == (None, FoundAs.STATED)
        assert [(each.figure, each.amount) for each in impossible] == [
            ("capital_expenditure", -150 * _M)
        ]
    else:
        assert capex == (150 * _M, FoundAs.SIGN_CORRECTED)
        assert impossible == []


def test_a_tag_of_the_opposite_sign_gives_the_figure_turned(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """A net interest income of 20 is a net interest expense of -20 (ADR 0055, rule 22)."""
    rows = (_row("us-gaap:GrossProfit", Figure.NET_INTEREST_EXPENSE, direction=Direction.OPPOSITE),)

    read = _read(tmp_path, save_sample, rows)

    assert _figures(read)[(Figure.NET_INTEREST_EXPENSE, *_FY2025)] == (-400 * _M, FoundAs.STATED)


def test_a_total_the_sums_put_above_another_listed_tag_is_taken(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """Rule 15: gross profit is the total of revenue in the report's sums, so it is chosen first."""
    rows = (
        _row("us-gaap:Revenues", Figure.OPERATING_INCOME, order=1),
        _row("us-gaap:GrossProfit", Figure.OPERATING_INCOME, order=2),
    )

    read = _read(tmp_path, save_sample, rows)

    assert _figures(read)[(Figure.OPERATING_INCOME, *_FY2025)] == (400 * _M, FoundAs.STATED)


def test_a_figure_stated_twice_with_two_values_is_reported(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """ADR 0041: neither is kept, and the two values are named."""
    read = _read(tmp_path, save_sample, _ROWS)

    twice = [each for each in read.findings if each.kind is FindingKind.FACT_STATED_TWICE]
    assert [(each.figure, each.amount, each.detail) for each in twice] == [
        ("us-gaap:Liabilities", 3000 * _M, str(3100 * _M))
    ]


# A long-term debt the sample states in no statement, as a debt note does: the
# whole loan, its current part included.
_DEBT_IN_A_NOTE: Mapping[bytes, bytes] = {
    b'<gaap:Assets contextRef="I2025"': (
        b'<gaap:LongTermDebt contextRef="I2025" unitRef="U_USD" decimals="-6">170000000'
        b'</gaap:LongTermDebt>\n  <gaap:Assets contextRef="I2025"'
    )
}


@pytest.mark.parametrize(("shown", "debt"), [(None, 170 * _M), (Shown.ON_STATEMENT, None)])
def test_a_row_marked_on_statement_counts_only_for_a_line_the_balance_sheet_shows(
    tmp_path: Path, save_sample: SaveSample, shown: Shown | None, debt: int | None
) -> None:
    """ADR 0056: `LongTermDebt` in a note is not the balance sheet's long-term debt."""
    rows = (
        _row("us-gaap:LongTermDebt", Figure.LONG_TERM_DEBT, shown=shown),
        _row(
            "us-gaap:CashAndCashEquivalentsAtCarryingValue", Figure.CASH, shown=Shown.ON_STATEMENT
        ),
    )

    read = _read(tmp_path, save_sample, rows, _DEBT_IN_A_NOTE)

    figures = _figures(read)
    assert figures.get((Figure.LONG_TERM_DEBT, None, _END), (None,))[0] == debt
    # Cash is a line of the balance sheet, so the marked row gives it.
    assert figures[(Figure.CASH, None, _END)] == (100_123_000, FoundAs.STATED)


# Interest income of 9 million that the sample states in no statement, under a
# net-interest tag, as a note of PPL's does.
_INTEREST_IN_A_NOTE: Mapping[bytes, bytes] = {
    b'<gaap:GrossProfit contextRef="FY2025"': (
        b'<gaap:InterestIncomeExpenseNet contextRef="FY2025" unitRef="U_USD" decimals="-6">'
        b"9000000</gaap:InterestIncomeExpenseNet>\n  "
        b'<gaap:GrossProfit contextRef="FY2025"'
    )
}


@pytest.mark.parametrize(("shown", "net_interest"), [(None, -9 * _M), (Shown.ON_STATEMENT, None)])
def test_a_row_marked_on_statement_counts_only_for_a_line_the_income_statement_shows(
    tmp_path: Path, save_sample: SaveSample, shown: Shown | None, net_interest: int | None
) -> None:
    """ADR 0060: a net-interest tag in a note is not the income statement's net interest."""
    rows = (
        _row(
            "us-gaap:InterestIncomeExpenseNet",
            Figure.NET_INTEREST_EXPENSE,
            direction=Direction.OPPOSITE,
            shown=shown,
        ),
        _row("us-gaap:GrossProfit", Figure.GROSS_PROFIT, shown=Shown.ON_STATEMENT),
    )

    read = _read(tmp_path, save_sample, rows, _INTEREST_IN_A_NOTE)

    figures = _figures(read)
    # Unmarked, the note's income of 9 is read as an expense of -9: the wrong
    # figure the mark keeps out.
    assert figures.get((Figure.NET_INTEREST_EXPENSE, *_FY2025), (None,))[0] == net_interest
    # Gross profit is a line of the income statement, so the marked row gives it.
    assert figures[(Figure.GROSS_PROFIT, *_FY2025)] == (400 * _M, FoundAs.STATED)


# Cost of sales as one line too, which gross profit's sum takes away from revenue.
_COST_AS_ONE_LINE: Mapping[bytes, bytes] = {
    b'<gaap:GrossProfit contextRef="FY2025"': (
        b'<gaap:CostOfGoodsAndServicesSold contextRef="FY2025" unitRef="U_USD" decimals="-6">'
        b"600000000</gaap:CostOfGoodsAndServicesSold>\n  "
        b'<gaap:GrossProfit contextRef="FY2025"'
    )
}


# The same line with an amount that revenue less cost of sales does not give.
_COST_THAT_DOES_NOT_ADD_UP: Mapping[bytes, bytes] = {
    b'<gaap:GrossProfit contextRef="FY2025"': (
        b'<gaap:CostOfGoodsAndServicesSold contextRef="FY2025" unitRef="U_USD" decimals="-6">'
        b"500000000</gaap:CostOfGoodsAndServicesSold>\n  "
        b'<gaap:GrossProfit contextRef="FY2025"'
    )
}


@pytest.mark.parametrize(
    ("change", "found"),
    [
        # Cost of sales is stated only split up: a part without an amount is not zero.
        ({}, []),
        # 1,000 less 600 is the gross profit of 400.
        (_COST_AS_ONE_LINE, []),
        # 1,000 less 500 is not.
        (_COST_THAT_DOES_NOT_ADD_UP, [(400 * _M, 500 * _M)]),
    ],
)
def test_a_sum_is_judged_only_where_the_report_states_every_part(
    tmp_path: Path,
    save_sample: SaveSample,
    change: Mapping[bytes, bytes],
    found: list[tuple[int, int]],
) -> None:
    """ADR 0058: gross profit's sum is revenue less cost of sales."""
    read = _read(tmp_path, save_sample, _ROWS, change)

    assert [
        (each.amount, each.other)
        for each in read.findings
        if each.kind is FindingKind.FILING_SUM_DIFFERS and each.figure == "us-gaap:GrossProfit"
    ] == found


_REVENUE: str = "us-gaap:Revenues"
_COST: str = "us-gaap:CostOfRevenue"
_OTHER_COST: str = "us-gaap:OtherCostAndExpenseOperating"
_GROSS: str = "us-gaap:GrossProfit"


def _sums_that_differ(read: ReadReport) -> list[tuple[str, int, int | None, int | None, str]]:
    """The sums the first pass reports: total, year, stated, added up, section."""
    return [
        (
            each.figure,
            each.last_day.year if each.last_day else 0,
            each.amount,
            each.other,
            each.detail,
        )
        for each in read.findings
        if each.kind is FindingKind.FILING_SUM_DIFFERS
    ]


def test_a_total_whose_sum_fails_in_two_sections_is_reported_once(
    made_up_report: MadeUpReport,
) -> None:
    """A report sums one total in several sections: the first that fails is the one reported."""
    amounts = {_REVENUE: 1000, _COST: 600, _OTHER_COST: 50, _GROSS: 400}
    report = made_up_report(
        "0001001001-26-000001",
        date(2026, 2, 20),
        {2025: amounts},
        [
            # 1,000 less 600 is 400: it holds, and says nothing of the sections after it.
            {_GROSS: {_REVENUE: 1, _COST: -1}},
            # 1,000 alone is not 400.
            {_GROSS: {_REVENUE: 1}},
            # Nor is 1,000 less 50; the total is reported already.
            {_GROSS: {_REVENUE: 1, _OTHER_COST: -1}},
        ],
    )

    read = read_report(report, company_mapping(_ROWS, [_ALPHA]), "Alpha Corp")

    assert _sums_that_differ(read) == [(_GROSS, 2025, 400 * _M, 1000 * _M, "Income statement 2")]


@pytest.mark.parametrize(
    ("gross_2025", "gross_2024", "found"),
    [
        # Both columns hold: 1,000 less 600, and 900 less 500.
        (400, 400, []),
        # The column of the year before does not: it was checked in that year's report.
        (400, 300, []),
        # The report's own column does not.
        (350, 400, [(_GROSS, 2025, 350 * _M, 400 * _M, "Income statement 1")]),
    ],
)
def test_a_sum_is_checked_for_the_reports_own_period_only(
    made_up_report: MadeUpReport,
    gross_2025: int,
    gross_2024: int,
    found: list[tuple[str, int, int, int, str]],
) -> None:
    """ADR 0055: a comparative column is not checked again in the report after."""
    report = made_up_report(
        "0001001001-26-000001",
        date(2026, 2, 20),
        {
            2025: {_REVENUE: 1000, _COST: 600, _GROSS: gross_2025},
            2024: {_REVENUE: 900, _COST: 500, _GROSS: gross_2024},
        },
        [{_GROSS: {_REVENUE: 1, _COST: -1}}],
    )

    read = read_report(report, company_mapping(_ROWS, [_ALPHA]), "Alpha Corp")

    assert _sums_that_differ(read) == found


_DEPRECIATION_AND_AMORTIZATION: str = "us-gaap:DepreciationAndAmortization"
_INTANGIBLES: str = "us-gaap:AmortizationOfIntangibleAssets"
_OPERATING_CASH: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_OPERATING_INCOME: str = "us-gaap:OperatingIncomeLoss"
_STATES_IT: MappingRow = _row(_DEPRECIATION_AND_AMORTIZATION, Figure.DEPRECIATION_AMORTIZATION)
_BESIDE_IT: MappingRow = _row(_INTANGIBLES, Figure.DEPRECIATION_AMORTIZATION, kind=Kind.BESIDE)

# Operating cash flow adds both lines back, each an amount of its own.
_SIDE_BY_SIDE: Mapping[str, Mapping[str, int]] = {
    _OPERATING_CASH: {_DEPRECIATION_AND_AMORTIZATION: 1, _INTANGIBLES: 1}
}


@pytest.mark.parametrize(
    ("rows", "sums", "amount", "found_as"),
    [
        # CME's shape: 100 of depreciation and amortization, and beside it 200 of intangibles.
        ((_STATES_IT, _BESIDE_IT), [_SIDE_BY_SIDE], 300, FoundAs.SUM_OF_PARTS),
        # Operating income takes both away: side by side as well.
        (
            (_STATES_IT, _BESIDE_IT),
            [{_OPERATING_INCOME: {_DEPRECIATION_AND_AMORTIZATION: -1, _INTANGIBLES: -1}}],
            300,
            FoundAs.SUM_OF_PARTS,
        ),
        # No sum joins the two: the second line may be inside the first, as in a note.
        ((_STATES_IT, _BESIDE_IT), [{}], 100, FoundAs.STATED),
        # A sum that adds one and takes the other away does not put them side by side.
        (
            (_STATES_IT, _BESIDE_IT),
            [{_OPERATING_CASH: {_DEPRECIATION_AND_AMORTIZATION: 1, _INTANGIBLES: -1}}],
            100,
            FoundAs.STATED,
        ),
        # The report's sums put the second line inside the first: it is in the 100.
        (
            (_STATES_IT, _BESIDE_IT),
            [{_DEPRECIATION_AND_AMORTIZATION: {_INTANGIBLES: 1}}, _SIDE_BY_SIDE],
            100,
            FoundAs.STATED,
        ),
        # Without the row of the kind nothing is added.
        ((_STATES_IT,), [_SIDE_BY_SIDE], 100, FoundAs.STATED),
    ],
)
def test_a_line_the_reports_sum_adds_beside_the_stated_one_is_part_of_the_figure(
    made_up_report: MadeUpReport,
    rows: tuple[MappingRow, ...],
    sums: Sequence[Mapping[str, Mapping[str, int]]],
    amount: int,
    found_as: FoundAs,
) -> None:
    """ADR 0062: the amortization of intangibles a report shows beside depreciation."""
    report = made_up_report(
        "0001001001-26-000001",
        date(2026, 2, 20),
        {2025: {_DEPRECIATION_AND_AMORTIZATION: 100, _INTANGIBLES: 200, _OPERATING_CASH: 900}},
        sums,
    )

    read = read_report(report, company_mapping(rows, [_ALPHA]), "Alpha Corp")

    (figure,) = read.figures
    assert (figure.figure, figure.value, figure.found_as) == (
        Figure.DEPRECIATION_AMORTIZATION,
        amount * _M,
        found_as,
    )
    # The figure rests on the facts it was made from.
    assert [read.kept[fact].tag for fact in figure.facts] == (
        [_DEPRECIATION_AND_AMORTIZATION, _INTANGIBLES]
        if found_as is FoundAs.SUM_OF_PARTS
        else [_DEPRECIATION_AND_AMORTIZATION]
    )


def test_a_part_another_part_takes_away_is_added_back(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """ADR 0056: gross profit 400 plus the cost of sales its sum takes away is revenue, 1,000."""
    rows = tuple(
        _row(tag, Figure.REVENUE, kind=Kind.PART, at_least=2)
        for tag in ("us-gaap:GrossProfit", "us-gaap:CostOfGoodsAndServicesSold")
    )

    read = _read(tmp_path, save_sample, rows, _COST_AS_ONE_LINE)

    assert _figures(read)[(Figure.REVENUE, *_FY2025)] == (1000 * _M, FoundAs.SUM_OF_PARTS)


def test_a_companys_rows_make_a_tag_a_part_where_the_standard_row_says_it_states(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """ADR 0057: read as the figure the tag gives 400; as the company's part, 400 + 600."""
    standard = _row("us-gaap:GrossProfit", Figure.REVENUE)
    own = tuple(
        _row(tag, Figure.REVENUE, kind=Kind.PART, at_least=2, company=f"SEC:{_ALPHA}")
        for tag in ("us-gaap:GrossProfit", "us-gaap:CostOfGoodsAndServicesSold")
    )

    as_stated = _read(tmp_path, save_sample, (standard,), _COST_AS_ONE_LINE)
    as_a_part = _read(tmp_path, save_sample, (standard, *own), _COST_AS_ONE_LINE)

    assert _figures(as_stated)[(Figure.REVENUE, *_FY2025)] == (400 * _M, FoundAs.STATED)
    assert _figures(as_a_part)[(Figure.REVENUE, *_FY2025)] == (1000 * _M, FoundAs.SUM_OF_PARTS)


def test_a_part_another_part_adds_in_is_dropped(tmp_path: Path, save_sample: SaveSample) -> None:
    """Rule 16: revenue is inside gross profit's amount, so the group gives gross profit alone."""
    rows = tuple(
        _row(tag, Figure.OPERATING_INCOME, kind=Kind.PART)
        for tag in ("us-gaap:GrossProfit", "us-gaap:Revenues")
    )

    read = _read(tmp_path, save_sample, rows)

    assert _figures(read)[(Figure.OPERATING_INCOME, *_FY2025)] == (400 * _M, FoundAs.SUM_OF_PARTS)


@pytest.mark.parametrize(
    ("name", "matches"),
    [
        ("CashAndCashEquivalentsExcludingTimeDeposits", True),
        ("CashCashEquivalentsAndRestrictedCashCurrent", True),
        ("Cash", True),
        ("CashFlowHedgeReserve", False),
        ("RestrictedCash", False),
    ],
)
def test_a_companys_own_cash_line_is_looked_for(name: str, matches: bool) -> None:
    """ADR 0056: Chevron's cash is under its own tag once the restricted-cash row gives none."""
    assert bool(OWN_TAG_PATTERNS[Figure.CASH].search(name)) is matches
