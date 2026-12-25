"""Tests for the agent's ``pages``: lines of a report's pages found by words, and a part of one.

The pages are the sample filing of ``tests/fixtures/pages``: a report tagged
inside its page, an annual report of the old kind filed as exhibit 13, a
certification, and the report a second time as a PDF.

Author: Emre Tezel
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from pyvalue.poc.agent.pages import (
    MOST_HITS,
    MOST_HITS_A_REPORT,
    PART_CHARACTERS,
    PART_LINES,
    found,
    found_everywhere,
    part,
)
from pyvalue.poc.filings import Report
from pyvalue.poc.pages import PageError, Pages
from pyvalue.sources.pages import PageLine
from pyvalue.sources.sec import document_lines
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import Member, build_package

type PocReport = Callable[..., Report]
type MakePdf = Callable[[Sequence[str]], bytes]

_REPORT_PAGE: str = "alph-20251231.htm"
_ANNUAL_REPORT: str = "annual-report-2015.htm"
_PDF: str = "alph10k.pdf"

# The module whose reading of pages a test stands in for.
_PAGES: str = "pyvalue.poc.pages"


@pytest.fixture
def report(poc_report: PocReport, saved_pages: Path) -> Report:
    """A yearly report of Alpha Corp whose zip holds the sample pages."""
    made = poc_report(
        "10-K",
        date(2026, 2, 1),
        {(date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 1000}},
    )
    return replace(made, path=saved_pages)


def _zip(folder: Path, members: Sequence[Member]) -> Path:
    """Save some pages as the download saves a filing's zip."""
    filing = Filing("0000001001", "ALPHA CORP", "10-K", date(2026, 2, 1), "0001001001-26-000009")
    path = folder / "0001001001-26-000009.zip"
    path.write_bytes(
        build_package(filing, date(2026, 12, 18), b"{}", members, with_statements=True)
    )
    return path


def test_a_row_is_shown_as_far_in_as_the_page_sets_it(
    poc_report: PocReport, tmp_path: Path
) -> None:
    """The lines of a section stand in under its heading: a space for each four points.

    Where a section ends is what the page's layout says and its words do
    not (ADR 0119). A line set in by six points is still seen to be, and
    one set in by 80 stands further in than one set in by 64: AMETEK's
    section is told from its heading only past sixteen spaces (ADR 0132).
    Forty spaces are the most.
    """
    page = (
        b"<table><tr><td>Changes in working capital</td></tr>"
        b'<tr><td style="padding-left:16pt">Receivables</td><td>(10)</td></tr>'
        b'<tr><td style="padding-left:64pt">Of which trade</td><td>(4)</td></tr>'
        b'<tr><td style="padding-left:80pt">Of which billed</td><td>(3)</td></tr>'
        b'<tr><td style="padding-left:400pt">Of which abroad</td><td>(1)</td></tr>'
        b'<tr><td style="padding:2px 1pt 2px 6pt">Payables</td><td>7</td></tr>'
        b"<tr><td>All other items</td><td>3</td></tr></table>"
    )
    made = poc_report(
        "10-K", date(2026, 2, 1), {(date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 1}}
    )
    report = replace(made, path=_zip(tmp_path, [Member("cash.htm", Kind.DOCUMENT, page)]))

    shown = part(Pages(), report, "cash.htm", 1).splitlines()

    assert [line for line in shown if line[:1].isdigit()] == [
        "1: Changes in working capital",
        "2:     Receivables | (10)",
        "3:                 Of which trade | (4)",
        "4:                     Of which billed | (3)",
        f"5: {' ' * 40}Of which abroad | (1)",
        "6:   Payables | 7",
        "7: All other items | 3",
    ]


# --- Finding lines -----------------------------------------------------------------------------


def test_lines_are_found_in_the_report_and_in_the_annual_report_beside_it(report: Report) -> None:
    """ADR 0070: without a page named, the report itself and exhibit 13 are looked in."""
    text = found(Pages(), report, "other cost")

    assert text.splitlines() == [
        "Lines with 'other cost' in the pages of 10-K 0001001001-26-020100, filed 2026-02-01: 2.",
        "Amounts are as the page prints them: in its own scale, brackets for a negative. [...] "
        "after a line names the tags the page gives its amounts.",
        f"-- {_REPORT_PAGE}, 12 lines",
        "   (its table) 2: CONSOLIDATED STATEMENTS OF INCOME",
        "   (its table) 3: (In millions)",
        "   (its table) 4: 2025 | 2024",
        "7: Other cost of sales (exclusive of depreciation) | 200 | 190   "
        "[us-gaap:OtherCostOfOperatingRevenue]",
        f"-- {_ANNUAL_REPORT}, 15 lines",
        "   (its table) 2: Consolidated Statements of Income",
        "   (its table) 3: Dollars in millions except per share amounts",
        "   (its table) 4: 2015 | 2014",
        "8:   Other cost of services | 350 | 340",
    ]


def test_every_word_has_to_be_in_the_line_whatever_its_capitals(report: Report) -> None:
    """Words are looked for one by one, in any order."""
    assert "8: Interest expense | (25) | (20)" in found(Pages(), report, "EXPENSE interest")
    assert ": 0." in found(Pages(), report, "interest revenue")


def test_a_line_is_found_by_a_number_as_printed(report: Report) -> None:
    """A number of the tagged data can be looked up in the page, and the reverse."""
    text = found(Pages(), report, "1,350")

    assert "15: Total debt was $1,350 at the end of 2015." in text
    assert f"-- {_REPORT_PAGE}" not in text


def test_a_line_is_found_by_the_tag_of_its_amount(report: Report) -> None:
    """Where a tag is printed is found by the tag's name."""
    text = found(Pages(), report, "InterestExpense")

    assert "8: Interest expense | (25) | (20)   [us-gaap:InterestExpense]" in text


def test_an_amount_for_a_part_of_the_company_says_which_part(report: Report) -> None:
    """A line the tagged data gives only by a breakdown shows what the page prints, and for what."""
    text = found(Pages(), report, "cost of equipment")

    assert (
        "6: Cost of equipment | 400 | 380   [us-gaap:CostOfGoodsAndServicesSold (only for "
        "srt:ProductOrServiceAxis=us-gaap:ProductMember)]"
    ) in text


def test_what_a_table_is_stands_before_its_first_line_found_and_only_once(report: Report) -> None:
    """Its title, its scale and the heads of its columns: what a row's numbers are."""
    text = found(Pages(), report, "cost", _REPORT_PAGE)

    assert text.count("(its table) 4: 2025 | 2024") == 1
    assert text.index("(its table)") < text.index("6: Cost of equipment")
    assert text.index("6: Cost of equipment") < text.index("7: Other cost of sales")


def test_rows_of_figures_come_before_running_text_when_there_is_more_than_is_shown(
    tmp_path: Path, poc_report: PocReport
) -> None:
    """Whoever looks for a figure wants the statement's row before the paragraphs about it."""
    header = (
        b"<pre>&lt;DOCUMENT&gt;\n&lt;TYPE&gt;10-K\n&lt;SEQUENCE&gt;1\n&lt;FILENAME&gt;r.htm\n</pre>"
    )
    prose = "".join(f"<p>The cost of services rose, note {number}.</p>" for number in range(30))
    table = (
        "<p>Consolidated Statements of Income</p><table><tr><td></td><td>2015</td></tr>"
        "<tr><td>Other cost of services</td><td>35,782</td></tr></table>"
    )
    path = _zip(
        tmp_path,
        [
            Member("0001001001-26-000009-index-headers.html", Kind.HEADER, header),
            Member("r.htm", Kind.DOCUMENT, (prose + table).encode()),
        ],
    )
    made = poc_report("10-K", date(2026, 2, 1), {(date(2025, 1, 1), date(2025, 12, 31)): {}})

    text = found(Pages(), replace(made, path=path), "cost of services")

    assert "33: Other cost of services | 35,782" in text
    assert "   (its table) 31: Consolidated Statements of Income" in text
    assert "   (its table) 32: 2015" in text
    # Nineteen of the thirty paragraphs are shown beside it, in the page's order.
    paragraphs = [line for line in text.splitlines() if ": The cost of services rose" in line]
    assert len([line for line in paragraphs if "(its table)" not in line]) == MOST_HITS - 1
    assert paragraphs[0].startswith("1: The cost of services rose, note 0.")


def test_a_row_without_figures_has_no_table_explained(report: Report) -> None:
    """A heading inside a table, or a paragraph an old page sets in a table, is shown bare."""
    text = found(Pages(), report, "cost of services and sales")

    assert "6: Cost of services and sales" in text
    assert "(its table)" not in text


def test_a_line_of_running_text_has_no_table_to_explain(report: Report) -> None:
    """A sentence of a note stands by itself."""
    text = found(Pages(), report, "tranche")

    assert "(its table)" not in text
    assert "12: Notes of the 2030 tranche of the cloud business were 150 million" in text
    assert "[alph:TrancheDebt (only for alph:TrancheAxis=2030|" in text


def test_nothing_found_says_where_was_looked_and_which_pages_there_are(report: Report) -> None:
    """The model learns that the line is not in the report, and what else it could open."""
    text = found(Pages(), report, "goodwill")

    assert text.startswith("Lines with 'goodwill' in the pages of 10-K 0001001001-26-020100")
    assert f": 0. Looked in: {_REPORT_PAGE}, {_ANNUAL_REPORT}. Its saved pages: " in text
    assert f"{_REPORT_PAGE} (the report, 10-K, ALPHA CORP 2025 FORM 10-K)" in text
    assert "ex31.htm (EX-31.1)" in text
    assert f"{_PDF} (10-K, UNOFFICIAL PDF OF THE FORM 10-K, a PDF)" in text


def test_a_page_that_is_named_is_the_only_one_looked_in(report: Report) -> None:
    """Another exhibit, or the PDF, is read when it is asked for by name."""
    text = found(Pages(), report, "net sales", _PDF)

    assert text.splitlines()[0].startswith(f"Lines with 'net sales' in the page {_PDF} of 10-K")
    assert "2: Net sales $ 1,000 $ 900" in text
    assert _REPORT_PAGE not in text


def test_no_words_is_no_search(report: Report) -> None:
    """An empty question is told back, and nothing is read."""
    assert found(Pages(), report, "  ").startswith("Give the words to look for")


def test_a_page_that_is_not_saved_is_told_back_with_those_that_are(report: Report) -> None:
    """A name the model made up is an error it can mend."""
    with pytest.raises(PageError, match=r"has no saved page named 'ex99\.htm'\. Its saved pages: "):
        found(Pages(), report, "revenue", "ex99.htm")


def test_a_report_saved_without_pages_says_so(poc_report: PocReport) -> None:
    """A report made in memory, or one of a company whose pages are not kept, has none."""
    bare = poc_report("10-K", date(2026, 2, 1), {(date(2025, 1, 1), date(2025, 12, 31)): {}})

    with pytest.raises(PageError, match="No page is saved for the report 0001001001-26-020100"):
        found(Pages(), bare, "revenue")
    with pytest.raises(PageError, match="has no saved page named 'a.htm'. No page is saved"):
        part(Pages(), bare, "a.htm", 1)


def test_a_pdf_without_readable_text_points_to_the_web_page(
    tmp_path: Path, make_pdf: MakePdf, poc_report: PocReport, pages_samples: Path
) -> None:
    """ADR 0070: Adobe's PDFs since 2022 give noise; the same report is a web page."""
    header = (
        b"<pre>&lt;DOCUMENT&gt;\n&lt;TYPE&gt;10-K\n&lt;SEQUENCE&gt;1\n&lt;FILENAME&gt;report.htm\n"
        b"&lt;DOCUMENT&gt;\n&lt;TYPE&gt;10-K\n&lt;SEQUENCE&gt;2\n&lt;FILENAME&gt;copy.pdf\n</pre>"
    )
    path = _zip(
        tmp_path,
        [
            Member("0001001001-26-000009-index-headers.html", Kind.HEADER, header),
            Member("copy.pdf", Kind.DOCUMENT, make_pdf(["\x01\x02\x01\x03\x01\x04"])),
            Member("report.htm", Kind.DOCUMENT, b"<p>Net sales 1,000</p>"),
        ],
    )
    made = poc_report("10-K", date(2026, 2, 1), {(date(2025, 1, 1), date(2025, 12, 31)): {}})

    with pytest.raises(PageError, match=r"a PDF whose text a program cannot read.*report\.htm"):
        found(Pages(), replace(made, path=path), "net sales", "copy.pdf")


def test_more_lines_than_are_shown_are_counted(tmp_path: Path, poc_report: PocReport) -> None:
    """The model is told that there is more, so that it narrows its words."""
    header = (
        b"<pre>&lt;DOCUMENT&gt;\n&lt;TYPE&gt;10-K\n&lt;SEQUENCE&gt;1\n&lt;FILENAME&gt;r.htm\n</pre>"
    )
    body = "".join(f"<p>interest line {number}</p>" for number in range(1, MOST_HITS + 6))
    path = _zip(
        tmp_path,
        [
            Member("0001001001-26-000009-index-headers.html", Kind.HEADER, header),
            Member("r.htm", Kind.DOCUMENT, body.encode()),
        ],
    )
    made = poc_report("10-K", date(2026, 2, 1), {(date(2025, 1, 1), date(2025, 12, 31)): {}})

    text = found(Pages(), replace(made, path=path), "interest")

    assert f": {MOST_HITS + 5}; {MOST_HITS} shown, rows of figures first." in text.splitlines()[0]
    assert f"{MOST_HITS}: interest line {MOST_HITS}" in text
    assert f"interest line {MOST_HITS + 1}" not in text


# --- Reading a part of a page ------------------------------------------------------------------


def test_a_part_of_a_page_is_shown_from_a_line_on(report: Report) -> None:
    """The statement as printed, each line with its number and the tags of its amounts."""
    text = part(Pages(), report, _REPORT_PAGE, 4)

    assert text.splitlines()[:4] == [
        f"{_REPORT_PAGE} of 10-K 0001001001-26-020100, lines 4 to 12 of 12. Amounts are as the "
        "page prints them: in its own scale, brackets for a negative.",
        "4: 2025 | 2024",
        "5: Net sales | $1,000 | $900   [us-gaap:Revenues]",
        "6: Cost of equipment | 400 | 380   [us-gaap:CostOfGoodsAndServicesSold (only for "
        "srt:ProductOrServiceAxis=us-gaap:ProductMember)]",
    ]
    assert text.splitlines()[-1].startswith("12: Notes of the 2030 tranche")


def test_a_line_the_page_does_not_have_is_told_back(report: Report) -> None:
    """The model is told how long the page is."""
    with pytest.raises(PageError, match=f"The page {_REPORT_PAGE} has the lines 1 to 12"):
        part(Pages(), report, _REPORT_PAGE, 13)
    with pytest.raises(PageError, match="has the lines 1 to 12"):
        part(Pages(), report, _REPORT_PAGE, 0)


def test_a_part_is_no_longer_than_its_limits(
    monkeypatch: pytest.MonkeyPatch, report: Report
) -> None:
    """A long page is read in parts; a paragraph that is too long is cut and says so."""
    long_page = tuple(PageLine(number, f"line {number} " + "x" * 300) for number in range(1, 400))
    monkeypatch.setattr(f"{_PAGES}.document_lines", lambda path, name: long_page)

    text = part(Pages(), report, _REPORT_PAGE, 10)

    shown = text.splitlines()[1:]
    assert shown[0].startswith("10: line 10 ")
    assert len(shown) < PART_LINES
    assert sum(len(line) for line in shown) <= PART_CHARACTERS
    assert f"lines 10 to {9 + len(shown)} of 399" in text

    huge = (PageLine(1, "y" * 5_000),)
    monkeypatch.setattr(f"{_PAGES}.document_lines", lambda path, name: huge)

    assert part(Pages(), report, _REPORT_PAGE, 1).splitlines()[1].endswith(" [...]")


def test_a_page_is_read_once_and_kept(monkeypatch: pytest.MonkeyPatch, report: Report) -> None:
    """Reading a page takes a fraction of a second, a PDF a few: once a case is enough."""
    read: list[str] = []

    def counted(path: Path, name: str) -> tuple[PageLine, ...]:
        read.append(name)
        return document_lines(path, name)

    monkeypatch.setattr(f"{_PAGES}.document_lines", counted)
    kept = Pages()

    found(kept, report, "cost")
    found(kept, report, "interest")
    part(kept, report, _REPORT_PAGE, 1)

    assert read == [_REPORT_PAGE, _ANNUAL_REPORT]


def test_nothing_is_read_before_a_page_is_asked_for(
    monkeypatch: pytest.MonkeyPatch, report: Report
) -> None:
    """The load and the check never pay for pages (ADR 0069)."""
    monkeypatch.setattr(
        f"{_PAGES}.saved_documents", lambda path: pytest.fail("the pages were listed")
    )

    Pages()


# --- Every yearly report at once (ADR 0087) --------------------------------------------------


def test_every_yearly_report_is_searched_at_once_newest_first(
    poc_report: PocReport, saved_pages: Path
) -> None:
    """One search for ten years: a few lines of each yearly report, the newest first.

    A quarterly report is not searched; a yearly report without a page saved
    is named.
    """
    year = {(date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 1000}}
    older = replace(poc_report("10-K", date(2025, 2, 1), year), path=saved_pages)
    newer = replace(poc_report("10-K", date(2026, 2, 1), year), path=saved_pages)
    quarterly = replace(poc_report("10-Q", date(2025, 5, 1), year), path=saved_pages)
    unsaved = poc_report("10-K", date(2024, 2, 1), year)

    text = found_everywhere(Pages(), [unsaved, older, quarterly, newer], "interest expense")

    assert text.index(newer.printed.report.filing) < text.index(older.printed.report.filing)
    assert quarterly.printed.report.filing not in text
    assert f"No page saved for: {unsaved.printed.report.filing}." in text
    assert "8: Interest expense | (25) | (20)" in text
    assert f"at most {MOST_HITS_A_REPORT} of each" in text
    assert "Amounts are as the page prints them" in text


def test_a_search_of_every_report_names_those_without_a_line(
    poc_report: PocReport, saved_pages: Path
) -> None:
    """The model learns where the words are not, which is an answer too."""
    year = {(date(2025, 1, 1), date(2025, 12, 31)): {"us-gaap:Revenues": 1000}}
    report = replace(poc_report("10-K", date(2026, 2, 1), year), path=saved_pages)

    text = found_everywhere(Pages(), [report], "no such words anywhere")

    assert f"No line in: {report.printed.report.filing}." in text
