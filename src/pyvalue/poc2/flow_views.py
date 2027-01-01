"""What the agent is shown of lines and figures of a period, as text (ADR 0145).

The same views as those of a balance (``views``), by quarter and by fiscal
year. Amounts are in millions, below zero with a minus.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from datetime import date

from pyvalue.poc.agent.views import millions
from pyvalue.poc2.flows import STATEMENT_WORDS, Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.lines import Stated
from pyvalue.poc2.reading import DayRead, DayState, Where


def flow_census_text(lines: Sequence[FlowLine], calendar: Calendar) -> str:
    """List some lines with where they stand, for which periods, and their newest amounts.

    Args:
        lines: The lines (``flows.flow_census``).
        calendar: The wanted periods.
    """
    by_parts = [line for line in lines if line.part is not None]
    by_part = len(by_parts)
    out = [
        f"{len(lines) - by_part} lines are stated for a wanted period for the company as a "
        "whole, over all its reports. Amounts in millions."
        + (
            f" {by_part} more rows, marked 'by part', are the parts of lines "
            f"{_a(STATEMENT_WORDS[by_parts[0].statement])} "
            "prints by parts of the company only: the tag, and the part in square brackets."
            if by_parts
            else ""
        ),
        "printed name | tag | stands | quarters stated | fiscal years stated | newest quarter | "
        "newest fiscal year",
    ]
    for line in lines:
        out.append(
            f"{line.label} | {line.written} | {line.stands} | "
            f"{len(line.by_day)} of {len(calendar.quarters)} | "
            f"{len(line.by_year)} of {len(calendar.years)} | "
            f"{_newest(line.by_day)} | {_newest(line.by_year)}"
        )
    return "\n".join(out)


def _a(words: str) -> str:
    """Put the article before some words: `an income statement`, `a cash-flow statement`."""
    return f"{'an' if words[0] in 'aeiou' else 'a'} {words}"


def _newest(amounts: Mapping[date, Stated]) -> str:
    """Write a line's newest amount with the day its period ends on."""
    if not amounts:
        return "-"
    day = max(amounts)
    return f"{millions(amounts[day].value)} ({day.isoformat()})"


def flows_over_time_text(lines: Sequence[FlowLine], calendar: Calendar, head: str) -> str:
    """Show some lines by fiscal year and by quarter, one row a line and one column a period.

    Args:
        lines: The lines to show.
        calendar: The wanted periods.
        head: What the lines are, said in the first row.
    """
    if not lines:
        return f"{head}\nNo such line."

    def table(what: str, days: Sequence[date], years: bool) -> list[str]:
        rows = [f"{what} | tag | stands | " + " | ".join(day.isoformat() for day in days)]
        for line in lines:
            amounts = line.by_year if years else line.by_day
            if not amounts:
                continue
            cells = (amounts.get(day) for day in days)
            written = " | ".join(millions(None if cell is None else cell.value) for cell in cells)
            rows.append(f"{line.label} | {line.written} | {line.stands} | {written}")
        return rows

    return "\n".join(
        [
            f"{head} Amounts in millions, each period under its last day; a dash where the "
            "reports do not give the period by itself. A line that is in one table only is not "
            "stated for the other.",
            *table("by fiscal year", calendar.year_ends, True),
            *table("by quarter", calendar.quarters, False),
        ]
    )


def periods_text(name: str, read: PeriodsRead, *, none_is_zero: bool = True) -> str:
    """Show a figure for every wanted period, with the lines that gave it.

    A line is written once and called by a short name after that, as in the
    view of a balance (``views.days_text``).

    Args:
        name: What the figure is called.
        read: The figure for every wanted period.
        none_is_zero: Whether a period answered 'none' is a zero. For cost
            of revenue it is not: none can be read (ADR 0165).
    """
    words: Mapping[DayState, str] = {
        DayState.NONE: "0 (the company has none)" if none_is_zero else "none (never a zero)",
        DayState.NOT_STATED: "- (no report states it)",
        DayState.JOINED: "- (inside a longer period a later report restated)",
        DayState.EMPTY: "- (NO AMOUNT, AND NOTHING SAID)",
    }
    short: dict[tuple[str, Where], str] = {}

    def row(each: DayRead) -> str:
        if each.state is not DayState.READ or each.made is None:
            return f"{each.day.isoformat()} | {words[each.state]} | | |"
        read_from = ""
        for part in each.parts:
            called = part.written
            if part.where is not Where.PAGE:
                called = short.setdefault((part.written, part.where), f"L{len(short) + 1}")
                called += "" if part.value is None else f" {millions(part.value)}"
            sign = "-" if part.weight < 0 else "+"
            read_from += f" {sign} {called}" if read_from or sign == "-" else called
        return (
            f"{each.day.isoformat()} | {millions(each.value)} | {each.made.value} | "
            f"{read_from.strip()} | {each.filing}"
        )

    head = f"{name}, in millions | printed or worked out | read from | report"
    rows = [
        f"fiscal year to | {head}",
        *(row(each) for each in read.years),
        f"quarter to | {head}",
        *(row(each) for each in read.quarters),
    ]
    if read.twelve_months is not None:
        rows.extend([f"twelve months to | {head}", row(read.twelve_months)])
    lines = [f"{called} = {written} ({where.value})" for (written, where), called in short.items()]
    if lines:
        lines.insert(0, "The lines read, each under the short name the periods call it by:")
    return "\n".join([*lines, *rows])
