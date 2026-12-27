"""The agent's rows: how one company's figure is read differently (ADR 0068).

A row is the agent's answer to a case, and the only thing it can change. It
names lines of the company's own filings and holds no amount: code computes
every amount from the tagged data, so the agent can choose a wrong line and
cannot invent a number.

There are six kinds, three of which read the figure from tags:

- ``read_all``: the figure is the tags the row names together, each added or
  taken away: revenue less its cost lines, the parts of a breakdown. It
  counts in a report only where the report states every one of them, so
  that a line left out never gives a smaller sum without a word: the figure
  is then absent there, which a check sees (ADR 0070).
- ``read_as``: the figure is whichever of the tags a report states, added
  up: lines a company prints apart and that are each whole by themselves,
  such as commercial paper and the current part of long-term debt. One tag
  alone is such a row, and one tag with weight -1 is a sign the company
  types reversed.

  In both, a company's own tag is named like any other, and a tag may be
  named for a part of the company, where a report gives the line only by a
  breakdown: cost of equipment by product. A row that names a part counts
  only where every one of its tags is stated, whichever of the two it is.
- ``read_any``: as ``read_as``, and for a part of the company too: the
  figure is whichever of the tags a report states, added up, also where a
  tag is named for a part. It is the second trial's (ADR 0140), whose agent
  names every spelling a company has given a part in one row; a report
  states its own spelling and no other, so a row that needed them all would
  read nothing. A period is read from the reports that state the most of
  the row's tags for it, and of those from the newest: a later report
  states an earlier day again with fewer lines (``load``). No answer of the
  first trial can give it.
- ``not_printed``: the company states no such line, and the figure has no
  amount. A cost-of-revenue tag on a line labelled "Cost of equipment" is
  taken out this way.
- ``as_loaded``: the agent looked, and the figure is right as the plain
  mapping reads it. The row changes no amount. It is kept so that a doubt
  the check raised, such as a figure read from a note, is not raised again.
- ``quarters_missing``: no report gives the figure for one of the quarters
  the newest twelve months are made of, so they cannot be formed: an airline
  prints the changes of its working capital line by line once a year, and
  one net line in each quarterly report. The row changes no amount either.
  It settles that the twelve months are absent, and the screen reads the
  newest fiscal year in their place (ADR 0092). It names the last day of
  the newest period it was given for, so that the question is asked again
  when a later report moves that day on.

A row holds for the periods that end inside its days, or for every period
where it names none. The first two kinds stand in the plain mapping's place
for their figure, for those periods and that company only.

The rows that code kept are in ``rows.csv`` under ``data/poc/``, each with
the case it answers, the model that wrote it, the day, and the label and the
report it rests on. The load reads that file and asks nobody, so the same
files give the same figures (ADR 0049). The file is sorted, and the tags of a
row are written with their sign: `+us-gaap:Depreciation +alph:Amortization`.
A tag read for a part carries the part in square brackets:
`+us-gaap:CostOfGoodsAndServicesSold[srt:ProductOrServiceAxis=us-gaap:ProductMember]`.

Author: Emre Tezel
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

from pyvalue.csv_file import read_csv, write_csv
from pyvalue.poc.errors import PocError
from pyvalue.poc.mapping import Reading, Term
from pyvalue.poc.working_capital import is_left_out, is_lending, is_one_line
from pyvalue.statements.figures import STATEMENT_FIGURES, Figure

# The file of the rows code kept, under the trial's folder.
ROWS_FILE: str = "rows.csv"

_HEADER: tuple[str, ...] = (
    "company",
    "number",
    "figure",
    "kind",
    "tags",
    "since",
    "until",
    "case",
    "decided_by",
    "decided_on",
    "label",
    "filing",
    "reason",
)


# One tag of a row as the file writes it: its sign, the tag, and in square
# brackets the part of the company it is read for, where it names one.
_WRITTEN_TAG: re.Pattern[str] = re.compile(r"([+-])([^\s\[\]]+:[^\s\[\]]+)(?:\[([^\s\[\]]+)\])?")

# A part of the company as a row may name it: an axis and a member, or
# several joined by `|`, with no space and no bracket, which the file could
# not write.
_PART: re.Pattern[str] = re.compile(r"[^\s\[\]|=]+=[^\s\[\]|=]+(?:\|[^\s\[\]|=]+=[^\s\[\]|=]+)*")


class RowKind(StrEnum):
    """What a row of the agent says."""

    READ_AS = "read_as"
    READ_ALL = "read_all"
    READ_ANY = "read_any"
    NOT_PRINTED = "not_printed"
    AS_LOADED = "as_loaded"
    QUARTERS_MISSING = "quarters_missing"


# The kinds that read the figure from tags.
_READS: frozenset[RowKind] = frozenset({RowKind.READ_AS, RowKind.READ_ALL, RowKind.READ_ANY})

# The kinds an answer of the first trial may give, in the order its form
# lists them. ``read_any`` is the second trial's alone (ADR 0140): the first
# trial's rows are kept as they were decided.
FIRST_TRIAL_KINDS: tuple[RowKind, ...] = tuple(
    kind for kind in RowKind if kind is not RowKind.READ_ANY
)

# The kinds that change no amount: they settle a question the check raised,
# and the plain mapping goes on reading the figure.
_SETTLES_ONLY: frozenset[RowKind] = frozenset({RowKind.AS_LOADED, RowKind.QUARTERS_MISSING})


@dataclass(frozen=True, slots=True)
class AgentRow:
    """One row of the agent, for one company's figure.

    Attributes:
        figure: The figure it is about.
        kind: What it says.
        terms: For ``read_as``, the tags the figure is read from, each with
            its weight; none for the other kinds.
        since: The first day a period may end on for the row to hold; None
            from the first period.
        until: The last such day; None to the newest period.
    """

    figure: Figure
    kind: RowKind
    terms: tuple[Term, ...] = ()
    since: date | None = None
    until: date | None = None

    def __post_init__(self) -> None:
        """Refuse a row whose tags do not go with its kind, or whose days are out of order."""
        if (self.kind in _READS) != bool(self.terms):
            raise PocError(
                f"a row of {self.figure.value}: only a row that reads the figure from tags "
                "names tags, and it names at least one"
            )
        if self.since is not None and self.until is not None and self.since > self.until:
            raise PocError(f"a row of {self.figure.value}: its first day is after its last")
        # Without a last day the row would hold for every later period too,
        # and a twelve months that a new tag breaks a year on would never be
        # asked about (ADR 0092).
        if self.kind is RowKind.QUARTERS_MISSING and self.until is None:
            raise PocError(
                f"a row of {self.figure.value}: a row that says quarters are missing names in "
                "'until' the last day of the newest period it holds for"
            )
        for term in self.terms:
            if term.breakdown is not None and _PART.fullmatch(term.breakdown) is None:
                raise PocError(
                    f"a row of {self.figure.value}: '{term.breakdown}' is not a part as a tool "
                    "shows one, such as srt:ProductOrServiceAxis=us-gaap:ProductMember"
                )

    @property
    def changes_reading(self) -> bool:
        """Whether the row stands in the plain mapping's place for its figure."""
        return self.kind not in _SETTLES_ONLY

    def covers(self, last_day: date) -> bool:
        """Say whether the row holds for a period that ends on a day."""
        return (self.since is None or self.since <= last_day) and (
            self.until is None or last_day <= self.until
        )

    @property
    def reading(self) -> Reading:
        """A row that reads its figure from tags, as a way to read the figure.

        ``read_all``, and a ``read_as`` row that names a part of the
        company, counts in a report only where the report states every one
        of its tags. ``read_as`` adds whichever of its tags a report states,
        and ``read_any`` does so for a part as well (ADR 0140). The two ways
        are what the plain mapping tells apart for each of its ways by how
        many tags a report must state.
        """
        every = self.kind is RowKind.READ_ALL or (
            self.kind is RowKind.READ_AS and any(term.breakdown is not None for term in self.terms)
        )
        terms = self.counted_terms
        return Reading(terms, len(terms) if every else 1)

    @property
    def counted_terms(self) -> tuple[Term, ...]:
        """The terms of the row that the figure's meaning lets count.

        A row for working capital added never counts a line the meaning
        leaves out (ADR 0123): the author took income taxes out of the
        figure after hundreds of rows had been kept that name a tax line,
        and a row is the agent's reading of the page under the meaning of
        its day. Passing the term over keeps every other line of the row.
        A row that names nothing else is left as it is, for the check to
        raise.
        """
        if self.figure is not Figure.WORKING_CAPITAL_ADDED:
            return self.terms
        kept = tuple(
            term for term in self.terms if not is_left_out(term.tag) or self.takes_out(term)
        )
        return kept or self.terms

    def takes_out(self, term: Term) -> bool:
        """Say whether a term of the row takes lending out of one line that holds it (ADR 0128).

        General Motors prints one line for every change in its working
        capital, and its note gives the wholesale receivables it lends its
        dealers as a part. A row that names such a line and the lending
        beside it reads the line less the lending: there the lending's term
        is kept, where everywhere else a line the meaning leaves out is
        passed over.

        The row has to read the one line and nothing else that counts. HP's
        row names seven lines of its section, a remainder under the tag of
        such a line among them, and "Net investment in leases": that is
        lending printed as a line of its own, and is passed over (ADR 0135).
        """
        if not is_lending(term.tag):
            return False
        counted = [each for each in self.terms if not is_left_out(each.tag)]
        return bool(counted) and all(is_one_line(each.tag) for each in counted)

    @property
    def takes_a_tag_away(self) -> bool:
        """Whether a ``read_as`` row adds some tags and takes others away.

        Such a row is a difference, and a difference with one of its lines
        missing is no figure: revenue less one cost line of three is not a
        gross profit (``tests/regression/test_poc_row_partial_sum.py``). An
        answer has to give it as ``read_all`` (``accept``). One tag taken
        away alone is a sign turned, and is no difference.
        """
        return self.kind is RowKind.READ_AS and len({term.weight for term in self.terms}) > 1


@dataclass(frozen=True, slots=True)
class StoredRow:
    """A row of the agent as the file keeps it: the row, and who decided it on what.

    Attributes:
        company: The company's name.
        number: The SEC's number of the company.
        row: The row.
        case: The case it answers (``Case.key``).
        decided_by: Who wrote it: the model's name, or `author` for a person.
        decided_on: The day it was kept.
        label: The words the company prints for the line the answer rests on.
        filing: The SEC's number of the report those words are in.
        reason: Why, in the writer's words.
    """

    company: str
    number: str
    row: AgentRow
    case: str
    decided_by: str
    decided_on: date
    label: str
    filing: str
    reason: str


def tags_text(terms: Sequence[Term]) -> str:
    """Write a row's tags with their signs: `+us-gaap:Depreciation -alph:Recoveries`.

    A tag read for a part of the company carries the part in square
    brackets: `+us-gaap:CostOfRevenue[srt:ProductOrServiceAxis=us-gaap:ProductMember]`.
    """
    return " ".join(("+" if term.weight > 0 else "-") + term.written for term in terms)


def tags_read(text: str, where: str) -> tuple[Term, ...]:
    """Read a row's tags back from their text.

    Raises:
        PocError: If a tag has no sign or no vocabulary.
    """
    terms: list[Term] = []
    for word in text.split():
        read = _WRITTEN_TAG.fullmatch(word)
        if read is None:
            raise PocError(f"{where}: '{word}' is not a tag with its sign, as in +us-gaap:Revenues")
        sign, tag, part = read.groups()
        terms.append(Term(tag, 1 if sign == "+" else -1, part))
    return tuple(terms)


def _day(text: str, where: str, column: str) -> date | None:
    """Read a day of a cell; None for an empty one."""
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise PocError(f"{where}: {column} must be a day written as 2026-12-17") from None


def read_rows(path: Path) -> tuple[StoredRow, ...]:
    """Read the file of the agent's rows; none where there is no file yet.

    Raises:
        PocError: If the file cannot be read, or a row of it is not valid.
    """
    if not path.is_file():
        return ()
    stored: list[StoredRow] = []
    for where, cells in read_csv(path, _HEADER, PocError, "the agent's rows"):
        (company, number, figure, kind, tags, since, until, case, by, on, label, filing, reason) = (
            cell.strip() for cell in cells
        )
        try:
            row = AgentRow(
                Figure(figure),
                RowKind(kind),
                tags_read(tags, where),
                _day(since, where, "since"),
                _day(until, where, "until"),
            )
        except ValueError:
            raise PocError(
                f"{where}: '{figure}' or '{kind}' is not a figure or a kind of row"
            ) from None
        if row.figure not in STATEMENT_FIGURES:
            raise PocError(f"{where}: a share count is not read by the trial")
        decided_on = _day(on, where, "decided_on")
        if decided_on is None or not number or not case or not by:
            raise PocError(f"{where}: a row names its company, its case, who decided it and when")
        stored.append(StoredRow(company, number, row, case, by, decided_on, label, filing, reason))
    return tuple(stored)


def write_rows(path: Path, stored: Iterable[StoredRow]) -> None:
    """Write the file of the agent's rows, replacing what was there.

    The rows keep the order they are given in: where two rows of a figure
    hold for one period, the later one is read (``load``).

    Raises:
        PocError: If the file cannot be written.
    """
    write_csv(
        path,
        _HEADER,
        [
            (
                each.company,
                each.number,
                each.row.figure.value,
                each.row.kind.value,
                tags_text(each.row.terms),
                "" if each.row.since is None else each.row.since.isoformat(),
                "" if each.row.until is None else each.row.until.isoformat(),
                each.case,
                each.decided_by,
                each.decided_on.isoformat(),
                each.label,
                each.filing,
                each.reason,
            )
            for each in stored
        ],
        PocError,
    )


def rows_of(stored: Iterable[StoredRow], number: str) -> tuple[AgentRow, ...]:
    """Return the rows of one company, by the SEC's number, in the order of the file."""
    return tuple(each.row for each in stored if each.number == number)


def says(rows: Sequence[AgentRow], figure: Figure, last_day: date, *kinds: RowKind) -> bool:
    """Say whether a row of the agent, of one of some kinds, holds for a figure and a day.

    The check asks it of a doubt the agent has settled, and the scorecard of
    a debt the agent has answered is not printed (ADR 0079).
    """
    return any(row.figure is figure and row.kind in kinds and row.covers(last_day) for row in rows)
