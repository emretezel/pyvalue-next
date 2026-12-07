"""Read the figures an XBRL instance states (ADR 0041, ADR 0051, ADR 0055).

An instance is the data file of a tagged report: every figure with its tag,
its period (a context) and what it counts (a unit). This module reads the
amounts of money and the numbers of shares, for every breakdown, and the
cover page's text figures for the company as a whole. Which breakdowns are
kept as facts is the load's rule (ADR 0051); this module keeps them all.

Three things are settled while reading, because they are about what the
document states and not about any rule of pyvalue:

- An amount with a fraction is rounded to whole units, half away from zero
  (ADR 0055): an option's exercise price of 54.64 dollars is 55. They are
  counted.
- A figure stated twice is kept once: the more exactly stated. Two equally
  exact statements with two values are both left out, and listed (ADR 0041).
- An amount too large for the database is left out and counted.

Author: Emre Tezel
"""

import io
import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from xml.etree import ElementTree as ET

from pyvalue.sources.errors import SourceError
from pyvalue.sources.xbrl.names import qualified, vocabulary

_XBRLI: str = "http://www.xbrl.org/2003/instance"
_XBRLDI: str = "http://xbrl.org/2006/xbrldi"
_ISO4217: str = "http://www.xbrl.org/2003/iso4217"
_NIL: str = "{http://www.w3.org/2001/XMLSchema-instance}nil"

# What a number of shares is counted in, as `reported_fact.unit` writes it.
SHARES: str = "shares"

# A currency as ISO 4217 writes it.
_CURRENCY: re.Pattern[str] = re.compile(r"[A-Z]{3}")

# The largest whole number SQLite stores. A larger amount is a tagging error.
_LARGEST: int = 2**63 - 1

# The vocabulary of the cover page, whose text figures are kept.
_COVER: str = "dei"


@dataclass(frozen=True, slots=True)
class Fact:
    """One amount of money or number of shares, as the instance states it.

    Attributes:
        tag: The tag, written by ``names.qualified``: `us-gaap:Revenues`.
        start: The first day of the period; None for a balance, which is
            the state on one day.
        end: The last day of the period, or the day of the balance.
        unit: A currency's code, or `shares`.
        value: The amount in whole units of ``unit``.
        rounded_to: The rounding the instance states: 1000000 for a figure
            given in millions, 1 for one given exactly. None where it does
            not say.
        breakdown: The breakdown the figure is stated for,
            `dimension=member` joined by `|` in the order of their names
            (ADR 0051). None for the company as a whole.
    """

    tag: str
    start: date | None
    end: date
    unit: str
    value: int
    rounded_to: int | None
    breakdown: str | None


@dataclass(frozen=True, slots=True)
class StatedTwice:
    """A figure the instance states twice, equally exactly, with two values.

    Attributes:
        tag: The tag.
        start: The first day of the period; None for a balance.
        end: The last day of the period.
        unit: A currency's code, or `shares`.
        breakdown: The breakdown, or None.
        values: The values it is stated with, in the order of the file.
    """

    tag: str
    start: date | None
    end: date
    unit: str
    breakdown: str | None
    values: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Instance:
    """What an instance states.

    Attributes:
        facts: The amounts of money and numbers of shares, each once, in the
            order of the file.
        cover: The cover page's text figures for the company as a whole,
            by tag: `dei:EntityCentralIndexKey` and the like.
        entity: The identifier the contexts give the company that reports,
            the one most of them give; None where none does. At the SEC it
            is the filer's number, also in the older reports whose cover
            page does not name it.
        prefixes: The prefix the file declares for each vocabulary's
            address. A company's own tags in the linkbases are written with
            them, as here.
        rounded: How many amounts had a fraction and were rounded.
        too_large: How many amounts were too large to keep.
        stated_twice: The figures left out because they were stated twice
            with two values.
    """

    facts: tuple[Fact, ...]
    cover: Mapping[str, str]
    entity: str | None
    prefixes: Mapping[str, str]
    rounded: int
    too_large: int
    stated_twice: tuple[StatedTwice, ...]


@dataclass(frozen=True, slots=True)
class _Context:
    """The period and the breakdown one context gives its figures."""

    start: date | None
    end: date
    breakdown: str | None


def _parse(body: bytes, where: str) -> tuple[ET.Element, dict[str, str]]:
    """Parse a file, and return its root with the address of each prefix it declares.

    The prefixes are needed because a context names its breakdown by
    prefixed names in text, which the parser does not resolve.
    """
    by_prefix: dict[str, str] = {}
    root: ET.Element | None = None
    try:
        for event, item in ET.iterparse(io.BytesIO(body), events=("start-ns", "start")):
            if event == "start-ns" and isinstance(item, tuple):
                # A prefix declared twice keeps its first address; a file of
                # the SEC declares each once, on the root.
                by_prefix.setdefault(item[0], item[1])
            elif root is None and isinstance(item, ET.Element):
                root = item
    except ET.ParseError as failure:
        raise SourceError(f"{where} cannot be read as XML: {failure}") from failure
    if root is None:
        raise SourceError(f"{where} is empty")
    return root, by_prefix


def _split(tag: str) -> tuple[str, str]:
    """Split ElementTree's `{namespace}name` into the address and the name."""
    namespace, _, name = tag[1:].partition("}") if tag.startswith("{") else ("", "", tag)
    return namespace, name


def _name(text: str | None, by_prefix: Mapping[str, str], prefixes: Mapping[str, str]) -> str:
    """Write a prefixed name out of a context, `srt:ProductOrServiceAxis`, as pyvalue does."""
    raw = (text or "").strip()
    prefix, _, name = raw.rpartition(":")
    namespace = by_prefix.get(prefix)
    return qualified(namespace, name, prefixes) if namespace is not None else raw


def _day(text: str | None) -> date | None:
    """Read a day of a period. A time of day, which a few files add, is passed over."""
    try:
        return date.fromisoformat((text or "").strip()[:10])
    except ValueError:
        return None


def _entity(root: ET.Element) -> str | None:
    """Return the identifier most contexts give the company that reports."""
    identifiers = Counter(
        text
        for identifier in root.iter(f"{{{_XBRLI}}}identifier")
        if (text := (identifier.text or "").strip())
    )
    return identifiers.most_common(1)[0][0] if identifiers else None


def _contexts(
    root: ET.Element, by_prefix: Mapping[str, str], prefixes: Mapping[str, str]
) -> dict[str, _Context]:
    """Read every context with a period pyvalue can use: a day, or a first and last day."""
    contexts: dict[str, _Context] = {}
    for context in root.iter(f"{{{_XBRLI}}}context"):
        identity = context.get("id")
        period = context.find(f"{{{_XBRLI}}}period")
        if identity is None or period is None:
            continue
        instant = period.find(f"{{{_XBRLI}}}instant")
        start: date | None = None
        if instant is not None:
            end = _day(instant.text)
        else:
            start = _day(period.findtext(f"{{{_XBRLI}}}startDate"))
            end = _day(period.findtext(f"{{{_XBRLI}}}endDate"))
            if start is None:
                # A period "forever", or a day that is not one.
                continue
        if end is None or (start is not None and start >= end):
            continue
        # The breakdown may sit in the entity's segment or in the scenario.
        members: list[str] = []
        for member in context.iter(f"{{{_XBRLDI}}}explicitMember"):
            axis = _name(member.get("dimension"), by_prefix, prefixes)
            members.append(f"{axis}={_name(member.text, by_prefix, prefixes)}")
        for member in context.iter(f"{{{_XBRLDI}}}typedMember"):
            axis = _name(member.get("dimension"), by_prefix, prefixes)
            # A typed member is a value, not a name: a date, a number, a code.
            value = "".join(member.itertext()).strip() or "?"
            members.append(f"{axis}={value}")
        contexts[identity] = _Context(start, end, "|".join(sorted(members)) or None)
    return contexts


def _units(root: ET.Element, by_prefix: Mapping[str, str]) -> dict[str, str]:
    """Read the units that count money or shares. A ratio, such as per share, is not one."""
    units: dict[str, str] = {}
    for unit in root.iter(f"{{{_XBRLI}}}unit"):
        identity = unit.get("id")
        measures = list(unit.iter(f"{{{_XBRLI}}}measure"))
        if identity is None or len(measures) != 1:
            continue
        prefix, _, name = (measures[0].text or "").strip().rpartition(":")
        namespace = by_prefix.get(prefix)
        # By what the unit measures, never by its id, which is the
        # company's choice: `usd`, `U_iso4217USD`, `USD`.
        if namespace == _ISO4217 and _CURRENCY.fullmatch(name):
            units[identity] = name
        elif namespace == _XBRLI and name == SHARES:
            units[identity] = SHARES
    return units


def _rounding(decimals: str | None) -> int | None:
    """Return the rounding a figure's `decimals` states, as a whole number of units."""
    if decimals is None:
        return None
    if decimals.strip() == "INF":
        return 1
    try:
        places = int(decimals)
    except ValueError:
        return None
    # A figure stated to the cent is rounded to whole units here, so it is
    # as exact as one stated in units.
    return 10 ** (-places) if places < 0 else 1


def read_instance(body: bytes, where: str) -> Instance:
    """Read the amounts, the numbers of shares and the cover page out of an instance.

    Args:
        body: The instance as saved.
        where: What to call the file in a message.

    Raises:
        SourceError: If the file is not XML.
    """
    root, by_prefix = _parse(body, where)
    prefixes: dict[str, str] = {}
    for prefix, namespace in by_prefix.items():
        if prefix:
            prefixes.setdefault(namespace, prefix)
    contexts = _contexts(root, by_prefix, prefixes)
    units = _units(root, by_prefix)

    cover: dict[str, str] = {}
    statements: dict[tuple[str, date | None, date, str, str | None], list[tuple[int, int | None]]]
    statements = {}
    rounded = too_large = 0
    # The figures are the root's children; a fact inside a tuple is not
    # read, and the statements of a report have none.
    for element in root:
        context = contexts.get(element.get("contextRef", ""))
        if context is None:
            continue
        namespace, name = _split(element.tag)
        tag = qualified(namespace, name, prefixes)
        text = (element.text or "").strip()
        unit_ref = element.get("unitRef")
        if unit_ref is None:
            # A text figure. Only the cover page's, for the company as a
            # whole, is wanted: its number at the SEC, its year end.
            if vocabulary(namespace) == _COVER and context.breakdown is None and text:
                cover.setdefault(tag, text)
            continue
        unit = units.get(unit_ref)
        if unit is None or element.get(_NIL) == "true" or not text:
            # Per share, a ratio, a count of something else; or a figure
            # tagged and left empty, which is not a statement of zero.
            continue
        try:
            amount = Decimal(text)
        except InvalidOperation:
            continue
        if not amount.is_finite():
            continue
        whole = amount.to_integral_value(rounding=ROUND_HALF_UP)
        if whole != amount:
            rounded += 1
        value = int(whole)
        if abs(value) > _LARGEST:
            too_large += 1
            continue
        key = (tag, context.start, context.end, unit, context.breakdown)
        statements.setdefault(key, []).append((value, _rounding(element.get("decimals"))))

    facts: list[Fact] = []
    twice: list[StatedTwice] = []
    for (tag, start, end, unit, breakdown), stated in statements.items():
        # The most exact statement is kept; a statement whose rounding is
        # not given counts as the least exact.
        finest = min(rounding if rounding is not None else _LARGEST for _, rounding in stated)
        exact = [
            (value, rounding)
            for value, rounding in stated
            if (rounding if rounding is not None else _LARGEST) == finest
        ]
        values = tuple(value for value, _ in exact)
        if len(set(values)) > 1:
            twice.append(StatedTwice(tag, start, end, unit, breakdown, values))
            continue
        value, rounding = exact[0]
        facts.append(Fact(tag, start, end, unit, value, rounding, breakdown))
    return Instance(
        facts=tuple(facts),
        cover=cover,
        entity=_entity(root),
        prefixes=prefixes,
        rounded=rounded,
        too_large=too_large,
        stated_twice=tuple(twice),
    )
