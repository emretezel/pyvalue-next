"""Operating cash flow: as printed, with a sold business in it (ADR 0157).

The net cash of a company's operating activities: the first of the three
sections its cash-flow statement adds the change in its cash up from. It is
as printed (the author's choice of 2026-12-31): the cash of a business the
company sold or closed is in it, as that business's profit is in the net
income the screen divides the figure by (ADR 0155).

It is the first figure of the second trial that stands on the cash-flow
statement. That statement states the year to date and no quarter, so every
quarter after the first is worked out, as one year to date less the one
before (``flows``).

What a company collects on receivables it sold counts as operating cash
(the author's rule, ADR 0137), though the statement shows it under
investing. Code adds those lines, not the agent: the load the second trial
reads through tells them by their printed names, as in the first trial
(``pyvalue.poc.load.sold_receivables_lines``). The agent is shown them and
told so, and an answer that names one is refused: the amount would count
twice (``operating_cash_flow_doubts``).

Which lines can be the figure is told by their names, not by a list of tags
(ADR 0138): Deere tags its one operating total as that of continuing
operations in seven reports. Every text handed in is in small letters: a
line's printed name and its tag.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc.working_capital import is_change_line, sold_receivables_weight
from pyvalue.poc2.lines import Line, Side, name_of
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What the cash of a company's operating activities is called: on a page, and
# in a tag's name. A tag that only ends in the section's name is one line of
# it: an excess tax benefit, a change in restricted cash.
_OPERATING_CASH: tuple[str, ...] = (
    "operating activities",
    "cashprovidedbyusedinoperatingactivities",
    "cashflowsfromusedinoperatingactivities",
    "cash provided by operations",
    "cash from operations",
    "cash flows from operations",
    "cash flow from operations",
    "cash generated from operations",
    "cash used in operations",
)
# What speaks of operating activities and is not the cash of the section.
_NOT_OPERATING_CASH: tuple[str, ...] = (
    # The lines that lead from the net income to it.
    "adjust",
    "reconcil",
    # A subtotal on the way: before the changes in working capital.
    "before",
    "excluding",
    # One line among the others of the section.
    "other",
    # An amount by share.
    "per share",
    "pershare",
    # What the company would have had.
    "pro forma",
    "proforma",
)
# The standard tags of the whole cash of operating activities, as their
# names read. Of the lines no cash-flow statement shows, only these are
# listed.
_WHOLE_OPERATING_CASH: frozenset[str] = frozenset(
    {
        "netcashprovidedbyusedinoperatingactivities",
        "netcashprovidedbyusedinoperatingactivitiescontinuingoperations",
        "cashflowsfromusedinoperatingactivities",
    }
)


def speaks_of_operating_cash(text: str) -> bool:
    """Say whether a name is that of the cash of a company's operating activities."""
    return any(word in text for word in _OPERATING_CASH) and not any(
        word in text for word in _NOT_OPERATING_CASH
    )


def added_by_code(line: Line) -> bool:
    """Say whether a line is one code adds for receivables the company sold (ADR 0137).

    It is told as the load tells it: by the name the cash-flow statement
    prints for it, and never a change in an operating asset or liability,
    which is in the operating cash already.
    """
    return (
        line.on_sheet
        and line.part is None
        and not is_change_line(line.tag)
        and sold_receivables_weight(line.label) != 0
    )


def can_be_operating_cash(line: Line) -> bool:
    """Say whether a line can be the operating cash flow, or a part of it.

    A line of a cash-flow statement is told by its name: the total of the
    section, and the cash of the continuing and of the discontinued
    operations where the statement prints them. A line that stands elsewhere
    has to be the whole cash of operating activities by its tag.

    The part of the company a line is stated for says nothing of it: Yum!
    Brands states every line of its cash-flow statements of 2016 to 2018 by
    continuing and discontinued operations, on an axis whose name speaks of
    operating activities.
    """
    if not speaks_of_operating_cash(f"{line.label} {line.tag}".lower()):
        return False
    return line.on_sheet or name_of(line.tag).lower() in _WHOLE_OPERATING_CASH


def operating_cash_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the cash-flow statements that can be the figure."""
    return tuple(line for line in lines if line.on_sheet and can_be_operating_cash(line))


def _listed(line: Line) -> bool:
    """Say whether the opening shows a line: one that can be the figure, or one code adds."""
    return can_be_operating_cash(line) or added_by_code(line)


OPERATING_SECTION: Place = Place(
    words="cash-flow statement",
    opening_head="THE LINES OF THE CASH-FLOW STATEMENTS THAT CAN BE OPERATING CASH FLOW.",
    shown="the lines of the cash-flow statements that can be operating cash flow",
    lines=operating_cash_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the cash-flow statement bounds the cash of a section.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.CASH_FLOW,
)

_MEANING: str = (
    "The company's operating cash flow of the period: the net cash provided by, or used in, its "
    "operating activities, the first of the three sections its cash-flow statement adds the "
    "change in its cash up from. It is of the whole company and as printed: the operating cash "
    "of discontinued operations is in it. Cash provided is above zero and cash used below zero, "
    "whatever the page calls the line. Where the statement prints one total of its operating "
    "activities, that line is the figure, whatever its tag. One thing is added to the printed "
    "total: what a company collects on receivables it sold (collections of a deferred purchase "
    "price, of beneficial interests in securitized receivables), which a statement shows under "
    "investing activities, less what it pays into them. Not operating cash flow: the cash of "
    "continuing operations alone where a total with the discontinued operations follows it, a "
    "subtotal before the changes in working capital, the cash of investing or financing "
    "activities, free cash flow, and the cash of one business or one subsidiary."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its operating cash flow. You name \
the lines of the company's reports that it is read from. You never type an amount: code reads \
the amounts from the lines you name, for every quarter and every fiscal year of the company's \
ten newest fiscal years. A cash-flow statement states the year to date and no quarter: code \
works every quarter out, as one year to date less the one before.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen divides the figure by the company's net income, to see whether its profits arrive \
as cash. That net income is the whole group's, with discontinued operations in it, so the \
cash has to be the whole company's too, with discontinued operations in it.

WHAT YOU ARE SHOWN
The opening words show every report, and the lines that can be the figure, by quarter and by \
fiscal year: first those of the cash-flow statements, then those only a note states and the \
lines for receivables the company sold, which code adds by itself. Below the tables is every \
tag of the company's reports, each once, whatever its name: its balance sheets, income \
statements, cash-flow statements and notes, and the tags stated for parts of the company \
only. The tables are picked by the lines' names; look through the list for a line of \
operating cash they do not show. \
For nearly every company the tables are all you need: answer in your first \
reply, with submit. Code reads your lines and keeps the answer, or shows you what they give \
and its doubts, and you mend it. You may answer three times.
Look further only for a question the tables leave open, which you can name. show_statement \
shows one statement of one report, here the cash-flow statement, search_pages searches one \
report, read_page shows the lines around a finding, and search_all_reports searches every \
report at once. A search takes words, each found also inside longer words; | separates \
alternatives. There are no wildcard signs.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up, each with its sign. Nearly every line \
of an answer is one.
- all: the tags are only together the figure.
- none: not for this figure. Every cash-flow statement prints the cash of its operating \
activities, and code refuses an answer of none.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Mostly one line is the figure: the total of the operating activities, under one tag in a \
report. Name every tag that line has had on the cash-flow statement over the years, each with \
'+', in one line of the answer.
- The sign is always '+'. A tag states cash provided above zero and cash used below zero, \
also where the page calls the line 'Net cash used in operating activities' and prints it as a \
plain number. Never turn it with '-'.
- Where the cash-flow statement prints one total of its operating activities, name it \
whatever its tag: NetCashProvidedByUsedInOperatingActivities mostly, and also the tag of the \
cash of continuing operations where the statement prints no other total. Go by the printed \
name and by where the line stands, not by the tag's name.
- Where the statement prints the operating cash of continuing operations, that of \
discontinued operations, and a total of the two, name the total alone. Where it prints the \
two and no total, name both, each with '+', in one line of the answer: discontinued \
operations are in the figure. Of discontinued operations only the operating cash: never \
their investing or financing cash, and never a line that holds all three.
- Two tags may not both be stated by one report unless they are two parts of the figure: they \
would be added up. Never name a total and one of its parts in one line. Where the statement \
printed a total in some fiscal years and its two parts in others, split the answer with \
'since' and 'until' on the first day of a fiscal year and the day before it, never inside a \
year. A later report states its earlier years again in its own form: a year belongs to the \
line that the newest report stating it prints.
- What a company collects on receivables it sold counts as operating cash, though the \
statement shows it under investing activities. Code adds those lines by itself, for every \
period a report states them, and the tables show them so that you see what is added. Never \
name one in your answer: it would count twice.
- The operating cash in a note, such as that of one business, of one subsidiary or of the \
parent company alone, is not the figure. Name it only where no cash-flow statement states \
the total for a fiscal year.
- A line printed by parts only is shown once for each part, as tag[part]. Where no report \
states the line for the whole company for some fiscal years, name every part of it, the \
discontinued operations' too, and every spelling: the tag, and as 'part' what stands in the \
square brackets. Name them only for those \
fiscal years, in a line of their own from 'since' to 'until': a later report may state the \
whole too, and the two would be added up.
- A dash in the table by quarter is mostly no gap. Where a later report restated a year and \
not its years to date, those quarters are inside one longer period, which code fills from the \
line you name. Do not search for them, and do not quote them from a page. If a period does \
lack an amount, code names it after your first answer.
- Quote from a page, in 'page_amounts', only for a period no tag gives, and so that cash \
provided is above zero: '+' where the page prints cash provided as a plain number and cash \
used in brackets, '-' where it prints cash used as a plain number, under a name such as 'Net \
cash used in operating activities'. A page states the year to date: quote it for the period \
from the first day of the fiscal year. A period no report states is 'not_stated'. A few old \
quarters that cannot be read are no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'outside:<tag>' for a named line that stands on no cash-flow statement, and 'uneven:<day>' \
where a quarter is worked out of a year to date that prints the total and one that prints the \
continuing and the discontinued operations apart: say that the two are the total. Mend the \
lines where they are wrong; give a reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

OPERATING_CASH_FLOW: FigureSpec = FigureSpec(
    figure=Figure.OPERATING_CASH_FLOW,
    name="operating cash flow",
    version="1",
    meaning=_MEANING,
    system=_SYSTEM,
    # No printed name joins it with something else: which line the change in
    # cash is added up from is told by the report's own sums
    # (``operating_cash_flow_doubts``).
    naming=Naming("operating cash flow", speaks_of_operating_cash, lambda text: False),
    place=OPERATING_SECTION,
    listed=_listed,
    listed_words=(
        "the lines that stand on no cash-flow statement and are the whole cash of operating "
        "activities by their tag, and the lines for receivables the company sold, which code "
        "adds by itself and you never name"
    ),
    within_a_year=False,
    printed_apart=(
        "the cash of operating activities a statement prints by business, with no line for the "
        "whole company"
    ),
    tag_example="us-gaap:NetCashProvidedByUsedInOperatingActivities",
    short=True,
    most_requests=12,
)
