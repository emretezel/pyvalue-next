"""What the agent is shown of a report's pages: lines found by their words, and a part of a page.

The decision is ADR 0070.

The other views (``views``) show a report's tagged data. These two show the
page a person reads, which says what the tags cannot: the words in brackets
after a label, the lines above and below, a line the tagged data gives only
by a breakdown, and whether a line is printed at all.

- ``found``: the lines of a report's pages that hold some words, a number as
  printed, or a tag's name.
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
first asked for and kept for the case (``Pages``): reading one takes a
fraction of a second, a PDF up to a few.

Author: Emre Tezel
"""

import re
from collections.abc import Sequence

from pyvalue.poc.agent.loop import ToolError
from pyvalue.poc.filings import Report
from pyvalue.sources import PageNotReadableError
from pyvalue.sources.pages import CELL_SEPARATOR, PageLine
from pyvalue.sources.sec import SavedDocument, document_lines, report_documents, saved_documents

# The most lines a search gives back, and how much of one is shown there.
MOST_HITS: int = 20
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


class Pages:
    """A company's saved pages, each read when first asked for and kept.

    Nothing is read when it is made. A report made in memory, or saved
    without its pages, has none.
    """

    def __init__(self) -> None:
        """Start with nothing read."""
        self._documents: dict[str, tuple[SavedDocument, ...]] = {}
        self._lines: dict[tuple[str, str], tuple[PageLine, ...]] = {}

    def documents(self, report: Report) -> tuple[SavedDocument, ...]:
        """Return the pages saved for a report, the report itself first.

        Raises:
            SourceError: If the saved filing cannot be read.
        """
        filing = report.printed.report.filing
        if filing not in self._documents:
            self._documents[filing] = () if report.path is None else saved_documents(report.path)
        return self._documents[filing]

    def of_the_report(self, report: Report) -> tuple[SavedDocument, ...]:
        """Return the pages that are the report itself (``sources.sec.report_documents``)."""
        return report_documents(self.documents(report), report.printed.report.form)

    def lines(self, report: Report, page: str) -> tuple[PageLine, ...]:
        """Return one page of a report as lines.

        Raises:
            ToolError: If the report has no page of that name, or
                the page is a PDF whose text cannot be read. The words say
                which pages there are.
            SourceError: If the saved filing cannot be read, or the page is
                not the one the download saved.
        """
        saved = report.printed.report
        known = {each.name for each in self.documents(report)}
        if report.path is None or page not in known:
            raise ToolError(
                f"The report {saved.filing} has no saved page named '{page}'. "
                + self.listing(report)
            )
        key = (saved.filing, page)
        if key not in self._lines:
            try:
                self._lines[key] = document_lines(report.path, page)
            except PageNotReadableError:
                others = ", ".join(each.name for each in self.of_the_report(report))
                raise ToolError(
                    f"The page {page} is a PDF whose text a program cannot read: its fonts "
                    f"carry no map of characters. The same report is saved as: {others}."
                ) from None
        return self._lines[key]

    def listing(self, report: Report) -> str:
        """Say which pages are saved for a report, each with what the SEC says it is."""
        documents = self.documents(report)
        if not documents:
            return f"No page is saved for the report {report.printed.report.filing}."
        the_report = {each.name for each in self.of_the_report(report)}
        return "Its saved pages: " + "; ".join(
            f"{each.name} ({_what(each, each.name in the_report)})" for each in documents
        )


def _what(document: SavedDocument, is_report: bool) -> str:
    """Say in a few words what a page is."""
    words = document.type or "not listed by the SEC"
    if document.description:
        words += f", {document.description}"
    if document.is_pdf:
        words += ", a PDF"
    return ("the report, " if is_report else "") + words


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


def _shown(line: PageLine, most: int) -> str:
    """Write one line of a page: its number, its words, the tags of its amounts."""
    return f"{line.number}: {_cut(line.text, most)}{_tags(line)}"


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
        ToolError: If the page asked for is not there or cannot be
            read, or no page is saved for the report.
    """
    saved = report.printed.report
    wanted = [word.lower() for word in words.split()]
    if not wanted:
        return "Give the words to look for, such as: interest expense."
    names = [page] if page else [each.name for each in pages.of_the_report(report)]
    if not names:
        raise ToolError(pages.listing(report))
    by_page = {name: pages.lines(report, name) for name in names}
    matching = [
        (name, line)
        for name, lines in by_page.items()
        for line in lines
        if all(word in f"{line.text} {_tags(line)}".lower() for word in wanted)
    ]
    hits = len(matching)
    # Rows of figures first: whoever looks for a figure wants the row of the
    # statement before the paragraphs that talk about it. A sort keeps the
    # order of the pages and of their lines within each kind.
    chosen = sorted(matching, key=lambda each: not _is_figures(each[1]))[:MOST_HITS]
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
            "Amounts are as the page prints them: in its own scale, brackets for a negative. "
            "[...] after a line names the tags the page gives its amounts.",
            *out,
        ]
    )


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
        ToolError: If the page is not there or cannot be read, or
            has no such line.
    """
    saved = report.printed.report
    lines = pages.lines(report, page)
    if not 1 <= line <= len(lines):
        raise ToolError(f"The page {page} has the lines 1 to {len(lines)}.")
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
