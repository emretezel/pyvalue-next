"""The doubts of cost of revenue (ADR 0165).

Those any figure of a period has are in ``flow_doubts``, with those of a
figure that cannot be below zero. A cost that is too small makes a gross
margin that is too high, and the gate asks for a high margin: so the doubts
of cost of revenue alone look for a cost that leaves something out.

- An income statement prints a gross profit, and the answer reads another
  amount than the statement takes off its revenue to reach it (``gross``,
  told by ``gross_sums``); the same key refuses a 'none' for a period a
  statement prints a gross profit for.
- The income statement prints a line as a cost of what the company sells,
  its cost of sales or what an insurer pays for those it covers, and the
  answer does not read it (``named``).
- The income statement prints a lending arm's interest on a line of its
  own, and the answer does not read it (``arm``, the author's choice of
  2027-01-01).
- The income statement prints an expense of a franchise business, and the
  answer does not read it (``franchise``, the author's choice of 2027-01-01,
  ADR 0166). It is refused, not asked: what a name can tell is not left to
  a reason, and a reason for leaving such a line out was once kept.
- The answer names a line that is never a cost of what is sold: selling,
  administration, research, income taxes, depreciation on a line of its own
  (``never``, ADR 0078); or a part of the company named for exploration,
  depreciation or administration, which is another line of the statement
  stated under the tag of the cost of sales (ADR 0105).
- The answer names a line that is not called a cost of what is sold
  (``other``), or a line of interest that is not a lending arm's own
  (``interest``).
- The statement prints a line of the company's staff, or of operation and
  maintenance, that the answer leaves out (``nature``, ADR 0105): the costs
  are listed by their nature, and the lines named may be the smaller part.
- The cost is built from lines the statement does not call a cost of sales,
  and the statement prints other costs beside them that the answer leaves
  out (``rest``, ADR 0078): a restaurant's food without its labor.
- No gross profit is printed, and the cost is under 30% of everything the
  statement takes off its revenue down to its operating profit (``small``,
  ADR 0103).
- A named line has another sign than the report's own sums show, or is one
  the reports add to their profit (``sign``).
- The answer says no cost of revenue can be read (``no_cost``): it is never
  taken on trust, since the gates then read another margin.

A second line is told as for interest expense (``period_lines``): a
report's sums are the guard, and a line added into one that is read, or one
that holds it, is no second line.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from datetime import date

from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import tag_key
from pyvalue.poc2.cost_of_revenue import (
    can_be_cost_of_revenue,
    is_a_franchise_expense,
    is_a_lending_arms,
    is_a_lending_arms_interest,
    is_another_cost,
    is_another_line_by_its_part,
    is_called_a_cost_of_what_is_sold,
    is_gross_profit,
    is_never_the_figure,
    is_of_staff_or_upkeep,
    is_printed_as_a_cost_of_what_is_sold,
    speaks_of_an_interest,
)
from pyvalue.poc2.doubts import Doubt, held_by_sums, listed
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.gross_sums import cost_sums
from pyvalue.poc2.period_lines import (
    every_period,
    lines_named,
    periods_read,
    signs_to_pretax,
    stands_beside,
    stated_in,
)
from pyvalue.poc2.reading import Answer, DayState
from pyvalue.poc2.sums import one_amount, said_by_sums

# A cost under this share of everything a company spends to operate is
# asked about where no gross profit is printed (ADR 0103): three tenths.
_SMALL: tuple[int, int] = (3, 10)

# What is found of a line a statement prints beside those an answer reads:
# the line, its amount in the first period found, that period's last day,
# and the last day of every such period.
type _Beside = tuple[FlowLine, int, date, list[date]]


def gross_profit_by_other_lines(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a period read as another amount than the statement takes off to its gross profit.

    The newest report that states the period is asked, since the latest
    report wins, and none older than the one the period is read from
    (``sums.SaidBySums``). A period read from the lines the sum takes off,
    each added and for the company as a whole, is right whatever its
    amount: a later report may round it.

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.
    """
    sums = said_by_sums(filings, cost_sums)
    found: dict[tuple[str, str], tuple[int, int, date, list[date]]] = {}
    for each in (*read.years, *read.quarters):
        stated = sums.of(each)
        if each.state is not DayState.READ or each.value is None or not stated:
            continue
        newest = stated[-1]
        cost = newest.cost
        if cost is None or newest.revenue is None:
            continue
        plain = all(part.weight > 0 and part.breakdown is None for part in each.parts)
        if plain and {part.tag for part in each.parts} == set(newest.taken_off):
            continue
        if one_amount(each.value, cost, beside=newest.revenue):
            continue
        # A quarter worked out of two stretches reads each line twice.
        written = " + ".join(sorted({part.written for part in each.parts}))
        taken_off = " + ".join(sorted(newest.taken_off))
        found.setdefault((written, taken_off), (cost, each.value, each.day, []))[3].append(each.day)
    return [
        Doubt(
            f"gross:{written}",
            f"For the periods that end on {listed(sorted(set(days)))} the answer reads {written}, "
            f"and the income statement prints a gross profit there: it takes {taken_off} off "
            f"its revenue to reach it. For the one that ends on {first.isoformat()} that is "
            f"{millions(cost)} million, and the answer gives {millions(given)}. Name the lines "
            "the statement takes off to its gross profit for them, each with '+'.",
            refused=True,
        )
        for (written, taken_off), (cost, given, first, days) in sorted(found.items())
    ]


def _without(read: PeriodsRead) -> list[tuple[date, bool]]:
    """Return the periods an answer says no cost of revenue can be read for, years marked."""
    return [(each.day, years) for each, years in every_period(read) if each.state is DayState.NONE]


def none_unproven(lines: Sequence[FlowLine], read: PeriodsRead) -> list[Doubt]:
    """Look at the periods an answer reads no cost of revenue for: refuse or ask, never trust.

    The gates read the operating margin in the gross margin's place for a
    company that is 'none' (ADR 0083), so the answer says which of the four
    reasons holds. It is refused for a period an income statement prints a
    gross profit for: the company tells its cost of revenue itself there.

    Args:
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
    """
    without = _without(read)
    if not without:
        return []
    printed = [line for line in lines if is_gross_profit(line)]
    stated: dict[str, list[date]] = {}
    unproven: list[date] = []
    for day, years in without:
        line = next((line for line in printed if stated_in(line, day, years)), None)
        if line is None:
            unproven.append(day)
        else:
            stated.setdefault(f"{line.label} ({line.written})", []).append(day)
    doubts = [
        Doubt(
            "gross:none",
            f"For the periods that end on {listed(sorted(set(days)))} the answer says 'none', "
            f"and the income statement prints a gross profit for them: {line}. Name the lines "
            "the statement takes off its revenue to reach it, each with '+'.",
            refused=True,
        )
        for line, days in sorted(stated.items())
    ]
    if unproven:
        doubts.append(
            Doubt(
                "no_cost",
                f"For the periods that end on {listed(sorted(set(unproven)))} the answer says "
                "'none': no cost of revenue can be read, and the screen reads the operating "
                "margin in the gross margin's place. Say which reason holds, and what the income "
                "statement shows: the company sells nothing at a cost; it is a utility, a "
                "pipeline or a power producer; it lists its costs by their nature and the lines "
                "left out are the larger part; or businesses that print all their expenses on "
                "one line make a tenth of its revenue or more. A small cost of revenue is no "
                "reason.",
            )
        )
    return doubts


def _left_out(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    read: PeriodsRead,
    answer: Answer,
    is_one: Callable[[FlowLine], bool],
) -> dict[str, _Beside]:
    """Find the lines of one kind that a statement prints beside those the answer reads.

    A line with the amount of one that is read is the same line under
    another tag, and a report's sums tell a line that is inside one that is
    read (``period_lines.stands_beside``).

    Returns:
        What is found of each such line, by the line as it is written.
    """
    printed = [line for line in lines if is_one(line)]
    holds = held_by_sums(filings)
    found: dict[str, _Beside] = {}
    for period in periods_read(lines, read, answer):
        each = period.each
        amounts = period.amounts
        for line in printed:
            amount = stated_in(line, each.day, period.years)
            if not amount or abs(amount) in amounts or not stands_beside(line, period, holds):
                continue
            found.setdefault(line.written, (line, amount, each.day, []))[3].append(each.day)
    return found


def _printed_there(key: str, beside: _Beside) -> str:
    """Say which line a statement prints, for which periods, and how much in the first of them."""
    line, amount, first, days = beside
    return (
        f"The income statement prints {line.label} ({key}) for the periods that end on "
        f"{listed(sorted(set(days)))}, {millions(amount)} million for the one that ends on "
        f"{first.isoformat()}"
    )


def cost_of_sales_left_out(
    filings: CompanyFilings, lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Ask about a line a statement prints as a cost of what is sold that the answer does not read.

    Also where the answer says 'none' for the period: a utility may call
    its fuel a cost of sales, and the answer says so.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    found = _left_out(filings, lines, read, answer, is_printed_as_a_cost_of_what_is_sold)
    for day, years in _without(read):
        for line in lines:
            amount = stated_in(line, day, years)
            if amount and is_printed_as_a_cost_of_what_is_sold(line):
                found.setdefault(line.written, (line, amount, day, []))[3].append(day)
    return [
        Doubt(
            f"named:{key}",
            f"{_printed_there(key, beside)}, and the answer does not read it there. A line the "
            "statement prints as a cost of what it sells is part of the figure: its cost of "
            "sales, and what an insurer pays for those it covers. Name it with the rest. Where "
            "it is not, as for a utility that calls its fuel a cost of sales, or a line the "
            "answer names holds it, say so under this key.",
        )
        for key, beside in sorted(found.items())
    ]


def lending_arms_interest_left_out(
    filings: CompanyFilings, lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Ask about a lending arm's interest an income statement prints that the answer leaves out.

    It is a cost of the arm's finance income, which is in the revenue (the
    author's choices of 2026-12-31 and 2027-01-01). A line that holds all
    the arm's expenses is left out as a mixed line, and the answer says so.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    return [
        Doubt(
            f"arm:{key}",
            f"{_printed_there(key, beside)}, and the answer leaves it out. A lending arm's "
            "interest expense is a cost of its finance income, which is in the revenue: where "
            "the line is the arm's interest alone, name it with the cost of sales. Where it "
            "holds the arm's operating expenses too, it is a mixed line and stays out: say so "
            "under this key.",
        )
        for key, beside in sorted(
            _left_out(filings, lines, read, answer, is_a_lending_arms_interest).items()
        )
    ]


def franchise_expenses_left_out(
    filings: CompanyFilings, lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Refuse an answer that leaves out an expense of a franchise business (ADR 0166).

    A franchisor's franchise fees and its franchisees' advertising
    contributions are in the revenue, so what it spends on the franchise
    business and from those contributions is a cost of that revenue (the
    author's choice of 2027-01-01). A line the reports' own sums add to the
    profit is an income, whatever it is called, and is not asked for.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    added = {key for key, signs in signs_to_pretax(filings).items() if signs == {1}}

    def is_one(line: FlowLine) -> bool:
        return is_a_franchise_expense(line) and line.key not in added

    return [
        Doubt(
            f"franchise:{key}",
            f"{_printed_there(key, beside)}, and the answer leaves it out. A franchisor's "
            "expenses of its franchise business, and the advertising it pays from its "
            "franchisees' contributions, are a cost of revenue: the franchise fees and the "
            "contributions are in the revenue, and these are what they cost. Name the line "
            "with the rest, with '+', for every period it is stated for.",
            refused=True,
        )
        for key, beside in sorted(_left_out(filings, lines, read, answer, is_one).items())
    ]


def staff_or_upkeep_left_out(
    filings: CompanyFilings, lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Ask about a line of the company's staff, or of its upkeep, beside the lines that are read.

    A statement that prints such a line lists its costs by their nature
    (ADR 0105). The lines the answer names may then be the smaller part of
    what the goods or services cost, and the figure cannot be told.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """

    def is_one(line: FlowLine) -> bool:
        whole = line.on_sheet and line.part is None
        return whole and is_of_staff_or_upkeep(line) and not can_be_cost_of_revenue(line)

    return [
        Doubt(
            f"nature:{key}",
            f"{_printed_there(key, beside)}, and the answer leaves it out. A statement with "
            "such a line lists its costs by their nature, and that line holds a part of what "
            "the goods or services cost. Where the lines the answer names are the larger part "
            "of that cost, say so under this key, with what the line left out holds. Where the "
            "lines left out are the larger part, or the company is a utility, answer 'none' for "
            "every period.",
        )
        for key, beside in sorted(_left_out(filings, lines, read, answer, is_one).items())
    ]


def _a_cost_by_the_statement(filings: CompanyFilings, lines: Sequence[FlowLine]) -> set[str]:
    """Return every line a report's own sums make a cost of what is sold, whatever it is called.

    A line a statement takes off its revenue to reach the gross profit it
    prints: Altria's excise taxes. And a line a report's sum adds into a
    line the page calls a cost of sales: ADP prints its depreciation and
    its research inside its total of costs of revenues.

    Returns:
        The lines, each by what its tag is matched by.
    """
    found = {
        tag_key(tag)
        for report in filings.reports
        for said in cost_sums(report).values()
        for tag in said.taken_off
    }
    holds = held_by_sums(filings)
    for line in lines:
        if line.part is None and is_called_a_cost_of_what_is_sold(line):
            found.update(holds.get(line.key, ()))
    return found


def named_what_is_not_the_figure(
    filings: CompanyFilings, lines: Sequence[FlowLine], answer: Answer
) -> list[Doubt]:
    """Refuse or ask about a named line that is not a cost of what is sold by its name.

    A line of selling, administration, research, income taxes or
    depreciation alone is refused (ADR 0078). A line of interest is asked
    about unless it is a lending arm's own. Any other line the page does
    not call a cost of what is sold is asked about, whatever its tag: a
    statement that lists its costs one by one prints the figure under
    names no list holds. A line the statement's own sums make a cost of
    what is sold is none of these.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        answer: The answer.
    """
    by_the_statement = _a_cost_by_the_statement(filings, lines)
    doubts: list[Doubt] = []
    for line in lines_named(lines, answer):
        called = f"{line.label} ({line.written})"
        if is_another_line_by_its_part(line):
            doubts.append(
                Doubt(
                    f"never:{line.written}",
                    f"The answer names {called}, a part named for exploration, depreciation, "
                    "research, selling or administration. It is another line of the income "
                    "statement stated under this tag, and never a cost of what is sold: the "
                    "parts of a cost of sales add up to the amount the statement prints on "
                    "that line. Take it out.",
                    refused=True,
                )
            )
            continue
        if is_called_a_cost_of_what_is_sold(line) or line.key in by_the_statement:
            continue
        if is_a_franchise_expense(line):
            # A cost of revenue by the author's rule (ADR 0166): code
            # refuses an answer without it, so it does not ask why it is in.
            continue
        if is_never_the_figure(line):
            doubts.append(
                Doubt(
                    f"never:{line.written}",
                    f"The answer names {called}. Selling, marketing, general and administrative "
                    "costs, research, income taxes, and depreciation or amortization on a line "
                    "of its own are never a cost of what is sold. Take it out.",
                    refused=True,
                )
            )
        elif speaks_of_an_interest(line):
            if not is_a_lending_arms(line):
                doubts.append(
                    Doubt(
                        f"interest:{line.written}",
                        f"The answer names {called}, a line of interest. Interest is a cost of "
                        "revenue only where it is a lending arm's own, printed on a line of its "
                        "own or stated for the arm: say so under this key. One interest line "
                        "for the whole company holds the interest on the company's own debt "
                        "too: take it out.",
                    )
                )
        else:
            doubts.append(
                Doubt(
                    f"other:{line.written}",
                    f"The answer names {called}, which is not called a cost of sales, of "
                    "revenue, of goods or of services. Say what it is and why it is wholly a "
                    "cost of what is sold, with no administration and not the whole company's "
                    "staff in it, or take it out.",
                )
            )
    return doubts


def other_costs_left_out(
    filings: CompanyFilings, lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Ask, once, about the costs a statement prints beside a cost built from lines one by one.

    Where a statement prints no cost of sales, the figure is the lines that
    are wholly a cost of what is sold (ADR 0078), and which those are is a
    reading: Darden's food without its restaurant labor gave a margin of
    69% where 22% is right. So where a period is read from a line the
    statement does not print as a cost of what it sells, the other costs
    it prints are listed, and the answer says of each why it is left out.
    A line that is never the figure, a line of interest, a line of the
    company's staff and an expense of a franchise business are not listed:
    each has a doubt of its own or none.

    That a line is a cost is told by the reports' own sums, which take it
    away from the income before tax, whatever the page calls it; by its
    name where no sum holds it.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    by_the_statement = _a_cost_by_the_statement(filings, lines)
    by_key = {(line.key, line.part_key): line for line in lines}
    taken_away = {key for key, signs in signs_to_pretax(filings).items() if signs == {-1}}

    def printed_as_a_cost(line: FlowLine | None) -> bool:
        if line is None:
            return True
        return is_called_a_cost_of_what_is_sold(line) or line.key in by_the_statement

    def is_one(line: FlowLine) -> bool:
        if not line.on_sheet or line.part is not None or printed_as_a_cost(line):
            return False
        set_aside = (
            is_never_the_figure(line)
            or speaks_of_an_interest(line)
            or is_of_staff_or_upkeep(line)
            or is_a_franchise_expense(line)
        )
        return (line.key in taken_away or is_another_cost(line)) and not set_aside

    built = {
        period.each.day
        for period in periods_read(lines, read, answer)
        if not all(printed_as_a_cost(by_key.get(key)) for key in period.keys)
    }
    found = {
        key: (line, amount, first, [day for day in days if day in built])
        for key, (line, amount, first, days) in _left_out(
            filings, lines, read, answer, is_one
        ).items()
    }
    left_out = sorted((key, beside) for key, beside in found.items() if beside[3])
    if not left_out:
        return []
    days = sorted({day for _, beside in left_out for day in beside[3]})
    stated = "; ".join(
        f"{line.label} ({key}), {millions(amount)} million for the period that ends on "
        f"{first.isoformat()}"
        for key, (line, amount, first, _) in left_out
    )
    return [
        Doubt(
            "rest",
            f"For the periods that end on {listed(days)} the answer builds the cost from lines "
            "the income statement does not call a cost of sales, and leaves out other costs the "
            f"statement prints beside them: {stated}. Name each that is wholly a cost of what "
            "is sold: the labor that makes or serves it, the running costs of the sites where "
            "it is made or sold. Say of each you leave out why it is none, under this key.",
        )
    ]


def small_beside_what_is_spent(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Ask about a cost that is a small part of what the company spends, with no gross profit.

    A carrier's purchased transportation is a quarter of its operating
    costs, and so is a software company's cost of revenue: the share does
    not tell them apart, and the statement does (ADR 0103). Only fiscal
    years are looked at: a quarter prints the same lines.

    Args:
        filings: The company and its reports.
        read: The figure for every wanted period, as the answer gives it.
    """
    sums = said_by_sums(filings, cost_sums)
    share, of = _SMALL
    small: list[date] = []
    for each in read.years:
        stated = sums.of(each)
        if each.state is not DayState.READ or each.value is None or not stated:
            continue
        newest = stated[-1]
        if newest.gross is not None or newest.spent is None or newest.spent <= 0:
            continue
        if 0 <= of * each.value < share * newest.spent:
            small.append(each.day)
    if not small:
        return []
    return [
        Doubt(
            "small",
            f"For the fiscal years that end on {listed(sorted(set(small)))} the income statement "
            "prints no gross profit, and the answer's cost is under 30% of everything the "
            "statement takes off its revenue down to its operating profit. Where the statement "
            "prints the line as its cost of revenue, above costs by function such as research "
            "and selling, it is right: say so under this key. Where the line is the cost of a "
            "part of what is sold, name the line that holds the rest. Where the statement lists "
            "its costs by their nature and the lines left out are the larger part, answer "
            "'none'.",
        )
    ]


def sign_not_the_sums(filings: CompanyFilings, answer: Answer) -> list[Doubt]:
    """Refuse a cost named with a minus, and a line the reports add to their profit.

    The report's own sums say what a line does to the income before tax: a
    cost is taken away there, so it is added here. A line the reports add
    to their profit is an income, and is no cost with either sign: taken
    away, it would make the cost smaller than it is. Where no sum holds
    the line, or the reports disagree, nothing is said.

    Args:
        filings: The company and its reports.
        answer: The answer.
    """
    in_sums = signs_to_pretax(filings)
    doubts: dict[str, Doubt] = {}
    for row in answer.rows:
        for term in row.terms:
            signs = in_sums.get(tag_key(term.tag), set())
            if len(signs) != 1:
                continue
            taken_away = next(iter(signs)) < 0
            if taken_away and term.weight > 0:
                continue
            doubts[term.tag] = Doubt(
                f"sign:{term.tag}",
                f"The company {'takes away from' if taken_away else 'adds to'} its income "
                f"before tax what it states under {term.tag}: "
                + (
                    "a cost stands above zero there. Its sign has to be '+'."
                    if taken_away
                    else "it is an income there, and no cost of revenue with either sign. Take "
                    "it out."
                ),
                refused=True,
            )
    return list(doubts.values())


def cost_of_revenue_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on the figure, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods. Not looked at.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    return [
        *gross_profit_by_other_lines(filings, read),
        *none_unproven(lines, read),
        *sign_not_the_sums(filings, answer),
        *named_what_is_not_the_figure(filings, lines, answer),
        *cost_of_sales_left_out(filings, lines, read, answer),
        *lending_arms_interest_left_out(filings, lines, read, answer),
        *franchise_expenses_left_out(filings, lines, read, answer),
        *staff_or_upkeep_left_out(filings, lines, read, answer),
        *other_costs_left_out(filings, lines, read, answer),
        *small_beside_what_is_spent(filings, read),
    ]
