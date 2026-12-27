"""What the model is told in the second trial: the meaning, the rules, the opening (ADR 0139, 0140).

Two conversations a company, each with its own words. They say what the
figure means and what it is for, since a meaning is the lasting part of the
work (ADR 0138), and how the tools reach every report at once. They hold no
list of tags: which lines a company prints is for the agent to see.

A saved answer is named by ``PROMPT_VERSION``: a change of these words makes
every company be asked again.

Author: Emre Tezel
"""

from collections.abc import Sequence
from datetime import date

from pyvalue.poc.agent.views import reports_list
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.lines import Line, current_lines
from pyvalue.poc2.views import census_text, over_time_text, profile_text

PROMPT_VERSION: str = "4"

# What short-term debt is. The lease rule is the first trial's (its prompt,
# version 38), and the three figures of debt are the author's choice 1 of
# 2026-12-07 (`docs/metric-inputs.md`).
MEANING: str = (
    "Borrowed money the company has to repay within a year: short-term borrowings, commercial "
    "paper, bank loans and overdrafts, notes payable to lenders, and the part of its long-term "
    "debt that falls due within a year. A line the company prints as debt with its finance "
    "leases folded in is read whole. Not borrowings: lease liabilities printed as a line of "
    "their own (a lease is no borrowing, also where the company counts it as indebtedness), "
    "trade payables, accrued expenses, customers' deposits and deferred revenue."
)

SYSTEM_DEBT: str = f"""\
You work out one figure of one company for a stock screen: its short-term debt. You name the \
lines of the company's reports that the figure is read from. You never type an amount: code \
reads the amounts from the lines you name, on every balance-sheet day of the company's ten \
newest fiscal years, quarter ends included.

WHAT THE FIGURE IS
{MEANING}

WHAT IT IS FOR
The screen adds short-term and long-term debt to the company's debt. From debt it reads the \
capital in the business (debt plus equity less cash) and the net debt. A line left out makes a \
company look less indebted than it is, and a line counted twice more. Both are silent: the \
amount looks like any other. So be exact about which lines, and for which years.

WHAT YOU ARE SHOWN
The opening words give you the whole picture at once:
- every report of the company, tagged or in pages only;
- every line its balance sheets print under current liabilities, on every wanted day;
- every line it states a balance for anywhere, notes included, with the days it is stated on.
A line a balance sheet prints by parts of the company only, such as a maker's debt and its \
lending arm's, is in both lists once for each part, as tag[part] and marked 'by part'.
Decide from these lists. The tools show more: one report's statement as printed \
(show_statement), any line on every wanted day (show_lines_over_time), one search of every \
report's tagged lines and printed pages (search_all_reports), a report's pages (search_pages, \
read_page), and the parts of a sum (show_sum).

HOW A SEARCH MATCHES
A search takes words. Every word has to be in the line's printed name or its tag, as a part \
of a longer word and whatever its capitals: 'borrow' finds 'Borrowings' and \
'ShortTermBorrowings'. There are no wildcard signs. search_all_reports takes alternatives \
separated by |, such as: commercial paper | current portion debt | short-term borrow.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up, also where a tag is named for a part \
of the company. For one line, for lines printed apart that are each whole by themselves, and \
for every tag one line has had over the years.
- all: the tags are only together the figure.
- none: the company has no short-term debt in these days, which is zero.
Each day is read from one line. No two lines may hold for the same day: a line neither adds \
to another nor replaces it, and an answer whose lines share a day is refused. So every tag \
that makes short-term debt on a day stands in the one line that holds for that day. Most \
answers are one line with no 'since' and no 'until'.
Call try_lines with your answer. Code reads the lines and shows you short-term debt on every \
wanted day, where each amount came from, and its doubts. Mend the answer, or give your reason \
for a doubt under its key. Then call submit.

RULES
- A company changes the tag of a line over the years. Name every tag the line has had in one \
line read as 'sum': a report states the tag of its day and no other. The list of every line \
shows the first and the last day each tag is stated on. Use 'since' and 'until' only where \
what makes the figure changes, such as years in which the company has none.
- A line printed by parts only has no amount for the company as a whole. Name each part that \
is short-term debt: the tag, and as 'part' what stands in the square brackets. A company \
spells its parts otherwise over the years, and the list has a row for each spelling: name \
every spelling in the one line read as 'sum'. Where one report states a part and a part of \
that part, which has one more thing after a |, name the larger only: a day that reads both \
counts the money twice, and is refused.
- Never name a sum and a line added into it. A note often states again, under another tag, \
money that a line of the balance sheet already holds: commercial paper inside short-term \
borrowings. Name the line of the balance sheet, and the note's line only where the balance \
sheet prints none.
- Where the balance sheet prints no borrowing under current liabilities, the money may stand \
inside another line, such as accrued liabilities, and be stated in a note. First look for a \
tagged line of a note in the list of every line. Then search every report for a printed line. \
Where a number is printed and not tagged, quote it by page and line in 'page_amounts', for \
that report's day. Where no report states the figure for a day at all, name the day in \
'not_stated' and say where you looked.
- Follow the balance sheet's own split between current and long-term. Borrowings the company \
keeps inside its long-term debt line stay long-term debt, also where they fall due within a \
year: commercial paper or maturities it means to refinance under a long-term line of credit, a \
bank's advances it does not reclassify. The screen adds short-term and long-term debt, so \
naming them here would count them twice. On a day when all of a company's borrowings stand in \
its long-term debt line, its short-term debt is 'none'. Borrowings that stand inside another \
current line, such as accrued expenses or accounts payable, are short-term debt: nothing else \
counts them.
- Where the balance sheet has no current part, and prints all its liabilities in one list, \
short-term debt is only the borrowings the company itself calls short-term or due within a \
year: short-term borrowings, commercial paper, a warehouse or repurchase facility that funds \
loans it holds for sale. Its notes, term loans, senior notes and other long-term borrowings \
are long-term debt, whatever falls due within the year.
- 'none' is for a company that owes no borrowed money due within a year. It is zero. A day \
no report states is 'not_stated' and never 'none'. Before you answer 'none', search every \
report for borrowings a sentence states and no line prints: line of credit | borrowings \
outstanding | commercial paper.
- A report in pages only has no tags. The balance of its year-end is usually in the next \
year's report as well, which is tagged; quote from its pages only for a day no tagged report \
gives.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

SYSTEM_KIND: str = """\
You decide one thing about one company for a stock screen: what kind of business it is, as \
far as its invested capital goes, and whether it is left out.

WHAT IT IS FOR
The screen's first gate divides a company's after-tax operating profit by its invested \
capital: debt plus equity less cash. Ask of the company: does that sum say how much capital \
this business uses to earn its operating profit? For some kinds of business it does not, and \
the gate would judge them by a number that means nothing.

THE KINDS
- ordinary: the sum says it. Nearly every maker, seller and service company.
- lender_or_insurer: borrowed money is the raw material of the business: a bank, a lender, \
an insurer, a broker, a custody bank. Always left out.
- lending_arm: a maker or seller that also lends to its customers through an arm of its own, \
whose borrowings are in the company's debt.
- client_money_in_cash: the company holds its customers' money inside its own cash line, so \
that the cash the sum takes away is not idle cash of the company. Money held for customers \
that is printed as a line of its own, apart from cash and with a liability to match, does \
not touch the sum: that company is ordinary.
- large_stakes: much of the capital is stakes in companies it does not consolidate, whose \
income is not in its operating profit.

WHETHER IT IS LEFT OUT
Left out means the whole company leaves the screen, so leave one out only where the sum \
clearly misleads. For the three kinds in the middle, look at how large the thing is beside \
the whole: the arm's receivables and debt beside total assets and total debt, the customers' \
money beside the cash, the stakes beside total assets. An arm, a float or a stake that is \
small beside the whole changes little: such a company is ordinary. Say in your reason what \
you measured.

NOT YOUR CALL
Negative or small equity, from buybacks or old losses, is no kind. Code sees it from the \
figures. Do not leave a company out for it.

HOW TO ANSWER
The opening words show the industry the SEC assigns the company, its balance sheet with each \
line's share of total assets, now and five years before, and the parts it reports by. Look \
further with the tools where that does not settle it: how the company describes its business \
is in its yearly report. Then call submit_kind with the kind, whether the company is left \
out, your reason, and a line as evidence: a tag, or words quoted from a line of a page. An \
ordinary company needs no evidence.
"""


def budget_words(max_turns: int) -> str:
    """Say, at the end of the opening words, how many requests the conversation may take."""
    return (
        f"You may make {max_turns} requests in this conversation, each with several tool calls. "
        "Keep the last for your answer."
    )


def debt_opening(
    filings: CompanyFilings, lines: Sequence[Line], days: Sequence[date], max_turns: int
) -> str:
    """Write the opening words of the conversation on short-term debt.

    The reports, the lines under current liabilities on every wanted day,
    and every line the company states a balance for: the whole picture
    before the first request, so that no request is spent on finding out
    what there is.

    Args:
        filings: The company and its reports.
        lines: Every line the company states a balance for, and the parts of
            those a balance sheet prints by parts only (``Desk.listed``).
        days: The wanted days, the oldest first.
        max_turns: The most requests the conversation may take.
    """
    under = over_time_text(
        current_lines(lines),
        days,
        "THE LINES UNDER CURRENT LIABILITIES, as the balance sheets add them up; all the lines "
        "of the balance sheets where they print no current part.",
    )
    return "\n\n".join(
        (
            f"The company is {filings.company.name}. Name the lines its short-term debt is read "
            f"from, for each of {len(days)} wanted days from {days[0].isoformat()} to "
            f"{days[-1].isoformat()}.",
            "ITS REPORTS, the newest first:\n" + reports_list(filings),
            under,
            "EVERY LINE IT STATES A BALANCE FOR:\n" + census_text(lines, days),
            budget_words(max_turns),
        )
    )


def kind_opening(filings: CompanyFilings, max_turns: int) -> str:
    """Write the opening words of the conversation on the kind of a company.

    Args:
        filings: The company and its reports.
        max_turns: The most requests the conversation may take.
    """
    return "\n\n".join(
        (
            f"The company is {filings.company.name}. Say what kind of business it is, and "
            "whether it is left out.",
            profile_text(filings),
            "ITS REPORTS, the newest first:\n" + reports_list(filings),
            budget_words(max_turns),
        )
    )
