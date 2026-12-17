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

Two more things are read here for whoever shows a statement to a reader, as
the agent of ADR 0068 is shown one: the order in which a section prints its
lines (``read_outlines``), and the words the company prints for each line
(``read_labels``), which are in the label file. A tag says what a line is in
the standard's terms; the label says what the company calls it, and the two
can differ: a cost-of-revenue tag on a line labelled "Cost of equipment". The
load reads neither.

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

# The language of a label, an attribute of XML itself.
_LANGUAGE: str = "{http://www.w3.org/XML/1998/namespace}lang"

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


# The kind of a tag's ordinary label, and of the long text that explains a
# tag, which is not a label a statement prints.
STANDARD_LABEL: str = "label"
_DOCUMENTATION: str = "documentation"


@dataclass(frozen=True, slots=True)
class PrintedLine:
    """One line of a section, where the report prints it.

    Attributes:
        tag: The line's tag.
        depth: How far the line stands under the section's top: 0 for the
            top itself.
        label: The kind of label the report asks for at this place, such as
            `totalLabel` for a total, or `negatedLabel` where the statement
            shows the amount with the reverse sign of the tagged one. None
            where it asks for the ordinary label.
    """

    tag: str
    depth: int
    label: str | None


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


def _kind(role: str | None) -> str | None:
    """Return the kind of a label from its address: `totalLabel`; None for the ordinary one."""
    kind = (role or "").rstrip("/").rsplit("/", 1)[-1]
    return None if kind in ("", STANDARD_LABEL) else kind


def _order(arc: ET.Element) -> Decimal:
    """Read the place a link gives a line among its parent's lines; first where it gives none."""
    try:
        return Decimal(arc.get("order", "1"))
    except InvalidOperation:
        return Decimal(1)


def read_outlines(
    schemas: Sequence[tuple[str, bytes]],
    linkbases: Sequence[tuple[str, bytes]],
    prefixes: Mapping[str, str],
) -> dict[str, tuple[PrintedLine, ...]]:
    """Read the order in which each section of a report prints its lines.

    The presentation file gives every line a parent and a place among the
    parent's lines. Walked from the top, that is the statement as a reader
    sees it: headings, the lines under each, the total after its parts.

    Args:
        schemas: Each schema of the report, by its file name.
        linkbases: Each presentation file, by its name. Others are passed
            over.
        prefixes: The prefix the instance declares for each vocabulary's
            address (``Instance.prefixes``).

    Returns:
        For each section's address (``Section.role``), its lines from the
        top down. A line that stands in two places is given in both.

    Raises:
        SourceError: If a file is not XML.
    """
    schema_roots = [(name, _root(body, name)) for name, body in schemas]
    read = {name: _schema(root) for name, root in schema_roots}
    roots = [root for _, root in schema_roots] + [_root(body, name) for name, body in linkbases]
    shown = _links(
        roots, "presentationLink", "presentationArc", frozenset({_PARENT_CHILD}), read, prefixes
    )

    outlines: dict[str, tuple[PrintedLine, ...]] = {}
    for role, arcs in shown.items():
        # A parent's lines by their place; the position in the file settles
        # two lines given the same place.
        under: dict[str, list[tuple[Decimal, int, str, str | None]]] = {}
        for position, (parent, child, arc) in enumerate(arcs):
            under.setdefault(parent, []).append(
                (_order(arc), position, child, _kind(arc.get("preferredLabel")))
            )
        has_parent = {child for _, child, _ in arcs}
        tops = [
            parent
            for parent in dict.fromkeys(parent for parent, _, _ in arcs)
            if parent not in has_parent
        ]
        lines: list[PrintedLine] = []
        # Walked without recursion; a line is never put under itself, so a
        # file whose links run in a circle still ends.
        waiting: list[tuple[str, int, str | None, frozenset[str]]] = [
            (top, 0, None, frozenset({top})) for top in reversed(tops)
        ]
        while waiting:
            tag, depth, label, above = waiting.pop()
            lines.append(PrintedLine(tag, depth, label))
            for _, _, child, kind in sorted(under.get(tag, ()), reverse=True):
                if child not in above:
                    waiting.append((child, depth + 1, kind, above | {child}))
        outlines[role] = tuple(lines)
    return outlines


def read_labels(
    schemas: Sequence[tuple[str, bytes]],
    label_files: Sequence[tuple[str, bytes]],
    prefixes: Mapping[str, str],
) -> dict[str, dict[str, str]]:
    """Read the words a report prints for each of its lines.

    Args:
        schemas: Each schema of the report, by its file name. A company may
            keep its labels inside its schema; they are read from there too.
        label_files: Each label file, by its name.
        prefixes: The prefix the instance declares for each vocabulary's
            address (``Instance.prefixes``).

    Returns:
        For each tag, its English labels by kind: `label` for the ordinary
        one, `terseLabel`, `totalLabel`, `negatedLabel` and the like. The
        long text that explains a tag is left out. Of two labels of one
        kind, the first in the files is kept.

    Raises:
        SourceError: If a file is not XML.
    """
    schema_roots = [(name, _root(body, name)) for name, body in schemas]
    read = {name: _schema(root) for name, root in schema_roots}
    roots = [root for _, root in schema_roots] + [_root(body, name) for name, body in label_files]

    labels: dict[str, dict[str, str]] = {}
    for root in roots:
        for link in root.iter(f"{{{_LINK}}}labelLink"):
            # A locator's name, and a label's, are known only inside their link.
            tags = {
                name: tag
                for locator in link.iter(f"{{{_LINK}}}loc")
                if (name := locator.get(_LABEL))
                and (tag := _concept(locator.get(_HREF, ""), read, prefixes))
            }
            texts: dict[str, list[tuple[str, str]]] = {}
            for resource in link.iter(f"{{{_LINK}}}label"):
                name = resource.get(_LABEL)
                kind = _kind(resource.get(_ROLE)) or STANDARD_LABEL
                words = " ".join("".join(resource.itertext()).split())
                english = resource.get(_LANGUAGE, "en").lower().startswith("en")
                if name and words and english and kind != _DOCUMENTATION:
                    texts.setdefault(name, []).append((kind, words))
            for arc in link.iter(f"{{{_LINK}}}labelArc"):
                tag = tags.get(arc.get(_FROM, ""))
                if tag is None:
                    continue
                for kind, words in texts.get(arc.get(_TO, ""), ()):
                    labels.setdefault(tag, {}).setdefault(kind, words)
    return labels
