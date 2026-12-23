"""The plain mapping: which tags a figure is read from (ADR 0068, ADR 0071).

``mapping.csv`` beside this reader holds one idea: a figure is read from one
tag, or is the sum of several, in an order of preference. Its columns:

- figure: one of pyvalue's figures (``pyvalue.statements.figures``).
- order: among a figure's ways of being read, which is tried first. Rows
  with one figure and one order are one way: their tags are added up.
- tag: the tag with its vocabulary, `us-gaap:Revenues`. A minus before it
  takes its amount away, as ``rows.csv`` writes a tag of the agent's row:
  `-us-gaap:InterestIncomeExpenseNet` reads "Interest income (expense),
  net" of -30 as a net interest expense of 30.
- at_least: how many of the way's tags a report must state for the sum to
  count. The current part of long-term debt and commercial paper are both
  short-term debt, and a company may print either or both: 1. Depreciation
  and the amortisation of intangibles are depreciation and amortisation only
  together: 2.

The file was seeded on 2026-12-17 from the rows the author reviewed for the
statements load (ADR 0056): the standard US rows of the figures the trial
loads. Since 2026-12-19 it leaves out as little as it can (ADR 0071): a tag
that states a figure at most companies is in the file also where it is wrong
at some, and what is wrong is for the check to raise and the agent to mend.
So the file holds tags the reviewed mapping reads only on a statement
(`LongTermDebt`, the restricted-cash total, the net-interest lines), and
wider income lines as interest income, which ADR 0056 keeps out. Where a
tag stands is not said here: the load reads every way from the lines of the
figure's own statement first (``load``).

Since 2026-12-20 it has a row for the 44th figure, the non-operating line,
which the debt-service gate reads where a company prints no interest line
(ADR 0076). The reviewed mapping of the statements load has none.

Since 2026-12-21 it has rows for the 45th figure, working capital added,
which gates 12 and 14 read for owner earnings (ADR 0085). The first way is
the total of the changes in operating assets and liabilities, where a
report tags one. The second adds up their lines: every standard
`IncreaseDecrease` tag that a census of the 407 US companies' reports found
under the operating cash-flow total, less twenty-one that the figure's
meaning leaves out (``working_capital.LEFT_OUT``). They are non-cash items
(deferred income taxes, the equity funds used during construction),
restricted cash and investments, investments and trading, lending and
borrowing, and a broker's receivables and payables. Costco tags its
deferred income taxes so among its adjustments, and the figure was 306
million too low with them. Each tag is signed the opposite of the weight a
report's own sum of operating cash flow gives it, so an asset's increase
adds and a liability's increase takes away. The reviewed mapping of the
statements load has none. Since 2026-12-22 the rows are the fallback: the
load reads the figure first from the lines the report's own sum of
operating cash flow adds, a company's own tags included (ADR 0086).

Since 2026-12-23 cost of revenue has five ways that add a benefit expense to
a cost-of-sales line (ADR 0102). A health insurer prints its medical costs
on one line and the cost of the drugs its pharmacy sells on another, and
both are wholly a cost of what it sells; the file read the second and
stopped, which gave UnitedHealth a gross margin of 89%. Each way names one
cost tag and the benefit tags that stand beside it in some report, and asks
for every one of them. A way of benefit tags alone would add a note's total
to the statement's own line, and one wide way would add a cost-of-sales
total to its part. A benefit expense with no cost line beside it is left to
the agent, as before.

Still not in the file:

- the two tags that state a debt total. A report states one in its debt
  note far more often than on its balance sheet, and a stated figure comes
  before a worked-out one, so the note's total took the place of the total
  the balance sheet's own lines give: in 2,336 of the 2,396 quarterly
  reports that state one. Tried on 2026-12-19 and taken out again
  (ADR 0071);

- a company's own tags, and a line a report gives only by a breakdown: a
  row holds for every company, and cannot name a part of one. A row of the
  agent does (``overrides``);
- the reviewed mapping's sign rows and its row of a line beside another
  (ADR 0062): the first is one company's typing error, the second needs the
  report's own sums, which the plain load does not read;
- the figures no gate of the screen reads.

A company's own tag is matched by its name, whatever prefix a report gives
it: a company's prefix can change over the years (``tag_key``).

Author: Emre Tezel
"""

from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from pyvalue.csv_file import read_csv
from pyvalue.poc.errors import PocError
from pyvalue.statements.decisions.mapping import own_name
from pyvalue.statements.figures import SHARE_COUNTS, Figure

_HEADER: tuple[str, ...] = ("figure", "order", "tag", "at_least")

# What stands before a tag whose amount is taken away.
_TAKEN_AWAY: str = "-"

# How a company's own tag is written once its prefix is taken away.
_OWN: str = "own:"


def tag_key(tag: str) -> str:
    """Return what a tag is matched by: itself, or for a company's own tag its name.

    `us-gaap:Revenues` is itself in every report. `fb:CostOfRevenue` and
    `meta:CostOfRevenue` are one tag of one company, and both give
    `own:CostOfRevenue`.
    """
    name = own_name(tag)
    return tag if name is None else _OWN + name


def breakdown_key(breakdown: str) -> str:
    """Return what a breakdown is matched by: each of its names as ``tag_key`` gives it.

    A breakdown names an axis and a member, `srt:ProductOrServiceAxis=
    us-gaap:ProductMember`, or several joined by `|`. A company's own axis
    or member is matched by its name, whatever prefix a report gives it, as
    its own tags are. A member that is a value and no name, such as a year,
    is itself.
    """

    def key(name: str) -> str:
        return tag_key(name) if ":" in name else name

    return "|".join(
        sorted(
            f"{key(axis)}={key(member)}"
            for axis, _, member in (each.partition("=") for each in breakdown.split("|"))
        )
    )


@dataclass(frozen=True, slots=True)
class Term:
    """One tag of a way to read a figure.

    Attributes:
        tag: The tag, as a report writes it.
        weight: 1 where its amount is added, -1 where it is taken away.
        breakdown: The part of the company the tag is read for, where a
            report gives the line only by a breakdown: by product, by
            business (ADR 0070). Written as a report's data file gives it,
            `srt:ProductOrServiceAxis=us-gaap:ProductMember`. None for the
            company as a whole, which is what the plain mapping reads.
    """

    tag: str
    weight: int
    breakdown: str | None = None

    @property
    def written(self) -> str:
        """The tag with its part, as a file and a message write it: `us-gaap:X[axis=member]`."""
        return self.tag if self.breakdown is None else f"{self.tag}[{self.breakdown}]"


@dataclass(frozen=True, slots=True)
class Reading:
    """One way to read a figure: one tag, or several added up.

    Attributes:
        terms: The tags, each with its weight.
        at_least: How many of them a report must state for the sum to count.
    """

    terms: tuple[Term, ...]
    at_least: int = 1


# A figure's ways of being read, the first to try first.
type PlainMapping = Mapping[Figure, tuple[Reading, ...]]


def _whole(text: str, where: str, column: str) -> int:
    """Read a whole number of a cell."""
    try:
        return int(text)
    except ValueError:
        raise PocError(f"{where}: {column} must be a whole number") from None


def read_plain_mapping(path: Path) -> PlainMapping:
    """Read a plain mapping file.

    Raises:
        PocError: If the file cannot be read, a row is not valid, a tag is
            named twice in one way, or a way asks for more tags than it has.
    """
    ways: dict[Figure, dict[int, list[Term]]] = {}
    needed: dict[tuple[Figure, int], int] = {}
    for where, cells in read_csv(path, _HEADER, PocError, "the plain mapping"):
        name, order_text, written, at_least_text = (cell.strip() for cell in cells)
        try:
            figure = Figure(name)
        except ValueError:
            raise PocError(f"{where}: '{name}' is not a figure") from None
        if figure in SHARE_COUNTS:
            raise PocError(f"{where}: a share count is not read by the trial")
        order = _whole(order_text, where, "order")
        at_least = _whole(at_least_text, where, "at_least")
        if order < 1 or at_least < 1:
            raise PocError(f"{where}: order and at_least must be at least 1")
        # A tag is added; with a minus before it, it is taken away.
        weight = -1 if written.startswith(_TAKEN_AWAY) else 1
        tag = written.removeprefix(_TAKEN_AWAY)
        # A vocabulary begins with a letter: a plus, or a second minus, is no tag.
        if ":" not in tag or not tag[0].isalpha():
            raise PocError(f"{where}: '{written}' is not a tag with its vocabulary")
        terms = ways.setdefault(figure, {}).setdefault(order, [])
        if any(tag_key(each.tag) == tag_key(tag) for each in terms):
            raise PocError(f"{where}: {tag} is named twice in one way of reading {name}")
        terms.append(Term(tag, weight))
        # The rows of one way say the same number; the largest is taken, so
        # that a way is never looser than one of its rows asks.
        needed[(figure, order)] = max(needed.get((figure, order), 1), at_least)
    for (figure, order), at_least in needed.items():
        if at_least > len(ways[figure][order]):
            raise PocError(
                f"{path}: way {order} of {figure.value} asks for {at_least} tags and names "
                f"{len(ways[figure][order])}"
            )
    return {
        figure: tuple(
            Reading(tuple(by_order[order]), needed[(figure, order)]) for order in sorted(by_order)
        )
        for figure, by_order in ways.items()
    }


def packaged_plain_mapping() -> PlainMapping:
    """Read the plain mapping shipped beside this reader."""
    packaged = resources.files(__name__).joinpath("mapping.csv")
    # as_file gives a real file even if the package were installed zipped.
    with resources.as_file(packaged) as path:
        return read_plain_mapping(path)
