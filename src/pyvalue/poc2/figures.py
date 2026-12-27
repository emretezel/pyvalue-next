"""What a figure of the second trial is: its words, and where its lines stand (ADR 0141).

The trial began with one figure, and its code named that figure everywhere.
A figure is now a description that the conversation, the answer's form, the
reading and the doubts are handed: what it is called, what the model is told
it means, and where on a balance sheet its lines stand. A second figure is a
second description, and no second copy of the code.

The words hold no list of tags: which lines a company prints is for the
agent to see (ADR 0138). Each figure's words have a version of their own, so
that a change to one figure's words does not make another be asked again.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from pyvalue.poc2.borrowing import speaks_of_a_repurchase_agreement, speaks_of_borrowing
from pyvalue.poc2.lines import Line, current_lines
from pyvalue.statements.figures import Figure


@dataclass(frozen=True, slots=True)
class Place:
    """Where the lines of a figure stand on a balance sheet.

    Attributes:
        words: What the place is called, in the words of a doubt: `current
            liabilities`.
        opening_head: What the opening words say above the place's lines on
            every wanted day.
        head: What the tool that shows lines over time says above them when
            it is asked for nothing.
        lines: Picks the place's lines from the list of every line, its sum
            the last.
        holds: Whether a line stands there.
        is_total: Whether a line is the sum of the place, which the figure
            cannot be more than.
    """

    words: str
    opening_head: str
    head: str
    lines: Callable[[Sequence[Line]], tuple[Line, ...]]
    holds: Callable[[Line], bool]
    is_total: Callable[[Line], bool]


@dataclass(frozen=True, slots=True)
class FigureSpec:
    """One figure the agent names the lines of.

    Attributes:
        figure: The figure, as the statements name it: the rows of an answer
            are rows of this figure.
        name: What it is called in the words to the model and to a person:
            `short-term debt`.
        version: The version of its words. A saved answer is named by it: a
            change of the words makes every company be asked again.
        meaning: What the figure is, as the model is told and as a blind
            reader is.
        system: The words the conversation opens under: the meaning, what
            the figure is for, what the agent is shown, how to answer, and
            the rules.
        place: Where its lines stand on a balance sheet.
        listed: Whether a line can be the figure. The opening words list
            those lines and no others: the list of every line was most of
            what a conversation read (ADR 0141). The tool that lists lines
            still shows every line.
        listed_words: Which lines those are, in the words of the opening.
        within_a_year: Whether the figure is only what falls due within a
            year. Then a line named long-term is not asked about, a note's
            line that says it is due within a year is, and a line named from
            outside the place may be money the screen counts elsewhere.
        printed_apart: Lines a company prints apart that are each whole by
            themselves, as an example for the answer's form.
        tag_example: A tag of the figure, as an example for the answer's
            form.
    """

    figure: Figure
    name: str
    version: str
    meaning: str
    system: str
    place: Place
    listed: Callable[[Line], bool]
    listed_words: str
    within_a_year: bool
    printed_apart: str
    tag_example: str

    @property
    def key(self) -> str:
        """What names the figure in a file and on the command line: `short_term_debt`."""
        return self.figure.value


# The current liabilities of a balance sheet; all its liabilities where it
# prints no current part (``lines.current_lines``).
CURRENT_LIABILITIES: Place = Place(
    words="current liabilities",
    opening_head=(
        "THE LINES UNDER CURRENT LIABILITIES, as the balance sheets add them up; all the lines "
        "of the balance sheets where they print no current part."
    ),
    head="The lines under current liabilities.",
    lines=current_lines,
    holds=lambda line: line.under_current,
    is_total=lambda line: line.is_current_total,
)


def can_be_debt(line: Line) -> bool:
    """Say whether a line can hold borrowed money, so that the opening on a debt lists it.

    A line of a balance sheet can, unless the sheet counts it among its
    assets or its equity: a borrowing may stand inside accrued expenses, or
    under a name that says nothing. A line of the notes can where its name
    speaks of borrowing. Measured on the 16 companies of the sample, these
    are 11% of the list of every line, and hold every line of the company as
    a whole that the answers of four runs named but one, a broker's
    repurchase agreements, which the last words are here for.

    Args:
        line: A line of the list of every line, or a part of one a balance
            sheet prints by parts only.
    """
    if line.on_sheet or line.part is not None:
        return not line.asset_or_equity
    return speaks_of_borrowing(line.text) or speaks_of_a_repurchase_agreement(line.text)


# What short-term debt is. The lease rule is the first trial's (its prompt,
# version 38), and the three figures of debt are the author's choice 1 of
# 2026-12-07 (`docs/metric-inputs.md`).
_SHORT_TERM_MEANING: str = (
    "Borrowed money the company has to repay within a year: short-term borrowings, commercial "
    "paper, bank loans and overdrafts, notes payable to lenders, and the part of its long-term "
    "debt that falls due within a year. A line the company prints as debt with its finance "
    "leases folded in is read whole. Not borrowings: lease liabilities printed as a line of "
    "their own (a lease is no borrowing, also where the company counts it as indebtedness), "
    "trade payables, accrued expenses, customers' deposits and deferred revenue."
)

_SHORT_TERM_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its short-term debt. You name the \
lines of the company's reports that the figure is read from. You never type an amount: code \
reads the amounts from the lines you name, on every balance-sheet day of the company's ten \
newest fiscal years, quarter ends included.

WHAT THE FIGURE IS
{_SHORT_TERM_MEANING}

WHAT IT IS FOR
The screen adds short-term and long-term debt to the company's debt. From debt it reads the \
capital in the business (debt plus equity less cash) and the net debt. A line left out makes a \
company look less indebted than it is, and a line counted twice more. Both are silent: the \
amount looks like any other. So be exact about which lines, and for which years.

WHAT YOU ARE SHOWN
The opening words give you the picture at once:
- every report of the company, tagged or in pages only;
- every line its balance sheets print under current liabilities, on every wanted day;
- the lines that can be short-term debt, with the days each is stated on: every line a balance \
sheet prints outside its assets and its equity, and every line of the notes whose name speaks \
of borrowing.
The lines of assets, of equity and of the other notes are not in that list, and the opening \
says how many they are. list_lines with no words lists every line the company states a \
balance for, and a search looks in all of them.
A line a balance sheet prints by parts of the company only, such as a maker's debt and its \
lending arm's, is in both lists once for each part, as tag[part] and marked 'by part'.
Decide from these lists. The tools show more: every line there is (list_lines), one report's \
statement as printed (show_statement), any line on every wanted day (show_lines_over_time), \
one search of every report's tagged lines and printed pages (search_all_reports), a report's \
pages (search_pages, read_page), and the parts of a sum (show_sum).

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
line read as 'sum': a report states the tag of its day and no other. The list of lines \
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
tagged line of a note in the list of lines. Then search every report for a printed line. \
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

SHORT_TERM_DEBT: FigureSpec = FigureSpec(
    figure=Figure.SHORT_TERM_DEBT,
    name="short-term debt",
    # Version 4 is the answer form of ADR 0140. Version 5 says that the
    # opening lists the lines that can be the figure, and no longer every
    # line (ADR 0141).
    version="5",
    meaning=_SHORT_TERM_MEANING,
    system=_SHORT_TERM_SYSTEM,
    place=CURRENT_LIABILITIES,
    listed=can_be_debt,
    listed_words=(
        "every line a balance sheet prints outside its assets and its equity, and every line "
        "of the notes whose name speaks of borrowing"
    ),
    within_a_year=True,
    printed_apart="commercial paper and the current part of long-term debt",
    tag_example="us-gaap:DebtCurrent",
)

# Every figure a run can be asked for, by what names it.
FIGURES: Mapping[str, FigureSpec] = {spec.key: spec for spec in (SHORT_TERM_DEBT,)}
