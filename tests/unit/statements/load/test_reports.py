"""Tests for ``pyvalue.statements.load.reports``: one report's first pass (ADR 0049, ADR 0055).

The report is the sample of ``tests/fixtures/xbrl``: Alpha Corp's year 2025,
described case by case in its README.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping
from datetime import date
from pathlib import Path

import pytest

from pyvalue.db import FoundAs
from pyvalue.sources.sec import read_saved_report
from pyvalue.statements.decisions.mapping import Direction, Kind, MappingRow, Sign
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.reports import Counted, ReadReport, company_mapping, read_report
from pyvalue.statements.load.result import FindingKind

# The helper of tests/conftest.py that saves the sample report as a zip.
type SaveSample = Callable[[Path, str, date, str, Mapping[bytes, bytes]], Path]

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
) -> MappingRow:
    """A row of the mapping file."""
    return MappingRow(
        tag, figure, Kind.STATES, order, 1, direction, company, sign, "", date(2026, 12, 7), "test"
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
