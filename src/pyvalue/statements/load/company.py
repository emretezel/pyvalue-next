"""One company: its reports put together into facts, years, figures and counts (ADR 0055).

Each report's first pass is ``reports``. Here the reports of one company
meet: they are put in order of newness and numbered; a sign a report types
reversed is turned (ADR 0059, ADR 0061, ``signs``); the figures are turned
into rows, the newer report winning (ADR 0050, ``periods``), and a period
that would be negative where the figure cannot be is reported (ADR 0064);
then the second pass works out what no tag states (``rules``), and the checks
of ADR 0053 are applied to what is stored.

Everything is worked out in memory and returned as the records of the
tables, so the load writes a company in a few calls.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.db import (
    Consolidation,
    Document,
    DocumentKind,
    FigureSource,
    FiscalYear,
    ReportedFact,
    ShareCount,
    StatementFigure,
)
from pyvalue.sources.sec import READER, SOURCE_CODE, FoundBy, SavedReport
from pyvalue.statements.checks import (
    gross_profit_mismatch,
    is_absurd,
    is_impossible,
    is_restated,
    is_scale_outlier,
    is_sign_reversal,
)
from pyvalue.statements.decisions.mapping import CompanyMapping
from pyvalue.statements.figures import BALANCE_SHEET_FIGURES, NEVER_NEGATIVE, Figure
from pyvalue.statements.load.reports import ReadReport, read_report
from pyvalue.statements.load.result import Finding, FindingKind
from pyvalue.statements.load.signs import settle_signs
from pyvalue.statements.load.tags import Counted
from pyvalue.statements.load.years import Year, YearlyPeriods, fiscal_years
from pyvalue.statements.periods import Restated, Row, Stated, balance_rows, flow_rows
from pyvalue.statements.rules import work_out

# How many fiscal years every metric reads (ADR 0040, ADR 0048).
TEN_YEARS: int = 10


@dataclass(frozen=True, slots=True)
class CompanyReports:
    """One company and its saved reports with tagged statements.

    Attributes:
        company_id: The database's id of the company.
        name: Its name, for the findings.
        numbers: Its numbers at the SEC, each with how it was found.
        reports: Its reports, each once.
    """

    company_id: int
    name: str
    numbers: tuple[tuple[str, FoundBy], ...]
    reports: tuple[SavedReport, ...]


@dataclass(frozen=True, slots=True)
class CompanyRows:
    """The rows of one company, as the tables take them, and its findings.

    Attributes:
        documents: One per report.
        facts: The facts kept of every report.
        years: Its fiscal years.
        figures: Its rows of figures, worked-out ones included.
        sources: The facts each figure rests on.
        counts: Its share counts.
        findings: What it gives a person or an agent to look at.
        rounded: How many amounts with a fraction its reports had rounded.
        worked_out: How many of its figures the second pass worked out.
    """

    documents: tuple[Document, ...]
    facts: tuple[ReportedFact, ...]
    years: tuple[FiscalYear, ...]
    figures: tuple[StatementFigure, ...]
    sources: tuple[FigureSource, ...]
    counts: tuple[ShareCount, ...]
    findings: tuple[Finding, ...]
    rounded: int
    worked_out: int


def _filer(report: SavedReport, numbers: dict[str, FoundBy]) -> str:
    """The company's number a report is stored under: the one it names, if it is the company's."""
    named = report.named_filer
    return named if named is not None and named in numbers else report.filer


def _newness(report: SavedReport, numbers: dict[str, FoundBy]) -> tuple[date, bool, str]:
    """How new a report is (ADR 0055, rule 12).

    Filed later is newer; of two reports filed the same day, the one under
    the company's current number, found by its ticker, is newer than one
    under a former number. An amended report is filed later than its
    original, so it is newer.
    """
    current = numbers.get(_filer(report, numbers)) is FoundBy.TICKER
    return report.filed_on, current, report.filing


def _finding(
    company: str,
    kind: FindingKind,
    figure: str,
    first_day: date | None,
    last_day: date | None,
    amount: int | None,
    other: int | None = None,
    detail: str = "",
) -> Finding:
    """A finding about the company as a whole, not one report."""
    return Finding(kind, company, "", "", figure, first_day, last_day, amount, other, detail)


# The findings about a line of the mapping, which every report of a company
# repeats: one is kept per company, the newest report's (ADR 0053).
_ONCE_PER_COMPANY: frozenset[FindingKind] = frozenset(
    {FindingKind.UNPLACED_LINE, FindingKind.OWN_TAG_ONLY}
)


def _once_per_company(findings: Sequence[Finding]) -> list[Finding]:
    """Keep one finding about a line per company: the newest report's.

    The findings come in the order of the reports, oldest first.
    """
    newest: dict[tuple[FindingKind, str, str], Finding] = {}
    others: list[Finding] = []
    for finding in findings:
        if finding.kind in _ONCE_PER_COMPANY:
            newest[(finding.kind, finding.figure, finding.detail)] = finding
        else:
            others.append(finding)
    return others + list(newest.values())


def _year_amount(rows: Sequence[Row], year: Year) -> tuple[int, str] | None:
    """A figure of a closed year, as the view `fiscal_year_figure` gives it (ADR 0052)."""
    if year.last_day is None:
        return None
    inside = [
        row
        for row in rows
        if (row.first_day is None and row.last_day == year.last_day)
        or (
            row.first_day is not None
            and row.first_day >= year.first_day
            and row.last_day <= year.last_day
        )
    ]
    if not inside or len({row.currency for row in inside}) != 1:
        return None
    if inside[0].first_day is None:
        return inside[0].value, inside[0].currency
    covered = sum((row.last_day - row.first_day).days + 1 for row in inside if row.first_day)
    if covered != (year.last_day - year.first_day).days + 1:
        return None
    return sum(row.value for row in inside), inside[0].currency


def _scale_outliers(
    company: str, figure: str, years: Sequence[Year], amounts: Sequence[tuple[int, str] | None]
) -> list[Finding]:
    """Report each year off in scale from both its neighbours, in one currency (ADR 0053)."""
    found: list[Finding] = []
    for index in range(1, len(amounts) - 1):
        before, value, after = amounts[index - 1], amounts[index], amounts[index + 1]
        if before is None or value is None or after is None:
            continue
        if len({before[1], value[1], after[1]}) != 1:
            continue
        if is_scale_outlier(before[0], value[0], after[0]):
            year = years[index]
            found.append(
                _finding(
                    company,
                    FindingKind.SCALE_OUTLIER,
                    figure,
                    year.first_day,
                    year.last_day,
                    value[0],
                    before[0],
                    f"the year after: {after[0]}",
                )
            )
    return found


def load_company(
    company: CompanyReports, mapping: CompanyMapping, first_document: int, first_fact: int
) -> CompanyRows:
    """Put one company's reports together.

    Args:
        company: The company and its reports.
        mapping: The rows of the mapping file that apply to it.
        first_document: The number its first document gets.
        first_fact: The number its first fact gets.
    """
    numbers = dict(company.numbers)
    findings: list[Finding] = []
    ordered: list[SavedReport] = []
    read: list[ReadReport] = []
    for report in sorted(company.reports, key=lambda each: _newness(each, numbers)):
        got = read_report(report, mapping, company.name)
        if got.period_end >= report.filed_on:
            # A report is published after its period; one whose figures say
            # otherwise is not one the tables can hold (ADR 0041).
            findings.append(
                Finding(
                    FindingKind.REPORT_NOT_READ,
                    company.name,
                    report.filer,
                    report.filing,
                    "",
                    None,
                    got.period_end,
                    None,
                    None,
                    "its figures end on or after the day it was filed",
                )
            )
            continue
        ordered.append(report)
        read.append(got)
        findings.extend(got.findings)
    findings = _once_per_company(findings)

    # Number the documents and their facts.
    documents: list[Document] = []
    facts: list[ReportedFact] = []
    offsets: list[int] = []
    next_fact = first_fact
    for rank, (report, got) in enumerate(zip(ordered, read, strict=True)):
        document_id = first_document + rank
        documents.append(
            Document(
                document_id=document_id,
                source_code=SOURCE_CODE,
                source_identifier=_filer(report, numbers),
                source_document_id=report.filing,
                tagged=True,
                kind=DocumentKind.YEARLY if report.yearly else DocumentKind.INTERIM,
                period_end=got.period_end,
                published_on=report.filed_on,
                address=report.address,
                fetched_on=report.fetched_on,
                checksum=report.checksum,
                read_by=READER,
            )
        )
        offsets.append(next_fact)
        for fact in got.kept:
            facts.append(
                ReportedFact(
                    fact_id=next_fact,
                    document_id=document_id,
                    tag=fact.tag,
                    label=None,
                    period_start=fact.start,
                    period_end=fact.end,
                    unit=fact.unit,
                    value=fact.value,
                    rounded_to=fact.rounded_to,
                    consolidation=Consolidation.GROUP,
                    breakdown=fact.breakdown,
                    page=None,
                )
            )
            next_fact += 1

    # The fiscal years.
    years, differ = fiscal_years(
        [
            YearlyPeriods(rank, got.own_year, got.flow_periods)
            for rank, (report, got) in enumerate(zip(ordered, read, strict=True))
            if report.yearly
        ],
        [
            end
            for report, got in zip(ordered, read, strict=True)
            if not report.yearly
            for _, end in got.flow_periods
        ],
    )
    for first, last in differ:
        findings.append(
            _finding(company.name, FindingKind.YEAR_DIFFERS, "", first, last, None, None, "")
        )
    closed = [year for year in years if year.last_day is not None]
    if len(closed) < TEN_YEARS:
        findings.append(
            _finding(company.name, FindingKind.SHORT_HISTORY, "", None, None, len(closed))
        )

    # What every report states of each figure, numbered as stored. A sign a
    # report types reversed is turned first, so that the newer report does
    # not win with it (ADR 0059, ADR 0061).
    stated: dict[Figure, list[Stated]] = {}
    settled = settle_signs([got.figures for got in read], [got.interest for got in read])
    for rank, figured in enumerate(settled):
        for each in figured:
            stated.setdefault(each.figure, []).append(
                Stated(
                    rank,
                    each.first_day,
                    each.last_day,
                    each.value,
                    each.currency,
                    each.rounding,
                    each.found_as,
                    tuple(offsets[rank] + fact for fact in each.facts),
                )
            )

    # The newer report wins: the rows of each figure.
    rows: dict[Figure, list[Row]] = {}
    for figure, statements in sorted(stated.items()):
        restated: tuple[Restated, ...] = ()
        if figure in BALANCE_SHEET_FIGURES:
            made, restated = balance_rows(statements)
            rows[figure] = list(made)
        else:
            rows[figure] = []
            for year in years:
                year_rows, year_restated, joined = flow_rows(
                    statements,
                    year.first_day,
                    year.last_day,
                    never_negative=figure in NEVER_NEGATIVE,
                )
                rows[figure].extend(year_rows)
                restated = (*restated, *year_restated)
                for negative in joined:
                    # The period has no row of its own, so that no impossible
                    # amount is stored: it is inside a longer row. What plain
                    # subtraction gives is still told, for a person to find
                    # why the reports disagree (ADR 0064).
                    findings.append(
                        _finding(
                            company.name,
                            FindingKind.SUBTRACTED_NEGATIVE,
                            figure.value,
                            negative.first_day,
                            negative.last_day,
                            negative.value,
                        )
                    )
        for change in restated:
            # The same amount with the reverse sign is no restatement: one of
            # the two reports typed it wrong, and nothing settled which
            # (ADR 0059). The newer one is stored, as for any change.
            reversed_sign = is_sign_reversal(change.first, change.newest)
            if reversed_sign or is_restated(change.first, change.newest):
                findings.append(
                    _finding(
                        company.name,
                        FindingKind.SIGN_DIFFERS if reversed_sign else FindingKind.RESTATED,
                        figure.value,
                        change.first_day,
                        change.last_day,
                        change.newest,
                        change.first,
                        change.currency,
                    )
                )

    # The second pass, and the checks of what it worked out.
    worked = work_out(rows)
    worked_out = 0
    for figure, made in worked.items():
        for row in made:
            if is_impossible(figure, row.value) or is_absurd(row.value):
                kind = (
                    FindingKind.ABSURD_VALUE
                    if is_absurd(row.value)
                    else FindingKind.IMPOSSIBLE_NEGATIVE
                )
                findings.append(
                    _finding(
                        company.name,
                        kind,
                        figure.value,
                        row.first_day,
                        row.last_day,
                        row.value,
                        None,
                        "worked out",
                    )
                )
                continue
            rows.setdefault(figure, []).append(row)
            worked_out += 1

    # The checks of what is stored.
    by_period: dict[tuple[date | None, date], dict[Figure, Row]] = {}
    for figure, figure_rows in rows.items():
        for row in figure_rows:
            by_period.setdefault((row.first_day, row.last_day), {})[figure] = row
    for (period_first, period_last), period in sorted(
        by_period.items(), key=lambda item: item[0][1]
    ):
        revenue = period.get(Figure.REVENUE)
        cost = period.get(Figure.COST_OF_REVENUE)
        gross = period.get(Figure.GROSS_PROFIT)
        if (
            revenue is not None
            and cost is not None
            and gross is not None
            and len({revenue.currency, cost.currency, gross.currency}) == 1
            and gross_profit_mismatch(revenue.value, cost.value, gross.value)
        ):
            findings.append(
                _finding(
                    company.name,
                    FindingKind.GROSS_PROFIT_MISMATCH,
                    Figure.GROSS_PROFIT.value,
                    period_first,
                    period_last,
                    gross.value,
                    revenue.value - cost.value,
                )
            )
    for figure, figure_rows in sorted(rows.items()):
        amounts = [_year_amount(figure_rows, year) for year in closed]
        findings.extend(_scale_outliers(company.name, figure.value, closed, amounts))

    # The share counts: the newest report's statement of each.
    newest: dict[tuple[Figure, date | None, date, str | None], tuple[int, Counted]] = {}
    for rank, got in enumerate(read):
        for count in got.counts:
            key = (count.figure, count.first_day, count.last_day, count.share_class)
            if key not in newest or newest[key][0] < rank:
                newest[key] = (rank, count)
    counts = [
        ShareCount(
            company.company_id,
            count.figure.value,
            count.first_day,
            count.last_day,
            count.share_class,
            count.shares,
            offsets[rank] + count.fact,
        )
        for rank, count in sorted(
            newest.values(),
            key=lambda item: (
                item[1].figure,
                item[1].last_day,
                item[1].first_day or date.min,
                item[1].share_class or "",
            ),
        )
    ]
    for figure in (Figure.SHARES_OUTSTANDING, Figure.DILUTED_SHARES_AVERAGE):
        series = [
            next(
                (
                    (count.shares, "shares")
                    for count in counts
                    if count.figure == figure.value
                    and count.share_class is None
                    and count.last_day == year.last_day
                    and (count.first_day is None or count.first_day == year.first_day)
                ),
                None,
            )
            for year in closed
        ]
        findings.extend(_scale_outliers(company.name, figure.value, closed, series))

    figure_rows_out = [
        StatementFigure(
            company.company_id,
            figure.value,
            row.first_day,
            row.last_day,
            row.value,
            row.currency,
            row.found_as,
        )
        for figure, figure_rows in sorted(rows.items())
        for row in sorted(figure_rows, key=lambda row: row.last_day)
    ]
    sources = [
        FigureSource(company.company_id, figure.value, row.last_day, fact)
        for figure, figure_rows in sorted(rows.items())
        for row in sorted(figure_rows, key=lambda row: row.last_day)
        for fact in dict.fromkeys(row.facts)
    ]
    return CompanyRows(
        documents=tuple(documents),
        facts=tuple(facts),
        years=tuple(
            FiscalYear(company.company_id, year.first_day, year.last_day) for year in years
        ),
        figures=tuple(figure_rows_out),
        sources=tuple(sources),
        counts=tuple(counts),
        findings=tuple(findings),
        rounded=sum(report.instance.rounded for report in ordered),
        worked_out=worked_out,
    )
