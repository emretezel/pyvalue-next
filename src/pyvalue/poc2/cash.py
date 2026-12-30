"""Cash, the second trial's figure of the asset side (ADR 0143).

Cash is all the money a company could spend: cash and cash equivalents,
short-term investments and long-term marketable securities, by the author's
decision of 2026-12-28. The gates subtract it from the debt.

At most companies it is one to three lines of the balance sheet, stated on
every day. So its conversation is the shortest there is: those lines are
shown once, with their amounts, and an answer is given at once and mended if
code does not keep it.

Which lines speak of cash is told by their printed names and the names of
their tags, not by a list of tags (ADR 0138), as ``borrowing`` does for a
debt. Every text handed in is in small letters.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.statements.figures import Figure

# What a line of money or of securities that can be sold is called: in its
# printed name, or in its tag's name, which is written without spaces.
_CASH: tuple[str, ...] = (
    "cash",
    "marketable securit",
    "marketablesecurit",
    "short-term invest",
    "short term invest",
    "shortterminvest",
    # General lines of long-term investments may be all securities (Monster
    # Beverage) or hold stakes too (PayPal): the agent finds out which.
    "long-term invest",
    "long term invest",
    "longterminvest",
    "time deposit",
    "timedeposit",
    "certificates of deposit",
    "certificatesofdeposit",
    # Money a bank keeps with the central bank and with other banks, which it
    # prints apart from its cash (Northern Trust). What its own customers
    # deposit is a debt, and is called deposits alone.
    "central bank deposits",
    "centralbankdeposits",
    "deposits with banks",
    "deposits in banks",
    "depositsinbanks",
    "depositswithbanks",
    "available-for-sale",
    "available for sale",
    "availableforsale",
    "held-to-maturity",
    "held to maturity",
    "heldtomaturity",
    "trading securities",
    "tradingsecurities",
)

# What makes such a name no asset the company could spend, or no balance at
# all: its own shares, a debt, a payment.
_NEVER_CASH: tuple[str, ...] = (
    "treasury stock",
    "treasurystock",
    "overdraft",
    "borrowing",
    "payable",
    "liabilit",
    "dividend",
    "consideration",
    "surrender",
    "cash flow",
    "cashflow",
    "loans",
    "receivable",
    "equity method",
    "equitymethod",
    "affiliate",
    "nonmarketable",
    "deferred",
    "bonus",
)

# What says that the money is not the company's to spend: it is set aside, or
# held for others. Such a line is shown and not asked about: a balance
# sheet's cash line may fold restricted cash in (Insulet, ADR 0056).
_NOT_FREE: tuple[str, ...] = (
    "restricted",
    "segregated",
    "pledged",
    "collateral",
    "customer",
    "client",
    "fundsheld",
    "funds held",
    "resell",
)

# What a note's line about securities is called when it is not what they are
# carried at: a cost, a gain, a table of when they fall due.
_NOT_THE_AMOUNT: tuple[str, ...] = (
    "fair value",
    "fairvalue",
    "amortized",
    "cost basis",
    "costbasis",
    "unrealized",
    "unrecognized",
    "gross",
    "loss",
    "allowance",
    "accrued",
    "maturing",
    "maturities",
    "maturity date",
    "maturitydate",
    "within one year",
    "withinoneyear",
    "after one",
    "afterone",
    "after five",
    "afterfive",
    "after ten",
    "afterten",
    "position",
    "tax",
    "plan",
)

# The axes a report breaks securities down by that say what kind of security
# it is or how its value was measured, and not which part of the company
# holds it. PACCAR states its securities under 50 such parts (ADR 0143).
_KINDS_OF_SECURITY: tuple[str, ...] = (
    "financialinstrumentaxis",
    "majortypesofdebtandequitysecuritiesaxis",
    "fairvaluebymeasurement",
    "fairvaluebyfairvaluehierarchy",
    "fairvaluebyassetclass",
)

# What a printed name speaks of that may be no cash of the company.
_SOMETHING_ELSE: tuple[str, ...] = (
    *_NOT_FREE,
    "long-term invest",
    "long term invest",
    "equity",
    "other",
)


def can_be_cash_by_name(text: str) -> bool:
    """Say whether a name can be that of cash, also of cash that is not free."""
    return any(word in text for word in _CASH) and not any(word in text for word in _NEVER_CASH)


def speaks_of_cash(text: str) -> bool:
    """Say whether a name is that of money or securities the company could spend."""
    return can_be_cash_by_name(text) and not any(word in text for word in _NOT_FREE)


def speaks_of_something_besides_cash(text: str) -> bool:
    """Say whether a printed name speaks of what may be no cash: restricted, others', stakes."""
    return any(word in text for word in _SOMETHING_ELSE)


def _among_the_assets(line: Line) -> bool:
    """Say whether a balance sheet prints a line, and does not count it among what is owed.

    A line no sum of a balance sheet holds is taken for an asset here: the
    names that are asked for are those of assets.
    """
    return (line.on_sheet or line.part is not None) and not line.under_current


def can_be_cash(line: Line) -> bool:
    """Say whether a line can hold cash, so that the opening shows it.

    A line of the balance sheet by its name, restricted cash too. A line of
    a note only where it is what the company carries: a note on securities
    states their cost, their gains and when they fall due under a dozen
    tags more. A part of a line only where it is a part of the company.
    """
    if line.part is not None and any(axis in line.part.lower() for axis in _KINDS_OF_SECURITY):
        return False
    if _among_the_assets(line):
        return can_be_cash_by_name(line.text)
    if line.on_sheet or line.under_current:
        return False
    return speaks_of_cash(line.text) and not any(word in line.text for word in _NOT_THE_AMOUNT)


def cash_on_the_sheet(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the balance sheets that can hold cash by their name."""
    return tuple(line for line in lines if _among_the_assets(line) and can_be_cash(line))


# What a company owns. Its sum is total assets.
ASSETS: Place = Place(
    words="assets",
    opening_head=(
        "THE LINES OF THE BALANCE SHEETS WHOSE NAME SPEAKS OF CASH, SECURITIES OR INVESTMENTS."
    ),
    shown="the lines of the balance sheets whose name speaks of cash or securities",
    lines=cash_on_the_sheet,
    holds=_among_the_assets,
    is_total=lambda line: line.is_assets_total,
    side=Side.OWNED,
)

_MEANING: str = (
    "All the money the company could spend on the day: cash and cash equivalents, a bank's "
    "deposits with other banks and the central bank, short-term "
    "investments (time deposits and securities), and long-term marketable securities (debt "
    "securities and funds it could sell, whenever they fall due). A lending arm's cash and "
    "securities count, and those of a business held for sale. Not cash: restricted cash printed "
    "as a line of its own, money and securities held for customers or clients, stakes in other "
    "companies and equity-method holdings, loans and receivables, and securities set aside for "
    "a purpose, such as insurance claims, a trust or a pledge. Two lines are read whole: the "
    "balance sheet's own cash line where it folds restricted cash in, and a line the balance "
    "sheet prints as marketable securities."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its cash. You name the lines of \
the company's reports that it is read from. You never type an amount: code reads the amounts \
from the lines you name, on every balance-sheet day of the company's ten newest fiscal years, \
quarter ends included.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen takes cash away from debt. A line left out makes a company look more indebted than \
it is, and a line that is not its own money less.

WHAT YOU ARE SHOWN
The opening words show every report; the lines of the balance sheets that speak of cash, \
securities or investments, with their amount on every wanted day; and the lines that only a \
note states, with theirs. Below the tables is every tag of the company's reports, each once, \
whatever its name: its balance sheets, income statements, cash-flow statements and notes, and \
the tags stated for parts of the company only. The tables are picked by the lines' names; look \
through the list for a line of cash or securities they do not show. For \
most companies the tables are all you need: answer in your first reply, with submit. Code reads \
your lines and keeps the answer, or shows you what they give on every day \
and its doubts, and you mend it. You may answer three times.
Look further only for a question the tables leave open, which you can name: what a line holds, \
or a day with no amount. One or two calls of search_pages in one report mostly settle it, and \
what holds in one year holds in the others unless the amounts jump. read_page shows the lines \
around a finding, and search_all_reports searches every report at once. A search takes words, \
each found also inside \
longer words; | separates alternatives. There are no wildcard signs.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up. Nearly every answer is one such line \
with every tag of cash, of short-term investments and of long-term marketable securities, \
and no 'since' and no 'until'.
- all: the tags are only together the figure.
- none: the company has no cash in these days, which is zero.
No two lines may hold for the same day.

RULES
- A company changes the tag of a line over the years. Name every tag the line has had in the \
one line read as 'sum': a report states the tag of its day and no other. Use 'since' and \
'until' only where one report states two tags of the same money.
- Name the lines of the balance sheet. Name a line of a note only for money that no line you \
name holds: marketable securities inside other assets, or the securities inside a line of \
long-term investments.
- Never name a total beside its parts: 'cash and short-term investments' beside cash, or a \
note's total of securities beside the balance sheet's lines. The total of cash, cash \
equivalents and restricted cash is the cash-flow statement's: it stands in for cash only on \
days no report states the cash line. Then split the answer with 'since' and 'until', so that \
one line reads cash and another, for a stretch of days, reads that total in its place.
- A general line of long-term investments may hold stakes in other companies. Where a note \
states its marketable securities apart, name the note's line and not the general one. Name the \
general line whole only where the reports say that it is securities, or nearly all securities. \
Where it is mostly stakes and nothing states the securities apart, leave it out.
- The cash of a business held for sale counts without its restricted cash. A tag of cash \
held for sale may hold both: where it is far more than the company's own cash, look at what \
the page says it is made of.
- A note's line of securities that also holds an insurance arm's, or pledged ones, is read \
whole where no tag states the free part apart. Do not search for the split.
- A line printed by parts of the company only, such as a maker's cash and its lending arm's, \
is shown once for each part, as tag[part]. Name every part and every spelling of it: the tag, \
and as 'part' what stands in the square brackets.
- A day only a report in pages covers is mostly stated again by the next year's report. Quote \
from a page, in 'page_amounts', only for a day no tag gives, or gives in part. Then quote every \
number of that day, and let no line hold for it ('since' the next day): a tag goes before a \
quote. A day no report states is 'not_stated', never 'none'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'unnamed:<tag>' for a line of the balance sheet that is shown to you, is not restricted or \
customers' money and that you do not name; 'mixed:<tag>' for a named line whose printed name \
speaks of long-term investments, equity, restricted money or 'other'; 'outside:<tag>' for a \
named line that stands in a note only, saying which line of the balance sheet holds it.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

CASH: FigureSpec = FigureSpec(
    figure=Figure.CASH,
    name="cash",
    # Version 4 says that the opening ends with every tag of the company's reports (ADR 0151).
    version="4",
    meaning=_MEANING,
    system=_SYSTEM,
    naming=Naming("cash or securities", speaks_of_cash, speaks_of_something_besides_cash),
    place=ASSETS,
    listed=can_be_cash,
    listed_words="the lines that only a note states and whose name speaks of cash or securities",
    within_a_year=False,
    printed_apart="cash, short-term investments and long-term marketable securities",
    tag_example="us-gaap:CashAndCashEquivalentsAtCarryingValue",
    short=True,
    most_requests=12,
)
