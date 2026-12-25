"""The pages saved for one filing: which there are, which is the report, and one as lines.

The decisions are in ADR 0046, ADR 0069 and ADR 0070.

A filing's zip can hold the pages the company filed beside the tagged data:
the report and its exhibits, as web pages and sometimes as PDFs. This module
is their reader, as ``reading`` is the reader of the tagged files:

- **Which pages there are, and what each is.** The zip's description lists
  the files. The SEC's page of the filing's documents, saved with them, says
  of each what it is: the form itself (`10-K`), or an exhibit by its number
  (`EX-13`, `EX-31.1`), with the company's own description.
- **Which of them is the report.** The page filed as the form, and the
  annual report to shareholders where the company files it as exhibit 13:
  AT&T's yearly reports filed from 2016 to 2019 have their statements there.
  Four pages in five are something else: certifications and contracts.
- **One page, checked and read.** A page is checked against the checksum the
  download wrote before anything is read from it (ADR 0069: a page is
  checked by whoever reads it), and given as lines of text
  (``pyvalue.sources.pages``).
- **The filer's industry.** The same page of the SEC states the industry it
  assigns the filer, as a code of four digits with a few words. It is the
  first evidence of what kind of business a company is (ADR 0082), and the
  second trial shows it to the agent that decides that (ADR 0139).

Author: Emre Tezel
"""

import html
import re
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pyvalue.sources.errors import SourceError
from pyvalue.sources.pages import PageLine, pdf_lines, web_page_lines
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.package import read_checked, read_manifest

# One document in the SEC's page of a filing's documents. The page is the
# filing's header as the SEC keeps it: for each document its type, its place
# in the filing, its file name and, where the company gave one, a description.
_ENTRY: re.Pattern[str] = re.compile(
    r"<DOCUMENT>\s*<TYPE>([^\n<]*)\s*<SEQUENCE>([0-9]+)\s*<FILENAME>([^\n<]*)"
    r"(?:\s*<DESCRIPTION>([^\n<]*))?"
)

# The industry the SEC assigns a filer, as the header writes it for a person:
# `STANDARD INDUSTRIAL CLASSIFICATION:	CONSTRUCTION MACHINERY & EQUIP [3531]`.
# A filing of several filers has one such line each; the first is the filer
# the report is of. The words are missing where the SEC gave the code alone.
_INDUSTRY: re.Pattern[str] = re.compile(
    r"STANDARD INDUSTRIAL CLASSIFICATION:[ \t]*([^\[\n]*)\[([0-9]{4})\]"
)

# The same code as the header writes it for a program, with no words.
_INDUSTRY_CODE: re.Pattern[str] = re.compile(r"<ASSIGNED-SIC>[ \t]*([0-9]{4})")

# The exhibit a company files its annual report to shareholders as.
_ANNUAL_REPORT: str = "EX-13"

# The kinds of file this module reads: the pages, and the SEC's page that
# says what each is.
_PAGE_KINDS: frozenset[Kind] = frozenset({Kind.DOCUMENT, Kind.HEADER})


@dataclass(frozen=True, slots=True)
class SavedDocument:
    """One page saved for a filing.

    Attributes:
        name: Its file name at the SEC, which is its name in the zip.
        type: What it is, as the SEC's page of documents says: the form
            itself, such as `10-K`, or an exhibit, such as `EX-13`. Empty
            where that page does not list the file.
        description: The company's description of it; empty where it gave
            none.
        sequence: Its place among the filing's documents, from 1; None
            where the SEC's page does not list the file.
        size: How many bytes it has, as served.
    """

    name: str
    type: str
    description: str
    sequence: int | None
    size: int

    @property
    def is_pdf(self) -> bool:
        """Whether the page is a PDF; otherwise it is a web page."""
        return self.name.lower().endswith(".pdf")


def read_document(path: Path, name: str) -> bytes:
    """Read one saved page of a filing, checked against its checksum.

    Args:
        path: The zip of the filing.
        name: The page's name, as ``saved_documents`` gives it.

    Raises:
        SavedFileChangedError: If the page is not the one the download saved.
        SourceError: If the zip cannot be read, or holds no page of that name.
    """
    saved = [
        each for each in read_manifest(path).files if each.kind in _PAGE_KINDS and each.name == name
    ]
    if not saved:
        raise SourceError(f"{path}: no page named '{name}' is saved for the filing")
    try:
        with zipfile.ZipFile(path) as archive:
            return read_checked(path, archive, saved[0])
    except (OSError, KeyError, zipfile.BadZipFile) as failure:
        raise SourceError(f"cannot read the saved filing {path}: {failure}") from failure


def saved_documents(path: Path) -> tuple[SavedDocument, ...]:
    """List the pages saved for one filing, in the order of the filing.

    Args:
        path: The zip of the filing.

    Returns:
        The pages the company filed, the report first, as the SEC orders
        them; a page the SEC's page of documents does not list comes last,
        by its name. Empty for a filing saved without its pages.

    Raises:
        SavedFileChangedError: If the SEC's page of documents is not the
            one the download saved.
        SourceError: If the zip or its description cannot be read.
    """
    files = read_manifest(path).files
    pages = [each for each in files if each.kind is Kind.DOCUMENT]
    listed: dict[str, tuple[str, int, str]] = {}
    for header in (each for each in files if each.kind is Kind.HEADER):
        # The page shows the filing's header as text, with its angle
        # brackets written out as a web page writes them.
        text = html.unescape(read_document(path, header.name).decode("utf-8", errors="replace"))
        for kind, sequence, name, description in _ENTRY.findall(text):
            listed.setdefault(
                name.strip(), (kind.strip(), int(sequence), (description or "").strip())
            )
    documents = [
        SavedDocument(
            name=each.name,
            type=listed[each.name][0] if each.name in listed else "",
            description=listed[each.name][2] if each.name in listed else "",
            sequence=listed[each.name][1] if each.name in listed else None,
            size=each.size,
        )
        for each in pages
    ]
    return tuple(
        sorted(
            documents,
            key=lambda each: (each.sequence is None, each.sequence or 0, each.name),
        )
    )


@dataclass(frozen=True, slots=True)
class Industry:
    """The industry the SEC assigns a filer.

    Attributes:
        code: The SEC's code of four digits, such as `3531`. It is kept as
            text: a code is a name, and some begin with a zero.
        words: The SEC's few words for the code, as it writes them, such as
            `CONSTRUCTION MACHINERY & EQUIP`; empty where the header gives
            the code alone.
    """

    code: str
    words: str


def filer_industry(path: Path) -> Industry | None:
    """Read the industry the SEC states for the filer of one saved filing.

    Args:
        path: The zip of the filing.

    Returns:
        The code and its words, from the SEC's page of the filing's
        documents. None where that page is not saved with the filing, or
        states no industry: a filing saved as tagged data alone has none
        (ADR 0069), and the SEC assigns some filers no code.

    Raises:
        SavedFileChangedError: If the SEC's page is not the one the download
            saved.
        SourceError: If the zip or its description cannot be read.
    """
    for header in (each for each in read_manifest(path).files if each.kind is Kind.HEADER):
        text = html.unescape(read_document(path, header.name).decode("utf-8", errors="replace"))
        stated = _INDUSTRY.search(text)
        if stated is not None:
            return Industry(stated.group(2), stated.group(1).strip())
        code = _INDUSTRY_CODE.search(text)
        if code is not None:
            return Industry(code.group(1), "")
    return None


def report_documents(documents: Sequence[SavedDocument], form: str) -> tuple[SavedDocument, ...]:
    """Choose the pages that are the report itself.

    Args:
        documents: The pages saved for a filing.
        form: The filing's form, such as `10-K` or `10-Q/A`.

    Returns:
        The page filed as the form, and the annual report filed as exhibit
        13 where the filing has one, in the order given. A report that is
        filed as a web page and again as a PDF is given as the web page
        only: the PDF says the same a second time. Where the report is
        filed as a PDF alone, the PDF.
    """
    wanted = form.strip().upper()
    report = [
        each
        for each in documents
        if each.type.upper() == wanted or each.type.upper().split(".")[0] == _ANNUAL_REPORT
    ]
    web_pages = [each for each in report if not each.is_pdf]
    return tuple(web_pages or report)


def document_lines(path: Path, name: str) -> tuple[PageLine, ...]:
    """Read one saved page of a filing into the lines a reader sees.

    Args:
        path: The zip of the filing.
        name: The page's name, as ``saved_documents`` gives it.

    Raises:
        SavedFileChangedError: If the page is not the one the download saved.
        PageNotReadableError: If the page is a PDF whose text is noise.
        SourceError: If the zip or the page cannot be read.
    """
    body = read_document(path, name)
    if name.lower().endswith(".pdf"):
        return pdf_lines(body, f"{path}:{name}")
    return web_page_lines(body)
