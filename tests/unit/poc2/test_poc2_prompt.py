"""Tests for what the model is told: ``pyvalue.poc2.prompt`` and the words of a figure.

Author: Emre Tezel
"""

from collections.abc import Callable

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.operating_profit import OPERATING_PROFIT
from pyvalue.poc2.prompt import SYSTEM_KIND, budget_words, figure_opening, period_opening
from pyvalue.poc2.tools import desk_of
from pyvalue.poc2.views import TAGS_HEAD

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


def test_the_model_is_told_which_lines_the_opening_lists_and_where_the_others_are() -> None:
    """The opening lists the lines that can be the figure, and then every tag (ADR 0151).

    Version 5 listed the lines that can be the figure and counted the others
    (ADR 0141). A line whose name did not say what it is was among those
    counted, and the agent did not see it. Version 6 says that the last list
    is picked by nothing, and what it is for.
    """
    assert SHORT_TERM_DEBT.version == "6"
    assert "- the lines that can be short-term debt, with the days each is stated on" in SYSTEM_DEBT
    assert "- every tag of the company's reports, each once, whatever its name" in SYSTEM_DEBT
    assert "look through the last for a line of short-term debt they do not show" in SYSTEM_DEBT
    assert "are not in that list" not in SYSTEM_DEBT


def test_the_model_is_shown_a_line_printed_by_parts_and_told_how_to_name_it(
    poc2_by_parts: CompanyFilings,
) -> None:
    """ADR 0140: the opening words hold the parts, on every wanted day and in the list."""
    desk = desk_of(poc2_by_parts)
    part = "us-gaap:DebtCurrent[us-gaap:StatementBusinessSegmentsAxis=alph:BankMember]"

    opening = figure_opening(
        SHORT_TERM_DEBT, desk.filings, desk.listed(SHORT_TERM_DEBT), desk.days, desk.tags, 32
    )

    assert (
        "is in the first two lists once for each part, as tag[part] and marked 'by part'"
        in SYSTEM_DEBT
    )
    assert "name every spelling in the one line read as 'sum'" in SYSTEM_DEBT
    assert "name the larger only" in SYSTEM_DEBT
    # Once on every wanted day, and once in the list of the lines that can be the figure.
    assert opening.count(f"| {part} | current liabilities, by part |") == 2
    # The list of every tag has the tag once, and says how many parts it has.
    assert (
        "Debt payable within one year | us-gaap:DebtCurrent | balance sheet | day | 5"
        in opening.partition(TAGS_HEAD)[2]
    )
    assert f"| {part} | current liabilities, by part | 900 | 900 | 900 | 900 | - |" in opening


def test_an_opening_on_a_balance_ends_with_every_tag_and_then_the_requests_it_may_take(
    poc2_alpha: CompanyFilings,
) -> None:
    """ADR 0151: the tables picked by name first, then the list that nothing picks."""
    desk = desk_of(poc2_alpha)

    opening = figure_opening(
        SHORT_TERM_DEBT, desk.filings, desk.listed(SHORT_TERM_DEBT), desk.days, desk.tags, 32
    )
    tables, _, rest = opening.partition(TAGS_HEAD)

    assert "THE LINES UNDER CURRENT LIABILITIES" in tables and "THE LINES THAT CAN BE" in tables
    assert rest.startswith(", each once, whatever its name: 6 tags. Any of them can be named")
    assert "one that states nothing for short-term debt is refused" in rest
    # Revenue can be no debt and states no balance: it is a tag all the same.
    assert "us-gaap:Revenues" not in tables
    assert (
        "Revenues | us-gaap:Revenues | period | 2024-01-01 to 2025-12-31 | 400 for 12 months"
        in (rest)
    )
    assert rest.endswith(budget_words(32))
    assert "more lines, which are not listed here" not in opening


def test_an_opening_on_a_period_ends_with_the_same_list(
    poc2_earner: Callable[..., CompanyFilings],
) -> None:
    """The list is the same for every figure: a balance is in it beside a period's amount."""
    filings = poc2_earner({2025: {"us-gaap:OperatingIncomeLoss": (25, 25, 25, 25)}})
    desk = desk_of(filings, (OPERATING_PROFIT,))
    flows = desk.flows_of(OPERATING_PROFIT)

    opening = period_opening(
        OPERATING_PROFIT, desk.filings, flows.lines, flows.calendar, desk.tags, 12
    )
    on_a_balance = figure_opening(
        SHORT_TERM_DEBT, desk.filings, desk.listed(SHORT_TERM_DEBT), desk.days, desk.tags, 12
    )

    assert opening.count(TAGS_HEAD) == 1 and opening.endswith(budget_words(12))
    assert "more lines for a period, which are not listed here" not in opening
    # But for the figure the head names, the two lists are the same bytes.
    assert (
        opening.partition(TAGS_HEAD)[2].replace("operating profit", "short-term debt")
        == (on_a_balance.partition(TAGS_HEAD)[2])
    )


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
