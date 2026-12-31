"""Depreciation and amortisation: of property and of intangible assets (ADR 0159).

What a company's cash-flow statement adds back to its net income for the
wear of what it owns: the depreciation of its property, with depletion, and
the amortisation of its intangible assets. The screen adds it to the
operating profit, to hold the company's debt against what the business
earns before that charge (gate 8).

A statement adds back other things it calls amortisation: of contract
costs it paid earlier, of the costs of its debt, of discounts and premiums
on its investments, of the assets it leases, of content. None of them is
the figure where it is a line of its own (the author's choice of
2026-12-31): ADP's is 586 million, and not 1,786 with its contract costs.
The figure is as printed all the same: a line that holds more, as HP's
"Depreciation, amortization and impairment", is read whole.

A statement may print the figure on two or three lines, and the first of
them may already say "and amortization": CME Group prints "Amortization of
purchased intangibles" beside "Depreciation and amortization", and the
first trial read a third of its figure (ADR 0062, ADR 0109). Code asks
about such a second line (``depreciation_doubts``).

It cannot be below zero (ADR 0052, ADR 0152): the first figure of a period
of that kind. It stands on the cash-flow statement, which states the year
to date and no quarter, so every quarter after the first is worked out
(``flows``).

Which lines can be the figure is told by their names, not by a list of tags
(ADR 0138). Every text handed in is in small letters.

Author: Emre Tezel
"""

import re
from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side, name_of
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What the wear of something a company owns is called, on a page and in a
# tag's name.
_WEARS_OUT: tuple[str, ...] = ("depreciat", "depletion")
# What the spreading of a cost over the years is called. A company spreads
# more costs than those of its intangible assets, so the word alone does
# not tell the figure.
_SPREADS: tuple[str, ...] = ("amortiz", "amortis")
# A fall in the price of something a company holds is called depreciation
# too, and is no charge for the wear of anything: Blackstone's "Unrealized
# (Appreciation) Depreciation on Investments".
_A_FALL_IN_PRICE: tuple[str, ...] = ("unrealized", "unrealised", "appreciation")
# A charge of another kind, which a statement may print with some
# depreciation inside it. Ford's "EV asset impairment/program cancellation
# asset write-downs (including depreciation of $8,140)" is such a line, and
# HP's "Depreciation, amortization and impairment" is not: a line is what its
# name says first.
_ANOTHER_CHARGE: tuple[str, ...] = (
    "impairment",
    "write-down",
    "writedown",
    "write-off",
    "restructuring",
)
# What a page puts in brackets says what a line holds or leaves out, and not
# what the line is: Ford's "Brazil manufacturing exit non-cash charges
# (excluding accelerated depreciation of $145)" is no depreciation.
_IN_BRACKETS: re.Pattern[str] = re.compile(r"\([^)]*\)")
# What a name speaks of that is not the figure where it is a line of its own
# (ADR 0159, decision 7).
_SOMETHING_ELSE: tuple[str, ...] = (
    # A cost of borrowing.
    "debt",
    "financing",
    "issuance",
    "discount",
    "premium",
    "interest",
    "loan",
    "notes",
    # A holding of securities.
    "investment",
    "securit",
    # A selling cost paid earlier.
    "contract",
    "commission",
    # Rent.
    "lease",
    "right-of-use",
    "right of use",
    # What a publisher or a broadcaster sells.
    "content",
    "film",
    "program",
    # Pay.
    "compensation",
    "stock",
    "share-based",
    "pension",
    "retirement",
    # Money taken in earlier.
    "revenue",
    # No charge for the wear of an asset.
    "accretion",
    "impairment",
    "write-down",
    "writedown",
    "write-off",
    "regulatory",
    "tax",
)
# The standard tags of the whole figure or of one of its two halves, as
# their names read. Of the lines no cash-flow statement shows, only these
# are listed.
_BY_ITS_TAG: frozenset[str] = frozenset(
    {
        "depreciationdepletionandamortization",
        "depreciationandamortization",
        "depreciationamortizationandaccretionnet",
        "depreciationamortizationandother",
        "depreciation",
        "depreciationnonproduction",
        "amortizationofintangibleassets",
        "adjustmentsfordepreciationandamortisationexpense",
        "depreciationandamortisationexpense",
    }
)


def speaks_of_depreciation(text: str) -> bool:
    """Say whether a name speaks of depreciation, depletion or amortisation, of whatever."""
    return any(word in text for word in (*_WEARS_OUT, *_SPREADS))


def speaks_of_something_else(text: str) -> bool:
    """Say whether a printed name speaks of something that is not the figure by itself.

    The amortisation of contract costs, of debt costs, of discounts and
    premiums on investments, of lease assets or of content, an accretion, an
    impairment. A line named so is read only on purpose: where a statement
    prints one line for the figure and it together.
    """
    return any(word in text for word in (*_SOMETHING_ELSE, *_A_FALL_IN_PRICE))


def printed_name(line: Line) -> str:
    """Return what a line is called on a page, in small letters; its tag's name where no page says.

    What a line holds besides the figure is told by its printed name alone.
    A standard tag's name says more than the line it is used for: Revolution
    Medicines prints "Depreciation and amortization" under a tag whose name
    ends in accretion.
    """
    return (line.label or name_of(line.tag)).lower()


def _another_charge_first(name: str) -> bool:
    """Say whether a name speaks of a charge of another kind before it speaks of the figure."""
    of_the_figure = [name.find(word) for word in (*_WEARS_OUT, *_SPREADS) if word in name]
    of_another = [name.find(word) for word in _ANOTHER_CHARGE if word in name]
    return bool(of_another) and (not of_the_figure or min(of_another) < min(of_the_figure))


def named_as_the_figure(name: str, tag: str) -> bool:
    """Say whether a line can be the figure or a part of it, by its printed name and its tag.

    A line whose printed name speaks of depreciation or depletion is one,
    whatever else it holds: Amazon's holds content and lease assets, and is
    the one line its statement prints. A line that speaks of amortisation
    alone is one only where its name speaks of nothing else: "Amortization
    of purchased intangibles" is, and "Amortization of deferred contract
    costs" is not. A line named first as a charge of another kind is none:
    an impairment with some depreciation inside it. Nor is a line that
    speaks of the figure in brackets only.

    Args:
        name: What a page calls the line, in small letters.
        tag: Its tag, in small letters.
    """
    if any(word in name for word in _A_FALL_IN_PRICE) or _another_charge_first(name):
        return False
    plain = _IN_BRACKETS.sub(" ", name)
    if any(word in plain for word in _WEARS_OUT):
        return True
    return speaks_of_depreciation(f"{plain} {tag}") and not speaks_of_something_else(name)


def can_be_depreciation(line: Line) -> bool:
    """Say whether a line can be the figure or a part of it, by its name."""
    return named_as_the_figure(printed_name(line), line.tag.lower())


def left_out_by_its_name(line: Line) -> bool:
    """Say whether a line is called an amortisation or a depreciation and is not the figure."""
    return speaks_of_depreciation(f"{printed_name(line)} {line.tag}".lower()) and not (
        can_be_depreciation(line)
    )


def depreciation_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the cash-flow statements that can be the figure or a part of it."""
    return tuple(line for line in lines if line.on_sheet and can_be_depreciation(line))


def _listed(line: Line) -> bool:
    """Say whether the opening shows a line.

    One that can be the figure: on a cash-flow statement by its name, and
    elsewhere by a standard tag of the figure. And the lines of a cash-flow
    statement that are called an amortisation of something else, so that the
    agent sees them beside the figure and what they come to.
    """
    if line.on_sheet:
        return speaks_of_depreciation(f"{printed_name(line)} {line.tag}".lower())
    return name_of(line.tag).lower() in _BY_ITS_TAG


ADDED_BACK: Place = Place(
    words="cash-flow statement",
    opening_head=(
        "THE LINES OF THE CASH-FLOW STATEMENTS THAT CAN BE DEPRECIATION AND AMORTISATION OR A "
        "PART OF IT."
    ),
    shown="the lines of the cash-flow statements that can be depreciation and amortisation",
    lines=depreciation_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the cash-flow statement bounds the figure.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.CASH_FLOW,
)

_MEANING: str = (
    "The company's depreciation and amortisation of the period, as its cash-flow statement adds "
    "it back to net income: the depreciation of its property, plant and equipment, with "
    "depletion, and the amortisation of its intangible assets, such as acquired intangibles and "
    "capitalised software. It is of the whole company and as printed. Where the statement "
    "prints one line for it, that line is the figure, whole, also where its name says it holds "
    "something more, such as an impairment, an accretion, or the amortisation of content or of "
    "lease assets. Where the statement prints it on two or more lines, such as 'Depreciation' "
    "and 'Amortization of intangible assets', or 'Depreciation and amortization' and beside it "
    "'Amortization of purchased intangibles', the figure is those lines added up. Not "
    "depreciation and amortisation, where the statement prints it as a line of its own: the "
    "amortisation of deferred contract costs or sales commissions, of debt issuance costs and "
    "debt discounts, of discounts and premiums on investments, of operating lease right-of-use "
    "assets, of content, film or programme costs, of deferred revenue; an accretion; an "
    "impairment or write-down; stock-based compensation. The figure is never below zero."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its depreciation and amortisation. \
You name the lines of the company's reports that it is read from. You never type an amount: \
code reads the amounts from the lines you name, for every quarter and every fiscal year of the \
company's ten newest fiscal years. A cash-flow statement states the year to date and no \
quarter: code works every quarter out, as one year to date less the one before.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen adds the figure to the company's operating profit, and holds the company's debt \
against the two together: what the business earns before the wear of its assets is charged. A \
line of the figure left out makes the debt look heavier than it is. A line that is no such \
charge, such as the amortisation of contract costs or of debt costs, makes it look lighter.

WHAT YOU ARE SHOWN
The opening words show every report, and the lines whose names speak of depreciation or \
amortisation, by quarter and by fiscal year: first those of the cash-flow statements that can \
be the figure or a part of it, then the lines of the cash-flow statements that are called an \
amortisation of something else, which are not the figure, and those only a note states. Below \
the tables is every tag of the company's reports, each once, whatever its name: its balance \
sheets, income statements, cash-flow statements and notes, and the tags stated for parts of \
the company only. The tables are picked by the lines' names; look through the list for a line \
of the figure they do not show. \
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
- none: not for this figure. A company that owns anything depreciates it, and code refuses an \
answer of none.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Mostly one line is the figure: 'Depreciation and amortization', under one tag in a report. \
Name every tag that line has had on the cash-flow statement over the years, each with '+', in \
one line of the answer.
- Where the cash-flow statement prints the figure on two or more lines, name every one of \
them, each with '+', in one line of the answer: depreciation on one line and the amortisation \
of intangible assets on another, or 'Depreciation and amortization' and beside it \
'Amortization of purchased intangibles' or of capitalised software. The first line may \
already say 'and amortization' and still leave the second out. A yearly and a quarterly \
report may print different lines: look at the lines both state.
- A line that holds more than the figure is read whole, where it is the line the statement \
prints for the figure: 'Depreciation, amortization and impairment', 'Depreciation, depletion \
and accretion', a line with the amortisation of content or of lease assets in it. Never take \
a part of such a line off. Code asks why under 'other:<tag>': say that the statement prints \
the one line.
- Never name a line that is an amortisation of something else by itself: of deferred contract \
costs or sales commissions, of debt issuance costs or debt discounts, of discounts and \
premiums on investments, of operating lease right-of-use assets, of content, film or \
programme costs, of deferred revenue. Nor an accretion, an impairment or stock-based \
compensation printed as a line of its own. The tables show such lines so that you see them; \
they are not the figure, however large.
- The depreciation of equipment the company owns and leases out to its customers is \
depreciation: name it where the cash-flow statement prints it.
- The sign is always '+'. The figure is never below zero. Where a report states a line you \
name below zero, code asks under 'below:<line>': look at the page. A line the page takes off, \
such as an 'Other amortization' printed in brackets, is mostly no depreciation of property \
and no amortisation of an intangible asset: take it out.
- Two tags may not both be stated by one report unless they are two parts of the figure: they \
would be added up. Never name a total and one of its parts in one line. Where the statement \
printed one line in some fiscal years and its two parts in others, split the answer with \
'since' and 'until' on the first day of a fiscal year and the day before it, never inside a \
year. A later report states its earlier years again in its own form: a year belongs to the \
line that the newest report stating it prints.
- A line in a note, or on the income statement, is not the figure where a cash-flow statement \
states it for the period: the depreciation of one business, the amortisation expense of the \
note on intangible assets. Name such a line only for a period no cash-flow statement states \
the figure for, where it is of the whole company. Where the cash-flow statement adds back \
one of the two halves only, that half is the figure: do not add a note's line to it.
- A line printed by parts only is shown once for each part, as tag[part]. Where no report \
states the line for the whole company for some fiscal years, name every part of it and every \
spelling: the tag, and as 'part' what stands in the square brackets. Name them only for those \
fiscal years, in a line of their own from 'since' to 'until': a later report may state the \
whole too, and the two would be added up.
- A dash in the table by quarter is mostly no gap. Where a later report restated a year and \
not its years to date, those quarters are inside one longer period, which code fills from the \
line you name. Do not search for them, and do not quote them from a page. If a period does \
lack an amount, code names it after your first answer.
- Quote from a page, in 'page_amounts', only for a period no tag gives, with '+'. A page \
states the year to date: quote it for the period from the first day of the fiscal year. A \
period no report states the figure for is 'not_stated', never zero. A few old quarters that \
cannot be read are no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'other:<tag>' for a named line whose name speaks of something more than the figure; \
'beside:<tag>' for a line of the cash-flow statement that can be a part of the figure and \
that you do not name: say what it is and why it is no part; 'outside:<tag>' for a named line \
that stands on no cash-flow statement; 'negative_quarter' where a year to date is below the \
one before it: say whether the two reports print the same lines; and 'uneven:<day>' where a \
quarter is worked out of two years to date that are read from different lines. Mend the lines \
where they are wrong; give a reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

DEPRECIATION: FigureSpec = FigureSpec(
    figure=Figure.DEPRECIATION_AMORTIZATION,
    name="depreciation and amortisation",
    version="1",
    meaning=_MEANING,
    system=_SYSTEM,
    naming=Naming("depreciation or amortisation", speaks_of_depreciation, speaks_of_something_else),
    place=ADDED_BACK,
    listed=_listed,
    listed_words=(
        "the lines that stand on no cash-flow statement and are depreciation and amortisation "
        "by their tag; and, so that you see them beside the figure, the lines of the cash-flow "
        "statements that are called an amortisation of something else, an accretion or a fall "
        "in the price of an investment, which are not the figure and which you never name"
    ),
    within_a_year=False,
    printed_apart=(
        "depreciation on one line of a cash-flow statement and the amortisation of intangible "
        "assets on another"
    ),
    tag_example="us-gaap:DepreciationDepletionAndAmortization",
    short=True,
    most_requests=12,
)
