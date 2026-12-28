"""Tests for what the model is told: ``pyvalue.poc2.prompt`` and the words of a figure.

Author: Emre Tezel
"""

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.prompt import SYSTEM_KIND, budget_words, figure_opening
from pyvalue.poc2.tools import desk_of

# The words of the one figure there is, as the tests below read them.
MEANING: str = SHORT_TERM_DEBT.meaning
SYSTEM_DEBT: str = SHORT_TERM_DEBT.system


def test_the_model_is_told_what_short_term_debt_is_and_what_it_is_for() -> None:
    """The meaning is the lasting part of the work (ADR 0138)."""
    assert MEANING in SYSTEM_DEBT
    assert SHORT_TERM_DEBT.name == "short-term debt"
    assert "A lease is no borrowing" not in SYSTEM_DEBT
    assert "a lease is no borrowing" in MEANING
    assert "debt plus equity less cash" in SYSTEM_DEBT
    assert "You never type an amount" in SYSTEM_DEBT


def test_the_model_is_told_to_follow_the_balance_sheets_own_split() -> None:
    """The rule of the first run on the picked companies (prompt version 2).

    McDonald's keeps commercial paper inside its long-term debt line, and
    Northern Trust the advances that fall due within a year: named as
    short-term debt they would be counted twice, since the screen adds
    short-term and long-term debt.
    """
    assert "Follow the balance sheet's own split between current and long-term." in SYSTEM_DEBT
    assert "naming them here would count them twice" in SYSTEM_DEBT
    # And a borrowing that only a sentence states is looked for before 'none'.
    assert "Before you answer 'none', search every report" in SYSTEM_DEBT


def test_the_model_is_told_what_counts_on_a_balance_sheet_without_a_current_part() -> None:
    """The rule of the second run of the sample (prompt version 3).

    PulteGroup prints all its liabilities in one list. One run read its
    financial-services debt, the next named its senior notes and its term
    loan too, and was wrong on every day.
    """
    assert "Where the balance sheet has no current part" in SYSTEM_DEBT
    assert "Its notes, term loans, senior notes and other long-term borrowings" in SYSTEM_DEBT


def test_the_model_is_told_that_a_sum_is_a_sum_and_a_day_has_one_line() -> None:
    """The answer form of ADR 0140 (prompt version 4).

    Ford's agent took a sum of parts to need every part, and a second line
    to be added to the first: the words did not say otherwise, and code did
    neither.
    """
    assert "also where a tag is named for a part of the company" in SYSTEM_DEBT
    assert "Each day is read from one line." in SYSTEM_DEBT
    assert "a line neither adds to another nor replaces it" in SYSTEM_DEBT
    assert "Name every tag the line has had in one line read as 'sum'" in SYSTEM_DEBT


def test_the_model_is_told_which_lines_the_opening_lists_and_how_to_see_the_others() -> None:
    """The opening lists the lines that can be the figure (ADR 0141, prompt version 5).

    Told that it sees every line, an agent would take a line that is not
    listed for a line that is not there.
    """
    assert SHORT_TERM_DEBT.version == "5"
    assert "- the lines that can be short-term debt, with the days each is stated on" in SYSTEM_DEBT
    assert "The lines of assets, of equity and of the other notes are not in that list" in (
        SYSTEM_DEBT
    )
    assert "list_lines with no words lists every line the company states a" in SYSTEM_DEBT
    assert "every line it states a balance for anywhere" not in SYSTEM_DEBT


def test_the_model_is_shown_a_line_printed_by_parts_and_told_how_to_name_it(
    poc2_by_parts: CompanyFilings,
) -> None:
    """ADR 0140: the opening words hold the parts, on every wanted day and in the list."""
    desk = desk_of(poc2_by_parts)
    part = "us-gaap:DebtCurrent[us-gaap:StatementBusinessSegmentsAxis=alph:BankMember]"

    opening = figure_opening(
        SHORT_TERM_DEBT, desk.filings, desk.listed(SHORT_TERM_DEBT), desk.days, 32
    )

    assert "is in both lists once for each part, as tag[part] and marked 'by part'" in SYSTEM_DEBT
    assert "name every spelling in the one line read as 'sum'" in SYSTEM_DEBT
    assert "name the larger only" in SYSTEM_DEBT
    # Once on every wanted day, and once in the list of every line.
    assert opening.count(f"| {part} | current liabilities, by part |") == 2
    assert f"| {part} | current liabilities, by part | 900 | 900 | 900 | 900 | - |" in opening


def test_the_model_is_told_the_kinds_and_that_negative_equity_is_none() -> None:
    """The author's decisions 3 and 4 of ADR 0139."""
    for kind in ("ordinary", "lender_or_insurer", "lending_arm", "client_money_in_cash"):
        assert f"- {kind}:" in SYSTEM_KIND
    assert "- large_stakes:" in SYSTEM_KIND
    assert "Negative or small equity" in SYSTEM_KIND
    assert budget_words(32).startswith("You may make 32 requests in this conversation")


def test_the_model_is_told_that_a_genuine_business_stays() -> None:
    """The author's rule of 2026-12-28 (ADR 0142): the agent decides, and by no size.

    Caterpillar was left out for its lending arm in three runs of three, and
    Sempra for its stake in Oncor in two of three.
    """
    assert "What decides is the business itself" in SYSTEM_KIND
    assert "A company with a genuine business of its own stays" in SYSTEM_KIND
    assert "So a lending_arm stays, however large the arm's receivables and debt are" in SYSTEM_KIND
    assert "A company of large_stakes stays where it runs a real business of its own" in SYSTEM_KIND
    # A lender is still left out, and is not to be taken for a maker.
    assert "Always left out." in SYSTEM_KIND
    assert "A company that earns its living by lending is no maker with an arm" in SYSTEM_KIND
