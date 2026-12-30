"""Tests for ``pyvalue.poc2.views``: what the agent is shown, across all reports at once.

Author: Emre Tezel
"""

import re
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from pyvalue.poc.agent.views import millions
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pages import Pages
from pyvalue.poc2.figures import SHORT_TERM_DEBT
from pyvalue.poc2.judgement import judge
from pyvalue.poc2.lines import census, current_lines, in_order, printed_by_parts
from pyvalue.poc2.reading import (
    Answer,
    DayRead,
    DayState,
    NotStated,
    Part,
    Where,
    wanted_days,
    years_of,
)
from pyvalue.poc2.tags import Newest, Stands, Tag, every_tag
from pyvalue.poc2.views import (
    TAGS_HEAD,
    census_text,
    days_text,
    judgement_text,
    over_time_text,
    profile_text,
    search_text,
    tags_text,
)
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import Member, build_package

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
CURRENT_PART: str = "us-gaap:LongTermDebtCurrent"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
CURRENT_TOTAL: str = "us-gaap:LiabilitiesCurrent"
ASSETS: str = "us-gaap:Assets"
CASH: str = "us-gaap:CashAndCashEquivalentsAtCarryingValue"
BORROWINGS: str = "us-gaap:ShortTermBorrowings"
BY_KIND_OF_DEBT: str = "us-gaap:ShortTermDebtTypeAxis=us-gaap:CommercialPaperMember"

# The parts the made-up maker's short-term debt is printed by, as its reports
# of 2024 spell them and as those of 2025 do (``conftest.poc2_by_parts``).
DEBT: str = "us-gaap:DebtCurrent"
_BY_SEGMENT: str = "us-gaap:StatementBusinessSegmentsAxis"
_SEGMENTS: str = "srt:ConsolidationItemsAxis=us-gaap:OperatingSegmentsMember"
MAKER_2024: str = f"{_BY_SEGMENT}=alph:MakerMember"
BANK_2024: str = f"{_BY_SEGMENT}=alph:BankMember"
MAKER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:MakerMember"
BANK_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:BankMember"
OTHER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=us-gaap:AllOtherSegmentsMember"

type MakeCompany = Callable[..., CompanyFilings]


def _days(filings: CompanyFilings) -> tuple[date, ...]:
    return wanted_days(filings, years_of(filings))


def _with_pages(filings: CompanyFilings, zip_path: Path) -> CompanyFilings:
    """Give the newest report the pages of the saved sample filing."""
    *older, newest = filings.reports
    return replace(filings, reports=(*older, replace(newest, path=zip_path)))


def test_every_line_is_listed_with_where_it_stands_and_when_it_is_stated(
    poc2_alpha: CompanyFilings,
) -> None:
    """One row a line: the agent decides from the whole list."""
    text = census_text(census(poc2_alpha), _days(poc2_alpha)).splitlines()

    assert text[0] == (
        "5 lines state a balance for the company as a whole, over all its reports. Amounts in "
        "millions."
    )
    assert text[1] == (
        "printed name | tag | stands | first day | last day | wanted days stated | newest amount"
    )
    # Commercial paper is printed in 2024 only: four of the eight wanted days.
    assert (
        f"CommercialPaper | {COMMERCIAL_PAPER} | current liabilities | 2024-03-31 | 2024-12-31 | "
        "4 of 8 | 30"
    ) in text
    assert (
        "LongTermDebtNoncurrent | us-gaap:LongTermDebtNoncurrent | balance sheet | 2024-03-31 | "
        "2025-12-31 | 8 of 8 | 380"
    ) in text


def test_lines_are_shown_on_every_wanted_day_with_a_dash_where_none_is_stated(
    poc2_alpha: CompanyFilings,
) -> None:
    """One column a day, quarter ends included: where a tag starts and stops shows at once."""
    days = _days(poc2_alpha)

    text = over_time_text(current_lines(census(poc2_alpha)), days, "Under current liabilities.")

    rows = text.splitlines()
    assert rows[0].startswith("Under current liabilities. Amounts in millions;")
    assert rows[1] == "printed name | tag | stands | " + " | ".join(day.isoformat() for day in days)
    assert (
        f"CommercialPaper | {COMMERCIAL_PAPER} | current liabilities | 30 | 30 | 30 | 30 | - | - "
        "| - | -"
    ) in rows
    # The sum of the current liabilities is the last row.
    assert rows[-1].startswith(f"LiabilitiesCurrent | {CURRENT_TOTAL} | balance sheet | 100 |")
    assert over_time_text((), days, "Asked for.") == "Asked for.\nNo such line."


def test_the_figure_is_shown_day_by_day_with_the_lines_that_gave_it(
    poc2_alpha: CompanyFilings,
) -> None:
    """Zero, not stated and nothing said are three different things, and are written so.

    A line is written once, under a short name the days call it by (ADR 0141).
    """
    rows = (
        AgentRow(
            SHORT_TERM_DEBT.figure,
            RowKind.READ_ANY,
            (Term(COMMERCIAL_PAPER, 1), Term(CURRENT_PART, 1)),
            None,
            date(2025, 8, 31),
        ),
        AgentRow(SHORT_TERM_DEBT.figure, RowKind.NOT_PRINTED, (), date(2025, 9, 1), None),
    )
    judgement = judge(
        poc2_alpha,
        census(poc2_alpha),
        _days(poc2_alpha),
        Answer(SHORT_TERM_DEBT, rows),
        {},
        Pages(),
    )

    text = days_text(SHORT_TERM_DEBT.name, judgement.days).splitlines()

    filing = poc2_alpha.reports[0].printed.report.filing
    assert text[:5] == [
        "The lines read, each under the short name the days call it by:",
        f"L1 = {COMMERCIAL_PAPER} (balance sheet)",
        f"L2 = {CURRENT_PART} (balance sheet)",
        "day | short-term debt, in millions | read from | report",
        f"2024-03-31 | 50 | L1 30 + L2 20 | {filing}",
    ]
    # Commercial paper is gone in 2025: the day reads the one line a report states.
    assert text[8].startswith("2025-03-31 | 25 | L2 25 | ")
    assert text[-1] == "2025-12-31 | 0 (the company has none) | |"


def test_a_number_quoted_from_a_page_is_written_where_the_day_reads_it() -> None:
    """It holds for one day, and has no line to give a short name."""
    days = (
        DayRead(
            date(2024, 12, 31),
            DayState.READ,
            190_000_000,
            (Part("annual-report.htm line 7", None, Where.PAGE),),
            "0001001001-25-000001",
        ),
    )

    assert days_text(SHORT_TERM_DEBT.name, days).splitlines() == [
        "day | short-term debt, in millions | read from | report",
        "2024-12-31 | 190 | annual-report.htm line 7 | 0001001001-25-000001",
    ]


def test_a_line_the_answer_takes_away_is_shown_with_a_minus_before_it() -> None:
    """McDonald's cash held for sale, stated below zero and taken away (ADR 0152)."""
    held = "us-gaap:DisposalGroupIncludingDiscontinuedOperationCashAndCashEquivalents"
    days = (
        DayRead(
            date(2016, 12, 31),
            DayState.READ,
            1_397_400_000,
            (
                Part("us-gaap:Cash", 1_223_400_000, Where.BALANCE_SHEET, "us-gaap:Cash"),
                Part(held, -174_000_000, Where.NOTE, held, None, -1),
            ),
            "0001001001-18-000001",
        ),
    )

    assert days_text("cash", days).splitlines() == [
        "The lines read, each under the short name the days call it by:",
        "L1 = us-gaap:Cash (balance sheet)",
        f"L2 = {held} (note)",
        "day | cash, in millions | read from | report",
        "2016-12-31 | 1,397.4 | L1 1,223.4 - L2 -174 | 0001001001-18-000001",
    ]


def test_the_short_names_leave_nothing_out_of_what_the_days_were_read_from(
    poc2_by_parts: CompanyFilings,
) -> None:
    """Every line, where it stands and its amount on every day can be read back (ADR 0141).

    The parts of a maker with a bank arm, which its reports of 2025 spell
    otherwise than those of 2024: five lines, each with a short name.
    """
    lines = in_order((*census(poc2_by_parts), *printed_by_parts(poc2_by_parts)))
    terms = tuple(Term(line.tag, 1, line.part) for line in lines if line.part is not None)
    answer = Answer(SHORT_TERM_DEBT, (AgentRow(SHORT_TERM_DEBT.figure, RowKind.READ_ANY, terms),))
    judgement = judge(poc2_by_parts, lines, _days(poc2_by_parts), answer, {}, Pages())

    text = days_text(SHORT_TERM_DEBT.name, judgement.days).splitlines()

    head = text.index("day | short-term debt, in millions | read from | report")
    called = dict(row.split(" = ", 1) for row in text[1:head])
    assert len(called) == 5
    for each, row in zip(judgement.days, text[head + 1 :], strict=True):
        day, value, read, filing = row.split(" | ")
        # The row as it was written before the short names.
        long = " + ".join(
            f"{called[part.partition(' ')[0]]} {part.partition(' ')[2]}"
            for part in read.split(" + ")
        )
        assert long == " + ".join(
            f"{part.written} ({part.where.value}) {millions(part.value)}" for part in each.parts
        )
        assert (day, value, filing) == (each.day.isoformat(), millions(each.value), each.filing)


def test_what_code_makes_of_an_answer_is_told_with_its_refusals_and_its_doubts(
    poc2_alpha: CompanyFilings,
) -> None:
    """What refuses the answer is set apart from what asks for a reason."""
    lines, days = census(poc2_alpha), _days(poc2_alpha)
    row = AgentRow(
        SHORT_TERM_DEBT.figure, RowKind.READ_ANY, (Term(CURRENT_PART, 1),), date(2024, 6, 1)
    )
    not_stated = (NotStated(date(2024, 3, 31), "looked"),)
    key = f"unnamed:{COMMERCIAL_PAPER}"
    # The line named from June is stated in March too, on the day said not to be stated.
    left = f"left:{CURRENT_PART}"

    asked = judge(
        poc2_alpha, lines, days, Answer(SHORT_TERM_DEBT, (row,), not_stated=not_stated), {}, Pages()
    )
    empty = judge(poc2_alpha, lines, days, Answer(SHORT_TERM_DEBT), {}, Pages())
    reasons = {key: "it is inside the current part", left: "a facility repaid in April"}
    answered = judge(
        poc2_alpha,
        lines,
        days,
        Answer(SHORT_TERM_DEBT, (row,), not_stated=not_stated),
        reasons,
        Pages(),
    )

    assert judgement_text(SHORT_TERM_DEBT.name, asked, {}).startswith(
        "Code would not keep this answer."
    )
    assert "2024-03-31 | - (no report states it) | |" in judgement_text(
        SHORT_TERM_DEBT.name, asked, {}
    )
    assert f"- {key}: The balance sheet prints CommercialPaper" in judgement_text(
        SHORT_TERM_DEBT.name, asked, {}
    )
    assert f"- {left}: The answer names {CURRENT_PART} for other days." in judgement_text(
        SHORT_TERM_DEBT.name, asked, {}
    )
    assert "Refused, and no reason mends these:" in judgement_text(SHORT_TERM_DEBT.name, empty, {})
    assert "(NO AMOUNT, AND NOTHING SAID)" in judgement_text(SHORT_TERM_DEBT.name, empty, {})
    told = judgement_text(SHORT_TERM_DEBT.name, answered, reasons)
    assert told.startswith("Code would keep this answer.")
    assert f"- {key} (reason given):" in told


def test_one_search_covers_the_tagged_lines_and_the_printed_pages_of_every_report(
    poc2_alpha: CompanyFilings, saved_pages: Path
) -> None:
    """Alternatives in one search; a report without a saved page is named as such."""
    filings = _with_pages(poc2_alpha, saved_pages)
    newest = filings.reports[-1].printed.report.filing

    text = search_text(
        filings, Pages(), census(filings), _days(filings), "commercial | tranche | interest"
    )

    rows = text.splitlines()
    assert rows[0] == "Tagged lines found in all reports: 1."
    assert rows[2].startswith(f"CommercialPaper | {COMMERCIAL_PAPER} | current liabilities |")
    # The page is named once, and each line found says where on it.
    assert f"P1 = alph-20251231.htm of {newest}" in rows
    start = rows.index(
        "Printed lines found. Words that several pages print alike are shown once, with every "
        "page and line that prints them:"
    )
    found = rows[start + 1 : -1]
    # Each line found is followed by where it is printed.
    words, places = found[0::2], found[1::2]
    assert all(row.startswith("  on P") for row in places)
    assert not any(row.startswith("  on ") for row in words)
    # A row of a statement before the paragraph that talks about the figure.
    assert "Interest expense" in words[0] and places[0].startswith("  on P1 line ")
    assert any("Notes of the 2030 tranche of the cloud business were" in row for row in words)
    # The other seven reports were made in memory and have no page.
    assert rows[-1].startswith("No page is saved for: ")
    assert rows[-1].count("0001001001-") == 7


def test_words_that_several_reports_print_alike_are_shown_once_with_every_place(
    poc2_alpha: CompanyFilings, saved_pages: Path
) -> None:
    """ADR 0141: a third of what a search found was a sentence another report prints too.

    Two reports with the same pages: each line found is shown once, and
    names the page and the line of both.
    """
    # The two yearly reports: a quarterly report reads fewer pages of a filing.
    before, newest = (each for each in poc2_alpha.reports if each.printed.report.yearly)
    filings = replace(
        poc2_alpha,
        reports=tuple(
            replace(each, path=saved_pages) if each in (before, newest) else each
            for each in poc2_alpha.reports
        ),
    )
    one = _with_pages(poc2_alpha, saved_pages)
    looked_for = "commercial | tranche | interest"

    both = search_text(filings, Pages(), census(filings), _days(filings), looked_for).splitlines()
    single = search_text(one, Pages(), census(one), _days(one), looked_for).splitlines()

    def pages(rows: list[str]) -> list[str]:
        return [row for row in rows if re.match(r"P\d+ = ", row)]

    def places(rows: list[str]) -> list[list[tuple[int, str]]]:
        """The page and the line of every place a line found is printed, line by line."""
        return [
            [(int(page), line) for page, line in re.findall(r"P(\d+) line (\d+)", row)]
            for row in rows
            if row.startswith("  on ")
        ]

    def words(rows: list[str]) -> list[str]:
        start = next(place for place, row in enumerate(rows) if row.startswith("Printed lines"))
        return [row for row in rows[start + 1 :] if not row.startswith(("  on ", "No page"))]

    # The pages of the newer report first, then the same pages of the older.
    per_report = len(pages(single))
    assert [row.partition(" of ")[2] for row in pages(both)] == (
        [newest.printed.report.filing] * per_report + [before.printed.report.filing] * per_report
    )
    # No words are written twice, and none are lost: they are those of one report.
    assert words(both) == words(single) != []
    # Each names its place in the newer report, and the same place in the older.
    for found, alone in zip(places(both), places(single), strict=True):
        assert found[: len(alone)] == alone
        assert found[len(alone) :] == [(page + per_report, line) for page, line in alone]


def test_a_search_says_where_nothing_is_printed_and_asks_for_words(
    poc2_alpha: CompanyFilings, saved_pages: Path
) -> None:
    """'Is this figure in any of them?' has an answer in one request."""
    filings = _with_pages(poc2_alpha, saved_pages)
    newest = filings.reports[-1].printed.report.filing

    text = search_text(filings, Pages(), census(filings), _days(filings), "debentures")

    assert text.startswith("Tagged lines found in all reports: 0.")
    assert f"Nothing printed with these words in: {newest}." in text
    assert search_text(filings, Pages(), (), (), " | ").startswith("Give the words to look for")


def test_a_search_finds_a_balance_stated_only_for_a_part_of_the_company(
    poc_report: Callable[..., Report], poc2_company: MakeCompany
) -> None:
    """Commercial paper stated only by the kind of debt is in no list of lines."""
    filings = poc2_company({2025: {PAYABLES: (1, 1, 1, 1)}})
    by_part = poc_report(
        "10-K",
        date(2026, 2, 2),
        {
            (date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 400},
            (None, date(2025, 12, 31)): {PAYABLES: 1},
        },
        parts={(None, date(2025, 12, 31)): {BORROWINGS: {BY_KIND_OF_DEBT: 12}}},
    )
    filings = replace(filings, reports=(*filings.reports, by_part))

    text = search_text(filings, Pages(), census(filings), _days(filings), "commercialpaper")

    assert "Balances stated only for a part of the company: 1, those of a line" in text
    assert f"ShortTermBorrowings | {BORROWINGS}[{BY_KIND_OF_DEBT}] | 2025-12-31 | 12" in text


def test_the_profile_shows_the_balance_sheet_by_share_of_total_assets(
    poc2_company: MakeCompany,
) -> None:
    """Shares and not judgements: what they mean is for the agent to say."""
    filings = poc2_company(
        {year: {CASH: (10, 10, 10, 10), ASSETS: (200, 200, 200, 200)} for year in range(2020, 2026)}
    )

    text = profile_text(filings).splitlines()

    newest = filings.reports[-1].printed.report.filing
    assert text[0] == "Industry: the saved filings state none."
    assert text[1] == (
        f"Balance sheet of 10-K {newest} on 2025-12-31, in millions of USD; each line with its "
        "share of total assets:"
    )
    assert "CashAndCashEquivalentsAtCarryingValue | 10 | 5%" in text
    assert "Assets | 200 | 100%" in text
    # The yearly report of five years before is the one for 2020.
    assert "Five years before:" in text
    assert any("on 2020-12-31" in row for row in text)
    assert text[-1] == "The newest yearly report tags no parts of the company."


def test_the_profile_states_the_industry_the_parts_and_a_line_given_only_by_a_breakdown(
    tmp_path: Path, poc_report: Callable[..., Report], poc2_company: MakeCompany
) -> None:
    """What says a company has a lending arm: its industry, its parts, its receivables."""
    arm = "us-gaap:StatementBusinessSegmentsAxis=alph:FinancialServicesMember"
    machines = "us-gaap:StatementBusinessSegmentsAxis=alph:EquipmentMember"
    receivables = "us-gaap:NotesAndLoansReceivableNetNoncurrent"
    year = (date(2025, 1, 1), date(2025, 12, 31))
    yearly = poc_report(
        "10-K",
        date(2026, 2, 2),
        {year: {"us-gaap:Revenues": 1_000}, (None, year[1]): {CASH: 10, ASSETS: 200}},
        parts={
            year: {"us-gaap:Revenues": {arm: 300, machines: 700}},
            (None, year[1]): {
                ASSETS: {arm: 120, machines: 80},
                # A line the sheet prints, and the data states by parts only.
                receivables: {arm: 100},
            },
        },
    )
    # The SEC's page of the filing's documents, which states the industry.
    header = Member(
        "0001001001-26-000001-index-headers.html",
        Kind.HEADER,
        b"<pre>STANDARD INDUSTRIAL CLASSIFICATION:\tFARM MACHINERY &amp; EQUIPMENT [3523]</pre>",
    )
    filing = Filing("0000001001", "ALPHA CORP", "10-K", date(2026, 2, 2), "0001001001-26-000001")
    saved = tmp_path / "0001001001-26-000001.zip"
    saved.write_bytes(
        build_package(filing, date(2026, 12, 18), b"{}", [header], with_statements=True)
    )
    filings = poc2_company({2024: {CASH: (9, 9, 9, 9)}})
    filings = replace(filings, reports=(*filings.reports, replace(yearly, path=saved)))

    text = profile_text(filings).splitlines()

    assert text[0] == "Industry, as the SEC assigns it: 3523 FARM MACHINERY & EQUIPMENT."
    assert "NotesAndLoansReceivableNetNoncurrent | stated only by a breakdown |" in text
    assert text[-4:] == [
        "The parts the company reports by, in the same report: revenue of the year and assets "
        "on its last day, in millions.",
        "part | revenue | assets",
        "alph:EquipmentMember | 700 | 80",
        "alph:FinancialServicesMember | 300 | 120",
    ]


def test_the_list_of_lines_shows_a_line_printed_by_parts_once_for_each_part(
    poc2_by_parts: CompanyFilings,
) -> None:
    """ADR 0140: as an answer names it, the tag and the part in square brackets."""
    days = _days(poc2_by_parts)
    listed = in_order((*census(poc2_by_parts), *printed_by_parts(poc2_by_parts)))

    text = census_text(listed, days)
    over_time = over_time_text(current_lines(listed), days, "Under current liabilities.")

    assert text.startswith(
        "2 lines state a balance for the company as a whole, over all its reports. Amounts in "
        "millions. 5 more rows, marked 'by part', are the parts of lines a balance sheet prints "
        "by parts of the company only"
    )
    assert (
        f"Debt payable within one year | {DEBT}[{MAKER_2024}] | current liabilities, by part | "
        "2024-03-31 | 2024-12-31 | 4 of 8 | 100"
    ) in text
    assert (
        f"Debt payable within one year | {DEBT}[{OTHER_2025}] | current liabilities, by part | "
        "- | - | - | - | - | - | 5 | 5"
    ) in over_time
    # A company without such a line is told nothing about parts.
    assert "by part" not in census_text(census(poc2_by_parts), days)


def test_a_search_lists_the_parts_a_balance_sheet_prints_first_and_then_the_largest(
    poc2_by_parts: CompanyFilings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Fifteen by the alphabet left Ford's two parts out, of 328."""
    lines, days = census(poc2_by_parts), _days(poc2_by_parts)

    text = search_text(poc2_by_parts, Pages(), lines, days, "debtcurrent").splitlines()
    monkeypatch.setattr("pyvalue.poc2.views.MOST_PARTS_FOUND", 2)
    cut = search_text(poc2_by_parts, Pages(), lines, days, "debtcurrent")

    head = text.index("printed name | tag[part] | newest day | amount")
    assert text[head - 1].startswith("Balances stated only for a part of the company: 5,")
    assert [row.rpartition(" | ")[2] for row in text[head + 1 : head + 6]] == [
        "950",
        "900",
        "110",
        "100",
        "5",
    ]
    assert "and 3 more: use narrower words, or show_lines_over_time with the tag" in cut


def test_every_tag_is_written_once_under_where_it_stands() -> None:
    """A group's head says what its rows have in common, and a row says the rest (ADR 0151)."""
    start, end = date(2019, 12, 31), date(2026, 9, 30)
    tags = (
        Tag(
            CASH,
            CASH,
            "Cash",
            Stands.BALANCE_SHEET,
            False,
            start,
            end,
            Newest(100_000_000, None),
            0,
        ),
        Tag(
            "us-gaap:Revenues",
            "us-gaap:Revenues",
            "Revenues",
            Stands.INCOME_STATEMENT,
            True,
            date(2019, 1, 1),
            end,
            Newest(500_000_000, 9),
            0,
        ),
        Tag(
            "us-gaap:InterestPaidNet",
            "us-gaap:InterestPaidNet",
            "Interest paid",
            Stands.NOTE,
            True,
            date(2026, 9, 1),
            end,
            Newest(1_500_000, 1),
            0,
        ),
        Tag(
            COMMERCIAL_PAPER,
            COMMERCIAL_PAPER,
            "Commercial paper",
            Stands.NOTE,
            False,
            start,
            end,
            None,
            3,
        ),
    )

    assert tags_text(tags, "cash").splitlines() == [
        f"{TAGS_HEAD}, each once, whatever its name: 3 tags, and 1 stated for parts of the "
        "company only. Any of them can be named; one that states nothing for cash is refused. "
        "A row is: printed name | tag | a balance on a day or an amount for a period | the "
        "first and the last date it is stated for | its newest amount, in millions; for a "
        "period, that of the longest period that ends on the last date.",
        "",
        "ON A BALANCE SHEET (1)",
        f"Cash | {CASH} | day | 2019-12-31 to 2026-09-30 | 100",
        "",
        "ON AN INCOME STATEMENT (1)",
        "Revenues | us-gaap:Revenues | period | 2019-01-01 to 2026-09-30 | 500 for 9 months",
        "",
        "ON A CASH-FLOW STATEMENT ONLY (0)",
        "",
        "IN NOTES ONLY (1)",
        "Interest paid | us-gaap:InterestPaidNet | period | 2026-09-01 to 2026-09-30 | "
        "1.5 for 1 month",
        "",
        "STATED FOR PARTS OF THE COMPANY ONLY (1): show_lines_over_time with the tag shows the "
        "parts. A row is: printed name | tag | where it stands | a balance on a day or an "
        "amount for a period | how many parts.",
        f"Commercial paper | {COMMERCIAL_PAPER} | note only | day | 3",
    ]


def test_the_list_of_every_tag_says_nothing_of_parts_where_no_tag_is_stated_by_parts_only(
    poc2_alpha: CompanyFilings,
) -> None:
    """Alpha states every line for the company; the same reports give the same bytes."""
    text = tags_text(every_tag(poc2_alpha), "short-term debt")

    assert text.startswith(f"{TAGS_HEAD}, each once, whatever its name: 6 tags. Any of them")
    assert "STATED FOR PARTS OF THE COMPANY ONLY" not in text
    assert "ON A BALANCE SHEET (5)" in text and "ON AN INCOME STATEMENT (1)" in text
    assert text == tags_text(every_tag(poc2_alpha), "short-term debt")
