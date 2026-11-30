"""One company's statements: from what a provider reports to what is stored.

The load hands this module the payloads of one company, already read into
the common shape of ``pyvalue.providers.statements``. It returns the rows to
store and everything it found on the way. It touches no file and no
database, reads no clock, and gives the same answer for the same payloads.

What it does, in order (ADR 0029, ADR 0030, ADR 0034, ADR 0035, ADR 0036):

1. **Which payload.** A company with several listed securities has a payload
   for each. One is read: a common share's before a preferred share's, then
   the one with more fiscal years, then the one of the smaller ISIN. The
   others are only compared with it, on their fiscal years.
2. **The rules on reported figures** of ADR 0035 fix the provider's known
   patterns in that payload (``rules``), before anything reads it.
3. **The corrections file** sets or empties the figures of fiscal years it
   corrects (``corrected``), so that nothing after it reads the provider's.
   Its rows about another security of the company are not applied: the
   company is read from this payload.
4. **The fiscal years** of that payload: ``yearly`` works out the chain,
   settles each year's currency and checks every yearly row.
5. **The interim rows**: ``interim`` reads the quarters, half-years and
   year-to-date rows against those years, and the running year after them.
   Both readers apply the rest of the corrections file, and every row of it
   ends in one finding: a row no reader reached is reported as not applied.

Everything about choosing and comparing payloads reads the yearly rows only:
a payload with more quarters must not win, and two payloads are compared on
a fiscal year, never on a quarter.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from pyvalue.fundamentals.checks import Check, Finding, differ
from pyvalue.fundamentals.corrected import correct_yearly, split_by_payload, unsettled
from pyvalue.fundamentals.corrections import Correction
from pyvalue.fundamentals.fiscal_years import fiscal_years
from pyvalue.fundamentals.interim import read_interim
from pyvalue.fundamentals.rows import Period, StatementRow, row_order, whole
from pyvalue.fundamentals.rules import apply_to_reported
from pyvalue.fundamentals.yearly import read_yearly
from pyvalue.providers.statements import Figure, ReportedStatements, Statement

# The figures two payloads of one company are compared on.
_COMPARED: tuple[tuple[Statement, Figure], ...] = (
    (Statement.INCOME, Figure.REVENUE),
    (Statement.INCOME, Figure.NET_INCOME),
    (Statement.BALANCE_SHEET, Figure.TOTAL_ASSETS),
)


@dataclass(frozen=True, slots=True)
class Payload:
    """One saved payload of a company, read.

    Attributes:
        isin: The security the payload was downloaded for.
        preferred: Whether that security is a preferred share.
        country: The country of the exchange the security's listing trades
            on (ISO 3166). Some rules of ADR 0035 hold in one market only.
        reported: What the payload reports.
    """

    isin: str
    preferred: bool
    country: str
    reported: ReportedStatements


@dataclass(frozen=True, slots=True)
class CompanyStatements:
    """What is stored for one company, and what was found.

    Attributes:
        isin: The security whose payload was read, or ``None`` when none
            could be.
        periods: The periods that have at least one stored row, oldest first:
            fiscal year ends and interim dates.
        rows: The rows to store, by date, then statement, then length.
        findings: Everything the checks found, in the order they found it.
    """

    isin: str | None
    periods: tuple[Period, ...]
    rows: tuple[StatementRow, ...]
    findings: tuple[Finding, ...]

    @property
    def latest_fiscal_year(self) -> date | None:
        """The end of the latest fiscal year stored, or ``None``.

        An interim date after it is the running year's, and never counts: the
        stale check measures fiscal years against fiscal years (ADR 0030).
        """
        ends = [period.period_end for period in self.periods if period.fiscal_year_end]
        return max(ends) if ends else None


def _fiscal_year_count(reported: ReportedStatements) -> int:
    """Return how many fiscal years a payload holds, without the window."""
    dates = {row.period_end for row in reported.yearly}
    return len(fiscal_years(dates, window=len(dates)).years)


def _chosen(payloads: Sequence[Payload]) -> Payload:
    """Return the payload a company's statements are read from (ADR 0029)."""
    return min(
        payloads,
        key=lambda each: (each.preferred, -_fiscal_year_count(each.reported), each.isin),
    )


def _compared(reported: ReportedStatements) -> dict[date, dict[tuple[Statement, Figure], int]]:
    """Return the figures two payloads are compared on, by fiscal-year date."""
    values: dict[date, dict[tuple[Statement, Figure], int]] = {}
    for row in reported.yearly:
        for statement, figure in _COMPARED:
            amount = row.figures.get(figure)
            if row.statement is statement and amount is not None:
                values.setdefault(row.period_end, {})[(statement, figure)] = whole(amount)
    return values


def _disagreements(chosen: Payload, other: Payload) -> list[Finding]:
    """Compare another payload of the company with the one that is read.

    They are compared on the latest date both have a compared figure for.
    """
    mine = _compared(chosen.reported)
    theirs = _compared(other.reported)
    shared = sorted(set(mine) & set(theirs))
    if not shared:
        return [
            Finding(
                isin=other.isin,
                check=Check.PAYLOADS_DISAGREE,
                detail=f"no fiscal year in common with the payload of {chosen.isin}, which is read",
            )
        ]
    day = shared[-1]
    found: list[Finding] = []
    for key in _COMPARED:
        if key in mine[day] and key in theirs[day] and differ(mine[day][key], theirs[day][key]):
            statement, figure = key
            found.append(
                Finding(
                    isin=other.isin,
                    check=Check.PAYLOADS_DISAGREE,
                    statement=statement,
                    period_end=day,
                    figure=figure,
                    detail=f"{theirs[day][key]} here, {mine[day][key]} in the payload of "
                    f"{chosen.isin}, which is read",
                )
            )
    return found


def company_statements(
    payloads: Sequence[Payload], corrections: Sequence[Correction] = ()
) -> CompanyStatements:
    """Work out what is stored for one company, from its payloads.

    Args:
        payloads: Every readable payload of the company, one per listed
            security.
        corrections: The rows of the corrections file about the company's
            securities (ADR 0036).

    Returns:
        The periods and rows to store, and the findings. A company none of
        whose payloads has a yearly row gets no rows, whatever interim rows
        they have: without a fiscal year an interim row's length cannot be
        known. Each row of the corrections file ends in one finding.
    """
    findings: list[Finding] = []
    candidates: list[Payload] = []
    for payload in sorted(payloads, key=lambda each: each.isin):
        named = payload.reported.isin
        if named is not None and named != payload.isin:
            findings.append(
                Finding(
                    isin=payload.isin, check=Check.OTHER_ISIN, detail=f"the payload names {named}"
                )
            )
        if payload.reported.yearly:
            candidates.append(payload)
        else:
            findings.append(
                Finding(
                    isin=payload.isin,
                    check=Check.NO_FISCAL_YEAR,
                    detail="the payload has no yearly row",
                )
            )
    chosen = _chosen(candidates) if candidates else None
    mine, elsewhere = split_by_payload(
        corrections,
        None if chosen is None else chosen.isin,
        (each.isin for each in candidates),
    )
    findings.extend(elsewhere)
    if chosen is None:
        return CompanyStatements(isin=None, periods=(), rows=(), findings=tuple(findings))
    # The rules on reported figures come first, so every reader and every
    # check sees the fixed figure (ADR 0035). The corrections come after
    # them, so that no rule undoes a correction (ADR 0036).
    ruled, changed = apply_to_reported(chosen.isin, chosen.reported, chosen.country)
    corrected, standing, out_of_date = correct_yearly(ruled, mine)
    yearly = read_yearly(chosen.isin, corrected, standing)
    interim = read_interim(chosen.isin, corrected, yearly, chosen.country, standing)
    findings.extend(changed)
    findings.extend(out_of_date)
    findings.extend(yearly.findings)
    findings.extend(interim.findings)
    findings.extend(unsettled(standing, (*yearly.findings, *interim.findings)))
    for other in candidates:
        if other is not chosen:
            findings.extend(_disagreements(chosen, other))
    return CompanyStatements(
        isin=chosen.isin,
        periods=tuple(
            sorted((*yearly.periods, *interim.periods), key=lambda period: period.period_end)
        ),
        rows=tuple(sorted((*yearly.rows, *interim.rows), key=row_order)),
        findings=tuple(findings),
    )
