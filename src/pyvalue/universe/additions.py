"""Securities the author adds to the universe by hand (ADR 0039, ADR 0044).

The universe is what one fund holds. A company the author follows and the
fund does not hold is one row of a committed file,
``pyvalue/universe/decisions/added.csv``, and the load gives it a company and
an instrument as it does for a line of the fund. It gets no holding line,
because no fund holds it. The file is shipped inside the package, so an
installed copy builds the same universe.

This is the one decisions file that states a company's name and its
legal-entity identifier itself: there is no filing to take them from.

Author: Emre Tezel
"""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pyvalue.decision_file import read_decisions, read_packaged, valid_day, valid_isin
from pyvalue.identifiers import is_valid_lei
from pyvalue.universe.errors import UniverseError

# The component whose `decisions` folder holds the file.
_PACKAGE: str = "pyvalue.universe"

# The columns of the file, in order.
_HEADER: tuple[str, ...] = ("isin", "name", "lei", "decided_on", "evidence")


@dataclass(frozen=True, slots=True)
class Addition:
    """One decision: this security is part of the universe although no fund holds it.

    Attributes:
        isin: The security that is added.
        name: The name of the company that issued it, in the form it is
            stored: not empty, no surrounding spaces, single spaces between
            words. It is stored only when the security starts a new company;
            a company the fund already brought in keeps the fund's spelling.
        lei: The company's legal-entity identifier, or ``None`` when it has
            none.
        decided_on: The day the decision was taken.
        evidence: Why the security is added, and a source that ties the ISIN
            to the company and to the identifier.
    """

    isin: str
    name: str
    lei: str | None
    decided_on: date
    evidence: str


def _addition(row: list[str], where: str) -> Addition:
    """Turn one row of the file into an addition, or say what is wrong with it."""
    isin, name, lei, decided_on, evidence = row
    valid_isin(isin, where, UniverseError)
    # The name is stored as it stands, so it has to be in the stored form
    # already; an empty one would be refused by the table.
    if not name or name != " ".join(name.split()):
        raise UniverseError(
            f"{where}: the name must not be empty and must not carry stray spaces, got '{name}'"
        )
    # Only an empty cell says "this company has no identifier". Anything else
    # has to be one, check digits included: a cell of spaces or a placeholder
    # is a mistake, and the load joins companies on this value.
    if lei and not is_valid_lei(lei):
        raise UniverseError(f"{where}: '{lei}' is not a valid legal-entity identifier")
    # Adding a security is a decision someone must be able to retrace.
    if not evidence.strip():
        raise UniverseError(f"{where}: the evidence must be filled in")
    return Addition(
        isin=isin,
        name=name,
        lei=lei or None,
        decided_on=valid_day(decided_on, where, UniverseError),
        evidence=evidence,
    )


def read_additions(path: Path) -> tuple[Addition, ...]:
    """Read a file of securities that are added to the universe by hand.

    Args:
        path: A comma-separated file with the header
            ``isin,name,lei,decided_on,evidence``.

    Returns:
        The additions, in the order of the file.

    Raises:
        UniverseError: If the file cannot be read, its header is wrong, a row
            is invalid, or two rows are about the same security. The message
            names the row, counting the header as row 1.
    """
    return read_decisions(path, _HEADER, _addition, UniverseError)


def packaged_additions() -> tuple[Addition, ...]:
    """Read the additions shipped inside the installed package."""
    return read_packaged(_PACKAGE, "added.csv", read_additions)
