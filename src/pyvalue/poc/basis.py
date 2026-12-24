"""The reports of a company that are on the basis of its newest yearly report (ADR 0112).

A company that sells or spins off a business states its figures again
without it: the quarterly reports after the event print last year's quarters
for the businesses it keeps. Its newest yearly report still prints the year
for the whole company, and no filed report gives the year on the new basis
before the next yearly report does.

Twelve months made from the two are the old company's year plus the change
of the new one. Honeywell's, after its spin-off of June 2026, were 37.7
billion of revenue where the businesses it kept make about half, beside a
balance sheet that no longer holds the business that left: every return and
every multiple of debt is flattered.

So a company is read as of the newest report that is on the basis of its
newest yearly report. The quarterly reports from the first one on another
basis onwards are left out, and every figure of the company is then one a
report prints.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date, timedelta
from fractions import Fraction

from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.load import load, tagged_amount
from pyvalue.poc.mapping import PlainMapping
from pyvalue.poc.overrides import AgentRow
from pyvalue.statements.figures import Figure

# Two amounts of revenue are on one basis where they differ by no more than
# this many hundredths: the tolerance of the trial. A restatement for an
# error or a new accounting rule moves revenue by less; a business that
# leaves the statements by more.
BASIS_TOLERANCE_HUNDREDTHS: int = 5

# How many days lie between the end of a period and the end of the same
# period a year before: a year, give or take the week of a 53-week year.
_A_YEAR_BEFORE: range = range(350, 381)

_DAY: timedelta = timedelta(days=1)


def _near(one: Fraction, other: Fraction) -> bool:
    """Say whether two amounts, or two shares, are the same within the tolerance."""
    return abs(one - other) * 100 <= BASIS_TOLERANCE_HUNDREDTHS * abs(other)


def _comparative(report: Report) -> tuple[date, date] | None:
    """Return the stretch of the year before that a report prints beside its own.

    A yearly report's is the fiscal year before, a quarterly report's the
    same year to date: the longest period that ends a year before the
    report's own.
    """
    end = report.view.period_end
    before = [
        period for period in report.view.flow_periods if (end - period[1]).days in _A_YEAR_BEFORE
    ]
    return max(before, key=lambda period: (period[1] - period[0]).days, default=None)


def _restated_to(
    report: Report, older: Sequence[Report], mapping: PlainMapping, rows: Sequence[AgentRow]
) -> Fraction | None:
    """Return a report's revenue of the year before as a share of what was first stated for it.

    Held against the newest of ``older`` that states the same stretch. None
    where the report prints no such stretch, or no older report states it.
    """
    period = _comparative(report)
    if period is None:
        return None
    new = tagged_amount(report, Figure.REVENUE, *period, mapping, rows)
    if not new:
        return None
    for each in reversed(older):
        if period not in each.view.flow_periods:
            continue
        old = tagged_amount(each, Figure.REVENUE, *period, mapping, rows)
        if old:
            return Fraction(new, old)
    return None


def _as_the_report_before(
    before: Report, report: Report, mapping: PlainMapping, rows: Sequence[AgentRow]
) -> bool | None:
    """Say whether a quarterly report states last year as the quarterly report before it did.

    The two print the same stretch of last year: the later one's year to
    date less its quarter is the earlier one's year to date. Honeywell's
    report of June 2026 gives the first half of 2025 as 18.2 billion; that
    of September gives nine months of 14.7 and a third quarter of 4.9, a
    first half of 9.8. None where the two do not print such a stretch.
    """
    earlier, later = _comparative(before), _comparative(report)
    if earlier is None or later is None or earlier[0] != later[0] or earlier[1] >= later[1]:
        return None
    was = tagged_amount(before, Figure.REVENUE, *earlier, mapping, rows)
    to_date = tagged_amount(report, Figure.REVENUE, *later, mapping, rows)
    quarter = tagged_amount(report, Figure.REVENUE, earlier[1] + _DAY, later[1], mapping, rows)
    if not was or to_date is None or quarter is None:
        return None
    return _near(Fraction(to_date - quarter), Fraction(was))


def _as_the_yearly_report(
    filings: CompanyFilings,
    newest_year: int,
    report: Report,
    mapping: PlainMapping,
    rows: Sequence[AgentRow],
) -> bool | None:
    """Say whether a quarterly report states last year on the basis of the newest yearly report.

    The two print no stretch in common, so the basis is told by what each
    did to the year before it. The yearly report restated the fiscal year
    before to some share of what its own yearly report stated, 1 where it
    restated nothing. A quarterly report on its basis restates last year's
    year to date to the same share of what last year's quarterly report
    stated: Honeywell's yearly report of 2025 left out the business spun off
    that October, 0.90 of 2024, and its report of March 2026 gives 0.91 of
    the first quarter of 2025.

    Or the reports up to the yearly one already give its amount: a company
    that sold a business in the middle of last year restated its first
    quarter in its second, and by another share than the whole year before
    (AppLovin, 0.78 of a quarter and 0.69 of a year).

    None where no older report states the stretch.
    """
    reports = filings.reports
    through_the_year = reports[: newest_year + 1]
    share = _restated_to(report, through_the_year, mapping, rows)
    period = _comparative(report)
    if share is None or period is None:
        return None
    yearly = _restated_to(reports[newest_year], reports[:newest_year], mapping, rows)
    if _near(share, yearly or Fraction(1)):
        return True
    new = tagged_amount(report, Figure.REVENUE, *period, mapping, rows)
    known = load(
        replace(filings, reports=through_the_year),
        {Figure.REVENUE: mapping.get(Figure.REVENUE, ())},
        [row for row in rows if row.figure is Figure.REVENUE],
    ).between(Figure.REVENUE, *period)
    return new is not None and known is not None and _near(Fraction(new), Fraction(known.value))


def on_one_basis(
    filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow] = ()
) -> tuple[CompanyFilings, tuple[Report, ...]]:
    """Leave out the quarterly reports that are on another basis than the newest yearly report.

    The basis is told by revenue, the one line every business that leaves
    takes a part of. The first quarterly report after the yearly one is held
    against it, each later one against the report before it. The first that
    states last year otherwise, by more than the tolerance, prints the
    company without a business the yearly report still holds, or with one
    it does not. That report and those after it are left out: they follow
    each other, so what is kept is the reports up to a day.

    Args:
        filings: The company and its reports, the oldest first.
        mapping: The plain mapping.
        rows: The agent's rows for the company: they may say how revenue is
            read.

    Returns:
        The company with the reports that are kept, and those left out. A
        company whose newest report is its yearly one, or whose quarterly
        reports are all on its basis, is returned as it is. A report that
        cannot be held against the others is taken to be on their basis.
    """
    reports = filings.reports
    # A yearly report without tagged statements states no revenue (ADR 0120).
    yearly = [
        place
        for place, report in enumerate(reports)
        if report.printed.report.yearly and not report.pages_only
    ]
    if not yearly:
        return filings, ()
    newest_year = yearly[-1]
    for place in range(newest_year + 1, len(reports)):
        same: bool | None = None
        if place > newest_year + 1:
            same = _as_the_report_before(reports[place - 1], reports[place], mapping, rows)
        if same is None:
            same = _as_the_yearly_report(filings, newest_year, reports[place], mapping, rows)
        if same is False:
            return replace(filings, reports=reports[:place]), reports[place:]
    return filings, ()
