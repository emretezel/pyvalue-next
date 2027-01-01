"""Cost of revenue: what it cost a company to make, buy and deliver what it sold (ADR 0165).

The screen takes it off the revenue, which is the gross profit, and holds
that against the revenue: whether a company can charge well above what its
goods cost (gates 3 and 4). A cost that is too small makes a margin that is
too high, and the gate asks for a high margin: the first trial passed a
health insurer on the cost of the drugs it sells alone, a carrier on its
purchased transportation, a utility on its fuel. So the figure is asked for
as the cost, which cannot be below zero, and never as the gross profit.

It is as printed. Where a statement prints a gross profit, the cost is what
the statement takes off its revenue to reach it. Where it prints a line it
calls its cost of sales, that line is the figure, whole. Where it lists its
costs one by one, the figure is the lines that are wholly a cost of what is
sold (ADR 0078, the author's). A lending arm's interest is one where the
statement prints it on a line of its own (the author's choice of
2027-01-01). So are a franchisor's expenses of its franchise business and
the advertising it pays from its franchisees' contributions (ADR 0166, the
author's choice of the same day): the fees and the contributions are in the
revenue.

Some companies have no cost of revenue that can be read: a business that
sells nothing at a cost (ADR 0083), a utility (the author's choice of
2027-01-01), a company whose costs by their nature leave the larger part
out, a group whose large businesses print one line of all their expenses
(ADR 0115). The answer is then 'none', which is never a cost of zero: the
gates read the operating margin in the gross margin's place.

Which lines can be the figure is told by their names, not by a list of tags
(ADR 0138). Every text handed in is in small letters.

Author: Emre Tezel
"""

import re
from collections.abc import Sequence

from pyvalue.poc2.interest_expense import can_be_interest_expense, speaks_of_interest
from pyvalue.poc2.lines import Line, Side, name_of
from pyvalue.poc2.revenue import can_be_revenue
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What a page calls the cost of what is sold: "Cost of sales", "Costs of
# revenues", "Cost of products sold", "Cost of sales and services", "Cost of
# net revenues". Up to two words may stand between: a utility's "Cost of
# natural gas" and "Cost of electric fuel and purchased power" are none.
_CALLED_A_COST_OF_SALES: re.Pattern[str] = re.compile(
    r"\bcosts? of (?:[a-z]+ ){0,2}?(?:sales|revenues?|goods|products?|services?|merchandise)\b"
)
# What the standard tags of such a cost begin with, as their names read. A
# line under one can be the figure whatever its page calls it: Chevron's
# "Purchased crude oil and products", Kroger's "Merchandise costs".
_COST_TAGS: tuple[str, ...] = (
    "costofrevenue",
    "costofgoods",
    "costofservices",
    "costofsales",
    "costofproducts",
    "costofmerchandise",
)
# The standard tags of the whole cost of revenue of a period, as their names
# read. A note states many lines under such tags by segment and by product:
# of the lines no income statement shows, only the whole ones are listed.
_WHOLE_COST: frozenset[str] = frozenset(
    {
        "costofrevenue",
        "costofgoodsandservicessold",
        "costofgoodssold",
        "costofservices",
        "costofgoodsandserviceexcludingdepreciationdepletionandamortization",
    }
)
# What an insurer pays for those who bought its cover: the cost of its
# premiums (ADR 0102, ADR 0105). By the printed name, and by the tag.
_BENEFITS: tuple[str, ...] = (
    "medical cost",
    "benefit expense",
    "benefits expense",
    "health care cost",
    "loss adjustment",
    "policyholder benefit",
    "insurance benefit",
)
_BENEFIT_TAGS: tuple[str, ...] = (
    "policyholderbenefits",
    "liabilityforunpaidclaimsandclaimsadjustmentexpense",
)
# What a line named after a cost of sales is not: what was put into an
# asset, what is still to come, and what stands outside the profit.
_NOT_THE_FIGURE: tuple[str, ...] = (
    "per share",
    "pershare",
    "comprehensive",
    "reclassification",
    "discontinued",
    "capitalized",
    "deferred",
    "inventory",
    "pro forma",
    "proforma",
)
# What is never a cost of what is sold, by the printed name (ADR 0078).
_NEVER: tuple[str, ...] = (
    "selling",
    "marketing",
    "administrative",
    "administration",
    "research",
    "income tax",
)
# What a part of the company is called that is another line of the
# statement, stated under the tag of the cost of sales: Coeur Mining tags
# its exploration expense as a part of its cost of goods sold.
_ANOTHER_LINE: tuple[str, ...] = (
    "exploration",
    "depreciation",
    "amortization",
    "administrat",
    "research",
    "selling",
    "marketing",
)
# The wear of what a company owns, on a line of its own.
_WEAR: tuple[str, ...] = ("depreciation", "amortization", "amortisation", "depletion")
# What a name may say beside the wear and still be a line of wear alone.
_ONLY_WEAR: re.Pattern[str] = re.compile(
    r"\b(?:depreciation|amortization|amortisation|depletion|and|of|expenses?|intangibles?|"
    r"assets?|property|plant|equipment|acquired|purchased)\b|[^a-z]"
)
# What the whole company's staff is called on a line of costs by their
# nature, and the running of a utility's plants and network (ADR 0105).
_STAFF: tuple[str, ...] = (
    "salaries",
    "wages",
    "compensation",
    "payroll",
    "employee benefits",
    "personnel",
)
_UPKEEP: re.Pattern[str] = re.compile(r"\boperati(?:on|ons|ng)(?:,| and) maintenance\b")
# What makes a line of pay no line of the company's staff: pay in shares,
# and a tax (ADR 0105).
_NOT_STAFF: tuple[str, ...] = ("stock", "share", "equity", "taxes other than")
# What a lending arm is called, on a line or in the part a line is stated
# for: Caterpillar's Financial Products, PACCAR's Financial Services.
_LENDING_ARM: tuple[str, ...] = ("financ", "credit", "lending", "captive")
# What says that a line is of the rest of the company, and not of the arm
# it names: Caterpillar's "Interest expense excluding Financial Products".
_NOT_THE_ARM: tuple[str, ...] = ("exclud", "other than", "eliminat")
# What a franchisor's lines for its franchise business are named after:
# "Franchise and property expenses", "Franchise advertising and other
# services expense", "Franchised restaurants-occupancy expenses" (ADR 0166).
_FRANCHISE: str = "franchis"
# What is named after a franchise and is no expense of a franchise
# business: the sale of restaurants to franchisees, and a state's tax.
_NOT_A_FRANCHISE_EXPENSE: tuple[str, ...] = ("refranchis", "tax")
# What a line of an income statement is called that is a cost or an
# expense: the opening shows such lines beside the figure.
_A_COST: tuple[str, ...] = (
    "cost",
    "expense",
    "benefit",
    "claim",
    "losses",
    "labor",
    "rent",
    "fuel",
    "supplies",
    "purchased",
    "provision",
    "impairment",
    "restructuring",
    "fees",
    "maintenance",
    "research",
    "taxes other",
    *_NEVER,
    *_WEAR,
    *_STAFF,
)
# What speaks of a cost and is none the screen takes off a revenue.
_NOT_A_COST: tuple[str, ...] = (
    "income tax",
    "incometax",
    "net income",
    "net loss",
    "earnings",
    "noncontrolling",
    "non-controlling",
    "dividend",
    "equity in",
    "gain",
    *_NOT_THE_FIGURE,
)
# What stands between the two things a part of a part is told by.
_PART_OF_A_PART: str = "|"


def printed_name(line: Line) -> str:
    """Return what a line is called on a page, in small letters; its tag's name where none says."""
    return (line.label or name_of(line.tag)).lower()


def called_a_cost_of_sales(name: str) -> bool:
    """Say whether a printed name is that of a cost of sales, of revenue, of goods or of services.

    Args:
        name: What a page calls the line, in small letters.
    """
    return bool(_CALLED_A_COST_OF_SALES.search(name))


def _is_a_benefit_expense(name: str, tag: str) -> bool:
    """Say whether a line is what an insurer pays for those it covers."""
    return any(word in name for word in _BENEFITS) or name_of(tag).startswith(_BENEFIT_TAGS)


def named_as_the_figure(name: str, tag: str) -> bool:
    """Say whether a line can be the figure or a part of it, by its printed name and its tag.

    A line the page calls a cost of sales, of revenue, of goods, of products,
    of services or of merchandise is one. So is a line under a standard tag
    of such a cost, whatever its page calls it, and what an insurer pays
    for those it covers.

    Args:
        name: What a page calls the line, in small letters.
        tag: Its tag, in small letters.
    """
    if any(word in f"{name} {tag}" for word in _NOT_THE_FIGURE):
        return False
    return (
        called_a_cost_of_sales(name)
        or name_of(tag).startswith(_COST_TAGS)
        or _is_a_benefit_expense(name, tag)
    )


def can_be_cost_of_revenue(line: Line) -> bool:
    """Say whether a line can be the figure or a part of it, by its name.

    A line that stands on no income statement has to be the whole cost of
    revenue by its tag: a note states the cost of each segment and of each
    product, which is a part of the statement's line and never the figure.
    Neither is a part of a part.
    """
    if not named_as_the_figure(printed_name(line), line.tag.lower()):
        return False
    if line.part is not None and _PART_OF_A_PART in line.part:
        return False
    return line.on_sheet or name_of(line.tag).lower() in _WHOLE_COST


def is_called_a_cost_of_what_is_sold(line: Line) -> bool:
    """Say whether a page calls a line a cost of what the company sells.

    A cost of sales, of revenue, of goods or of services, or what an
    insurer pays for those it covers. The printed name decides: a company's
    tags do not define the figure (ADR 0078). Chevron prints "Purchased
    crude oil and products" under the standard tag of a cost of goods sold,
    beside its operating expenses: named alone it is the cost of a part,
    and code asks about it as about any line the page does not call a cost
    of sales. Only a line no page names is told by its tag.
    """
    if any(word in line.text for word in _NOT_THE_FIGURE):
        return False
    if not line.label:
        return named_as_the_figure(printed_name(line), line.tag.lower())
    name = line.label.lower()
    return called_a_cost_of_sales(name) or any(word in name for word in _BENEFITS)


def is_printed_as_a_cost_of_what_is_sold(line: Line) -> bool:
    """Say whether an income statement prints a line as a cost of what the company sells.

    A line the statement calls its cost of sales, of revenue, of goods or of
    services, or what an insurer pays for those it covers, for the company
    as a whole. Such a line is part of the figure for the periods it is
    stated for, unless the company is one that has none: code asks about
    one an answer leaves out. The printed name decides, and not the tag: a
    utility's operating expenses may stand under a tag of cost of goods
    sold.
    """
    whole = line.on_sheet and line.part is None
    return whole and bool(line.label) and is_called_a_cost_of_what_is_sold(line)


def is_gross_profit(line: Line) -> bool:
    """Say whether a line is the gross profit an income statement prints for the company."""
    name = printed_name(line)
    by_name = "gross profit" in name or "gross margin" in name
    return (
        line.on_sheet
        and line.part is None
        and (name_of(line.tag).lower() == "grossprofit" or by_name)
    )


def is_wear_alone(name: str) -> bool:
    """Say whether a printed name is that of depreciation or amortization, and of nothing else.

    "Depreciation and amortization", "Amortization of intangible assets".
    A lessor's "Depreciation and other expenses" says more, and is asked
    about and not refused.

    Args:
        name: What a page calls the line, in small letters.
    """
    return any(word in name for word in _WEAR) and not _ONLY_WEAR.sub("", name)


def is_another_line_by_its_part(line: Line) -> bool:
    """Say whether a line is stated for a part that names another line of the statement."""
    part = (line.part or "").lower()
    return any(word in part for word in _ANOTHER_LINE)


def is_never_the_figure(line: Line) -> bool:
    """Say whether a line is one an answer on cost of revenue never names (ADR 0078).

    Selling, marketing, general and administrative costs, research, income
    taxes, and depreciation or amortization on a line of its own. Not a
    line that can be the figure by its name or its tag: ADP prints
    depreciation inside its costs of revenues, under a tag that says so.

    A part of the company named for exploration, depreciation or
    administration is another line of the statement, whatever its tag: the
    parts of a cost of sales add up to the amount the statement prints on
    that line (ADR 0105). Coeur Mining's exploration expense stands under
    the tag of its cost of goods sold, as a part.
    """
    if is_another_line_by_its_part(line):
        return True
    if can_be_cost_of_revenue(line):
        return False
    name = printed_name(line)
    return any(word in name for word in _NEVER) or is_wear_alone(name)


def is_of_staff_or_upkeep(line: Line) -> bool:
    """Say whether a line holds the company's staff, or the running of its plants (ADR 0105).

    A statement that prints such a line lists its costs by their nature:
    "Salaries and employee benefits", "Compensation and benefits",
    "Operation and maintenance". The cost of what is sold cannot be told
    from the other lines alone. Pay in shares is no such line.
    """
    name = printed_name(line)
    if any(word in name for word in _NOT_STAFF):
        return False
    return any(word in name for word in _STAFF) or bool(_UPKEEP.search(name))


def speaks_of_an_interest(line: Line) -> bool:
    """Say whether a line is named after interest a company is charged or earns."""
    return speaks_of_interest(f"{printed_name(line)} {line.tag.lower()}")


def is_a_lending_arms(line: Line) -> bool:
    """Say whether a line is a lending arm's own, by its printed name or the part it is stated for.

    "Interest expense of Financial Products"; "Interest and other borrowing
    expenses", stated for the part Financial Services.
    """
    where = f"{printed_name(line)} {(line.part or '').lower()}"
    if any(word in where for word in _NOT_THE_ARM):
        return False
    return any(word in where for word in _LENDING_ARM)


def is_a_lending_arms_interest(line: Line) -> bool:
    """Say whether an income statement prints a line for the interest of a lending arm.

    Such a line is a cost of the arm's finance income (the author's choice
    of 2027-01-01): code asks about one an answer leaves out. It is an
    interest expense by its name (``interest_expense``): the arm's finance
    and interest income is a revenue, and no cost.
    """
    return line.on_sheet and can_be_interest_expense(line) and is_a_lending_arms(line)


def is_another_cost(line: Line) -> bool:
    """Say whether a line is a cost or an expense by its name or its tag, of whatever kind.

    The opening shows such lines of the income statements beside the
    figure, and code asks about those left out where the cost is built
    from lines one by one.
    """
    text = f"{printed_name(line)} {line.tag.lower()}"
    if any(word in text for word in _NOT_A_COST) or can_be_revenue(line):
        return False
    return any(word in text for word in _A_COST)


def is_a_franchise_expense(line: Line) -> bool:
    """Say whether an income statement prints a line for an expense of a franchise business.

    A franchisor's franchise expenses, and the advertising it pays from its
    franchisees' contributions, are a cost of revenue (ADR 0166, the
    author's choice of 2027-01-01): the fees and the contributions are in
    the revenue. The printed name decides, for the company as a whole. The
    fees and the contributions themselves are a revenue, and no such line.
    """
    if not (line.on_sheet and line.part is None and line.label):
        return False
    name = line.label.lower()
    if _FRANCHISE not in name or any(word in name for word in _NOT_A_FRANCHISE_EXPENSE):
        return False
    return is_another_cost(line)


def _speaks_of_the_figure(text: str) -> bool:
    """Say whether a line's printed name and tag, written as one text, are those of the figure."""
    name, _, tag = text.rpartition(" ")
    return named_as_the_figure(name, tag)


def cost_of_revenue_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the income statements that can be the figure by their name or tag."""
    return tuple(line for line in lines if line.on_sheet and can_be_cost_of_revenue(line))


def _listed(line: Line) -> bool:
    """Say whether the opening shows a line.

    One that can be the figure, wherever it stands. And, of the lines of
    the income statements: every other cost or expense, since a statement
    that lists its costs one by one prints the figure under names no list
    holds, and the gross profit, which says what the statement takes off
    its revenue.
    """
    if can_be_cost_of_revenue(line):
        return True
    return line.on_sheet and (is_gross_profit(line) or is_another_cost(line))


TAKEN_OFF: Place = Place(
    words="income statement",
    opening_head=(
        "THE LINES OF THE INCOME STATEMENTS THAT ARE A COST OF WHAT IS SOLD BY THEIR NAME OR "
        "THEIR TAG."
    ),
    shown="the lines of the income statements that are a cost of what is sold by their name",
    lines=cost_of_revenue_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the income statement bounds the figure from above but the
    # revenue, which is a figure of its own.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.INCOME,
)

_MEANING: str = (
    "What it cost the company in the period to make or buy what it sold and to deliver it: "
    "materials and goods, the labor that makes or serves it, and the running costs of the "
    "sites where it is made or sold. It is of the whole company and as printed. Where the "
    "income statement prints a gross profit, the figure is everything the statement takes off "
    "its revenue to reach that line, an excise tax printed above it too. Where the statement "
    "prints a line or a total it calls its cost of sales, of revenue, of goods or of services, "
    "the figure is that line, whole, with every part of it. Where the statement lists its "
    "costs one by one and prints no such line, the figure is the sum of the lines that are "
    "wholly a cost of what is sold: a restaurant's food, its restaurant labor and its "
    "restaurant expenses; a health insurer's medical costs beside the cost of the products it "
    "sells; an insurer's losses and policy benefits; the commissions and fees paid to those "
    "through whom the sale is made. A line that mixes such costs with administration, or that "
    "holds the whole company's staff, is left out. A lending arm's interest expense is a cost "
    "of its finance income where the statement prints it on a line of its own; one interest "
    "line for the whole company is not. Never the figure: selling, marketing, general and "
    "administrative costs, research, income taxes, and depreciation or amortization on a line "
    "of its own. Some companies have no cost of revenue that can be read, and the answer is "
    "'none', which is never a cost of zero: a business that sells nothing at a cost, such as "
    "a payment network, an exchange, an asset manager or an insurance broker; a utility, a "
    "pipeline or a power producer, whichever of its lines is the larger; a company that lists "
    "its costs by their nature where the lines left out, such as the salaries of all its "
    "staff, are the larger part, as a carrier, a railroad, an airline or a hospital company; "
    "and a group in which businesses that print all their expenses on one line, such as a "
    "railroad or a utility, make a tenth of the revenue or more. The figure is never below "
    "zero."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its cost of revenue. You name the \
lines of the company's reports that it is read from. You never type an amount: code reads the \
amounts from the lines you name, for every quarter and every fiscal year of the company's ten \
newest fiscal years, and works out the quarters no report states, such as the fourth.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen takes the figure off the company's revenue, which is its gross profit, and asks \
whether the company charges well above what its goods or services cost. A cost that leaves a \
part out makes the margin too high and lets a company pass that should fail: that is the \
worst mistake. Where the cost of what is sold cannot be told from the statement, say 'none': \
the screen then reads the operating margin, which is never the easier test.

WHAT YOU ARE SHOWN
The opening words show every report, and lines of the income statements by quarter and by \
fiscal year: first those that are a cost of what is sold by their name or their tag; then \
the whole cost of revenue a note states, and every other cost or expense the income \
statements print, with the gross profit where one is printed, so that you see what stands \
beside the figure. Below the tables is every tag of the company's reports, each once, \
whatever its name: its balance sheets, income statements, cash-flow statements and notes, \
and the tags stated for parts of the company only. The tables are picked by the lines' \
names; look through the list for a line of the figure they do not show. \
For nearly every company the tables are all you need: answer in your first \
reply, with submit. Code reads your lines and keeps the answer, or shows you what they give \
and its doubts, and you mend it. You may answer three times.
Look further only for a question the tables leave open, which you can name. show_statement \
shows one statement of one report, here the income statement, in the order the page prints \
it: use it once where the statement lists its costs one by one. search_pages searches one \
report, read_page shows the lines around a finding, and search_all_reports searches every \
report at once. A search takes words, each found also inside longer words; | separates \
alternatives. There are no wildcard signs.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up, each with its sign. Nearly every line \
of an answer is one.
- all: the tags are only together the figure.
- none: no cost of revenue can be read in these days, for one of the four reasons below. It \
is not a cost of zero: the screen reads the operating margin for them.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Where the income statement prints a gross profit, name the lines it takes off its revenue \
to reach it: mostly one line, 'Cost of sales'. An excise tax or another line the statement \
prints above its gross profit is named with it. Code holds your lines against the statement's \
own sum and refuses another amount under 'gross:<tags>'.
- Where the statement prints a line or a total it calls its cost of sales, of revenue, of \
goods or of services, name it, whole. Name a total and never its parts beside it. Add nothing \
to it that stands below it, also where a line below could be called a cost of the service. \
Name every tag that line has had on the income statement over the years, each with '+', in \
one line of the answer.
- Where the statement prints the cost of a part of what is sold on one line and the cost of \
the rest on another, name both: a health insurer's medical costs beside its cost of products \
sold; a cost of equipment beside a cost of services; an insurer's losses, loss adjustment \
expenses and policy benefits beside a cost of sales; the cost of leasing beside the cost of \
sales.
- Where the statement lists its costs one by one and prints no cost of sales, add up every \
line that is wholly a cost of what is sold: the food, the labor of the restaurants and the \
restaurant expenses; the running costs of the stores or restaurants where the goods are \
sold, such as occupancy, on a line of their own; an oil and gas producer's purchased \
commodities, production and operating expenses and taxes other than on income; the \
commissions and fees paid to merchants, partners or creators through whom the sale is made; \
on a statement that prints no cost of revenue, a line of customer support and of running \
the platform that serves what is sold. Hold their sum against the lines you leave out that \
hold such costs too: a line with the whole company's staff, a line that mixes operations \
with administration. Where the lines you name are the larger part, they are the figure. \
Where the lines left out are the larger part, the figure cannot be told: answer 'none'.
- Never name selling, marketing, general and administrative costs, research, income taxes, \
or depreciation and amortization printed on a line of its own: code refuses them under \
'never:<tag>'. A line the statement prints inside its total of cost of sales is part of that \
total, whatever it is called: name the total.
- A lending arm's interest expense is a cost of its finance income. Where the income \
statement prints it on a line of its own, such as 'Interest expense of Financial Products', \
or states it for the arm as a part of the company, name it with the cost of sales. One \
interest line for the whole company holds the interest on the company's own debt too: never \
name it. A line that holds all the expenses of the arm, such as 'interest, operating, and \
other expenses' of a credit business, mixes its cost with its administration: leave it out. \
Code asks about a named interest line under 'interest:<tag>'.
- A line with all the costs and expenses of one business of a group mixes that business's \
cost with its administration and is left out: those of a builder's financial services, a \
railroad's or a utility's beside the cost of sales of the others. Where the businesses left \
out so make a tenth of the company's revenue or more, answer 'none'.
- 'none' has four reasons, and code asks which holds under 'no_cost': (1) the company sells \
nothing at a cost: a payment network, an exchange, a rating agency, an asset manager, an \
insurance broker, or a company that has no revenue yet; (2) it is a utility: an electric, \
gas or water utility, a pipeline, a power producer or a company that liquefies, processes or \
stores gas lists its fuel, purchased power or gas beside a line of operation and \
maintenance, and is 'none' whichever line is the larger, also where it calls the fuel a cost \
of sales; (3) its costs are listed by their nature and the lines left out are the larger \
part: a carrier, a railroad, an airline, a cable company, a hospital company; (4) it is a \
group of the rule above. Give 'none' for every period the reason holds for, mostly all of \
them, in one line with no 'since' and no 'until'. Never 'none' because a cost is small: a \
software company, a drug maker and a marketplace print a small cost of revenue, and it is \
the figure. Code refuses 'none' for a period the income statement prints a gross profit \
for, under 'gross:none'.
- The sign is '+': a cost is stated above zero. Code holds the sign against the report's own \
sums and refuses another under 'sign:<tag>'. Never name the revenue, a profit or an income, \
with whichever sign.
- Two tags may not both be stated by one report unless they are two lines of the figure: \
they would be added up. Where the statement printed one line in some fiscal years and its \
parts, or other lines, in others, split the answer with 'since' and 'until' on the first day \
of a fiscal year and the day before it, never inside a year. A later report states its \
earlier years again in its own form: a year belongs to the line that the newest report \
stating it prints.
- A line printed by parts only is shown once for each part, as tag[part]. Where no report \
states the line for the whole company for some fiscal years, name every part of it that is a \
cost of what is sold, and every spelling: the tag, and as 'part' what stands in the square \
brackets. Name them only for those fiscal years, in a line of their own from 'since' to \
'until': a later report may state the whole too, and the two would be added up. The parts \
add up to the amount the income statement prints on that line.
- Go by the printed name and not by the tag's: a company's tags do not define the figure.
- The figure is never below zero. Where your lines give a period below zero, code refuses \
it.
- A quarter shown as 'inside a longer period' needs nothing from you.
- Quote from a page, in 'page_amounts', only for a period no tag gives, with '+'. A period \
no report states the figure for is 'not_stated'. A few old quarters that cannot be read are \
no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'other:<tag>' for a named line that is not called a cost of sales, of revenue, of goods or \
of services: say what it is and why it is wholly a cost of what is sold; 'named:<tag>' for \
a line the income statement prints as a cost of what it sells and that you do not read: say \
why it is not the figure; 'arm:<tag>' for a lending arm's line of interest that you leave \
out: say that it holds the arm's operating expenses too; 'nature:<tag>' for a line of the \
company's staff, or of operation and maintenance, that you leave out: say why the lines you \
name are the larger part of what the goods or services cost, or answer 'none'; 'small' \
where the statement prints no gross profit and your cost is under 30% of everything the \
company spends to operate: say that the statement prints it as its cost of revenue above \
costs by function, or mend it; \
'interest:<tag>' for a named line of interest: say that it is the lending arm's own; \
'rest' where you build the cost from lines the statement does not call a cost of sales \
and leave other costs it prints out: say of each why it is no cost of what is sold; \
'no_cost' for 'none': say which of the four reasons holds and what the statement shows; \
'outside:<tag>' for a named line that stands on no income statement; 'negative_quarter' \
where a year to date is below the one before it; and 'uneven:<day>' where a quarter is \
worked out of two periods that are read from different lines. Mend the lines where they are \
wrong; give a reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

COST_OF_REVENUE: FigureSpec = FigureSpec(
    figure=Figure.COST_OF_REVENUE,
    name="cost of revenue",
    version="1",
    meaning=_MEANING,
    system=_SYSTEM,
    # No printed name is doubted for what else it speaks of: what a named
    # line is, is asked by the figure's own doubts (``cost_of_revenue_doubts``).
    naming=Naming("a cost of what is sold", _speaks_of_the_figure, lambda text: False),
    place=TAKEN_OFF,
    listed=_listed,
    listed_words=(
        "the lines that stand on no income statement and are the whole cost of revenue of a "
        "period by their tag; and, so that you see them beside the figure, every other cost "
        "or expense the income statements print, which is the figure only where it is wholly "
        "a cost of what is sold, and the gross profit, which you never name"
    ),
    printed_apart=(
        "the cost of products sold on one line of an income statement and the medical costs "
        "on another"
    ),
    tag_example="us-gaap:CostOfGoodsAndServicesSold",
    short=True,
    most_requests=12,
    none_means=(
        "no cost of revenue can be read in these days, so that the screen reads the operating "
        "margin; it is never a cost of zero"
    ),
)
