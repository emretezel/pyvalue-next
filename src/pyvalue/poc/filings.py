"""The trial's companies, and their saved reports as the trial reads them (ADR 0068, ADR 0077).

The companies are named here with the SEC's number each files under: the
seven the trial was built and tuned on, and the 29 of the 30 it was widened
to that are still in the universe (ADR 0082, ADR 0084).
Their reports are found on disk under that number and read once: the load,
the check and every tool of the agent then work on what is in memory, so a
row can be tried in a fraction of a second.

A report is read with ``pyvalue.statements``' own view of it (``ReportView``):
which periods its statements show and in which currency. That is reading, not
judgement, and the load's rules are not applied.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from pyvalue.poc.mapping import breakdown_key, tag_key
from pyvalue.sources.sec import PrintedReport, read_printed_report, saved_packages
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.load.report_view import ReportView


@dataclass(frozen=True, slots=True)
class Company:
    """One company of the trial.

    Attributes:
        name: Its name, as the files of the trial write it.
        number: The SEC's number it files under, ten digits.
    """

    name: str
    number: str


# The seven companies the author chose on 2026-12-17: Nvidia and Adobe by
# name, Microsoft and Apple as companies the author knows, and three hard
# cases (ADR 0068). The plain mapping, the checks and the prompt were tuned
# on them, and the answer key is about them alone.
FIRST_SEVEN: tuple[Company, ...] = (
    Company("Nvidia", "0001045810"),
    Company("Adobe", "0000796343"),
    Company("Microsoft", "0000789019"),
    Company("Apple", "0000320193"),
    Company("AT&T", "0000732717"),
    Company("Caterpillar", "0000018230"),
    Company("Broadridge", "0001383312"),
)

# The companies the trial was widened to on 2026-12-20 (ADR 0077): a fresh
# sample nothing was tuned on. Thirty were drawn, not picked: from the 405 US
# companies of the universe that file a 10-K under one SEC number, the seven
# left out, in the order of the SEC's numbers, the company at each position
# `k * 405 // 30`. So they stand here in the order of their numbers, from
# companies registered long ago to ones registered lately. Four of the thirty
# left the universe on 2026-12-21 with the custody banks and asset managers,
# and left the trial with it (ADR 0082). Ares, Blackstone and Carlyle came
# back the same day with the asset managers (ADR 0084); Northern Trust, a
# custody bank, stays out, and nothing was drawn in its place.
DRAWN: tuple[Company, ...] = (
    Company("Abbott", "0000001800"),
    Company("Boeing", "0000012927"),
    Company("Omnicom", "0000029989"),
    Company("HEICO", "0000046619"),
    Company("Lowe's", "0000060667"),
    Company("Chevron", "0000093410"),
    Company("West Pharmaceutical", "0000105770"),
    Company("Church & Dwight", "0000313927"),
    Company("Williams-Sonoma", "0000719955"),
    Company("Altria", "0000764180"),
    Company("Fastenal", "0000815556"),
    Company("PTC", "0000857005"),
    Company("Incyte", "0000879169"),
    Company("Costco", "0000909832"),
    Company("Darden", "0000940944"),
    Company("Rockwell Automation", "0001024478"),
    Company("F5", "0001048695"),
    Company("Lennox", "0001069202"),
    Company("Edwards Lifesciences", "0001099800"),
    Company("Zimmer Biomet", "0001136869"),
    Company("Ares", "0001176948"),
    Company("Duke Energy", "0001326160"),
    Company("Blackstone", "0001393818"),
    Company("Warner Bros. Discovery", "0001437107"),
    Company("Carlyle", "0001527166"),
    Company("Burlington", "0001579298"),
    Company("Toast", "0001650164"),
    Company("Reddit", "0001713445"),
    Company("Rocket Lab", "0001819994"),
)

# Every company of the trial, the seven first: what a check or a run of the
# agent works where it is not told a company, and whose every report the
# download saves with its pages (ADR 0069, ADR 0077).
COMPANIES: tuple[Company, ...] = FIRST_SEVEN + DRAWN

# The forms read: a US company's yearly and quarterly report, each with its
# amended form. A company that files another yearly form is not in the trial.
FORMS: frozenset[str] = frozenset({"10-K", "10-K/A", "10-KT", "10-KT/A", "10-Q", "10-Q/A"})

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
            currency, for the periods and days its statements show, by what a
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
    """

    printed: PrintedReport
    view: ReportView
    facts: Facts
    path: Path | None = None
    parts: Parts = field(default_factory=dict)
    only_by_part: OnlyByPart = field(default_factory=dict)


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


def as_read(printed: PrintedReport, company: str, path: Path | None = None) -> Report:
    """Make the trial's view of one report.

    Args:
        printed: The report as saved, with its lines and labels.
        company: The company's name, which the view writes into what it
            reports.
        path: The zip the report was read from; None where there is none.
    """
    view = ReportView(printed.report, company)
    facts: dict[tuple[str, date | None, date], Fact] = {}
    for fact in view.whole:
        if fact.unit == view.currency and view.shows(fact):
            # A company that changed its prefix between two tags of one name
            # states the line once; the first in the file is kept.
            facts.setdefault((tag_key(fact.tag), fact.start, fact.end), fact)
    parts: dict[tuple[str, str, date | None, date], Fact] = {}
    for fact in printed.report.instance.facts:
        if fact.breakdown is not None and fact.unit == view.currency and view.shows(fact):
            parts.setdefault(
                (tag_key(fact.tag), breakdown_key(fact.breakdown), fact.start, fact.end), fact
            )
    # A line of which the report states parts and no amount for the company:
    # to the plain load it looks like a line the report does not have.
    only_by_part: dict[tuple[str, date | None, date], str] = {}
    for (tag, _, first_day, last_day), fact in parts.items():
        if (tag, first_day, last_day) not in facts:
            only_by_part.setdefault((tag, first_day, last_day), fact.tag)
    return Report(printed, view, facts, path, parts, only_by_part)


def read_filings(
    sources_dir: Path, company: Company, progress: Progress | None = None
) -> CompanyFilings:
    """Read every saved yearly and quarterly report of one company.

    Args:
        sources_dir: The folder of everything downloaded.
        company: The company.
        progress: Told after each saved filing how far the reading is.

    Raises:
        SavedFileChangedError: If a saved file is not the file the download
            saved.
        SourceError: If a saved filing cannot be read.
    """
    paths = saved_packages(sources_dir, company.number)
    reports: list[Report] = []
    left_out = 0
    for done, path in enumerate(paths, start=1):
        printed = read_printed_report(path)
        if printed is None or printed.report.form not in FORMS:
            left_out += 1
        else:
            reports.append(as_read(printed, company.name, path))
        if progress is not None:
            progress(done, len(paths))
    reports.sort(key=lambda each: (each.printed.report.filed_on, each.printed.report.filing))
    return CompanyFilings(company, tuple(reports), left_out)
