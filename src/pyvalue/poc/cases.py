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
from pyvalue.poc.screen import GATES, SPARING_LEVERAGE, Gate, Need
from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, Figure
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
            answered that the company prints no debt (ADR 0079, ADR 0080),
            interest also where its debt is zero (ADR 0094). Where it has
            answered that the company prints no gross profit, the
            gross-margin gates read operating profit in its place (ADR
            0083), for every period they read where it has answered so for
            some of them (ADR 0100). For the newest period an input is there on its newest
            fiscal year too, where its twelve months cannot be formed (ADR
            0092).
        why: Where it is not ready, the first reason; empty where it is.
        from_fiscal_year: The inputs the gate reads for the newest period
            from the newest closed fiscal year, because their twelve months
            cannot be formed; empty where it reads none so, and where it is
            not ready. A metric built on the gate has to say the same.
    """

    gate: Gate
    ready: bool
    why: str
    from_fiscal_year: tuple[str, ...] = ()


def _falls_back(need: Need, gate: Gate, loaded: Loaded, years: Sequence[Year]) -> bool:
    """Say whether a gate reads an input from its last resort (ADR 0076).

    It does where none of the figures the input means has an amount, for a
    fiscal year the gate reads or for the newest period, for which the
    newest fiscal year of such a figure counts too (ADR 0092).
    """
    if not need.last_resort:
        return False
    if gate.trailing and all(loaded.newest(figure) is None for figure in need.any_of):
        return True
    return any(
        all(loaded.in_year(figure, year) is None for figure in need.any_of) for year in years
    )


def _zero(need: Need, day: date | None, loaded: Loaded, rows: Sequence[AgentRow]) -> bool:
    """Say whether an input with no amount is zero for a period.

    It is where the company has no debt for the period that ends on the
    day, and the input is debt (ADR 0079) or interest (ADR 0080): a company
    without borrowings has neither. It has no debt where the agent has
    answered that it prints no debt total, or where its debt total on that
    day is zero (ADR 0094).
    """
    if day is None:
        return False
    for figure in need.zero_without:
        amount = loaded.on_day(figure, day)
        if says(rows, figure, day, RowKind.NOT_PRINTED) or (
            amount is not None and amount.value == 0
        ):
            return True
    return False


def _from_fiscal_year(need: Need, loaded: Loaded) -> bool:
    """Say whether an input's newest period is read from the newest closed fiscal year (ADR 0092).

    It is where none of the figures the gate reads for it makes twelve
    months, and one of them has an amount for that year. The figures the
    input means come first, their fiscal year included: the last resort, a
    wider line, is read only where they have nothing (ADR 0076). A balance
    is a state on one day and has no such reading.
    """
    if need.is_balance:
        return False
    meant = any(loaded.newest(figure) is not None for figure in need.any_of)
    read = need.any_of if meant else need.last_resort
    return all(loaded.trailing(figure) is None for figure in read) and any(
        loaded.newest(figure) is not None for figure in read
    )


def _in_place(
    need: Need, gate: Gate, loaded: Loaded, years: Sequence[Year], rows: Sequence[AgentRow]
) -> Need | None:
    """Return the input a gate reads in place of another, where it does (ADR 0083, ADR 0100).

    A gate reads operating profit in place of gross profit where the agent
    has answered that the company prints no gross profit, and gross profit
    has no amount, for a period the gate reads, and every other period the
    gate reads has gross profit or the same answer. The gate then reads
    operating profit for every one of its periods: a gross margin in some
    years and an operating margin in others would make a spread of two
    measures, and the operating margin is the one every year has. Booking
    printed a cost of revenues to 2017 and none since; its ten years are
    read by the operating margin.

    Where a period has neither an amount nor the answer, the gate reads
    gross profit as before, and is open for that period.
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
        periods.append((newest, all(loaded.newest(figure) is None for figure in need.served_by)))
    answered = [
        day is not None
        and any(says(rows, figure, day, RowKind.NOT_PRINTED) for figure in need.any_of)
        for day, _ in periods
    ]
    missing = [absent for _, absent in periods]
    # Every period without an amount is answered, and at least one is such.
    settled = all(said for said, absent in zip(answered, missing, strict=True) if absent)
    return stand_in if any(missing) and settled else None


def _read_by(
    gate: Gate, loaded: Loaded, years: Sequence[Year], rows: Sequence[AgentRow]
) -> list[tuple[Need, str]]:
    """Return the inputs a gate reads, each with its name in a reason.

    Where another input serves in one's place (ADR 0083), the gate reads
    that input in every way, and a reason names both.
    """
    read: list[tuple[Need, str]] = []
    for asked in gate.needs:
        stand_in = _in_place(asked, gate, loaded, years, rows)
        if stand_in is None:
            read.append((asked, asked.name))
        else:
            read.append((stand_in, f"{stand_in.name} in place of {asked.name}"))
    return read


def _reads(gate: Gate, loaded: Loaded, years: Sequence[Year], problem: Problem) -> bool:
    """Say whether a gate reads the period a problem is about (ADR 0117).

    A balance is read on the last day of each fiscal year the gate reads,
    and on the newest balance sheet where the gate reads the newest period.
    A flow is read in each of those fiscal years, and from the first day of
    the newest twelve months on: a doubt about the fiscal year that holds
    their first quarter is a doubt about them.
    """
    day = problem.last_day
    if problem.figure in BALANCE_SHEET_FIGURES:
        on_a_year_end = any(day == year.last_day for year in years)
        return on_a_year_end or (gate.trailing and day == loaded.balance_day)
    if any(
        year.first_day <= day and (year.last_day is None or day <= year.last_day) for year in years
    ):
        return True
    newest_from = loaded.trailing_first_day()
    return gate.trailing and (newest_from is None or day >= newest_from)


def _leverage_spares(loaded: Loaded, problems: Sequence[Problem], rows: Sequence[AgentRow]) -> bool:
    """Say whether a company's leverage is low enough to pass debt service without its interest.

    Gate 9 passes a company whose gate 8 is at most one and a half without
    reading its interest (``docs/qarp-screen.md``). So where the leverage
    gate can be worked out and gives that, a company that prints no interest
    line, as Airbnb with its notes without a coupon, has its debt-service
    gate all the same (ADR 0117). A profit of zero or less spares nothing.
    """
    leverage = next(gate for gate in GATES if gate.key == "leverage")
    if _not_ready(leverage, loaded, problems, rows):
        return False
    debt, cash = loaded.newest(Figure.TOTAL_DEBT), loaded.newest(Figure.CASH)
    profits = (loaded.newest(Figure.OPERATING_INCOME), loaded.newest(Figure.EBIT))
    profit = next((each for each in profits if each is not None), None)
    depreciation = loaded.newest(Figure.DEPRECIATION_AMORTIZATION)
    if cash is None or profit is None or depreciation is None:
        return False
    # The gate is ready, so a debt without an amount is one answered as none.
    owed = 0 if debt is None else debt.value
    earned = profit.value + depreciation.value
    return earned > 0 and owed - cash.value <= SPARING_LEVERAGE * earned


def _not_ready(
    gate: Gate, loaded: Loaded, problems: Sequence[Problem], rows: Sequence[AgentRow]
) -> str:
    """Say why a gate cannot be worked out, or nothing where it can."""
    closed = loaded.closed
    if len(closed) < gate.fiscal_years:
        return f"{len(closed)} closed fiscal years where {gate.fiscal_years} are read"
    every_year = closed[len(closed) - gate.fiscal_years :] if gate.fiscal_years else ()
    asked: dict[Figure, list[Problem]] = {}
    for problem in problems:
        if problem.asked:
            asked.setdefault(problem.figure, []).append(problem)
    for need, name in _read_by(gate, loaded, every_year, rows):
        if need in gate.spared_by_leverage and _leverage_spares(loaded, problems, rows):
            continue
        # Debt and cash in an enterprise value are those of today (ADR 0117).
        years = () if need in gate.newest_only else every_year
        for year in years:
            if all(loaded.in_year(figure, year) is None for figure in need.served_by) and not (
                _zero(need, year.last_day, loaded, rows)
            ):
                return f"no {name} for the fiscal year to {year.last_day}"
        newest = loaded.balance_day if need.is_balance else loaded.as_of
        # The newest period is the twelve months, or the newest fiscal year
        # where they cannot be formed (ADR 0092).
        if (
            gate.trailing
            and all(loaded.newest(figure) is None for figure in need.served_by)
            and not _zero(need, newest, loaded, rows)
        ):
            return f"no {name} for the newest period"
        # A question about a figure the input means is open whatever serves:
        # the check asks for a printed line first. A doubt about the last
        # resort counts only where the gate reads it.
        read = need.served_by if _falls_back(need, gate, loaded, years) else need.any_of
        for figure in read:
            # A doubt holds a gate where the gate reads the period it is
            # about, and no other: the debt of a young company's oldest
            # year, which no report it filed prints, is not what its
            # leverage of today is made from (ADR 0117).
            held = [each for each in asked.get(figure, ()) if _reads(gate, loaded, years, each)]
            if held:
                # The newest of them, as before: the one a reader meets first.
                problem = held[-1]
                return (
                    f"{figure.value} is {problem.kind.value} for the period to {problem.last_day}"
                )
    return ""


# Why no gate of a company is worked out between the report in which a
# business left its statements and its next yearly report (ADR 0114).
ON_TWO_BASES: str = (
    "its newest reports print the company without a business its newest yearly report still "
    "holds, or with one it does not: not worked out before its next yearly report"
)


def scorecard(
    loaded: Loaded,
    problems: Sequence[Problem],
    rows: Sequence[AgentRow] = (),
    *,
    on_two_bases: bool = False,
) -> tuple[GateState, ...]:
    """Say, for each gate the trial checks, whether it can be worked out for a company.

    Args:
        loaded: The company's figures.
        problems: What the check found.
        rows: The agent's rows for the company: where debt is answered not
            printed, debt and interest are zero (ADR 0079, ADR 0080); where
            gross profit is, the gross-margin gates read operating profit in
            its place (ADR 0083).
        on_two_bases: Whether the company's newest quarterly reports are on
            another basis than its newest yearly report, after a business
            left it or joined it. No gate is then worked out: twelve months
            on the new basis cannot be made before the next yearly report,
            and the company as it was is not the one a price is paid for
            (ADR 0114).
    """
    states: list[GateState] = []
    closed = loaded.closed
    for gate in GATES:
        if not gate.checked:
            continue
        why = ON_TWO_BASES if on_two_bases else _not_ready(gate, loaded, problems, rows)
        from_year: tuple[str, ...] = ()
        if not why and gate.trailing:
            years = closed[len(closed) - gate.fiscal_years :] if gate.fiscal_years else ()
            from_year = tuple(
                name
                for need, name in _read_by(gate, loaded, years, rows)
                if _from_fiscal_year(need, loaded)
            )
        states.append(GateState(gate, not why, why, from_year))
    return tuple(states)
