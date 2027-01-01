"""What the agent is shown, as text (ADR 0139, 0140, 0141).

Each view answers one question the agent has, across all of a company's
reports at once, so that it need not open them one at a time:

- ``census_text``: which lines are there at all?
- ``tags_text``: which tags are there at all, on any statement and in any note?
- ``over_time_text``: what is this line on every wanted day?
- ``search_text``: is this figure in any report, tagged or only printed?
- ``judgement_text``: what do my lines give, and what does code doubt?
- ``profile_text``: what kind of business is this?

Amounts are written in millions, as the first trial's views write them.

Two views say what they said before in fewer characters (ADR 0141), since a
conversation reads every answer of a tool again with each later request. What
an answer gives names each line once, under a short name, where it named the
line on every day. The search shows a line that several reports print word
for word once, with every place that prints it, and names each page once.
Neither leaves anything out.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings, Report, label_of
from pyvalue.poc.mapping import tag_key
from pyvalue.poc.pages import PageError, Pages
from pyvalue.poc2.flow_views import amount_text, flow_census_text, periods_text
from pyvalue.poc2.flows import Calendar, FlowLine
from pyvalue.poc2.judgement import Judgement
from pyvalue.poc2.lines import Line, alternatives, found, matches
from pyvalue.poc2.reading import DayRead, DayState, Where
from pyvalue.poc2.tags import Newest, Stands, Tag
from pyvalue.sources import SourceError
from pyvalue.sources.pages import PageLine
from pyvalue.sources.sec import StatementKind, filer_industry

# The most tagged lines a search shows, and the most printed lines: of one
# report, and in all. Forty-four reports in one answer, short enough to read.
MOST_LINES_FOUND: int = 30
MOST_HITS_A_REPORT: int = 3
MOST_HITS: int = 90

# The most balances stated only by a part that a search shows: those a
# balance sheet prints first, then the largest. Fifteen by the alphabet left
# out the two parts Ford's debt is printed by, of 328 (ADR 0140).
MOST_PARTS_FOUND: int = 30

# How much of one printed line a search shows.
HIT_CHARACTERS: int = 220

# The most lines ``over_time_text`` shows for some words.
MOST_LINES_OVER_TIME: int = 30

# The most parts of the company it shows for the tags asked for, the largest.
MOST_PARTS_OVER_TIME: int = 20

# The most parts of a company a profile lists, the largest first.
MOST_PARTS: int = 12

# How far back the profile's second balance sheet lies, in days: five years.
_FIVE_YEARS: int = 5 * 365

# The axes a report states its parts by: its segments, and the split of a
# maker from its lending arm that the consolidation columns give.
_PART_AXES: tuple[str, ...] = ("Segment", "ConsolidationItems")


def census_text(lines: Sequence[Line], days: Sequence[date]) -> str:
    """List every line the company states a balance for, with where and when.

    Args:
        lines: The lines (``lines.census``).
        days: The wanted days.
    """
    wanted = set(days)
    by_part = sum(1 for line in lines if line.part is not None)
    out = [
        f"{len(lines) - by_part} lines state a balance for the company as a whole, over all its "
        "reports. Amounts in millions."
        + (
            f" {by_part} more rows, marked 'by part', are the parts of lines a balance sheet "
            "prints by parts of the company only: the tag, and the part in square brackets."
            if by_part
            else ""
        ),
        "printed name | tag | stands | first day | last day | wanted days stated | newest amount",
    ]
    for line in lines:
        stated = sorted(line.by_day)
        out.append(
            f"{line.label} | {line.written} | {line.stands} | {stated[0].isoformat()} | "
            f"{stated[-1].isoformat()} | {len(wanted & set(stated))} of {len(wanted)} | "
            f"{millions(line.by_day[stated[-1]].value)}"
        )
    return "\n".join(out)


def over_time_text(lines: Sequence[Line], days: Sequence[date], head: str) -> str:
    """Show some lines on every wanted day, one row a line and one column a day.

    Args:
        lines: The lines to show.
        days: The wanted days, the oldest first.
        head: What the lines are, said in the first row.
    """
    if not lines:
        return f"{head}\nNo such line."
    out = [
        f"{head} Amounts in millions; a dash where no report states the line for the day.",
        "printed name | tag | stands | " + " | ".join(day.isoformat() for day in days),
    ]
    for line in lines:
        cells = (line.by_day.get(day) for day in days)
        amounts = " | ".join(millions(None if cell is None else cell.value) for cell in cells)
        out.append(f"{line.label} | {line.written} | {line.stands} | {amounts}")
    return "\n".join(out)


# What the list of every tag begins with. The tables above it are picked by a
# line's name and its place, and the list by nothing: whoever reads an opening
# tells the two apart by these words.
TAGS_HEAD: str = "EVERY TAG OF THE COMPANY'S REPORTS"

# The groups of the list of every tag, in its order, with what each is called.
_TAG_GROUPS: tuple[tuple[Stands, str], ...] = (
    (Stands.BALANCE_SHEET, "ON A BALANCE SHEET"),
    (Stands.INCOME_STATEMENT, "ON AN INCOME STATEMENT"),
    (Stands.CASH_FLOW, "ON A CASH-FLOW STATEMENT ONLY"),
    (Stands.NOTE, "IN NOTES ONLY"),
)


def _states(tag: Tag) -> str:
    """Say in a word whether a tag states a balance on a day or an amount for a period."""
    return "period" if tag.of_a_period else "day"


def _newest_text(newest: Newest | None, counts: bool = False) -> str:
    """Write a tag's newest amount, for a period with how many months it is for; a dash for none."""
    if newest is None or newest.months is None:
        return amount_text(None if newest is None else newest.value, counts)
    months = f"{newest.months} month{'s' if newest.months != 1 else ''}"
    return f"{amount_text(newest.value, counts)} for {months}"


def tags_text(tags: Sequence[Tag], name: str, counts: bool = False) -> str:
    """List every tag of the company's reports, each once, by where it stands (ADR 0151).

    The list is long, so a row is short: what a group's head says of every
    row of it, no row says again.

    Args:
        tags: The tags, in the order of the list (``tags.every_tag``).
        name: The figure the conversation is on, for the sentence that says
            a tag which states nothing for it is refused.
        counts: Whether the tags are numbers of shares, of a company's
            reports read in shares (ADR 0168).
    """
    whole = [tag for tag in tags if not tag.by_parts_only]
    only = [tag for tag in tags if tag.by_parts_only]
    out = [
        f"{TAGS_HEAD}, each once, whatever its name: {len(whole)} tags"
        + (f", and {len(only)} stated for parts of the company only" if only else "")
        + f". Any of them can be named; one that states nothing for {name} is refused. A row "
        "is: printed name | tag | a balance on a day or an amount for a period | the first and "
        "the last date it is stated for | its newest amount, in millions; for a period, that of "
        "the longest period that ends on the last date."
    ]
    for stands, head in _TAG_GROUPS:
        rows = [tag for tag in whole if tag.stands is stands]
        out.extend(("", f"{head} ({len(rows)})"))
        out.extend(
            f"{tag.label} | {tag.tag} | {_states(tag)} | {tag.first.isoformat()} to "
            f"{tag.last.isoformat()} | {_newest_text(tag.newest, counts)}"
            for tag in rows
        )
    if only:
        out.extend(
            (
                "",
                f"STATED FOR PARTS OF THE COMPANY ONLY ({len(only)}): show_lines_over_time with "
                "the tag shows the parts. A row is: printed name | tag | where it stands | a "
                "balance on a day or an amount for a period | how many parts.",
            )
        )
        out.extend(
            f"{tag.label} | {tag.tag} | {tag.stands.value} | {_states(tag)} | {tag.parts}"
            for tag in only
        )
    return "\n".join(out)


def days_text(name: str, days: Sequence[DayRead]) -> str:
    """Show a figure on every wanted day, with the lines that gave it.

    A line is written once, with where it stands, and is called by a short
    name on each day: a company's lines are the same on most of its forty
    days, and written out on every one they were 85% of this view (ADR
    0141). A line that stands on the balance sheet in one report and in a
    note in another has a short name for each. A number quoted from a page
    is written where it is read: it holds for one day. A line the answer
    takes away has a minus before it, as in a period's view (ADR 0152).

    Args:
        name: What the figure is called.
        days: The figure on every wanted day.
    """
    words: Mapping[DayState, str] = {
        DayState.NONE: "0 (the company has none)",
        DayState.NOT_STATED: "- (no report states it)",
        DayState.EMPTY: "- (NO AMOUNT, AND NOTHING SAID)",
    }
    short: dict[tuple[str, Where], str] = {}
    rows: list[str] = []
    for each in days:
        if each.state is not DayState.READ:
            rows.append(f"{each.day.isoformat()} | {words[each.state]} | |")
            continue
        read_from = ""
        for part in each.parts:
            called = part.written
            if part.value is not None:
                short_name = short.setdefault((part.written, part.where), f"L{len(short) + 1}")
                called = f"{short_name} {millions(part.value)}"
            sign = "-" if part.weight < 0 else "+"
            read_from += f" {sign} {called}" if read_from or sign == "-" else called
        rows.append(
            f"{each.day.isoformat()} | {millions(each.value)} | {read_from.strip()} | {each.filing}"
        )
    out: list[str] = []
    if short:
        out.append("The lines read, each under the short name the days call it by:")
        out.extend(
            f"{called} = {written} ({where.value})" for (written, where), called in short.items()
        )
    return "\n".join([*out, f"day | {name}, in millions | read from | report", *rows])


def judgement_text(
    name: str, judgement: Judgement, reasons: Mapping[str, str], *, none_is_zero: bool = True
) -> str:
    """Write what an answer gives and what code makes of it, for the model.

    Args:
        name: What the figure is called.
        judgement: The answer, read and looked at.
        reasons: The agent's reasons so far, by the doubt's key.
        none_is_zero: Whether a period answered 'none' is a zero
            (``flow_views.periods_text``).
    """
    out = [
        "Code would keep this answer." if judgement.kept else "Code would not keep this answer.",
        days_text(name, judgement.days)
        if judgement.periods is None
        else periods_text(name, judgement.periods, none_is_zero=none_is_zero),
    ]
    if judgement.refusals:
        out.append("Refused, and no reason mends these:")
        out.extend(f"- {reason}" for reason in judgement.refusals)
    if judgement.doubts:
        out.append("Doubts, each to be answered in 'reasons' under its key, or mended:")
        for doubt in judgement.doubts:
            answered = " (reason given)" if reasons.get(doubt.key, "").strip() else ""
            out.append(f"- {doubt.key}{answered}: {doubt.words}")
    return "\n".join(out)


def _hit_text(line: PageLine) -> str:
    """Write the words of one printed line as a search shows them: cut where they are long."""
    return line.text if len(line.text) <= HIT_CHARACTERS else line.text[:HIT_CHARACTERS] + "..."


def _is_row_of_figures(line: PageLine) -> bool:
    """Say whether a printed line is a row of a table with a number in it."""
    return line.table is not None and any(character.isdigit() for character in line.text)


def _page_hits(
    pages: Pages, report: Report, wanted: Sequence[Sequence[str]]
) -> list[tuple[str, PageLine]] | None:
    """Find the printed lines of one report that match; None where no page of it is saved."""
    names = [each.name for each in pages.of_the_report(report)]
    if not names:
        return None
    hits: list[tuple[str, PageLine]] = []
    for name in names:
        try:
            lines = pages.lines(report, name)
        except PageError:
            # A PDF whose text cannot be read: the report is saved as a web
            # page too, which is read.
            continue
        for line in lines:
            tags = " ".join(amount.tag for amount in line.tagged)
            if matches(f"{line.text} {tags}".lower(), wanted):
                hits.append((name, line))
    # A row of a statement before the paragraphs that talk about it.
    return sorted(hits, key=lambda hit: not _is_row_of_figures(hit[1]))[:MOST_HITS_A_REPORT]


def _by_part(
    filings: CompanyFilings, wanted: Sequence[Sequence[str]], *, of_a_period: bool = False
) -> list[str]:
    """Find the amounts a report states for a part of the company, each part once.

    Balances, or amounts of a period.

    A company may state its commercial paper only as a part of its
    short-term borrowings, by the kind of debt. Such a line is in no list of
    the company's lines, and a row may still read it, by naming the part.
    """
    newest: dict[tuple[str, str], tuple[str, str, date, int]] = {}
    on_sheet: set[tuple[str, str]] = set()
    # The oldest report first, so that the newest has the last word.
    for report in filings.reports:
        shown = report.view.lines.get(StatementKind.BALANCE_SHEET, frozenset())
        for (key, part, first_day, day), fact in report.parts.items():
            if (first_day is not None) != of_a_period or fact.breakdown is None:
                continue
            label = label_of(report, fact.tag)
            if matches(f"{label} {fact.tag} {fact.breakdown}".lower(), wanted):
                newest[(key, part)] = (label, f"{fact.tag}[{fact.breakdown}]", day, fact.value)
                if fact.tag in shown:
                    on_sheet.add((key, part))
    if not newest:
        return []
    out = [
        (
            f"Amounts of a period stated for a part of the company: {len(newest)}, the largest "
            "first."
            if of_a_period
            else f"Balances stated only for a part of the company: {len(newest)}, those of a line "
            "a balance sheet prints first, then the largest."
        )
        + " A line names such a one by its tag and, as 'part', what stands in the square brackets.",
        "printed name | tag[part] | newest day | amount",
    ]
    # What a balance sheet prints before what a note states, and the large
    # before the small: the parts a figure is printed by are few and large.
    ordered = sorted(
        newest.items(),
        key=lambda each: (each[0] not in on_sheet, -abs(each[1][3]), each[1][0], each[1][1]),
    )
    for _, (label, written, day, value) in ordered[:MOST_PARTS_FOUND]:
        out.append(f"{label} | {written} | {day.isoformat()} | {millions(value)}")
    if len(ordered) > MOST_PARTS_FOUND:
        out.append(
            f"and {len(ordered) - MOST_PARTS_FOUND} more: use narrower words, or "
            "show_lines_over_time with the tag, which shows a tag's parts on every wanted day."
        )
    return out


def search_text(
    filings: CompanyFilings, pages: Pages, lines: Sequence[Line], days: Sequence[date], words: str
) -> str:
    """Search every report of the company for a balance, or for words on a page.

    Args:
        filings: The company and its reports.
        pages: The company's saved pages.
        lines: Every line the company states a balance for.
        days: The wanted days.
        words: What to look for (``_search``).
    """
    return _search(
        filings, pages, lines, words, lambda shown: census_text(shown, days), of_a_period=False
    )


def flow_search_text(
    filings: CompanyFilings,
    pages: Pages,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    words: str,
    counts: bool = False,
) -> str:
    """Search every report of the company for an amount of a period, or for words on a page.

    Args:
        filings: The company and its reports.
        pages: The company's saved pages.
        lines: Every line the company states for a period.
        calendar: The wanted periods.
        words: What to look for (``_search``).
        counts: Whether the lines are numbers of shares (ADR 0168).
    """
    return _search(
        filings,
        pages,
        lines,
        words,
        lambda found: flow_census_text(found, calendar, counts),
        of_a_period=True,
    )


def _search[Found: Line](
    filings: CompanyFilings,
    pages: Pages,
    lines: Sequence[Found],
    words: str,
    listed: Callable[[Sequence[Found]], str],
    *,
    of_a_period: bool,
) -> str:
    """Search every report of the company, in its tagged lines and in its printed pages.

    Args:
        filings: The company and its reports.
        pages: The company's saved pages.
        lines: Every line that is looked in.
        words: What to look for: words that all have to be in a line, with
            alternatives separated by `|`.
        listed: Writes the tagged lines found.
        of_a_period: Whether amounts of a period are looked for among the
            parts of the company, and not balances.

    Returns:
        The tagged lines found, each once with the days it is stated on;
        then the pages a printed line was found on, from the newest report
        on, each under a short name; the printed lines found, each once with
        every page and line that prints it; the reports with nothing, and
        those with no page saved.

        A company prints the same sentence about a credit line in forty
        reports. Shown under each report it was a third of what the search
        found (ADR 0141); shown once it names the forty places, each of
        which can still be quoted by its report, page and line.
    """
    wanted = alternatives(words)
    if not wanted:
        return "Give the words to look for, such as: commercial paper | current portion debt."
    tagged = found(lines, words)
    out = [f"Tagged lines found in all reports: {len(tagged)}."]
    if tagged:
        out.append(listed(tagged[:MOST_LINES_FOUND]).partition("\n")[2])
        if len(tagged) > MOST_LINES_FOUND:
            out.append(f"and {len(tagged) - MOST_LINES_FOUND} more: use fewer alternatives.")
    out.extend(_by_part(filings, wanted, of_a_period=of_a_period))
    shown = 0
    nothing: list[str] = []
    unsaved: list[str] = []
    # The pages a line was found on, each under a short name, and the words
    # of a printed line with every place that prints them, both in the order
    # they were found: the newest report first.
    on_page: dict[tuple[str, str], str] = {}
    of_page: list[str] = []
    printed: dict[str, list[str]] = {}
    for report in reversed(filings.reports):
        saved = report.printed.report
        try:
            hits = _page_hits(pages, report, wanted)
        except SourceError:
            hits = None
        if hits is None:
            unsaved.append(saved.filing)
        elif not hits:
            nothing.append(saved.filing)
        elif shown < MOST_HITS:
            # The form and the day of a report are in the opening's list of
            # the reports; that it carries no tags is said here, since a
            # line of such a report can only be quoted.
            tags = ", in pages only" if report.pages_only else ""
            for name, line in hits:
                page = (saved.filing, name)
                if page not in on_page:
                    on_page[page] = f"P{len(on_page) + 1}"
                    of_page.append(f"{on_page[page]} = {name} of {saved.filing}{tags}")
                printed.setdefault(_hit_text(line), []).append(
                    f"{on_page[page]} line {line.number}"
                )
            shown += len(hits)
    if printed:
        out.append(
            "Pages on which a printed line was found, the newest report first, each under the "
            "short name the lines below call it by; a report is tagged unless it says otherwise:"
        )
        out.extend(of_page)
    out.append(
        "Printed lines found. Words that several pages print alike are shown once, with every "
        "page and line that prints them:"
    )
    for words, places in printed.items():
        out.append(f"{words}\n  on {'; '.join(places)}")
    if nothing:
        out.append(f"Nothing printed with these words in: {', '.join(nothing)}.")
    if unsaved:
        out.append(f"No page is saved for: {', '.join(unsaved)}.")
    return "\n".join(out)


def _yearly(filings: CompanyFilings) -> list[Report]:
    """Return the company's yearly reports that carry tagged statements, the oldest first."""
    return [each for each in filings.reports if each.printed.report.yearly and not each.pages_only]


def _balance_sheet(report: Report) -> list[str]:
    """Write one report's balance sheet on its newest day, each line with its share of assets."""
    saved = report.printed.report
    days = sorted(report.view.balance_days)
    if not days:
        return [f"The report {saved.filing} shows no balance sheet."]
    day = days[-1]
    rows: list[tuple[str, int | None]] = []
    for each in saved.statements:
        if each.kind is not StatementKind.BALANCE_SHEET:
            continue
        for line in report.printed.outlines.get(each.section.role, ()):
            label = label_of(report, line.tag, line.label)
            fact = report.view.by_tag.get((line.tag, None, day, report.view.currency or ""))
            if fact is not None:
                rows.append((label, fact.value))
            elif (tag_key(line.tag), None, day) in report.only_by_part:
                # A line the sheet prints and the data states by parts only,
                # as Deere's financing receivables: left out, it would look
                # as if the company had none.
                rows.append((label, None))
    # Both sides of a balance sheet add up to its largest amount: the total
    # assets, whatever the vocabulary calls them.
    total = max((value for _, value in rows if value is not None), default=0)
    out = [
        f"Balance sheet of {saved.form} {saved.filing} on {day.isoformat()}, in millions of "
        f"{report.view.currency}; each line with its share of total assets:",
        "printed name | amount | share",
    ]
    for label, value in rows:
        if value is None:
            out.append(f"{label} | stated only by a breakdown |")
            continue
        share = f"{round(100 * value / total)}%" if total else "-"
        out.append(f"{label} | {millions(value)} | {share}")
    return out


def _parts(report: Report) -> list[str]:
    """Write the parts a yearly report states the company by, with revenue and assets."""
    year = report.own_year
    day = report.view.period_end
    revenue: dict[str, int] = {}
    assets: dict[str, int] = {}
    for fact in report.printed.report.instance.facts:
        if fact.breakdown is None or "|" in fact.breakdown or fact.unit != report.view.currency:
            continue
        axis, _, member = fact.breakdown.partition("=")
        if not any(word in axis for word in _PART_AXES):
            continue
        name = fact.tag.rpartition(":")[2]
        if fact.start is None and fact.end == day and name == "Assets":
            assets[member] = fact.value
        elif year == (fact.start, fact.end) and "Revenue" in name:
            # The widest line of revenue a part has is its revenue.
            revenue[member] = max(revenue.get(member, 0), fact.value)
    members = sorted({*revenue, *assets}, key=lambda each: (-revenue.get(each, 0), each))
    if not members:
        return ["The newest yearly report tags no parts of the company."]
    out = [
        "The parts the company reports by, in the same report: revenue of the year and assets "
        "on its last day, in millions.",
        "part | revenue | assets",
    ]
    for member in members[:MOST_PARTS]:
        out.append(f"{member} | {millions(revenue.get(member))} | {millions(assets.get(member))}")
    return out


def _industry(filings: CompanyFilings) -> str:
    """Write the industry the SEC assigns the company, from its newest filing that states one."""
    for report in reversed(filings.reports):
        if report.path is None:
            continue
        try:
            industry = filer_industry(report.path)
        except SourceError:
            continue
        if industry is not None:
            return (
                f"Industry, as the SEC assigns it: {industry.code} {industry.words}".rstrip() + "."
            )
    return "Industry: the saved filings state none."


def profile_text(filings: CompanyFilings) -> str:
    """Show what says what kind of business a company is.

    The industry the SEC assigns it, its newest yearly balance sheet and the
    one five years before with each line's share of total assets, and the
    parts it reports by. Shares, not judgements: the agent says what they
    mean.
    """
    out = [_industry(filings)]
    yearly = _yearly(filings)
    if not yearly:
        return "\n".join([*out, "No yearly report with tagged statements is saved."])
    newest = yearly[-1]
    out.extend(_balance_sheet(newest))
    earlier = [
        each
        for each in yearly[:-1]
        if (newest.view.period_end - each.view.period_end).days >= _FIVE_YEARS - 31
    ]
    if earlier:
        out.append("Five years before:")
        out.extend(_balance_sheet(earlier[-1]))
    out.extend(_parts(newest))
    return "\n".join(out)
