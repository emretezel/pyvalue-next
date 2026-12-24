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
set further in. Where the page sets no line in, where the statement has no
such heading, and for a report whose page carries no tags, it gives nothing,
and the check falls back on the outline.

Author: Emre Tezel
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from pyvalue.poc.filings import Report
from pyvalue.poc.working_capital import OPERATING_TOTALS
from pyvalue.sources import PageNotReadableError
from pyvalue.sources.pages import CELL_SEPARATOR, PageLine
from pyvalue.sources.sec import document_lines, report_documents, saved_documents

# What the heading of the section speaks of: "Changes in operating assets and
# liabilities", "Changes in:", "(Increase) decrease in:", "Changes in
# operational working capital, excluding cash and debt".
_HEADING: re.Pattern[str] = re.compile(
    r"\bchanges?\b|\bincrease|\bdecrease|working capital", re.IGNORECASE
)
# The heading over the whole reconciliation can speak of changes too, and is
# not the section's: "Adjustments to reconcile net income to net cash
# provided by operating activities, net of changes from acquisitions".
_NOT_THE_SECTION: re.Pattern[str] = re.compile(r"adjustment|reconcil", re.IGNORECASE)
_DIGIT: re.Pattern[str] = re.compile(r"\d")
# How a page names a line of a pension or benefit plan, which is never
# working capital wherever it is printed: the author's rule (ADR 0119).
# Xcel Energy prints "Pension and other employee benefit obligations" in
# its section under a tag for employee-related liabilities, which no word
# of the tag gives away. No other name takes a line out of its section: a
# name that speaks of deferred taxes was tried, and took out Teledyne's
# "Deferred and income taxes payable, net", which is mostly taxes payable.
_NEVER: re.Pattern[str] = re.compile(
    r"pension|post-?retirement|retiree|benefit plan|\bopeb\b", re.IGNORECASE
)
# How a page names a deferred tax. A tag for deferred income taxes is left
# out of working capital (ADR 0085), and where the page's name agrees, it
# stays out: Micron prints "Deferred income taxes, net" in its section.
# Where the page names the line otherwise, the name is gone by: Lumentum
# prints "Income taxes, net" under that tag, and RTX "Income taxes".
_DEFERRED: re.Pattern[str] = re.compile(r"deferred", re.IGNORECASE)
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
            or benefit plan's. They are no working capital.
        deferred: The tags of those among them that the page names as a
            deferred tax. They are counted like any line of the section,
            but for one under a tag for deferred income taxes, which the
            figure's meaning leaves out.
    """

    inside: frozenset[str]
    never: frozenset[str]
    deferred: frozenset[str] = frozenset()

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


def section_of(lines: Sequence[PageLine]) -> PrintedSection | None:
    """Read the section of changes off the lines of a page.

    The statement is the first table that holds the total of operating cash
    flow for the company as a whole. In it, a heading is a row without an
    amount that speaks of changes, and its section is the rows after it
    that stand further in. A heading further in than the open one is a
    heading inside its section. Several headings side by side, one for
    assets and one for liabilities, are one section.

    Args:
        lines: The lines of a page.

    Returns:
        The section, or None where the page does not say: no statement with
        tags on it, no such heading, or a heading whose first line stands
        no further in than it does.
    """
    total = next((index for index, line in enumerate(lines) if _is_the_total(line)), None)
    if total is None:
        return None
    table = lines[total].table
    inside: set[str] = set()
    never: set[str] = set()
    deferred: set[str] = set()
    # How far in the open section's heading stands, and whether a line of
    # the section has come yet.
    floor: int | None = None
    waiting = False
    for line in lines[:total]:
        if line.table != table:
            continue
        label, _, cells = line.text.partition(CELL_SEPARATOR)
        tags = _tags(line)
        is_heading = (
            not tags
            and not _DIGIT.search(cells)
            and _HEADING.search(label) is not None
            and _NOT_THE_SECTION.search(label) is None
        )
        if is_heading and (floor is None or line.indent <= floor):
            if waiting:
                return None
            floor, waiting = line.indent, True
        elif floor is not None and line.indent >= floor + _A_STEP:
            if tags:
                waiting = False
                inside |= tags
                if _NEVER.search(label):
                    never |= tags
                if _DEFERRED.search(label):
                    deferred |= tags
        elif floor is not None and not is_heading:
            # The first row that stands where the heading does ends the
            # section. Where it is the first row after the heading, the
            # page sets nothing in, and does not say where the section ends.
            if waiting:
                return None
            floor = None
    if waiting or not inside:
        return None
    return PrintedSection(frozenset(inside), frozenset(never), frozenset(deferred))


@lru_cache(maxsize=_KEPT)
def _of_the_filing(path: Path, form: str) -> PrintedSection | None:
    """Read the section off the saved pages of one filing; kept, for a page takes long to read."""
    for document in report_documents(saved_documents(path), form):
        try:
            found = section_of(document_lines(path, document.name))
        except PageNotReadableError:
            # A PDF whose text is noise says nothing of the layout.
            continue
        if found is not None:
            return found
    return None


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
    return _of_the_filing(report.path, report.printed.report.form)
