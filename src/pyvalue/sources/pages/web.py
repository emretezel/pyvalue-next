"""A web page a company filed, as the lines a reader sees (ADR 0070).

A report's page is between one and eleven megabytes of markup around a
hundred thousand to half a million characters of text. This module gives the
text, in lines:

- **A row of a table is one line**, its cells joined by ` | `. A statement
  is a table, so a line of it reads as the company prints it:
  `Other cost of revenues | 25,424 | 26,972 | 26,987`.
- **A number is put back together.** A page keeps a currency sign, an
  opening bracket and a closing bracket in cells of their own, so that the
  digits line up. A reader sees `$(6,804)`; so does a line.
- **What no reader sees is left out**: scripts, styles, and the hidden head
  of a tagged page. The SEC's site adds one script tag to each page it
  serves (``docs/sources.md``); it goes with the rest.
- **An amount tagged inside the page keeps its tag.** Reports filed since
  about 2020 are tagged in the page itself (inline XBRL): each number of a
  statement is wrapped in an element that names its tag and its context, and
  the page's hidden head says which contexts are for a part of the company.
  A line therefore says, for each such number, which tag it is and whether
  it is for the company as a whole. Tags and breakdowns are written exactly
  as the reader of a data file writes them (``pyvalue.sources.xbrl``).

It is read with Python's own reader of web pages, which takes any markup a
company wrote and never fails on it: an end tag left out closes with the next
cell or row, as a browser would.

Author: Emre Tezel
"""

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

from pyvalue.sources.pages.lines import PageLine, TaggedAmount
from pyvalue.sources.xbrl import breakdown_text, qualified

# What stands between two cells of a table's row in a line.
CELL_SEPARATOR: str = " | "

_SPACE: re.Pattern[str] = re.compile(r"\s+")

# What a style says of how far in an element's words stand, and what each
# unit is in points. A filed page sets its statements with these three: a
# cell's padding, a paragraph's margin, and the indent of its first line,
# which is negative where the lines after the first hang.
_LENGTH: re.Pattern[str] = re.compile(r"(-?[\d.]+)(pt|px|em|in)?", re.IGNORECASE)
_POINTS: dict[str, float] = {"pt": 1.0, "px": 0.75, "em": 12.0, "in": 72.0}
_LEFT_ALONE: frozenset[str] = frozenset({"padding-left", "margin-left", "text-indent"})
_ALL_SIDES: frozenset[str] = frozenset({"padding", "margin"})


def _length(text: str) -> float:
    """A length of a style in points; nothing for a word that is no length (`auto`)."""
    match = _LENGTH.fullmatch(text.strip())
    if match is None:
        return 0.0
    return float(match.group(1)) * _POINTS[(match.group(2) or "pt").lower()]


def _indent_of(style: str) -> float:
    """How far in a style sets an element's first words, in points.

    Most filed pages give a cell's padding for all four sides at once,
    `padding:2px 1pt 2px 19pt`, and only the last of the four says how far
    in the line stands. Read for the left side alone, such a page looked as
    if it set no line in, and where a statement's section ends could not be
    told on it (ADR 0119). A later word on one side takes the place of an
    earlier one, as a browser has it.
    """
    left: dict[str, float] = {}
    for declaration in style.split(";"):
        name, _, value = declaration.partition(":")
        name = name.strip().lower()
        lengths = [_length(each) for each in value.split()]
        if not lengths:
            continue
        if name in _LEFT_ALONE:
            left[name.removesuffix("-left")] = lengths[0]
        elif name in _ALL_SIDES:
            # Top, right, bottom, left. With fewer than four the left side
            # is as the right one, and with one, as every side.
            left[name] = lengths[3] if len(lengths) >= 4 else lengths[min(1, len(lengths) - 1)]
    return sum(left.values())


# An older page sets a line in with spaces that do not break: each is about
# a quarter of an em.
_SPACE_THAT_DOES_NOT_BREAK: str = "\xa0"
_POINTS_OF_SUCH_A_SPACE: float = 3.0

# What an empty cell before a row's first words sets them in by, besides its
# own padding. Its width is the table's to give and is not known here; a
# narrow column is about this many points.
_POINTS_OF_AN_EMPTY_CELL: float = 12.0

# A cell that only opens a number, and one that only closes it: a currency
# sign or an opening bracket before the digits, a bracket or a percent sign
# after them.
_OPENS: re.Pattern[str] = re.compile(r"[$€£¥(\s]+")
_CLOSES: re.Pattern[str] = re.compile(r"[)%\s]+")

# Elements whose text no reader sees.
_UNSEEN: frozenset[str] = frozenset({"script", "style", "title"})

# Elements that start a new line of text outside a table, and stand for a
# space inside a cell.
_BREAKS: frozenset[str] = frozenset(
    {
        "p",
        "div",
        "br",
        "hr",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "li",
        "ul",
        "ol",
        "dt",
        "dd",
        "pre",
        "center",
        "blockquote",
        "section",
        "article",
    }
)
_CELLS: frozenset[str] = frozenset({"td", "th"})

# The elements of a tagged page that matter here, by their name without the
# prefix: the reader of web pages gives every name in lower case, and a
# prefix is the file's own choice. They count only with a prefix, since a
# plain web page has a `header` element of its own.
_HEADER: str = "header"
_AMOUNT: str = "nonfraction"
_CONTEXT: str = "context"
_EXPLICIT_MEMBER: str = "explicitmember"
_TYPED_MEMBER: str = "typedmember"

# How a prefix is declared: `xmlns:us-gaap="http://fasb.org/us-gaap/2025"`.
_DECLARES: str = "xmlns:"


def _collapsed(parts: list[str]) -> str:
    """Join pieces of text and write every run of white space as one space."""
    return _SPACE.sub(" ", "".join(parts)).strip()


@dataclass(slots=True)
class _Seen:
    """An amount the page tags, as it was met: its names are written out at the end.

    The page's head, which says what a context is, may stand anywhere.
    """

    name: str
    context: str
    text: list[str] = field(default_factory=list)


@dataclass(slots=True)
class _Row:
    """A row of a table while it is read."""

    table: int | None
    depth: int
    cells: list[str] = field(default_factory=list)
    cell: list[str] | None = None
    amounts: list[_Seen] = field(default_factory=list)
    # How far in its first words stand, in points, as far as it is known.
    indent: float = 0.0


@dataclass(slots=True)
class _Member:
    """A member of a context while it is read: its axis, whether it names a member, its text."""

    axis: str
    named: bool
    text: list[str] = field(default_factory=list)


def _joined(cells: list[str]) -> list[str]:
    """Put the numbers of a row back together: a sign or bracket joins the digits beside it."""
    out: list[str] = []
    for cell in cells:
        if out and _CLOSES.fullmatch(cell):
            out[-1] += cell.replace(" ", "")
        elif out and _OPENS.fullmatch(out[-1]):
            out[-1] = out[-1].replace(" ", "") + cell
        else:
            out.append(cell)
    return out


class _Reader(HTMLParser):
    """Reads a web page into lines, and what its hidden head says of its contexts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        # Each line: its text, its table, the tagged amounts met in it, and
        # how far in it stands.
        self.lines: list[tuple[str, int | None, list[_Seen], float]] = []
        # The address each prefix stands for, by the prefix in lower case.
        self.by_prefix: dict[str, str] = {}
        # Each context's members: (axis, member, whether the member is a name).
        self.contexts: dict[str, list[tuple[str, str, bool]]] = {}
        self._unseen: int = 0
        self._in_head: int = 0
        self._text: list[str] = []
        self._text_amounts: list[_Seen] = []
        self._rows: list[_Row] = []
        self._tables: list[int] = []
        self._table_count: int = 0
        self._amount: _Seen | None = None
        self._context: str | None = None
        self._member: _Member | None = None

    # -- what the reader of web pages calls -------------------------------

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Take one start tag: a declaration, a part of the head, or a part of the page."""
        given = {name: value or "" for name, value in attrs}
        for name, value in given.items():
            if name.startswith(_DECLARES) and value:
                self.by_prefix.setdefault(name[len(_DECLARES) :], value)
        local = tag.rpartition(":")[2] if ":" in tag else None
        if local == _HEADER:
            self._in_head += 1
            return
        if self._in_head:
            self._head_start(local, given)
            return
        if tag in _UNSEEN:
            self._unseen += 1
        if self._unseen:
            return
        # Until a row's first words are in, every style on the way to them
        # moves them: the cell's, and the paragraph's inside it.
        if self._rows and not self._rows[-1].cells and tag != "tr":
            self._rows[-1].indent += _indent_of(given.get("style") or "")
        if tag == "table":
            self._flush_text()
            self._table_count += 1
            self._tables.append(self._table_count)
        elif tag == "tr":
            self._flush_text()
            # A row whose end tag was left out ends where the next begins.
            self._close_rows(len(self._tables))
            self._rows.append(_Row(self._tables[-1] if self._tables else None, len(self._tables)))
        elif tag in _CELLS:
            if self._rows:
                self._close_cell(self._rows[-1])
                self._rows[-1].cell = []
        elif tag in _BREAKS:
            row = self._rows[-1] if self._rows else None
            if row is not None and row.cell is not None:
                row.cell.append(" ")
            else:
                self._flush_text()
        elif local == _AMOUNT:
            self._amount = _Seen(given.get("name", ""), given.get("contextref", ""))

    def handle_endtag(self, tag: str) -> None:
        """Take one end tag."""
        local = tag.rpartition(":")[2] if ":" in tag else None
        if local == _HEADER:
            self._in_head = max(self._in_head - 1, 0)
            return
        if self._in_head:
            self._head_end(local)
            return
        if tag in _UNSEEN:
            self._unseen = max(self._unseen - 1, 0)
            return
        if self._unseen:
            return
        if tag in _CELLS:
            if self._rows:
                self._close_cell(self._rows[-1])
        elif tag == "tr":
            self._close_rows(len(self._tables))
        elif tag == "table":
            self._close_rows(len(self._tables))
            if self._tables:
                self._tables.pop()
            self._flush_text()
        elif tag in _BREAKS:
            row = self._rows[-1] if self._rows else None
            if row is None or row.cell is None:
                self._flush_text()
        elif local == _AMOUNT and self._amount is not None:
            row = self._rows[-1] if self._rows else None
            (self._text_amounts if row is None or row.cell is None else row.amounts).append(
                self._amount
            )
            self._amount = None

    def handle_data(self, data: str) -> None:
        """Take a piece of text: a member's name in the head, or words of the page."""
        if self._in_head:
            if self._member is not None:
                self._member.text.append(data)
            return
        if self._unseen:
            return
        if self._amount is not None:
            self._amount.text.append(data)
        row = self._rows[-1] if self._rows else None
        if row is not None and row.cell is not None:
            if not row.cells and not "".join(row.cell).strip():
                # The spaces that do not break before a row's first words.
                opening = data[: len(data) - len(data.lstrip())]
                row.indent += opening.count(_SPACE_THAT_DOES_NOT_BREAK) * _POINTS_OF_SUCH_A_SPACE
            row.cell.append(data)
        else:
            self._text.append(data)

    def finish(self) -> None:
        """End the page: what is still open becomes its last lines."""
        self.close()
        self._close_rows(0)
        self._flush_text()

    # -- the hidden head: what each context is for ------------------------

    def _head_start(self, local: str | None, given: dict[str, str]) -> None:
        if local == _CONTEXT:
            self._context = given.get("id") or None
            if self._context is not None:
                self.contexts.setdefault(self._context, [])
        elif local in (_EXPLICIT_MEMBER, _TYPED_MEMBER) and self._context is not None:
            self._member = _Member(given.get("dimension", ""), local == _EXPLICIT_MEMBER)

    def _head_end(self, local: str | None) -> None:
        if local == _CONTEXT:
            self._context = None
        elif local in (_EXPLICIT_MEMBER, _TYPED_MEMBER) and self._member is not None:
            if self._context is not None:
                self.contexts[self._context].append(
                    (self._member.axis, _collapsed(self._member.text), self._member.named)
                )
            self._member = None

    # -- lines ------------------------------------------------------------

    def _flush_text(self) -> None:
        """End the line of text that is open outside every table."""
        text = _collapsed(self._text)
        if text:
            self.lines.append((text, None, self._text_amounts, 0.0))
        self._text = []
        self._text_amounts = []

    def _close_cell(self, row: _Row) -> None:
        """End the open cell of a row; an empty cell leaves no trace."""
        if row.cell is None:
            return
        text = _collapsed(row.cell)
        if text:
            row.cells.append(text)
        elif not row.cells:
            # An empty cell before a row's first words moves them, and what
            # its padding set them in by stays. ExxonMobil prints
            # "Reduction/(increase)" in a first cell and "- Notes and
            # accounts receivable" in a second; on the row of "- Inventories"
            # the first cell is empty. PPG sets the lines of its section in
            # by an empty cell alone, with a padding like every other cell's.
            row.indent += _POINTS_OF_AN_EMPTY_CELL
        row.cell = None

    def _close_rows(self, depth: int) -> None:
        """End every open row of a table at least this deep, the innermost first."""
        while self._rows and self._rows[-1].depth >= depth:
            row = self._rows.pop()
            self._close_cell(row)
            cells = _joined(row.cells)
            if cells:
                self.lines.append((CELL_SEPARATOR.join(cells), row.table, row.amounts, row.indent))


def _decoded(body: bytes) -> str:
    """Read a page's bytes as text.

    A filed page is plain ASCII with its special characters written out, or
    UTF-8. An older page in the Windows encoding is read as that; a byte
    neither can read becomes a mark, never an error.
    """
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        return body.decode("cp1252", errors="replace")


def web_page_lines(body: bytes) -> tuple[PageLine, ...]:
    """Read a web page into the lines a reader sees.

    Args:
        body: The page as it was served.

    Returns:
        Its lines in order, numbered from 1. A row of a table is one line;
        an amount tagged inside the page names its tag and its breakdown.
        Empty for a page with no text.
    """
    reader = _Reader()
    reader.feed(_decoded(body))
    reader.finish()

    def written(raw: str) -> str:
        """Write a prefixed name of the page as pyvalue writes a tag."""
        prefix, _, name = raw.strip().rpartition(":")
        namespace = reader.by_prefix.get(prefix.lower())
        if namespace is None:
            return raw.strip()
        # A company's own vocabulary keeps the prefix the page writes.
        return qualified(namespace, name, {namespace: prefix})

    def part(context: str) -> str | None:
        """Write the breakdown a context is for; None for the company as a whole."""
        return breakdown_text(
            (written(axis), written(member) if named else (member or "?"))
            for axis, member, named in reader.contexts.get(context, ())
        )

    return tuple(
        PageLine(
            number,
            text,
            table,
            tuple(
                TaggedAmount(written(seen.name), part(seen.context), _collapsed(seen.text))
                for seen in amounts
            ),
            max(round(indent), 0),
        )
        for number, (text, table, amounts, indent) in enumerate(reader.lines, start=1)
    )
