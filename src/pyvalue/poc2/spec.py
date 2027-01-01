"""The form of a figure's description in the second trial (ADR 0141, 0143).

A figure is told apart from another by a description alone: what the model
is told it means, how its lines are named, where on a balance sheet they
stand, and how long an exchange it needs. The conversation, the answer's
form, the reading and the doubts are handed the description, so none of them
knows whether it is about a debt or about cash. The figures themselves are
in ``figures`` and ``cash``.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from pyvalue.poc2.lines import Line, Side
from pyvalue.sources.sec import StatementKind
from pyvalue.statements.figures import NEVER_NEGATIVE, SHARE_COUNTS, Figure


@dataclass(frozen=True, slots=True)
class Naming:
    """How the lines of a figure are told by their names, for the doubts (ADR 0143).

    Attributes:
        subject: What such a name speaks of, in the words of a doubt:
            `borrowing`.
        speaks: Whether a line's name, in small letters, speaks of it.
        speaks_of_more: Whether a printed name, in small letters, speaks of
            something else too, so that the line is read whole only on
            purpose.
    """

    subject: str
    speaks: Callable[[str], bool]
    speaks_of_more: Callable[[str], bool]


@dataclass(frozen=True, slots=True)
class Place:
    """Where the lines of a figure stand: on a balance sheet, or on a statement of a period.

    Attributes:
        words: What the place is called, in the words of a doubt:
            `liabilities`.
        opening_head: What the opening words say above the lines shown on
            every wanted day.
        shown: Which lines those are, as the tool that shows lines over time
            calls them when it is asked for nothing: `the lines of the
            balance sheets whose name speaks of borrowing`.
        lines: Picks the lines shown on every wanted day from the list of
            every line, the place's sum the last.
        holds: Whether a line stands there.
        is_total: Whether a line is the sum of the place, which the figure
            cannot be more than.
        side: The side of the balance sheet the place is on, or none of them
            (``Side.EARNED``): the figure is then of a period. The lines a
            balance sheet prints by parts only are listed for the figure's
            own side.
        statement: The statement the place is on. For a figure of a period
            it is the income statement or the cash-flow statement (ADR
            0157): the figure's lines are gathered for it, and a line that
            stands on no such statement is asked about.
    """

    words: str
    opening_head: str
    shown: str
    lines: Callable[[Sequence[Line]], tuple[Line, ...]]
    holds: Callable[[Line], bool]
    is_total: Callable[[Line], bool]
    side: Side = Side.OWED
    statement: StatementKind = StatementKind.BALANCE_SHEET


@dataclass(frozen=True, slots=True)
class FigureSpec:
    """One figure the agent names the lines of.

    Attributes:
        figure: The figure, as the statements name it: the rows of an answer
            are rows of this figure.
        name: What it is called in the words to the model and to a person:
            `total debt`.
        version: The version of its words. A saved answer is named by it: a
            change of the words makes every company be asked again.
        meaning: What the figure is, as the model is told and as a blind
            reader is.
        system: The words the conversation opens under: the meaning, what
            the figure is for, what the agent is shown, how to answer, and
            the rules.
        naming: How its lines are told by their names.
        place: Where its lines stand on a balance sheet.
        listed: Whether a line can be the figure. The opening words list
            those lines with where they stand and what they state (ADR
            0141). It picks which lines are shown so, and never which can be
            named: every tag of the company's reports stands below them,
            whatever its name (ADR 0151).
        listed_words: Which lines those are, in the words of the opening.
        printed_apart: Lines a company prints apart that are each whole by
            themselves, as an example for the answer's form.
        tag_example: A tag of the figure, as an example for the answer's
            form.
        short: Whether the exchange is the shortest there is (ADR 0143): the
            opening lists no line again that it shows on every wanted day,
            and there is no tool to try an answer, since giving one says
            what it reads and what is doubted. For a figure that mostly
            stands on the balance sheet.
        most_requests: The most requests a conversation on it takes, where
            that is fewer than a run allows; None for as many as the run
            allows. A long conversation costs far more than its share: over
            100,000 tokens a request costs five times as much.
        turned_by_its_tag: Whether a tag, as a report writes it, states the
            figure with the other sign by what the tag means: a tag of
            interest income less interest expense states an expense below
            zero (ADR 0161). A line under such a tag that the answer takes
            away is as it should be, and is not asked about for standing
            below zero. None where no tag of the figure is so.
        none_means: What an answer 'none' says of the figure, where that is
            not that the company has none of it, which is zero: for cost of
            revenue, that none can be read (ADR 0165). The form of the
            answer and the view of what an answer gives say so. None for a
            figure whose 'none' is zero.
    """

    figure: Figure
    name: str
    version: str
    meaning: str
    system: str
    naming: Naming
    place: Place
    listed: Callable[[Line], bool]
    listed_words: str
    printed_apart: str
    tag_example: str
    short: bool = False
    most_requests: int | None = None
    turned_by_its_tag: Callable[[str], bool] | None = None
    none_means: str | None = None

    @property
    def of_a_period(self) -> bool:
        """Whether the figure is of a period, and not of a day (ADR 0145)."""
        return self.place.side is Side.EARNED

    @property
    def never_below_zero(self) -> bool:
        """Whether the figure cannot be below zero: an amount owed or held (ADR 0152).

        The kind is kept in one place, the list of ADR 0052, and read by the
        figure's name: a second list here could come to disagree with it.
        Equity and a profit can be below zero, and are not on that list.
        """
        return self.figure in NEVER_NEGATIVE

    @property
    def is_a_count(self) -> bool:
        """Whether the figure is a number of shares, and not an amount of money (ADR 0168).

        A count is read from the facts a report counts in shares, and for
        the periods a report states it for alone: it is never added or
        subtracted (ADR 0052). The kind is read from the statements' own
        list of share counts, as ``never_below_zero`` is from theirs.
        """
        return self.figure in SHARE_COUNTS

    @property
    def key(self) -> str:
        """What names the figure in a file and on the command line: `total_debt`."""
        return self.figure.value
