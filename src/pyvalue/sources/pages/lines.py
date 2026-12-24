"""What a reader of a page gives: its lines, each with what the page says of its amounts (ADR 0070).

A page a company filed is read into lines of text, the same way whether it
is a web page or a PDF, so that whoever searches a page or quotes a line of
it need not know which it was. A line has a number, and the number is how a
line is named: an answer that rests on a page says "page, line".

Author: Emre Tezel
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TaggedAmount:
    """An amount a web page tags at the place where it prints it.

    Reports filed since about 2020 carry their tags inside the page. The
    number a reader sees and the fact of the data file are then one thing,
    and the page says which.

    Attributes:
        tag: The tag, written as ``pyvalue.sources.xbrl`` writes one:
            `us-gaap:Revenues`.
        breakdown: The part of the company the amount is stated for, written
            as the reader of a data file writes it (``xbrl.breakdown_text``); None
            for the company as a whole.
        printed: The number as the page prints it inside the tag: `25,424`.
            Brackets and a currency sign stand outside the tag.
    """

    tag: str
    breakdown: str | None
    printed: str


@dataclass(frozen=True, slots=True)
class PageLine:
    """One line of a page, as a reader sees it.

    Attributes:
        number: Its place in the page, from 1.
        text: Its words. A row of a table is one line, its cells joined by
            ` | `; anything else is a paragraph, a heading or a line of text.
        table: Which table of the page the line is a row of, counted from 1
            in the order of the page; None for a line outside every table,
            and for every line of a PDF, whose text has no tables.
        tagged: The amounts of the line that the page tags, in the order it
            prints them. Empty for a page without tags.
        indent: How far in the first words of a table's row stand, in
            points, as the page's styles say it: a statement prints the
            lines of a section further in than the section's heading, and
            that is the only thing that says where the section ends. 0 for
            a line outside every table, for a line of a PDF, and where the
            page says nothing.
    """

    number: int
    text: str
    table: int | None = None
    tagged: tuple[TaggedAmount, ...] = ()
    indent: int = 0
