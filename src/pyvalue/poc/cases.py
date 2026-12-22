"""Cases: the problems of one company and one figure, and what a row did to them (ADR 0068).

A case is what the agent is given. One wrong line shows as the same problem
in every year and every quarter, so the problems of a figure are one case,
and one row can mend them all.

``difference`` compares two checks of one company. It is how a row is judged:
the case's problems have to be gone, and no problem may be new anywhere in
the company, whatever figure it is about.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.poc.checks import Problem
from pyvalue.poc.companies import Company
from pyvalue.poc.load import Loaded
from pyvalue.poc.overrides import AgentRow, RowKind, says
from pyvalue.poc.screen import GATES, Gate, Need
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.years import Year


@dataclass(frozen=True, slots=True)
class Case:
    """The problems of one company's figure.

    Attributes:
        company: The company.
        figure: The figure the problems are about.
        problems: The problems the agent is asked about: those about what
            the screen reads.
        others: The figure's other problems, in older quarters. They are
            shown to the agent and not held against its row.
    """

    company: Company
    figure: Figure
    problems: tuple[Problem, ...]
    others: tuple[Problem, ...]

    @property
    def key(self) -> str:
        """The case's name in files: the company's number and the figure."""
        return f"{self.company.number}-{self.figure.value}"


def cases(company: Company, problems: Sequence[Problem]) -> tuple[Case, ...]:
    """Group a company's problems into cases, one per figure with a problem the agent is asked.

    A figure whose problems are all in older quarters gives no case.
    """
    asked: dict[Figure, list[Problem]] = {}
    others: dict[Figure, list[Problem]] = {}
    for problem in problems:
        (asked if problem.asked else others).setdefault(problem.figure, []).append(problem)
    return tuple(
        Case(company, figure, tuple(asked[figure]), tuple(others.get(figure, ())))
        for figure in sorted(asked)
    )


@dataclass(frozen=True, slots=True)
class Difference:
    """What changed between two checks of one company.

    Attributes:
        gone: The problems of the first check that the second does not have.
        new: The problems of the second check that the first did not have.
        stay: The problems both have, as the second check words them.
    """

    gone: tuple[Problem, ...]
    new: tuple[Problem, ...]
    stay: tuple[Problem, ...]


def difference(before: Sequence[Problem], after: Sequence[Problem]) -> Difference:
    """Compare two checks: which problems went, which came, which stay.

    Two problems are the same one when they are about the same figure, kind
    and period (``Problem.key``), whatever amount each names.
    """
    was = {problem.key for problem in before}
    now = {problem.key for problem in after}
    return Difference(
        gone=tuple(problem for problem in before if problem.key not in now),
        new=tuple(problem for problem in after if problem.key not in was),
        stay=tuple(problem for problem in after if problem.key in was),
    )


@dataclass(frozen=True, slots=True)
class GateState:
    """Whether one gate of the screen can be worked out for a company.

    Attributes:
        gate: The gate.
        ready: Whether every input is there for every period the gate reads,
            and none of them has a problem the agent is asked about. An
            input is there on a figure of its last resort too (ADR 0076),
            and debt and interest are there as zero where the agent has
            answered that the company prints no debt (ADR 0079, ADR 0080).
            Where it has answered that the company prints no gross profit,
            the gross-margin gates read operating profit in its place (ADR
            0083).
        why: Where it is not ready, the first reason; empty where it is.
    """

    gate: Gate
    ready: bool
    why: str


def _falls_back(need: Need, gate: Gate, loaded: Loaded, years: Sequence[Year]) -> bool:
    """Say whether a gate reads an input from its last resort (ADR 0076).

    It does where none of the figures the input means has an amount, for a
    fiscal year the gate reads or for the newest period.
    """
    if not need.last_resort:
        return False
    if gate.trailing and all(loaded.trailing(figure) is None for figure in need.any_of):
        return True
    return any(
        all(loaded.in_year(figure, year) is None for figure in need.any_of) for year in years
    )


def _zero(need: Need, day: date | None, rows: Sequence[AgentRow]) -> bool:
    """Say whether an input with no amount is zero for a period, on the agent's answer.

    It is where the agent has answered that the company prints no debt total
    for the period that ends on the day, and the input is debt (ADR 0079) or
    interest (ADR 0080): a company without borrowings has neither.
    """
    return day is not None and any(
        says(rows, figure, day, RowKind.NOT_PRINTED) for figure in need.zero_where_not_printed
    )


def _in_place(
    need: Need, gate: Gate, loaded: Loaded, years: Sequence[Year], rows: Sequence[AgentRow]
) -> Need | None:
    """Return the input a gate reads in place of another, where it does (ADR 0083).

    A gate reads operating profit in place of gross profit where the agent
    has answered that the company prints no gross profit, and gross profit
    has no amount, for every period the gate reads. Where that holds for
    some periods only, the gate reads gross profit as before: a gross margin
    in some years and an operating margin in others would make a spread of
    two measures.
    """
    stand_in = need.in_place_where_not_printed
    if stand_in is None:
        return None
    # The periods the gate reads: its fiscal years, and the newest period
    # where it reads the trailing twelve months, each with what the input
    # has for it.
    periods: list[tuple[date | None, bool]] = [
        (year.last_day, all(loaded.in_year(figure, year) is None for figure in need.served_by))
        for year in years
    ]
    if gate.trailing:
        newest = loaded.balance_day if need.is_balance else loaded.as_of
        periods.append((newest, all(loaded.trailing(figure) is None for figure in need.served_by)))
    answered = bool(periods) and all(
        day is not None
        and missing
        and any(says(rows, figure, day, RowKind.NOT_PRINTED) for figure in need.any_of)
        for day, missing in periods
    )
    return stand_in if answered else None


def _not_ready(
    gate: Gate, loaded: Loaded, problems: Sequence[Problem], rows: Sequence[AgentRow]
) -> str:
    """Say why a gate cannot be worked out, or nothing where it can."""
    closed = loaded.closed
    if len(closed) < gate.fiscal_years:
        return f"{len(closed)} closed fiscal years where {gate.fiscal_years} are read"
    years = closed[len(closed) - gate.fiscal_years :] if gate.fiscal_years else ()
    doubted = {problem.figure: problem for problem in problems if problem.asked}
    for asked in gate.needs:
        # Where another input serves in this one's place, the gate reads that
        # input in every way below, and a reason names both.
        stand_in = _in_place(asked, gate, loaded, years, rows)
        need = asked if stand_in is None else stand_in
        name = asked.name if stand_in is None else f"{stand_in.name} in place of {asked.name}"
        for year in years:
            if all(loaded.in_year(figure, year) is None for figure in need.served_by) and not (
                _zero(need, year.last_day, rows)
            ):
                return f"no {name} for the fiscal year to {year.last_day}"
        newest = loaded.balance_day if need.is_balance else loaded.as_of
        if (
            gate.trailing
            and all(loaded.trailing(figure) is None for figure in need.served_by)
            and not _zero(need, newest, rows)
        ):
            return f"no {name} for the newest period"
        # A question about a figure the input means is open whatever serves:
        # the check asks for a printed line first. A doubt about the last
        # resort counts only where the gate reads it.
        read = need.served_by if _falls_back(need, gate, loaded, years) else need.any_of
        for figure in read:
            if figure in doubted:
                problem = doubted[figure]
                return (
                    f"{figure.value} is {problem.kind.value} for the period to {problem.last_day}"
                )
    return ""


def scorecard(
    loaded: Loaded, problems: Sequence[Problem], rows: Sequence[AgentRow] = ()
) -> tuple[GateState, ...]:
    """Say, for each gate the trial checks, whether it can be worked out for a company.

    Args:
        loaded: The company's figures.
        problems: What the check found.
        rows: The agent's rows for the company: where debt is answered not
            printed, debt and interest are zero (ADR 0079, ADR 0080); where
            gross profit is, the gross-margin gates read operating profit in
            its place (ADR 0083).
    """
    states: list[GateState] = []
    for gate in GATES:
        if gate.checked:
            why = _not_ready(gate, loaded, problems, rows)
            states.append(GateState(gate, not why, why))
    return tuple(states)
