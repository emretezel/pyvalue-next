"""Interest expense: what a company is charged for the money it borrowed (ADR 0161).

The line a company's income statement prints for the interest on its
borrowings. The screen holds the operating profit against it: whether the
business earns its interest several times over (gate 9).

It is as printed. Interest income is never taken off. Where a statement
prints one net line and calls it an expense, "Interest expense, net", that
line is the figure, whole (the first trial's reading, ADR 0060). A lending
arm's interest is the company's, as its borrowings are the company's debt
(ADR 0141): Caterpillar prints the interest of its financial products among
its costs and the rest further down, and both are the figure.

A statement may print no interest line of its own: none at all, or one
joined with other income and expenses, as HP's "Interest and other, net".
Such a line holds more than interest and is never the figure (ADR 0076
keeps the non-operating line a figure of its own). A note's line then
serves. A company that owes no borrowed money has none, which is zero; one
that owes and states no interest has no amount, and never zero: a zero
passes the gate.

It cannot be below zero (ADR 0052, ADR 0152). A tag that means interest
income less interest expense states an expense below zero, so a line under
it is named with a minus; the report's own sum to its income before tax
says which sign is right (``interest_expense_doubts``).

Which lines can be the figure is told by their names, not by a list of tags
(ADR 0138). Every text handed in is in small letters. The test is the
figure's own: that of operating profit drops every tag that begins
`InterestIncome`, and so every net interest tag.

Author: Emre Tezel
"""

import re
from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side, name_of
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What a charge is called in a printed name: "Interest expense", "Interest
# and other borrowing expenses", a utility's "Interest charges".
_CHARGED: tuple[str, ...] = ("expense", "charge")
# What the standard tags of the figure begin with, as their names read. A
# line under one is an interest expense whatever its page calls it.
_EXPENSE_TAGS: tuple[str, ...] = (
    "interestexpense",
    "financinginterestexpense",
    "interestanddebtexpense",
)
# What the standard tags that mean interest income less interest expense
# begin with: an expense stands below zero under them.
_NET_INCOME_TAGS: tuple[str, ...] = ("interestincomeexpense", "interestrevenueexpense")
# The standard tags of a statement's line of other income and expenses, as
# their names read. Such a line is never the figure; the opening shows it,
# so that the agent sees what the statement prints in place of interest.
_NON_OPERATING: frozenset[str] = frozenset(
    {"nonoperatingincomeexpense", "othernonoperatingincomeexpense"}
)
# What a page puts in brackets says what a line can also be, not what it
# is: "Interest income (expense), net" is an income, and "Interest (income)
# expense, net" an expense.
_IN_BRACKETS: re.Pattern[str] = re.compile(r"\([^)]*\)")
# What makes a line named after interest no interest charged on borrowings:
# interest as a share in a company, on a tax or a pension, what was paid in
# cash or is still owed, a rent, and what is inside another total.
_NOT_THE_FIGURE: tuple[str, ...] = (
    "tax",
    "penalt",
    "pension",
    "defined benefit",
    "definedbenefit",
    "postretirement",
    "comprehensive",
    "reclassification",
    "equity method",
    "equitymethod",
    "noncontrolling",
    "non-controlling",
    "minority",
    "variable interest",
    "variableinterest",
    "paid",
    "payable",
    "accrued",
    "before interest",
    "beforeinterest",
    "intercompany",
    "pro forma",
    "proforma",
)
# What a standard tag says of interest that is not on borrowings, where the
# printed name need not: the interest of a finance lease, which a note
# states apart, and what a bank pays on deposits. A statement's own line
# "Interest expense, including finance leases" is still the figure.
_NOT_BY_ITS_TAG: tuple[str, ...] = ("lease", "deposit")
# What a part of the company is called that is no business of it: what a
# hedge moved out of other comprehensive income into the interest expense.
# A statement of comprehensive income prints such an amount by parts only,
# under the tag of the interest expense itself.
_NOT_A_BUSINESS: tuple[str, ...] = (
    "reclassification",
    "derivative",
    "hedg",
    "equitycomponents",
    "comprehensiveincome",
)
# What a name may say after "other" and still be a cost of borrowing:
# PACCAR's "Interest and other borrowing expenses".
_STILL_BORROWING: tuple[str, ...] = (
    "other borrowing",
    "other debt",
    "other financ",
    # A net line names what is taken off it.
    "interest income",
)
# The standard labels of interest expense that say where it is counted, and
# nothing of another expense.
_PLAIN_LABELS: frozenset[str] = frozenset({"interest expense, other"})
# What a name speaks of that is no interest: a line that joins interest with
# one of these holds more than the figure.
_SOMETHING_ELSE: tuple[str, ...] = (
    "other",
    "income",
    "gain",
    "loss",
    "dividend",
    "miscellaneous",
    "foreign",
    "exchange",
)


def _plain(name: str) -> str:
    """Return a printed name without what it puts in brackets."""
    return _IN_BRACKETS.sub(" ", name)


def speaks_of_interest(text: str) -> bool:
    """Say whether a name speaks of interest a company is charged or earns, of whatever kind."""
    return "interest" in text and not any(word in text for word in _NOT_THE_FIGURE)


def named_as_the_figure(name: str, tag: str) -> bool:
    """Say whether a line can be the figure or a part of it, by its printed name and its tag.

    A line whose name speaks of interest and of an expense is one: a plain
    "Interest expense", a net line called an expense, a lending arm's. So
    is a line under a standard tag of interest expense, whatever its page
    calls it. A line called an income is none, also under a tag that means
    income less expense: CoStar Group's "Interest income (expense), net".
    What stands in brackets is not what the line is.

    Args:
        name: What a page calls the line, in small letters.
        tag: Its tag, in small letters.
    """
    if any(word in f"{name} {tag}" for word in _NOT_THE_FIGURE):
        return False
    if any(word in name_of(tag) for word in _NOT_BY_ITS_TAG):
        return False
    plain = _plain(name)
    if "interest" in plain and any(word in plain for word in _CHARGED):
        return True
    return name_of(tag).startswith(_EXPENSE_TAGS)


def joins_something_else(name: str) -> bool:
    """Say whether a printed name joins interest with something that is no cost of borrowing.

    "Interest and other expense", "Interest expense and other income, net",
    Ford's "Ford Credit interest, operating, and other expenses". A line
    named so holds more than the figure, and is read only on purpose.

    Args:
        name: What a page calls the line, in small letters.
    """
    plain = _plain(name).strip()
    if plain in _PLAIN_LABELS:
        return False
    for words in _STILL_BORROWING:
        plain = plain.replace(words, " ")
    return any(word in plain for word in _SOMETHING_ELSE)


def states_income_less_expense(tag: str) -> bool:
    """Say whether a standard tag means interest income less interest expense.

    An expense stands below zero under such a tag, so a line under it is
    taken with a minus.

    Args:
        tag: The tag, as a report writes it.
    """
    return tag.startswith("us-gaap:") and name_of(tag).lower().startswith(_NET_INCOME_TAGS)


def states_an_expense(tag: str) -> bool:
    """Say whether a standard tag means an interest expense, which stands above zero under it."""
    return tag.startswith("us-gaap:") and name_of(tag).lower().startswith(_EXPENSE_TAGS)


def printed_name(line: Line) -> str:
    """Return what a line is called on a page, in small letters; its tag's name where no page says.

    What a line is besides interest is told by its printed name alone: one
    standard tag is used for a plain line at one company and a joined line
    at another.
    """
    return (line.label or name_of(line.tag)).lower()


def of_no_business(line: Line) -> bool:
    """Say whether a line is stated for a part of the company that is no business of it.

    Caterpillar's and PACCAR's reports state, under the tag of their
    interest expense, what a hedge moved into it out of other comprehensive
    income, by the kind of hedge. It is no line of an income statement.
    """
    return line.part is not None and any(word in line.part.lower() for word in _NOT_A_BUSINESS)


def can_be_interest_expense(line: Line) -> bool:
    """Say whether a line can be the figure or a part of it, by its name."""
    return not of_no_business(line) and named_as_the_figure(printed_name(line), line.tag.lower())


def is_interest_expense_alone(line: Line) -> bool:
    """Say whether a line is an interest expense by its name, and nothing else beside it.

    Such a line states the figure for the periods it is stated for: code
    asks about one an answer leaves out, and refuses a 'none' beside one.
    """
    return can_be_interest_expense(line) and not joins_something_else(printed_name(line))


def is_never_the_figure(line: Line) -> bool:
    """Say whether a line is one an answer on interest expense never names.

    A line the page calls an income, such as "Interest income" or CoStar
    Group's "Interest income (expense), net": interest income is never
    taken off, and a net line called an income is no expense. And a
    statement's line of other income and expenses, which holds more than
    interest (ADR 0076): HP's "Interest and other, net".
    """
    if can_be_interest_expense(line):
        return False
    plain = _plain(printed_name(line))
    return name_of(line.tag).lower() in _NON_OPERATING or "income" in plain or "revenue" in plain


def _speaks_of_the_figure(text: str) -> bool:
    """Say whether a line's printed name and tag, written as one text, are those of the figure."""
    name, _, tag = text.rpartition(" ")
    return named_as_the_figure(name, tag)


def interest_expense_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the income statements that can be the figure, the plain ones first.

    A line that joins interest with something else comes last: it is the
    figure only where the statement prints no other line for its interest.
    """
    shown = [line for line in lines if line.on_sheet and can_be_interest_expense(line)]
    return tuple(sorted(shown, key=lambda line: joins_something_else(printed_name(line))))


def _listed(line: Line) -> bool:
    """Say whether the opening shows a line.

    One that can be the figure, wherever it stands: the figure may be in a
    note alone. And the lines of an income statement that speak of interest
    and are not the figure, or that are its line of other income and
    expenses: the agent sees what the statement prints in place of an
    interest expense.
    """
    if can_be_interest_expense(line):
        return True
    if of_no_business(line):
        return False
    return line.on_sheet and (
        speaks_of_interest(f"{printed_name(line)} {line.tag.lower()}")
        or name_of(line.tag).lower() in _NON_OPERATING
    )


CHARGED: Place = Place(
    words="income statement",
    opening_head=(
        "THE LINES OF THE INCOME STATEMENTS THAT CAN BE INTEREST EXPENSE OR A PART OF IT: those "
        "that are interest expense alone, then those that join it with something else."
    ),
    shown="the lines of the income statements that can be interest expense",
    lines=interest_expense_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the income statement bounds the figure.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.INCOME,
)

_MEANING: str = (
    "What the company is charged in the period for the money it has borrowed: the interest "
    "expense its income statement prints. It is of the whole company and as printed. Interest "
    "income is never taken off: where the statement prints 'Interest expense' and 'Interest "
    "income' apart, the figure is the expense alone. Where the statement prints one net line "
    "and calls it an expense, such as 'Interest expense, net' or 'Net interest expense', that "
    "line is the figure, whole. A line that holds a little more of the cost of borrowing is "
    "read whole: 'Interest expense, net of capitalized interest', 'Interest and debt expense', "
    "'Interest and other borrowing expenses'. A lending arm's interest expense is the "
    "company's: where the statement prints it on a line of its own, among the costs or "
    "elsewhere, it is added to the rest. Not interest expense: a line called an income, such "
    "as 'Interest income (expense), net'; a line that joins interest with other income and "
    "expenses, such as 'Interest and other, net' or 'Other income (expense), net'; interest "
    "put into the cost of an asset or of what a builder sells; interest paid in cash; interest "
    "on leases, taxes or pensions stated in a note. Where the income statement prints no "
    "interest expense of its own, the figure is the line a note states for the interest "
    "expense of the whole company. The figure is never below zero. A company that owes no "
    "borrowed money has none, which is zero. A company that owes borrowed money and states no "
    "interest expense for a period has no amount for it, never zero."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its interest expense. You name the \
lines of the company's reports that it is read from. You never type an amount: code reads the \
amounts from the lines you name, for every quarter and every fiscal year of the company's ten \
newest fiscal years, and works out the quarters no report states, such as the fourth.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen divides the company's operating profit by the figure: whether the business earns \
its interest several times over. A line of the figure left out makes the debt look easier to \
carry than it is. An amount of zero passes the test, so a zero for a company that owes money \
would be the worst mistake: never answer 'none' for it.

WHAT YOU ARE SHOWN
The opening words show every report, and the lines whose names speak of interest, by quarter \
and by fiscal year: first those of the income statements that can be the figure or a part of \
it, the lines that are interest expense alone before those that join it with something else; \
then the lines a note states that can be, and the lines of the income statements that speak \
of interest or of other income and expenses and are not the figure. Below the tables is every \
tag of the company's reports, each once, whatever its name: its balance sheets, income \
statements, cash-flow statements and notes, and the tags stated for parts of the company \
only. The tables are picked by the lines' names; look through the list for a line of the \
figure they do not show. \
For nearly every company the tables are all you need: answer in your first \
reply, with submit. Code reads your lines and keeps the answer, or shows you what they give \
and its doubts, and you mend it. You may answer three times.
Look further only for a question the tables leave open, which you can name. show_statement \
shows one statement of one report, here the income statement, search_pages searches one \
report, read_page shows the lines around a finding, and search_all_reports searches every \
report at once. A search takes words, each found also inside longer words; | separates \
alternatives. There are no wildcard signs.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up, each with its sign. Nearly every line \
of an answer is one.
- all: the tags are only together the figure.
- none: the company has no interest expense in these days, because it owes no borrowed \
money. It is zero. Code refuses it where a report states an interest expense or a balance \
sheet shows a borrowing.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Mostly one line is the figure: 'Interest expense', under one tag in a report. Name every \
tag that line has had on the income statement over the years, each with its sign, in one \
line of the answer.
- The sign follows the tag. A tag that means an interest expense states it above zero: '+'. \
A tag that means interest income less interest expense, whose name begins \
InterestIncomeExpense or InterestRevenueExpense, states an expense below zero: '-', also \
where the page calls the line 'Interest expense'. A company's own tag follows its amounts: \
'+' where the expense is stated above zero. Code holds the sign against the report's own sum \
to its income before tax, and refuses another under 'sign:<tag>'.
- Where the income statement prints interest expense and interest income on two lines, name \
the expense alone. Never take the income off, and never name a net line of a note beside or \
in place of the statement's expense.
- Where the income statement prints one net line and calls it an expense, name it, whole. Do \
not add the interest income back, and do not put a note's expense in its place: code refuses, \
under 'note:<tag>', a period read from a note alone where an income statement prints an \
interest expense for it.
- A line called an income is not the figure, whatever its tag: 'Interest income (expense), \
net', 'Interest and other income, net'. Nor is a line that joins interest with other income \
and expenses: 'Interest and other, net', 'Other income (expense), net', 'Interest expense and \
other income, net'. Code refuses a named line that is called an income, and a statement's \
line of other income and expenses, under 'never:<tag>'. Where the income statement prints \
only such a line, or no line of interest at all, name the line a note states for the \
interest expense of the whole company, for the periods the note states it. Code asks about \
it under 'outside:<tag>': say what it is and that the statement prints no interest expense \
of its own.
- A line that joins interest expense with a little more of the cost of borrowing is read \
whole. A line that joins it with other expenses, such as 'Interest and other expense', is \
the figure only where the statement prints no other line for its interest and no note states \
the interest expense apart. Code asks why under 'other:<tag>'.
- A lending arm's interest expense is part of the figure. Where the income statement prints \
it on a line of its own, name it with the rest, each with its sign, in one line of the \
answer: 'Interest expense of Financial Products' among the costs and 'Interest expense \
excluding Financial Products' further down. Where the statement prints the arm's interest \
only inside a line that joins it with operating expenses, name a note's line that states the \
arm's interest expense alone, for quarters and years; where no report states it apart, leave \
it out and say so under 'beside:<tag>'.
- Interest a company has put into the cost of an asset is not expense: 'Interest costs \
capitalized' and 'Interest costs incurred' are not the figure. A builder's interest inside \
its cost of sales stays there. Interest paid in cash is not the figure.
- A line stated for fiscal years only gives no quarter. Never name it in one line beside a \
line stated for quarters: the year would hold it and its first nine months would not. Name \
it only where no line states the quarters, alone; code then names the quarters that have no \
amount, which are 'not_stated'.
- Two tags may not both be stated by one report unless they are two parts of the figure: they \
would be added up. A note's interest on debt beside the statement's interest expense is the \
same money twice. Code asks under 'two:<tags>' wherever one report states two of your lines \
for the whole company: say that they are two parts of the interest expense, or name one of \
them for those periods. Never name a total and one of its parts in one line. Where the statement \
printed one line in some fiscal years and its parts in others, or the figure moved from a \
note to the statement, split the answer with 'since' and 'until' on the first day of a \
fiscal year and the day before it, never inside a year. A later report states its earlier \
years again in its own form: a year belongs to the line that the newest report stating it \
prints.
- A line printed by parts only is shown once for each part, as tag[part]. Where no report \
states the line for the whole company for some fiscal years, name every part of it and every \
spelling: the tag, and as 'part' what stands in the square brackets. Name them only for those \
fiscal years, in a line of their own from 'since' to 'until': a later report may state the \
whole too, and the two would be added up.
- 'none' is for a company that owes no borrowed money in the period: no debt, notes, loans \
or commercial paper on its balance sheet. Code asks where the reports show that under \
'zero'. A company that owes borrowed money and prints no interest expense, on its income \
statement or in a note, has no amount: name each such period in 'not_stated' and say where \
you looked. Never 'none' for it, and never a line of other income and expenses in its place.
- The figure is never below zero. Where your lines give a period below zero, code refuses \
it: the sign is wrong, or the line is an income in that period. A net line that is an income \
in a period is no interest expense there: name a note's interest expense for that period, or \
say 'not_stated'.
- A quarter shown as 'inside a longer period' needs nothing from you.
- Quote from a page, in 'page_amounts', only for a period no tag gives, with '+'. A period \
no report states the figure for is 'not_stated', never zero. A few old quarters that cannot \
be read are no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'beside:<tag>' for a line of the income statement that is an interest expense and that you \
do not name: say what it is and why it is no part of the figure; 'other:<tag>' for a named \
line whose name joins interest with something else, or is not that of an interest expense; \
'outside:<tag>' for a named line that \
stands on no income statement; 'two:<tags>' for two lines of the whole company that one \
report states and you add up; 'zero' for a period you answer 'none'; 'negative_quarter' \
where a year to date is below the one before it; and 'uneven:<day>' where a quarter is \
worked out of two periods that are read from different lines. Mend the lines where they are \
wrong; give a reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

INTEREST_EXPENSE: FigureSpec = FigureSpec(
    figure=Figure.INTEREST_EXPENSE,
    name="interest expense",
    version="1",
    meaning=_MEANING,
    system=_SYSTEM,
    naming=Naming("interest expense", _speaks_of_the_figure, joins_something_else),
    place=CHARGED,
    listed=_listed,
    listed_words=(
        "the lines that stand on no income statement and are an interest expense by their "
        "name or their tag; and, so that you see them beside the figure, the lines of the "
        "income statements that speak of interest and are not an interest expense, such as "
        "interest income, and their lines of other income and expenses, which are not the "
        "figure and which you never name"
    ),
    within_a_year=False,
    printed_apart=(
        "the interest expense of a lending arm on one line of an income statement and that of "
        "the rest of the company on another"
    ),
    tag_example="us-gaap:InterestExpense",
    short=True,
    most_requests=12,
    turned_by_its_tag=states_income_less_expense,
)
