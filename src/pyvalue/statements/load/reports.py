"""One report: the facts it keeps, and the figures it states (ADR 0049, ADR 0055, ADR 0056).

The first pass of the load, report by report. What a report states is read
from its own words only: no other report is looked at here, so a report's
figures are the same whichever reports stand beside it. The newer report
wins later, when a company's reports are put together (``company``).

The pass has four parts, each in a module of its own: what the report's
statements show (``report_view``), which tag gives each figure and share
count (``tags``), what the report's lines give a person to look at
(``lines``), and what its own sums say of the sign of its net-interest line
(``net_interest``, ADR 0061). This module puts them together.

Author: Emre Tezel
"""

from dataclasses import dataclass
from datetime import date

from pyvalue.sources.sec import SavedReport
from pyvalue.sources.xbrl import Fact
from pyvalue.statements.decisions.mapping import CompanyMapping
from pyvalue.statements.load.lines import line_findings
from pyvalue.statements.load.net_interest import InterestColumns, interest_columns
from pyvalue.statements.load.report_view import ReportView
from pyvalue.statements.load.result import Finding, FindingKind
from pyvalue.statements.load.tags import Counted, Figured, counts, figures


@dataclass(frozen=True, slots=True)
class ReadReport:
    """What one report gives the load.

    Attributes:
        kept: The facts kept of it (ADR 0041, ADR 0051).
        currency: The report's currency; None where it states no money.
        flow_periods: The periods its income and cash-flow statements show.
        balance_days: The days its balance sheet shows.
        period_end: The last day of the period it is for.
        own_year: For a yearly report, the period its statements cover: the
            latest, and the longest of those.
        figures: What it states of each figure.
        interest: What its own sums say of its net-interest line, column by
            column: the company's pass turns a line typed reversed on it
            (ADR 0061).
        counts: The share counts it states.
        findings: What it gives a person or an agent to look at.
    """

    kept: tuple[Fact, ...]
    currency: str | None
    flow_periods: frozenset[tuple[date, date]]
    balance_days: frozenset[date]
    period_end: date
    own_year: tuple[date, date] | None
    figures: tuple[Figured, ...]
    interest: InterestColumns
    counts: tuple[Counted, ...]
    findings: tuple[Finding, ...]


def read_report(report: SavedReport, mapping: CompanyMapping, company: str) -> ReadReport:
    """Read one report's facts and figures (the first pass of the load).

    Args:
        report: The saved report.
        mapping: The rows of the mapping file that apply to its company.
        company: The company's name, for the findings.
    """
    view = ReportView(report, company)
    found, figure_findings = figures(view, mapping)
    counted, count_findings = counts(view, mapping)
    stated_twice = [
        view.finding(
            FindingKind.FACT_STATED_TWICE,
            twice.tag,
            twice.start,
            twice.end,
            twice.values[0],
            " ".join(str(value) for value in twice.values[1:]),
        )
        for twice in report.instance.stated_twice
    ]
    return ReadReport(
        kept=view.kept,
        currency=view.currency,
        flow_periods=view.flow_periods,
        balance_days=view.balance_days,
        period_end=view.period_end,
        own_year=view.own_year,
        figures=tuple(found),
        interest=interest_columns(view, mapping, found),
        counts=tuple(counted),
        # In the order the pass finds them: the figures' checks, the counts',
        # the lines', and the facts stated twice.
        findings=(
            *figure_findings,
            *count_findings,
            *line_findings(view, mapping, found),
            *stated_twice,
        ),
    )
