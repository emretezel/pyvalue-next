"""What one report's lines give a person or an agent to look at (ADR 0053, ADR 0055, ADR 0058).

The first pass reports three things about a report's lines, for a row of the
mapping file or a person to settle:

- **An unplaced line**: a main-statement line with amounts that no row of
  the mapping places and no sum of the report explains.
- **A figure found only under a company's own tag**: the report lacks the
  figure, while a line of the company's own on the figure's statement looks
  like it by its name.
- **A sum of the report's own that does not hold**, where it touches a line
  a row places, for the report's own period. Only a sum whose every part the
  report gives an amount for is judged.

Author: Emre Tezel
"""

import re
from collections.abc import Mapping, Sequence
from datetime import date

from pyvalue.statements.checks import sum_tolerance
from pyvalue.statements.decisions.mapping import CompanyMapping, own_name
from pyvalue.statements.figures import Figure
from pyvalue.statements.load.report_view import STATEMENT_OF, ReportView, rounding
from pyvalue.statements.load.result import Finding, FindingKind
from pyvalue.statements.load.tags import Figured

# Where a figure that no listed tag gives may sit under a company's own tag:
# a pattern tried on the tag's name, on the figure's own statement. Taken
# from the census of `docs/sec-tags.md`. It only points a person or an agent
# at a line; a row of the mapping file decides.
OWN_TAG_PATTERNS: Mapping[Figure, re.Pattern[str]] = {
    Figure.REVENUE: re.compile(r"Revenue|Sales(?!And|Tax|Commission)"),
    Figure.COST_OF_REVENUE: re.compile(r"CostOf(Sales|Revenue|Goods|Products?|Services?)"),
    Figure.OPERATING_INCOME: re.compile(r"^(Total)?Operating(Income|Profit|Earnings|Result)"),
    Figure.INTEREST_EXPENSE: re.compile(r"Interest(Expense|AndDebt|Cost)|Financ\w*(Cost|Expense)"),
    Figure.PRETAX_INCOME: re.compile(r"Before(Income)?Tax"),
    Figure.NET_INCOME: re.compile(r"^(Net)?(Income|Earnings|Profit)(Loss)?$"),
    Figure.DEPRECIATION_AMORTIZATION: re.compile(r"Depreciat"),
    Figure.CAPITAL_EXPENDITURE: re.compile(
        r"Capital(Expenditure|Addition)|(Purchase|Acquisition|PaymentsToAcquire|PaymentsFor)s?(Of|To)?"
        r"(Property|Plant|Equipment|FixedAssets|Tangible)"
    ),
    Figure.DIVIDENDS_PAID: re.compile(r"Dividend"),
    # Chevron's cash and cash equivalents without its time deposits (ADR 0056).
    Figure.CASH: re.compile(r"^Cash(And)?(Cash)?Equivalents|^Cash$"),
    Figure.SHARE_REPURCHASES: re.compile(r"Repurchase|Buyback|BuyBack|TreasuryS(tock|hares)"),
    Figure.SHORT_TERM_DEBT: re.compile(r"(ShortTerm|Current)\w*(Debt|Borrowing)|CommercialPaper"),
    Figure.LONG_TERM_DEBT: re.compile(
        r"(LongTerm|Noncurrent)\w*(Debt|Borrowing|Notes)|SeniorNotes"
    ),
}


def line_findings(
    view: ReportView, mapping: CompanyMapping, figures: Sequence[Figured]
) -> list[Finding]:
    """What the report's lines give to look at: unplaced lines, own tags, sums that do not hold.

    Args:
        view: The report.
        mapping: The rows of the mapping file that apply to its company.
        figures: The figures the first pass found in it.
    """
    placed = {tag for tag in view.all_lines if mapping.places(tag)}
    return [*_unplaced(view, placed), *_own_tag_only(view, figures), *_sums(view, placed)]


def _unplaced(view: ReportView, placed: set[str]) -> list[Finding]:
    """Each main-statement line no row places and no sum of the filing explains.

    A line the filing's own sums put into its statement, as a part or a
    total, is explained: it adds up to the lines around it, as a receivable
    to current assets, whether or not pyvalue keeps it (ADR 0053).
    """
    with_amounts = {
        fact.tag for fact in view.whole if fact.unit == view.currency and fact.tag in view.all_lines
    }
    return [
        view.finding(FindingKind.UNPLACED_LINE, tag, None, view.period_end, None, "")
        for tag in sorted(with_amounts - placed - view.in_sums())
    ]


def _own_tag_only(view: ReportView, figures: Sequence[Figured]) -> list[Finding]:
    """A figure the report lacks while an own tag on its statement looks like it."""
    found: list[Finding] = []
    have = {each.figure for each in figures if each.last_day == view.period_end}
    for figure, pattern in OWN_TAG_PATTERNS.items():
        if figure in have:
            continue
        for tag in sorted(view.lines.get(STATEMENT_OF[figure], frozenset())):
            own = own_name(tag)
            if own is None or not pattern.search(own):
                continue
            if any(fact.tag == tag and fact.end == view.period_end for fact in view.whole):
                found.append(
                    view.finding(
                        FindingKind.OWN_TAG_ONLY, figure.value, None, view.period_end, None, tag
                    )
                )
    return found


def _sums(view: ReportView, placed: set[str]) -> list[Finding]:
    """A sum of the report's own that does not hold, where it touches a placed line.

    A sum is judged only where the report states every part of it, for the
    company as a whole and the total's period (ADR 0058).
    """
    found: list[Finding] = []
    reported: set[tuple[str, date | None, date]] = set()
    for sections in view.sections.values():
        for section in sections:
            totals: dict[str, list[tuple[str, int]]] = {}
            for each in section.sums:
                totals.setdefault(each.total, []).append((each.part, each.weight))
            for total, parts in totals.items():
                if total not in placed and not any(part in placed for part, _ in parts):
                    continue
                for fact in view.whole_by_tag.get(total, ()):
                    # The report's own period: its comparative columns were
                    # checked in the reports that were theirs.
                    if (
                        fact.unit != view.currency
                        or not view.shows(fact)
                        or fact.end != view.period_end
                    ):
                        continue
                    key = (total, fact.start, fact.end)
                    if key in reported:
                        continue
                    present = [
                        (weight, part)
                        for part_tag, weight in parts
                        if (part := view.by_tag.get((part_tag, fact.start, fact.end, fact.unit)))
                        is not None
                    ]
                    # A part the report gives no amount for is not zero: most
                    # often it is a line shown only split up, as cost of sales
                    # by product and service. Such a sum cannot be judged, and
                    # counted as nothing its part made nine findings in ten a
                    # false alarm (ADR 0058).
                    if len(present) < len(parts):
                        continue
                    computed = sum(weight * part.value for weight, part in present)
                    coarsest = max([rounding(fact)] + [rounding(part) for _, part in present])
                    if abs(fact.value - computed) > sum_tolerance(coarsest, len(present)):
                        reported.add(key)
                        found.append(
                            view.finding(
                                FindingKind.FILING_SUM_DIFFERS,
                                total,
                                fact.start,
                                fact.end,
                                fact.value,
                                section.definition,
                                computed,
                            )
                        )
    return found
