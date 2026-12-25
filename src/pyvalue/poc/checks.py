"""The check: what is wrong with a company's figures, for what the screen reads (ADR 0068).

One function, ``check``, used three times: for the starting state, as the
agent's way of trying a row, and to decide whether a row is kept. So the
agent is judged by the code that found the problem, never by a looser one.

Four kinds of problem say that a figure is wrong or cannot be read:

- ``absent``: a gate reads the figure for a fiscal year, and it has no
  amount. No finding of the statements load says this, and it is the most
  common defect: of 497 companies with ten years, 246 have every input.
  It is raised too for a line EBIT is worked out from, where a gate reads
  operating profit and neither the operating line nor EBIT has an amount:
  Chevron prints no operating line, and its interest income only in a
  footnote, for one segment (ADR 0081).
- ``no_trailing_twelve_months``: a gate reads the figure for the trailing
  twelve months, or on the newest balance sheet, and it cannot be formed.
- ``impossible``: an amount that cannot be true, such as a negative cost.
- ``does_not_add_up``: the figures of a period contradict each other.

Seven kinds are doubts: the figure is there and may be right, and a reader
has to look. They were added when runs on the trial's companies showed
figures that were there, plausible and wrong:

- ``far_off``: a year far from both its neighbours, which are close to each
  other: a unit typed wrong, or one year read from another line.
- ``comes_and_goes``: a figure no gate reads directly, with an amount in
  some of the ten years and none in others. A company that gives a line a
  new tag leaves such a hole, and a sum that reads the line goes on without
  it: Adobe's debt fell to its short-term part alone from 2022.
- ``off_statement``: the amount rests on a line the figure's own statement
  does not show. Microsoft's depreciation and amortisation came from two
  amounts of a note, where the cash-flow statement prints its own line.
- ``line_left_out``: the amount leaves out a line that a report states only
  by a breakdown, for each business or product and not for the company. The
  plain load reads amounts for the whole company, so to it such a line
  looks like one the report does not have: Caterpillar's short-term debt
  was its short-term borrowings alone, without the long-term debt due
  within a year, which its balance sheet prints by business (ADR 0072). It
  is raised only where the report's own arithmetic says so (ADR 0073): a
  sum of the figure's statement adds the line and a line that was read,
  does not hold without the line, and holds with the line's parts added.
  That the sum names the line is not enough: in a combined report of a
  parent and its subsidiaries the list of sums names a subsidiary's lines
  too, and the parent's total holds without them. A row that reads the line
  ends the doubt, and so does "right as loaded"; a row that reads other tags
  and leaves the line out does not. Since ADR 0104 the sum is worked out
  also where another of its lines is stated only by a breakdown, as
  Insulet's receivables and accrued liabilities both are, and a line that
  was read is left out in part where its amount for the company is one of
  its parts, as Duke Energy's fuel beside its cost of natural gas.

- ``negative_quarter``: a quarter that the company's own years to date
  make negative, of a figure that cannot be: the year is below its first
  nine months. No such quarter is stored, and the screen reads no quarter
  by itself, so the doubt is about the two amounts the quarter lies
  between: two lines that are not the same line give it, and so does a
  company that states a year's amount again on another basis. Until
  ADR 0099 it was an amount that is ``impossible``, which no answer could
  settle where both reports print what the tags say.
- ``small_cost``: a gross profit made with a cost that is a small part of
  what the company spends to operate, where no line states the gross profit
  (ADR 0103). A company that lists its costs one by one has such a figure
  when one or two of the lines were read as its cost of revenue: FedEx's
  purchased transportation is 27 hundredths of its operating costs, and gave
  a gross margin of 75% beside an operating margin of 6%. A software company
  has one rightly, with its research and selling costs below a cost of
  revenue it prints. Only reading the statement tells the two apart. The
  margin is too high where the figure is wrong, and a gate asks for a high
  margin, so this is the doubt that keeps a wrong company off the shortlist.
  It is raised too, whatever the cost's size, where the statement prints a
  line of the company's staff or of operation and maintenance that the cost
  leaves out, and under 60 hundredths where the cost is not read from lines
  the company calls its cost of sales for the whole company (ADR 0105).
- ``interest_without_debt``: the debt total is answered "not printed",
  which the screen reads as no debt (ADR 0079), on a day that ends a period
  with interest: the company had borrowings, and the answer says only that
  no balance sheet shows the day (ADR 0106).

One kind is a figure that its meaning rules out, which no row settles as
right:

- ``net_beside_gross``: net interest expense read from a note, a segment
  table or a page, in a period whose income statement prints interest
  expense gross. Only "not printed" for the net figure ends it (ADR 0107).

A row of the agent settles a problem without an amount changing, where the
row says so: "not printed" settles an absent figure, "right as loaded"
settles a doubt, and "quarters missing" settles twelve months that no
report's quarters make up (``overrides``, ADR 0092). A figure that is wrong
is settled only by its amount.

A problem is *asked* when it is about what the screen reads: one of the ten
newest fiscal years, or the newest four quarters. The agent is given those.
A problem only in an older quarter is counted and not asked (ADR 0068).

What the check cannot see is said in ADR 0068: a figure that is there,
plausible, on its statement and wrong passes. The trial measures that with
an answer key.

Author: Emre Tezel
"""

import re
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence, Set
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from functools import partial
from itertools import product

from pyvalue.poc.companies import YEARLY_FORMS
from pyvalue.poc.filings import CompanyFilings, Report, statement_labels
from pyvalue.poc.load import Amount, Loaded, Source, sold_receivables_lines
from pyvalue.poc.mapping import PlainMapping, tag_key
from pyvalue.poc.overrides import AgentRow, RowKind, says
from pyvalue.poc.screen import TEN_YEARS, Need, needs, read_trailing, years_read
from pyvalue.poc.section import PrintedSection, printed_section
from pyvalue.poc.working_capital import (
    OPERATING_TOTALS,
    is_change_line,
    is_left_out,
    is_lending,
    is_one_line,
    is_own_total,
    names_own_total,
    own_sum_reading,
)
from pyvalue.sources.sec import StatementKind
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.checks import (
    ProfitSum,
    gross_profit_mismatch,
    is_absurd,
    is_impossible,
    profit_sum,
    sum_tolerance,
)
from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, Figure
from pyvalue.statements.load.report_view import STATEMENT_OF, rounding
from pyvalue.statements.load.years import Year
from pyvalue.statements.rules import EBIT_INPUTS

# A year is far off when it is this many times larger or smaller than both
# its neighbours...
FAR_FACTOR: int = 5
# ...while the neighbours are within this factor of each other: a spike that
# comes and goes, not a step the business took.
NEAR_FACTOR: int = 3
# The smallest neighbour the comparison is made with. Small figures of a
# young business jump for real.
FAR_FLOOR: int = 1_000_000

# The figures that measure the size of a business and do not jump for one
# year and come back. A profit, a tax charge, cash or debt can do so for
# real: a write-down, a tax reform, money raised for a purchase.
STEADY: frozenset[Figure] = frozenset(
    {
        Figure.REVENUE,
        Figure.COST_OF_REVENUE,
        Figure.GROSS_PROFIT,
        Figure.OPERATING_CASH_FLOW,
        Figure.DEPRECIATION_AMORTIZATION,
        Figure.CAPITAL_EXPENDITURE,
        Figure.TOTAL_ASSETS,
        Figure.CURRENT_ASSETS,
        Figure.CURRENT_LIABILITIES,
        Figure.LIABILITIES_AND_EQUITY,
    }
)

# A figure comes and goes when it has an amount in at least this many of the
# ten newest fiscal years, and none in another. With fewer, the line is one
# the company prints now and then, and nothing is to be found.
GAP_AT_LEAST: int = 3

# The statements, in words.
_STATEMENT_WORDS: dict[StatementKind, str] = {
    StatementKind.INCOME: "income statement",
    StatementKind.CASH_FLOW: "cash-flow statement",
    StatementKind.BALANCE_SHEET: "balance sheet",
}

# A gross profit is doubted where the cost it is made with is under this many
# hundredths of the company's operating costs (ADR 0103). The limit has to
# catch a carrier whose one or two lines were read as its cost of revenue:
# FedEx's purchased transportation is 27 hundredths of what it spends to
# operate, XPO's three lines are 25. It also catches a software company, whose
# printed cost of revenue is as small beside its research and selling costs;
# the agent tells the two apart on the statement.
SMALL_COST_HUNDREDTHS: int = 30

# A gross profit made from lines the company does not print as its cost of
# sales is doubted up to this many hundredths (ADR 0105): a cost read for a
# part of the company, or from lines called something else. Berkshire
# Hathaway's cost of sales without its insurance losses is 52 hundredths of
# what it spends to operate, a coffee chain's product costs without its
# stores' running costs 36, a utility's fuel and purchased power 34 to 57.
# Above it the lines read are the larger part of the costs whatever they are
# called, and reading the statement would rarely take the figure away.
BUILT_COST_HUNDREDTHS: int = 60

# The words by which a company calls a line its cost of sales. A line called
# so is the company's own statement of what its sales cost; a line called
# "Fuel" or "Purchased transportation" is one cost among those it lists.
_COST_OF_SALES_LABEL: re.Pattern[str] = re.compile(
    r"\bcosts? of (?:net |total )?(?:sales|revenues?|goods|products?|services?|merchandise)\b",
    re.IGNORECASE,
)

# The words of a line that holds costs by their nature, of the whole company:
# its staff, or the operation and maintenance of its plants and network. A
# statement that prints such a line lists its costs by what was bought and
# not by what it was bought for, so a gross profit read from its other lines
# leaves out the people and the upkeep that make what is sold: a utility's
# fuel beside its operation and maintenance, a carrier's purchased
# transportation beside its salaries (ADR 0103, ADR 0105).
_BY_NATURE_LABEL: re.Pattern[str] = re.compile(
    r"\b(?:salaries|wages|compensation|personnel|payroll|labor)\b"
    r"|\boperati(?:ons?|ng),? (?:and|&) maintenance\b"
    r"|\boperation, maintenance\b"
    r"|\bmaintenance (?:and|&) (?:other )?operati(?:ons?|ng)\b"
    r"|^(?:other )?operations?$|^maintenance$",
    re.IGNORECASE,
)
# Two lines that hold one of those words and are no such line. Pay in shares:
# a company that prints its costs by function shows it apart now and then.
# And "Taxes other than payroll and income taxes", International Paper's line
# of property taxes, which names the payroll to say what it leaves out.
_NOT_BY_NATURE: re.Pattern[str] = re.compile(
    r"\b(?:stock|share|equity)[- ]based\b|\btaxes other than\b", re.IGNORECASE
)

# The least interest of a period that says a company had borrowings in it
# (``_interest_without_debt``). Below it the line is a fee on a credit line
# nobody drew, or the interest on a lease: a quarter of the companies the
# check found on every US company paid under a million.
INTEREST_FLOOR: int = 1_000_000

# How a balance sheet's line of liabilities held for sale is named, whatever
# its vocabulary: the liabilities of a disposal group, or liabilities held
# for sale.
_HELD_FOR_SALE: re.Pattern[str] = re.compile(
    r"disposalgroup\w*liabilit|liabilit\w*disposalgroup|liabilit\w*heldforsale|heldforsale\w*liabilit",
    re.IGNORECASE,
)

# The debt total is doubted where the liabilities held for sale on its day
# are one part in this many of it or more. A business's borrowings are
# seldom more than a quarter of its liabilities, beside its payables, its
# accruals and its deferred taxes: under a fifth of the debt total, what is
# inside the line would move the total by less than the trial's tolerance
# of five hundredths. At a twentieth the check raised 72 of the 407 US
# companies, at a fifth 34.
HELD_FOR_SALE_ONE_IN: int = 5

# The breakdown by which a combined report of a parent and its subsidiaries
# gives a subsidiary's own lines.
_LEGAL_ENTITY: str = "dei:LegalEntityAxis"

# How far pretax income less income tax may be from net income and still
# hold: a two-hundredth of pretax income. The amounts are rounded, and small
# lines stand between the two profits.
_PROFIT_TOLERANCE: int = 200


class ProblemKind(StrEnum):
    """What a problem is."""

    ABSENT = "absent"
    NO_TRAILING = "no_trailing_twelve_months"
    IMPOSSIBLE = "impossible"
    DOES_NOT_ADD_UP = "does_not_add_up"
    FAR_OFF = "far_off"
    COMES_AND_GOES = "comes_and_goes"
    OFF_STATEMENT = "off_statement"
    LINE_LEFT_OUT = "line_left_out"
    NEGATIVE_QUARTER = "negative_quarter"
    SMALL_COST = "small_cost"
    INTEREST_WITHOUT_DEBT = "interest_without_debt"
    NET_BESIDE_GROSS = "net_beside_gross"
    DEBT_HELD_FOR_SALE = "debt_held_for_sale"


@dataclass(frozen=True, slots=True)
class Problem:
    """One thing wrong with a company's figures.

    Attributes:
        figure: The figure it is about.
        kind: What it is.
        first_day: The first day of the period; None for a day of the
            balance sheet, and for the trailing twelve months.
        last_day: The last day of the period, or the day.
        amount: The amount it is about, where there is one.
        detail: What else a reader needs, in words.
        asked: Whether it is about what the screen reads, and so put to the
            agent.
    """

    figure: Figure
    kind: ProblemKind
    first_day: date | None
    last_day: date
    amount: int | None
    detail: str
    asked: bool

    @property
    def key(self) -> tuple[Figure, ProblemKind, date | None, date]:
        """What makes two problems the same one: the figure, the kind and the period.

        A row can change a problem's amount without mending it: the problem
        is then still there.
        """
        return self.figure, self.kind, self.first_day, self.last_day

    @property
    def place(self) -> tuple[str, date, date, str]:
        """Where the problem stands in a list: by figure, then by period, then by kind.

        A day of the balance sheet has no first day, so the last day comes
        first and the first day counts as the earliest there is.
        """
        return self.figure.value, self.last_day, self.first_day or date.min, self.kind.value


def is_far_off(before: int | None, value: int | None, after: int | None) -> bool:
    """Say whether a year's amount is far from both its neighbours, which are close.

    All three are positive: a figure that changes sign is not judged here.

    Args:
        before: The amount of the year before, or None.
        value: The amount of the year.
        after: The amount of the year after, or None.
    """
    if before is None or value is None or after is None:
        return False
    low, high = min(before, after), max(before, after)
    if low < FAR_FLOOR or value <= 0 or high > low * NEAR_FACTOR:
        return False
    return value >= high * FAR_FACTOR or value * FAR_FACTOR <= low


def is_small_cost(revenue: int, gross: int, operating: int) -> bool:
    """Say whether a gross profit is made with a small part of the operating costs (ADR 0103).

    The cost is revenue less gross profit, and the operating costs are
    revenue less operating profit: everything the company spends above its
    operating line. Nothing is said where revenue or the operating costs are
    not above zero, or the cost is negative: other checks judge those.

    Args:
        revenue: Revenue of the period.
        gross: Gross profit of the period.
        operating: Operating profit of the period.
    """
    cost = revenue - gross
    costs = revenue - operating
    if revenue <= 0 or costs <= 0 or cost < 0:
        return False
    return cost * 100 < costs * SMALL_COST_HUNDREDTHS


def _names(need: Need) -> str:
    """The figures that serve as an input, in words."""
    return " nor ".join(figure.value for figure in need.any_of)


def _waived(need: Need, last_day: date, rows: Sequence[AgentRow]) -> bool:
    """Say whether the agent has answered that the company prints no such line.

    The answer is a row "not printed" for the input's first figure, the one
    its case is about. It is not a problem any more: it is a decision, kept
    in the file and listed for reading.
    """
    return says(rows, need.any_of[0], last_day, RowKind.NOT_PRINTED)


def _no_twelve_months(figure: Figure, newest: date, rows: Sequence[AgentRow]) -> bool:
    """Say whether the agent has settled that a figure's newest twelve months cannot be formed.

    Two answers settle it. "Not printed" says the company prints no such
    line in the newest period. "Quarters missing" says a quarter of the
    twelve months is given by no report, though the line is printed
    elsewhere: once a year, or in the newest quarter and not in the one
    before (ADR 0092). Either way nothing is left to ask, and what the gate
    reads in the twelve months' place is the scorecard's to say.
    """
    return says(rows, figure, newest, RowKind.NOT_PRINTED, RowKind.QUARTERS_MISSING)


def _first(loaded: Loaded, need: Need, year: Year) -> Amount | None:
    """An input's amount for a fiscal year: that of the first of its figures that has one."""
    for figure in need.any_of:
        amount = loaded.in_year(figure, year)
        if amount is not None:
            return amount
    return None


def _absent(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The inputs a gate reads that have no amount: by fiscal year, and for the newest period."""
    found: list[Problem] = []
    closed = loaded.closed
    for need in needs():
        subject = need.any_of[0]
        for year in closed[len(closed) - min(years_read(need), len(closed)) :]:
            assert year.last_day is not None
            if _first(loaded, need, year) is None and not _waived(need, year.last_day, rows):
                first_day = None if need.is_balance else year.first_day
                found.append(
                    Problem(
                        subject,
                        ProblemKind.ABSENT,
                        first_day,
                        year.last_day,
                        None,
                        f"no {need.name} for the fiscal year: neither {_names(need)}"
                        if len(need.any_of) > 1
                        else f"no {need.name} for the fiscal year",
                        True,
                    )
                )
        newest = loaded.balance_day if need.is_balance else loaded.as_of
        if not read_trailing(need) or newest is None or _no_twelve_months(subject, newest, rows):
            continue
        if any(figure in loaded.by_year_only for figure in need.any_of):
            # The twelve months give way to the year by a rule (ADR 0131):
            # nothing is left to ask.
            continue
        if all(loaded.trailing(figure) is None for figure in need.any_of):
            words = (
                "on the newest balance sheet"
                if need.is_balance
                else "for the trailing twelve months"
            )
            found.append(
                Problem(
                    subject,
                    ProblemKind.NO_TRAILING,
                    None,
                    newest,
                    None,
                    f"no {need.name} {words}",
                    True,
                )
            )
    return found


def _ebit_line_absent(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The lines EBIT lacks, where an input it reads for has no amount at all (ADR 0081).

    Operating profit is the operating line a company prints or EBIT, which is
    worked out, not read, so the check of what a gate reads never asks for a
    line EBIT lacks. Where neither reading has an amount, each line of EBIT
    with none is raised, whether or not the operating line is answered yet:
    otherwise the answer "not printed" would make these problems new, and be
    refused for it. A line the agent has answered is not printed is not,
    and for the newest twelve months neither is one whose quarters it has
    answered are missing (ADR 0092).
    """
    found: list[Problem] = []
    closed = loaded.closed
    newest = loaded.as_of
    for need in needs():
        if Figure.EBIT not in need.any_of:
            continue
        # Each period the input is read for and has no amount, with the
        # amount of a figure for that period.
        periods: list[tuple[date | None, date, ProblemKind, Callable[[Figure], Amount | None]]] = []
        for year in closed[len(closed) - min(years_read(need), len(closed)) :]:
            assert year.last_day is not None
            if _first(loaded, need, year) is None:
                periods.append(
                    (
                        year.first_day,
                        year.last_day,
                        ProblemKind.ABSENT,
                        partial(_in_year, loaded, year),
                    )
                )
        if (
            read_trailing(need)
            and newest is not None
            and all(loaded.trailing(figure) is None for figure in need.any_of)
        ):
            periods.append((None, newest, ProblemKind.NO_TRAILING, loaded.trailing))
        for first_day, last_day, kind, amount_of in periods:
            words = "fiscal year" if kind is ProblemKind.ABSENT else "trailing twelve months"
            for line in EBIT_INPUTS:
                settled = (
                    _no_twelve_months(line, last_day, rows)
                    if kind is ProblemKind.NO_TRAILING
                    else says(rows, line, last_day, RowKind.NOT_PRINTED)
                )
                if amount_of(line) is None and not settled:
                    found.append(
                        Problem(
                            line,
                            kind,
                            first_day,
                            last_day,
                            None,
                            f"no {line.value.replace('_', ' ')} for the {words}: operating "
                            "profit is EBIT where no operating line is printed, and EBIT needs it",
                            True,
                        )
                    )
    return found


def _in_year(loaded: Loaded, year: Year, figure: Figure) -> Amount | None:
    """A figure's amount for a fiscal year, with the year first, for ``partial``."""
    return loaded.in_year(figure, year)


def _is_read(loaded: Loaded, first_day: date | None, last_day: date) -> bool:
    """Say whether the screen reads a period: a newest year, or inside the newest four quarters."""
    recent = loaded.closed[-TEN_YEARS:]
    if first_day is None:
        return last_day == loaded.balance_day or any(year.last_day == last_day for year in recent)
    if any(year.first_day == first_day and year.last_day == last_day for year in recent):
        return True
    trailing_from = loaded.trailing_first_day()
    return trailing_from is not None and last_day >= trailing_from


def _impossible(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The amounts that cannot be true, and the quarters two years to date make negative.

    A negative amount a report states for a figure that cannot be negative,
    and a stored amount that is absurd, are impossible. A quarter that is
    negative as the difference of two years to date is a doubt, which "right
    as loaded" settles: both amounts can be what the company printed
    (ADR 0099).
    """
    found: list[Problem] = []
    for negative in loaded.negatives:
        if negative.stated:
            kind, detail = ProblemKind.IMPOSSIBLE, "a report states a negative amount"
        elif says(rows, negative.figure, negative.last_day, RowKind.AS_LOADED):
            continue
        else:
            kind = ProblemKind.NEGATIVE_QUARTER
            detail = "the difference of two years to date is negative"
        found.append(
            Problem(
                negative.figure,
                kind,
                negative.first_day,
                negative.last_day,
                negative.value,
                detail,
                _is_read(loaded, negative.first_day, negative.last_day),
            )
        )
    for figure, figure_rows in loaded.rows.items():
        for row in figure_rows:
            if is_absurd(row.value) or is_impossible(figure, row.value):
                detail = (
                    "too large to be a figure" if is_absurd(row.value) else "cannot be negative"
                )
                found.append(
                    Problem(
                        figure,
                        ProblemKind.IMPOSSIBLE,
                        row.first_day,
                        row.last_day,
                        row.value,
                        detail,
                        _is_read(loaded, row.first_day, row.last_day),
                    )
                )
    return found


def _does_not_add_up(loaded: Loaded) -> list[Problem]:
    """The figures of a fiscal year, or of the newest balance sheet, that contradict each other."""
    found: list[Problem] = []

    def differs(
        figure: Figure, first_day: date | None, last_day: date, amount: int, why: str
    ) -> None:
        found.append(
            Problem(figure, ProblemKind.DOES_NOT_ADD_UP, first_day, last_day, amount, why, True)
        )

    for year in loaded.closed[-TEN_YEARS:]:
        assert year.last_day is not None
        revenue = loaded.in_year(Figure.REVENUE, year)
        cost = loaded.in_year(Figure.COST_OF_REVENUE, year)
        gross = loaded.in_year(Figure.GROSS_PROFIT, year)
        # A gross profit worked out from the two agrees with them by its
        # making; only a printed one can contradict them.
        if (
            revenue is not None
            and cost is not None
            and gross is not None
            and not gross.worked_out
            and gross_profit_mismatch(revenue.value, cost.value, gross.value)
        ):
            differs(
                Figure.GROSS_PROFIT,
                year.first_day,
                year.last_day,
                gross.value,
                f"revenue {revenue.value} less cost of revenue {cost.value} is "
                f"{revenue.value - cost.value}",
            )

        pretax = loaded.in_year(Figure.PRETAX_INCOME, year)
        tax = loaded.in_year(Figure.INCOME_TAX, year)
        net = loaded.in_year(Figure.NET_INCOME, year)
        if pretax is not None and tax is not None and net is not None:
            tolerance = max(abs(pretax.value) // _PROFIT_TOLERANCE, 1)
            turned = {
                ProfitSum.PRETAX_TURNED: Figure.PRETAX_INCOME,
                ProfitSum.TAX_TURNED: Figure.INCOME_TAX,
                ProfitSum.NET_TURNED: Figure.NET_INCOME,
            }.get(profit_sum(pretax.value, tax.value, net.value, tolerance) or ProfitSum.AS_TYPED)
            # A sum that holds in no way is no finding: a discontinued
            # business stands between the two profits (ADR 0059).
            if turned is not None:
                amount = loaded.in_year(turned, year)
                assert amount is not None
                differs(
                    turned,
                    year.first_day,
                    year.last_day,
                    amount.value,
                    f"pretax income {pretax.value} less income tax {tax.value} gives net income "
                    f"{net.value} only with the sign of {turned.value} turned",
                )

    days = [year.last_day for year in loaded.closed[-TEN_YEARS:] if year.last_day is not None]
    if loaded.balance_day is not None and loaded.balance_day not in days:
        days.append(loaded.balance_day)
    for day in days:
        assets = loaded.on_day(Figure.TOTAL_ASSETS, day)
        both_sides = loaded.on_day(Figure.LIABILITIES_AND_EQUITY, day)
        current = loaded.on_day(Figure.CURRENT_ASSETS, day)
        cash = loaded.on_day(Figure.CASH, day)
        if assets is not None and both_sides is not None and assets.value != both_sides.value:
            differs(
                Figure.TOTAL_ASSETS,
                None,
                day,
                assets.value,
                f"liabilities and equity are {both_sides.value}",
            )
        if assets is not None and current is not None and current.value > assets.value:
            differs(
                Figure.CURRENT_ASSETS, None, day, current.value, f"total assets are {assets.value}"
            )
        if cash is not None and current is not None and cash.value > current.value:
            differs(Figure.CASH, None, day, cash.value, f"current assets are {current.value}")
    return found


def _far_off(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The years of a steady figure far from both their neighbours."""
    found: list[Problem] = []
    closed = loaded.closed
    first_read = max(len(closed) - TEN_YEARS, 0)
    for figure in sorted(STEADY & set(loaded.rows)):
        amounts = [loaded.in_year(figure, year) for year in closed]
        for index in range(max(first_read, 1), len(closed) - 1):
            before, value, after = amounts[index - 1], amounts[index], amounts[index + 1]
            if before is None or value is None or after is None:
                continue
            if len({before.currency, value.currency, after.currency}) != 1:
                continue
            year = closed[index]
            assert year.last_day is not None
            if says(rows, figure, year.last_day, RowKind.AS_LOADED):
                continue
            if is_far_off(before.value, value.value, after.value):
                found.append(
                    Problem(
                        figure,
                        ProblemKind.FAR_OFF,
                        None if figure in BALANCE_SHEET_FIGURES else year.first_day,
                        year.last_day,
                        value.value,
                        f"the year before {before.value}, the year after {after.value}",
                        True,
                    )
                )
    return found


def _comes_and_goes(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The figures no gate reads directly that have an amount in some years and none in others.

    A figure a gate reads is left to ``absent``, which says the same of it
    for every year the gate reads. A figure that is only ever worked out
    follows its inputs, and is not judged by itself.
    """
    found: list[Problem] = []
    # A last resort is read by a gate too (ADR 0076): whether it is there
    # shows in the gate, where a company prints nothing better.
    read_by_a_gate = {figure for need in needs() for figure in need.served_by}
    years = loaded.closed[-TEN_YEARS:]
    for figure in sorted(set(loaded.rows) - read_by_a_gate):
        amounts = [loaded.in_year(figure, year) for year in years]
        there = [amount for amount in amounts if amount is not None]
        if len(there) < GAP_AT_LEAST or all(amount.worked_out for amount in there):
            continue
        for year, amount in zip(years, amounts, strict=True):
            assert year.last_day is not None
            if amount is not None:
                continue
            if says(rows, figure, year.last_day, RowKind.NOT_PRINTED, RowKind.AS_LOADED):
                continue
            found.append(
                Problem(
                    figure,
                    ProblemKind.COMES_AND_GOES,
                    None if figure in BALANCE_SHEET_FIGURES else year.first_day,
                    year.last_day,
                    None,
                    f"an amount in {len(there)} of the {len(years)} newest fiscal years, "
                    "and none in this one",
                    True,
                )
            )
    return found


def _last_resort_by_part(
    filings: CompanyFilings, loaded: Loaded, mapping: PlainMapping, rows: Sequence[AgentRow]
) -> list[Problem]:
    """The years a last resort has no amount for, though a report states its tag by a part.

    A last resort is not judged for coming and going: whether it is there
    shows in its gate, where a company prints nothing better (ADR 0076). One
    hole is asked about all the same, because the reports themselves fill
    it: a fiscal year for which a report states a tag of the figure only for
    a part of the company. Edwards Lifesciences' non-operating income of
    2020 and 2021 is printed in its segment note and tagged for the
    reconciling items alone, where its newer reports tag the line for the
    company (ADR 0111). The plain load reads no part, so the year stayed
    empty beside years that have the line.

    Raised only where the figure has an amount in another of the ten years:
    a company that states the tag by part in every year has no line of its
    own to compare. "Not printed" and "right as loaded" settle it, as does
    an amount.
    """
    found: list[Problem] = []
    years = loaded.closed[-TEN_YEARS:]
    last_resorts = sorted({figure for need in needs() for figure in need.last_resort})
    for figure in last_resorts:
        keys = {tag_key(term.tag) for reading in mapping.get(figure, ()) for term in reading.terms}
        amounts = [loaded.in_year(figure, year) for year in years]
        if not keys or all(amount is None for amount in amounts):
            continue
        for year, amount in zip(years, amounts, strict=True):
            assert year.last_day is not None
            if amount is not None:
                continue
            if says(rows, figure, year.last_day, RowKind.NOT_PRINTED, RowKind.AS_LOADED):
                continue
            period = (year.first_day, year.last_day)
            stated = next(
                (
                    tag
                    for report in filings.reports
                    for key in sorted(keys)
                    if (tag := report.only_by_part.get((key, *period))) is not None
                ),
                None,
            )
            if stated is None:
                continue
            found.append(
                Problem(
                    figure,
                    ProblemKind.COMES_AND_GOES,
                    year.first_day,
                    year.last_day,
                    None,
                    f"no amount in this year, though a report states {stated} for it, only for "
                    "parts of the company",
                    True,
                )
            )
    return found


def _line(source: Source) -> str:
    """What line an amount's source is: its tag, with the part it is read for, or a page's line.

    A company's own tag is one line whatever prefix a report gives it
    (``tag_key``).
    """
    if source.fact is None:
        return source.written
    key = tag_key(source.fact.tag)
    return key if source.fact.breakdown is None else f"{key}[{source.fact.breakdown}]"


def _is_one_line(loaded: Loaded, amount: Amount) -> bool:
    """Say whether an amount is a line the company prints, and is not made from several.

    Each of its rows then rests on one line: a quarter cut out of two years
    to date rests on two facts of the same line. A gross profit worked out
    as revenue less cost rests on two lines or more, and so does one a row
    of the agent builds.
    """
    return all(len({_line(loaded.sources[fact]) for fact in row.facts}) == 1 for row in amount.rows)


def _cost_sources(loaded: Loaded, revenue: Amount, gross: Amount) -> list[Source]:
    """The lines a gross profit takes away from revenue: what it rests on beside the revenue's.

    A gross profit worked out from revenue and cost of revenue rests on the
    lines of both, and one a row of the agent builds on the lines the row
    names. What is not a line of the revenue figure is its cost.
    """
    of_revenue = {_line(loaded.sources[fact]) for row in revenue.rows for fact in row.facts}
    return [
        source
        for row in gross.rows
        for source in (loaded.sources[fact] for fact in row.facts)
        if _line(source) not in of_revenue
    ]


def _by_nature_left_out(
    filings: CompanyFilings, cost: Sequence[Source], labels: dict[int, dict[str, str]]
) -> str | None:
    """Return the label of a line of costs by their nature that a cost leaves out; None if none.

    Looked for in each report the cost rests on, among the lines its income
    statement prints, for the periods the cost was read for: a line of the
    company's staff, or of operation and maintenance (``_BY_NATURE_LABEL``),
    with an amount for the company or for parts of it, that is not one of
    the cost's own lines.

    Args:
        filings: The company's reports.
        cost: What the cost rests on.
        labels: The labels of the income statements read so far, by the
            report's place: filled as reports are looked at.
    """
    read: dict[tuple[int, date | None, date], set[str]] = {}
    for source in cost:
        if source.fact is not None:
            place = (source.report, source.fact.start, source.fact.end)
            read.setdefault(place, set()).add(tag_key(source.fact.tag))
    for (rank, first_day, last_day), counted in sorted(
        read.items(), key=lambda each: (each[0][0], each[0][2])
    ):
        report = filings.reports[rank]
        if rank not in labels:
            labels[rank] = statement_labels(report, StatementKind.INCOME)
        for tag, label in labels[rank].items():
            key = tag_key(tag)
            if key in counted or not _BY_NATURE_LABEL.search(label):
                continue
            if _NOT_BY_NATURE.search(label):
                continue
            stated = (key, first_day, last_day)
            if stated in report.facts or stated in report.only_by_part:
                return label
    return None


def _is_own_cost_of_sales(
    filings: CompanyFilings, cost: Sequence[Source], labels: dict[int, dict[str, str]]
) -> bool:
    """Say whether a cost is read from lines the company prints as its cost of sales.

    Each line is then stated for the company as a whole, stands on the
    income statement of its report, and is called a cost of sales, of
    revenue, of goods, of products or of services there. A number quoted
    from a page, a line of a note and a line read for a part of the company
    are not such lines: only reading the statement says what they are.
    """
    if not cost:
        return False
    for source in cost:
        if source.fact is None or source.fact.breakdown is not None:
            return False
        if source.report not in labels:
            labels[source.report] = statement_labels(
                filings.reports[source.report], StatementKind.INCOME
            )
        label = labels[source.report].get(source.fact.tag)
        if label is None or not _COST_OF_SALES_LABEL.search(label):
            return False
    return True


def _small_cost(filings: CompanyFilings, loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The gross profits that may count too little as their cost (ADR 0103, ADR 0105).

    Judged for every period the gross-margin gates read: the ten newest
    fiscal years, and the trailing twelve months where the newest report is
    a quarterly one. Operating profit is the input the gates read in gross
    profit's place (ADR 0083): the operating line, or EBIT.

    A gross profit the company prints is its own, and is not doubted. One
    that is made from revenue and a cost is doubted in three cases:

    - the cost is under 30 hundredths of the operating costs, whatever it is
      read from (ADR 0103);
    - the income statement prints a line of costs by their nature, of the
      company's staff or of operation and maintenance, that the cost leaves
      out, whatever the cost's size: a utility's fuel beside its operation
      and maintenance (ADR 0105);
    - the cost is under 60 hundredths of the operating costs and is not read
      from lines the company prints as its cost of sales for the whole
      company (ADR 0105).

    "Right as loaded" settles the doubt for the periods the row holds for.

    Nothing is raised where the agent has answered "not printed" for gross
    profit in a period the gates read: they then read the operating margin
    for every period (ADR 0100), or stay open for a period with neither an
    amount nor the answer, and a gross profit of another year is read by
    nothing.
    """
    need = next(each for each in needs() if Figure.GROSS_PROFIT in each.any_of)
    stand_in = need.in_place_where_not_printed
    assert stand_in is not None
    periods: list[tuple[date | None, date, Callable[[Figure], Amount | None]]] = []
    for year in loaded.closed[-TEN_YEARS:]:
        assert year.last_day is not None
        periods.append((year.first_day, year.last_day, partial(_in_year, loaded, year)))
    newest = loaded.as_of
    # The newest period is the last fiscal year where the newest report is
    # the yearly one: it is then judged once.
    if newest is not None and all(last_day != newest for _, last_day, _ in periods):
        periods.append((None, newest, loaded.trailing))
    if any(
        says(rows, Figure.GROSS_PROFIT, last_day, RowKind.NOT_PRINTED) for _, last_day, _ in periods
    ):
        return []
    found: list[Problem] = []
    # The labels of the income statements looked at, by the report's place.
    labels: dict[int, dict[str, str]] = {}
    for first_day, last_day, amount_of in periods:
        revenue = amount_of(Figure.REVENUE)
        gross = amount_of(Figure.GROSS_PROFIT)
        operating = next(
            (amount for figure in stand_in.any_of if (amount := amount_of(figure)) is not None),
            None,
        )
        if revenue is None or gross is None or operating is None:
            continue
        if len({revenue.currency, gross.currency, operating.currency}) != 1:
            continue
        if _is_one_line(loaded, gross):
            continue
        if says(rows, Figure.GROSS_PROFIT, last_day, RowKind.AS_LOADED):
            continue
        cost = revenue.value - gross.value
        costs = revenue.value - operating.value
        if revenue.value <= 0 or costs <= 0 or cost < 0:
            continue
        read_from = _cost_sources(loaded, revenue, gross)
        share = (
            f"a cost of {cost}, which is {cost * 100 // costs}% of the operating costs of {costs}"
        )
        left_out = _by_nature_left_out(filings, read_from, labels)
        if is_small_cost(revenue.value, gross.value, operating.value):
            detail = f"made with {share}: no line states the gross profit"
        elif left_out is not None:
            detail = (
                f"made with {share}, from a statement that lists costs by their nature: it "
                f"prints the line '{left_out}', which the figure leaves out"
            )
        elif cost * 100 < costs * BUILT_COST_HUNDREDTHS and not _is_own_cost_of_sales(
            filings, read_from, labels
        ):
            detail = (
                f"made with {share}, read from lines the company does not print as its cost "
                "of sales for the whole company"
            )
        else:
            continue
        found.append(
            Problem(
                Figure.GROSS_PROFIT,
                ProblemKind.SMALL_COST,
                first_day,
                last_day,
                gross.value,
                detail,
                True,
            )
        )
    return found


def _interest_without_debt(loaded: Loaded, rows: Sequence[AgentRow]) -> list[Problem]:
    """The days debt is answered "not printed" on, in a period that has interest (ADR 0106).

    Debt answered "not printed" is no debt for the screen (ADR 0079): a
    company without borrowings prints no debt line. A company that paid
    interest in the year had borrowings, so the answer says only that no
    balance sheet shows the day: Bloom Energy and Evergy had billions of
    debt at the end of 2016, which their selected data of five years
    prints. Judged for the ten newest fiscal years, by the interest of the
    year that ends on the day, and for the newest balance sheet by the
    interest of the newest twelve months.

    An amount for the day ends it: a page amount stands where a row says
    "not printed". So does "right as loaded" for the debt total, where the
    interest is not on borrowings: on a tax, a lease or a customer's
    deposit.
    """
    found: list[Problem] = []
    periods: list[tuple[date, Callable[[Figure], Amount | None]]] = []
    for year in loaded.closed[-TEN_YEARS:]:
        assert year.last_day is not None
        periods.append((year.last_day, partial(_in_year, loaded, year)))
    newest = loaded.balance_day
    if newest is not None and all(day != newest for day, _ in periods):
        periods.append((newest, loaded.trailing))
    for day, amount_of in periods:
        if loaded.on_day(Figure.TOTAL_DEBT, day) is not None:
            continue
        if not says(rows, Figure.TOTAL_DEBT, day, RowKind.NOT_PRINTED):
            continue
        if says(rows, Figure.TOTAL_DEBT, day, RowKind.AS_LOADED):
            continue
        interest = amount_of(Figure.INTEREST_EXPENSE) or amount_of(Figure.NET_INTEREST_EXPENSE)
        if interest is None or interest.value < INTEREST_FLOOR:
            continue
        found.append(
            Problem(
                Figure.TOTAL_DEBT,
                ProblemKind.INTEREST_WITHOUT_DEBT,
                None,
                day,
                None,
                "debt is answered not printed, which the screen reads as no debt, and the "
                f"period that ends on this day has interest of {interest.value}",
                True,
            )
        )
    return found


def _debt_held_for_sale(
    filings: CompanyFilings, loaded: Loaded, rows: Sequence[AgentRow]
) -> list[Problem]:
    """The debt totals beside liabilities held for sale that may hold borrowings (ADR 0110).

    A company that is selling a business moves that business's liabilities,
    its borrowings among them, to one line of the balance sheet, liabilities
    held for sale. The debt total is the debt lines, and so leaves those
    borrowings out: Sempra's debt lines are 35,021 million at the end of
    2025, and 8,155 more stand inside its liabilities held for sale. A debt
    that is too low passes the leverage gate.

    Judged for the ten newest fiscal years and the newest balance sheet,
    where the balance sheet of a report the debt total rests on prints such
    a line of a fifth of the total or more. Code cannot see what the
    line holds: the note on the business does.

    "Right as loaded" for the debt total settles it, where the line holds no
    borrowings. So does a row of the agent that reads the debt total on the
    day: the agent has then named the lines.
    """
    found: list[Problem] = []
    days = [year.last_day for year in loaded.closed[-TEN_YEARS:] if year.last_day is not None]
    if loaded.balance_day is not None and loaded.balance_day not in days:
        days.append(loaded.balance_day)
    reading = {RowKind.READ_AS, RowKind.READ_ALL}
    for day in days:
        debt = loaded.on_day(Figure.TOTAL_DEBT, day)
        if debt is None or debt.value <= 0:
            continue
        if says(rows, Figure.TOTAL_DEBT, day, RowKind.AS_LOADED):
            continue
        if any(
            row.figure is Figure.TOTAL_DEBT and row.kind in reading and row.covers(day)
            for row in rows
        ):
            continue
        held = 0
        for rank in sorted(
            {loaded.sources[fact].report for row in debt.rows for fact in row.facts}
        ):
            report = filings.reports[rank]
            of_report = 0
            for tag in report.view.lines.get(StatementKind.BALANCE_SHEET, ()):
                if _HELD_FOR_SALE.search(tag.rpartition(":")[2]):
                    fact = report.facts.get((tag_key(tag), None, day))
                    if fact is not None:
                        of_report += fact.value
            held = max(held, of_report)
        if held * HELD_FOR_SALE_ONE_IN < debt.value:
            continue
        found.append(
            Problem(
                Figure.TOTAL_DEBT,
                ProblemKind.DEBT_HELD_FOR_SALE,
                None,
                day,
                debt.value,
                f"the balance sheet prints liabilities held for sale of {held}, which may hold "
                "borrowings that the debt lines do not",
                True,
            )
        )
    return found


def _net_beside_gross(filings: CompanyFilings, loaded: Loaded) -> list[Problem]:
    """The net interest figures read from beside an income statement that prints interest gross.

    Net interest expense is the figure of a company that prints only the net
    line on its income statement. Where the statement prints interest
    expense gross, that line is the interest figure, and a net figure made
    from a note, a segment table or a line of the discussion is not the
    statement's: Rockwell Automation's "Interest expense, net" of its
    segment note, and Duke Energy's interest expense less an interest income
    only a note gives (ADR 0107). Judged for the ten newest fiscal years and
    the newest period: interest expense rests on lines the income statement
    of its report shows, and the net figure of the same period rests on a
    line the income statement of its report does not show, or on a number
    of a page.

    Each line is held against the statement of the report it is read from,
    not of any report: Fiserv printed interest expense on its statement to
    2022 and only "Interest expense, net" since, with the gross figure in a
    note. A report whose income statement was not told apart says nothing.

    Only the figure's absence ends it: "not printed" for net interest
    expense in those periods. A row cannot settle it as right, because the
    figure's meaning rules the amount out.
    """

    def on_its_statement(source: Source) -> bool | None:
        # None where the report's income statement was not told apart.
        lines = filings.reports[source.report].view.lines.get(StatementKind.INCOME)
        if not lines:
            return None
        return source.fact is not None and source.fact.tag in lines

    def sources(amount: Amount) -> list[Source]:
        return [loaded.sources[fact] for row in amount.rows for fact in row.facts]

    found: list[Problem] = []
    periods: list[tuple[date | None, date, Callable[[Figure], Amount | None]]] = []
    for year in loaded.closed[-TEN_YEARS:]:
        assert year.last_day is not None
        periods.append((year.first_day, year.last_day, partial(_in_year, loaded, year)))
    newest = loaded.as_of
    if newest is not None and all(last_day != newest for _, last_day, _ in periods):
        periods.append((None, newest, loaded.trailing))
    for first_day, last_day, amount_of in periods:
        net = amount_of(Figure.NET_INTEREST_EXPENSE)
        gross = amount_of(Figure.INTEREST_EXPENSE)
        if net is None or gross is None or net.worked_out:
            continue
        if not all(on_its_statement(source) is True for source in sources(gross)):
            continue
        beside = [source.written for source in sources(net) if on_its_statement(source) is False]
        if not beside:
            continue
        found.append(
            Problem(
                Figure.NET_INTEREST_EXPENSE,
                ProblemKind.NET_BESIDE_GROSS,
                first_day,
                last_day,
                net.value,
                f"read from {', '.join(dict.fromkeys(beside))}, which the income statement "
                f"does not show, while it prints interest expense gross, {gross.value}",
                True,
            )
        )
    return found


def _stated_amounts(loaded: Loaded) -> Iterator[tuple[Figure, date | None, date, Amount]]:
    """Give the amounts the screen reads that tags state, each with its figure and its period.

    Every figure's amount for each of the ten newest fiscal years and for
    the newest period. An amount a rule worked out is not given: it follows
    its inputs, and is judged through them.
    """
    for figure in sorted(loaded.rows):
        is_balance = figure in BALANCE_SHEET_FIGURES
        days: set[date] = set()
        for year in loaded.closed[-TEN_YEARS:]:
            assert year.last_day is not None
            amount = loaded.in_year(figure, year)
            if amount is not None and not amount.worked_out:
                yield figure, None if is_balance else year.first_day, year.last_day, amount
                days.add(year.last_day)
        newest = loaded.trailing(figure)
        if newest is not None and not newest.worked_out:
            last_day = newest.rows[-1].last_day
            # The newest period is the last fiscal year where the newest
            # report is the yearly one: it is then judged once.
            if last_day not in days:
                yield figure, None, last_day, newest


# Words of a tag for money paid into a pension or benefit plan. The author
# left such a line out of working capital on 2026-12-24, wherever a statement
# prints it: the plan's cost is in the profit already (ADR 0119).
_BENEFIT_PLAN: tuple[str, ...] = ("pension", "postretirement", "benefitplan", "definedbenefit")

# Words of a tag for a line that is no change in working capital though a
# statement prints it among its changes: a gain or a loss, a deferred tax, a
# provision, the earnings of an investee, lending, the cash flow of
# discontinued operations, the effect of exchange rates. The check does not
# ask about such a line (ADR 0119).
_NEVER_WORKING_CAPITAL: tuple[str, ...] = (
    *_BENEFIT_PLAN,
    "gainloss",
    "unrealized",
    "deferredincometax",
    "provisionfor",
    "equitymethod",
    "originat",
    "loans",
    "discontinuedoperations",
    "effectofexchangerate",
)


# Words of a tag for lending, which is no working capital wherever a page
# prints it: Block prints the loans it makes and what it collects on them
# among its changes.
_LENDING: tuple[str, ...] = ("originat", "loans")


def _is_asked_for(tag: str, printed: PrintedSection | None) -> bool:
    """Say whether a line of the section that the figure does not read is asked about.

    By the outline, no line whose tag is of a kind the meaning leaves out
    or that is no change in working capital: the outline places many such
    lines among the changes that the page prints above them. By the page
    the section is the page's own, so every line of it is asked for but
    what the meaning leaves out by the tag's words: income taxes, lending,
    restricted cash and investments. The author's rule counts a line
    "whatever its tag" (ADR 0119): Consolidated Edison's allowance for
    uncollectible accounts, printed beside its receivables under a tag for
    a provision. A line the page names as a pension or benefit plan's or
    as income taxes is not among the page's counted lines at all
    (``PrintedSection``).
    """
    name = tag.lower()
    if printed is None:
        return not is_left_out(tag) and not any(word in name for word in _NEVER_WORKING_CAPITAL)
    return not is_left_out(tag) and not any(word in name for word in _LENDING)


# How a statement names a change in an asset or a liability where it prints
# no heading over such lines: "Net change in accrued compensation and other
# accrued liabilities", "(Increase) decrease in receivables".
_CALLED_A_CHANGE: re.Pattern[str] = re.compile(
    r"^\W*(net\s+)?(changes?|increase|decrease|\(increase\)|\(decrease\))\b", re.IGNORECASE
)
# What such a name is a change of where the line is no working capital: a
# value, a deferred tax, an allowance, an investment, a benefit plan.
_NOT_AN_ASSET_OR_LIABILITY: re.Pattern[str] = re.compile(
    r"fair value|income tax|deferred tax|valuation|unrealized|derivative|contingent|earn-?out|"
    r"warrant|allowance|provision|investment|insurance|pension|retirement|benefit",
    re.IGNORECASE,
)


def _called_a_change(
    report: Report, amount: Amount, read: Set[str], period: tuple[date | None, date]
) -> list[Problem]:
    """The lines a statement without a section calls a change that the figure does not read.

    About one statement in twelve prints its changes in assets and
    liabilities with no heading over them, among the charges without cash.
    Nothing then says where a section ends, on the page or in the outline,
    and the figure is the lines whose tags begin ``IncreaseDecrease`` (ADR
    0086). A line under a tag of the company's own is passed over: Arthur
    J. Gallagher's "Net change in accrued compensation and other accrued
    liabilities", 363 million in 2024, beside a working capital added of
    322 million that is -41 with it (ADR 0122). The statement's own name
    for the line is what tells it: one that begins as a change does and
    names no value, tax, allowance, investment or benefit plan.
    """
    signed = report.view.signed
    in_the_sum = _under(signed, OPERATING_TOTALS)
    inside_read = _under(signed, read)
    left_out = {
        tag: stated.value
        for tag, label in statement_labels(report, StatementKind.CASH_FLOW).items()
        if tag not in read
        and tag in in_the_sum
        and tag not in inside_read
        and not read & _under(signed, [tag])
        and _CALLED_A_CHANGE.search(label) is not None
        and _NOT_AN_ASSET_OR_LIABILITY.search(label) is None
        and _is_asked_for(tag, None)
        and (stated := report.facts.get((tag_key(tag), *period))) is not None
        and stated.value
    }
    if not left_out or sum(abs(value) for value in left_out.values()) * 20 < abs(amount.value):
        return []
    return [
        Problem(
            Figure.WORKING_CAPITAL_ADDED,
            ProblemKind.LINE_LEFT_OUT,
            *period,
            amount.value,
            f"leaves out {', '.join(sorted(left_out))}, which the cash-flow statement, which "
            "prints no heading over its changes in assets and liabilities, calls a change",
            True,
        )
    ]


# How a statement names a remainder: "Other operating activities, net",
# "Other, net", "All other operating activities". A name that goes on to an
# asset or a liability, "Other current assets", "Other assets and
# liabilities", is a change in one.
_OTHER: re.Pattern[str] = re.compile(r"^\W*(all\s+)?other\b", re.IGNORECASE)
_A_BALANCE: re.Pattern[str] = re.compile(
    r"asset|liabilit|receivable|payable|accrued|current|working capital", re.IGNORECASE
)


def _named_only_other(
    report: Report, amount: Amount, facts: Sequence[Fact], period: tuple[date | None, date]
) -> list[Problem]:
    """The remainder a statement names only "other", where no page's layout holds the year.

    Home Depot's "Other operating activities" and CBRE's "Other operating
    activities, net" stand under a tag for other operating capital, so the
    load reads them: 207 million of CBRE's 553 in 2022. Nothing on such a
    page says whether the line is a change in working capital. Where a
    statement does have a section, its closing "other" stood outside it at
    most of the companies the page's layout was read for (ADR 0121), and
    CBRE left the line out of its section when it gave its statement one
    in 2023. So the line is doubted, and "right as loaded" settles the
    doubt where a note or the line's fuller name says what it is (ADR
    0125).
    """
    labels = statement_labels(report, StatementKind.CASH_FLOW)
    other = [
        fact
        for fact in facts
        if _OTHER.search(labels.get(fact.tag, "")) is not None
        and _A_BALANCE.search(labels.get(fact.tag, "")) is None
    ]
    if not other or sum(abs(fact.value) for fact in other) * 20 < abs(amount.value):
        return []
    return [
        Problem(
            Figure.WORKING_CAPITAL_ADDED,
            ProblemKind.OFF_STATEMENT,
            *period,
            amount.value,
            f"takes {', '.join(sorted({fact.tag for fact in other}))}, which the cash-flow "
            "statement names only as other, on a page that does not show where its changes in "
            "assets and liabilities end: no change in an asset or a liability by its name",
            True,
        )
    ]


def _inside_one_line(
    report: Report, amount: Amount, facts: Sequence[Fact], taken_out: Set[str], year: Year
) -> list[Problem]:
    """What the meaning leaves out, where the figure is one line that may hold it (ADR 0128).

    General Motors prints one line for all its changes in operating assets
    and liabilities and gives the parts in a note. One is "Wholesale
    receivables funded by GM Financial", lending to its dealers: 1,241
    million tied up in 2024 with it and -5,100 without. The author's
    choice is to take it out, as lending is left out where a statement
    prints it. A company's own tag says nothing of its sign inside the
    line, so code cannot, as it does with income taxes (ADR 0126): the
    agent reads the note's lines in the one line's place.

    Told where the figure rests on one line that stands for every change,
    and the report states for the same period a change in lending that its
    cash-flow statement does not print and that the figure has not taken
    out of the line already. Other kinds the meaning leaves out
    are not asked about: a tag that begins as a change does and names
    income taxes stands in notes that have nothing to do with the line, an
    oil company's measure of its reserves among them.
    """
    assert year.last_day is not None
    names = statement_labels(report, StatementKind.CASH_FLOW)
    if len(facts) != 1:
        return []
    line = facts[0].tag
    if not (is_one_line(line) or names_own_total(names.get(line, ""))):
        return []
    lines = report.view.lines.get(StatementKind.CASH_FLOW, frozenset())
    inside = {
        fact.tag: fact.value
        for (_, first_day, last_day), fact in report.facts.items()
        if (first_day, last_day) == (year.first_day, year.last_day)
        and fact.value
        and fact.tag not in lines
        and fact.tag not in taken_out
        and is_change_line(fact.tag)
        and is_lending(fact.tag)
    }
    if not lines or not inside:
        return []
    if sum(abs(value) for value in inside.values()) * 20 < abs(amount.value):
        return []
    return [
        Problem(
            Figure.WORKING_CAPITAL_ADDED,
            ProblemKind.OFF_STATEMENT,
            year.first_day,
            year.last_day,
            amount.value,
            f"rests on {line}, one line for every change in working capital, while the report "
            f"states {', '.join(sorted(inside))} for the same period outside its cash-flow "
            "statement: lending, which is never working capital and which the one line may hold",
            True,
        )
    ]


def _nearest_layout(filings: CompanyFilings, rank: int) -> tuple[Report, PrintedSection] | None:
    """The nearest yearly report whose page shows its section, with that section.

    Nearest by its place among the company's reports, a newer one before an
    older one as far away. None where no yearly report's page says.
    """
    others = sorted(
        (abs(index - rank), -index)
        for index, report in enumerate(filings.reports)
        if index != rank and report.printed.report.form in YEARLY_FORMS
    )
    for _, index in others:
        report = filings.reports[-index]
        printed = printed_section(report)
        if printed is not None:
            return report, printed
    return None


def _changes_section(report: Report) -> frozenset[str]:
    """The lines a report's cash-flow statement prints under its own heading of changes.

    Most statements print the changes in operating assets and liabilities
    under a heading of their own, and the adjustments for charges without
    cash above it. A heading is told by its tag: one that begins
    ``IncreaseDecrease`` and ends ``Abstract``. Empty where the statement
    has no such heading.
    """
    statement = next(
        (each for each in report.printed.report.statements if each.kind is StatementKind.CASH_FLOW),
        None,
    )
    if statement is None:
        return frozenset()

    def is_heading(tag: str) -> bool:
        name = tag.rpartition(":")[2].lower()
        return name.startswith("increasedecrease") and name.endswith("abstract")

    return frozenset(line for heading, line in statement.section.tree if is_heading(heading))


def _whole_year(loaded: Loaded, amount: Amount, year: Year) -> tuple[int, list[Fact]] | None:
    """The facts a fiscal year's amount rests on that state the whole year, with their report.

    Those of the newest report that states the year: the one the rows rest
    on. None where no fact of the amount is for the whole year.
    """
    sources = [loaded.sources[fact] for row in amount.rows for fact in row.facts]
    stated = [
        (source.report, source.fact)
        for source in sources
        if source.fact is not None
        and (source.fact.start, source.fact.end) == (year.first_day, year.last_day)
    ]
    if not stated:
        return None
    newest = max(report for report, _ in stated)
    return newest, [fact for report, fact in stated if report == newest]


def _held_against_a_page(
    filings: CompanyFilings, loaded: Loaded, amount: Amount, year: Year
) -> list[tuple[Amount, Year]]:
    """The stretches of a fiscal year whose working capital is held against a page.

    The year itself, where a report states it whole. Where none does and one
    yearly report prints the year in parts, each part with its own amount
    (ADR 0132): Corteva's first yearly report prints 2017 as its
    predecessor's eight months and its own four, each in a column of the one
    statement, and a line of 260 million the first column alone prints was
    in no figure and in no doubt. A year made of quarterly reports is not
    held so: its quarters are checked as quarters.
    """
    if _whole_year(loaded, amount, year) is not None:
        return [(amount, year)]
    parts: list[tuple[Amount, Year]] = []
    reports: set[int] = set()
    for row in amount.rows:
        if row.first_day is None:
            return []
        part = Amount(row.value, row.currency, (row,))
        stretch = Year(row.first_day, row.last_day)
        rests_on = _whole_year(loaded, part, stretch)
        if rests_on is None:
            return []
        reports.add(rests_on[0])
        parts.append((part, stretch))
    if len(reports) != 1:
        return []
    form = filings.reports[reports.pop()].printed.report.form
    return parts if form in YEARLY_FORMS else []


def _the_sum_lacks(report: Report, period: tuple[date | None, date]) -> int:
    """What a report's sum of operating cash flow lacks of its total in a period (ADR 0133).

    The stated total less the lines the sum adds to it, each with its sign.
    Nothing where the sum adds up, where the report states no such sum, or
    where it states no total for the period.
    """
    signed = report.view.signed
    total = next((each for each in OPERATING_TOTALS if each in signed), None)
    stated = None if total is None else report.facts.get((tag_key(total), *period))
    if total is None or stated is None:
        return 0
    added = sum(
        weight * fact.value
        for part, weight in signed[total]
        if (fact := report.facts.get((tag_key(part), *period))) is not None
    )
    return stated.value - added


# The most lines that are tried, each added or taken away, against what a
# sum lacks: two to the power of them are the ways.
_MOST_LINES_TRIED: int = 8


def _make_up(values: Sequence[int], lacking: int) -> bool:
    """Say whether some lines, each added or taken away, make up what a sum lacks.

    The sum gives no sign to a line it does not add, so both are tried.
    """
    if not values or not lacking or len(values) > _MOST_LINES_TRIED:
        return False
    return any(
        sum(sign * value for sign, value in zip(signs, values, strict=True)) == lacking
        for signs in product((1, -1), repeat=len(values))
    )


def _under(signed: Mapping[str, Set[tuple[str, int]]], totals: Iterable[str]) -> set[str]:
    """Every line a report's own sums add into some totals, at any depth."""
    found: set[str] = set()
    waiting = list(totals)
    while waiting:
        for part, _ in signed.get(waiting.pop(), ()):
            if part not in found:
                found.add(part)
                waiting.append(part)
    return found


def _by_the_section(
    filings: CompanyFilings, loaded: Loaded, rows: Sequence[AgentRow]
) -> list[Problem]:
    """The working capital that is not the lines of the statement's own section (ADR 0119).

    Working capital added is the lines a cash-flow statement prints in its
    section of changes in operating assets and liabilities, whatever their
    tags, and no line outside it: the author's rule of 2026-12-24. The load
    reads every line of the statement's own sum whose tag begins
    ``IncreaseDecrease`` (ADR 0086), which differs both ways:

    - A line outside the section under such a tag is taken. Carvana's
      expense for its tax receivable agreement, 2,200 million in 2025, made
      working capital added of 480 into -1,720; RTX's "other operating
      activities, net" of 867 stands after its section. Raised as
      ``off_statement``.
    - A line inside the section under another tag is not. PPG prints
      "Other 195" there. Raised as ``line_left_out``. A contribution to a
      pension or benefit plan is no such line, nor a gain, a deferred tax
      or lending (``_NEVER_WORKING_CAPITAL``).

    Where a line stands is read from the page where the page says it: its
    lines of the section stand further in than the section's heading
    (``pyvalue.poc.section``, ADR 0121). A line the page names as a pension
    or benefit plan's or as income taxes is outside, wherever it stands
    (ADR 0123). Where the page does
    not say, the page of the nearest yearly report that does is gone by,
    for the lines that page prints: a company sets its statement the same
    way from year to year, and the reports from before the tags were in the
    page, which state fiscal 2016, show no layout to code. Where no report's
    page says, the statement's outline in the tagged data does; it is not
    always the page's, so the agent decides with the page. "Right as
    loaded" settles a doubt raised from the outline or from another
    report's page. It does not settle one raised from the report's own
    page: the layout is what the rule goes by.

    Each is raised where the lines together are a twentieth of the figure
    or more, for the ten newest fiscal years, by the amounts the yearly
    report states for the whole year.
    """
    figure = Figure.WORKING_CAPITAL_ADDED
    found: list[Problem] = []
    for fiscal_year in loaded.closed[-TEN_YEARS:]:
        whole = loaded.in_year(figure, fiscal_year)
        if whole is None or whole.worked_out:
            continue
        # The year, or each part of it one yearly report prints (ADR 0132).
        for amount, year in _held_against_a_page(filings, loaded, whole, fiscal_year):
            assert year.last_day is not None
            rests_on = _whole_year(loaded, amount, year)
            if rests_on is None:
                continue
            rank, facts = rests_on
            report = filings.reports[rank]
            # A line the meaning leaves out is among the facts only where the
            # load took it out of one line that holds it (ADR 0126): it is not
            # a line the figure takes. Nor is what the company collected on
            # receivables it sold, which the load takes off the figure (ADR
            # 0137).
            collected = sold_receivables_lines(report)
            taken_out = {
                fact.tag for fact in facts if is_left_out(fact.tag) or fact.tag in collected
            }
            facts = [fact for fact in facts if fact.tag not in taken_out]
            read = {fact.tag for fact in facts}
            if not says(rows, figure, year.last_day, RowKind.AS_LOADED):
                found.extend(_inside_one_line(report, amount, facts, taken_out, year))
            printed = printed_section(report)
            if printed is not None and printed.by_words and not printed.knows(read):
                # A page without tags that does not know every line the figure
                # reads says too little: Altria's "Other, net" stands twice on
                # its statement, and its words tell the two apart by nothing.
                printed = None
            if printed is None and says(rows, figure, year.last_day, RowKind.AS_LOADED):
                continue
            # The layout the year is held against: its own report's page, else
            # the page of the nearest yearly report that shows one, else none,
            # and the outline. The words name the report whose page it is, so
            # that the agent looks at the page the check went by.
            beside = None if printed is not None else _nearest_layout(filings, rank)
            layout = printed if beside is None else beside[1]
            if printed is not None:
                where = (
                    f"the page of {report.printed.report.filing} sets, "
                    "by how far in its lines stand,"
                )
            elif beside is not None:
                where = (
                    f"the page of {beside[0].printed.report.filing}, the nearest yearly report "
                    "whose page shows its layout, sets, by how far in its lines stand,"
                )
            else:
                where = "the cash-flow statement prints"
            section = _changes_section(report) if layout is None else layout.counted
            period = (year.first_day, year.last_day)
            if layout is None:
                # No page's layout holds the year. A remainder named only
                # "other" is doubted wherever that is so (ADR 0126), and a
                # statement without a section is asked about what it calls a
                # change: nothing says where a section ends there.
                other = _named_only_other(report, amount, facts, period)
                # Beside a company's own total of its working capital, a line
                # it calls a change is one it keeps out of the total (ADR 0108).
                # Elsewhere a line the statement calls a change is asked for,
                # whatever the outline has: Darden prints "Change in current
                # assets and liabilities" and "Change in other assets and
                # liabilities", and the first stood for both.
                names = statement_labels(report, StatementKind.CASH_FLOW)
                own = any(is_own_total(tag) or names_own_total(names.get(tag, "")) for tag in read)
                called = [] if own else _called_a_change(report, amount, read, period)
                found.extend(other)
                found.extend(called)
                if other or called or not section:
                    continue
            if not section & read:
                continue

            def is_a_twentieth(values: Iterable[int], of: int = amount.value) -> bool:
                return sum(abs(value) for value in values) * 20 >= abs(of)

            # By another report's page only a line that page prints is judged:
            # one it does not print at all was dropped since, or added.
            known = None if beside is None else beside[1].outside | beside[1].never
            outside = [
                fact
                for fact in facts
                if fact.tag not in section and (known is None or fact.tag in known)
            ]
            if outside and is_a_twentieth(fact.value for fact in outside):
                tags = ", ".join(sorted({fact.tag for fact in outside}))
                found.append(
                    Problem(
                        figure,
                        ProblemKind.OFF_STATEMENT,
                        *period,
                        amount.value,
                        f"takes {tags}, which {where} outside its changes in assets and liabilities"
                        + (
                            ""
                            if layout is None
                            else ", or names as a pension or benefit plan's, as income taxes "
                            "or as lending"
                        ),
                        True,
                    )
                )
            # The lines of the section the figure does not read: not a line the
            # meaning leaves out, not one inside a total that was read or a
            # total of lines that were.
            signed = report.view.signed
            in_the_sum = _under(signed, OPERATING_TOTALS)
            inside_read = _under(signed, read)
            left_out = {
                tag: stated.value
                for tag in sorted(section - read)
                if tag not in inside_read
                and not read & _under(signed, [tag])
                and _is_asked_for(tag, layout)
                and (stated := report.facts.get((tag_key(tag), *period))) is not None
                and stated.value
            }
            # A line the statement's own sum of operating cash flow does not
            # add is most often no line of its own: Super Micro prints its
            # balances with related parties as parts of the lines above them.
            # It is one where the sum does not add up without it: Exelon's
            # "Regulatory assets and liabilities, net" of 649 million in 2020
            # is what its sum lacks (ADR 0133). A report that states no such
            # sum says nothing about what the cash flow adds, and the mapping
            # reads its figure from the standard tags alone: there every line
            # of the section is judged (ADR 0132). Rollins' "Accrued
            # insurance", under its own tag, was 2.9 million of a figure of
            # 4.2 in 2016.
            not_added = [value for tag, value in left_out.items() if tag not in in_the_sum]
            states_a_sum = any(total in signed for total in OPERATING_TOTALS)
            if states_a_sum and not _make_up(not_added, _the_sum_lacks(report, period)):
                left_out = {tag: value for tag, value in left_out.items() if tag in in_the_sum}
            if left_out and is_a_twentieth(left_out.values()):
                found.append(
                    Problem(
                        figure,
                        ProblemKind.LINE_LEFT_OUT,
                        *period,
                        amount.value,
                        f"leaves out {', '.join(left_out)}, which {where} among its changes in "
                        "assets and liabilities",
                        True,
                    )
                )
    return found


def _passed_over(
    filings: CompanyFilings,
    loaded: Loaded,
    mapping: PlainMapping,
    figure: Figure,
    last_day: date,
    amount: Amount,
) -> tuple[list[str], list[str]]:
    """The lines of a report's balance sheet that a balance read from its notes passes over.

    The mapping's ways are tried in their order, and a way counts as soon as
    a report states one of its tags anywhere. So a total in a note, first in
    the order, is read before the lines the balance sheet itself prints,
    which are later ways. EQT's long-term debt at the end of 2018 was 3,993
    million from a note, its senior notes and a note payable, where the
    balance sheet prints those two and credit facility borrowings of 800
    beside them (ADR 0113).

    Told only for a balance, which rests on one report and one day, and only
    where no tag the amount rests on is a line of that report's balance
    sheet. The lines passed over are the tags the mapping names for the
    figure that the balance sheet shows with an amount for the day. They are
    a doubt where they do not add up to the amount, within the trial's
    tolerance: where they do, the note's total is the statement's lines.

    Returns:
        The tags the amount rests on and the lines passed over; two empty
        lists where there is nothing to doubt.
    """
    nothing: tuple[list[str], list[str]] = ([], [])
    if figure not in BALANCE_SHEET_FIGURES:
        return nothing
    sources = [loaded.sources[fact] for row in amount.rows for fact in row.facts]
    facts = [source.fact for source in sources if source.fact is not None]
    if len(facts) != len(sources) or len({source.report for source in sources}) != 1:
        return nothing
    report = filings.reports[sources[0].report]
    lines = {tag_key(line) for line in report.view.lines.get(STATEMENT_OF[figure], frozenset())}
    read = {tag_key(fact.tag) for fact in facts}
    if not lines or read & lines:
        return nothing
    named = {
        tag_key(term.tag): term.tag
        for reading in mapping.get(figure, ())
        for term in reading.terms
        if term.breakdown is None
    }
    passed_over = {
        tag: stated.value
        for key, tag in sorted(named.items())
        if key in lines
        and key not in read
        and (stated := report.facts.get((key, None, last_day))) is not None
        and stated.value
    }
    together = sum(passed_over.values())
    if not passed_over or abs(together - amount.value) * 20 <= abs(amount.value):
        return nothing
    return sorted({fact.tag for fact in facts}), list(passed_over)


def _off_statement(
    filings: CompanyFilings, loaded: Loaded, mapping: PlainMapping, rows: Sequence[AgentRow]
) -> list[Problem]:
    """The amounts that rest on a line the figure's own statement does not show.

    Judged for the ten newest fiscal years and the newest period, on the
    figures a tag states. A line counts as shown when the statement shows it
    in any report of the company. A balance is doubted as well where the
    report it rests on shows none of its tags on the balance sheet and
    prints other lines of the figure there (``_passed_over``). A row of the
    agent for the figure and the period means the agent has looked, and the
    doubt is not raised again.
    """
    found: list[Problem] = []
    # The lines each statement shows in any report of the company. One report
    # in which a statement was not told apart from another, as happens with a
    # statement of comprehensive income, then raises no doubt about a line
    # every other report shows.
    shown: dict[StatementKind, set[str]] = {}
    for report in filings.reports:
        for kind, lines in report.view.lines.items():
            shown.setdefault(kind, set()).update(lines)

    def outside(figure: Figure, amount: Amount) -> list[str]:
        lines = shown.get(STATEMENT_OF[figure], set())
        tags: dict[str, None] = {}
        for row in amount.rows:
            for source in (loaded.sources[fact] for fact in row.facts):
                # A number the agent read from a page is on no tagged line:
                # where it was read is in the answer, and no doubt of this
                # kind is raised about it (ADR 0070).
                if source.fact is None or not lines or source.fact.tag in lines:
                    continue
                # Nor is a tax line the load took out of the one line that
                # holds it (ADR 0126): a note states it, and that is why.
                if figure is Figure.WORKING_CAPITAL_ADDED and is_left_out(source.fact.tag):
                    continue
                tags[source.fact.tag] = None
        return list(tags)

    def doubt(figure: Figure, first_day: date | None, last_day: date, amount: Amount) -> None:
        if any(row.figure is figure and row.covers(last_day) for row in rows):
            return
        statement = _STATEMENT_WORDS[STATEMENT_OF[figure]]
        tags = outside(figure, amount)
        detail = f"read from {', '.join(tags)}, which the {statement} does not show"
        if not tags:
            tags, passed_over = _passed_over(filings, loaded, mapping, figure, last_day, amount)
            detail = (
                f"read from {', '.join(tags)}, which the {statement} of its report does not "
                f"show, where it prints {', '.join(passed_over)}"
            )
        if not tags:
            return
        found.append(
            Problem(
                figure, ProblemKind.OFF_STATEMENT, first_day, last_day, amount.value, detail, True
            )
        )

    for figure, first_day, last_day, amount in _stated_amounts(loaded):
        doubt(figure, first_day, last_day, amount)
    return found


def _parts_by_breakdown(
    report: Report, tag: str, first_day: date | None, last_day: date
) -> dict[str, list[Fact]]:
    """The parts a report gives a line for a period, each breakdown by itself.

    A line split by business and again by region is the same money twice, so
    each breakdown is a way of its own to add the line up. A part stated for
    two breakdowns at once is a part of a part, and is not counted.
    """
    key = tag_key(tag)
    by_breakdown: dict[str, list[Fact]] = {}
    for (each, _, first, last), part in report.parts.items():
        if each != key or (first, last) != (first_day, last_day):
            continue
        if part.breakdown is not None and "|" not in part.breakdown:
            by_breakdown.setdefault(part.breakdown.partition("=")[0], []).append(part)
    return by_breakdown


def _sum_lacks(
    report: Report,
    figure: Figure,
    tag: str,
    read: Collection[str],
    first_day: date | None,
    last_day: date,
    *,
    same_sign: bool = True,
) -> bool:
    """Say whether a report's own sum holds only with a line it states by a breakdown (ADR 0073).

    The sums are those of the figure's own statement that add the line and a
    line that was read. Such a sum says what the line's amount for the
    company has to be: the total less its other lines. The line is left out
    where that is not nothing, and is what the line's parts add up to on one
    breakdown.

    Another line of the sum may be stated only by a breakdown too: Insulet's
    cash-flow statement gives its receivables and its accrued liabilities
    each for related and for other parties. Such a line counts with what its
    parts add up to, where it is split one way only, so the sum can be
    worked out and says of each of the two that it is left out (ADR 0104).
    One split two ways leaves the sum saying nothing, and a line given only
    for a subsidiary of a combined report counts as nothing, as does a line
    the report gives no amount at all for the period: a report's sums name
    every line of every year.

    The line may have an amount for the company and be short all the same:
    Duke Energy's yearly reports to 2020 state its fuel and purchased power
    for the company and its cost of natural gas for a part, both under one
    tag, and the statement's total of expenses holds only with the two. Such
    a line is left out in part where the sum does not hold with the amount
    stated for the company, and holds with the line's parts on one
    breakdown, alone or added to that amount (ADR 0104).

    A sum whose total has no amount for the whole company cannot be worked
    out, and says nothing. A sum that holds without the line says that the
    parts are no line of this company: a subsidiary's own line in a combined
    report, or parts of zero. Every amount is rounded, so a sum holds within
    the rounding of its amounts, as the statements load judges it (ADR 0058).

    Args:
        report: The report.
        figure: The figure, whose statement the sums are of.
        tag: The line, as the report writes it: stated for parts of the
            company, and for the company or not.
        read: The tags the figure's amount was read from in this report.
        first_day: The first day of the period; None for a day.
        last_day: The last day of the period, or the day.
        same_sign: Whether the sum has to add the line with the sign of a
            line that was read, which says the two are of one kind: a debt
            among debts. Not for working capital added, whose lines the
            report's sum adds with either sign.
    """
    view = report.view
    currency = view.currency or ""
    by_breakdown = _parts_by_breakdown(report, tag, first_day, last_day)
    for section in view.sections.get(STATEMENT_OF[figure], ()):
        totals: dict[str, dict[str, int]] = {}
        for each_sum in section.sums:
            totals.setdefault(each_sum.total, {})[each_sum.part] = 1 if each_sum.weight > 0 else -1
        for total, signs in totals.items():
            sign = signs.get(tag)
            if sign is None:
                continue
            beside = [signs[other] for other in read if other in signs]
            if not beside or (same_sign and sign not in beside):
                continue
            stated = view.by_tag.get((total, first_day, last_day, currency))
            if stated is None:
                continue
            # What the report states of the line for the company: nothing,
            # for a line it gives only by a breakdown.
            whole = view.by_tag.get((tag, first_day, last_day, currency))
            own = 0 if whole is None else whole.value
            known: list[tuple[int, Fact]] = []
            # The sum's other lines that the report states only by a
            # breakdown count with their parts where there is one way to
            # add them up; with two ways the sum says nothing.
            two_ways = False
            for line, weight in signs.items():
                if line == tag:
                    continue
                fact = view.by_tag.get((line, first_day, last_day, currency))
                if fact is not None:
                    known.append((weight, fact))
                    continue
                ways = _parts_by_breakdown(report, line, first_day, last_day)
                # A subsidiary's own line in a combined report is no line
                # of this company: the parent's total holds without it.
                ways.pop(_LEGAL_ENTITY, None)
                if len(ways) > 1:
                    two_ways = True
                    break
                known.extend((weight, part) for parts in ways.values() for part in parts)
            if two_ways:
                continue
            lacks = sign * (stated.value - sum(weight * fact.value for weight, fact in known))
            counted = [stated, *(fact for _, fact in known)]
            if whole is not None:
                counted.append(whole)
            coarsest = max(rounding(fact) for fact in counted)
            if abs(lacks - own) <= sum_tolerance(coarsest, len(counted) - 1):
                continue
            for axis, parts in by_breakdown.items():
                tolerance = sum_tolerance(
                    max([coarsest, *(rounding(part) for part in parts)]),
                    len(counted) - 1 + len(parts),
                )
                together = sum(part.value for part in parts)
                if whole is None and abs(lacks - together) <= tolerance:
                    return True
                # A line stated for the company too is short where its
                # parts, alone or beside that amount, are what the sum
                # needs. A subsidiary's line is never such a part.
                short_by = min(abs(lacks - together), abs(lacks - own - together))
                if whole is not None and axis != _LEGAL_ENTITY and short_by <= tolerance:
                    return True
    return False


def _stands_beside(report: Report, figure: Figure, tag: str, read: Collection[str]) -> bool:
    """Say whether a report's own sum adds a line beside a line that was read, with one sign.

    The sums are those of the figure's own statement. Two lines a sum adds
    with one sign are two lines of one kind, neither a part of the other:
    CME Group's cash-flow statement adds back "Depreciation and
    amortization" and "Amortization of purchased intangibles" (ADR 0109).
    A line under a total that was read is a part of that total in the
    report's sums, and does not stand beside it.
    """
    for section in report.view.sections.get(STATEMENT_OF[figure], ()):
        totals: dict[str, dict[str, int]] = {}
        for each_sum in section.sums:
            totals.setdefault(each_sum.total, {})[each_sum.part] = 1 if each_sum.weight > 0 else -1
        for signs in totals.values():
            sign = signs.get(tag)
            if sign is not None and any(
                other != tag and signs.get(other) == sign for other in read
            ):
                return True
    return False


def _line_left_out(
    filings: CompanyFilings, loaded: Loaded, mapping: PlainMapping, rows: Sequence[AgentRow]
) -> list[Problem]:
    """The amounts that leave out a line a report states only by a breakdown (ADR 0072).

    Judged for the ten newest fiscal years and the newest period, on the
    figures a tag states, in each report an amount rests on. A line is left
    out where all of this holds for its tag:

    - the plain mapping names the tag for the figure, in any of its ways;
      for working capital added, the report's own sum of operating cash
      flow adds it as a change in an operating asset or liability too, a
      company's own tag included (ADR 0086, ADR 0104);
    - the amount was not read from it, in that report and for that period;
    - the report gives it an amount for a part of the company and none for
      the company as a whole;
    - a sum of the figure's own statement that adds it and a line that was
      read holds only with its parts added (``_sum_lacks``, ADR 0073).

    A line that was read is left out in part where the report states it for
    the company and for parts, and the sum holds only with the parts: the
    amount for the company is then one part of the line (ADR 0104).

    And a line is left out where the report states it for the company on the
    figure's own statement, the plain mapping names it for the figure in
    another of its ways, and a sum of the statement adds it beside a line
    that was read (``_stands_beside``, ADR 0109): the mapping stopped at the
    first way a report had the tags for. Not for working capital added,
    whose lines the report's own sum chooses.

    The last is what tells a line of its own from a breakdown of a line that
    was read, and from a line of another company in the same report. A
    report that states no such sum raises nothing: code cannot tell there.

    A row "right as loaded" settles the doubt. A row that reads the figure
    from other tags does not: its amount is judged like the plain
    mapping's, and by the plain mapping's list of the figure's tags.
    """
    found: list[Problem] = []

    def named(figure: Figure, report: Report, listed: frozenset[str]) -> frozenset[str]:
        # The tags a line of the figure may have in this report.
        if figure is not Figure.WORKING_CAPITAL_ADDED:
            return listed
        lines = report.view.lines.get(STATEMENT_OF[figure], frozenset())
        own = own_sum_reading(report.view.signed, lines)
        return listed if own is None else listed | {tag_key(term.tag) for term in own.terms}

    # The lines each report states for parts of the company, by tag and
    # period: filled as reports are looked at.
    split: dict[int, set[tuple[str, date | None, date]]] = {}

    def by_part(rank: int) -> set[tuple[str, date | None, date]]:
        if rank not in split:
            split[rank] = {
                (key, first_day, last_day)
                for key, _, first_day, last_day in filings.reports[rank].parts
            }
        return split[rank]

    def left_out(
        figure: Figure,
        listed: frozenset[str],
        first_day: date | None,
        last_day: date,
        amount: Amount,
    ) -> tuple[list[str], list[str], list[str]]:
        # What the amount was read from, by report and by the period each
        # fact is stated for: a quarter made by subtraction rests on two
        # years to date, often of two reports.
        read: dict[tuple[int, date | None, date], list[Fact]] = {}
        for row in amount.rows:
            for source in (loaded.sources[fact] for fact in row.facts):
                # A number the agent read from a page is no tagged line.
                if source.fact is not None:
                    place = (source.report, source.fact.start, source.fact.end)
                    read.setdefault(place, []).append(source.fact)
        # A fiscal year made of quarters cut out of years to date is the
        # yearly report's amount: the shorter periods take each other away,
        # and what a quarterly report left out of one does not reach it.
        of_the_year = {
            place: facts for place, facts in read.items() if place[1:] == (first_day, last_day)
        }
        if first_day is not None and of_the_year:
            read = of_the_year
        tags: dict[str, None] = {}
        short: dict[str, None] = {}
        beside: dict[str, None] = {}
        same_sign = figure is not Figure.WORKING_CAPITAL_ADDED
        for (rank, start, end), facts in read.items():
            report = filings.reports[rank]
            counted = {fact.tag for fact in facts}
            # A line read for its parts, by a row of the agent, is not left out.
            lines = named(figure, report, listed) - {tag_key(tag) for tag in counted}
            for key in sorted(lines):
                tag = report.only_by_part.get((key, start, end))
                if tag is not None and _sum_lacks(
                    report, figure, tag, counted, start, end, same_sign=same_sign
                ):
                    tags[tag] = None
                # A line of another way of the mapping, stated for the
                # company on the figure's own statement beside what was read.
                whole = report.facts.get((key, start, end))
                if (
                    same_sign
                    and whole is not None
                    and whole.tag in report.view.lines.get(STATEMENT_OF[figure], frozenset())
                    and _stands_beside(report, figure, whole.tag, counted)
                ):
                    beside[whole.tag] = None
            # A line read for the company that the report states for parts
            # too, of which no part was read.
            parted = {fact.tag for fact in facts if fact.breakdown is not None}
            for tag in sorted(counted - parted):
                if (tag_key(tag), start, end) in by_part(rank) and _sum_lacks(
                    report, figure, tag, counted, start, end, same_sign=same_sign
                ):
                    short[tag] = None
        return list(tags), list(short), list(beside)

    listed = {
        figure: frozenset(tag_key(term.tag) for reading in readings for term in reading.terms)
        for figure, readings in mapping.items()
    }
    for figure, first_day, last_day, amount in _stated_amounts(loaded):
        tags, short, beside = left_out(
            figure, listed.get(figure, frozenset()), first_day, last_day, amount
        )
        if not (tags or short or beside) or says(rows, figure, last_day, RowKind.AS_LOADED):
            continue
        statement = _STATEMENT_WORDS[STATEMENT_OF[figure]]
        whys: list[str] = []
        if tags:
            whys.append(
                f"leaves out {', '.join(tags)}, stated only for parts of the company: the "
                f"{statement}'s own sum holds with it and not without"
            )
        if short:
            whys.append(
                f"reads {', '.join(short)} as stated for the company, which is less than the "
                f"line's parts together: the {statement}'s own sum holds only with the parts"
            )
        if beside:
            whys.append(
                f"leaves out {', '.join(beside)}, which the {statement} states for the company "
                "beside what was read: its own sum adds the two with one sign"
            )
        found.append(
            Problem(
                figure,
                ProblemKind.LINE_LEFT_OUT,
                first_day,
                last_day,
                amount.value,
                "; ".join(whys),
                True,
            )
        )
    return found


def check(
    filings: CompanyFilings,
    loaded: Loaded,
    mapping: PlainMapping,
    rows: Sequence[AgentRow] = (),
) -> tuple[Problem, ...]:
    """Find what is wrong with a company's figures.

    Args:
        filings: The company's reports, which say which lines each statement
            shows.
        loaded: The figures, as the plain load made them with ``rows``.
        mapping: The plain mapping the figures were made with, which says
            which tags a figure is read from.
        rows: The agent's rows for the company. A row "not printed" settles
            that a figure is absent, and a row "right as loaded" settles a
            doubt: neither is then a problem.

    Returns:
        The problems, each once, in a fixed order.
    """
    found = [
        *_absent(loaded, rows),
        *_ebit_line_absent(loaded, rows),
        *_impossible(loaded, rows),
        *_does_not_add_up(loaded),
        *_far_off(loaded, rows),
        *_comes_and_goes(loaded, rows),
        *_last_resort_by_part(filings, loaded, mapping, rows),
        *_small_cost(filings, loaded, rows),
        *_interest_without_debt(loaded, rows),
        *_net_beside_gross(filings, loaded),
        *_debt_held_for_sale(filings, loaded, rows),
        *_off_statement(filings, loaded, mapping, rows),
        *_by_the_section(filings, loaded, rows),
        *_line_left_out(filings, loaded, mapping, rows),
    ]
    once = {problem.key: problem for problem in found}
    return tuple(sorted(once.values(), key=lambda problem: problem.place))
