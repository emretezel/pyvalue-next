"""A company's saved reports, as the trial reads them (ADR 0068, ADR 0090).

A company's reports are found on disk under the SEC's numbers it files under
and read once: the load, the check and every tool of the agent then work on
what is in memory, so a row can be tried in a fraction of a second.

A report is read with ``pyvalue.statements``' own view of it (``ReportView``):
which periods its statements show and in which currency. That is reading, not
judgement, and the load's rules are not applied.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from pyvalue.poc.companies import YEARLY_FORMS, Company
from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.sources.sec import (
    PrintedReport,
    SavedReport,
    StatementKind,
    read_printed_report,
    saved_packages,
)
from pyvalue.sources.sec.package import read_manifest
from pyvalue.sources.xbrl import STANDARD_LABEL, Fact, Instance
from pyvalue.statements.load.report_view import ReportView

# The forms read: a US company's yearly and quarterly report, each with its
# amended form. A company that files another yearly form is not in the trial.
FORMS: frozenset[str] = YEARLY_FORMS | {"10-Q", "10-Q/A"}

# Told how far the reading is: (reports done, reports in all).
type Progress = Callable[[int, int], None]

# A report's amounts for the company as a whole, by tag and period.
type Facts = Mapping[tuple[str, date | None, date], Fact]

# A report's amounts for a part of the company, by tag, breakdown and period.
type Parts = Mapping[tuple[str, str, date | None, date], Fact]

# The lines a report gives an amount only for parts of the company, by tag and
# period, each with the tag as the report writes it.
type OnlyByPart = Mapping[tuple[str, date | None, date], str]


@dataclass(frozen=True, slots=True)
class Report:
    """One report as the trial reads it.

    Attributes:
        printed: The saved report, with the order of its lines and their
            labels.
        view: What its statements show: periods, days, currency, sums.
        facts: Its amounts for the company as a whole, in the report's
            currency, for the periods and days its statements show and for
            the days beside its balance sheet (``days_beside``), by what a
            tag is matched by (``mapping.tag_key``) and the period.
        path: The zip the report was read from, where the pages a person
            reads are kept beside the tagged data (ADR 0069). They are not
            read with the report: a page is opened when the agent first asks
            for it (ADR 0070). None for a report that was made in memory.
        parts: Its amounts for a part of the company, in the report's
            currency, for the periods and days its statements show, by what
            a tag and a breakdown are matched by (``mapping.tag_key``,
            ``mapping.breakdown_key``) and the period. A row of the agent
            may read a line from them that the report gives only by a
            breakdown (ADR 0070); the plain mapping never does.
        only_by_part: The lines it gives an amount for a part of the company
            and none for the company as a whole, by what a tag is matched by
            (``mapping.tag_key``) and the period, each with the tag as this
            report writes it. The plain load cannot read such a line, and
            the check says where a figure leaves one out (ADR 0072).
        days_beside: The days beside its balance sheet: those that open or
            close a period its income or cash-flow statement shows, and that
            its balance sheet has no column for. A yearly report shows three
            years of income and cash flows and two balance sheets, so the
            last day of the oldest year, and the day before it began, are
            such days. The report states balances for them all the same: its
            statement of equity opens with the equity of that day, its
            cash-flow statement with the cash. For a company's first yearly
            report no other report has them (ADR 0097).
        joined: The years the report prints as two periods, an old
            company's and a new one's after a fresh start, each as one
            period from the first day of the first to the last of the
            second. ``facts`` holds the sums of the two for it (ADR 0127).
        unit: What its amounts are counted in where that is not the report's
            currency: `shares`, for a report read for a share count (ADR
            0168). ``facts`` and ``parts`` then hold its numbers of shares
            and no amount of money. None for a report read in its currency.
    """

    printed: PrintedReport
    view: ReportView
    facts: Facts
    path: Path | None = None
    parts: Parts = field(default_factory=dict)
    only_by_part: OnlyByPart = field(default_factory=dict)
    days_beside: frozenset[date] = frozenset()
    joined: frozenset[tuple[date, date]] = frozenset()
    unit: str | None = None

    @property
    def flow_periods(self) -> frozenset[tuple[date, date]]:
        """The periods its statements show, and each year it prints as two periods (ADR 0127)."""
        return self.view.flow_periods | self.joined

    @property
    def own_year(self) -> tuple[date, date] | None:
        """For a yearly report, the period its statements cover.

        Where the report prints its year as two periods, an old company's
        and a new one's, the two together (ADR 0127).
        """
        own = self.view.own_year
        if own is None:
            return None
        return next((each for each in self.joined if each[1] == own[1]), own)

    @property
    def pages_only(self) -> bool:
        """Whether the report carries no tagged statements: its pages are all there is.

        A company's first yearly report after it went public is often such
        a one. It states no amount to the load, shows no period and no line;
        the agent may quote a year-end balance from its pages (ADR 0120).
        """
        saved = self.printed.report
        return not saved.statements and not saved.instance.facts


@dataclass(frozen=True, slots=True)
class CompanyFilings:
    """One company and its reports, read.

    Attributes:
        company: The company.
        reports: Its yearly and quarterly reports with tagged statements,
            the oldest first. Of two filed the same day, the one with the
            smaller filing number comes first.
        left_out: How many saved filings were not read: without tagged
            statements, or of another form.
    """

    company: Company
    reports: tuple[Report, ...]
    left_out: int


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


def statement_labels(report: Report, kind: StatementKind) -> dict[str, str]:
    """Return the words one statement of a report prints for each of its lines, by tag.

    A line is printed with the label the statement asks for at its place,
    which may differ from the tag's ordinary one: a company keeps the
    vocabulary's own words for a tag and prints its own on the statement.
    The check reads a label where only the company's words say what a line
    is: whether it calls a line its cost of sales (ADR 0105). A tag the
    statement shows twice is given by the place it stands first.
    """
    printed = report.printed
    found: dict[str, str] = {}
    for each in printed.report.statements:
        if each.kind is not kind:
            continue
        for line in printed.outlines.get(each.section.role, ()):
            found.setdefault(line.tag, label_of(report, line.tag, line.label))
    return found


def as_read(
    printed: PrintedReport, company: str, path: Path | None = None, unit: str | None = None
) -> Report:
    """Make the trial's view of one report.

    A report is read in one unit. Every figure but a share count is an
    amount of money, and is read from the facts in the report's currency. A
    share count is read from the facts counted in shares (ADR 0168): the
    same report, read again, holds those and nothing else, so that no
    conversation on money is shown a number of shares and none on shares an
    amount of money.

    Args:
        printed: The report as saved, with its lines and labels.
        company: The company's name, which the view writes into what it
            reports.
        path: The zip the report was read from; None where there is none.
        unit: What the facts read are counted in: `shares`. None for the
            report's currency.
    """
    view = ReportView(printed.report, company)
    wanted = view.currency if unit is None else unit
    # The days that open or close a period of the other statements, without
    # a column of the balance sheet (ADR 0097).
    days_beside = frozenset(
        day
        for first, last in view.flow_periods
        for day in (first - timedelta(days=1), last)
        if day not in view.balance_days
    )

    def read(fact: Fact) -> bool:
        """Say whether an amount is of a period or day the load reads from this report."""
        if fact.unit != wanted:
            return False
        return view.shows(fact) or (fact.start is None and fact.end in days_beside)

    facts: dict[tuple[str, date | None, date], Fact] = {}
    for fact in view.whole:
        if read(fact):
            # A company that changed its prefix between two tags of one name
            # states the line once; the first in the file is kept.
            facts.setdefault((tag_key(fact.tag), fact.start, fact.end), fact)
    parts: dict[tuple[str, str, date | None, date], Fact] = {}
    for fact in printed.report.instance.facts:
        if fact.breakdown is not None and read(fact):
            parts.setdefault(
                (tag_key(fact.tag), breakdown_key(fact.breakdown), fact.start, fact.end), fact
            )
    # A line of which the report states parts and no amount for the company:
    # to the plain load it looks like a line the report does not have.
    only_by_part: dict[tuple[str, date | None, date], str] = {}
    for (tag, _, first_day, last_day), fact in parts.items():
        if (tag, first_day, last_day) not in facts:
            only_by_part.setdefault((tag, first_day, last_day), fact.tag)
    # A year printed as two periods is their sum where it is money. An
    # average number of shares of two periods is not (ADR 0052): such a year
    # has no count.
    joins = printed.report.yearly and unit is None
    joined = _join_the_years(view, facts) if joins else frozenset()
    return Report(printed, view, facts, path, parts, only_by_part, days_beside, joined, unit)


# How many days a fiscal year has, counting both ends: 52 or 53 weeks, or a
# calendar year.
_A_YEAR: range = range(350, 381)


def _join_the_years(
    view: ReportView, facts: dict[tuple[str, date | None, date], Fact]
) -> frozenset[tuple[date, date]]:
    """Add up the two periods a yearly report prints one year as (ADR 0127).

    A company that came out of bankruptcy with new books prints the year as
    its predecessor's period and its successor's. Expand Energy's 2021 runs
    to 9 February and from 10 February, and the year's flows are the two
    together: the author's choice. Two periods are one year where the
    second begins the day after the first ends, the two together are a
    year long, and the report shows no period over both.

    The sums are written into ``facts`` under the joined period, a line
    printed for one of the two only with that amount.

    Returns:
        The joined periods.
    """
    periods = view.flow_periods
    pairs = [
        (first, second)
        for second in periods
        for first in periods
        if first[1] + timedelta(days=1) == second[0]
        and (second[1] - first[0]).days + 1 in _A_YEAR
        and (first[0], second[1]) not in periods
    ]
    for first, second in pairs:
        whole = (first[0], second[1])
        for (tag, start, end), fact in list(facts.items()):
            if start is None or (start, end) not in (first, second):
                continue
            so_far = facts.get((tag, *whole))
            facts[(tag, *whole)] = Fact(
                fact.tag,
                *whole,
                fact.unit,
                fact.value + (0 if so_far is None else so_far.value),
                max(fact.rounded_to or 1, 1 if so_far is None else so_far.rounded_to or 1),
                None,
            )
    return frozenset((first[0], second[1]) for first, second in pairs)


# The forms of a yearly report that is read from its pages alone where it
# carries no tagged statements (ADR 0120). An amended report is left out: it
# is most often the third part of the form, without statements.
PAGES_ONLY_FORMS: frozenset[str] = frozenset({"10-K", "10-KT"})


def pages_only_report(path: Path, company: str) -> Report | None:
    """Make the trial's view of a saved yearly report without tagged statements (ADR 0120).

    Args:
        path: The zip of one filing, which ``read_printed_report`` gave
            nothing for.
        company: The company's name.

    Returns:
        A report with no amount, no period and no line, and the zip its
        pages are read from; None for a quarterly or an amended report,
        which the trial does not read from pages.

    Raises:
        SourceError: If the zip or its description cannot be read.
    """
    manifest = read_manifest(path)
    if manifest.form not in PAGES_ONLY_FORMS:
        return None
    saved = SavedReport(
        filer=manifest.filer,
        filing=manifest.filing,
        form=manifest.form,
        filed_on=manifest.filed_on,
        fetched_on=manifest.fetched_on,
        address=manifest.folder,
        checksum="",
        instance=Instance((), {}, manifest.filer, {}, 0, 0, ()),
        statements=(),
    )
    return as_read(PrintedReport(saved, outlines={}, labels={}), company, path)


def saved_reports(sources_dir: Path, company: Company) -> tuple[Path, ...]:
    """Return the zips saved for a company, under every number it files under (ADR 0090).

    Nothing is opened: the folders are listed. A filing that two of the
    company's numbers file together is saved under each, the same files in
    both; it is returned once, from the folder of the number that names the
    company where that has it.

    Args:
        sources_dir: The folder of everything downloaded.
        company: The company.

    Returns:
        The zips in the order of their names, which are the filings' numbers.
    """
    by_name: dict[str, Path] = {}
    for number in company.numbers:
        for path in saved_packages(sources_dir, number):
            by_name.setdefault(path.name, path)
    return tuple(by_name[name] for name in sorted(by_name))


def read_filings(
    sources_dir: Path, company: Company, progress: Progress | None = None
) -> CompanyFilings:
    """Read every saved yearly and quarterly report of one company.

    A company that changed its SEC number is read under its former numbers
    too, so its years are whole (ADR 0090). A yearly report without tagged
    statements is among the reports all the same, with no amount: the agent
    may quote a year-end balance from its pages (ADR 0120).

    Args:
        sources_dir: The folder of everything downloaded.
        company: The company.
        progress: Told after each saved filing how far the reading is.

    Raises:
        SavedFileChangedError: If a saved file is not the file the download
            saved.
        SourceError: If a saved filing cannot be read.
    """
    paths = saved_reports(sources_dir, company)
    reports: list[Report] = []
    left_out = 0
    for done, path in enumerate(paths, start=1):
        printed = read_printed_report(path)
        untagged = pages_only_report(path, company.name) if printed is None else None
        if untagged is not None:
            reports.append(untagged)
        elif printed is None or printed.report.form not in FORMS:
            left_out += 1
        else:
            reports.append(as_read(printed, company.name, path))
        if progress is not None:
            progress(done, len(paths))
    reports.sort(key=lambda each: (each.printed.report.filed_on, each.printed.report.filing))
    return CompanyFilings(company, tuple(reports), left_out)
