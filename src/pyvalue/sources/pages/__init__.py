"""Reading a page a company filed: a web page or a PDF, as lines of text (ADR 0070).

A source saves the pages a person reads beside the tagged data (ADR 0046,
ADR 0069). This package turns one page into lines, the same record whatever
the page was (``lines``): ``web`` reads a web page, with the tags a newer
report carries inside it, and ``pdf`` reads a PDF. Which pages a filing has,
and which of them is the report, is each source's own business.

Author: Emre Tezel
"""

from pyvalue.sources.pages.lines import PageLine, TaggedAmount
from pyvalue.sources.pages.pdf import pdf_lines
from pyvalue.sources.pages.web import CELL_SEPARATOR, web_page_lines

__all__ = [
    "CELL_SEPARATOR",
    "PageLine",
    "TaggedAmount",
    "pdf_lines",
    "web_page_lines",
]
