"""Tests for ``pyvalue.poc2.lines``: every line a company states a balance for.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.lines import (
    alternatives,
    census,
    current_lines,
    found,
    matches,
    name_of,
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
