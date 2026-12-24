"""Tests for ``pyvalue.sources.pages.web``: a web page as the lines a reader sees.

Author: Emre Tezel
"""

from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from pyvalue.sources.pages import CELL_SEPARATOR, PageLine, TaggedAmount, web_page_lines


def _texts(markup: str) -> list[str]:
    """The lines of a piece of markup, as text."""
    return [line.text for line in web_page_lines(markup.encode())]


def test_a_row_of_a_table_is_one_line_with_its_cells_joined() -> None:
    """A statement is a table: a line of it reads as the company prints it."""
    lines = web_page_lines(
        b"<table><tr><td>Other cost of revenues</td><td>25,424</td><td>26,972</td></tr></table>"
    )

    assert lines == (PageLine(1, "Other cost of revenues | 25,424 | 26,972", table=1),)


def test_a_row_stands_as_far_in_as_the_page_sets_its_first_words() -> None:
    """A statement sets the lines of a section in under its heading (ADR 0119).

    ExxonMobil's four lines of working capital stand in under "Changes in
    operational working capital", and "All other items - net" after them
    stands where the heading does: only that says it is outside the section.
    A cell's padding, a paragraph's margin and the indent of its first line
    add up, and a line that hangs is set in by what is left.
    """
    lines = web_page_lines(
        b"<table>"
        b"<tr><td>Changes in working capital</td></tr>"
        b'<tr><td style="padding-left:12pt">Receivables</td><td>(10)</td></tr>'
        b'<tr><td><p style="margin-left: 32px; text-indent: -16px">Inventories</p></td>'
        b"<td>5</td></tr>"
        b'<tr><td>&nbsp;&nbsp;&nbsp;&nbsp;Payables</td><td style="padding-left:40pt">7</td></tr>'
        # All four sides at once, as most filed pages have it: the left is the last.
        b'<tr><td style="padding:2px 1pt 2px 19pt">Accruals</td><td>2</td></tr>'
        b'<tr><td style="padding:2px 6pt">Leases</td><td>1</td></tr>'
        b'<tr><td style="padding:2px 1pt 2px 19pt;padding-left:0">Taxes</td><td>4</td></tr>'
        b'<tr><td style="margin:0 auto">Deposits</td><td>6</td></tr>'
        # An empty first cell leaves no words, and what it sets the row in by stays.
        b'<tr><td style="padding:2px 1pt 2px 26pt">&nbsp;</td><td>- Inventories</td><td>9</td></tr>'
        b"<tr><td>All other items</td><td>3</td></tr>"
        b'</table><p style="margin-left:30pt">Words outside a table.</p>'
    )

    assert [(line.text.partition(CELL_SEPARATOR)[0], line.indent) for line in lines] == [
        ("Changes in working capital", 0),
        ("Receivables", 12),
        ("Inventories", 12),
        # Four spaces that do not break; the padding of a later cell is not the row's.
        ("Payables", 12),
        ("Accruals", 19),
        # Two lengths are top and bottom, then right and left.
        ("Leases", 6),
        # A later word on the left side takes the earlier one's place.
        ("Taxes", 0),
        ("Deposits", 0),
        # 26 points of padding, a space that does not break, and the empty cell itself.
        ("- Inventories", 41),
        ("All other items", 0),
        ("Words outside a table.", 0),
    ]


def test_a_sign_and_a_bracket_in_cells_of_their_own_join_their_number() -> None:
    """A page keeps `$`, `(` and `)` apart so that the digits line up; a reader sees one number."""
    assert _texts(
        "<table>"
        "<tr><td>Net sales</td><td>$</td><td>1,000</td><td></td><td>$</td><td>900</td></tr>"
        "<tr><td>Interest</td><td>(25</td><td>)</td><td>(20</td><td>)</td></tr>"
        "<tr><td>Loss</td><td>$</td><td>(7</td><td>)</td></tr>"
        "<tr><td>Margin</td><td>40</td><td>%</td><td>(3</td><td>)%</td></tr>"
        "</table>"
    ) == [
        "Net sales | $1,000 | $900",
        "Interest | (25) | (20)",
        "Loss | $(7)",
        "Margin | 40% | (3)%",
    ]


def test_an_empty_cell_leaves_no_trace() -> None:
    """Spacer cells, with a non-breaking space or nothing in them, are not cells of the line."""
    assert _texts(
        "<table><tr><td>&nbsp;</td><td>A</td><td></td><td> </td><td>B</td></tr></table>"
    ) == ["A | B"]


def test_text_outside_a_table_is_a_line_for_each_paragraph_and_line_break() -> None:
    """A heading, a paragraph and a line break each start a new line."""
    assert _texts("<p>CONSOLIDATED STATEMENTS<br/>(In millions)</p><div>Note 1</div>tail") == [
        "CONSOLIDATED STATEMENTS",
        "(In millions)",
        "Note 1",
        "tail",
    ]


def test_a_block_inside_a_cell_is_a_space_and_not_a_new_line() -> None:
    """A label written in two elements stays one cell of one line."""
    assert _texts(
        "<table><tr><td><div>Other cost</div><div>(net)</div></td><td>7</td></tr></table>"
    ) == ["Other cost (net) | 7"]


def test_runs_of_white_space_are_one_space() -> None:
    """Line ends and indents of the markup are not the page's words."""
    assert _texts("<p>Total\n   operating&nbsp;&nbsp;revenues</p>") == ["Total operating revenues"]


def test_what_no_reader_sees_is_left_out() -> None:
    """A title, a style, a script and the hidden head of a tagged page give no line."""
    assert _texts(
        "<html><head><title>alph-10k</title><style>td {padding: 0}</style></head><body>"
        "<div style='display:none'><ix:header><ix:hidden>0000001001</ix:hidden></ix:header></div>"
        "<p>Seen</p><script src='/akam/13/pixel'></script><script>var x = 'unseen';</script>"
        "</body></html>"
    ) == ["Seen"]


def test_an_end_tag_left_out_closes_with_the_next_cell_or_row() -> None:
    """Old pages leave end tags out, as a browser allows."""
    assert _texts("<TABLE><TR><TD>Equipment<TD>190<TD>185<TR><TD>Other<TD>350</TABLE><P>After") == [
        "Equipment | 190 | 185",
        "Other | 350",
        "After",
    ]


def test_tables_are_counted_in_the_order_of_the_page() -> None:
    """A line says which table it is a row of, so that a table's head can be found."""
    lines = web_page_lines(
        b"<table><tr><td>a</td></tr></table><p>between</p>"
        b"<table><tr><td>b</td></tr><tr><td>c</td></tr></table>"
    )

    assert [(line.text, line.table) for line in lines] == [
        ("a", 1),
        ("between", None),
        ("b", 2),
        ("c", 2),
    ]


def test_a_table_inside_a_table_gives_its_own_rows() -> None:
    """The inner rows are lines of the inner table; the outer row keeps its other cells."""
    lines = web_page_lines(
        b"<table><tr><td>Debt by year"
        b"<table><tr><td>2016</td><td>100</td></tr></table>"
        b"</td><td>See Note 9</td></tr></table>"
    )

    assert [(line.text, line.table) for line in lines] == [
        ("2016 | 100", 2),
        ("Debt by year | See Note 9", 1),
    ]


def test_lines_are_numbered_from_one() -> None:
    """A line is named by its number."""
    lines = web_page_lines(b"<p>a</p><p>b</p><table><tr><td>c</td></tr></table>")

    assert [line.number for line in lines] == [1, 2, 3]


def test_a_page_with_no_text_has_no_lines() -> None:
    """Nothing to read is no line, not an empty one."""
    assert web_page_lines(b"") == ()
    assert (
        web_page_lines(b"<html><body><p> </p><table><tr><td></td></tr></table></body></html>") == ()
    )


def test_a_page_in_the_windows_encoding_is_read() -> None:
    """An old page that is not UTF-8 is read as the Windows encoding, never refused."""
    assert _texts_of_bytes(b"<p>Other income \x96 net</p>") == ["Other income \u2013 net"]


def _texts_of_bytes(body: bytes) -> list[str]:
    return [line.text for line in web_page_lines(body)]


_TAGGED: str = (
    '<html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL"'
    ' xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi"'
    ' xmlns:gaap="http://fasb.org/us-gaap/2025" xmlns:srt="http://fasb.org/srt/2025"'
    ' xmlns:alph="http://www.alpha.example/2025"><body>'
    "<ix:header><ix:resources>"
    '<xbrli:context id="whole"><xbrli:entity/></xbrli:context>'
    '<xbrli:context id="product"><xbrli:entity><xbrli:segment>'
    '<xbrldi:explicitMember dimension="srt:ProductOrServiceAxis">gaap:ProductMember'
    "</xbrldi:explicitMember></xbrli:segment></xbrli:entity></xbrli:context>"
    '<xbrli:context id="two"><xbrli:entity><xbrli:segment>'
    '<xbrldi:explicitMember dimension="srt:ProductOrServiceAxis">alph:CloudMember'
    "</xbrldi:explicitMember>"
    '<xbrldi:typedMember dimension="alph:TrancheAxis"><alph:Tranche>2030</alph:Tranche>'
    "</xbrldi:typedMember></xbrli:segment></xbrli:entity></xbrli:context>"
    "</ix:resources></ix:header>"
)


def test_an_amount_tagged_inside_the_page_keeps_its_tag() -> None:
    """ADR 0070: a line found by its words names the tag of its amount."""
    lines = web_page_lines(
        (
            _TAGGED + "<table><tr><td>Net sales</td><td>$</td><td>"
            '<ix:nonFraction name="gaap:Revenues" contextRef="whole">1,000</ix:nonFraction>'
            "</td><td>900</td></tr></table>"
        ).encode()
    )

    assert lines == (
        PageLine(
            1,
            "Net sales | $1,000 | 900",
            table=1,
            tagged=(TaggedAmount("us-gaap:Revenues", None, "1,000"),),
        ),
    )


def test_a_standard_vocabulary_is_named_by_its_address_and_an_own_one_by_its_prefix() -> None:
    """Written as the reader of a data file writes a tag, whatever prefix the page declares."""
    (line,) = web_page_lines(
        (
            _TAGGED
            + '<p><ix:nonFraction name="gaap:Revenues" contextRef="whole">1</ix:nonFraction> and '
            '<ix:nonFraction name="alph:TrancheDebt" contextRef="whole">2</ix:nonFraction></p>'
        ).encode()
    )

    assert [amount.tag for amount in line.tagged] == ["us-gaap:Revenues", "alph:TrancheDebt"]


def test_an_amount_for_a_part_of_the_company_names_the_part() -> None:
    """The page's hidden head says which contexts are for a part; a line says it of its amount."""
    (line,) = web_page_lines(
        (
            _TAGGED + "<table><tr><td>Cost of equipment</td><td>"
            '<ix:nonFraction name="gaap:CostOfGoodsAndServicesSold" contextRef="product">400'
            "</ix:nonFraction></td></tr></table>"
        ).encode()
    )

    assert line.tagged == (
        TaggedAmount(
            "us-gaap:CostOfGoodsAndServicesSold",
            "srt:ProductOrServiceAxis=us-gaap:ProductMember",
            "400",
        ),
    )


def test_two_members_are_written_in_the_order_of_their_names_and_a_value_as_it_is() -> None:
    """The same text ``pyvalue.sources.xbrl`` writes for the same context of a data file."""
    (line,) = web_page_lines(
        (
            _TAGGED + '<p><ix:nonFraction name="alph:TrancheDebt" contextRef="two">150'
            "</ix:nonFraction></p>"
        ).encode()
    )

    assert line.tagged[0].breakdown == (
        "alph:TrancheAxis=2030|srt:ProductOrServiceAxis=alph:CloudMember"
    )


def test_the_head_may_stand_after_the_amounts() -> None:
    """Names are written out at the end, so the place of the hidden head does not matter."""
    head, _, _ = _TAGGED.partition("<ix:header>")
    resources = "<ix:header>" + _TAGGED.partition("<ix:header>")[2]
    (line,) = web_page_lines(
        (
            head
            + '<p><ix:nonFraction name="gaap:Revenues" contextRef="product">5</ix:nonFraction></p>'
            + resources
        ).encode()
    )

    assert line.tagged[0].breakdown == "srt:ProductOrServiceAxis=us-gaap:ProductMember"


def test_a_tag_whose_prefix_the_page_does_not_declare_is_kept_as_written() -> None:
    """Nothing is guessed about a name the page does not explain."""
    (line,) = web_page_lines(
        b'<p><ix:nonFraction name="mystery:Thing" contextRef="none">9</ix:nonFraction></p>'
    )

    assert line.tagged == (TaggedAmount("mystery:Thing", None, "9"),)


def test_the_sample_report_reads_as_its_readme_says(pages_samples: Path) -> None:
    """The made-up tagged report of ``tests/fixtures/pages``, line by line."""
    lines = web_page_lines((pages_samples / "alph-20251231.htm").read_bytes())

    assert [line.text for line in lines] == [
        "ALPHA CORP",
        "CONSOLIDATED STATEMENTS OF INCOME",
        "(In millions)",
        "2025 | 2024",
        "Net sales | $1,000 | $900",
        "Cost of equipment | 400 | 380",
        "Other cost of sales (exclusive of depreciation) | 200 | 190",
        "Interest expense | (25) | (20)",
        "Gross margin | 40% | 37%",
        "The accompanying notes are an integral part of these statements.",
        "NOTE 7. DEBT",
        "Notes of the 2030 tranche of the cloud business were 150 million at the end of the year.",
    ]
    assert lines[5].tagged == (
        TaggedAmount(
            "us-gaap:CostOfGoodsAndServicesSold",
            "srt:ProductOrServiceAxis=us-gaap:ProductMember",
            "400",
        ),
    )
    # The bracket and the minus stand outside the tag: the tagged number is 25.
    assert lines[7].tagged == (TaggedAmount("us-gaap:InterestExpense", None, "25"),)
    assert lines[11].table is None
    assert lines[11].tagged[0].tag == "alph:TrancheDebt"


def test_the_sample_annual_report_of_the_old_kind_reads_without_tags(pages_samples: Path) -> None:
    """Capitals, end tags left out, a table in a table, a dash written as a number."""
    lines = web_page_lines((pages_samples / "annual-report-2015.htm").read_bytes())

    assert [line.text for line in lines] == [
        "Alpha Corp",
        "Consolidated Statements of Income",
        "Dollars in millions except per share amounts",
        "2015 | 2014",
        "Operating revenues | $800 | $760",
        "Cost of services and sales",
        "Equipment | 190 | 185",
        "Other cost of services | 350 | 340",
        "Interest expense | (41) | (36)",
        "Other income (expense) \u2013 net | \u2014 | 12",
        "Financing",
        "2016 | 100",
        "2017 | 250",
        "Debt by year | See Note 9",
        "Total debt was $1,350 at the end of 2015.",
    ]
    assert all(not line.tagged for line in lines)


# Words a cell can hold without being taken for a sign or a bracket.
_WORDS = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789,.", min_size=1, max_size=12)


@given(st.lists(st.lists(_WORDS, min_size=1, max_size=6), min_size=1, max_size=8))
def test_every_cell_of_a_row_is_in_its_line_in_order(rows: list[list[str]]) -> None:
    """Whatever a table holds, a line is its row's cells, in order, and nothing else."""
    markup = "<table>" + "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows
    )

    lines = web_page_lines((markup + "</table>").encode())

    assert [line.text for line in lines] == [CELL_SEPARATOR.join(row) for row in rows]
    assert [line.number for line in lines] == list(range(1, len(rows) + 1))
