"""Tests for ``pyvalue.poc.section``: a statement's section of changes, read off its page.

Author: Emre Tezel
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import date
from pathlib import Path

from pyvalue.poc.filings import Report
from pyvalue.poc.section import PrintedSection, printed_section, section_of
from pyvalue.sources.pages import PageLine, TaggedAmount
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import Member, build_package

type PocReport = Callable[..., Report]

_TOTAL: str = "us-gaap:NetCashProvidedByUsedInOperatingActivities"
_RECEIVABLES: str = "us-gaap:IncreaseDecreaseInAccountsReceivable"
_INVENTORY: str = "us-gaap:IncreaseDecreaseInInventories"
_PAYABLES: str = "us-gaap:IncreaseDecreaseInAccountsPayable"
_OTHER: str = "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet"
_DEPRECIATION: str = "us-gaap:Depreciation"
_EMPLOYEES: str = "us-gaap:IncreaseDecreaseInEmployeeRelatedLiabilities"


def _page(
    *rows: tuple[str, int] | tuple[str, int, str] | tuple[str, int, str, str],
) -> list[PageLine]:
    """The rows of one table: a label, how far in it stands, and the tag of its amount.

    A row without a tag is a heading. A fourth word is the part of the
    company the amount is stated for.
    """
    lines: list[PageLine] = []
    for number, row in enumerate(rows, start=1):
        label, indent = row[0], row[1]
        if len(row) == 2:
            lines.append(PageLine(number, label, table=1, indent=indent))
            continue
        breakdown = row[3] if len(row) == 4 else None
        tagged = (TaggedAmount(row[2], breakdown, "10"),)
        lines.append(PageLine(number, f"{label} | 10", table=1, tagged=tagged, indent=indent))
    return lines


def test_the_lines_set_in_under_the_heading_are_the_section() -> None:
    """Marathon Petroleum: "All other, net" stands where "Changes in:" does, after its lines."""
    found = section_of(
        _page(
            ("Depreciation and amortization", 8, _DEPRECIATION),
            ("Changes in:", 8),
            ("Current receivables", 19, _RECEIVABLES),
            ("Inventories", 19, _INVENTORY),
            ("All other, net", 8, _OTHER),
            ("Net cash provided by operating activities", 0, _TOTAL),
        )
    )

    assert found == PrintedSection(
        inside=frozenset({_RECEIVABLES, _INVENTORY}),
        never=frozenset(),
        outside=frozenset({_DEPRECIATION, _OTHER}),
    )


def test_a_page_that_sets_no_line_in_does_not_say() -> None:
    """Where the first line after the heading stands where the heading does, nothing is read."""
    flat = _page(
        ("Changes in operating assets and liabilities:", 0),
        ("Receivables", 0, _RECEIVABLES),
        ("Other, net", 0, _OTHER),
        ("Net cash provided by operating activities", 0, _TOTAL),
    )

    assert section_of(flat) is None


def test_a_statement_without_a_heading_of_changes_or_without_tags_does_not_say() -> None:
    """A report from before the tags were in the page has no total to find the statement by."""
    without_heading = _page(
        ("Receivables", 8, _RECEIVABLES),
        ("Net cash provided by operating activities", 0, _TOTAL),
    )
    without_tags = [
        PageLine(1, "Changes in:", table=1),
        PageLine(2, "Receivables | 10", table=1, indent=8),
        PageLine(3, "Net cash provided by operating activities | 90", table=1),
    ]

    assert section_of(without_heading) is None
    assert section_of(without_tags) is None


def test_headings_side_by_side_are_one_section_and_a_heading_further_in_stays_inside() -> None:
    """PACCAR: a heading for assets and one for liabilities under "Change in operating ..."."""
    found = section_of(
        _page(
            ("Change in operating assets and liabilities:", 0),
            ("(Increase) decrease in assets:", 8),
            ("Receivables", 16, _RECEIVABLES),
            ("Inventories", 16, _INVENTORY),
            ("Increase (decrease) in liabilities:", 8),
            ("Accounts payable", 16, _PAYABLES),
            ("Other, net", 0, _OTHER),
            ("Net cash provided by operating activities", 0, _TOTAL),
        )
    )
    side_by_side = section_of(
        _page(
            ("Decrease (increase) in operating assets:", 0),
            ("Receivables", 8, _RECEIVABLES),
            ("Increase (decrease) in operating liabilities:", 0),
            ("Accounts payable", 8, _PAYABLES),
            ("Net cash provided by operating activities", 0, _TOTAL),
        )
    )

    assert found is not None and found.inside == {_RECEIVABLES, _INVENTORY, _PAYABLES}
    assert side_by_side is not None and side_by_side.inside == {_RECEIVABLES, _PAYABLES}


def test_the_heading_over_the_whole_reconciliation_is_not_the_sections() -> None:
    """It can speak of changes too, and depreciation is no change in working capital."""
    found = section_of(
        _page(
            ("Adjustments to reconcile net income, net of changes from acquisitions:", 0),
            ("Depreciation", 8, _DEPRECIATION),
            ("Changes in operating assets and liabilities:", 8),
            ("Receivables", 16, _RECEIVABLES),
            ("Net cash provided by operating activities", 0, _TOTAL),
        )
    )

    assert found is not None and found.inside == {_RECEIVABLES}


def test_a_sections_own_heading_may_end_with_adjustments() -> None:
    """Howmet: "Changes in assets and liabilities, excluding ... translation adjustments"."""
    found = section_of(
        _page(
            ("Adjustments to reconcile net income to cash from operations:", 0),
            ("Depreciation", 8, _DEPRECIATION),
            (
                "Changes in assets and liabilities, excluding effects of acquisitions, "
                "divestitures, and foreign currency translation adjustments:",
                8,
            ),
            ("Receivables", 16, _RECEIVABLES),
            ("Net cash provided by operating activities", 0, _TOTAL),
        )
    )

    assert found is not None and found.inside == {_RECEIVABLES}


def test_a_line_the_page_names_as_a_pension_plans_is_no_working_capital() -> None:
    """Xcel Energy: "Pension and other employee benefit obligations" under a tag for employees."""
    found = section_of(
        _page(
            ("Changes in operating assets and liabilities:", 0),
            ("Accounts receivable", 8, _RECEIVABLES),
            ("Pension and other employee benefit obligations", 8, _EMPLOYEES),
            ("Net cash provided by operating activities", 0, _TOTAL),
        )
    )

    assert found is not None
    assert found.never == {_EMPLOYEES}
    assert found.counted == {_RECEIVABLES}


def test_a_line_the_page_names_as_a_deferred_tax_is_told_apart() -> None:
    """Micron prints "Deferred income taxes, net" in its section; Lumentum "Income taxes, net".

    Both under the tag for deferred income taxes. The page's name says
    which of the two is a deferred tax.
    """
    taxes = "us-gaap:IncreaseDecreaseInDeferredIncomeTaxes"

    def page(label: str) -> PrintedSection | None:
        return section_of(
            _page(
                ("Changes in operating assets and liabilities:", 0),
                ("Receivables", 8, _RECEIVABLES),
                (label, 8, taxes),
                ("Net cash provided by operating activities", 0, _TOTAL),
            )
        )

    micron, lumentum = page("Deferred income taxes, net"), page("Income taxes, net")

    assert micron is not None and micron.deferred == {taxes}
    assert lumentum is not None and lumentum.deferred == frozenset()
    assert micron.counted == lumentum.counted == {_RECEIVABLES, taxes}


def test_a_table_of_the_discussion_that_holds_the_total_is_passed_by() -> None:
    """IDEX prints its operating cash flow in a table of its discussion before the statement."""
    discussion = _page(("Net cash flows provided by operating activities", 0, _TOTAL))
    statement = [
        replace(line, number=line.number + 1, table=2)
        for line in _page(
            ("Changes in (net of the effect from acquisitions and translation):", 8),
            ("Receivables - net", 16, _RECEIVABLES),
            ("Other - net", 8, _OTHER),
            ("Net cash flows provided by operating activities", 16, _TOTAL),
        )
    ]

    found = section_of(discussion + statement)

    assert found is not None
    assert found.inside == {_RECEIVABLES}
    assert found.outside == {_OTHER}


def test_a_table_after_a_statement_that_sets_nothing_in_is_not_asked() -> None:
    """Equifax: its note on a change of method prints three lines of the statement again."""
    statement = _page(
        ("Changes in assets and liabilities, excluding effects of acquisitions:", 8),
        ("Accounts receivable, net", 8, _RECEIVABLES),
        ("Current and long-term liabilities", 8, _PAYABLES),
        ("Cash provided by operating activities", 0, _TOTAL),
    )
    note = [
        replace(line, number=line.number + 4, table=2)
        for line in _page(
            ("Changes in assets and liabilities, excluding effects of acquisitions:", 8),
            ("Current and long-term liabilities", 16, _PAYABLES),
            ("Cash provided by operating activities", 0, _TOTAL),
        )
    ]

    assert section_of(statement + note) is None


def test_a_page_without_tags_is_read_by_the_rows_whose_words_are_a_tagged_lines() -> None:
    """Altria's report of 2018 states 2016 and carries no tag in its page (ADR 0122).

    Its rows are set in all the same. A row is known where its words are,
    letter for letter, the label of one line of the tagged statement, and of
    one only: "Other, net" twice on the statement is told apart by nothing.
    A row whose words match no label is in neither set.
    """
    labels = {
        _TOTAL: "Net cash provided by operating activities",
        _RECEIVABLES: "Receivables",
        _INVENTORY: "Inventories",
        _PAYABLES: "Accounts payable (Note 5)",
        _OTHER: "Other, net",
        _DEPRECIATION: "Other, net",
        _EMPLOYEES: "Pension contributions",
    }
    page = [
        PageLine(1, "Cash effects of changes:", table=1, indent=8),
        PageLine(2, "RECEIVABLES | (27) | 10", table=1, indent=16),
        PageLine(3, "Inventories | (34) | 5", table=1, indent=16),
        PageLine(4, "Accounts payable | 24 | 3", table=1, indent=16),
        PageLine(5, "Pension contributions | (531) | (20)", table=1, indent=8),
        PageLine(6, "Other, net | 125 | 7", table=1, indent=8),
        PageLine(7, "Net cash provided by operating activities | 3,821 | 5,843", table=1),
    ]

    found = section_of(page, labels)

    assert found == PrintedSection(
        inside=frozenset({_RECEIVABLES, _INVENTORY}),
        never=frozenset(),
        outside=frozenset({_EMPLOYEES}),
        by_words=True,
    )
    assert found.knows({_RECEIVABLES, _EMPLOYEES})
    assert not found.knows({_RECEIVABLES, _OTHER})
    # Without the statement's labels a page without tags says nothing.
    assert section_of(page) is None


def test_the_statement_is_the_company_as_a_whole_and_a_line_for_a_part_counts() -> None:
    """A subsidiary's statement comes with its parent's; Insulet tags two lines for a part each."""
    subsidiary = [
        replace(line, table=1)
        for line in _page(
            ("Changes in:", 0),
            ("Receivables", 8, _OTHER, "Subsidiary"),
            ("Net cash provided by operating activities", 0, _TOTAL, "Subsidiary"),
        )
    ]
    parent = [
        replace(line, number=line.number + 3, table=2)
        for line in _page(
            ("Changes in:", 0),
            ("Accounts receivable - related party", 8, _RECEIVABLES, "Related party"),
            ("Net cash provided by operating activities", 0, _TOTAL),
        )
    ]

    found = section_of(subsidiary + parent)

    assert found is not None and found.inside == {_RECEIVABLES}


_MARKUP: str = (
    '<html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL"'
    ' xmlns:xbrli="http://www.xbrl.org/2003/instance"'
    ' xmlns:gaap="http://fasb.org/us-gaap/2025"><body>'
    "<ix:header><ix:resources>"
    '<xbrli:context id="whole"><xbrli:entity/></xbrli:context>'
    "</ix:resources></ix:header><table>"
    '<tr><td style="padding:2px 1pt 2px 7.75pt">Changes in:</td></tr>'
    '<tr><td style="padding:2px 1pt 2px 19pt">Inventories</td><td>'
    '<ix:nonFraction name="gaap:IncreaseDecreaseInInventories" contextRef="whole">30'
    "</ix:nonFraction></td></tr>"
    '<tr><td style="padding:2px 1pt 2px 7.75pt">All other, net</td><td>'
    '<ix:nonFraction name="gaap:IncreaseDecreaseInOtherOperatingCapitalNet" contextRef="whole">'
    "25</ix:nonFraction></td></tr>"
    '<tr><td style="padding:2px 1pt">Net cash provided by operating activities</td><td>'
    '<ix:nonFraction name="gaap:NetCashProvidedByUsedInOperatingActivities" contextRef="whole">'
    "90</ix:nonFraction></td></tr>"
    "</table></body></html>"
)


# The sample filing of ``tests/fixtures/pages``: the SEC's list of its documents
# names this page as the report itself.
_FILING: str = "0001001001-26-000001"
_REPORT_PAGE: str = "alph-20251231.htm"


def test_a_reports_section_is_read_off_its_saved_page(
    poc_report: PocReport, pages_samples: Path, tmp_path: Path
) -> None:
    """Through the saved filing, with the padding most filed pages write for all four sides."""
    made = poc_report(
        "10-K", date(2026, 2, 1), {(date(2025, 1, 1), date(2025, 12, 31)): {_TOTAL: 90}}
    )
    header = f"{_FILING}-index-headers.html"
    members = [
        Member(header, Kind.HEADER, (pages_samples / header).read_bytes()),
        Member(_REPORT_PAGE, Kind.DOCUMENT, _MARKUP.encode()),
    ]
    filing = Filing("0000001001", "ALPHA CORP", "10-K", date(2026, 2, 1), _FILING)
    path = tmp_path / f"{_FILING}.zip"
    path.write_bytes(
        build_package(filing, date(2026, 12, 24), b"{}", members, with_statements=True)
    )

    assert printed_section(made) is None
    assert printed_section(replace(made, path=path)) == PrintedSection(
        inside=frozenset({_INVENTORY}), never=frozenset(), outside=frozenset({_OTHER})
    )
