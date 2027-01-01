"""A share count, read in shares and only for the periods a report states it for (ADR 0168).

Every other figure of a period is a flow of money: a quarter no report
states is one year to date less another, and a fiscal year is the sum of its
rows (``flows``). An average number of shares is neither (ADR 0052): the
average of a year is not the sum of its quarters' averages, and a fourth
quarter cannot be taken out of a year. So a count has an amount where a
report states it for that very period, and nowhere else:

- **A fiscal year** is what a report states for the year.
- **A quarter** is what a report states for the three months. An average of
  six or nine months is passed over.
- **The fourth quarter** has no amount of its own: it is inside its year.

The newest report that states a period has the last word on it, as for every
figure.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta

from pyvalue.poc.filings import CompanyFilings, Report, as_read
from pyvalue.poc.load import Loaded, quarters_tagged_as_years
from pyvalue.sources.xbrl import SHARES
from pyvalue.statements.load.years import Year
from pyvalue.statements.periods import NEAR, Stated

_DAY: timedelta = timedelta(days=1)

# The longest a quarter is, in days: Kroger's first has sixteen weeks
# (``flows``). A period longer than this is no quarter, whatever days are
# wanted inside it: a year whose quarterly reports are not saved has one
# wanted day, its last, and the year's average is not its last quarter's.
_LONGEST_QUARTER: int = 125


def _counted(report: Report, company: str, closed: frozenset[tuple[date, date]]) -> Report:
    """Read one report again in shares.

    A quarterly report may tag a quarter's column as a whole fiscal year
    too (ADR 0096). Such a column is told by the amounts of money in it,
    line for line, and a count has too few lines to tell it by. So it is
    told from the report as read in its currency, and the year it names is
    left out of the counts: a year's average is not its first quarter's.
    """
    repeated = quarters_tagged_as_years(report, closed)
    counted = as_read(report.printed, company, report.path, SHARES)
    if not repeated:
        return counted
    return replace(
        counted,
        facts={
            key: fact for key, fact in counted.facts.items() if (key[1], key[2]) not in repeated
        },
        parts={
            key: fact for key, fact in counted.parts.items() if (key[2], key[3]) not in repeated
        },
        only_by_part={
            key: tag
            for key, tag in counted.only_by_part.items()
            if (key[1], key[2]) not in repeated
        },
    )


def in_shares(filings: CompanyFilings, loaded: Loaded) -> CompanyFilings:
    """Return a company's reports read in shares, for a conversation on a share count.

    The reports are the same, in the same order, and show the same periods
    and statements. Each holds its numbers of shares where it held its
    amounts of money. A report in pages only holds neither, and stays as it
    is.

    Args:
        filings: The company and its reports, read in their currency.
        loaded: The company's fiscal years (``reading.years_of``).
    """
    closed = frozenset(
        (year.first_day, year.last_day) for year in loaded.closed if year.last_day is not None
    )
    return replace(
        filings,
        reports=tuple(
            report
            if report.view.currency is None
            else _counted(report, filings.company.name, closed)
            for report in filings.reports
        ),
    )


@dataclass(frozen=True, slots=True)
class AsStated:
    """What the reports state of a line or a figure, for the wanted periods alone.

    Attributes:
        quarters: The newest statement of each wanted quarter, by the
            quarter's last day.
        years: The newest statement of each closed fiscal year, by the
            year's last day.
        inside: The last days of the quarters that close a fiscal year and
            have no statement of their own: the fourth quarters, each inside
            its year.
        wanted: The period each wanted quarter is, by its last day: from the
            day after the quarter before it, or from the year's first day.
    """

    quarters: Mapping[date, Stated]
    years: Mapping[date, Stated]
    inside: frozenset[date]
    wanted: Mapping[date, tuple[date, date]]


def _near(one: date, other: date) -> bool:
    """Say whether two days are one end of a period, written a few days apart."""
    return abs(one - other) < NEAR


def periods_as_stated(
    statements: Sequence[Stated], years: Sequence[Year], quarters: Sequence[date]
) -> AsStated:
    """Pick, for every wanted period, the newest statement of that very period.

    Args:
        statements: What each report states, for each period it states.
        years: The fiscal years wanted, the running one included.
        quarters: The last day of every wanted quarter.

    Returns:
        The statements by quarter and by fiscal year, and the fourth
        quarters, which have none.
    """
    newest: dict[tuple[date, date], Stated] = {}
    for each in statements:
        if each.first_day is None or each.value is None:
            continue
        period = (each.first_day, each.last_day)
        if period not in newest or each.rank >= newest[period].rank:
            newest[period] = each

    def of(first: date, last: date) -> Stated | None:
        # Two reports may write one period's ends a few days apart.
        found = [
            each
            for period, each in newest.items()
            if _near(period[0], first) and _near(period[1], last)
        ]
        return max(found, key=lambda each: each.rank, default=None)

    by_quarter: dict[date, Stated] = {}
    by_year: dict[date, Stated] = {}
    inside: set[date] = set()
    wanted: dict[date, tuple[date, date]] = {}
    for year in years:
        first = year.first_day
        for last in sorted(quarters):
            if last < year.first_day or (year.last_day is not None and last > year.last_day + NEAR):
                continue
            wanted[last] = (first, last)
            stated = of(first, last) if (last - first).days < _LONGEST_QUARTER else None
            if stated is not None:
                by_quarter[last] = stated
            elif year.last_day is not None and _near(last, year.last_day):
                inside.add(last)
            first = last + _DAY
        if year.last_day is not None:
            whole = of(year.first_day, year.last_day)
            if whole is not None:
                by_year[year.last_day] = whole
    return AsStated(by_quarter, by_year, frozenset(inside), wanted)


def counted_for(filings: CompanyFilings, first: date, last: date) -> bool:
    """Say whether some report states a number of shares for one very period.

    Under whatever tag, for the company or for a part of it. A quarter's end
    is wanted wherever a report states an amount of money for a period that
    ends there, and a company that changed its fiscal calendar has ends no
    three months of shares were ever counted to: such a quarter is no gap of
    an answer.

    Args:
        filings: The company and its reports, read in shares.
        first: The period's first day.
        last: Its last day.
    """
    return any(
        start is not None and _near(start, first) and _near(end, last)
        for report in filings.reports
        for start, end in (
            *((key[1], key[2]) for key in report.facts),
            *((key[2], key[3]) for key in report.parts),
        )
    )
