"""The share count: the average diluted count a report states (ADR 0168).

The weighted average number of shares an income statement divides its
diluted earnings per share by. The screen asks whether a company keeps its
share count down, and of the three counts a report states this is the one
nearly every report gives for the company as a whole, and the one a later
report states again after a split (the author's choice of 2027-01-01).

It is the one figure of the trial that is no amount of money. The
conversation is held on the company's reports read in shares
(``stated_periods.in_shares``): every line it is shown is a number of
shares. And it is never added or subtracted (ADR 0052): a period has a count
where a report states it for that very period.

Which lines can be the figure is told by their names, as for every figure
(ADR 0138). Every text handed in is in small letters: a line's printed name
and its tag.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc2.lines import Line, Side, name_of
from pyvalue.poc2.spec import FigureSpec, Naming, Place
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import Figure

# What says that a count of shares is an average over a period.
_AVERAGE: tuple[str, ...] = ("average", "weighted")
# What says that it counts the shares options and convertible debt would add.
_DILUTED: str = "dilut"
# What says that it counts the shares in issue alone.
_BASIC: str = "basic"
# What speaks of an average or of dilution and is no count of the company's
# shares: what is added to the basic count to make the diluted one, and what
# is left out of it.
_NOT_THE_COUNT: tuple[str, ...] = (
    "antidilut",
    "anti-dilut",
    "incremental",
    "effect of",
    "dilutive effect",
    "dilutive securities",
    "dilutive potential",
    "adjustment",
    "excluded",
    "potentially",
    "contingently",
    # A count of options, of awards or of restricted shares, and its average
    # price or life.
    "option",
    "award",
    "restricted",
    "granted",
    "exercise",
    "vested",
    "vesting",
    "remaining",
    # What a company would have counted.
    "pro forma",
    "proforma",
)
# The two standard tags of the figure, as their names read: the diluted
# average, and the one line a statement prints where the basic and the
# diluted count are the same, in a period of loss. Of the lines no income
# statement shows, only these are listed.
_WHOLE_COUNT: frozenset[str] = frozenset(
    {
        "weightedaveragenumberofdilutedsharesoutstanding",
        "weightedaveragenumberofshareoutstandingbasicanddiluted",
    }
)


def is_a_standard_count(tag: str) -> bool:
    """Say whether a tag is one of the two standard tags of the figure."""
    return name_of(tag).lower() in _WHOLE_COUNT


def speaks_of_an_average(text: str) -> bool:
    """Say whether a name is that of an average number of the company's shares.

    A line under one of the two standard tags is one whatever it is called:
    a statement may print it as "Shares used in computing diluted earnings
    per share", or as "Common and dilutive shares".
    """
    if any(tag in text for tag in _WHOLE_COUNT):
        return True
    if any(word in text for word in _NOT_THE_COUNT):
        return False
    return _DILUTED in text or any(word in text for word in _AVERAGE)


def is_diluted(text: str) -> bool:
    """Say whether a name is that of a diluted average, or of one line for basic and diluted."""
    return speaks_of_an_average(text) and _DILUTED in text


def is_basic(text: str) -> bool:
    """Say whether a name is that of a basic average alone."""
    return speaks_of_an_average(text) and _BASIC in text and _DILUTED not in text


def can_be_the_count(line: Line) -> bool:
    """Say whether a line can be the share count, or the basic average beside it.

    A line of an income statement is told by its name, the basic average
    among them: a statement that prints one average, under whatever name,
    prints the figure. A line that stands elsewhere has to be the diluted
    average by its tag.
    """
    if not speaks_of_an_average(line.text):
        return False
    return line.on_sheet or is_a_standard_count(line.tag)


def share_count_lines(lines: Sequence[Line]) -> tuple[Line, ...]:
    """Pick the lines of the income statements that can be the figure."""
    return tuple(line for line in lines if line.on_sheet and can_be_the_count(line))


SHARE_COUNT_LINE: Place = Place(
    words="income statement",
    opening_head="THE LINES OF THE INCOME STATEMENTS THAT ARE AN AVERAGE NUMBER OF SHARES.",
    shown="the lines of the income statements that are an average number of shares",
    lines=share_count_lines,
    holds=lambda line: line.on_sheet,
    # No sum of the income statement bounds a count of shares.
    is_total=lambda line: False,
    side=Side.EARNED,
    statement=StatementKind.INCOME,
)

_MEANING: str = (
    "The company's share count of the period: the weighted average number of diluted shares, "
    "the count its income statement divides its diluted earnings per share by. It stands at the "
    "foot of the income statement, below the earnings per share, and is as printed. Where the "
    "statement prints a basic and a diluted average, it is the diluted one. Where it prints one "
    "line for both, such as 'Basic and diluted', as statements do in a period of loss, that "
    "line is the figure. Where the company has several classes of share and the statement "
    "prints one average for all of them, that line is the figure. Not the share count: the "
    "basic average where a diluted one is printed, the shares outstanding or issued on a day, "
    "the shares on the cover page, what options or convertible debt add to the basic count, "
    "the shares left out as antidilutive, and an amount per share."
)

_SYSTEM: str = f"""\
You work out one figure of one company for a stock screen: its share count. You name the lines \
of the company's reports that it is read from. You never type a number: code reads the counts \
from the lines you name, for every fiscal year of the company's ten newest and for every \
quarter a quarterly report states.

WHAT THE FIGURE IS
{_MEANING}

WHAT IT IS FOR
The screen asks whether the company keeps its share count down: how the count grew over five \
years. So the figure has to be the same kind of count in every year.

WHAT YOU ARE SHOWN
The company's reports are read here for their numbers of shares alone. Every number in the \
opening words, in every table and in every tool is a number of shares, in millions; no amount \
of money is shown. The opening words show every report, and the lines that are an average \
number of shares, by fiscal year and by quarter: first those of the income statements, then \
those only a note states. Below the tables is every tag of the company's reports that counts \
shares, each once, whatever its name. The tables are picked by the lines' names; look through \
the list for an average they do not show. \
For nearly every company the tables are all you need: answer in your first reply, with \
submit. Code reads your lines and keeps the answer, or shows you what they give and its \
doubts, and you mend it. You may answer three times.
Look further only for a question the tables leave open, which you can name. show_statement \
shows the income statement of one report, search_pages searches one report, read_page shows \
the lines around a finding, and search_all_reports searches every report at once. A search \
takes words, each found also inside longer words; | separates alternatives. There are no \
wildcard signs.

HOW THE COUNTS ARE READ
- A count is an average, so it is never added or subtracted. A fiscal year has the count a \
report states for the year, and a quarter the count a quarterly report states for the three \
months. No report states a fourth quarter's average, and a company that changed its fiscal \
calendar has quarter ends no three months of shares were counted to: a dash there is no gap, \
and you say nothing about it.
- The tables show each count as the newest report that states the period states it. After a \
split of the shares every later report counts more shares, and states the years before it \
again only two years back, so a line's counts may jump between two years. That is as it \
should be. Name the same line throughout: code puts the counts on the basis of the newest \
report by the ratio a later report states an earlier period again at, and shows you every \
ratio it used. A report that states its counts a thousand or a million times off is put \
right the same way. Never quote a number from a page to mend a split or a scale.

HOW TO ANSWER
An answer is lines, each read one of three ways and holding from 'since' to 'until':
- sum: whichever of the tags a report states, added up, each with '+'. Nearly every line of \
an answer is one.
- all: the tags are only together the figure.
- none: not for this figure. Every company has shares, and code refuses an answer of none.
A period belongs to the line that holds on its last day. No two lines may hold for one day.

RULES
- Mostly one line is the figure, under one tag in a report: the diluted average. Name every \
tag that line has had on the income statement over the years, each with '+', in one line of \
the answer. The sign is always '+'.
- A statement prints one line for the basic and the diluted average where the two are the \
same, in a period of loss, often under a tag of its own. That line is the figure for such a \
period: name its tag in the same line of the answer as the diluted average's. A report \
states one or the other for a period; where it states both with the same count, code reads \
the count once.
- Never name the basic average where a report states a diluted one for the period: code \
refuses it. Name it only for a period whose statement prints one average and calls it basic.
- Two tags may not both be stated by one report for one period: they would be added up. \
Where the statement prints an average for each class of share, name one line only if the \
classes count the same shares in two units, such as the equivalent of one class and of \
another; name them all, with '+', only where each counts shares the others do not.
- The average on a note is the income statement's line stated again: never name it beside \
that line. Name it in its place only for a period no income statement states the line for.
- A line printed by parts only is shown once for each part, as tag[part]. Name a part as \
the tag, and as 'part' what stands in the square brackets.
- Quote from a page, in 'page_amounts', only for a fiscal year or a quarter no tag gives, \
with the scale the page prints its shares in, which is often another than that of its \
amounts of money. A period no report states is 'not_stated'. A few old quarters that \
cannot be read are no reason for 'cannot_tell'.
- Code asks for a reason under a key, and you can give it with your first answer: \
'outside:<tag>' for a named line that stands on no income statement and is under a tag of \
the company's own. Many companies print the average in a note only: under its standard tag \
it is the figure there, and nothing is asked. Mend the lines where they are wrong; give a \
reason only where they are right.
- Say 'cannot_tell' where the reports do not let you decide, with what is missing.
"""

SHARE_COUNT: FigureSpec = FigureSpec(
    figure=Figure.DILUTED_SHARES_AVERAGE,
    name="share count",
    version="1",
    meaning=_MEANING,
    system=_SYSTEM,
    # A name that speaks of an average and of something else, such as what
    # options add, is no line of the figure at all (``_NOT_THE_COUNT``).
    naming=Naming("an average number of shares", speaks_of_an_average, lambda text: False),
    place=SHARE_COUNT_LINE,
    listed=can_be_the_count,
    listed_words=(
        "the lines that stand on no income statement and are the diluted average by their tag"
    ),
    printed_apart="the averages a statement prints for each class of share",
    tag_example="us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
    short=True,
    most_requests=12,
)
