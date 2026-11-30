"""Applying the corrections file to the payload a company's statements are read from (ADR 0036).

``corrections`` reads the file; this module holds what the load does with
the rows of one payload:

- ``Corrections`` gives the readers the rows of each stored row they name:
  the figures a row sets or empties, and whether it leaves the row out or
  keeps it.
- ``correct_yearly`` applies the rows on the fiscal years' figures right
  after the rules of ADR 0035 and before either reader starts, so that every
  check, the scale test and the interim rows' proof against their year see
  the corrected figure. An interim value is corrected by the interim reader,
  once it knows the value's length.
- The findings: every row of the file ends in exactly one, ``corrected`` or
  ``correction_not_applied`` with the reason, named by the row's statement,
  date, length and figure. ``unsettled`` finds the rows no reader reached.

A correction is applied only when the load reads, for its figure, the value
the row says it replaces: the payload's, or a rule's where a rule changed
it. Anything else means the payload or a rule changed since the row was
decided, and it is read again rather than applied blindly.

The module is pure: it reads no file, no database and no clock.

Author: Emre Tezel
"""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from types import MappingProxyType

from pyvalue.fundamentals.checks import Check, Finding
from pyvalue.fundamentals.corrections import Action, Correction
from pyvalue.fundamentals.rows import FLOWS, YEAR_MONTHS, whole
from pyvalue.providers.statements import Figure, ReportedStatements, Statement

# A stored row, as a correction names it: statement, date and length
# (``None`` for a balance sheet).
type RowKey = tuple[Statement, date, int | None]

# What tells the findings about the file's rows apart: a correction's row
# and figure, unique for a security (``corrections.read_corrections``).
type _Settled = tuple[Statement | None, date | None, int | None, Figure | None]

# The checks a row of the file ends in.
CORRECTION_CHECKS: frozenset[Check] = frozenset({Check.CORRECTED, Check.CORRECTION_NOT_APPLIED})

# Why a row is not applied, in the words of the report.
NO_PAYLOAD: str = "no payload of this security is read"
NO_SUCH_ROW: str = "the load stores no such row"
NOTHING_TO_KEEP: str = "nothing to keep: no check leaves the row out"


class Corrections:
    """The rows of the file about one payload, by the stored row they name.

    It is built once per company and never changed: ``without`` returns a
    new one.
    """

    def __init__(self, corrections: Iterable[Correction] = ()) -> None:
        """Index the rows by the stored row they name.

        Args:
            corrections: The rows of one security, as read from the file:
                at most one per figure of a row, and at most one about a
                whole row.
        """
        self._all = tuple(corrections)
        figures: dict[RowKey, dict[Figure, Correction]] = {}
        whole_rows: dict[RowKey, Correction] = {}
        for correction in self._all:
            if correction.figure is not None:
                figures.setdefault(correction.row, {})[correction.figure] = correction
            else:
                whole_rows[correction.row] = correction
        self._figures: Mapping[RowKey, Mapping[Figure, Correction]] = MappingProxyType(figures)
        self._whole_rows: Mapping[RowKey, Correction] = MappingProxyType(whole_rows)

    def __iter__(self) -> Iterator[Correction]:
        """The rows, in the order of the file."""
        return iter(self._all)

    def __len__(self) -> int:
        """How many rows there are."""
        return len(self._all)

    def figures_of(self, row: RowKey) -> Mapping[Figure, Correction]:
        """Return the rows that set or empty a figure of a stored row, by figure."""
        return self._figures.get(row, MappingProxyType({}))

    def figure(self, row: RowKey, figure: Figure) -> Correction | None:
        """Return the row that sets or empties one figure of a stored row, or ``None``."""
        return self.figures_of(row).get(figure)

    def whole_row(self, row: RowKey) -> Correction | None:
        """Return the row that leaves a stored row out or keeps it, or ``None``."""
        return self._whole_rows.get(row)

    def leaves_out(self, row: RowKey) -> Correction | None:
        """Return the row that leaves a stored row out, or ``None``."""
        found = self.whole_row(row)
        return found if found is not None and found.action is Action.LEAVE_OUT else None

    def keeps(self, row: RowKey) -> Correction | None:
        """Return the row that keeps a stored row a check leaves out, or ``None``."""
        found = self.whole_row(row)
        return found if found is not None and found.action is Action.KEEP else None

    def without(self, dropped: Iterable[Correction]) -> Corrections:
        """Return the rows without those given, such as the ones found out of date."""
        gone = set(dropped)
        return Corrections(each for each in self._all if each not in gone)


# No row in the file for a payload: what the readers get by default.
NO_CORRECTIONS: Corrections = Corrections()


def _decided(correction: Correction) -> str:
    """Return who decided a row and when, as the report adds it."""
    return f"{correction.decided_by}, {correction.decided_on.isoformat()}"


def _amount(value: int | None) -> str:
    """Return an amount as the report writes it, ``none`` for no value."""
    return "none" if value is None else str(value)


def _finding(correction: Correction, check: Check, detail: str) -> Finding:
    """Return a finding about a row of the file, named by the row and figure it corrects."""
    return Finding(
        isin=correction.isin,
        check=check,
        statement=correction.statement,
        period_end=correction.period_end,
        months=correction.months,
        figure=correction.figure,
        detail=detail,
    )


def corrected(correction: Correction, kept_from: str = "") -> Finding:
    """Report a row of the file that was applied.

    Args:
        correction: The row.
        kept_from: For a ``keep``, what the check that it overrode found.
    """
    if correction.action is Action.SET:
        done = f"{_amount(correction.replaces)} set to {correction.value}"
    elif correction.action is Action.EMPTY:
        done = f"{correction.replaces} emptied"
    elif correction.action is Action.LEAVE_OUT:
        done = "the row is left out"
    else:
        done = f"the row is kept although {kept_from}"
    return _finding(correction, Check.CORRECTED, f"{done} ({_decided(correction)})")


def not_applied(correction: Correction, reason: str) -> Finding:
    """Report a row of the file that was not applied, and why."""
    return _finding(
        correction,
        Check.CORRECTION_NOT_APPLIED,
        f"{reason}; the {correction.action.value} ({_decided(correction)}) is not applied",
    )


def out_of_date(correction: Correction, read: int | None) -> Finding:
    """Report a row whose value to replace is no longer what the load reads."""
    return not_applied(
        correction,
        f"out of date: the load reads {_amount(read)} where the row replaces "
        f"{_amount(correction.replaces)}",
    )


def another_payload(correction: Correction, isin: str) -> Finding:
    """Report a row about a security whose company is read from another one's payload."""
    return not_applied(correction, f"the company's statements are read from the payload of {isin}")


def unsettled(corrections: Iterable[Correction], findings: Iterable[Finding]) -> list[Finding]:
    """Report the rows of the file that no reader reached.

    Args:
        corrections: The rows about the payload that is read.
        findings: Everything the readers found. A row reached has its finding
            among them, named by its row and figure.

    Returns:
        A ``correction_not_applied`` for each row without one: the payload
        has no such row, the load stores it with another length, or a check
        the file cannot override left it out.
    """
    settled: set[_Settled] = {
        (each.statement, each.period_end, each.months, each.figure)
        for each in findings
        if each.check in CORRECTION_CHECKS
    }
    return [
        not_applied(each, NO_SUCH_ROW)
        for each in corrections
        if (each.statement, each.period_end, each.months, each.figure) not in settled
    ]


def correct_yearly(
    reported: ReportedStatements, corrections: Corrections
) -> tuple[ReportedStatements, Corrections, tuple[Finding, ...]]:
    """Apply the rows that set or empty a figure of a fiscal year's row (ADR 0036).

    They are applied on the payload's yearly rows, after the rules of
    ADR 0035, so that every reader and check sees the corrected figure. A
    yearly row has a known length: twelve months, or none for a balance
    sheet. A row about an interim date is left to the interim reader.

    Args:
        reported: The payload's statements, with the rules applied.
        corrections: The rows of the file about this payload.

    Returns:
        The statements with the rows applied; the rows that still stand,
        without those found out of date; and a finding for each of those.
        The findings of the rows applied are the yearly reader's, which
        knows whether the row it corrects is stored.
    """
    rows = []
    stale: list[Correction] = []
    findings: list[Finding] = []
    for row in reported.yearly:
        months = YEAR_MONTHS if row.statement in FLOWS else None
        mine = corrections.figures_of((row.statement, row.period_end, months))
        if not mine:
            rows.append(row)
            continue
        figures: dict[Figure, Decimal] = dict(row.figures)
        for figure, correction in mine.items():
            amount = figures.get(figure)
            read = None if amount is None else whole(amount)
            if correction.replaces != read:
                stale.append(correction)
                findings.append(out_of_date(correction, read))
            elif correction.value is None:
                # Only an ``empty`` has no value; the figure is there, since
                # the load reads the value it replaces.
                figures.pop(figure, None)
            else:
                figures[figure] = Decimal(correction.value)
        rows.append(replace(row, figures=MappingProxyType(figures)))
    return (
        replace(reported, yearly=tuple(rows)),
        corrections.without(stale),
        tuple(findings),
    )


def fixed_figures(corrections: Corrections, row: RowKey) -> frozenset[Figure]:
    """Return the figures of a stored row that a correction set or emptied, which no check undoes.

    The rows found out of date are no longer among ``corrections``
    (``correct_yearly``), so these are the corrections applied.
    """
    return frozenset(corrections.figures_of(row))


def split_by_payload(
    corrections: Sequence[Correction], read: str | None, isins: Iterable[str]
) -> tuple[Corrections, list[Finding]]:
    """Take the rows about the payload that is read, and report the others of the company.

    Args:
        corrections: The rows about the company's securities.
        read: The security whose payload is read, or ``None`` when none is.
        isins: The securities of the company that have a readable payload
            with a fiscal year.

    Returns:
        The rows about the payload that is read, and a finding for each of
        the others: their company is read from another payload, or no
        payload of their security is read at all.
    """
    readable = set(isins)
    mine: list[Correction] = []
    findings: list[Finding] = []
    for each in corrections:
        if each.isin == read:
            mine.append(each)
        elif read is not None and each.isin in readable:
            findings.append(another_payload(each, read))
        else:
            findings.append(not_applied(each, NO_PAYLOAD))
    return Corrections(mine), findings
