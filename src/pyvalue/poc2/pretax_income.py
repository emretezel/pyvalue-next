"""Pretax income: the line the income tax is taken from (ADR 0146).

The last line of the income statement before the tax, as printed, for the
company as a whole. The gates divide the income tax by it, for the rate that
operating profit is taxed at, so it has to be the profit that tax is on.

Operating profit is worked out from the same line where a company prints no
operating line, and tells it by the same names (``speaks_of_pretax_income``).
Which lines can be the figure is told by their names, not by a list of tags
(ADR 0138). Every text handed in is in small letters: a line's printed name
and its tag.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What a profit before tax is called.
_BEFORE_TAX: tuple[str, ...] = (
    "before income tax",
    "before provision",
    "before tax",
    "before income and",
    "beforeincometax",
    "beforetax",
)
_NOT_BEFORE_TAX: tuple[str, ...] = (
    "comprehensive",
    "oci",
    "discontinued",
    "disposal",
    "hedge",
    "currency",
    "unrealized",
    "reclassification",
    "equity earnings, before",
    # A share of another company's profit. The long tag of pretax income
    # ends in the same words.
    ":incomelossfromequitymethod",
    "gain (loss)",
    "gainloss",
    "pro forma",
    "proforma",
)


def speaks_of_pretax_income(text: str) -> bool:
    """Say whether a name is that of a company's profit before income tax."""
    return any(word in text for word in _BEFORE_TAX) and not any(
        word in text for word in _NOT_BEFORE_TAX
    )


# How a note's label says that a line is one part of the company's income. A
# tag that ends the same way says nothing: PulteGroup tags the whole so.
_A_PART: tuple[str, ...] = (", domestic", ", foreign")


def is_the_companys_pretax_income(text: str) -> bool:
    """Say whether a name is that of the whole company's profit before income tax."""
    return speaks_of_pretax_income(text) and not any(word in text for word in _A_PART)


def can_be_pretax_income(line: Line) -> bool:
    """Say whether a line can be pretax income, or its domestic or its foreign part."""
    return speaks_of_pretax_income(line.text)


def pretax_income_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the income statements that can be the figure."""
    return tuple(line for line in lines if line.on_sheet and can_be_pretax_income(line))


INCOME_BEFORE_TAX: Place = Place(
    words="income statement",
    opening_head="THE LINES OF THE INCOME STATEMENTS THAT CAN BE PRETAX INCOME.",
    shown="the lines of the income statements that can be pretax income",
    lines=pretax_income_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the income statement bounds a profit.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.INCOME,
)

_MEANING: str = (
    "The company's profit of the period before income tax: the last line of the income statement "
    "before the income tax is taken off, as printed, one-off charges and gains included. It is "
    "that of the whole company, the minority shareholders' part included, and of its continuing "
    "operations. Where equity earnings (the share in other companies' profits) are added below "
    "the income tax, they are not in it; where they are added above it, they are. A loss stays "
    "below zero."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its pretax income. You name the \
lines of the company's reports that it is read from. You never type an amount: code reads the \
amounts from the lines you name, for every quarter and every fiscal year of the company's ten \
newest fiscal years, and works out the quarters no report states, such as the fourth.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen divides the income tax by it, for the rate the company is taxed at. So it has to be \
the line that tax is taken from.

WHAT YOU ARE SHOWN
The opening words show every report, and the lines that can be the figure, by quarter and by \
fiscal year: first those of the income statements, then those only a note or a cash-flow \
statement states. Below the tables is every tag of the company's reports, each once, whatever \
its name: its balance sheets, income statements, cash-flow statements and notes, and the tags \
stated for parts of the company only. The tables are picked by the lines' names; look through \
the list for a line of pretax income they do not show. \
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
- none: never right here. Every company has a pretax income or loss.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Mostly one line is the figure, and only its tag has changed over the years. Name every tag \
it has had on the income statement, each with '+', in one line of the answer.
- Two tags may not both be stated by one report: they would be added up. Where a report states \
the figure under one tag on its income statement and under another in a note, name the first \
alone for those fiscal years, and split the answer with 'since' and 'until' on the first day of \
a fiscal year and the day before it, never inside a year.
- Go by the printed name and not by the tag's. A company may print 'Income before income taxes' \
under a tag that speaks of net income, or of domestic income.
- Where the income statement prints two such lines, one before and one after equity earnings, \
investment income or a financial business, the figure is the one the income tax is taken from. \
Look at the statement where the names leave it open.
- A note's total that takes in what the statement adds below the tax is another line.
- The income of a segment, of a part of the company or of a subsidiary is not the figure. \
Neither is a profit before tax that is called adjusted or pro forma.
- Only where no report states a line for the whole company for a period, name the note's \
domestic and foreign income before tax together, both with '+'.
- Net income plus income tax is never the figure: discontinued operations and equity earnings \
stand between them.
- A dash in the table by quarter is mostly no gap. Where a later report restated a year and \
not its quarters, those quarters are inside one longer period, which code fills from the line \
you name. Do not search for them, and do not quote them from a page. If a period does lack an \
amount, code names it after your first answer.
- A line printed by parts only is shown once for each part, as tag[part]. Name every part and \
every spelling of it: the tag, and as 'part' what stands in the square brackets.
- Quote from a page, in 'page_amounts', only for a period no tag gives. A period no report \
states is 'not_stated'. A few old quarters that cannot be read are no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'outside:<tag>' for a named line that stands on no income statement. Mend the lines where they \
are wrong; give a reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

PRETAX_INCOME: FigureSpec = FigureSpec(
    figure=Figure.PRETAX_INCOME,
    name="pretax income",
    # Version 2 says that a quarter without an amount is mostly no gap: most of
    # the first run's requests went into looking for such quarters. Version 3
    # says that the opening ends with every tag of the company's reports
    # (ADR 0151).
    version="3",
    meaning=_MEANING,
    system=_SYSTEM,
    # No printed name joins it with something else: what a line takes in is
    # told by the report's own sums (``pretax_income_doubts``).
    naming=Naming("income before tax", is_the_companys_pretax_income, lambda text: False),
    place=INCOME_BEFORE_TAX,
    listed=can_be_pretax_income,
    listed_words=(
        "the lines that stand on no income statement and whose name speaks of income before tax"
    ),
    within_a_year=False,
    printed_apart="domestic and foreign income before income taxes",
    tag_example=(
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxes"
        "ExtraordinaryItemsNoncontrollingInterest"
    ),
    short=True,
    most_requests=12,
)
