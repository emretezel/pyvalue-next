"""What every gate of the screen shares, whatever it reads (ADR 0150, ADR 0167).

A gate comes to a verdict, a value and a reason for one company. The gates
are in two modules by what they read: ``pyvalue.poc2.margin_gates`` holds
those of a margin (gates 3, 4 and 5), ``pyvalue.poc2.gates`` the others and
the one place where a company's gates are put together. Both are made of the
parts here, so that a verdict, a young company and a year the file lacks are
told in one way by every gate:

- **A gate says only what is certain.** Where a figure its verdict turns on
  has no amount, the gate is not worked out, and says what is missing.
- **A company with fewer fiscal years than a gate reads is too young for
  it**, as in the first trial, and has no verdict (the author's choice of
  2026-12-31, ADR 0156).
- **The years a gate reads follow one another.** "The ten newest fiscal
  years" means ten years: a year the file lacks must not be counted over.

A gate's name and the fiscal years it reads are the first trial's table
(``pyvalue.poc.screen``), so that they stay in one place. The limits are
with the gates: that table holds none.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from typing import Protocol

from pyvalue.poc.screen import GATES, Gate

# The gates of the screen by their name, as the first trial's table has them.
SCREEN: Mapping[str, Gate] = {gate.key: gate for gate in GATES}


class GateVerdict(StrEnum):
    """What a gate comes to for a company."""

    PASSES = "passes"
    FAILS = "fails"
    # The company is too young for the gate, or a figure the verdict turns
    # on has no amount.
    NOT_WORKED_OUT = "not_worked_out"


@dataclass(frozen=True, slots=True)
class GateResult:
    """One gate of one company.

    Attributes:
        company: The company's name.
        number: Its SEC number.
        gate: The gate's name, as the screen's table has it.
        verdict: What the gate comes to.
        value: What the gate measured, as a file writes it: `9 of 10` for
            gate 1, a percentage with two decimals for gates 2, 3, 5 and
            13, points of margin with two decimals for gate 4, a ratio with
            two decimals for gates 6, 7, 8 and 9, an amount in whole units
            for gate 10, a growth a year in percent with two decimals for
            gate 11; empty where nothing was measured.
        reason: What a reader needs beside the value: the year the value is
            of, what is missing, why nothing was divided.
    """

    company: str
    number: str
    gate: str
    verdict: GateVerdict
    value: str
    reason: str


class Period(Protocol):
    """What every gate needs of a period, whatever it is worked out of.

    A year of returns, a year of margins, a period of conversions or of
    gross margins, the twelve months of a leverage or of an interest cover
    and a row of a figure's file all are one: whose it is, and its two days.
    The members are read only, so a frozen row meets it.
    """

    @property
    def company(self) -> str:
        """The company's name."""
        ...

    @property
    def number(self) -> str:
        """Its SEC number."""
        ...

    @property
    def first_day(self) -> date | None:
        """The period's first day; None where it is not known."""
        ...

    @property
    def last_day(self) -> date:
        """The period's last day."""
        ...


def gate_result(
    gate: Gate, periods: Sequence[Period], verdict: GateVerdict, value: str, reason: str
) -> GateResult:
    """Make a gate's result for the company the periods are of.

    Args:
        gate: The gate.
        periods: The company's periods, the oldest first; at least one.
            They say whose gate it is.
        verdict: What the gate comes to.
        value: What it measured, as a file writes it.
        reason: What a reader needs beside the value.
    """
    newest = periods[-1]
    return GateResult(newest.company, newest.number, gate.key, verdict, value, reason)


def newest_following[P: Period](years: Sequence[P]) -> tuple[P, ...]:
    """Return the newest years that follow one another, the oldest first.

    A gate reads "the ten newest fiscal years", and five years apart means
    five years: a year the file lacks must not be counted over. The saved
    runs have none (measured on 2026-12-29), so this only guards.

    Args:
        years: One company's fiscal years, the oldest first.
    """
    kept = list(years[-1:])
    for year in reversed(years[:-1]):
        first = kept[0].first_day
        if first is None or year.last_day != first - timedelta(days=1):
            break
        kept.insert(0, year)
    return tuple(kept)


def too_young(gate: Gate, years: Sequence[Period]) -> GateResult | None:
    """Say that a company has too few fiscal years for a gate; None where it has enough.

    Args:
        gate: The gate, which says how many fiscal years it reads.
        years: The company's fiscal years that follow one another; at least
            one.
    """
    if len(years) >= gate.fiscal_years:
        return None
    reason = f"young: {len(years)} fiscal years that follow one another, of {gate.fiscal_years}"
    return gate_result(gate, years, GateVerdict.NOT_WORKED_OUT, "", reason)


def no_twelve_months(gate: Gate, periods: Sequence[Period], figure: str) -> GateResult:
    """Say that a gate of the twelve months has none to read.

    The twelve months of the figure could not be made (ADR 0095). The
    newest fiscal year in their place (ADR 0092) is not built: no company
    of the trial needs it (ADR 0158, ADR 0160).

    Args:
        gate: The gate.
        periods: The periods the company does have: they say whose gate it
            is.
        figure: The figure the gate's periods are those of, in plain words.
    """
    reason = f"missing: the twelve months of {figure}"
    return gate_result(gate, periods, GateVerdict.NOT_WORKED_OUT, "", reason)


def the_year(year: Period) -> str:
    """Name a year by its last day."""
    return f"the year to {year.last_day.isoformat()}"


def more(count: int) -> str:
    """Say in how many more years something holds, beside the one that is named."""
    if count < 2:
        return ""
    return f", and in {count - 1} more year{'' if count == 2 else 's'}"


def by_company[P: Period](periods: Sequence[P]) -> dict[str, list[P]]:
    """Put the periods of each company together, the companies in the order they first come in."""
    # A dict keeps the order things were put in, so the output is the same
    # bytes every time.
    of_company: dict[str, list[P]] = {}
    for period in periods:
        of_company.setdefault(period.number, []).append(period)
    return of_company
