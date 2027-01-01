"""Tests for ``pyvalue.poc2.tags``: every tag of a company's reports, each once (ADR 0151).

The list is what makes a line whose name does not say what it is a
candidate all the same, so its tests are about what it holds: a tag of each
statement and of the notes, a tag stated for parts only, and nothing twice.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date
from pathlib import Path

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from pyvalue.poc.filings import CompanyFilings, Report, pages_only_report
from pyvalue.poc.mapping import tag_key
from pyvalue.poc2.tags import Newest, Stands, Tag, every_tag

REVENUE: str = "us-gaap:Revenues"
OPERATING: str = "us-gaap:OperatingIncomeLoss"
CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"
MONEY: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
TOTAL_ASSETS: str = "us-gaap:Assets"
DEBT: str = "us-gaap:DebtCurrent"
# What only a note states: a balance, and an amount for a period.
SECURITIES: str = "us-gaap:AvailableForSaleSecuritiesDebtSecurities"
LEASE_COST: str = "us-gaap:OperatingLeaseCost"
MAKER: str = "us-gaap:StatementBusinessSegmentsAxis=alph:MakerMember"
BANK: str = "us-gaap:StatementBusinessSegmentsAxis=alph:BankMember"

_MILLION: int = 1_000_000

type MakeReport = Callable[..., Report]
type MakeFilings = Callable[[Sequence[Report]], CompanyFilings]
type MakeCompany = Callable[..., CompanyFilings]


def _by_tag(tags: Sequence[Tag]) -> dict[str, Tag]:
    """Return some tags by how each is written."""
    return {each.tag: each for each in tags}


def _year(year: int) -> tuple[date, date]:
    return date(year, 1, 1), date(year, 12, 31)


def test_every_tag_is_listed_once_with_where_it_stands(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """A tag of each statement, and what only a note states: a balance and a period's amount."""
    first, last = _year(2025)
    filings = poc_filings(
        [
            poc_report(
                "10-K",
                date(2026, 2, 1),
                {
                    (first, last): {REVENUE: 400, OPERATING: 90, CAPEX: 50},
                    (None, last): {MONEY: 110, TOTAL_ASSETS: 300},
                },
                notes={(None, last): {SECURITIES: 30}, (first, last): {LEASE_COST: 7}},
                labels={MONEY: "Cash and cash equivalents", SECURITIES: "Debt securities"},
            )
        ]
    )

    tags = every_tag(filings)
    found = _by_tag(tags)

    assert len(tags) == len(found) == 7
    assert {tag: (each.stands, each.of_a_period) for tag, each in found.items()} == {
        MONEY: (Stands.BALANCE_SHEET, False),
        TOTAL_ASSETS: (Stands.BALANCE_SHEET, False),
        REVENUE: (Stands.INCOME_STATEMENT, True),
        OPERATING: (Stands.INCOME_STATEMENT, True),
        CAPEX: (Stands.CASH_FLOW, True),
        SECURITIES: (Stands.NOTE, False),
        LEASE_COST: (Stands.NOTE, True),
    }
    # The balance sheet first, then the two other statements, then the notes;
    # each group by its printed name, and a tag without one by its own.
    assert [each.tag for each in tags] == [
        TOTAL_ASSETS,
        MONEY,
        OPERATING,
        REVENUE,
        CAPEX,
        SECURITIES,
        LEASE_COST,
    ]
    cash = found[MONEY]
    assert (cash.label, cash.first, cash.last) == ("Cash and cash equivalents", last, last)
    assert cash.newest == Newest(110 * _MILLION, None) and not cash.by_parts_only
    # A period is stated from its first day to its last.
    assert (found[REVENUE].first, found[REVENUE].last) == (first, last)
    assert found[REVENUE].newest == Newest(400 * _MILLION, 12)


def test_the_newest_report_has_the_last_word_on_a_tags_name_and_amount(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """A company's own tag under two prefixes is one tag (``mapping.tag_key``), written anew."""
    filings = poc_filings(
        [
            poc_report(
                "10-K",
                date(2025, 2, 1),
                {
                    _year(2024): {REVENUE: 300},
                    (None, date(2024, 12, 31)): {"alfa:ReserveBalances": 35},
                },
                labels={"alfa:ReserveBalances": "Deposits at the reserve bank"},
            ),
            poc_report(
                "10-K",
                date(2026, 2, 1),
                {
                    _year(2025): {REVENUE: 400},
                    (None, date(2025, 12, 31)): {"alph:ReserveBalances": 40},
                },
                labels={"alph:ReserveBalances": "Balances at the reserve bank"},
            ),
        ]
    )

    tags = every_tag(filings)
    (reserve,) = [each for each in tags if each.key == tag_key("alph:ReserveBalances")]

    assert [each.tag for each in tags] == ["alph:ReserveBalances", REVENUE]
    assert (reserve.tag, reserve.label) == ("alph:ReserveBalances", "Balances at the reserve bank")
    assert (reserve.first, reserve.last) == (date(2024, 12, 31), date(2025, 12, 31))
    assert reserve.newest == Newest(40 * _MILLION, None)


def test_a_periods_newest_amount_is_that_of_the_longest_period_ending_last(
    poc_report: MakeReport, poc_filings: MakeFilings
) -> None:
    """A quarterly report states its quarter and the year to date for the same last day."""
    to_date = (date(2025, 1, 1), date(2025, 9, 30))
    quarter = (date(2025, 7, 1), date(2025, 9, 30))
    filings = poc_filings(
        [
            poc_report(
                "10-Q",
                date(2025, 11, 1),
                {
                    to_date: {REVENUE: 300, OPERATING: 90},
                    quarter: {REVENUE: 100, OPERATING: 30},
                },
            )
        ]
    )

    operating = _by_tag(every_tag(filings))[OPERATING]

    # The months say which of the two amounts this is.
    assert operating.newest == Newest(90 * _MILLION, 9)
    assert (operating.first, operating.last) == (date(2025, 1, 1), date(2025, 9, 30))


def test_a_tag_stated_for_parts_only_has_no_amount_and_counts_its_parts(
    poc2_by_parts: CompanyFilings,
) -> None:
    """A maker with a bank arm prints its debt due within a year by parts only (ADR 0140)."""
    tags = every_tag(poc2_by_parts)
    debt = _by_tag(tags)[DEBT]

    assert debt.by_parts_only and debt.newest is None
    assert debt.label == "Debt payable within one year"
    # Two parts in 2024, spelled otherwise in 2025, and a third part since then.
    assert debt.parts == 5
    assert debt.stands is Stands.BALANCE_SHEET and not debt.of_a_period
    assert (debt.first, debt.last) == (date(2024, 3, 31), date(2025, 12, 31))
    # Such a tag comes after every tag that is stated for the company.
    assert tags[-1] is debt and not any(each.by_parts_only for each in tags[:-1])


def test_a_tag_stated_whole_in_one_year_and_by_parts_in_another_is_a_tag_of_the_whole(
    poc2_company: MakeCompany,
) -> None:
    """Its amount and its days are those stated for the company; its parts are counted beside."""
    filings = poc2_company(
        {2024: {DEBT: (70, 70, 70, 70)}, 2025: {TOTAL_ASSETS: (300, 300, 300, 300)}},
        parts={2025: {DEBT: {MAKER: (30, 30, 30, 30), BANK: (45, 45, 45, 45)}}},
    )

    debt = _by_tag(every_tag(filings))[DEBT]

    assert not debt.by_parts_only and debt.parts == 2
    assert debt.newest == Newest(70 * _MILLION, None)
    assert (debt.first, debt.last) == (date(2024, 3, 31), date(2024, 12, 31))


def test_a_line_moved_from_the_balance_sheet_into_a_note_still_stands_on_the_sheet(
    poc2_company: MakeCompany,
) -> None:
    """A statement of any report is enough, also where the newest report prints it in a note."""
    filings = poc2_company(
        {2024: {SECURITIES: (30, 30, 30, 30)}, 2025: {TOTAL_ASSETS: (300, 300, 300, 300)}},
        notes={2025: {SECURITIES: (25, 25, 25, 25)}},
    )

    securities = _by_tag(every_tag(filings))[SECURITIES]

    assert securities.stands is Stands.BALANCE_SHEET
    assert securities.newest == Newest(25 * _MILLION, None)


def test_a_report_in_pages_only_has_no_tags(
    save_pages_only: Callable[[Path, str], Path],
    poc_report: MakeReport,
    poc_filings: MakeFilings,
    tmp_path: Path,
) -> None:
    """Nor has a company without a report; what such a report prints is quoted from its page."""
    pages = pages_only_report(save_pages_only(tmp_path, "10-K"), "Alpha")
    assert pages is not None
    tagged = poc_report("10-K", date(2026, 2, 1), {_year(2025): {REVENUE: 400}})

    assert every_tag(poc_filings([])) == ()
    assert every_tag(poc_filings([pages])) == ()
    assert [each.tag for each in every_tag(poc_filings([pages, tagged]))] == [REVENUE]


def test_the_same_reports_give_the_same_list(poc2_by_parts: CompanyFilings) -> None:
    """Nothing in the list's order is left to chance."""
    assert every_tag(poc2_by_parts) == every_tag(poc2_by_parts)


# The tags of the made-up reports below, and where a report may state each:
# on its balance sheet, on its income statement, in a note as a balance or as
# a period's amount, or on its balance sheet for two parts of the company only.
_POOL: tuple[str, ...] = tuple(f"alph:Line{letter}" for letter in "ABCDEF")
_PLACES: tuple[str, ...] = ("sheet", "income", "note", "note of a period", "parts")

_placed: st.SearchStrategy[Mapping[str, str]] = st.dictionaries(
    st.sampled_from(_POOL), st.sampled_from(_PLACES), max_size=len(_POOL)
)


def _stating(poc_report: MakeReport, year: int, placed: Mapping[str, str]) -> Report:
    """Build a yearly report that states each tag where it is placed."""
    first, last = _year(year)

    def at(place: str) -> dict[str, int]:
        return {tag: 10 for tag, where in placed.items() if where == place}

    return poc_report(
        "10-K",
        date(year + 1, 2, 1),
        {(first, last): {REVENUE: 100, **at("income")}, (None, last): at("sheet")},
        notes={(None, last): at("note"), (first, last): at("note of a period")},
        parts={(None, last): {tag: {MAKER: 4, BANK: 6} for tag in at("parts")}},
    )


@settings(
    max_examples=60, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(first_year=_placed, second_year=_placed)
def test_no_tag_is_missing_from_the_list_and_none_is_in_it_twice(
    poc_report: MakeReport,
    poc_filings: MakeFilings,
    first_year: Mapping[str, str],
    second_year: Mapping[str, str],
) -> None:
    """Whatever two reports state and where: the list is what they state, each tag once."""
    filings = poc_filings(
        [_stating(poc_report, 2024, first_year), _stating(poc_report, 2025, second_year)]
    )
    # What a report states for the company, and for a part of it, as the load
    # reads it: a tag by what it is matched by and whether it is of a period.
    whole = {
        (key, first_day is not None)
        for report in filings.reports
        for (key, first_day, _) in report.facts
    }
    by_part = {
        (key, first_day is not None)
        for report in filings.reports
        for (key, _, first_day, _) in report.parts
    }

    tags = every_tag(filings)
    listed = [(each.key, each.of_a_period) for each in tags]

    assert len(listed) == len(set(listed))
    assert set(listed) == whole | by_part
    assert {(each.key, each.of_a_period) for each in tags if each.by_parts_only} == by_part - whole
