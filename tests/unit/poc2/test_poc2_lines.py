"""Tests for ``pyvalue.poc2.lines``: every line a company states a balance for.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import tag_key
from pyvalue.poc2.lines import (
    Side,
    alternatives,
    assets_and_equity,
    census,
    current_lines,
    found,
    in_order,
    matches,
    name_of,
    parts_of,
    printed_by_parts,
    under_current,
)

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
CURRENT_TOTAL: str = "us-gaap:LiabilitiesCurrent"
LONG_TERM: str = "us-gaap:LongTermDebtNoncurrent"
DEBT_DUE: str = "alph:DebtDueWithinOneYear"
LIABILITIES: str = "us-gaap:Liabilities"
DEPOSITS: str = "us-gaap:Deposits"
NOTE_LINE: str = "us-gaap:ShortTermBorrowings"
BY_KIND_OF_DEBT: str = "us-gaap:ShortTermDebtTypeAxis=us-gaap:CommercialPaperMember"

# The parts the made-up maker's short-term debt is printed by, as its reports
# of 2024 spell them and as those of 2025 do (``conftest.poc2_by_parts``).
DEBT: str = "us-gaap:DebtCurrent"
_BY_SEGMENT: str = "us-gaap:StatementBusinessSegmentsAxis"
_SEGMENTS: str = "srt:ConsolidationItemsAxis=us-gaap:OperatingSegmentsMember"
MAKER_2024: str = f"{_BY_SEGMENT}=alph:MakerMember"
BANK_2024: str = f"{_BY_SEGMENT}=alph:BankMember"
MAKER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:MakerMember"
BANK_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:BankMember"
OTHER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=us-gaap:AllOtherSegmentsMember"

type MakeCompany = Callable[..., CompanyFilings]


def test_every_line_is_listed_once_with_where_it_stands_and_each_day(
    poc2_alpha: CompanyFilings,
) -> None:
    """The lines under current liabilities first, then the balance sheet's others."""
    lines = census(poc2_alpha)

    assert [(line.tag, line.under_current, line.on_sheet) for line in lines] == [
        (PAYABLES, True, True),
        (COMMERCIAL_PAPER, True, True),
        (CURRENT_PART, True, True),
        (CURRENT_TOTAL, False, True),
        (LONG_TERM, False, True),
    ]
    paper = lines[1]
    # Printed in 2024 only: four days, each from the report that shows it.
    assert sorted(paper.by_day) == [
        date(2024, 3, 31),
        date(2024, 6, 30),
        date(2024, 9, 30),
        date(2024, 12, 31),
    ]
    assert paper.by_day[date(2024, 3, 31)].value == 30_000_000
    assert paper.by_day[date(2024, 3, 31)].filing == poc2_alpha.reports[0].printed.report.filing


def test_a_line_of_a_note_is_listed_last_and_said_to_be_on_no_sheet(
    poc2_company: MakeCompany,
) -> None:
    """What a balance sheet does not show is most of what a company states."""
    filings = poc2_company(
        {2025: {PAYABLES: (60, 60, 60, 60)}},
        notes={2025: {NOTE_LINE: (7, 7, 7, 9)}},
        labels={NOTE_LINE: "Short-term borrowings", PAYABLES: "Accounts payable"},
    )

    lines = census(filings)

    assert [(line.label, line.on_sheet) for line in lines] == [
        ("Accounts payable", True),
        ("Short-term borrowings", False),
    ]
    assert lines[1].text == "short-term borrowings us-gaap:shorttermborrowings"


def test_the_current_liabilities_are_what_the_sheet_adds_up_however_deep(
    poc2_company: MakeCompany,
) -> None:
    """A part may be a sum itself: debt due within a year, of paper and the current part."""
    filings = poc2_company(
        {
            2025: {
                COMMERCIAL_PAPER: (30, 30, 30, 30),
                CURRENT_PART: (20, 20, 20, 20),
                DEBT_DUE: (50, 50, 50, 50),
                PAYABLES: (50, 50, 50, 50),
                CURRENT_TOTAL: (100, 100, 100, 100),
                LONG_TERM: (400, 400, 400, 400),
            }
        },
        sums={CURRENT_TOTAL: (DEBT_DUE, PAYABLES), DEBT_DUE: (COMMERCIAL_PAPER, CURRENT_PART)},
    )

    assert under_current(filings.reports[0]) == {
        "own:DebtDueWithinOneYear",
        PAYABLES,
        COMMERCIAL_PAPER,
        CURRENT_PART,
    }
    # The sum of the current liabilities is shown with its lines, and last.
    assert [line.tag for line in current_lines(census(filings))][-1] == CURRENT_TOTAL
    assert LONG_TERM not in {line.tag for line in current_lines(census(filings))}


def test_a_sheet_without_a_current_part_gives_all_its_liabilities(
    poc2_company: MakeCompany,
) -> None:
    """A bank's and a lender's balance sheet: what is under 'current' is every liability."""
    filings = poc2_company(
        {2025: {DEPOSITS: (9, 9, 9, 9), LONG_TERM: (4, 4, 4, 4), LIABILITIES: (13, 13, 13, 13)}},
        sums={LIABILITIES: (DEPOSITS, LONG_TERM)},
    )

    assert under_current(filings.reports[0]) == {DEPOSITS, LONG_TERM}


def test_a_company_whose_sheets_state_no_sum_shows_every_line_of_the_sheet(
    poc2_company: MakeCompany,
) -> None:
    """Nothing says what is current: the agent is shown the whole sheet."""
    filings = poc2_company({2025: {PAYABLES: (1, 1, 1, 1), LONG_TERM: (4, 4, 4, 4)}})

    assert {line.tag for line in current_lines(census(filings))} == {PAYABLES, LONG_TERM}


def test_a_search_takes_words_and_alternatives_and_no_wildcard() -> None:
    """Every word of one alternative, each found inside longer words."""
    wanted = alternatives("Commercial Paper | current portion debt |  ")

    assert wanted == (("commercial", "paper"), ("current", "portion", "debt"))
    assert matches("commercial paper us-gaap:commercialpaper", wanted)
    assert matches("current portion of long-term debt us-gaap:longtermdebtcurrent", wanted)
    # A part of a word is found: no wildcard sign is needed.
    assert matches("short-term borrowings us-gaap:shorttermborrowings", alternatives("borrow"))
    assert not matches("accounts payable us-gaap:accountspayablecurrent", wanted)
    # A wildcard sign is no sign: it is looked for as it is written.
    assert not matches("short-term borrowings", alternatives("borrow*"))
    assert alternatives(" | ") == ()


def test_lines_are_found_by_their_printed_name_or_their_tag(poc2_alpha: CompanyFilings) -> None:
    """One search for two wordings."""
    lines = census(poc2_alpha)

    assert [line.tag for line in found(lines, "commercial | longtermdebtcurrent")] == [
        COMMERCIAL_PAPER,
        CURRENT_PART,
    ]
    assert found(lines, "dividends") == ()
    assert name_of(CURRENT_TOTAL) == "LiabilitiesCurrent"


def test_a_line_printed_by_parts_only_is_listed_once_for_each_part(
    poc2_by_parts: CompanyFilings,
) -> None:
    """ADR 0140: Ford's debt payable within one year is on every balance sheet, by parts."""
    parts = printed_by_parts(poc2_by_parts)

    # The company as a whole states no such balance, so the list of its
    # lines alone would leave the debt out.
    assert DEBT not in {line.tag for line in census(poc2_by_parts)}
    assert {line.part for line in parts} == {
        MAKER_2024,
        BANK_2024,
        MAKER_2025,
        BANK_2025,
        OTHER_2025,
    }
    assert all(line.tag == DEBT and line.under_current and line.on_sheet for line in parts)
    assert all(line.label == "Debt payable within one year" for line in parts)
    by_part = {line.part: line for line in parts}
    assert by_part[MAKER_2024].written == f"{DEBT}[{MAKER_2024}]"
    assert sorted(by_part[MAKER_2024].by_day) == [
        date(2024, 3, 31),
        date(2024, 6, 30),
        date(2024, 9, 30),
        date(2024, 12, 31),
    ]
    assert {each.value for each in by_part[BANK_2025].by_day.values()} == {950_000_000}
    # The third part is printed from the third quarter of 2025 on.
    assert sorted(by_part[OTHER_2025].by_day) == [date(2025, 9, 30), date(2025, 12, 31)]


def test_a_part_is_found_by_its_name_and_listed_beside_the_lines_of_the_whole_company(
    poc2_by_parts: CompanyFilings,
) -> None:
    """A search looks in the part too; the list keeps the lines under current liabilities first."""
    parts = printed_by_parts(poc2_by_parts)
    listed = in_order((*census(poc2_by_parts), *parts))

    assert {line.part for line in found(parts, "bankmember")} == {BANK_2024, BANK_2025}
    assert [line.tag for line in listed[:6]] == [PAYABLES, DEBT, DEBT, DEBT, DEBT, DEBT]
    assert listed[-1].tag == CURRENT_TOTAL
    assert len(current_lines(listed)) == 7


def test_a_part_stated_beside_the_whole_line_is_no_line_of_the_list(
    poc2_company: MakeCompany,
) -> None:
    """A company states hundreds of balances by a part in its notes: a tag's parts are asked for."""
    filings = poc2_company(
        {2025: {NOTE_LINE: (40, 40, 40, 40), PAYABLES: (1, 1, 1, 1)}},
        parts={2025: {NOTE_LINE: {BY_KIND_OF_DEBT: (12, 12, 12, 12)}}},
    )

    asked = parts_of(filings, {tag_key(NOTE_LINE)})

    assert printed_by_parts(filings) == ()
    assert [(line.written, len(line.by_day)) for line in asked] == [
        (f"{NOTE_LINE}[{BY_KIND_OF_DEBT}]", 4)
    ]
    assert parts_of(filings, {tag_key(PAYABLES)}) == ()


def test_a_line_says_whether_a_balance_sheet_counts_it_among_assets_or_equity(
    poc2_company: Callable[..., CompanyFilings],
) -> None:
    """ADR 0141: such a line is never money owed, however deep in the sum it stands."""
    filings = poc2_company(
        {
            2025: {
                "us-gaap:Cash": (5, 5, 5, 5),
                "us-gaap:AssetsCurrent": (5, 5, 5, 5),
                "us-gaap:Assets": (500, 500, 500, 500),
                "us-gaap:LongTermDebtCurrent": (7, 7, 7, 7),
                "us-gaap:LiabilitiesCurrent": (7, 7, 7, 7),
                "us-gaap:TreasuryStockValue": (2, 2, 2, 2),
                "us-gaap:StockholdersEquity": (493, 493, 493, 493),
                # A line no sum of the balance sheet holds: nothing says what it is.
                "alph:OtherBalance": (1, 1, 1, 1),
            }
        },
        notes={2025: {"us-gaap:Goodwill": (40, 40, 40, 40)}},
        sums={
            "us-gaap:Assets": ("us-gaap:AssetsCurrent",),
            "us-gaap:AssetsCurrent": ("us-gaap:Cash",),
            "us-gaap:LiabilitiesCurrent": ("us-gaap:LongTermDebtCurrent",),
            "us-gaap:StockholdersEquity": ("us-gaap:TreasuryStockValue",),
        },
    )

    by_tag = {line.tag: line.asset_or_equity for line in census(filings)}

    assert by_tag == {
        "us-gaap:Cash": True,
        "us-gaap:AssetsCurrent": True,
        "us-gaap:Assets": True,
        "us-gaap:TreasuryStockValue": True,
        "us-gaap:StockholdersEquity": True,
        "us-gaap:LongTermDebtCurrent": False,
        "us-gaap:LiabilitiesCurrent": False,
        "alph:OtherBalance": False,
        # A note's line stands in no sum of the balance sheet.
        "us-gaap:Goodwill": False,
    }
    assert "us-gaap:cash" in {key.lower() for key in assets_and_equity(filings.reports[0])}


def test_the_assets_a_balance_sheet_prints_by_parts_are_a_list_of_their_own(
    poc2_company: MakeCompany,
) -> None:
    """PACCAR prints its cash for its trucks and for its financial services only (ADR 0143)."""
    cash, assets = "us-gaap:Cash", "us-gaap:Assets"
    filings = poc2_company(
        {2025: {assets: (100, 100, 100, 100), PAYABLES: (1, 1, 1, 1)}},
        parts={2025: {cash: {MAKER_2025: (30, 30, 30, 30), BANK_2025: (5, 5, 5, 5)}}},
        sums={assets: (cash,)},
    )

    parts = printed_by_parts(filings, Side.OWNED)

    assert {line.written for line in parts} == {f"{cash}[{MAKER_2025}]", f"{cash}[{BANK_2025}]"}
    assert all(line.asset_or_equity and line.on_sheet for line in parts)
    # They are no liability: a conversation on a debt never lists them.
    assert printed_by_parts(filings) == ()


def test_a_line_says_whether_it_stands_in_equity_or_beside_it(poc2_company: MakeCompany) -> None:
    """ADR 0144: redeemable interests are in neither sum; a total no sum explains is equity too."""
    equity, group = "us-gaap:StockholdersEquity", "us-gaap:MinorityInterest"
    total = "us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"
    redeemable = "us-gaap:RedeemableNoncontrollingInterestEquityCarryingAmount"
    foot = "us-gaap:LiabilitiesAndStockholdersEquity"
    tags = (equity, group, redeemable, foot, LIABILITIES, LONG_TERM, PAYABLES, CURRENT_TOTAL)
    amounts = dict.fromkeys(tags, (1, 1, 1, 1))
    filings = poc2_company(
        {2025: amounts},
        notes={2025: {total: (2, 2, 2, 2)}},
        sums={
            foot: (LIABILITIES, redeemable, equity),
            LIABILITIES: (CURRENT_TOTAL, LONG_TERM),
            CURRENT_TOTAL: (PAYABLES,),
            equity: (group,),
        },
    )

    lines = census(filings)

    assert {line.tag for line in lines if line.in_equity} == {equity, group, total}
    assert {line.tag for line in lines if line.beside_equity} == {redeemable}
    assert [line.tag for line in lines if line.is_both_sides_total] == [foot]


def test_preferred_stock_printed_by_series_only_is_on_the_owners_side(
    poc2_company: MakeCompany,
) -> None:
    """The parts of a line between the liabilities and equity are listed for equity alone."""
    preferred, foot = (
        "us-gaap:TemporaryEquityCarryingAmountAttributableToParent",
        "us-gaap:LiabilitiesAndStockholdersEquity",
    )
    series = "us-gaap:StatementClassOfStockAxis=alph:SeriesBMember"
    filings = poc2_company(
        {2025: {foot: (100, 100, 100, 100), PAYABLES: (1, 1, 1, 1)}},
        parts={2025: {preferred: {series: (30, 30, 30, 30)}}},
        sums={foot: (preferred,)},
    )

    (part,) = printed_by_parts(filings, Side.OWNERS)

    assert part.written == f"{preferred}[{series}]" and part.beside_equity and not part.in_equity
    assert printed_by_parts(filings, Side.OWNED) == printed_by_parts(filings) == ()
