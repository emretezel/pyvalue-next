"""The doubts of operating profit alone (ADR 0145).

Those any figure of a period has are in ``flow_doubts``. Its own:

- the company prints the line, and the answer works the figure out
  (``printed``), which refuses it; or another line of the income statement is
  named like the figure (``unnamed``);
- a named line joins interest with something else (``mixed``);
- an interest line is not taken back out of pretax income (``sign``);
- the pretax income a period is worked out from is not the line the income
  tax is taken from (``taxed``, ADR 0147), or a year's is read from a note
  where the statement prints another (``pretax``);
- the income statement prints interest the answer does not read
  (``interest``);
- a period is read from interest alone (``alone``), or from pretax income
  alone where other periods have interest (``bare``).

Author: Emre Tezel
"""

from collections.abc import Sequence
from datetime import date

from pyvalue.poc.filings import CompanyFilings, Report, label_of, statement_labels
from pyvalue.poc.mapping import tag_key
from pyvalue.poc2.doubts import Doubt, listed, named_whole
from pyvalue.poc2.flow_doubts import answered_none, is_small
from pyvalue.poc2.flows import Calendar, FlowLine, PeriodsRead
from pyvalue.poc2.lines import name_of
from pyvalue.poc2.operating_profit import speaks_of_interest
from pyvalue.poc2.pretax_income import speaks_of_pretax_income
from pyvalue.poc2.pretax_income_doubts import PretaxOf, pretax_of_a_note, taxed_elsewhere
from pyvalue.poc2.reading import Answer, DayRead, DayState, Made, Part
from pyvalue.sources.sec import StatementKind

# The standard tag of the operating line, by its name.
_OPERATING_LINE: str = "OperatingIncomeLoss"

# What tells interest that is revenue, which stays in the profit: that of
# client funds at ADP, that of its lending arm at Deere.
_REVENUE: tuple[str, ...] = ("revenue", "held for clients")

# What the standard tags of an interest expense and of an interest income
# begin with. Their amounts are above zero for an expense and for an income.
_EXPENSE_TAGS: tuple[str, ...] = ("InterestExpense",)
_INCOME_TAGS: tuple[str, ...] = (
    "InterestIncomeOther",
    "InterestIncomeExpense",
    "InvestmentIncomeInterest",
    "InvestmentIncomeNet",
    "InterestAndDividendIncome",
)


def _printed_periods(filings: CompanyFilings) -> set[tuple[date, date]]:
    """Return the periods an income statement states the standard operating line for."""
    return {
        (first, last)
        for report in filings.reports
        for (_, first, last), fact in report.facts.items()
        if first is not None
        and name_of(fact.tag) == _OPERATING_LINE
        and fact.tag in report.view.lines.get(StatementKind.INCOME, frozenset())
    }


def _printed(
    filings: CompanyFilings, calendar: Calendar, read: PeriodsRead, answer: Answer
) -> list[Doubt]:
    """Refuse a figure worked out for a year the company prints the operating line for.

    A closed year is asked as a whole, and the quarters of the running year
    by the year to date: where a later report states the line for an earlier
    year only, its quarters come out inside one longer row.
    """
    stated = _printed_periods(filings)
    worked = [
        each.day
        for each, year in zip(read.years, calendar.years, strict=True)
        if each.made is Made.WORKED_OUT and (year.first_day, each.day) in stated
    ]
    if calendar.running is not None:
        worked.extend(
            each.day
            for each in read.quarters
            if each.made is Made.WORKED_OUT and (calendar.running.first_day, each.day) in stated
        )
    if not worked:
        return []
    return [
        Doubt(
            "printed",
            f"The income statement prints an operating line ({_OPERATING_LINE}) for the periods "
            f"that end on {listed(worked)}, and the answer works the {answer.spec.name} out. Name "
            "that line alone for those fiscal years.",
            refused=True,
        )
    ]


def _unnamed(lines: Sequence[FlowLine], read: PeriodsRead, answer: Answer) -> list[Doubt]:
    """Ask about a line of the income statement named like the figure where it is worked out."""
    named = {tag_key(term.tag) for row in answer.rows for term in row.terms}
    worked = {each.day for each in (*read.years, *read.quarters) if each.made is not Made.PRINTED}
    doubts: dict[str, Doubt] = {}
    for line in lines:
        # The standard line is asked by the periods it is printed for.
        if not line.on_sheet or line.key in named or name_of(line.tag) == _OPERATING_LINE:
            continue
        on = sorted((line.by_year.keys() | line.by_day.keys()) & worked)
        if on and answer.spec.naming.speaks(line.text):
            doubts[line.tag] = Doubt(
                f"unnamed:{line.tag}",
                f"The income statement prints {line.label} ({line.tag}) for periods that end on "
                f"{listed(on)}, its name speaks of an {answer.spec.naming.subject}, and the answer "
                "works the figure out there. Name it, or say why it is not the company's "
                f"{answer.spec.name}.",
            )
    return list(doubts.values())


def _interest_left(lines: Sequence[FlowLine], read: PeriodsRead) -> list[Doubt]:
    """Ask about interest the income statement prints for a worked-out year that is not read.

    Sempra prints its interest income every year, and an answer took it off
    in eight years of ten. Only a line stated for the company as a whole is
    asked about, and only for closed years: one question a line is enough.
    """
    left: dict[str, tuple[FlowLine, list[date]]] = {}
    apart = {each.day for each in read.quarters if each.state is not DayState.JOINED}
    # The years no quarter of which has an amount of its own: a line stated
    # once a year spoils none of them.
    whole: set[date] = set()
    for each in read.years:
        if each.made is not Made.WORKED_OUT:
            continue
        used = {tag_key(part.tag) for part in each.parts if part.tag}
        amounts = {part.value for part in each.parts}
        if each.first_day is not None and not any(
            each.first_day <= day <= each.day for day in apart
        ):
            whole.add(each.day)
        for line in lines:
            stated = line.by_year.get(each.day)
            if (
                line.part is None
                and line.on_sheet
                and line.key not in used
                and stated is not None
                and stated.value != 0
                # The same amount under another tag is read already.
                and stated.value not in amounts
                and speaks_of_interest(line.text)
                and not any(word in line.text for word in _REVENUE)
            ):
                left.setdefault(line.tag, (line, []))[1].append(each.day)
    return [
        Doubt(
            f"interest:{tag}",
            f"The income statement prints {line.label} ({tag}) for the fiscal years that end on "
            f"{listed(days)}, and the answer does not read it there. Name it for them, or say why "
            "it is no interest to take back out: it is revenue, or another line named holds it."
            + (
                " No quarter of these years has an amount of its own, so a line stated once a "
                "year spoils none: name it."
                if whole.issuperset(days)
                else ""
            ),
        )
        for tag, (line, days) in left.items()
    ]


def _mixed(lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Ask about a named line that is interest and more."""
    by_key = {line.key: line for line in lines if line.part is None}
    named = [by_key[key] for key in sorted(named_whole(answer.rows)) if key in by_key]
    return [
        Doubt(
            f"mixed:{line.tag}",
            f"The answer names {line.label} ({line.tag}), whose name joins interest with "
            "something else, which would be taken out with it. Name a line that states "
            "the interest alone, or say why there is none.",
        )
        for line in named
        if answer.spec.naming.speaks_of_more(line.label.lower())
    ]


def _signs_under(report: Report, total: str) -> dict[str, int]:
    """Return the sign each line has in a total by a report's own sums, however deep.

    A line taken away from a line that is taken away is added. The first way
    to a line is the one kept.
    """
    found: dict[str, int] = {}
    waiting = [(part, sign) for part, sign in report.view.signed.get(total, ())]
    while waiting:
        tag, sign = waiting.pop()
        if tag_key(tag) in found:
            continue
        found[tag_key(tag)] = sign
        waiting.extend((part, sign * weight) for part, weight in report.view.signed.get(tag, ()))
    return found


def _by_its_tag(tag: str) -> int | None:
    """Return the sign that takes a standard interest line back out; None for another line."""
    if not tag.startswith("us-gaap:"):
        return None
    if name_of(tag).startswith(_EXPENSE_TAGS):
        return 1
    return -1 if name_of(tag).startswith(_INCOME_TAGS) else None


def _sign(filings: CompanyFilings, lines: Sequence[FlowLine], answer: Answer) -> list[Doubt]:
    """Refuse an interest line that is not taken back out of pretax income.

    The report's own sums say what the line does to pretax income: an
    expense is taken away there, so it is added here. Where no sum says so,
    as for a line of a note, a standard tag's name does.
    """
    text_of = {line.key: line.text for line in lines}
    doubts: dict[str, Doubt] = {}
    for row in answer.rows:
        pretax = {
            tag_key(term.tag)
            for term in row.terms
            if speaks_of_pretax_income(text_of.get(tag_key(term.tag), ""))
        }
        if not pretax:
            continue
        for term in row.terms:
            key = tag_key(term.tag)
            if key in pretax or not speaks_of_interest(text_of.get(key, term.tag.lower())):
                continue
            in_sums = {
                signs[key]
                for report in filings.reports
                for total in report.view.signed
                if tag_key(total) in pretax and key in (signs := _signs_under(report, total))
            }
            # Reports that disagree say nothing.
            right = -next(iter(in_sums)) if len(in_sums) == 1 else _by_its_tag(term.tag)
            if right is None or right == term.weight:
                continue
            does = "takes away from" if right > 0 else "adds to"
            doubts[term.tag] = Doubt(
                f"sign:{term.tag}",
                f"The company {does} its income before tax what it states under {term.tag}. To "
                f"take it back out its sign has to be '{'+' if right > 0 else '-'}'.",
                refused=True,
            )
    return list(doubts.values())


def _speaking(filings: CompanyFilings, each: DayRead) -> tuple[list[Part], list[Part]]:
    """Return the interest lines a period is read from, and its other lines."""
    reports = {report.printed.report.filing: report for report in filings.reports}
    report = reports.get(each.filing)
    interest: list[Part] = []
    other: list[Part] = []
    for part in each.parts:
        label = ""
        if report is not None and part.tag:
            labels = statement_labels(report, StatementKind.INCOME)
            label = labels.get(part.tag) or label_of(report, part.tag)
        speaks = part.tag and speaks_of_interest(f"{label} {part.tag}".lower())
        (interest if speaks else other).append(part)
    return interest, other


def _alone(filings: CompanyFilings, read: PeriodsRead) -> list[Doubt]:
    """Refuse a period read from interest alone, and ask of one read from pretax income alone.

    A sum adds whichever of its lines a report states, and says nothing of
    one it does not. So a pretax income that changed its tag leaves the
    interest alone, and an interest that did leaves it in the profit.
    """
    of_interest: list[date] = []
    bare: list[date] = []
    # The interest of the years and what they earned, which say whether the
    # company's interest is worth a question at all.
    with_interest: list[Part] = []
    earned = 0
    for each in (*read.years, *read.quarters):
        if each.made is not Made.WORKED_OUT:
            continue
        interest, other = _speaking(filings, each)
        if interest and not other:
            of_interest.append(each.day)
        elif interest:
            with_interest.extend(interest)
            earned += abs(each.value or 0)
        elif all(part.tag for part in other):
            bare.append(each.day)
    doubts: list[Doubt] = []
    if of_interest:
        days = sorted(set(of_interest))
        doubts.append(
            Doubt(
                "alone",
                f"For the periods that end on {listed(days)} only interest is read, and no income "
                "before tax. Name the tag income before tax has there.",
                refused=True,
            )
        )
    if bare and not is_small(with_interest, earned):
        days = sorted(set(bare))
        doubts.append(
            Doubt(
                f"bare:{days[0].isoformat()}",
                f"For the periods that end on {listed(days)} income before tax is read and no "
                "interest, which is read for other periods. Name the tag interest has there, or "
                "say that the company had none.",
            )
        )
    return doubts


def _worked_out_from(lines: Sequence[FlowLine]) -> PretaxOf:
    """Return what tells the pretax income a period of operating profit is worked out from.

    A printed operating line has none. A line counts by its printed name, as
    for ``sign``: PayPal tags its income before tax as a net income.
    """
    text_of = {line.key: line.text for line in lines if line.part is None}

    def pretax_of(each: DayRead) -> tuple[int, Sequence[Part]] | None:
        if each.made is not Made.WORKED_OUT:
            return None
        parts = [
            part
            for part in each.parts
            if part.tag
            and part.breakdown is None
            and speaks_of_pretax_income(text_of.get(tag_key(part.tag), ""))
        ]
        amounts = [part.weight * part.value for part in parts if part.value is not None]
        # A line whose amount for the period is not known says nothing.
        return (sum(amounts), parts) if parts and len(amounts) == len(parts) else None

    return pretax_of


def operating_profit_doubts(
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    read: PeriodsRead,
    answer: Answer,
) -> list[Doubt]:
    """Say what is doubted of an answer on operating profit, beside what any figure is asked.

    Args:
        filings: The company and its reports.
        lines: Every line the agent is shown in a list.
        calendar: The wanted periods.
        read: The figure for every wanted period, as the answer gives it.
        answer: The answer.
    """
    return [
        *answered_none(answer, "Where no operating line is printed, work the figure out."),
        *_printed(filings, calendar, read, answer),
        *_sign(filings, lines, answer),
        *_alone(filings, read),
        *_unnamed(lines, read, answer),
        # A year restated under another tag is stale under the old one, for
        # the profit worked out from it too: Kimberly-Clark's 2023 is 1,606
        # million by its report for 2025, and 2,021 by older ones. The name
        # of a line is asked only where no sum tells it is wrong.
        *(
            taxed_elsewhere(
                filings,
                read,
                _worked_out_from(lines),
                mend="Read income before tax from it there, with the interest as before.",
            )
            or pretax_of_a_note(filings, read)
        ),
        *_interest_left(lines, read),
        *_mixed(lines, answer),
    ]
