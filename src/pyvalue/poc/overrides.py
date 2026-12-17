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

Author: Emre Tezel
"""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from pyvalue.poc.errors import PocError
from pyvalue.poc.mapping import Reading, Term
from pyvalue.statements.figures import Figure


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
