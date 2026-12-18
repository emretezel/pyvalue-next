"""A PDF a company filed, as the lines a reader sees (ADR 0070).

Some companies file a report a second time as a PDF, beside the web page.
This module gives the PDF's text in lines, the same record a web page gives
(``lines``). A PDF's text has no tables and no tags: a row of a statement is
a line of words and numbers with spaces between them.

**Not every PDF holds text a program can read.** A PDF draws shapes, and a
font may leave out the map from a shape to a character. Of the 67 PDFs saved
for the proof of concept's companies on 2026-12-18, 19 are like that: every
one Adobe filed since March 2022. Their text comes out as noise, with
control characters where the spaces are. Such a page is refused with an
error of its own, so that nobody searches noise: the same report is saved as
a web page.

This is the one module that imports the PDF library.

Author: Emre Tezel
"""

import io
import logging
import re

import pypdf

from pyvalue.sources.errors import PageNotReadableError, SourceError
from pyvalue.sources.pages.lines import PageLine

# The library reports every oddity of a file as a warning. A filed PDF has
# many, and none of them is for the person at the command line.
logging.getLogger("pypdf").setLevel(logging.ERROR)

_SPACE: re.Pattern[str] = re.compile(r"[^\S\n]+")

# The share of control characters above which a PDF's text is noise. Real
# text has none beside its line ends; a PDF without a map of characters has
# one for every space, about one in seven.
_MOST_CONTROL_CHARACTERS: float = 0.01


def readable(text: str) -> bool:
    """Say whether text read out of a PDF is what the page says, and not noise.

    Args:
        text: The text of a whole PDF.

    Returns:
        False where more than one character in a hundred is a control
        character that is no line end or tab: the sign of fonts without a
        map of characters. An empty text is readable: it says nothing wrong.
    """
    control = sum(1 for character in text if ord(character) < 32 and character not in "\n\r\t\f")
    return control <= _MOST_CONTROL_CHARACTERS * len(text)


def pdf_lines(body: bytes, where: str) -> tuple[PageLine, ...]:
    """Read a PDF into the lines a reader sees.

    Args:
        body: The PDF as it was served.
        where: What to call the PDF in a message.

    Returns:
        Its lines in order, numbered from 1 across all of its pages. Empty
        lines are left out. No line has a table or a tagged amount.

    Raises:
        PageNotReadableError: If the PDF's text is noise: its fonts carry no
            map of characters.
        SourceError: If the bytes cannot be read as a PDF.
    """
    try:
        reader = pypdf.PdfReader(io.BytesIO(body))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as failure:
        # A PDF is whatever a company filed, and the library fails on a
        # broken one in more ways than it names: every failure of reading
        # is the same to the caller, a page that cannot be read.
        raise SourceError(f"{where} cannot be read as a PDF: {failure}") from failure
    if not readable(text):
        raise PageNotReadableError(
            f"{where} holds no text a program can read: its fonts carry no map of characters"
        )
    lines = (_SPACE.sub(" ", line).strip() for line in text.splitlines())
    return tuple(PageLine(number, line) for number, line in enumerate(filter(None, lines), start=1))
