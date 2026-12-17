"""The agent's rows: how one company's figure is read differently (ADR 0068).

A row is the agent's answer to a case, and the only thing it can change. It
names lines of the company's own filings and holds no amount: code computes
every amount from the tagged data, so the agent can choose a wrong line and
cannot invent a number.

There are three kinds:

- ``read_as``: the figure is the sum of the tags a report states, each added
  or taken away. One tag with weight -1 is a sign the company types
  reversed; several are parts; a company's own tag is named like any other.
- ``not_printed``: the company states no such line, and the figure has no
  amount. A cost-of-revenue tag on a line labelled "Cost of equipment" is
  taken out this way.
- ``as_loaded``: the agent looked, and the figure is right as the plain
  mapping reads it. The row changes no amount. It is kept so that a doubt
  the check raised, such as a figure read from a note, is not raised again.

A row holds for the periods that end inside its days, or for every period
where it names none. The first two kinds stand in the plain mapping's place
for their figure, for those periods and that company only.

The rows that code kept are in ``rows.csv`` under ``data/poc/``, each with
the case it answers, the model that wrote it, the day, and the label and the
report it rests on. The load reads that file and asks nobody, so the same
files give the same figures (ADR 0049). The file is sorted, and the tags of a
row are written with their sign: `+us-gaap:Depreciation +alph:Amortization`.

Author: Emre Tezel
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

from pyvalue.csv_file import read_csv, write_csv
from pyvalue.poc.errors import PocError
from pyvalue.poc.mapping import Reading, Term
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


class RowKind(StrEnum):
    """What a row of the agent says."""

    READ_AS = "read_as"
    NOT_PRINTED = "not_printed"
    AS_LOADED = "as_loaded"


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
        if (self.kind is RowKind.READ_AS) != bool(self.terms):
            raise PocError(
                f"a row of {self.figure.value}: only a row that reads the figure from tags "
                "names tags, and it names at least one"
            )
        if self.since is not None and self.until is not None and self.since > self.until:
            raise PocError(f"a row of {self.figure.value}: its first day is after its last")

    @property
    def changes_reading(self) -> bool:
        """Whether the row stands in the plain mapping's place for its figure."""
        return self.kind is not RowKind.AS_LOADED

    def covers(self, last_day: date) -> bool:
        """Say whether the row holds for a period that ends on a day."""
        return (self.since is None or self.since <= last_day) and (
            self.until is None or last_day <= self.until
        )

    @property
    def reading(self) -> Reading:
        """A ``read_as`` row as a way to read its figure: the sum of the tags a report states."""
        return Reading(self.terms, 1)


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
    """Write a row's tags with their signs: `+us-gaap:Depreciation -alph:Recoveries`."""
    return " ".join(("+" if term.weight > 0 else "-") + term.tag for term in terms)


def tags_read(text: str, where: str) -> tuple[Term, ...]:
    """Read a row's tags back from their text.

    Raises:
        PocError: If a tag has no sign or no vocabulary.
    """
    terms: list[Term] = []
    for word in text.split():
        if word[0] not in "+-" or ":" not in word[1:]:
            raise PocError(f"{where}: '{word}' is not a tag with its sign, as in +us-gaap:Revenues")
        terms.append(Term(word[1:], 1 if word[0] == "+" else -1))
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
