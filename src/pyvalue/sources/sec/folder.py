"""The folder of one filing at the SEC, and which of its files are kept.

The decisions are in ADR 0045, ADR 0046, ADR 0069 and ADR 0088.

The SEC keeps a filing as a folder of files: the report as a page, its
exhibits, its images, the rendered statements, and the tagged data. The tagged
data is always kept: the data file with every tagged fact, the company's own
schema, and four companion files that say which lines add up to which total,
how the facts are broken down, what each tag is called, and where each line
stands on a statement.

Some filings have no tagged statements: no data file at all, or a data file
that tags the cover page and nothing else. Their statements are in the pages,
which an agent will read. For such a filing the pages the company filed are
kept as well, with the SEC's own page that says which file is the report and
which is which exhibit. The same pages are kept for every report the download
is told to keep them of, tagged statements or not (ADR 0069): today each one of
a US company (ADR 0088). Images are never kept.

The SEC also serves a zip of each filing. It is not used: since reports are
tagged inside the page, that zip carries the page and every image and leaves
the extracted data file out.

Author: Emre Tezel
"""

import io
import json
import re
from collections.abc import Sequence
from enum import StrEnum
from xml.etree import ElementTree as ET

from pyvalue.sources.errors import SourceError
from pyvalue.sources.sec.source import ARCHIVES

# The name of the SEC's listing of a filing's folder.
LISTING_NAME: str = "index.json"

# What a file name may be made of. A name out of a downloaded listing becomes
# part of an address and of a zip, so anything else is passed over.
_SAFE_NAME: re.Pattern[str] = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

# The ending of a data file that the SEC extracted from a tagged page. Its
# stem cannot be foreseen: `aapl-20260926_htm.xml`, `d101983d20f_htm.xml`.
_EXTRACTED: str = "_htm.xml"

# The endings of a page a company files: a web page or a PDF.
_PAGE_ENDINGS: tuple[str, ...] = (".htm", ".html", ".pdf")

# The SEC's rendered views of the tagged data: `R1.htm`, `R2.htm` and so on.
# The SEC makes them, and they say nothing the data file does not.
_RENDERED_VIEW: re.Pattern[str] = re.compile(r"r[0-9]+\.htm")

# How a PDF starts.
_PDF_START: bytes = b"%PDF-"

# The two taxonomies a statement is tagged from, as they appear in the
# address of a tag's namespace: `http://fasb.org/us-gaap/2025` for US
# accounting rules, `https://xbrl.ifrs.org/taxonomy/2025-03-27/ifrs-full` for
# international standards. A data file with no tag from either holds the
# cover page: the company's name, its fiscal year, its shares.
_STATEMENT_TAXONOMIES: tuple[str, ...] = ("us-gaap", "ifrs-full")


class Kind(StrEnum):
    """What one kept file of a filing is."""

    INSTANCE = "instance"
    SCHEMA = "schema"
    CALCULATION = "calculation"
    DEFINITION = "definition"
    LABEL = "label"
    PRESENTATION = "presentation"
    LISTING = "listing"
    # The SEC's page of a filing's documents: which file is the report,
    # which is which exhibit.
    HEADER = "header"
    # A page the company filed: the report or an exhibit.
    DOCUMENT = "document"


# The kinds that are tagged data. The listing, the SEC's page of documents
# and the pages are not.
TAGGED_KINDS: frozenset[Kind] = frozenset(
    {
        Kind.INSTANCE,
        Kind.SCHEMA,
        Kind.CALCULATION,
        Kind.DEFINITION,
        Kind.LABEL,
        Kind.PRESENTATION,
    }
)


# The endings of the four companion files, each with its kind.
_COMPANIONS: tuple[tuple[str, Kind], ...] = (
    ("_cal.xml", Kind.CALCULATION),
    ("_def.xml", Kind.DEFINITION),
    ("_lab.xml", Kind.LABEL),
    ("_pre.xml", Kind.PRESENTATION),
)

# The first element a file of each kind has to start with, without its
# namespace. The four companion files share one.
_ROOTS: dict[Kind, str] = {
    Kind.INSTANCE: "xbrl",
    Kind.SCHEMA: "schema",
    Kind.CALCULATION: "linkbase",
    Kind.DEFINITION: "linkbase",
    Kind.LABEL: "linkbase",
    Kind.PRESENTATION: "linkbase",
}


def folder_address(cik: str, accession: str) -> str:
    """Return the address of a filing's folder at the SEC.

    The SEC writes the company's number without leading zeros there, and the
    filing's number without its dashes.

    Args:
        cik: The SEC's number for the company, ten digits.
        accession: The SEC's number for the filing, with its dashes.
    """
    return f"{ARCHIVES}edgar/data/{int(cik)}/{accession.replace('-', '')}/"


def read_listing(body: bytes, where: str) -> tuple[str, ...]:
    """Read the names of the files in a filing's folder.

    Args:
        body: The SEC's listing of the folder, as it serves it.
        where: What to call the listing in a message.

    Raises:
        SourceError: If the bytes are not such a listing.
    """
    try:
        content = json.loads(body)
    except ValueError as failure:
        raise SourceError(f"{where} is not JSON: {failure}") from failure
    directory = content.get("directory") if isinstance(content, dict) else None
    items = directory.get("item") if isinstance(directory, dict) else None
    if not isinstance(items, list):
        raise SourceError(f"{where} is not the SEC's listing of a filing's folder")
    return tuple(
        item["name"]
        for item in items
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    )


def tagged_files(names: Sequence[str]) -> tuple[tuple[str, Kind], ...]:
    """Choose the files of a folder that are the filing's tagged data.

    Names are compared in lower case, and a name that is not plainly a file
    name is passed over.

    Args:
        names: The names of the files in the folder.

    Returns:
        The names to keep, each with its kind: the data files, the schemas,
        then the companion files, each group in the order of the names.
        Empty for a filing without tagged data.
    """
    safe = sorted(name for name in names if _SAFE_NAME.fullmatch(name) is not None)
    schemas = [name for name in safe if name.lower().endswith(".xsd")]
    instances = [name for name in safe if name.lower().endswith(_EXTRACTED)]
    if not instances:
        # Until about 2019 the data file was filed as such, under the name of
        # the company's schema: `aapl-20160924.xml` beside `aapl-20160924.xsd`.
        stems = {name[: -len(".xsd")].lower() for name in schemas}
        instances = [
            name
            for name in safe
            if name.lower().endswith(".xml") and name[: -len(".xml")].lower() in stems
        ]
    chosen = [(name, Kind.INSTANCE) for name in instances]
    chosen += [(name, Kind.SCHEMA) for name in schemas]
    for ending, kind in _COMPANIONS:
        chosen += [(name, kind) for name in safe if name.lower().endswith(ending)]
    return tuple(chosen)


def pages(names: Sequence[str], accession: str) -> tuple[tuple[str, Kind], ...]:
    """Choose the pages of a folder: what a person, or an agent, reads.

    They are kept for a filing without tagged statements (ADR 0046), and
    for every report the download is told to keep them of (ADR 0088). Every web
    page and PDF the company filed is taken, the report and its exhibits
    alike. The statements are often not in the main document: many foreign
    companies file their annual report as an exhibit, and AT&T's yearly
    reports filed from 2016 to 2019 have theirs in exhibit 13.

    Args:
        names: The names of the files in the folder.
        accession: The SEC's number for the filing, with its dashes. The
            SEC names its own pages of the folder after it.

    Returns:
        The names to keep, each with its kind: the SEC's page of the
        filing's documents when the folder has it, then the company's pages
        in the order of their names. Images, the SEC's index page and its
        rendered views of the tagged data are left out.
    """
    header = f"{accession}-index-headers.html"
    # The SEC's own pages of the folder: its index for people, and the page
    # of documents, which is kept under its own kind.
    not_filed = {f"{accession}-index.html", header}
    safe = sorted(name for name in names if _SAFE_NAME.fullmatch(name) is not None)
    chosen = [(name, Kind.HEADER) for name in safe if name == header]
    chosen += [
        (name, Kind.DOCUMENT)
        for name in safe
        if name.lower().endswith(_PAGE_ENDINGS)
        and name not in not_filed
        and _RENDERED_VIEW.fullmatch(name.lower()) is None
    ]
    return tuple(chosen)


def carries_statements(body: bytes, where: str) -> bool:
    """Say whether a data file tags at least one fact of a statement.

    A data file can hold the cover page and nothing else: the company's name,
    its fiscal year, its shares. The statements of such a filing are in its
    pages, or in another filing. The file is read until the first tag from
    one of the two accounting taxonomies, so a real report costs little.

    Args:
        body: The data file as it was served.
        where: What to call the file in a message.

    Raises:
        SourceError: If the file cannot be read as far as it has to be: to
            its first fact of a statement, or to its end when it has none.
            So a cover page that was cut off is not taken for a whole one.
    """
    try:
        for _, element in ET.iterparse(io.BytesIO(body), events=("start",)):
            # The tag is "{namespace}name": the namespace names the taxonomy.
            namespace = element.tag.partition("}")[0]
            if any(taxonomy in namespace for taxonomy in _STATEMENT_TAXONOMIES):
                return True
    except ET.ParseError as failure:
        raise SourceError(f"{where} cannot be read as a data file: {failure}") from failure
    return False


def is_page(name: str, body: bytes) -> bool:
    """Say whether a downloaded page can be what its name says.

    Little can be asked of a web page: companies write them in every style.
    It must not be empty, and a PDF has to start as a PDF does.

    Args:
        name: The page's name at the SEC.
        body: The page as it was served.
    """
    if not body:
        return False
    return not name.lower().endswith(".pdf") or body.startswith(_PDF_START)


def is_kind(body: bytes, kind: Kind) -> bool:
    """Say whether a downloaded tagged file starts as a file of its kind does.

    A server in trouble can answer with a page of text under any name. Only
    the first element is read: enough to tell a data file from such a page,
    and cheap on a file of many megabytes.

    Args:
        body: The file as it was served.
        kind: What its name promises: one of the six kinds of tagged data.
    """
    try:
        for _, element in ET.iterparse(io.BytesIO(body), events=("start",)):
            # The tag is "{namespace}name", or the bare name without one.
            return bool(element.tag.rpartition("}")[2] == _ROOTS[kind])
    except ET.ParseError:
        return False
    return False
