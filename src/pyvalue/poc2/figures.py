"""The figures of the second trial, and the first of them: total debt (ADR 0141).

The trial began with one figure, and its code named that figure everywhere.
A figure is now a description that the conversation, the answer's form, the
reading and the doubts are handed: what it is called, what the model is told
it means, and where on a balance sheet its lines stand. A second figure is a
second description, and no second copy of the code. Total debt is described
here, and every other figure in a module of its own. The figure the trial
began with, short-term debt, is read by no gate and was taken out (ADR 0164).

The words hold no list of tags: which lines a company prints is for the
agent to see (ADR 0138). Each figure's words have a version of their own, so
that a change to one figure's words does not make another be asked again.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence

from pyvalue.poc2.borrowing import (
    liabilities_held_for_sale,
    speaks_of_a_financing_obligation,
    speaks_of_a_repurchase_agreement,
    speaks_of_borrowing,
    speaks_of_something_else,
)
from pyvalue.poc2.cash import CASH
from pyvalue.poc2.cost_of_revenue import COST_OF_REVENUE
from pyvalue.poc2.depreciation import DEPRECIATION
from pyvalue.poc2.equity import EQUITY
from pyvalue.poc2.income_tax import INCOME_TAX
from pyvalue.poc2.interest_expense import INTEREST_EXPENSE
from pyvalue.poc2.lines import Line
from pyvalue.poc2.net_income import NET_INCOME
from pyvalue.poc2.operating_cash_flow import OPERATING_CASH_FLOW
from pyvalue.poc2.operating_profit import OPERATING_PROFIT
from pyvalue.poc2.pretax_income import PRETAX_INCOME
from pyvalue.poc2.revenue import REVENUE
from pyvalue.poc2.share_count import SHARE_COUNT
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.statements.figures import Figure


def _among_liabilities(line: Line) -> bool:
    """Say whether a balance sheet prints a line outside its assets and its equity."""
    return (line.on_sheet or line.part is not None) and not line.asset_or_equity


def borrowings_on_the_sheet(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the balance sheets that can hold a borrowing by their name.

    Those among the liabilities whose name speaks of borrowing or of a
    repurchase agreement, the liabilities of a business held for sale, which
    hold its borrowings (ADR 0110), and the sum of the liabilities last. A
    utility prints a hundred lines among its liabilities: shown on every
    wanted day they would be most of an opening, and the list below them
    holds each with its newest amount.
    """
    shown = [
        line
        for line in lines
        if _among_liabilities(line)
        and (
            speaks_of_borrowing(line.text)
            or speaks_of_a_repurchase_agreement(line.text)
            or liabilities_held_for_sale(line.tag)
            or line.is_liabilities_total
        )
    ]
    return tuple(sorted(shown, key=lambda line: line.is_liabilities_total))


# All the liabilities of a balance sheet: every line it prints outside its
# assets and its equity. Its sum is the total of the liabilities, which not
# every balance sheet prints: where none is stated nothing is held against it.
LIABILITIES: Place = Place(
    words="liabilities",
    opening_head=(
        "THE LINES OF THE BALANCE SHEETS WHOSE NAME SPEAKS OF BORROWING, with the liabilities "
        "of a business held for sale and the sum of the liabilities where they are printed. The "
        "other lines of the liabilities are in the list below."
    ),
    shown="the lines of the balance sheets whose name speaks of borrowing",
    lines=borrowings_on_the_sheet,
    holds=_among_liabilities,
    is_total=lambda line: line.is_liabilities_total,
)


def can_be_total_debt(line: Line) -> bool:
    """Say whether a line can hold borrowed money, so that the opening on total debt lists it.

    A line of a balance sheet can, unless the sheet counts it among its
    assets or its equity: a borrowing may stand inside accrued expenses, or
    under a name that says nothing. A line of the notes can where its name
    speaks of borrowing. Measured on the 16 companies of the sample, these
    are 11% of the list of every line, and hold every line of the company as
    a whole that the answers of four runs named but one, a broker's
    repurchase agreements, which those words are here for.

    A line of the notes can too where its name speaks of a financing
    obligation, which stands inside other liabilities and which only a note
    states (Amazon, ADR 0142).

    Args:
        line: A line of the list of every line, or a part of one a balance
            sheet prints by parts only.
    """
    if line.on_sheet or line.part is not None:
        return not line.asset_or_equity
    return (
        speaks_of_borrowing(line.text)
        or speaks_of_a_repurchase_agreement(line.text)
        or speaks_of_a_financing_obligation(line.text)
    )


# What total debt is (ADR 0141). The first trial's meaning is "all
# borrowings"; the lease rule is the first trial's too (its prompt, version
# 38), and whether leases count as debt stays the author's open choice (ADR
# 0048). Financing obligations are debt by the author's decision of
# 2026-12-28 (ADR 0142).
_MEANING: str = (
    "All the money the company has borrowed and still owes on the day, whenever it falls due: "
    "short-term borrowings, commercial paper, bank loans and overdrafts, notes, bonds, "
    "debentures, term loans and convertible notes, the part due within a year and the part due "
    "later. Financing obligations are borrowings too: what the company owes on a building or "
    "other asset it is held to own, though another paid for it, after a build-to-suit "
    "arrangement or a sale and leaseback that did not count as a sale. "
    "A line the company prints as debt with its finance leases folded in is read whole. "
    "Not borrowings: lease liabilities printed as a line of their own (a lease is no "
    "borrowing, also where the company counts it as indebtedness), trade payables, accrued "
    "expenses, customers' deposits, deferred revenue, and pension and tax liabilities."
)

# What can be total debt, in the words of its opening.
_CAN_BE_TOTAL_DEBT: str = (
    "every line a balance sheet prints outside its assets and its equity, and every line "
    "of the notes whose name speaks of borrowing or of a financing obligation"
)

_PURPOSE: str = """\
From debt the screen reads the capital in the business (debt plus equity less cash), the net \
debt, and what the whole business costs. A line left out makes a company look less indebted \
than it is, and a line counted twice more. Both are silent: the amount looks like any other. \
So be exact about which lines, and for which years."""

# The rules of total debt alone (ADR 0141): every borrowing whenever it falls
# due, a total never beside its parts, the balance sheet's amounts and not a
# note's, a borrowing inside another line, a business held for sale (ADR
# 0110), a lending arm, and when it is none.
_RULES: str = """\
- Total debt is every borrowing of the balance sheet, the part due within a year and the part \
due later. Where the balance sheet prints them as lines of their own, name each of them in \
the one line read as 'sum': short-term borrowings, the current portion of long-term debt, \
long-term debt. Where it prints one total of all its debt, name that total alone.
- Never name a total beside its parts. A company states the same debt several ways: long-term \
debt 'including current portion' holds the current portion, and a note's total of debt holds \
the lines of the balance sheet. Code asks about a line that is the sum of others you name.
- Read the lines of the balance sheet, which carry what is owed. A note's principal or face \
amount, its fair value and the credit not drawn are not the debt. Name a line of a note only \
for money that no line you name from the balance sheet holds.
- Borrowings may stand inside another line, such as accrued liabilities or other liabilities, \
and be stated in a note or a sentence. First look for a tagged line of a note in the list of \
lines. Then search every report for a printed line. Where a number is printed and not tagged, \
quote it by page and line in 'page_amounts', for that report's day. Where no report states \
the figure for a day at all, name the day in 'not_stated' and say where you looked.
- Financing obligations mostly stand inside accrued expenses and other long-term liabilities, \
and only a note states them, often as a current and a long-term part: name both beside the \
debt. Search every report for them: financing obligation | deemed owner | build-to-suit. A \
report before 2019 may call them by another name, such as 'finance lease obligations' beside \
'capital lease obligations': read what the note says of them, and count them where it says \
that the company is the deemed owner. What still has to be paid with interest is not what is \
owed, and neither is a building still under construction. Where a line of debt already folds \
them in, do not name them again. Leases stay out.
- The borrowings of a business the company holds for sale stand inside its liabilities held \
for sale, on no line of debt. They are still owed: name the lines of the note that state \
them, for the days the business is held for sale.
- A lending arm's borrowings are the company's debt, and are named with the rest. Whether \
such a company stays in the screen is decided elsewhere.
- 'none' is for a company that owes no borrowed money at all. It is zero. A day no report \
states is 'not_stated' and never 'none'. Before you answer 'none', search every report for \
borrowings a sentence states and no line prints: line of credit | borrowings outstanding | \
commercial paper | notes payable.
"""

# The words a conversation on total debt opens under: what it is, what it is
# for, what the agent is shown, how a search matches, how to answer, and the
# rules of naming lines, its own among them.
_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its total debt. You name the lines of \
the company's reports that the figure is read from. You never type an amount: code reads the \
amounts from the lines you name, on every balance-sheet day of the company's ten newest fiscal \
years, quarter ends included.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
{_PURPOSE}

WHAT YOU ARE SHOWN
The opening words give you the picture at once:
- every report of the company, tagged or in pages only;
- every line its balance sheets print whose name speaks of borrowing, on every wanted day;
- the lines that can be total debt, with the days each is stated on: {_CAN_BE_TOTAL_DEBT};
- every tag of the company's reports, each once, whatever its name: its balance sheets, income \
statements, cash-flow statements and notes, and the tags stated for parts of the company only.
The first two lists are picked by where a line stands and by its name; look through the last for a \
line of total debt they do not show. A search looks in every line.
A line a balance sheet prints by parts of the company only, such as a maker's debt and its lending \
arm's, is in the first two lists once for each part, as tag[part] and marked 'by part'.
Decide from these lists. The tools show more: where each line that states a balance stands and on \
how many days (list_lines), one report's statement as printed (show_statement), any line on every \
wanted day (show_lines_over_time), one search of every report's tagged lines and printed pages \
(search_all_reports), a report's pages (search_pages, read_page), and the parts of a sum \
(show_sum).

HOW A SEARCH MATCHES
A search takes words. Every word has to be in the line's printed name or its tag, as a part of a \
longer word and whatever its capitals: 'borrow' finds 'Borrowings' and 'ShortTermBorrowings'. \
There are no wildcard signs. search_all_reports takes alternatives separated by |, such as: \
commercial paper | current portion debt | short-term borrow.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up, also where a tag is named for a part of \
the company. For one line, for lines printed apart that are each whole by themselves, and for \
every tag one line has had over the years.
- all: the tags are only together the figure.
- none: the company has no total debt in these days, which is zero.
Each day is read from one line. No two lines may hold for the same day: a line neither adds to \
another nor replaces it, and an answer whose lines share a day is refused. So every tag that makes \
total debt on a day stands in the one line that holds for that day. Most answers are one line with \
no 'since' and no 'until'.
Call try_lines with your answer. Code reads the lines and shows you total debt on every wanted \
day, where each amount came from, and its doubts. Mend the answer, or give your reason for a doubt \
under its key. Then call submit.

RULES
- A company changes the tag of a line over the years. Name every tag the line has had in one line \
read as 'sum': a report states the tag of its day and no other. The list of lines shows the first \
and the last day each tag is stated on. Use 'since' and 'until' only where what makes the figure \
changes, such as years in which the company has none.
- A line printed by parts only has no amount for the company as a whole. Name each part that is \
total debt: the tag, and as 'part' what stands in the square brackets. A company spells its parts \
otherwise over the years, and the list has a row for each spelling: name every spelling in the one \
line read as 'sum'. Where one report states a part and a part of that part, which has one more \
thing after a |, name the larger only: a day that reads both counts the money twice, and is \
refused.
- Never name a sum and a line added into it. A note often states again, under another tag, money \
that a line of the balance sheet already holds: commercial paper inside short-term borrowings. \
Name the line of the balance sheet, and the note's line only where the balance sheet prints none.
{_RULES}- A report in pages only has no tags. The balance of its year-end is usually in the next \
year's report as well, which is tagged; quote from its pages only for a day no tagged report \
gives.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

TOTAL_DEBT: FigureSpec = FigureSpec(
    figure=Figure.TOTAL_DEBT,
    name="total debt",
    # Version 2 counts financing obligations (ADR 0142). Version 3 says that
    # the opening ends with every tag of the company's reports (ADR 0151).
    version="3",
    meaning=_MEANING,
    system=_SYSTEM,
    naming=Naming("borrowing", speaks_of_borrowing, speaks_of_something_else),
    place=LIABILITIES,
    listed=can_be_total_debt,
    listed_words=_CAN_BE_TOTAL_DEBT,
    printed_apart="short-term borrowings, the current portion of long-term debt and long-term debt",
    tag_example="us-gaap:LongTermDebtNoncurrent",
)

# Every figure a run can be asked for, by what names it. Total debt is what
# the gates of the screen read (`docs/qarp-screen.md`), and is the first.
FIGURES: Mapping[str, FigureSpec] = {
    spec.key: spec
    for spec in (
        TOTAL_DEBT,
        CASH,
        EQUITY,
        OPERATING_PROFIT,
        PRETAX_INCOME,
        INCOME_TAX,
        REVENUE,
        NET_INCOME,
        OPERATING_CASH_FLOW,
        DEPRECIATION,
        INTEREST_EXPENSE,
        COST_OF_REVENUE,
        SHARE_COUNT,
    )
}
