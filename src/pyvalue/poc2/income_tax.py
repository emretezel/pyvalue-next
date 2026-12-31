"""Income tax: the line taken off pretax income (ADR 0148).

The income tax an income statement charges to the period, as printed, for
the company's continuing operations. The gates divide it by pretax income,
for the rate that operating profit is taxed at, so it has to be the tax on
that profit: the line the statement takes off it, and no part of that line.

Nearly every company states it under one tag. Which lines can be the figure
is told by their names all the same, not by a list of tags (ADR 0138). Every
text handed in is in small letters: a line's printed name, its tag and, for
a line stated by parts, the part.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side, name_of
from pyvalue.poc2.pretax_income import speaks_of_pretax_income
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What an income tax is called.
_INCOME_TAX: tuple[str, ...] = (
    "income tax",
    "incometax",
    "taxes on income",
    "provision for taxes",
)
# What speaks of income tax and is not the tax of the period's profit.
_NOT_INCOME_TAX: tuple[str, ...] = (
    # A profit before the tax.
    "before",
    # A profit after it: equity earnings or a business no longer continued.
    "net of",
    "netof",
    # The tax of a business that is no longer continued.
    "discontinued",
    # The tax on what is not in the profit.
    "comprehensive",
    "oci",
    "per share",
    "pershare",
    # Chevron's and Sempra's taxes on what they sell and own.
    "other than",
)
# The standard tags of the whole tax of a period, as their names end. A note
# states dozens of lines that speak of income tax: its current and deferred
# parts, those of each country, and a table that explains the rate. Of the
# lines no income statement shows, only these are listed.
_WHOLE_TAX: frozenset[str] = frozenset(
    {"incometaxexpensebenefit", "incometaxexpensebenefitcontinuingoperations"}
)


def speaks_of_income_tax(text: str) -> bool:
    """Say whether a name is that of an income tax charged on a period's profit."""
    return (
        any(word in text for word in _INCOME_TAX)
        and not any(word in text for word in _NOT_INCOME_TAX)
        and not speaks_of_pretax_income(text)
    )


def can_be_income_tax(line: Line) -> bool:
    """Say whether a line can be the income tax, or a part of it an income statement prints.

    A line of an income statement is told by its name. A line that stands
    elsewhere has to be the whole tax by its tag: a note's current or
    deferred tax is a part of the figure and never the figure.
    """
    if not speaks_of_income_tax(line.text):
        return False
    return line.on_sheet or name_of(line.tag).lower() in _WHOLE_TAX


def income_tax_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the income statements that can be the figure."""
    return tuple(line for line in lines if line.on_sheet and can_be_income_tax(line))


INCOME_TAX_LINE: Place = Place(
    words="income statement",
    opening_head="THE LINES OF THE INCOME STATEMENTS THAT CAN BE INCOME TAX.",
    shown="the lines of the income statements that can be income tax",
    lines=income_tax_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the income statement bounds a tax.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.INCOME,
)

_MEANING: str = (
    "The income tax the company's income statement charges to the period: the line it takes off "
    "its income before income taxes, as printed, the current and the deferred tax together, "
    "one-off tax charges and credits included. It is that of the whole company and of its "
    "continuing operations. An expense is above zero and a benefit (a credit) below zero, "
    "whatever sign the page prints it with. Not income tax: the tax of discontinued operations, "
    "taxes other than on income, the income taxes paid in cash, and the tax on other "
    "comprehensive income."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its income tax. You name the lines \
of the company's reports that it is read from. You never type an amount: code reads the \
amounts from the lines you name, for every quarter and every fiscal year of the company's ten \
newest fiscal years, and works out the quarters no report states, such as the fourth.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen divides it by the income before income taxes, for the rate the company is taxed at. \
So it has to be the line the income statement takes off that income, whole.

WHAT YOU ARE SHOWN
The opening words show every report, and the lines that can be the figure, by quarter and by \
fiscal year: first those of the income statements, then those only a note or a cash-flow \
statement states. Below the tables is every tag of the company's reports, each once, whatever \
its name: its balance sheets, income statements, cash-flow statements and notes, and the tags \
stated for parts of the company only. The tables are picked by the lines' names; look through \
the list for a line of income tax they do not show. \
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
- none: the income statement charges no income tax in these periods, which is zero. Only for \
periods no report states an income tax for.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Mostly one line is the figure, under one tag in every report. Name every tag it has had on \
the income statement, each with '+', in one line of the answer.
- The sign is always '+'. A tag states an expense above zero and a benefit below zero, also \
where the page prints the line as '(provision for) benefit from taxes' and an expense in \
brackets. Never turn it with '-'.
- Two tags may not both be stated by one report: they would be added up. Where a report states \
the figure under one tag on its income statement and under another in a note, name the first \
alone for those fiscal years, and split the answer with 'since' and 'until' on the first day of \
a fiscal year and the day before it, never inside a year.
- Go by the printed name and not by the tag's.
- Where the income statement prints the current and the deferred income tax apart, and no \
line for both, name the two with '+' in one line read as 'all'. A deferred or a current tax \
that stands in a note or on the cash-flow statement is a part of the line you name: never \
name it beside that line, nor in its place.
- The tax of discontinued operations is not the figure, also where the income statement prints \
it under the same words. Neither are taxes other than on income, the income taxes paid, or \
the tax on other comprehensive income.
- A line printed by parts only is shown once for each part, as tag[part]. Name the part that \
is of the continuing operations, and every spelling of it: the tag, and as 'part' what stands \
in the square brackets. Name it only for the fiscal years no report states the line for the \
whole company for, in a line of its own from 'since' to 'until': a later report may state \
both, and the two would be added up.
- Where the income statement of a period prints no income tax, or a dash in its place, and \
its net income is its income before income taxes, the figure is zero: give those periods a \
line of their own read as 'none', from 'since' to 'until'. Never for a period a report states \
an income tax for, be it zero.
- A dash in the table by quarter is mostly no gap. Where a later report restated a year and \
not its quarters, those quarters are inside one longer period, which code fills from the line \
you name. Do not search for them, and do not quote them from a page. If a period does lack an \
amount, code names it after your first answer.
- Quote from a page, in 'page_amounts', only for a period no tag gives, and so that an expense \
is above zero: '+' where the page prints an expense as a plain number, '-' where it prints an \
expense in brackets. A period no report states is 'not_stated'. A few old quarters that cannot \
be read are no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'outside:<tag>' for a named line that stands on no income statement; 'zero' for periods you \
answer 'none' for where no sum of a report shows it: say where the income statement shows \
that no income tax is charged. Mend the lines where they are wrong; give a reason only where \
they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

INCOME_TAX: FigureSpec = FigureSpec(
    figure=Figure.INCOME_TAX,
    name="income tax",
    # Version 2 says that the opening ends with every tag of the company's reports (ADR 0151).
    version="2",
    meaning=_MEANING,
    system=_SYSTEM,
    # No printed name joins it with something else: what a line is, is told
    # by the report's own sums (``income_tax_doubts``).
    naming=Naming("income tax", speaks_of_income_tax, lambda text: False),
    place=INCOME_TAX_LINE,
    listed=can_be_income_tax,
    listed_words=(
        "the lines that stand on no income statement and are the whole income tax of a period "
        "by their tag"
    ),
    within_a_year=False,
    printed_apart="the current and the deferred income tax an income statement prints apart",
    tag_example="us-gaap:IncomeTaxExpenseBenefit",
    short=True,
    most_requests=12,
)
