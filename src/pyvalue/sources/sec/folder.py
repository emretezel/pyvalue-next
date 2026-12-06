"""The folder of one filing at the SEC, and which of its files are kept (ADR 0045).

The SEC keeps a filing as a folder of files: the report as a page, its
exhibits, its images, the rendered statements, and the tagged data. Only the
tagged data is kept: the data file with every tagged figure, the company's own
schema, and four companion files that say which lines add up to which total,
how the figures are broken down, what each tag is called, and where each line
stands on a statement.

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


class Kind(StrEnum):
    """What one kept file of a filing is."""

    INSTANCE = "instance"
    SCHEMA = "schema"
    CALCULATION = "calculation"
    DEFINITION = "definition"
    LABEL = "label"
    PRESENTATION = "presentation"
    LISTING = "listing"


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


def is_kind(body: bytes, kind: Kind) -> bool:
    """Say whether a downloaded file starts as a file of its kind does.

    A server in trouble can answer with a page of text under any name. Only
    the first element is read: enough to tell a data file from such a page,
    and cheap on a file of many megabytes.

    Args:
        body: The file as it was served.
        kind: What its name promises.
    """
    try:
        for _, element in ET.iterparse(io.BytesIO(body), events=("start",)):
            # The tag is "{namespace}name", or the bare name without one.
            return bool(element.tag.rpartition("}")[2] == _ROOTS[kind])
    except ET.ParseError:
        return False
    return False
