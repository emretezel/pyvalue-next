"""Where a cash-flow statement's section of changes ends, as its page sets it (ADR 0121).

Working capital added is the lines a cash-flow statement prints in its
section of changes in operating assets and liabilities (ADR 0119). Which
lines those are is a matter of the page's layout: the lines of the section
stand further in than its heading, and the first line that stands where the
heading does, an "other, net" as a rule, is outside it. The outline in the
tagged data often says otherwise: ExxonMobil's places "All other items -
net" in the section, and the page prints it after the section.

This module reads the section off the page. It answers only where the page
says so itself: a heading that speaks of changes, with the lines after it
set further in. Where the page sets no line in and where the statement has
no such heading it gives nothing, and the check falls back on another
report's page or on the outline. A page from before the tags were in it is
read by its rows' words, for the rows whose words are a tagged line's.

Author: Emre Tezel
"""

import re
from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from pyvalue.poc.filings import Report, statement_labels
from pyvalue.poc.working_capital import OPERATING_TOTALS, names_income_taxes, names_lending
from pyvalue.sources import PageNotReadableError
from pyvalue.sources.pages import CELL_SEPARATOR, PageLine
from pyvalue.sources.sec import (
    StatementKind,
    document_lines,
    report_documents,
    saved_documents,
)

# What the heading of the section speaks of: "Changes in operating assets and
# liabilities", "Changes in:", "(Increase) decrease in:", "Changes in
# operational working capital, excluding cash and debt".
_HEADING: re.Pattern[str] = re.compile(
    r"\bchanges?\b|\bincrease|\bdecrease|working capital", re.IGNORECASE
)
# The heading over the whole reconciliation can speak of changes too, and is
# not the section's: "Adjustments to reconcile net income to net cash
# provided by operating activities, net of changes from acquisitions". It
# begins with the adjustments or speaks of reconciling. A section's own
# heading may end with them: Howmet's "Changes in assets and liabilities,
# excluding effects of acquisitions, divestitures, and foreign currency
# translation adjustments".
_NOT_THE_SECTION: re.Pattern[str] = re.compile(r"^\W*adjustments?\b|reconcil", re.IGNORECASE)
_DIGIT: re.Pattern[str] = re.compile(r"\d")
# How a page names a line of a pension or benefit plan, which is never
# working capital wherever it is printed: the author's rule (ADR 0119).
# Xcel Energy prints "Pension and other employee benefit obligations" in
# its section under a tag for employee-related liabilities, which no word
# of the tag gives away. "Retirement related" and "Retirement benefits" are
# the same plans (ADR 0133); asset retirement obligations are not.
_PLAN: re.Pattern[str] = re.compile(
    r"pension|post-?retirement|retiree|benefit plan|\bopeb\b"
    r"|retirement[- ]related|retirement benefits?",
    re.IGNORECASE,
)


def _is_never(label: str) -> bool:
    """Say whether a page names a line a pension plan's, or income taxes or lending alone."""
    return _PLAN.search(label) is not None or names_income_taxes(label) or names_lending(label)


# By how many points a row has to stand further in than a heading to be under
# it: less is the page's rounding, a padding of `2px` beside one of `1pt`.
_A_STEP: int = 2
# How many filings' sections are kept: a check asks for a company's ten
# yearly reports again each time rows are tried.
_KEPT: int = 512


@dataclass(frozen=True, slots=True)
class PrintedSection:
    """The lines a page sets in under its heading of changes in assets and liabilities.

    Attributes:
        inside: The tags of those lines, as ``pyvalue.sources.xbrl`` writes
            a tag.
        never: The tags of those among them that the page names as a pension
            or benefit plan's, or as income taxes. They are no working
            capital.
        outside: The tags of the statement's other rows down to the total
            of operating cash flow: the lines the page prints outside the
            section. A tag in neither set is not on this page, or is a row
            whose words matched no tagged line.
        by_words: Whether the rows were told by their words, on a page
            without tags, and not by the page's own tags.
    """

    inside: frozenset[str]
    never: frozenset[str]
    outside: frozenset[str] = frozenset()
    by_words: bool = False

    def knows(self, tags: Set[str]) -> bool:
        """Say whether every one of some lines is a row this page was read to print."""
        return tags <= self.inside | self.outside

    @property
    def counted(self) -> frozenset[str]:
        """The lines of the section that are working capital."""
        return self.inside - self.never


def _tags(line: PageLine) -> set[str]:
    """The tags of a line's amounts, whatever part of the company each is stated for.

    Insulet prints "Accounts receivable" and "Accounts receivable - related
    party" as two lines of its section under one tag, each for a part.
    """
    return {amount.tag for amount in line.tagged}


def _is_the_total(line: PageLine) -> bool:
    """Say whether a line is the total of operating cash flow of the company as a whole.

    A report of a parent and its subsidiaries prints a statement for each;
    the subsidiary's total is stated for a part.
    """
    return line.table is not None and any(
        amount.tag in OPERATING_TOTALS and amount.breakdown is None for amount in line.tagged
    )


def _plain(label: str) -> str:
    """A label without its capitals, spaces and marks, to hold a page's words against a tag's."""
    return "".join(each for each in label.lower() if each.isalnum())


def _by_their_words(labels: Mapping[str, str]) -> dict[str, str]:
    """The tag of each label that only one line of the statement carries."""
    found: dict[str, str | None] = {}
    for tag, label in labels.items():
        plain = _plain(label)
        # Two lines with one label, an "other, net" in two places, are told
        # apart by nothing on a page without tags: neither is matched.
        found[plain] = tag if plain not in found else None
    return {plain: tag for plain, tag in found.items() if tag is not None and plain}


def section_of(
    lines: Sequence[PageLine], labels: Mapping[str, str] | None = None
) -> PrintedSection | None:
    """Read the section of changes off the lines of a page.

    The statement is the first table that holds the total of operating cash
    flow for the company as a whole. In it, a heading is a row without an
    amount that speaks of changes, and its section is the rows after it
    that stand further in. A heading further in than the open one is a
    heading inside its section. Several headings side by side, one for
    assets and one for liabilities, are one section.

    A page from before the tags were in it, which states fiscal 2016, sets
    its lines in all the same. Its rows are told by their words: a row
    whose label is letter for letter the label the tagged statement gives
    one of its lines, and only one, is that line (ADR 0122). A row whose
    words match no label is in neither set, and nothing is said of it.

    Args:
        lines: The lines of a page.
        labels: For a page without tags, the label of each line of the
            report's cash-flow statement by its tag
            (``filings.statement_labels``). Left out, only the page's own
            tags are gone by.

    Returns:
        The section, or None where the page does not say: no statement
        found on it, no such heading, or a heading whose first line stands
        no further in than it does.
    """
    totals = [index for index, line in enumerate(lines) if _is_the_total(line)]
    by_words: dict[str, str] = {}
    if not totals and labels is not None:
        by_words = _by_their_words(labels)
        named = {_plain(labels[each]) for each in OPERATING_TOTALS if each in labels}
        totals = [
            index
            for index, line in enumerate(lines)
            if line.table is not None
            and _plain(line.text.partition(CELL_SEPARATOR)[0]) in named
            and _DIGIT.search(line.text.partition(CELL_SEPARATOR)[2])
        ]
    # The total stands in more tables than the statement. IDEX and Humana
    # print it in a table of their discussion of liquidity first, which has
    # no heading of changes: such a table is passed by. The first table
    # with such a heading is the statement, and where it sets nothing in,
    # no later table is asked: Equifax's note on a change of method prints
    # three lines of the statement again, set in as the statement is not.
    for total in totals:
        has_heading, found = _section_above(lines, total, by_words)
        if has_heading:
            return found
    return None


def _section_above(
    lines: Sequence[PageLine], total: int, by_words: Mapping[str, str]
) -> tuple[bool, PrintedSection | None]:
    """Read the section of the table whose total of operating cash flow stands at a line.

    Returns:
        Whether the table has a heading of changes at all, and the section
        where the table shows one.
    """
    table = lines[total].table
    inside: set[str] = set()
    never: set[str] = set()
    outside: set[str] = set()
    # How far in the open section's heading stands, and whether a line of
    # the section has come yet.
    floor: int | None = None
    waiting = False
    seen = False
    for line in lines[:total]:
        if line.table != table:
            continue
        label, _, cells = line.text.partition(CELL_SEPARATOR)
        has_amount = _DIGIT.search(cells) is not None
        tags = _tags(line)
        if not tags and has_amount and _plain(label) in by_words:
            tags = {by_words[_plain(label)]}
        is_heading = (
            not tags
            and not has_amount
            and _HEADING.search(label) is not None
            and _NOT_THE_SECTION.search(label) is None
        )
        if is_heading and (floor is None or line.indent <= floor):
            if waiting:
                return True, None
            floor, waiting, seen = line.indent, True, True
        elif floor is not None and line.indent >= floor + _A_STEP:
            if tags or has_amount:
                waiting = False
                inside |= tags
                if _is_never(label):
                    never |= tags
        elif floor is not None and not is_heading:
            # The first row that stands where the heading does ends the
            # section. Where it is the first row after the heading, the
            # page sets nothing in, and does not say where the section ends.
            if waiting:
                return True, None
            floor = None
            outside |= tags
        else:
            outside |= tags
    if waiting or not inside:
        return seen, None
    return True, PrintedSection(
        frozenset(inside),
        frozenset(never),
        frozenset(outside - inside),
        by_words=bool(by_words),
    )


@lru_cache(maxsize=_KEPT)
def _of_the_filing(
    path: Path, form: str, labels: tuple[tuple[str, str], ...]
) -> PrintedSection | None:
    """Read the section off the saved pages of one filing; kept, for a page takes long to read."""
    for document in report_documents(saved_documents(path), form):
        try:
            found = section_of(document_lines(path, document.name), dict(labels))
        except PageNotReadableError:
            # A PDF whose text is noise says nothing of the layout.
            continue
        if found is not None:
            return found
    return None


# How many filings' names of their tagged lines are kept. They are asked for
# the few companies that print their working capital as one line, a
# company's yearly reports one after the other.
_NAMES_KEPT: int = 32


@lru_cache(maxsize=_NAMES_KEPT)
def _names_of_the_filing(path: Path, form: str) -> Mapping[str, str]:
    """The words one filing's pages print beside each tag: the row the tag stands first in."""
    names: dict[str, str] = {}
    for document in report_documents(saved_documents(path), form):
        try:
            lines = document_lines(path, document.name)
        except PageNotReadableError:
            continue
        for line in lines:
            if line.table is None:
                continue
            label = line.text.partition(CELL_SEPARATOR)[0]
            for amount in line.tagged:
                if amount.breakdown is None:
                    names.setdefault(amount.tag, label)
    return names


def printed_name(report: Report, tag: str) -> str | None:
    """Return the words a report's page prints beside a tag: the label of the row it stands in.

    The tagged data gives a line of a note the tag's standard label, not
    the company's words: Chevron's "income and other taxes payable" stands
    under the standard tag for income taxes payable. Only the page says
    what the company calls the line (ADR 0126).

    Returns:
        The label of the first row of a table that carries the tag for the
        company as a whole; None where the report has no saved page, or its
        page carries no such tag.

    Raises:
        SourceError: If the saved filing cannot be read.
    """
    if report.path is None:
        return None
    return _names_of_the_filing(report.path, report.printed.report.form).get(tag)


def printed_section(report: Report) -> PrintedSection | None:
    """Read a report's section of changes in assets and liabilities off its pages.

    Args:
        report: A report of a company.

    Returns:
        The section as the page sets it, or None where the report has no
        saved page or its page does not say (``section_of``).

    Raises:
        SourceError: If the saved filing cannot be read.
    """
    if report.path is None:
        return None
    labels = statement_labels(report, StatementKind.CASH_FLOW)
    return _of_the_filing(report.path, report.printed.report.form, tuple(sorted(labels.items())))
