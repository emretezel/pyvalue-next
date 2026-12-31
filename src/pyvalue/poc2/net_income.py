"""Net income: the group's, as printed (ADR 0155).

The last profit of an income statement before any part of it is taken off
for an owner. It is the profit of the whole group (the author's choice of
2026-12-31): the part of the outside owners of subsidiaries is in it, and so
are the dividends of preferred shares. It is as printed: a business sold or
closed is in it. The gates ask whether a year closed with a loss, and divide
the operating cash flow by it, which covers the whole group too.

Which lines can be the figure is told by their names, not by a list of tags
(ADR 0138): the one net income of a statement is tagged as the parent's part
where a company has no outside owners, and as the income available to common
shareholders at some. Every text handed in is in small letters: a line's
printed name and its tag.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side, name_of
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What a net income is called.
_NET_INCOME: tuple[str, ...] = (
    "net income",
    "net earnings",
    "net loss",
    "net (loss)",
    "net profit",
    "netincomeloss",
    "profitloss",
)
# What speaks of a net income and is not the profit of a period, or is a
# part of it only.
_NOT_NET_INCOME: tuple[str, ...] = (
    # An amount by share.
    "per share",
    "pershare",
    "per unit",
    "diluted",
    # The income with what went past the income statement.
    "comprehensive",
    # A profit before something is taken off, and the tax itself.
    "before",
    "income tax",
    "incometax",
    # The profit of a business that is no longer continued.
    "discontinued",
    # The part of the outside owners of subsidiaries, and what is given to
    # holders of other shares.
    "attributable to noncontrolling",
    "attributable to non-controlling",
    "attributable to redeemable",
    "attributabletononcontrolling",
    "attributabletoredeemable",
    "attributabletononredeemable",
    "minorityinterest",
    "allocated",
    "participating",
    # A share of another company's profit.
    "equity in",
    "equity method",
    "equitymethod",
    "unconsolidated",
    # A gain or a loss on one thing.
    "gain",
    "loss on",
    "losses on",
    # What the company would have earned.
    "pro forma",
    "proforma",
    # A cash-flow statement's first words.
    "reconcile",
)
# What a printed name says of a profit that leaves a sold business out. A
# tag that says so says nothing: CoStar Group tags its one net income as the
# income from continuing operations in three reports.
_CONTINUING: str = "continuing"
# The standard tags of the whole net income of a period, as their names
# read. A cash-flow statement opens with one of them, and a statement of
# equity states it again. Of the lines no income statement shows, only these
# are listed.
_WHOLE_NET_INCOME: frozenset[str] = frozenset({"profitloss", "netincomeloss"})


def speaks_of_net_income(text: str) -> bool:
    """Say whether a name is that of a company's profit of a period after tax."""
    return any(word in text for word in _NET_INCOME) and not any(
        word in text for word in _NOT_NET_INCOME
    )


def can_be_net_income(line: Line) -> bool:
    """Say whether a line can be the net income, or a profit after an owner's part.

    A line of an income statement is told by its name. The part of the
    company's own shareholders and the income available to common
    shareholders are among them: at a company with no outside owners and no
    preferred shares each is the one net income the statement prints. A
    line that stands elsewhere has to be the whole net income by its tag.
    """
    if not speaks_of_net_income(line.text) or _CONTINUING in line.label.lower():
        return False
    return line.on_sheet or name_of(line.tag).lower() in _WHOLE_NET_INCOME


def net_income_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the income statements that can be the figure."""
    return tuple(line for line in lines if line.on_sheet and can_be_net_income(line))


NET_INCOME_LINE: Place = Place(
    words="income statement",
    opening_head="THE LINES OF THE INCOME STATEMENTS THAT CAN BE NET INCOME.",
    shown="the lines of the income statements that can be net income",
    lines=net_income_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the income statement bounds a profit.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.INCOME,
)

_MEANING: str = (
    "The company's net income of the period: the last profit of its income statement before any "
    "part of it is taken off for an owner. It is the profit of the whole group: the part that "
    "belongs to the outside owners of subsidiaries (noncontrolling interests) is in it, and so "
    "are the dividends of preferred shares. It is as printed: the profit or loss of discontinued "
    "operations, a share of the profit of affiliates and one-off items are in it. A profit is "
    "above zero and a loss below zero, whatever the page calls the line. Where the statement "
    "prints one net income only, that line is the figure, whatever its tag. Not net income: the "
    "part attributable to the company or to its shareholders where the statement prints a net "
    "income above it, the part of the noncontrolling interests, the income available to common "
    "shareholders after preferred dividends, the income from continuing operations where a line "
    "for discontinued operations follows it, the comprehensive income, and an amount per share."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its net income. You name the lines \
of the company's reports that it is read from. You never type an amount: code reads the \
amounts from the lines you name, for every quarter and every fiscal year of the company's ten \
newest fiscal years, and works out the quarters no report states, such as the fourth.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen asks whether the company closed any of ten fiscal years with a loss, and divides \
its operating cash flow by the figure. The cash-flow statement covers the whole group, so the \
figure has to be the profit of the whole group, before it is divided among its owners.

WHAT YOU ARE SHOWN
The opening words show every report, and the lines that can be the figure, by quarter and by \
fiscal year: first those of the income statements, then those only a note or a cash-flow \
statement states. Below the tables is every tag of the company's reports, each once, whatever \
its name: its balance sheets, income statements, cash-flow statements and notes, and the tags \
stated for parts of the company only. The tables are picked by the lines' names; look through \
the list for a line of net income they do not show. \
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
- none: not for this figure. Every income statement prints a net income, and code refuses an \
answer of none.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Mostly one line is the figure, under one tag in a report. Name every tag that line has had \
on the income statement over the years, each with '+', in one line of the answer.
- The sign is always '+'. A tag states a profit above zero and a loss below zero, also where \
the page calls the line 'Net loss' and prints the loss as a plain number. Never turn it with \
'-'.
- Where the income statement prints a net income and below it the parts attributable to \
noncontrolling interests and to the company, name the line above the parts: the net income \
before the noncontrolling interests' part is taken off. It is often tagged ProfitLoss, and \
the company's part NetIncomeLoss.
- Where the income statement prints one net income only, name it whatever its tag: \
NetIncomeLoss at a company with no noncontrolling interests, and also a tag of the income \
available to common shareholders or of the income from continuing operations where the \
statement prints no other net income. Go by the printed name and by where the line stands, \
not by the tag's name.
- Two tags may not both be stated by one report: they would be added up. Never name the net \
income and the part attributable to the company in one line. Where the statement printed one \
net income in some fiscal years and the parts in others, split the answer with 'since' and \
'until' on the first day of a fiscal year and the day before it, never inside a year. A \
later report states its earlier years again in its own form: a year belongs to the line that \
the newest report stating it prints.
- The income from continuing operations is not the figure where a profit or loss of \
discontinued operations follows it: name the line after the two. The income available to \
common shareholders, after preferred dividends, is not the figure where a net income stands \
above it.
- The net income on a cash-flow statement or in a note is the income statement's line stated \
again: never name it beside that line. Name it in its place only where the income statement \
prints the part attributable to the company and no line for the whole group.
- A line printed by parts only is shown once for each part, as tag[part]. Where no report \
states the line for the whole company for some fiscal years, name every part of it, the \
discontinued operations' too, and every spelling: the tag, and as 'part' what stands in the \
square brackets. Name them only for those fiscal years, in a line of their own from 'since' \
to 'until': a later report may state the whole too, and the two would be added up.
- A dash in the table by quarter is mostly no gap. Where a later report restated a year and \
not its quarters, those quarters are inside one longer period, which code fills from the line \
you name. Do not search for them, and do not quote them from a page. If a period does lack an \
amount, code names it after your first answer.
- Quote from a page, in 'page_amounts', only for a period no tag gives, and so that a profit \
is above zero: '+' where the page prints a profit as a plain number and a loss in brackets, \
'-' where it prints a loss as a plain number, under a name such as 'Net loss'. A period no \
report states is 'not_stated'. A few old quarters that cannot be read are no reason for \
'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'outside:<tag>' for a named line that stands on no income statement. Mend the lines where \
they are wrong; give a reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

NET_INCOME: FigureSpec = FigureSpec(
    figure=Figure.NET_INCOME,
    name="net income",
    version="1",
    meaning=_MEANING,
    system=_SYSTEM,
    # No printed name joins it with something else: which line is the last
    # profit before it is divided is told by the report's own sums
    # (``net_income_doubts``).
    naming=Naming("net income", speaks_of_net_income, lambda text: False),
    place=NET_INCOME_LINE,
    listed=can_be_net_income,
    listed_words=(
        "the lines that stand on no income statement and are the whole net income of a period "
        "by their tag"
    ),
    within_a_year=False,
    printed_apart="the profits a statement prints by business, with no line for the whole company",
    tag_example="us-gaap:ProfitLoss",
    short=True,
    most_requests=12,
)
