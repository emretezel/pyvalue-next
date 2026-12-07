"""Read which lines each section of a tagged report shows, and which add up (ADR 0049, ADR 0055).

A tagged report comes with a schema and companion files beside its data. The
schema names each section of the report, such as "0000004 - Statement -
CONSOLIDATED BALANCE SHEETS". The presentation file says which tags each
section shows, in which tree; the calculation file says which lines of a
section add up to which total, each with a weight of 1 or -1.

The load needs both. The lines a statement shows decide which periods a
report states, which parts may be added and which lines it cannot place; the
sums decide which of two listed lines is the total (ADR 0049). A company may
put its companion files inside its schema; they are read from there too.

A tag is written as the instance's tags are (``names.qualified``), so the two
can be compared.

Author: Emre Tezel
"""

import io
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree as ET

from pyvalue.sources.errors import SourceError
from pyvalue.sources.xbrl.names import qualified

_LINK: str = "http://www.xbrl.org/2003/linkbase"
_XLINK: str = "http://www.w3.org/1999/xlink"
_XS: str = "http://www.w3.org/2001/XMLSchema"

_ROLE: str = f"{{{_XLINK}}}role"
_LABEL: str = f"{{{_XLINK}}}label"
_HREF: str = f"{{{_XLINK}}}href"
_FROM: str = f"{{{_XLINK}}}from"
_TO: str = f"{{{_XLINK}}}to"
_ARCROLE: str = f"{{{_XLINK}}}arcrole"

_PARENT_CHILD: str = "http://www.xbrl.org/2003/arcrole/parent-child"
# The sums of calculation files of version 1.0 and of version 1.1, which the
# SEC accepts since 2024.
_SUMMATION: frozenset[str] = frozenset(
    {
        "http://www.xbrl.org/2003/arcrole/summation-item",
        "https://xbrl.org/2023/arcrole/summation-item",
    }
)


@dataclass(frozen=True, slots=True)
class Sum:
    """That a line of a section is part of a total, with a weight.

    Attributes:
        total: The tag of the total.
        part: The tag of the part.
        weight: 1 where the part is added, -1 where it is taken away.
    """

    total: str
    part: str
    weight: int


@dataclass(frozen=True, slots=True)
class Section:
    """One section of a report: a statement, a note, the cover.

    Attributes:
        role: The address the files give the section.
        definition: Its description in the schema, such as "0000004 -
            Statement - CONSOLIDATED BALANCE SHEETS". Empty for a section
            the schema does not describe.
        lines: Every tag the section shows: lines, totals, headings, and the
            breakdowns with their members.
        tree: The section's tree, as pairs of a tag and a tag under it.
        sums: The section's sums.
    """

    role: str
    definition: str
    lines: frozenset[str]
    tree: tuple[tuple[str, str], ...]
    sums: tuple[Sum, ...]


@dataclass(frozen=True, slots=True)
class _Schema:
    """What one schema says: its address, its tags by id, its sections."""

    namespace: str
    by_id: dict[str, str]
    definitions: dict[str, str]


def _root(body: bytes, where: str) -> ET.Element:
    """Parse one file, or refuse it."""
    try:
        return ET.parse(io.BytesIO(body)).getroot()
    except ET.ParseError as failure:
        raise SourceError(f"{where} cannot be read as XML: {failure}") from failure


def _schema(root: ET.Element) -> _Schema:
    """Read a company's schema: the name behind each id, and each section's description."""
    by_id = {
        identity: name
        for element in root.iter(f"{{{_XS}}}element")
        if (identity := element.get("id")) and (name := element.get("name"))
    }
    definitions: dict[str, str] = {}
    for role in root.iter(f"{{{_LINK}}}roleType"):
        address = role.get("roleURI")
        if address:
            definitions[address] = " ".join((role.findtext(f"{{{_LINK}}}definition") or "").split())
    return _Schema(root.get("targetNamespace", ""), by_id, definitions)


def _concept(href: str, schemas: Mapping[str, _Schema], prefixes: Mapping[str, str]) -> str | None:
    """Return the tag a link's address points at.

    A company's own tag is looked up in its schema by id. A standard tag's
    address ends in `#us-gaap_Revenues`: the standard setters' own prefix,
    then the name, which is the vocabulary's name as ``names`` writes it.
    """
    location, _, fragment = href.partition("#")
    schema = schemas.get(location.rsplit("/", 1)[-1])
    if schema is not None and fragment in schema.by_id:
        return qualified(schema.namespace, schema.by_id[fragment], prefixes)
    prefix, _, name = fragment.partition("_")
    return f"{prefix}:{name}" if prefix and name else None


def _links(
    roots: Sequence[ET.Element],
    kind: str,
    arc_kind: str,
    arcroles: frozenset[str],
    schemas: Mapping[str, _Schema],
    prefixes: Mapping[str, str],
) -> dict[str, list[tuple[str, str, ET.Element]]]:
    """Read every link of one kind, by section: the two tags of each, and the link itself."""
    found: dict[str, list[tuple[str, str, ET.Element]]] = {}
    for root in roots:
        for link in root.iter(f"{{{_LINK}}}{kind}"):
            role = link.get(_ROLE, "")
            # A locator's label is known only inside its own link.
            tags = {
                label: tag
                for locator in link.iter(f"{{{_LINK}}}loc")
                if (label := locator.get(_LABEL))
                and (tag := _concept(locator.get(_HREF, ""), schemas, prefixes))
            }
            arcs = found.setdefault(role, [])
            for arc in link.iter(f"{{{_LINK}}}{arc_kind}"):
                if arc.get(_ARCROLE) not in arcroles:
                    continue
                parent, child = tags.get(arc.get(_FROM, "")), tags.get(arc.get(_TO, ""))
                if parent is not None and child is not None:
                    arcs.append((parent, child, arc))
    return found


def _weight(arc: ET.Element) -> int | None:
    """Read a sum's weight. One that is not a whole number, which no statement uses, is left out."""
    try:
        weight = Decimal(arc.get("weight", "1"))
    except InvalidOperation:
        return None
    return int(weight) if weight == weight.to_integral_value() else None


def read_sections(
    schemas: Sequence[tuple[str, bytes]],
    linkbases: Sequence[tuple[str, bytes]],
    prefixes: Mapping[str, str],
) -> tuple[Section, ...]:
    """Read the sections of a report from its schemas and companion files.

    Args:
        schemas: Each schema of the report, by its file name.
        linkbases: Each presentation and calculation file, by its name.
            Others are passed over.
        prefixes: The prefix the instance declares for each vocabulary's
            address (``Instance.prefixes``).

    Returns:
        One section per address that a presentation or calculation link
        uses, in the order of their descriptions.

    Raises:
        SourceError: If a file is not XML.
    """
    schema_roots = [(name, _root(body, name)) for name, body in schemas]
    read = {name: _schema(root) for name, root in schema_roots}
    roots = [root for _, root in schema_roots] + [_root(body, name) for name, body in linkbases]
    definitions = {
        address: text for schema in read.values() for address, text in schema.definitions.items()
    }

    shown = _links(
        roots, "presentationLink", "presentationArc", frozenset({_PARENT_CHILD}), read, prefixes
    )
    added = _links(roots, "calculationLink", "calculationArc", _SUMMATION, read, prefixes)

    sections: list[Section] = []
    for role in sorted(set(shown) | set(added), key=lambda each: (definitions.get(each, ""), each)):
        tree = tuple(dict.fromkeys((parent, child) for parent, child, _ in shown.get(role, ())))
        sums = tuple(
            dict.fromkeys(
                Sum(total, part, weight)
                for total, part, arc in added.get(role, ())
                if (weight := _weight(arc)) is not None
            )
        )
        lines = frozenset(tag for pair in tree for tag in pair)
        sections.append(Section(role, definitions.get(role, ""), lines, tree, sums))
    return tuple(sections)
