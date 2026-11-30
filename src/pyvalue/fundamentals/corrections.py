"""The corrections file: single cases the rules cannot fix, decided one by one (ADR 0036).

The rules of ADR 0035 fix the provider's patterns for every company at once.
What is left is read in each company's own reports (step 3 of ADR 0033), and
each fix that the author approves is one row of a committed file,
``pyvalue/fundamentals/decisions/correction.csv``: in this security's payload,
on this statement, date and length, set this figure, empty it, leave the row
out, or keep a row a check leaves out. The file is shipped inside the
package, so an installed copy stores the same rows. It is keyed by ISIN,
because database ids change when the database is rebuilt.

A row names a stored row the way the tables and the findings report do, and
carries the value it replaces. Whether that is still what the load reads is
decided when the row is applied, not here: a file has no constraints of its
own, so this module checks every row on its own and against the others, and
nothing about the payloads.

A security has a row per correction, so this file is not one of the decision
files keyed by ISIN (``pyvalue.decision_file.read_decisions``); it shares
their checks of an ISIN and a date.

Author: Emre Tezel
"""

import re
from dataclasses import dataclass
from datetime import date
from enum import Enum
from pathlib import Path

from pyvalue.csv_file import read_csv
from pyvalue.decision_file import read_packaged, valid_day, valid_isin
from pyvalue.fundamentals.checks import ABSURD, is_impossible
from pyvalue.fundamentals.errors import FundamentalsError
from pyvalue.providers.statements import FIGURES, Figure, Statement

# The component whose `decisions` folder holds the file.
_PACKAGE: str = "pyvalue.fundamentals"

# The file's name in that folder.
_FILE: str = "correction.csv"

# The columns of the file, in order (ADR 0033).
_HEADER: tuple[str, ...] = (
    "isin",
    "statement",
    "period_end",
    "months",
    "action",
    "figure",
    "value",
    "replaces",
    "company",
    "decided_on",
    "decided_by",
    "evidence",
)

# The lengths an income or cash-flow row is stored with: a fiscal year, or an
# interim row (ADR 0034). A balance sheet has none.
_YEAR: int = 12
_FLOW_MONTHS: frozenset[int] = frozenset({3, 6, 9, _YEAR})

# Who may decide a correction (ADR 0033).
_DECIDERS: frozenset[str] = frozenset({"agent", "author"})

# An amount as the file writes it: whole units, a minus sign at most. No
# thousands separator, no decimals, no exponent: the amount is compared with
# the stored one unit for unit.
_WHOLE: re.Pattern[str] = re.compile(r"-?[0-9]+")


class Action(Enum):
    """What a correction does. The value is how the file writes it."""

    # Give a figure this value.
    SET = "set"
    # Store no value for a figure.
    EMPTY = "empty"
    # Store no row at all.
    LEAVE_OUT = "leave_out"
    # Store a row that a check leaves out (``length_not_proven`` or
    # ``scale_outlier``, ADR 0036).
    KEEP = "keep"


# The actions on one figure of a row, and those on the row as a whole.
FIGURE_ACTIONS: frozenset[Action] = frozenset({Action.SET, Action.EMPTY})


@dataclass(frozen=True, slots=True)
class Correction:
    """One correction: what to store for one row or figure, against the payload.

    Attributes:
        isin: The security whose payload the company's statements are read
            from, as the findings report names it.
        statement: The statement.
        period_end: The row's date.
        months: The row's length: 12 for a fiscal year, 3, 6 or 9 for an
            interim row; ``None`` for a balance sheet.
        action: What the correction does.
        figure: The figure, for ``set`` and ``empty``; ``None`` otherwise.
        value: The value to store, in whole units of the period's currency,
            for ``set``; ``None`` otherwise.
        replaces: The value the load reads for the figure without the
            correction, in whole units: the payload's, or a rule's where a
            rule of ADR 0035 changed it. ``None`` when it reads none, and for
            ``leave_out`` and ``keep``.
        company: The company's name, for the reader of the file.
        decided_on: The day the correction was decided.
        decided_by: ``agent`` or ``author``.
        evidence: The source: the report, its page and what it says.
    """

    isin: str
    statement: Statement
    period_end: date
    months: int | None
    action: Action
    figure: Figure | None
    value: int | None
    replaces: int | None
    company: str
    decided_on: date
    decided_by: str
    evidence: str

    @property
    def row(self) -> tuple[Statement, date, int | None]:
        """The row the correction is about: its statement, date and length."""
        return self.statement, self.period_end, self.months


def _enum[E: Enum](kind: type[E], text: str, what: str, where: str) -> E:
    """Return the member of an enumeration a cell names, or say that it names none."""
    for member in kind:
        if member.value == text:
            return member
    allowed = ", ".join(f"'{member.value}'" for member in kind)
    raise FundamentalsError(f"{where}: the {what} must be one of {allowed}, not '{text}'")


def _amount(text: str, what: str, where: str) -> int | None:
    """Return an amount of a row, ``None`` for an empty cell, or say that it is not one."""
    if not text:
        return None
    if not _WHOLE.fullmatch(text):
        raise FundamentalsError(
            f"{where}: the {what} '{text}' is not a whole number of units (such as -1250)"
        )
    return int(text)


def _months(text: str, statement: Statement, where: str) -> int | None:
    """Return a row's length, or say that the statement is not stored with it."""
    if statement is Statement.BALANCE_SHEET:
        if text:
            raise FundamentalsError(
                f"{where}: a balance sheet has no length; leave the months empty"
            )
        return None
    for months in _FLOW_MONTHS:
        if text == str(months):
            return months
    raise FundamentalsError(
        f"{where}: an income or cash-flow row is 3, 6, 9 or 12 months long, not '{text}'"
    )


def _figure(text: str, statement: Statement, action: Action, where: str) -> Figure | None:
    """Return the figure a row names, or say that it must name one or none."""
    if action not in FIGURE_ACTIONS:
        if text:
            raise FundamentalsError(
                f"{where}: '{action.value}' is about a whole row; leave the figure empty"
            )
        return None
    figure = _enum(Figure, text, "figure", where)
    if figure not in FIGURES[statement]:
        raise FundamentalsError(f"{where}: '{text}' is not a figure of the {statement.value}")
    return figure


def _value(
    text: str, action: Action, figure: Figure | None, months: int | None, where: str
) -> int | None:
    """Return the value a ``set`` stores, or say why the tables would refuse it."""
    value = _amount(text, "value", where)
    if action is not Action.SET:
        if value is not None:
            raise FundamentalsError(
                f"{where}: only '{Action.SET.value}' stores a value; leave the value empty"
            )
        return None
    if value is None or figure is None:
        raise FundamentalsError(f"{where}: '{Action.SET.value}' needs the value to store")
    # The schema refuses these values (ADR 0029), and a refused row would
    # stop the whole load. An interim capital expenditure may be negative:
    # a quarter that a company's year-to-date figure revised down (ADR 0035).
    interim_capex = figure is Figure.CAPITAL_EXPENDITURE and months != _YEAR
    if is_impossible(figure, value) and not interim_capex:
        raise FundamentalsError(f"{where}: {figure.value} cannot be {value}")
    if abs(value) >= ABSURD:
        raise FundamentalsError(f"{where}: {value} is too large to be a figure")
    return value


def _replaces(text: str, action: Action, where: str) -> int | None:
    """Return the value a row replaces, or say that the action needs one or none."""
    replaces = _amount(text, "value it replaces", where)
    if action not in FIGURE_ACTIONS and replaces is not None:
        raise FundamentalsError(
            f"{where}: '{action.value}' replaces no value; leave 'replaces' empty"
        )
    if action is Action.EMPTY and replaces is None:
        raise FundamentalsError(
            f"{where}: '{Action.EMPTY.value}' must say which value it empties in 'replaces'"
        )
    return replaces


def _correction(row: list[str], where: str) -> Correction:
    """Turn one row of the file into a correction, or say what is wrong with it."""
    (
        isin,
        statement_text,
        period_end,
        months_text,
        action_text,
        figure_text,
        value_text,
        replaces_text,
        company,
        decided_on,
        decided_by,
        evidence,
    ) = row
    valid_isin(isin, where, FundamentalsError)
    statement = _enum(Statement, statement_text, "statement", where)
    months = _months(months_text, statement, where)
    action = _enum(Action, action_text, "action", where)
    # Only a fiscal year's row is ever left out on its own: an interim
    # income or cash-flow row is left out with its year's (ADR 0036).
    if action is Action.KEEP and months not in (None, _YEAR):
        raise FundamentalsError(
            f"{where}: '{Action.KEEP.value}' brings back a fiscal year's row; no check leaves "
            "out an interim income or cash-flow row on its own"
        )
    figure = _figure(figure_text, statement, action, where)
    value = _value(value_text, action, figure, months, where)
    replaces = _replaces(replaces_text, action, where)
    # A correction changes what the metrics read, and nothing but a person
    # can check it afterwards. So the columns that only people read are
    # required as well.
    if not company.strip() or not evidence.strip():
        raise FundamentalsError(f"{where}: the company and the evidence must both be filled in")
    if decided_by not in _DECIDERS:
        raise FundamentalsError(
            f"{where}: decided_by must be 'agent' or 'author', not '{decided_by}'"
        )
    return Correction(
        isin=isin,
        statement=statement,
        period_end=valid_day(period_end, where, FundamentalsError),
        months=months,
        action=action,
        figure=figure,
        value=value,
        replaces=replaces,
        company=company,
        decided_on=valid_day(decided_on, where, FundamentalsError),
        decided_by=decided_by,
        evidence=evidence,
    )


def read_corrections(path: Path) -> tuple[Correction, ...]:
    """Read a corrections file.

    Args:
        path: A comma-separated file with the header
            ``isin,statement,period_end,months,action,figure,value,replaces,company,decided_on,decided_by,evidence``.

    Returns:
        The corrections, in the order of the file.

    Raises:
        FundamentalsError: If the file cannot be read, its header is wrong, a
            row is invalid, two rows correct the same figure or the same
            row, or a row leaves out a row that another corrects a figure
            of. The message names the row, counting the header as row 1.
    """
    corrections: list[Correction] = []
    # Where each figure and each whole row was first corrected, by row
    # number; a whole row's key has no figure.
    seen: dict[tuple[str, Statement, date, int | None, Figure | None], int] = {}
    figures_of: dict[tuple[str, Statement, date, int | None], int] = {}
    left_out: dict[tuple[str, Statement, date, int | None], int] = {}
    for number, (where, cells) in enumerate(
        read_csv(path, _HEADER, FundamentalsError, "the corrections file"), start=2
    ):
        correction = _correction(cells, where)
        row = (correction.isin, *correction.row)
        key = (*row, correction.figure)
        if key in seen:
            raise FundamentalsError(
                f"{where}: row {seen[key]} already corrects "
                f"{correction.figure.value if correction.figure else 'this row'} of "
                f"{correction.isin}'s {correction.statement.value} of "
                f"{correction.period_end.isoformat()}"
            )
        seen[key] = number
        # A row left out has no figure to set or empty: the two would say
        # different things about the same row.
        clash = figures_of.get(row) if correction.action is Action.LEAVE_OUT else left_out.get(row)
        if clash is not None:
            raise FundamentalsError(
                f"{where}: row {clash} and this one both correct {correction.isin}'s "
                f"{correction.statement.value} of {correction.period_end.isoformat()}, and one "
                "of them leaves it out"
            )
        if correction.action is Action.LEAVE_OUT:
            left_out[row] = number
        elif correction.action in FIGURE_ACTIONS:
            figures_of.setdefault(row, number)
        corrections.append(correction)
    return tuple(corrections)


def packaged_corrections() -> tuple[Correction, ...]:
    """Read the corrections shipped inside the installed package."""
    return read_packaged(_PACKAGE, _FILE, read_corrections)
