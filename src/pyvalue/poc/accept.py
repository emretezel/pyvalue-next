"""Whether a row of the agent is kept: tried in memory, and judged by the check (ADR 0068).

Nobody approves a row. Code tries it: the company is loaded and checked
again with the row, and the two checks are compared. A row is kept when all
of this holds:

1. **Every tag is in the company's filings**, with an amount in a period a
   statement shows: for the company as a whole, or for the part of it the
   row names (ADR 0070). A tag the agent remembers from elsewhere is refused
   before anything is loaded.
   A row that adds some tags and takes others away has to be of the kind
   that counts only where a report states every one of its tags
   (``read_all``): a difference with a line missing is no figure.
2. **The case's problems are gone.**
3. **No problem is new** among those about what the screen reads, anywhere
   in the company and whatever figure it is about.
4. **No amount is lost** that a fiscal year or the newest period had before,
   of any figure, unless a row of the answer says that figure is not printed
   for that period. A cost of revenue that turns out to be the cost of
   equipment takes gross profit with it; the answer has to say so, in a row
   of its own, or it is refused.

An answer may also hold **page amounts**: figures the agent read from a
report's page, where the tagged data gives none (``page_amounts``, ADR
0070). Each is checked before anything is loaded:

- The report is the company's, and its statements show the period: for a
  balance, a day of its balance sheet, or a day that opens or closes a
  period of its other statements (ADR 0097).
- Each number stands in the line of the page the answer names, as quoted.
- The page gives the number no tag. Where it does, the answer has to name
  the tag: tags first.
- The tagged data, read with the answer's rows, gives the figure no amount
  for that report and period: a page is read only where no tag is.

The same function is the agent's tool for trying a row before it answers, so
what it is shown is exactly what it will be judged by.

What this cannot do is said in ADR 0068: it can show that a row is wrong
more often than that it is right. "Not printed" and "right as loaded" settle
a problem on the agent's word, and are listed for reading.

Author: Emre Tezel
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from pyvalue.poc.cases import Case, Difference, difference
from pyvalue.poc.checks import Problem, ProblemKind
from pyvalue.poc.companies import YEARLY_FORMS
from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import tagged_amount
from pyvalue.poc.mapping import PlainMapping, Term, breakdown_key, tag_key
from pyvalue.poc.output import Checked
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.page_amounts import PageAmount, PrintedNumber, printed_value, stands_in
from pyvalue.poc.pages import PageError, Pages
from pyvalue.poc.pipeline import checked
from pyvalue.poc.screen import TEN_YEARS
from pyvalue.poc.section import printed_section
from pyvalue.poc.working_capital import is_left_out
from pyvalue.sources.pages import CELL_SEPARATOR
from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, Figure

# The figures a net line of a page is not: each is one side of it (ADR 0107).
_GROSS_INTEREST: frozenset[Figure] = frozenset({Figure.INTEREST_EXPENSE, Figure.INTEREST_INCOME})

# A line a page calls net: "Interest expense, net", "Net interest expense".
# "Net of" names what was taken off a gross line, such as interest net of the
# amounts capitalised, which is still the interest charged to the period.
_NET_LINE: re.Pattern[str] = re.compile(r"\bnet\b(?! of\b)", re.IGNORECASE)

# What a period is called where an amount is compared.
_YEAR: str = "fiscal year"
_NEWEST: str = "newest period"


@dataclass(frozen=True, slots=True)
class Change:
    """An amount a row changed, for a fiscal year or the newest period.

    Attributes:
        figure: The figure.
        period: `fiscal year`, or `newest period` for the trailing twelve
            months and the newest balance sheet.
        last_day: The last day of the period.
        before: The amount without the row; None where there was none.
        after: The amount with it; None where there is none.
    """

    figure: Figure
    period: str
    last_day: date
    before: int | None
    after: int | None


@dataclass(frozen=True, slots=True)
class Trial:
    """What trying an answer gave.

    Attributes:
        kept: Whether code keeps the rows.
        refusals: Where it does not, each reason in words; empty where it
            does.
        changes: The amounts the rows change.
        difference: The problems that went, came and stay, in the company.
        after: The company loaded and checked with the rows; None where a
            row was refused before anything was loaded.
    """

    kept: bool
    refusals: tuple[str, ...]
    changes: tuple[Change, ...]
    difference: Difference
    after: Checked | None


def unknown_tags(filings: CompanyFilings, rows: Sequence[AgentRow]) -> tuple[Term, ...]:
    """Return the tags of some rows that no report of the company gives an amount for.

    An amount counts where it is in the report's currency, in a period or
    on a day a statement shows, and for what the row reads the tag for: the
    company as a whole (``filings.Report.facts``), or the part of it the row
    names (``filings.Report.parts``).
    """
    whole = {key for report in filings.reports for key, _, _ in report.facts}
    parts = {(key, part) for report in filings.reports for key, part, _, _ in report.parts}

    def known(term: Term) -> bool:
        if term.breakdown is None:
            return tag_key(term.tag) in whole
        return (tag_key(term.tag), breakdown_key(term.breakdown)) in parts

    return tuple(dict.fromkeys(term for row in rows for term in row.terms if not known(term)))


def _amounts(state: Checked) -> dict[tuple[Figure, str, date], int]:
    """A company's amounts for what the screen reads: ten fiscal years and the newest period."""
    loaded = state.loaded
    found: dict[tuple[Figure, str, date], int] = {}
    for figure in loaded.rows:
        for year in loaded.closed[-TEN_YEARS:]:
            amount = loaded.in_year(figure, year)
            if amount is not None and year.last_day is not None:
                found[(figure, _YEAR, year.last_day)] = amount.value
        newest = loaded.trailing(figure)
        if newest is not None:
            found[(figure, _NEWEST, newest.rows[-1].last_day)] = newest.value
    return found


def _words(problem: Problem) -> str:
    """A problem in a few words, for a reason."""
    return f"{problem.figure.value} {problem.kind.value} for the period to {problem.last_day}"


def _days(period: tuple[date | None, date]) -> str:
    """Write a period, or a day, as a reason names it."""
    first_day, last_day = period
    return f"{last_day}" if first_day is None else f"{first_day} to {last_day}"


def _quote_refusals(
    pages: Pages, report: Report, number: PrintedNumber, figure: Figure
) -> list[str]:
    """Say why a number an answer quotes from a page is not taken; nothing where it is.

    The number has to stand in the line named, and the page must give it no
    tag: a number the page tags is read from the tagged data, by a row. And
    a row of a table that the page calls a net one is not quoted as interest
    expense or as interest income: it is the two together (ADR 0107).
    """
    try:
        lines = pages.lines(report, number.page)
    except PageError as failure:
        return [str(failure)]
    if not 1 <= number.line <= len(lines):
        return [f"the page {number.page} has the lines 1 to {len(lines)}, and no {number.line}"]
    line = lines[number.line - 1]
    reason = stands_in(line.text, number.printed)
    if reason is not None:
        return [f"line {number.line} of {number.page}: {reason}"]
    # Only a row of a table has a label: in a sentence of the discussion the
    # words around a number say what it is, and "net" may be about another.
    label, cells, _ = line.text.partition(CELL_SEPARATOR)
    label = label.strip()
    if cells and figure in _GROSS_INTEREST and _NET_LINE.search(label):
        return [
            f"line {number.line} of {number.page} reads '{label}': a net line is not "
            f"{figure.value}. Where the company prints only the net figure, it is "
            "net_interest_expense, and this figure is not printed"
        ]
    size = abs(printed_value(number.printed))
    for tagged in line.tagged:
        try:
            same = abs(printed_value(tagged.printed)) == size
        except PocError:
            # The page tags a dash or a word here, which is no number.
            same = False
        if same:
            name = (
                tagged.tag
                if tagged.breakdown is None
                else f"{tagged.tag} for the part {tagged.breakdown}"
            )
            return [
                f"line {number.line} of {number.page} tags this number as {name}: name the tag "
                "in a row; a number is quoted from a page only where the page gives it no tag"
            ]
    return []


def _working_capital_refusals(filings: CompanyFilings, rows: Sequence[AgentRow]) -> tuple[str, ...]:
    """Say why a row for working capital added is not taken (ADR 0119).

    Two things code can hold a row against, whatever the page looks like:

    - A line that is never working capital: a pension or benefit plan's,
      lending, a deferred tax, restricted cash (``working_capital.LEFT_OUT``).
      Not refused: a line under a tag for deferred income taxes that the
      page of a yearly report sets in its section of changes under another
      name. Lumentum prints "Income taxes, net" so (ADR 0121).
    - A line named with one it is a part of: the amount would count twice.

    A line's sign is not held against the statement's own sum. That was
    tried: it refused no wrong row and two right ones. Starbucks tags an
    increase in its prepaid expenses with a minus, against the tag's
    meaning, and the row that takes the line with the sum's sign is the one
    that gives what the page prints.
    """
    # Every tag a tag's own sums hold, over all reports.
    holds: dict[str, set[str]] = {}
    for report in filings.reports:
        for total, parts in report.view.signed.items():
            holds.setdefault(tag_key(total), set()).update(tag_key(part) for part, _ in parts)
    reasons: list[str] = []
    for row in rows:
        if row.figure is not Figure.WORKING_CAPITAL_ADDED:
            continue
        named = {tag_key(term.tag) for term in row.terms if term.breakdown is None}
        for term in row.terms:
            if term.breakdown is not None:
                continue
            key = tag_key(term.tag)
            if is_left_out(term.tag) and not _counted_on_a_page(filings, term.tag):
                reasons.append(
                    f"the row of working_capital_added names {term.tag}, which is never working "
                    "capital: a pension or benefit plan's line, lending, a deferred tax, "
                    "restricted cash or an investment"
                )
            inside = sorted(holds.get(key, set()) & named)
            if inside:
                reasons.append(
                    f"the row of working_capital_added names {term.tag} and {inside[0]}, which "
                    "is a part of it: the amount would count twice"
                )
    return tuple(dict.fromkeys(reasons))


def _counted_on_a_page(filings: CompanyFilings, tag: str) -> bool:
    """Say whether a deferred-income-tax tag is a line of some yearly report's printed section.

    Where the page sets a line in its section of changes under a name
    that is no deferred tax's, the author's rule counts it whatever its tag
    (ADR 0119, ADR 0121).
    """
    if _DEFERRED_INCOME_TAX not in tag.lower():
        return False
    key = tag_key(tag)
    for report in filings.reports:
        if report.printed.report.form not in YEARLY_FORMS:
            continue
        printed = printed_section(report)
        if printed is not None and key in {
            tag_key(each) for each in printed.counted - printed.deferred
        }:
            return True
    return False


# A fiscal year is at least this many days long: a year of 52 weeks less a
# few days, and never a stretch of three quarters.
_A_YEAR_OF_DAYS: int = 350

# How a tag for deferred income taxes reads, whatever its capitals.
_DEFERRED_INCOME_TAX: str = "deferredincometax"


def _pages_only_refusals(
    filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow], amount: PageAmount
) -> list[str]:
    """Say why a number from a report without tagged statements is not taken (ADR 0120).

    Such a report is quoted for a balance on the last day of a fiscal year,
    which the company's tagged yearly reports tell, and only where no tagged
    report gives the figure for that day.
    """
    if amount.figure not in BALANCE_SHEET_FIGURES or amount.first_day is not None:
        return [
            "the report carries no tagged statements, and is quoted only for a balance on the "
            "last day of a fiscal year"
        ]
    tagged = [each for each in filings.reports if not each.pages_only]
    year_ends = sorted(
        {
            day
            for each in tagged
            if each.printed.report.yearly
            for first, last in each.view.flow_periods
            if (last - first).days >= _A_YEAR_OF_DAYS
            for day in (first - timedelta(days=1), last)
        }
    )
    if amount.last_day not in year_ends:
        listed = ", ".join(day.isoformat() for day in year_ends) or "none"
        return [
            "the day is not the last day of a fiscal year of the company's tagged yearly "
            f"reports; those are: {listed}"
        ]
    reasons: list[str] = []
    for each in tagged:
        given = tagged_amount(each, amount.figure, None, amount.last_day, mapping, rows)
        if given is not None:
            reasons.append(
                f"the tagged data of {each.printed.report.filing} gives {given:,} for it; a "
                "number from a report without tagged statements is only for a day no tagged "
                "report gives the figure for"
            )
    return reasons


def page_refusals(
    filings: CompanyFilings,
    mapping: PlainMapping,
    rows: Sequence[AgentRow],
    kept: Sequence[PageAmount],
    proposed: Sequence[PageAmount],
    pages: Pages,
) -> tuple[str, ...]:
    """Say why page amounts of an answer are not taken; nothing where all of them are.

    Args:
        filings: The company and its reports.
        mapping: The plain mapping.
        rows: The rows the company would be read with: those kept and those
            of the answer.
        kept: The page amounts already kept for the company.
        proposed: The page amounts of the answer.
        pages: The company's saved pages.

    Returns:
        Each reason in words. A page amount is taken where the report is the
        company's and its statements show the period, no other page amount
        stands for the same report, figure and period, the tagged data gives
        the figure nothing there, and every number stands in its line
        without a tag of the page.
    """
    reports = {report.printed.report.filing: report for report in filings.reports}
    taken = {each.place for each in kept}
    reasons: list[str] = []
    for amount in proposed:
        where = f"{amount.figure.value} of {amount.filing} for {_days(amount.period)}"
        report = reports.get(amount.filing)
        if report is None:
            reasons.append(
                f"{filings.company.name} has no report with the filing number {amount.filing}"
            )
            continue
        if amount.place in taken:
            reasons.append(f"{where}: a page amount is already given for it")
        taken.add(amount.place)
        on_a_day = amount.figure in BALANCE_SHEET_FIGURES
        if report.pages_only:
            # A yearly report without tagged statements (ADR 0120).
            reasons.extend(
                f"{where}: {reason}"
                for reason in (
                    *_pages_only_refusals(filings, mapping, rows, amount),
                    *(
                        refusal
                        for number in amount.numbers
                        for refusal in _quote_refusals(pages, report, number, amount.figure)
                    ),
                )
            )
            continue
        # A balance may be quoted for a day beside the balance sheet too:
        # the report prints it in its statement of equity or of cash flows,
        # or among its selected data of five years (ADR 0097).
        shown: list[tuple[date | None, date]] = (
            [(None, day) for day in sorted({*report.view.balance_days, *report.days_beside})]
            if on_a_day
            else sorted(report.view.flow_periods)
        )
        if amount.period not in shown:
            kind = "day" if on_a_day else "period"
            listed = ", ".join(_days(each) for each in shown) or "none"
            reasons.append(
                f"{where}: the report's statements show no such {kind}; they show: {listed}"
            )
            continue
        tagged = tagged_amount(
            report, amount.figure, amount.first_day, amount.last_day, mapping, rows
        )
        if tagged is not None:
            reasons.append(
                f"{where}: the tagged data gives {tagged:,} for it; a number from a page is only "
                "for a report and period the tagged data gives nothing for"
            )
        for number in amount.numbers:
            reasons.extend(
                f"{where}: {reason}"
                for reason in _quote_refusals(pages, report, number, amount.figure)
            )
    # Two numbers of one page that is not there give the reason once.
    return tuple(dict.fromkeys(reasons))


def try_rows(
    filings: CompanyFilings,
    mapping: PlainMapping,
    kept: Sequence[AgentRow],
    case: Case,
    proposed: Sequence[AgentRow],
    before: Checked | None = None,
    *,
    kept_amounts: Sequence[PageAmount] = (),
    proposed_amounts: Sequence[PageAmount] = (),
    pages: Pages | None = None,
) -> Trial:
    """Try an answer to a case, and say whether code keeps it.

    Args:
        filings: The company and its reports.
        mapping: The plain mapping.
        kept: The rows already kept for the company.
        case: The case the answer is for.
        proposed: The rows of the answer.
        before: The company loaded and checked with ``kept`` and
            ``kept_amounts``, where the caller has it; it is made here
            otherwise.
        kept_amounts: The page amounts already kept for the company.
        proposed_amounts: The page amounts of the answer.
        pages: The company's saved pages, where the caller has read some;
            they are read here otherwise.

    Returns:
        Whether the answer is kept, why not, and what it changes.
    """
    was = before if before is not None else checked(filings, mapping, kept, kept_amounts)
    rows = (*kept, *proposed)
    name = filings.company.name
    not_there = tuple(
        f"{term.tag} has no amount for the company as a whole in any report of {name}"
        if term.breakdown is None
        else f"{term.tag} has no amount for the part {term.breakdown} in any report of {name}"
        for term in unknown_tags(filings, proposed)
    )
    # A difference that would be read with a line missing (ADR 0070).
    not_whole = tuple(
        f"the row of {row.figure.value} adds some tags and takes others away, so it has to "
        f"count only where a report states every one of them: give it as "
        f"{RowKind.READ_ALL.value}, not {RowKind.READ_AS.value}"
        for row in proposed
        if row.takes_a_tag_away
    )
    # A gross interest line read from the tag of the net one (ADR 0107).
    net_tags = {
        tag_key(term.tag)
        for reading in mapping.get(Figure.NET_INTEREST_EXPENSE, ())
        for term in reading.terms
    }
    not_gross = tuple(
        f"the row of {row.figure.value} reads {term.tag}, which is the company's net interest "
        f"line: a net line is not {row.figure.value}. Where the company prints only the net "
        "figure, it is net_interest_expense, and this figure is not printed"
        for row in proposed
        if row.figure in _GROSS_INTEREST and len(row.terms) == 1
        for term in row.terms
        if tag_key(term.tag) in net_tags
    )
    # A row for debt beside liabilities held for sale is for the days the
    # doubt names: the note's lines belong to those days alone (ADR 0110).
    # EQT's row for the end of 2017 went on "from 2018" with one more tag,
    # and counted a credit facility twice in six later years.
    held_for_sale = {
        problem.last_day
        for problem in case.problems
        if problem.kind is ProblemKind.DEBT_HELD_FOR_SALE
    }
    only_held_for_sale = bool(held_for_sale) and all(
        problem.kind is ProblemKind.DEBT_HELD_FOR_SALE for problem in case.problems
    )
    beyond = tuple(
        f"the row of {row.figure.value} holds for days the doubt does not name: for "
        f"{ProblemKind.DEBT_HELD_FOR_SALE.value} give one row for each day named, with that "
        "day as its first and its last day, and leave every other day as it is"
        for row in proposed
        if only_held_for_sale
        and row.figure is case.figure
        and row.kind is not RowKind.AS_LOADED
        and not (row.since == row.until and row.until in held_for_sale)
    )
    not_working_capital = _working_capital_refusals(filings, proposed)
    not_quoted = (
        page_refusals(filings, mapping, rows, kept_amounts, proposed_amounts, pages or Pages())
        if proposed_amounts
        else ()
    )
    if not_there or not_whole or not_gross or beyond or not_working_capital or not_quoted:
        # Refused before anything is loaded: a tag or a number that is not
        # where the answer says it is, a row that could give a part of its
        # sum, a net line given as one of its two sides, or a row for days
        # nobody asked about.
        before_loading = (
            *not_there,
            *not_whole,
            *not_gross,
            *beyond,
            *not_working_capital,
            *not_quoted,
        )
        return Trial(False, before_loading, (), Difference((), (), was.problems), None)

    now = checked(filings, mapping, rows, (*kept_amounts, *proposed_amounts))
    changed = difference(was.problems, now.problems)
    amounts_before, amounts_after = _amounts(was), _amounts(now)
    changes = tuple(
        Change(figure, period, last_day, amounts_before.get(key), amounts_after.get(key))
        for key in sorted({*amounts_before, *amounts_after}, key=lambda k: (k[0].value, k[2], k[1]))
        for figure, period, last_day in (key,)
        if amounts_before.get(key) != amounts_after.get(key)
    )

    refusals: list[str] = []
    still = {problem.key for problem in now.problems}
    refusals.extend(
        f"still there: {_words(problem)}" for problem in case.problems if problem.key in still
    )
    refusals.extend(f"new: {_words(problem)}" for problem in changed.new if problem.asked)
    for change in changes:
        said = any(
            row.figure is change.figure
            and row.kind is RowKind.NOT_PRINTED
            and row.covers(change.last_day)
            for row in proposed
        )
        if change.after is None and not said:
            refusals.append(
                f"lost: {change.figure.value} of {change.before} for the {change.period} to "
                f"{change.last_day}; an amount may go only where a row says the figure is not "
                "printed for that period"
            )
    return Trial(not refusals, tuple(refusals), changes, changed, now)
