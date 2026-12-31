"""Revenue: the total the income statement takes its costs off (ADR 0153).

The top line of an income statement, as printed, for the company as a whole.
The gates divide a profit by it, for a margin, so it has to hold what the
profit holds: a lending arm's income, and other income a statement adds into
the total of its revenues, are in both (the author's choice of 2026-12-31).
An excise tax printed among the costs is not taken off, and a line a
statement prints after a deduction of its own is the figure.

Which lines can be the figure is told by their names, not by a list of tags
(ADR 0138): 406 US companies state it under 53 sets of tags. Every text
handed in is in small letters: a line's printed name and its tag.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side, name_of
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What a revenue is called.
_REVENUE: tuple[str, ...] = ("revenue", "sales")
# What speaks of revenue or of sales and is not money earned from customers.
_NOT_REVENUE: tuple[str, ...] = (
    # What is taken off it.
    "cost",
    "expense",
    "sales and marketing",
    "salesandmarketing",
    # Taxes on sales, where a statement prints them as a line.
    "sales tax",
    "salestax",
    "sales and other tax",
    "sales and excise",
    # Money received before it is earned, and what is still to be earned.
    "deferred",
    "unearned",
    "contract liabilit",
    "performance obligation",
    "performanceobligation",
    # Securities, loans and businesses a company holds for sale.
    "for sale",
    "forsale",
    # What a sale of an asset brought in, which is no sale to a customer.
    "gain on",
    "gains on",
    "gainon",
    "gainson",
    "gain (loss)",
    "gains (losses)",
    "gainloss",
    "gainslosses",
    "loss on",
    "losses on",
    "losson",
    "losseson",
    "proceeds",
    # The revenue of a business that is no longer continued.
    "discontinued",
    "disposal",
    # What is not in the profit.
    "comprehensive",
    "per share",
    "pershare",
)
# The standard tags of the whole revenue of a period, as their names read. A
# note states hundreds of lines that speak of revenue: that of each segment,
# country and product, what was earned from one customer, what is still to
# be earned. Of the lines no income statement shows, only these are listed.
_WHOLE_REVENUE: frozenset[str] = frozenset(
    {
        "revenues",
        "revenuefromcontractwithcustomerexcludingassessedtax",
        "revenuefromcontractwithcustomerincludingassessedtax",
        "salesrevenuenet",
        "salesrevenuegoodsnet",
        "salesrevenueservicesnet",
        "regulatedandunregulatedoperatingrevenue",
    }
)


# What stands between the two things a part of a part is told by.
_PART_OF_A_PART: str = "|"


def _is_something_else(text: str) -> bool:
    """Say whether a name speaks of what is no money earned from customers."""
    return any(word in text for word in _NOT_REVENUE)


def speaks_of_revenue(text: str) -> bool:
    """Say whether a name is that of money a company earned from what it sells."""
    return any(word in text for word in _REVENUE) and not _is_something_else(text)


def can_be_revenue(line: Line) -> bool:
    """Say whether a line can be the revenue, or a part of it an income statement prints.

    That a line is a revenue is told by its printed name and its tag, and
    not by the part of the company it is stated for: a profit stated for a
    part called 'sales' is no revenue. That it is something else is told by
    the part too: the revenue of the discontinued operations. A line that
    stands on no income statement has to be the whole revenue by its tag: a
    note's revenue of one segment is a part of the figure and never the
    figure. Neither is a part of a part: where a statement prints a revenue
    for a part of the company only, its notes split that part again by
    segment and by country, under the same tag. Chevron's sales stand so in
    29 lines, of which the statement prints one.
    """
    named = any(word in f"{line.label} {line.tag}".lower() for word in _REVENUE)
    if not named or _is_something_else(line.text):
        return False
    if line.part is not None and _PART_OF_A_PART in line.part:
        return False
    return line.on_sheet or name_of(line.tag).lower() in _WHOLE_REVENUE


def revenue_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the income statements that can be the figure."""
    return tuple(line for line in lines if line.on_sheet and can_be_revenue(line))


REVENUE_LINE: Place = Place(
    words="income statement",
    opening_head="THE LINES OF THE INCOME STATEMENTS THAT CAN BE REVENUE.",
    shown="the lines of the income statements that can be revenue",
    lines=revenue_lines,
    holds=lambda line: line.on_sheet,
    # A total of revenues is the figure itself, and no bound on it.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.INCOME,
)

_MEANING: str = (
    "The company's revenue of the period: the top line of its income statement, the total of "
    "its revenues as printed, which its costs are taken off. Everything the statement adds into "
    "that total is in it: sales of goods and of services, a lending or financial arm's interest "
    "and fees, premiums, and other income or gains where the statement puts them inside the "
    "total of its revenues. It is that of the whole company and of its continuing operations. "
    "It is read as printed: an excise tax the statement prints among its costs is not taken "
    "off, and where the statement itself prints a line after a deduction, such as net sales "
    "after excise taxes or revenues after the provision for doubtful accounts, that net line is "
    "the figure. Not revenue: one kind of revenue where the statement prints a total of all, "
    "the revenue of a segment or of a country, the revenue of discontinued operations, and "
    "income the statement adds below its costs."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its revenue. You name the lines \
of the company's reports that it is read from. You never type an amount: code reads the \
amounts from the lines you name, for every quarter and every fiscal year of the company's ten \
newest fiscal years, and works out the quarters no report states, such as the fourth.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen divides the company's profits by it, for its margins. The operating profit it is \
held against holds everything the total of the revenues holds, so the figure has to be that \
total, whole: the line the income statement takes its costs off.

WHAT YOU ARE SHOWN
The opening words show every report, and the lines that can be the figure, by quarter and by \
fiscal year: first those of the income statements, then those only a note or a cash-flow \
statement states. Below the tables is every tag of the company's reports, each once, whatever \
its name: its balance sheets, income statements, cash-flow statements and notes, and the tags \
stated for parts of the company only. The tables are picked by the lines' names; look through \
the list for a line of revenue they do not show. \
For nearly every company the tables are all you need: answer in your first \
reply, with submit. Code reads your lines and keeps the answer, or shows you what they give \
and its doubts, and you mend it. You may answer three times.
Look further only for a question the tables leave open, which you can name. show_statement \
shows the income statement of one report, search_pages searches one report, read_page shows \
the lines around a finding, and search_all_reports searches every report at once. A search \
takes words, each found also inside longer words; | separates alternatives. There are no \
wildcard signs.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up, each with its sign. Nearly every line \
of an answer is one.
- all: the tags are only together the figure.
- none: the income statement prints no revenue in these periods, which is zero. Only for \
periods no report states a revenue for.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Mostly one line is the figure: the total of the revenues, under one tag in a report. Name \
every tag that line has had on the income statement over the years, each with '+', in one \
line of the answer.
- The sign is always '+'. Never turn it with '-', also where the revenue of a period is below \
zero, as an investment firm's can be in a quarter of losses.
- Name the total, and never a part of it beside it: sales of products and of services, the \
revenues of a financial arm, premiums, other income the statement adds into the total. They \
would be counted twice. A part named in the total's place leaves the rest out.
- Where the total holds more than sales, such as finance and interest income, income from \
affiliates, other income or gains, it is still the figure, whole: 'Total revenues and other \
income'. Take nothing out of it.
- An excise tax the statement prints among its costs is not taken off. Where the statement \
itself prints a line after a deduction, such as net sales after excise taxes or revenues \
after the provision for doubtful accounts, name that net line, and never the line before the \
deduction.
- Where the income statement prints its revenues one by one and no total of them, name each \
of them with '+' in one line read as 'all'.
- Two tags may not both be stated by one report: they would be added up. Where a report states \
the figure under one tag on its income statement and under another in a note, name the first \
alone for those fiscal years, and split the answer with 'since' and 'until' on the first day of \
a fiscal year and the day before it, never inside a year.
- Go by the printed name and not by the tag's.
- The revenue of a segment, of a country or of one product in a note is a part of the line \
you name: never name it beside that line, nor in its place. The revenue of discontinued \
operations is not the figure.
- A line printed by parts only is shown once for each part, as tag[part]. Where no report \
states the total for the whole company for some fiscal years, name every part the statement \
adds into its revenues, and every spelling of it: the tag, and as 'part' what stands in the \
square brackets. Name them only for those fiscal years, in a line of their own from 'since' \
to 'until': a later report may state the total too, and the two would be added up.
- Where the income statement of a period prints no revenue at all, as that of a company that \
sells nothing yet, the figure is zero: give those periods a line of their own read as 'none', \
from 'since' to 'until'. Never for a period a report states a revenue for, be it zero.
- A dash in the table by quarter is mostly no gap. Where a later report restated a year and \
not its quarters, those quarters are inside one longer period, which code fills from the line \
you name. Do not search for them, and do not quote them from a page. If a period does lack an \
amount, code names it after your first answer.
- Quote from a page, in 'page_amounts', only for a period no tag gives. A period no report \
states is 'not_stated'. A few old quarters that cannot be read are no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'outside:<tag>' for a named line that stands on no income statement; 'zero' for periods you \
answer 'none' for that no income statement shows: say where the reports show that the company \
had no revenue. Mend the lines where they are wrong; give a reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

REVENUE: FigureSpec = FigureSpec(
    figure=Figure.REVENUE,
    name="revenue",
    version="1",
    meaning=_MEANING,
    system=_SYSTEM,
    # No printed name joins it with something else: which line the costs are
    # taken off is told by the report's own sums (``revenue_doubts``).
    naming=Naming("revenue", speaks_of_revenue, lambda text: False),
    place=REVENUE_LINE,
    listed=can_be_revenue,
    listed_words=(
        "the lines that stand on no income statement and are the whole revenue of a period by "
        "their tag"
    ),
    within_a_year=False,
    printed_apart="the revenues an income statement prints one by one, with no total of them",
    tag_example="us-gaap:Revenues",
    short=True,
    most_requests=12,
)
