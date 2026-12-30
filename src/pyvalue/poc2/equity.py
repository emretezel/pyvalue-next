"""Equity, the second trial's figure of the owners' side (ADR 0144).

Equity is all that belongs to the owners of a company: its shareholders', the
minority shareholders', and what is printed between the liabilities and the
total of equity, redeemable minority interests and preferred stock, by the
author's decision of 2026-12-28. Said shortly: total assets less total
liabilities. With debt, and less cash, it is the invested capital.

Every company prints a total of it on every balance sheet, so its
conversation is as short as that on cash. What can go wrong is which of two
totals is named, both, or neither of the lines beside them; code holds the
answer against the balance sheet's own sum (``place_doubts.off_balance``).

Which lines are the owners' is told by the balance sheet's sums, and beside
the total of equity by their names, not by a list of tags (ADR 0138). Every
text handed in is in small letters.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.statements.figures import Figure

# What a share of the owners that a total may leave out is called: in its
# printed name, or in its tag's name, which is written without spaces.
_INTERESTS: tuple[str, ...] = (
    "noncontrolling",
    "non-controlling",
    "minority interest",
    "minorityinterest",
    "minority shareholders",
    "redeemable",
    "temporary equity",
    "temporaryequity",
    "mezzanine",
    "preferred stock",
    "preferredstock",
    "preferred shares",
    "preference shares",
    "preferenceshares",
    "preferred units",
)

# What makes such a name no balance of the owners: a debt, a number of
# shares, what a share would be paid back at, a movement of a year.
_NEVER_EQUITY: tuple[str, ...] = (
    "trust preferred",
    "trustpreferred",
    "liabilities and",
    "total liabilities",
    "liabilitiesand",
    # A total of equity that holds the minority shareholders' part.
    "stockholdersequityincluding",
    "debt",
    "notes",
    "payable",
    "dividend",
    "liquidation",
    "redemption",
    "fair value",
    "fairvalue",
    "accretion",
    "maximum",
    "purchase price",
    "loans",
    "receivable",
    "investment",
    "securities",
    "deferred",
    "tax",
)

# What a printed name speaks of that is not the owners'.
_SOMETHING_ELSE: tuple[str, ...] = ("liabilit", "debt", "payable")


def speaks_of_an_interest(text: str) -> bool:
    """Say whether a name is that of a share of the owners which a total may leave out."""
    return any(word in text for word in _INTERESTS) and not any(
        word in text for word in _NEVER_EQUITY
    )


def speaks_of_something_besides_equity(text: str) -> bool:
    """Say whether a printed name speaks of what is owed."""
    return any(word in text for word in _SOMETHING_ELSE)


def _is_the_owners(line: Line) -> bool:
    """Say whether a balance sheet counts a line as its owners'.

    In its equity by the sums; or between the liabilities and equity, where
    the name has to say so too: a sheet without a sum of all its liabilities
    prints its long-term debt there.
    """
    return line.in_equity or (line.beside_equity and speaks_of_an_interest(line.text))


def _is_a_total(line: Line) -> bool:
    """Say whether a line is a sum the agent can hold its answer against."""
    return line.is_assets_total or line.is_liabilities_total


def can_be_equity(line: Line) -> bool:
    """Say whether a line can be equity or a share of it, so that the opening shows it.

    A total of equity, and a line whose name speaks of an interest a total
    may leave out, also one only a note states. What a total of equity is
    made of, such as retained earnings, is not shown: no answer names it.
    """
    if line.is_equity_total:
        return line.part is None
    if line.under_current or (line.asset_or_equity and not line.in_equity):
        return False
    return speaks_of_an_interest(line.text)


def equity_on_the_sheet(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the balance sheets that can be equity, the two sums to check by last."""
    shown = [line for line in lines if can_be_equity(line) and (line.on_sheet or line.in_equity)]
    return (*shown, *(line for line in lines if _is_a_total(line)))


# What belongs to the owners. It cannot be more than the foot of the sheet.
OWNERS: Place = Place(
    words="total of liabilities and equity",
    opening_head=(
        "THE LINES OF THE BALANCE SHEETS THAT CAN BE EQUITY, then total assets and total "
        "liabilities, where they are stated, to check by."
    ),
    shown="the lines of the balance sheets that can be equity, with total assets and liabilities",
    lines=equity_on_the_sheet,
    holds=_is_the_owners,
    is_total=lambda line: line.is_both_sides_total,
    side=Side.OWNERS,
)

_MEANING: str = (
    "All that belongs to the owners of the company and of its subsidiaries on the day: total "
    "assets less total liabilities. It is the total of equity, with the noncontrolling "
    "(minority) interests, and with what the balance sheet prints between its liabilities and "
    "its equity: redeemable noncontrolling interests and redeemable or convertible preferred "
    "stock (temporary or mezzanine equity). Preferred stock inside the total of equity is counted "
    "with that total. Preferred stock printed among the liabilities is a debt and not equity. "
    "Equity below zero stays below zero."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its equity. You name the lines of \
the company's reports that it is read from. You never type an amount: code reads the amounts \
from the lines you name, on every balance-sheet day of the company's ten newest fiscal years, \
quarter ends included.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen adds equity to debt, less cash: the capital in the business. A line left out makes \
the business look better than it is, and a line counted twice worse.

WHAT YOU ARE SHOWN
The opening words show every report; the lines of the balance sheets that can be equity, with \
their amount on every wanted day, and total assets and total liabilities below them; and the \
lines that only a note states. Below the tables is every tag of the company's reports, each \
once, whatever its name: its balance sheets, income statements, cash-flow statements and notes, \
and the tags stated for parts of the company only. The tables are picked by the lines' names; \
look through the list for a line of equity they do not show. For nearly every \
company the tables are all you need: answer in your first reply, with submit. Code reads your \
lines and keeps the answer, or shows you what they give on every day and its doubts, and you \
mend it. You may answer three times.
Look further only for a question the tables leave open, which you can name. One or two calls \
of search_pages in one report mostly settle it. read_page shows the lines around a finding, and \
search_all_reports searches every report at once. A search takes words, each found also inside \
longer words; | separates alternatives. There are no wildcard signs.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up. Nearly every answer is one such line: \
the total of equity, with each tag of what is printed between the liabilities and equity.
- all: the tags are only together the figure.
- none: the company has no equity at all in these days, which is zero. Hardly ever right.
No two lines may hold for the same day.

RULES
- A company may state two totals: one of its own shareholders ('StockholdersEquity') and one \
with the noncontrolling interests ('...IncludingPortionAttributableToNoncontrollingInterest'). \
Never name both for the same day: that counts equity twice. Name the one with the \
noncontrolling interests wherever a balance sheet states it.
- A total that stands in a note only is never named for a day the balance sheet has a total \
for: a later report states the day again there, changed to new accounting rules.
- Where that total is stated on some days only, there are two ways. If the two totals are the \
same, or nearly, wherever both are stated, name the total stated on every day alone. If they \
differ, name the total with the noncontrolling interests for its days and the other total for \
the rest, in two lines split with 'since' and 'until'.
- Where the only total leaves the noncontrolling interests out, name them beside it. Where the \
total holds them, never name them beside it.
- Name beside the total what the balance sheet prints between its liabilities and its equity. \
It is in no total of equity. One such amount may be tagged twice, once on the balance sheet and \
once in a note, or change its tag over the years: name the balance sheet's tags, and a note's \
tag only for days no other tag gives.
- Never name a part of the total of equity: common stock, retained earnings, treasury stock, \
or preferred stock the total holds.
- The sign of every tag is '+', also where equity is below zero: the amount is read below zero.
- Check your lines on a few days: total assets less total liabilities, where both are stated.
- A line printed by parts only, such as preferred stock by series, is shown once for each \
part, as tag[part]. Name every part and every spelling of it: the tag, and as 'part' what \
stands in the square brackets.
- A day only a report in pages covers is mostly stated again by the next year's report. Quote \
from a page, in 'page_amounts', only for a day no tag gives, or gives in part. Then quote every \
number of that day, and let no line hold for it ('since' the next day): a tag goes before a \
quote. A day no report states is 'not_stated', never 'none'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'unnamed:<tag>' for a line of noncontrolling interests or preferred stock on the balance sheet \
that no line you name holds; 'outside:<tag>' for a named line that stands in a note only, \
saying that no other named line holds it. Mend the lines where they are wrong; give a reason \
only where they are right.
- Code refuses lines that do not give total assets less total liabilities of the day's balance \
sheet, and takes no reason for it.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

EQUITY: FigureSpec = FigureSpec(
    figure=Figure.TOTAL_EQUITY,
    name="equity",
    # Version 2 says that an amount below zero keeps the sign '+'. Version 3
    # keeps to the balance sheet's total where a note states another. Version 4
    # says that a difference from the balance is refused. Version 5 says that
    # the opening ends with every tag of the company's reports (ADR 0151).
    version="5",
    meaning=_MEANING,
    system=_SYSTEM,
    naming=Naming(
        "noncontrolling interests or preferred stock",
        speaks_of_an_interest,
        speaks_of_something_besides_equity,
    ),
    place=OWNERS,
    listed=can_be_equity,
    listed_words=(
        "the lines that only a note states and whose name speaks of noncontrolling interests or "
        "preferred stock"
    ),
    within_a_year=False,
    printed_apart="total equity and redeemable noncontrolling interests",
    tag_example="us-gaap:StockholdersEquity",
    short=True,
    most_requests=12,
)
