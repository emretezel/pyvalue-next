"""What the agent is shown of a report's pages: lines found by their words, and a part of a page.

The decision is ADR 0070.

The other views (``views``) show a report's tagged data. These two show the
page a person reads, which says what the tags cannot: the words in brackets
after a label, the lines above and below, a line the tagged data gives only
by a breakdown, and whether a line is printed at all.

- ``found``: the lines of a report's pages that hold some words, a number as
  printed, or a tag's name.
- ``found_everywhere``: the same in the pages of every yearly report at once,
  a few lines from each, so that ten years are one search (ADR 0087).
- ``part``: about eighty lines of one page from a line on.

**Amounts are shown as the page prints them**: in the page's own scale, with
brackets. That differs from the other views, which show amounts as tagged, in
millions, and both say so in their first lines.

**A line names the tag of its amounts** where the page carries its tags, as
the reports filed since about 2020 do: the tag, and the part of the company
where the amount is for a part only. So a line found by its words leads to
what a row can name.

A page is two hundred thousand characters and more, which is why the agent
is given a search and a part, never the page. A page is read when it is
first asked for and kept for the case (``pyvalue.poc.pages``).

Author: Emre Tezel
"""

import re
from collections.abc import Sequence

from pyvalue.poc.filings import Report
from pyvalue.poc.pages import PageError, Pages
from pyvalue.sources.pages import CELL_SEPARATOR, PageLine

# The most lines a search gives back, and how much of one is shown there.
MOST_HITS: int = 20

# A search of every yearly report gives back at most this many lines of each,
# and this many in all: ten years in one answer, short enough to read.
MOST_HITS_A_REPORT: int = 3
MOST_HITS_EVERYWHERE: int = 40

# The forms of a yearly report, whose pages hold a fiscal year's statements.
_YEARLY_FORMS: frozenset[str] = frozenset({"10-K", "10-K/A", "10-KT", "10-KT/A"})
HIT_CHARACTERS: int = 400

# How much of a page one reading gives: lines, and characters in all.
PART_LINES: int = 80
PART_CHARACTERS: int = 9_000

# How much of one line a reading shows: a paragraph of a note can be long.
LINE_CHARACTERS: int = 1_500

# What says what a table is: the short lines just above it, its title and
# scale, and its rows before the first row of figures, which are the heads of
# its columns. A line above that is longer than a title is a paragraph.
_LINES_ABOVE: int = 2
_TITLE_CHARACTERS: int = 120
_HEAD_ROWS: int = 8
_HEAD_CHARACTERS: int = 160

# A cell that is a number as a page prints one: `25,424`, `$(6,804)`, `40%`.
_NUMBER: re.Pattern[str] = re.compile(r"[$€£¥(]*[0-9][0-9,]*(?:\.[0-9]+)?\)?%?")
# A year, which heads a column and is no amount.
_YEAR: re.Pattern[str] = re.compile(r"(?:19|20)[0-9]{2}")


def _cut(text: str, most: int) -> str:
    """Cut a long line, and say that it was cut."""
    return text if len(text) <= most else text[:most].rstrip() + " [...]"


def _tags(line: PageLine) -> str:
    """Write the tags a page gives the amounts of a line, each once."""
    names = dict.fromkeys(
        amount.tag if amount.breakdown is None else f"{amount.tag} (only for {amount.breakdown})"
        for amount in line.tagged
    )
    return f"   [{'; '.join(names)}]" if names else ""


# How many points of a page make one space of a line's indent as it is shown,
# and how many spaces are shown at the most. A page sets a section's lines in
# by as little as six points, so a step of eight would lose some. The most
# was sixteen until AMETEK's statement was read (ADR 0132): it sets the
# heading of its changes in at 62 points and their lines at 74, which sixteen
# spaces showed alike, and the agent took the "Other, net" that stands back
# out after them for a line of the section.
_POINTS_A_SPACE: int = 4
_MOST_SPACES: int = 40


def _shown(line: PageLine, most: int) -> str:
    """Write one line of a page: its number, its words, the tags of its amounts.

    A row stands as far in as the page sets it, a space for each four
    points: the lines of a section stand further in than its heading, and
    that is what says where a section ends (ADR 0119). Only a row that
    begins with words is set in: a row of column heads begins with an empty
    cell, and how far in its years stand says nothing.
    """
    begins_with_words = any(each.isalpha() for each in line.text.partition(CELL_SEPARATOR)[0])
    spaces = min(round(line.indent / _POINTS_A_SPACE), _MOST_SPACES) if begins_with_words else 0
    return f"{line.number}: {' ' * spaces}{_cut(line.text, most)}{_tags(line)}"


def _is_figures(line: PageLine) -> bool:
    """Say whether a line is a row of figures: a label, and a number that is no year."""
    label, *cells = line.text.split(CELL_SEPARATOR)
    return (
        line.table is not None
        and any(character.isalpha() for character in label)
        and any(_NUMBER.fullmatch(cell) and not _YEAR.fullmatch(cell) for cell in cells)
    )


def _head(lines: Sequence[PageLine], table: int) -> list[PageLine]:
    """Return what says what a table is: its title and scale, and the heads of its columns.

    The short lines just above the table, and its rows before its first row
    of figures. A statement's table often starts with the company's name
    and the statement's title, then the periods, then the first label.
    """
    rows = [line for line in lines if line.table == table]
    first = rows[0].number
    above = [
        line
        for line in lines[max(first - 1 - _LINES_ABOVE, 0) : first - 1]
        if len(line.text) <= _TITLE_CHARACTERS
    ]
    head: list[PageLine] = []
    for row in rows[:_HEAD_ROWS]:
        if _is_figures(row):
            break
        head.append(row)
    return [*above, *head]


def found(pages: Pages, report: Report, words: str, page: str = "") -> str:
    """Find the lines of a report's pages that hold some words.

    Args:
        pages: The company's pages.
        report: The report.
        words: What to look for, whatever its capitals: words of a label, a
            number as printed, a tag's name. Every word has to be in the
            line, or in the tags of its amounts.
        page: The page to look in; empty for the report itself and, where
            the filing has one, the annual report filed as exhibit 13.

    Returns:
        Up to ``MOST_HITS`` lines, rows of figures before running text, each
        with its page, its number and the tags of its amounts. Before the
        first row of a table stands what the table is: its title, its scale
        and the heads of its columns.

    Raises:
        PageError: If the page asked for is not there or cannot be
            read, or no page is saved for the report.
    """
    saved = report.printed.report
    wanted = [word.lower() for word in words.split()]
    if not wanted:
        return "Give the words to look for, such as: interest expense."
    names = [page] if page else [each.name for each in pages.of_the_report(report)]
    if not names:
        raise PageError(pages.listing(report))
    by_page, matching = _matching(pages, report, names, wanted)
    hits = len(matching)
    where = f"the page {page}" if page else "the pages"
    head_line = (
        f"Lines with '{words}' in {where} of {saved.form} {saved.filing}, filed "
        f"{saved.filed_on.isoformat()}: {hits}"
    )
    if not hits:
        return f"{head_line}. Looked in: {', '.join(names)}. {pages.listing(report)}"
    return "\n".join(
        [
            head_line
            + (f"; {MOST_HITS} shown, rows of figures first." if hits > MOST_HITS else "."),
            _AS_PRINTED,
            *_shown_hits(by_page, _figures_first(matching, MOST_HITS)),
        ]
    )


# What every search says of the amounts it shows.
_AS_PRINTED: str = (
    "Amounts are as the page prints them: in its own scale, brackets for a negative. "
    "[...] after a line names the tags the page gives its amounts."
)


def _matching(
    pages: Pages, report: Report, names: Sequence[str], wanted: Sequence[str]
) -> tuple[dict[str, tuple[PageLine, ...]], list[tuple[str, PageLine]]]:
    """Read some pages of a report, and find their lines that hold every word wanted."""
    by_page = {name: pages.lines(report, name) for name in names}
    matching = [
        (name, line)
        for name, lines in by_page.items()
        for line in lines
        if all(word in f"{line.text} {_tags(line)}".lower() for word in wanted)
    ]
    return by_page, matching


def _figures_first(
    matching: Sequence[tuple[str, PageLine]], most: int
) -> list[tuple[str, PageLine]]:
    """Keep the first lines found, rows of figures before running text.

    Whoever looks for a figure wants the row of the statement before the
    paragraphs that talk about it. A sort keeps the order of the pages and of
    their lines within each kind.
    """
    return sorted(matching, key=lambda each: not _is_figures(each[1]))[:most]


def _shown_hits(
    by_page: dict[str, tuple[PageLine, ...]], chosen: Sequence[tuple[str, PageLine]]
) -> list[str]:
    """Write the lines chosen, page by page, each table explained before its first line."""
    out: list[str] = []
    for name, lines in by_page.items():
        showing = sorted(
            (line for page_name, line in chosen if page_name == name),
            key=lambda line: line.number,
        )
        if showing:
            out.append(f"-- {name}, {len(lines)} lines")
        # A table is explained once, before its first line shown, where one
        # of those lines is a row of figures.
        with_figures = {line.table for line in showing if _is_figures(line)}
        told: set[int] = set()
        for line in showing:
            if line.table is not None and line.table in with_figures and line.table not in told:
                told.add(line.table)
                head = [each for each in _head(lines, line.table) if each.number < line.number]
                out.extend(f"   (its table) {_shown(each, _HEAD_CHARACTERS)}" for each in head)
            out.append(_shown(line, HIT_CHARACTERS))
    return out


def found_everywhere(pages: Pages, reports: Sequence[Report], words: str) -> str:
    """Find the lines that hold some words in the pages of every yearly report, newest first.

    A figure's ten years are in ten yearly reports. One search of each made a
    case spend its requests one report at a time (ADR 0087); this is one
    search of them all.

    Args:
        pages: The company's pages.
        reports: The company's reports, the oldest first; the yearly ones
            are searched.
        words: What to look for, as ``found`` takes it.

    Returns:
        For each yearly report with lines found, at most
        ``MOST_HITS_A_REPORT`` of them, rows of figures first, and at most
        ``MOST_HITS_EVERYWHERE`` in all; then the reports without a line,
        and those with no page saved.
    """
    wanted = [word.lower() for word in words.split()]
    if not wanted:
        return "Give the words to look for, such as: interest expense."
    yearly = [each for each in reversed(reports) if each.printed.report.form in _YEARLY_FORMS]
    out: list[str] = []
    shown = 0
    without: list[str] = []
    unread: list[str] = []
    beyond: list[str] = []
    for report in yearly:
        saved = report.printed.report
        try:
            names = [each.name for each in pages.of_the_report(report)]
            by_page, matching = _matching(pages, report, names, wanted) if names else ({}, [])
        except PageError:
            names = []
        if not names:
            unread.append(saved.filing)
            continue
        if not matching:
            without.append(saved.filing)
            continue
        room = min(MOST_HITS_A_REPORT, MOST_HITS_EVERYWHERE - shown)
        if room <= 0:
            beyond.append(f"{saved.filing} ({len(matching)})")
            continue
        chosen = _figures_first(matching, room)
        shown += len(chosen)
        out.append(
            f"== {saved.form} {saved.filing}, filed {saved.filed_on.isoformat()}: "
            f"{len(matching)} lines, {len(chosen)} shown"
        )
        out.extend(_shown_hits(by_page, chosen))
    head = (
        f"Lines with '{words}' in the pages of the {len(yearly)} yearly reports, newest first, "
        f"at most {MOST_HITS_A_REPORT} of each. Give a filing to search one report for more."
    )
    tail: list[str] = []
    if beyond:
        tail.append("More reports with lines, not shown: " + ", ".join(beyond) + ".")
    if without:
        tail.append("No line in: " + ", ".join(without) + ".")
    if unread:
        tail.append("No page saved for: " + ", ".join(unread) + ".")
    return "\n".join([head, _AS_PRINTED, *out, *tail])


def part(pages: Pages, report: Report, page: str, line: int) -> str:
    """Show a part of one page of a report, from a line on.

    Args:
        pages: The company's pages.
        report: The report.
        page: The page's name.
        line: The number of the first line to show.

    Returns:
        Up to ``PART_LINES`` lines, and no more than ``PART_CHARACTERS``
        characters, each with its number and the tags of its amounts.

    Raises:
        PageError: If the page is not there or cannot be read, or
            has no such line.
    """
    saved = report.printed.report
    lines = pages.lines(report, page)
    if not 1 <= line <= len(lines):
        raise PageError(f"The page {page} has the lines 1 to {len(lines)}.")
    shown: list[str] = []
    size = 0
    for each in lines[line - 1 : line - 1 + PART_LINES]:
        text = _shown(each, LINE_CHARACTERS)
        if shown and size + len(text) > PART_CHARACTERS:
            break
        shown.append(text)
        size += len(text)
    last = line + len(shown) - 1
    return "\n".join(
        [
            f"{page} of {saved.form} {saved.filing}, lines {line} to {last} of {len(lines)}. "
            "Amounts are as the page prints them: in its own scale, brackets for a negative.",
            *shown,
        ]
    )
