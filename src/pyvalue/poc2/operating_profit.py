"""Operating profit, the second trial's first figure of a period (ADR 0145).

The line a company prints for it, one-off charges and all; and where it
prints none, pretax income plus interest expense less interest income. Both
are the author's decisions of 2026-12-28. It is before tax: the gates that
want it after tax take the tax off themselves.

Which lines can be the figure is told by their names, not by a list of tags
(ADR 0138): an operating profit, a profit before tax, an interest. Every
text handed in is in small letters: a line's printed name and its tag.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.statements.figures import Figure

# What a company calls its operating profit, and the tags' names for it.
_OPERATING: tuple[str, ...] = (
    "operating income",
    "operating profit",
    "operating earnings",
    "operating loss",
    "operating (loss",
    "from operations",
    "operatingincome",
    "operatingprofit",
    "operatingearnings",
)

# What makes such a name another thing: a line above or below the operating
# profit, a part of the company, a tax or a cash amount.
_NOT_OPERATING: tuple[str, ...] = (
    "nonoperating",
    "non-operating",
    "other operating",
    "otheroperating",
    "net operating loss",
    "netoperatingloss",
    "discontinued",
    "disposal group",
    "segment",
    "comprehensive",
    "infrequent",
    "cash",
    "tax",
    "noncontrolling",
    "currency",
    "derivative",
    "equity method",
    "pro forma",
    "proforma",
)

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

# What a company earns on its cash and securities is called, and what only
# sounds like it.
_INVESTMENT_INCOME: tuple[str, ...] = (
    "investment income",
    "investmentincomenet",
    "investmentincomenonoperating",
)
_NOT_INVESTMENT_INCOME: tuple[str, ...] = ("equity", "affiliate", "amortization")

# What makes a line named after interest no interest of the period's profit:
# interest as a share in a company, what was paid in cash or put into an
# asset, and what is a part of something else.
_NOT_INTEREST: tuple[str, ...] = (
    "noncontrolling",
    "non-controlling",
    "minority",
    "equity interest",
    "equityinterest",
    "interests",
    "interest in ",
    "interestin",
    "mineral",
    "interest paid",
    "interestpaid",
    "paid for interest",
    "payment",
    "proceeds",
    "purchase",
    "defined benefit",
    "definedbenefit",
    "tax benefits",
    "tax examination",
    "taxexamination",
    "tax reconciliation",
    "comprehensive",
    "accrued",
    "finance lease",
    "financelease",
    "capital lease",
    "capitallease",
    "before interest",
    "beforeinterest",
    "earnings before",
    "net of tax",
    "pro forma",
    "proforma",
    "variable interest",
)


def speaks_of_operating_profit(text: str) -> bool:
    """Say whether a name is that of a company's operating profit."""
    return any(word in text for word in _OPERATING) and not any(
        word in text for word in _NOT_OPERATING
    )


def speaks_of_pretax_income(text: str) -> bool:
    """Say whether a name is that of a company's profit before income tax."""
    return any(word in text for word in _BEFORE_TAX) and not any(
        word in text for word in _NOT_BEFORE_TAX
    )


def speaks_of_investment_income(text: str) -> bool:
    """Say whether a name is that of what a company earns on its cash and securities.

    PACCAR prints one line for it, "Investment income", and states no
    interest income apart. A share in another company's profit is none.
    """
    return any(word in text for word in _INVESTMENT_INCOME) and not any(
        word in text for word in _NOT_INVESTMENT_INCOME
    )


def speaks_of_interest(text: str) -> bool:
    """Say whether a name is that of interest a company is charged or earns."""
    return (
        ("interest" in text or speaks_of_investment_income(text))
        and not any(word in text for word in _NOT_INTEREST)
        and not speaks_of_pretax_income(text)
    )


def speaks_of_something_besides_interest(text: str) -> bool:
    """Say whether a printed name joins interest with another income or expense."""
    if "interest" in text:
        # The standard names of interest in a note on other income: interest
        # alone, and no other thing.
        if text in ("interest expense, other", "interest income, other"):
            return False
        return "other" in text
    return speaks_of_investment_income(text)


def can_be_operating_profit(line: Line) -> bool:
    """Say whether a line can be operating profit or a part of it worked out.

    A note splits pretax income into its domestic and foreign part, neither
    of which is the company's. PulteGroup tags the whole as the domestic
    part, and prints it on its income statement.
    """
    text = line.text
    if not line.on_sheet and ("domestic" in text or "foreign" in text or "capitalized" in text):
        return False
    return (
        speaks_of_operating_profit(text)
        or speaks_of_pretax_income(text)
        or speaks_of_interest(text)
    )


def operating_profit_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the income statements that can be the figure, the operating lines first."""
    shown = [line for line in lines if line.on_sheet and can_be_operating_profit(line)]

    def place(line: Line) -> int:
        if speaks_of_operating_profit(line.text):
            return 0
        return 1 if speaks_of_pretax_income(line.text) else 2

    return tuple(sorted(shown, key=place))


INCOME_STATEMENT: Place = Place(
    words="income statement",
    opening_head=(
        "THE LINES OF THE INCOME STATEMENTS THAT CAN BE OPERATING PROFIT OR A PART OF IT: "
        "operating lines, then income before tax, then interest."
    ),
    shown="the lines of the income statements that can be operating profit or a part of it",
    lines=operating_profit_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the income statement bounds a profit.
    is_total=lambda line: False,
    side=Side.EARNED,
)

_MEANING: str = (
    "What the company earned in the period from its business, before interest and before income "
    "tax. Where the income statement prints a line for it for the whole company (operating "
    "income, operating profit, income from operations), it is that line as printed, with every "
    "one-off charge or gain the company put above it. Where the income statement prints no such "
    "line, it is income before income taxes plus interest expense less interest income. Other "
    "gains and losses stay in. All interest expense is added back, that of a lending arm too. "
    "Interest income that is part of the company's revenue stays in. Where the company states no "
    "interest income apart, none is taken off. A loss stays below zero."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its operating profit. You name the \
lines of the company's reports that it is read from. You never type an amount: code reads the \
amounts from the lines you name, for every quarter and every fiscal year of the company's ten \
newest fiscal years, and works out the quarters no report states, such as the fourth.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen divides it, after tax, by the capital in the business: debt and equity less cash. \
Interest is what that capital costs, so it must not be taken off twice or left in.

WHAT YOU ARE SHOWN
The opening words show every report, and the lines that can be the figure or a part of it, by \
quarter and by fiscal year: first those of the income statements, then those only a note or a \
cash-flow statement states. For nearly every company the tables are all you need: answer in \
your first reply, with submit. Code reads your lines and keeps the answer, or shows you what \
they give and its doubts, and you mend it. You may answer three times.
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
- none: never right here. Every company has an operating profit or loss.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Where an income statement prints an operating line, name that line alone, with '+', and \
nothing beside it. Do not correct it for one-offs, other income or interest.
- An operating profit that stands in a note only is not such a line: it is mostly the total of \
the segments. Work the figure out.
- To work it out, put in one line: income before income taxes with '+', interest expense with \
'+', interest income with '-'. Name every tag each of the three has had over the years; a \
report states one of them.
- Income before income taxes is the line the income statement prints, also where it is before \
equity earnings. A note's total that takes them in is another line: do not name it.
- One interest expense may be tagged twice, on the income statement and in a note. Name the \
income statement's. Name a note's tag only for periods the income statement prints none, and \
never one that is a part of the line you name.
- Where the income statement prints one net line of interest, such as 'interest expense, net', \
take it back whole: '+' where the line is an expense, '-' where its tag is an income \
(InterestIncomeExpenseNet and the like: the tag states an expense below zero). Name nothing \
else of interest beside it.
- A line that joins interest expense with other things, such as 'interest and other expenses, \
net', stays in the profit where any line or note states an interest expense apart for the same \
periods, be it a lending arm's alone. It is taken back only where none does.
- A printed line 'investment income' is what the company earned on its cash and securities. \
Take it off with '-' where no line states interest income apart, and not beside one that does.
- Take interest income off only where it is stated for quarters as well as years. A line \
stated once a year is taken off the year and not off its first nine months, and the fourth \
quarter comes out wrong: leave such a line out, and say so.
- Interest income that is printed as revenue, such as a lending arm's, or interest on money \
held for clients, is business and is never taken off. A lending arm's interest expense is \
added back with the rest.
- A line of interest expense may leave the lending arm's out, which then stands on a line or in \
a note of its own. Name the line that holds both, or name both.
- Interest a builder has put into the cost of what it sells stays in that cost.
- Where the company began or stopped printing an operating line, use two lines, split with \
'since' and 'until' on the first day of a fiscal year and the day before it, never inside a \
year. Name the printed line for every fiscal year it is stated for, also where a later report \
states it for an earlier year.
- A quarter shown as 'inside a longer period' needs nothing from you.
- A line printed by parts only is shown once for each part, as tag[part]. Name every part and \
every spelling of it: the tag, and as 'part' what stands in the square brackets.
- Quote from a page, in 'page_amounts', only for a period no tag gives. A period no report \
states is 'not_stated'. A few old quarters that cannot be read are no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'unnamed:<tag>' for an operating line of the income statement you do not name; \
'outside:<tag>' for a named line that stands on no income statement; 'mixed:<tag>' for a named \
line that joins interest with something else; 'interest:<tag>' for interest the income \
statement prints that you do not name. Mend the lines where they are wrong; give a \
reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

OPERATING_PROFIT: FigureSpec = FigureSpec(
    figure=Figure.OPERATING_INCOME,
    name="operating profit",
    version="4",
    meaning=_MEANING,
    system=_SYSTEM,
    naming=Naming(
        "operating profit", speaks_of_operating_profit, speaks_of_something_besides_interest
    ),
    place=INCOME_STATEMENT,
    listed=can_be_operating_profit,
    listed_words=(
        "the lines that stand on no income statement and whose name speaks of an operating "
        "profit, of income before tax or of interest"
    ),
    within_a_year=False,
    printed_apart="income before income taxes and interest expense",
    tag_example="us-gaap:OperatingIncomeLoss",
    short=True,
    most_requests=12,
)
