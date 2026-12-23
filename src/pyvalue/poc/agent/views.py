"""What the agent is shown: a statement as printed, lines by their words, a history (ADR 0068).

Three views of a company's saved reports, each as plain text a model reads.
They are what an answer rests on: an answer names a label and a report, and
both come from here, never from what a model remembers of a company.

- ``statement``: one statement of one report, line by line in the order the
  report prints it, each with the company's own label, its tag and its
  amounts by column, and after it the sums the report states.
- ``lines``: the lines of all reports whose label or tag holds some words,
  notes included.
- ``history``: one figure, or one tag, by fiscal year and by quarter, with
  what each amount rests on.

**A line given only by a breakdown is shown with its parts** (ADR 0070): the
amount for each product or business the report states it for, under the
name a row can read the part by.

**Amounts are shown as tagged**, in millions. A tag has a sign of its own: a
payment is a positive amount under a payments tag, though the statement
prints it in brackets. Where the report asks for a label that shows the
reverse sign, the line says so.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from pyvalue.poc.checks import Problem
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import Loaded
from pyvalue.poc.mapping import tag_key
from pyvalue.poc.output import Checked, rests_on
from pyvalue.poc.screen import TEN_YEARS
from pyvalue.sources.sec import StatementKind
from pyvalue.sources.xbrl import STANDARD_LABEL, Fact
from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, Figure

_MILLION: int = 1_000_000

# The most lines a search gives back, and the most fiscal years a history shows.
MOST_LINES: int = 40
MOST_YEARS: int = 11

# The most parts of one line a statement shows, and the most a tag's history
# shows, with the fiscal years it shows them for. A tag such as revenue is
# stated for dozens of parts in the notes. The years are the ten the screen
# reads: with four, Chevron's interest income, tagged for one part to 2023 and
# for another since 2022, showed the older part for two years only, and the
# agent spent its requests looking for the other years in the pages.
MOST_PARTS: int = 8
MOST_PARTS_IN_HISTORY: int = 12
PART_YEARS: int = TEN_YEARS

# How many days a period may have to count as a fiscal year, and as a quarter.
_YEAR_DAYS: tuple[int, int] = (350, 380)
_QUARTER_DAYS: tuple[int, int] = (80, 100)

_STATEMENT_WORDS: dict[StatementKind, str] = {
    StatementKind.INCOME: "income statement",
    StatementKind.BALANCE_SHEET: "balance sheet",
    StatementKind.CASH_FLOW: "cash-flow statement",
}


def millions(value: int | None) -> str:
    """Write an amount in millions: whole where it is, else with one decimal; a dash for none."""
    if value is None:
        return "-"
    if value % _MILLION == 0:
        return f"{value // _MILLION:,}"
    return f"{(Decimal(value) / _MILLION).quantize(Decimal('0.1')):,}"


def _period(start: date | None, end: date) -> str:
    """Write a column's head: a day, or a period with its length in months."""
    if start is None:
        return end.isoformat()
    months = round(((end - start).days + 1) / 30.44)
    return f"{months}m to {end.isoformat()}"


def label_of(report: Report, tag: str, kind: str | None = None) -> str:
    """Return the words a report prints for a tag: the label asked for, else the ordinary one.

    Where the report has no label for the tag, the tag's own name stands in.
    """
    labels = report.printed.labels.get(tag, {})
    return (
        labels.get(kind or STANDARD_LABEL)
        or labels.get(STANDARD_LABEL)
        or labels.get("terseLabel")
        or tag.partition(":")[2]
    )


def reports_list(filings: CompanyFilings) -> str:
    """List a company's reports, the newest first: what a tool is told a report by."""
    rows = ["filing | form | period to | filed on"]
    for report in reversed(filings.reports):
        saved = report.printed.report
        rows.append(
            f"{saved.filing} | {saved.form} | {report.view.period_end.isoformat()} | "
            f"{saved.filed_on.isoformat()}"
        )
    return "\n".join(rows)


def find_report(filings: CompanyFilings, filing: str) -> Report | None:
    """Return the report with a filing number; None where the company has none such."""
    for report in filings.reports:
        if report.printed.report.filing == filing.strip():
            return report
    return None


def statement(report: Report, kind: StatementKind) -> str:
    """Show one statement of one report as the company prints it.

    Args:
        report: The report.
        kind: Which statement.

    Returns:
        The statement's lines in order, each with its label, its tag and its
        amounts by column in millions, and the sums the report states. A
        line whose amounts are given only by a breakdown says so: no row can
        read such a line.
    """
    view = report.view
    saved = report.printed.report
    sections = [each.section for each in saved.statements if each.kind is kind]
    words = _STATEMENT_WORDS[kind]
    if not sections:
        return f"The report {saved.filing} has no {words} that was told apart."
    columns: list[tuple[date | None, date]] = (
        [(None, day) for day in sorted(view.balance_days, reverse=True)]
        if kind is StatementKind.BALANCE_SHEET
        else sorted(view.flow_periods, key=lambda period: (period[1], period[0]), reverse=True)
    )
    out = [
        f"{words.capitalize()} of {saved.form} {saved.filing}, filed {saved.filed_on.isoformat()}. "
        f"Amounts as tagged, in millions of {view.currency}.",
        "label | tag | " + " | ".join(_period(start, end) for start, end in columns),
    ]
    for section in sections:
        out.append(f"-- {section.definition}")
        for line in report.printed.outlines.get(section.role, ()):
            facts = [
                view.by_tag.get((line.tag, start, end, view.currency or ""))
                for start, end in columns
            ]
            label = label_of(report, line.tag, line.label)
            indent = "  " * max(line.depth - 1, 0)
            if all(fact is None for fact in facts):
                parts = _parts(report, line.tag, columns)
                if not parts:
                    out.append(f"{indent}{label} | {line.tag}")
                    continue
                out.append(
                    f"{indent}{label} | {line.tag} | (amounts only by a breakdown: its parts)"
                )
                for breakdown, amounts in parts[:MOST_PARTS]:
                    by_column = " | ".join(millions(amounts.get(column)) for column in columns)
                    out.append(f"{indent}  part {breakdown} | {by_column}")
                if len(parts) > MOST_PARTS:
                    out.append(
                        f"{indent}  and {len(parts) - MOST_PARTS} more parts: show_history with "
                        "the tag lists them"
                    )
                continue
            shown = " | ".join(millions(None if fact is None else fact.value) for fact in facts)
            reverse = " (shown with the reverse sign)" if "negated" in (line.label or "") else ""
            out.append(f"{indent}{label}{reverse} | {line.tag} | {shown}")
        totals: dict[str, list[str]] = {}
        for each in section.sums:
            totals.setdefault(each.total, []).append(
                ("+ " if each.weight > 0 else "- ") + each.part
            )
        if totals:
            out.append("Sums the report states:")
            out.extend(f"  {total} = {' '.join(parts)}" for total, parts in totals.items())
    return "\n".join(out)


def _fewest_axes_first(breakdown: str) -> tuple[int, str]:
    """Order parts: a product or a business before a product of a business, then by name."""
    return (breakdown.count("|"), breakdown)


def _parts(
    report: Report, tag: str, columns: Sequence[tuple[date | None, date]]
) -> list[tuple[str, dict[tuple[date | None, date], int]]]:
    """Return the parts a report states a tag for, each with its amounts by column.

    Args:
        report: The report.
        tag: The tag, as this report writes it.
        columns: The periods and days to look at.

    Returns:
        Each breakdown, as the report's data file writes it, with its
        amount for each column it has one for; a single product or business
        before a combination.
    """
    wanted = set(columns)
    found: dict[str, dict[tuple[date | None, date], int]] = {}
    for fact in report.parts.values():
        if fact.tag == tag and fact.breakdown is not None and (fact.start, fact.end) in wanted:
            found.setdefault(fact.breakdown, {})[(fact.start, fact.end)] = fact.value
    return sorted(found.items(), key=lambda each: _fewest_axes_first(each[0]))


@dataclass(slots=True)
class _Line:
    """One tag over all reports, as a search gives it."""

    tag: str
    label: str
    shown_on: set[StatementKind] = field(default_factory=set)
    years: dict[date, int] = field(default_factory=dict)
    only_split: bool = True


def lines(filings: CompanyFilings, words: str) -> str:
    """Find the lines of a company's reports whose label or tag holds some words.

    Args:
        filings: The company and its reports.
        words: What to look for, whatever its capitals. Every word has to be
            in the label or the tag.

    Returns:
        Up to ``MOST_LINES`` lines, those a statement shows first: each with
        its tag, its newest label, where it stands, and its amounts for the
        newest fiscal years. Notes are included: a line of a note has no
        statement.
    """
    wanted = [word.lower() for word in words.split()]
    if not wanted:
        return "Give the words to look for, such as: interest expense."
    found: dict[str, _Line] = {}
    # The newest report first, so that a line carries its newest label.
    for report in reversed(filings.reports):
        view = report.view
        for fact in report.printed.report.instance.facts:
            if fact.unit != view.currency:
                continue
            label = label_of(report, fact.tag)
            text = f"{label} {fact.tag}".lower()
            if not all(word in text for word in wanted):
                continue
            line = found.setdefault(tag_key(fact.tag), _Line(fact.tag, label))
            line.shown_on.update(kind for kind, shown in view.lines.items() if fact.tag in shown)
            if fact.breakdown is None:
                line.only_split = False
                if _is_year(fact):
                    line.years.setdefault(fact.end, fact.value)
    if not found:
        return f"No line of {filings.company.name}'s reports has '{words}' in its label or tag."
    ordered = sorted(found.values(), key=lambda line: (not line.shown_on, line.tag))
    out = [f"{len(ordered)} lines with '{words}', the first {MOST_LINES} shown:"]
    out.append("label | tag | stands on | newest fiscal years, in millions")
    for line in ordered[:MOST_LINES]:
        where = ", ".join(sorted(_STATEMENT_WORDS[kind] for kind in line.shown_on)) or "a note only"
        if line.only_split:
            amounts = "(amounts only by a breakdown: show_history with the tag lists its parts)"
        else:
            newest = sorted(line.years.items(), reverse=True)[:4]
            amounts = ", ".join(f"{day}: {millions(value)}" for day, value in newest) or "-"
        out.append(f"{line.label} | {line.tag} | {where} | {amounts}")
    return "\n".join(out)


def _is_year(fact: Fact) -> bool:
    """Say whether a fact is a balance, or the flow of about a year."""
    if fact.start is None:
        return True
    return _YEAR_DAYS[0] <= (fact.end - fact.start).days + 1 <= _YEAR_DAYS[1]


def figure_history(state: Checked, figure: Figure) -> str:
    """Show one figure by fiscal year and for the newest quarters, with what each rests on.

    Args:
        state: The company, loaded and checked.
        figure: The figure.
    """
    loaded = state.loaded
    out = [
        f"{figure.value} of {state.filings.company.name}, in millions.",
        "period | amount | how | tags | report",
    ]
    for year in loaded.closed[-MOST_YEARS:]:
        amount = loaded.in_year(figure, year)
        head = f"fiscal year to {year.last_day}"
        if amount is None:
            out.append(f"{head} | - | no amount | |")
            continue
        tags, filing = rests_on(state, amount.rows)
        how = ", ".join(dict.fromkeys(row.found_as.value for row in amount.rows))
        out.append(f"{head} | {millions(amount.value)} | {how} | {tags} | {filing}")
    newest = loaded.trailing(figure)
    words = "newest balance sheet" if figure in BALANCE_SHEET_FIGURES else "trailing twelve months"
    if newest is None:
        out.append(f"{words} | - | cannot be formed | |")
    else:
        tags, filing = rests_on(state, newest.rows)
        # Where the four quarters cannot be formed, the twelve months are a
        # sum of three stretches (ADR 0095): the model is told, so that it
        # looks at those and not for a quarter's row.
        to_date = newest.rows == (loaded.twelve_months.get(figure),)
        how = (
            "the fiscal year plus this year to date less the year before's"
            if to_date
            else f"{len(newest.rows)} rows"
        )
        out.append(
            f"{words} to {newest.rows[-1].last_day} | {millions(newest.value)} | "
            f"{how} | {tags} | {filing}"
        )
    out.append("The newest rows:")
    for row in loaded.rows.get(figure, ())[-6:]:
        tags, filing = rests_on(state, (row,))
        head = (
            row.last_day.isoformat()
            if row.first_day is None
            else f"{row.first_day} to {row.last_day}"
        )
        out.append(f"{head} | {millions(row.value)} | {row.found_as.value} | {tags} | {filing}")
    return "\n".join(out)


def tag_history(filings: CompanyFilings, loaded: Loaded, tag: str) -> str:
    """Show one tag by fiscal year, as the newest report that states each year gives it.

    Args:
        filings: The company and its reports.
        loaded: The company's figures, for its fiscal years.
        tag: The tag, as a report writes it.
    """
    key = tag_key(tag)
    out = [f"{tag} of {filings.company.name}, in millions.", "period | amount | report"]
    seen = False
    for year in loaded.closed[-MOST_YEARS:]:
        assert year.last_day is not None
        found: tuple[Fact, str] | None = None
        # The newest report that states the year, as the load reads it.
        for report in reversed(filings.reports):
            fact = report.facts.get((key, year.first_day, year.last_day)) or report.facts.get(
                (key, None, year.last_day)
            )
            if fact is not None:
                found = (fact, report.printed.report.filing)
                break
        if found is None:
            out.append(f"fiscal year to {year.last_day} | - |")
        else:
            seen = True
            out.append(f"fiscal year to {year.last_day} | {millions(found[0].value)} | {found[1]}")
    if not seen:
        out.append(
            "No report gives this tag an amount for the company as a whole in a fiscal year a "
            "statement shows."
        )
    out.extend(_parts_by_year(filings, loaded, key))
    return "\n".join(out)


def _own_sum(report: Report, key: str) -> tuple[str, set[tuple[str, int]]] | None:
    """Return a report's own sum of a total, with the total as the report writes it."""
    for total, parts in report.view.signed.items():
        if tag_key(total) == key:
            return total, parts
    return None


def sum_history(filings: CompanyFilings, loaded: Loaded, total: str) -> str:
    """Show the lines a total's own sum adds in each fiscal year, ten years in one table.

    Each year is read from the newest report whose own sum of the total gives
    the year an amount, which is the yearly report of that year or a later
    one. A case that had to open ten statements one by one sees which lines
    make up a figure, and under which tags, in every year at once (ADR 0087).

    Args:
        filings: The company and its reports.
        loaded: The company's figures, for its fiscal years.
        total: The total's tag, as a report writes it.
    """
    key = tag_key(total)
    years = [year for year in loaded.closed[-TEN_YEARS:] if year.last_day is not None]
    # The report each year is read from: the newest whose own sum of the
    # total, and the total itself, are there for the year.
    chosen: list[tuple[date, Report | None]] = []
    for year in years:
        assert year.last_day is not None
        found: Report | None = None
        for candidate in reversed(filings.reports):
            if _own_sum(candidate, key) is not None and (
                candidate.facts.get((key, year.first_day, year.last_day)) is not None
            ):
                found = candidate
                break
        chosen.append((year.last_day, found))
    if all(report is None for _, report in chosen):
        return (
            f"No report of {filings.company.name} has its own sum of {total} for a fiscal year. "
            "A total is a line show_statement shows followed by = and its parts."
        )
    # Each line, under the tag and label of the newest report that adds it,
    # with what each year's report gives it: its sign and amount, "by part"
    # where the report states it only for parts of the company, "-" where it
    # gives the year no amount.
    lines: dict[str, tuple[str, str, bool, dict[date, str]]] = {}
    for (last_day, read_from), year in zip(reversed(chosen), reversed(years), strict=True):
        if read_from is None:
            continue
        report = read_from
        own = _own_sum(report, key)
        assert own is not None
        for part, sign in sorted(own[1]):
            part_key = tag_key(part)
            fact = report.facts.get((part_key, year.first_day, last_day))
            if fact is not None:
                cell = f"{'+' if sign > 0 else '-'}{millions(fact.value)}"
            elif (part_key, year.first_day, last_day) in report.only_by_part:
                cell = f"{'+' if sign > 0 else '-'}by part"
            else:
                cell = f"{'+' if sign > 0 else '-'} -"
            written, label, is_sum, cells = lines.setdefault(
                part_key, (part, label_of(report, part), part in report.view.signed, {})
            )
            cells.setdefault(last_day, cell)
    out = [
        f"The lines {filings.company.name}'s own sum of {total} adds, by fiscal year, in "
        "millions: each year from the newest report that shows it. + added, - taken away; "
        "'by part' where the report gives the line only for parts of the company "
        "(show_history of the tag shows the parts); (a sum) where the line is a sum itself, "
        "which show_sum shows.",
        "line | label | " + " | ".join(f"to {last_day}" for last_day, _ in chosen),
    ]
    for written, label, is_sum, cells in lines.values():
        name = f"{written} (a sum)" if is_sum else written
        out.append(
            f"{name} | {label} | " + " | ".join(cells.get(last_day, "") for last_day, _ in chosen)
        )
    out.append(
        "Read from: "
        + "; ".join(
            f"to {last_day}: {source.printed.report.filing}"
            for last_day, source in chosen
            if source is not None
        )
    )
    return "\n".join(out)


def _parts_by_year(filings: CompanyFilings, loaded: Loaded, key: str) -> list[str]:
    """Write the parts reports state a tag for, with their amounts in the newest fiscal years.

    Args:
        filings: The company and its reports.
        loaded: The company's figures, for its fiscal years.
        key: What the tag is matched by (``mapping.tag_key``).

    Returns:
        The lines to show; none where no report states the tag for a part.
    """
    years = [year for year in loaded.closed[-PART_YEARS:] if year.last_day is not None]
    # Each part by what it is matched by, under the name the newest report
    # gives it, with its amount for each year from the newest report that
    # states it.
    parts: dict[str, tuple[str, dict[date, int]]] = {}
    for report in reversed(filings.reports):
        for (tag, part, start, end), fact in report.parts.items():
            if tag != key or fact.breakdown is None:
                continue
            for year in years:
                if end == year.last_day and start in (None, year.first_day):
                    name, by_year = parts.setdefault(part, (fact.breakdown, {}))
                    by_year.setdefault(end, fact.value)
    if not parts:
        return []
    ordered = sorted(parts.values(), key=lambda each: _fewest_axes_first(each[0]))
    out = [
        "Its parts, where a report states the tag by a breakdown; a row can read a part:",
        "part | " + " | ".join(f"to {year.last_day}" for year in years),
    ]
    for name, by_year in ordered[:MOST_PARTS_IN_HISTORY]:
        amounts = " | ".join(
            millions(by_year.get(year.last_day)) for year in years if year.last_day is not None
        )
        out.append(f"{name} | {amounts}")
    if len(ordered) > MOST_PARTS_IN_HISTORY:
        out.append(f"and {len(ordered) - MOST_PARTS_IN_HISTORY} more parts")
    return out


def problem_text(problem: Problem) -> str:
    """Write one problem on one line: its kind, its period, and what the check says of it."""
    period = (
        f"to {problem.last_day}"
        if problem.first_day is None
        else f"{problem.first_day} to {problem.last_day}"
    )
    amount = "" if problem.amount is None else f" | amount {millions(problem.amount)}"
    return f"{problem.figure.value} | {problem.kind.value} | {period}{amount} | {problem.detail}"


def problems_text(problems: Sequence[Problem]) -> str:
    """Write problems one per line; "none" where there are none."""
    return "\n".join(f"- {problem_text(problem)}" for problem in problems) or "none"
