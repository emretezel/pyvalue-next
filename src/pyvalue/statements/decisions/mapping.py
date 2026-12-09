"""The mapping file: which tag states which figure (ADR 0049, ADR 0055 to ADR 0057, ADR 0062).

A committed file, ``mapping.csv`` beside this reader, that the author reviews
like a decisions file. One row names a tag and the figure it states, or the
figure it is a part of, in an order of preference. Besides reading the file,
this module gives the rows that apply to one company, in the order the load
reads them (``company_mapping``): the standard rows and its own, without a
standard row that says a tag states a figure where the company's own row
makes that tag a part of it (ADR 0057). Its columns:

- tag: the tag with its vocabulary, `us-gaap:Revenues`. A company's own tag
  with any prefix: it is matched by its name and the company.
- figure: one of the 43 figures (``pyvalue.statements.figures``).
- kind: `states`, the tag states the figure; `part`, it is a part of it;
  `beside`, it is added to the figure a tag states where one sum of the
  report adds both lines (ADR 0062).
- order: among a figure's rows, which is read first. Parts with one order
  form one group, added together.
- at_least: for a group of parts, how many must be shown for their sum to
  count. Empty means 1.
- direction: `same`, or `opposite` where the tag's sign is the figure's
  reverse. Empty means `same`.
- company: empty for a standard tag; `SEC:` and the company's number for a
  company's own tag, or its sign row.
- sign: empty, or `negative_is_error`: a negative under this company's tag
  is a sign typed wrong.
- shown: empty, or `on_statement`: the row counts only where the figure's own
  statement shows the line, the balance sheet for a balance (ADR 0056). The
  rows of net interest expense carry it: in a note the tag is often another
  interest line (ADR 0060).
- note: what kind of line it is, where that matters.
- date: when the row was added.
- evidence: why. The census count for a standard row; the filing and its
  printed label for a company's row.

Author: Emre Tezel
"""

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

from pyvalue.csv_file import read_csv
from pyvalue.decision_file import read_packaged, valid_day
from pyvalue.statements.errors import StatementsError
from pyvalue.statements.figures import NEVER_NEGATIVE, STATEMENT_FIGURES, Figure

# The columns of the file, in order.
_HEADER: tuple[str, ...] = (
    "tag",
    "figure",
    "kind",
    "order",
    "at_least",
    "direction",
    "company",
    "sign",
    "shown",
    "note",
    "date",
    "evidence",
)

# The standard vocabularies, as ``pyvalue.sources.xbrl`` names them. A tag of
# any other vocabulary is a company's own, and needs a company.
STANDARD_VOCABULARIES: frozenset[str] = frozenset({"us-gaap", "ifrs-full", "dei", "srt"})

# A tag: a vocabulary, a colon and a name.
_TAG: re.Pattern[str] = re.compile(r"[A-Za-z][\w.-]*:[A-Za-z_][\w.-]*")

# A company as the mapping names it: the source and its identifier.
_COMPANY: re.Pattern[str] = re.compile(r"SEC:[0-9]{10}")


class Kind(StrEnum):
    """Whether a tag states a figure, is a part of it, or is added beside the tag that states it.

    A part counts where no tag states the figure: depreciation and the
    amortization of intangibles, added up. A line beside counts where a tag
    does state it, and the report's own sum adds the line to the same total
    as that tag: the amortization of intangibles a cash-flow statement shows
    under "depreciation and amortization" (ADR 0062).
    """

    STATES = "states"
    PART = "part"
    BESIDE = "beside"


class Direction(StrEnum):
    """Whether a tag's sign is the figure's, or its reverse."""

    SAME = "same"
    OPPOSITE = "opposite"


class Sign(StrEnum):
    """What a sign row says (ADR 0049)."""

    NEGATIVE_IS_ERROR = "negative_is_error"


class Shown(StrEnum):
    """Where a row's tag counts (ADR 0056).

    A tag can mean one thing on a statement and another in a note: US
    `LongTermDebt` is the long-term debt line on a balance sheet, and long-term
    debt with its current part in a debt note.
    """

    ON_STATEMENT = "on_statement"


@dataclass(frozen=True, slots=True)
class MappingRow:
    """One row of the mapping file.

    Attributes:
        tag: The tag, `us-gaap:Revenues`.
        figure: The figure it states, or is a part of.
        kind: Whether it states the figure, is a part of it, or is added
            beside the tag that states it.
        order: Its place among the rows of its figure.
        at_least: For a part, how many parts of its group must be shown.
        direction: Whether the tag's sign is the figure's or its reverse.
        company: The company a row of its own is for, `SEC:0000320193`;
            None for a standard row.
        sign: What a sign row says; None for any other row.
        shown: Where the tag counts; None for anywhere the report states it.
        note: What kind of line it is, where that matters.
        decided_on: When the row was added.
        evidence: Why.
    """

    tag: str
    figure: Figure
    kind: Kind
    order: int
    at_least: int
    direction: Direction
    company: str | None
    sign: Sign | None
    shown: Shown | None
    note: str
    decided_on: date
    evidence: str

    @property
    def vocabulary(self) -> str:
        """The vocabulary of the tag: `us-gaap`, or a company's own prefix."""
        return self.tag.partition(":")[0]

    @property
    def name(self) -> str:
        """The tag's name without its vocabulary."""
        return self.tag.partition(":")[2]

    @property
    def is_own_tag(self) -> bool:
        """Whether the tag is a company's own, matched by its name alone."""
        return own_name(self.tag) is not None

    def as_figure(self, amount: int) -> int:
        """An amount of the tag in the figure's sign: turned where the tag's is its reverse."""
        return -amount if self.direction is Direction.OPPOSITE else amount


def _number(text: str, where: str, column: str, default: int) -> int:
    """Read a whole number of at least one, or take the default for an empty cell."""
    if not text:
        return default
    if not text.isdigit() or int(text) < 1:
        raise StatementsError(f"{where}: {column} must be a whole number of at least 1")
    return int(text)


def _enum[E: StrEnum](kind: type[E], text: str, where: str, column: str) -> E:
    """Read a word that must be one of an enumeration's values."""
    try:
        return kind(text)
    except ValueError:
        allowed = ", ".join(each.value for each in kind)
        raise StatementsError(f"{where}: {column} must be one of {allowed}") from None


def _row(where: str, cells: list[str]) -> MappingRow:
    """Read and check one row."""
    tag, figure, kind, order, at_least, direction, company, sign, shown, note, day, evidence = (
        cell.strip() for cell in cells
    )
    if not _TAG.fullmatch(tag):
        raise StatementsError(f"{where}: '{tag}' is not a tag with its vocabulary")
    if company and not _COMPANY.fullmatch(company):
        raise StatementsError(f"{where}: a company is written SEC: and its ten-digit number")
    row = MappingRow(
        tag=tag,
        figure=_enum(Figure, figure, where, "figure"),
        kind=_enum(Kind, kind, where, "kind"),
        order=_number(order, where, "order", 0),
        at_least=_number(at_least, where, "at_least", 1),
        direction=_enum(Direction, direction or Direction.SAME.value, where, "direction"),
        company=company or None,
        sign=_enum(Sign, sign, where, "sign") if sign else None,
        shown=_enum(Shown, shown, where, "shown") if shown else None,
        note=note,
        decided_on=valid_day(day, where, StatementsError),
        evidence=evidence,
    )
    if row.order == 0:
        raise StatementsError(f"{where}: order is required")
    if not evidence:
        raise StatementsError(f"{where}: every row says why it is there")
    if row.is_own_tag and row.company is None:
        raise StatementsError(f"{where}: a company's own tag needs the company it is for")
    if row.sign is not None and (row.company is None or row.figure not in NEVER_NEGATIVE):
        # A sign row is for one company, and only for a figure that cannot be
        # negative by its meaning (ADR 0049).
        raise StatementsError(
            f"{where}: a sign row needs a company and a figure that cannot be negative"
        )
    if row.shown is not None and row.figure not in STATEMENT_FIGURES:
        raise StatementsError(f"{where}: a share count is on no statement, so shown stays empty")
    if row.kind is not Kind.PART and row.at_least != 1:
        raise StatementsError(f"{where}: at_least is for parts only")
    return row


def read_mapping(path: Path) -> tuple[MappingRow, ...]:
    """Read a mapping file.

    Raises:
        StatementsError: If the file cannot be read, a row is not valid, or
            two rows name one tag for one figure, one company and one order.
    """
    rows = tuple(
        _row(where, cells)
        for where, cells in read_csv(path, _HEADER, StatementsError, "the mapping file")
    )
    # A part may stand in two groups of a figure, such as amortization beside
    # either kind of depreciation; within one order a tag is named once.
    seen: set[tuple[str, Figure, str | None, int]] = set()
    for row in rows:
        key = (row.tag, row.figure, row.company, row.order)
        if key in seen:
            raise StatementsError(
                f"{path}: {row.tag} is mapped to {row.figure.value} twice in one order"
            )
        seen.add(key)
    return rows


def packaged_mapping() -> tuple[MappingRow, ...]:
    """Read the mapping file shipped beside this reader."""
    return read_packaged(__name__, read_mapping)


def own_name(tag: str) -> str | None:
    """The name of a company's own tag, which rows match it by; None for a standard tag."""
    vocabulary, _, name = tag.partition(":")
    return None if vocabulary in STANDARD_VOCABULARIES else name


@dataclass(frozen=True, slots=True)
class CompanyMapping:
    """The rows of the mapping file that apply to one company, as the load reads them.

    Attributes:
        states: For each figure, the rows of tags that state it, in order.
        parts: For each figure, the groups of parts, in order.
        beside: For each figure, the rows of tags added beside the one that
            states it, in order.
        sign_errors: The tags, or a company's own tags' names, under which
            the company typed a negative sign wrong.
        tags: The standard tags the rows name.
        own_names: The names of the company's own tags the rows name.
    """

    states: Mapping[Figure, tuple[MappingRow, ...]]
    parts: Mapping[Figure, tuple[tuple[MappingRow, ...], ...]]
    beside: Mapping[Figure, tuple[MappingRow, ...]]
    sign_errors: frozenset[str]
    tags: frozenset[str]
    own_names: frozenset[str]

    def places(self, tag: str) -> bool:
        """Say whether a row of the mapping names a tag of a report."""
        own = own_name(tag)
        return own in self.own_names if own is not None else tag in self.tags

    def typed_wrong(self, tag: str) -> bool:
        """Say whether a sign row says the company typed a negative under a tag by mistake."""
        own = own_name(tag)
        return (own if own is not None else tag) in self.sign_errors


def company_mapping(rows: Sequence[MappingRow], numbers: Iterable[str]) -> CompanyMapping:
    """Return the rows that apply to a company: the standard ones and its own.

    A standard row that says a tag states a figure does not apply where the
    company's own row makes that tag a part of the figure (ADR 0057).

    Args:
        rows: Every row of the mapping file.
        numbers: The company's numbers at the SEC.
    """
    names = {f"SEC:{number}" for number in numbers}
    own = tuple(row for row in rows if row.company in names)
    # A row's kind says what a tag means, and the company's own row knows it
    # better than the standard one. Edison International puts the income left
    # to common shareholders under the standard tag of the parent's share,
    # and its rows add its own preferred dividends back to it: read as the
    # figure by itself, the tag would come before that sum (ADR 0055, rule
    # 15) and leave the dividends out. A standard part row for the same tag
    # stays: a part may stand in two groups.
    made_parts = {(row.tag, row.figure) for row in own if row.kind is Kind.PART}
    standard = tuple(
        row
        for row in rows
        if row.company is None
        and not (row.kind is Kind.STATES and (row.tag, row.figure) in made_parts)
    )
    applying = (*standard, *own)
    states: dict[Figure, list[MappingRow]] = {}
    groups: dict[Figure, dict[int, list[MappingRow]]] = {}
    beside: dict[Figure, list[MappingRow]] = {}
    # A company's sign row names a standard tag again, in the standard row's
    # place: the tag is placed once, or a part would be added twice. The
    # company's row comes first, so it is the one placed.
    placed: set[tuple[str, Figure, Kind, int]] = set()
    for row in sorted(applying, key=lambda each: (each.order, each.company is None, each.tag)):
        key = (row.tag, row.figure, row.kind, row.order)
        if key in placed:
            continue
        placed.add(key)
        if row.kind is Kind.STATES:
            states.setdefault(row.figure, []).append(row)
        elif row.kind is Kind.PART:
            groups.setdefault(row.figure, {}).setdefault(row.order, []).append(row)
        else:
            beside.setdefault(row.figure, []).append(row)
    return CompanyMapping(
        states={figure: tuple(found) for figure, found in states.items()},
        parts={
            figure: tuple(tuple(group[order]) for order in sorted(group))
            for figure, group in groups.items()
        },
        beside={figure: tuple(found) for figure, found in beside.items()},
        sign_errors=frozenset(
            row.name if row.is_own_tag else row.tag
            for row in applying
            if row.sign is Sign.NEGATIVE_IS_ERROR
        ),
        tags=frozenset(row.tag for row in applying if not row.is_own_tag),
        own_names=frozenset(row.name for row in applying if row.is_own_tag),
    )
