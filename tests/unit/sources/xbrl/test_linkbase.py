"""Tests for ``pyvalue.sources.xbrl.linkbase``: the sections of a report, their lines and sums.

Author: Emre Tezel
"""

from pathlib import Path

import pytest

from pyvalue.sources import SourceError
from pyvalue.sources.xbrl import (
    STANDARD_LABEL,
    PrintedLine,
    Section,
    Sum,
    read_instance,
    read_labels,
    read_outlines,
    read_sections,
)

_OPERATIONS: str = "http://www.alpha.example/role/Operations"
_BALANCE: str = "http://www.alpha.example/role/Balance"


@pytest.fixture
def sections(xbrl_samples: Path) -> dict[str, Section]:
    """Return the sample report's sections, by their address."""
    instance = read_instance((xbrl_samples / "alph-20251231_htm.xml").read_bytes(), "instance")
    read = read_sections(
        [("alph-20251231.xsd", (xbrl_samples / "alph-20251231.xsd").read_bytes())],
        [
            (name, (xbrl_samples / name).read_bytes())
            for name in ("alph-20251231_pre.xml", "alph-20251231_cal.xml")
        ],
        instance.prefixes,
    )
    return {section.role: section for section in read}


def test_each_section_has_its_description_in_the_order_of_the_report(
    sections: dict[str, Section],
) -> None:
    """The description is the schema's, with its spaces put in order."""
    assert [section.definition for section in sections.values()] == [
        "0000002 - Statement - CONSOLIDATED STATEMENTS OF OPERATIONS",
        "0000003 - Statement - CONSOLIDATED BALANCE SHEETS",
        "0000004 - Statement - CONSOLIDATED BALANCE SHEETS (Parenthetical)",
        "0000005 - Statement - CONSOLIDATED STATEMENTS OF CASH FLOWS",
        "0000010 - Disclosure - Revenue",
    ]


def test_a_section_shows_its_lines_and_the_breakdowns_it_shows(
    sections: dict[str, Section],
) -> None:
    """Lines, headings, the breakdown and its members, written as the instance's tags are."""
    assert sections[_OPERATIONS].lines == {
        "us-gaap:IncomeStatementAbstract",
        "us-gaap:StatementTable",
        "srt:ProductOrServiceAxis",
        "srt:ProductsAndServicesDomain",
        "us-gaap:ProductMember",
        "us-gaap:ServiceMember",
        "us-gaap:StatementLineItems",
        "us-gaap:Revenues",
        "us-gaap:CostOfGoodsAndServicesSold",
        "us-gaap:GrossProfit",
    }
    assert ("srt:ProductsAndServicesDomain", "us-gaap:ProductMember") in sections[_OPERATIONS].tree


def test_a_companys_own_tag_is_found_in_its_schema_and_written_with_its_prefix(
    sections: dict[str, Section],
) -> None:
    """The same name the instance gives the figure, so the two can be matched."""
    (cash_flows,) = [each for each in sections.values() if "CASH FLOWS" in each.definition]
    assert "alph:PurchaseOfEquipmentAndSoftware" in cash_flows.lines


def test_the_sums_are_read_with_their_weights_in_both_versions(
    sections: dict[str, Section],
) -> None:
    """Version 1.0 weights written `1.0` and `-1.0`; version 1.1 of the calculation files."""
    assert sections[_OPERATIONS].sums == (
        Sum("us-gaap:GrossProfit", "us-gaap:Revenues", 1),
        Sum("us-gaap:GrossProfit", "us-gaap:CostOfGoodsAndServicesSold", -1),
    )
    assert sections[_BALANCE].sums == (
        Sum("us-gaap:Assets", "us-gaap:CashAndCashEquivalentsAtCarryingValue", 1),
    )


_EMBEDDED: bytes = b"""<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:link="http://www.xbrl.org/2003/linkbase" xmlns:xlink="http://www.w3.org/1999/xlink"
    targetNamespace="http://www.beta.example/2016">
  <xs:annotation><xs:appinfo>
    <link:roleType roleURI="http://www.beta.example/role/Income" id="Income">
      <link:definition>0002 - Statement - Statement of Income</link:definition>
    </link:roleType>
    <link:linkbase>
      <link:presentationLink xlink:type="extended" xlink:role="http://www.beta.example/role/Income">
        <link:loc xlink:type="locator" xlink:label="A"
            xlink:href="http://xbrl.fasb.org/us-gaap/2016/elts/us-gaap-2016-01-31.xsd#us-gaap_IncomeStatementAbstract"/>
        <link:loc xlink:type="locator" xlink:label="B" xlink:href="beta-2016.xsd#beta_Royalties"/>
        <link:presentationArc xlink:type="arc" xlink:from="A" xlink:to="B"
            xlink:arcrole="http://www.xbrl.org/2003/arcrole/parent-child"/>
      </link:presentationLink>
    </link:linkbase>
  </xs:appinfo></xs:annotation>
  <xs:element id="beta_Royalties" name="Royalties"/>
</xs:schema>"""


def test_companion_files_kept_inside_the_schema_are_read_too() -> None:
    """Some older reports put their presentation inside the schema; a company's tag by its id."""
    (section,) = read_sections(
        [("beta-2016.xsd", _EMBEDDED)], [], {"http://www.beta.example/2016": "beta"}
    )

    assert section.definition == "0002 - Statement - Statement of Income"
    assert section.lines == {"us-gaap:IncomeStatementAbstract", "beta:Royalties"}
    assert section.sums == ()


def test_a_companion_file_that_is_not_xml_is_refused() -> None:
    """The message names the file."""
    with pytest.raises(SourceError, match="broken_pre.xml"):
        read_sections([], [("broken_pre.xml", b"<link:linkbase")], {})


# --- The order of a section's lines, and their labels (ADR 0068) ------------------------------

_HEAD: bytes = (
    b'<link:linkbase xmlns:link="http://www.xbrl.org/2003/linkbase" '
    b'xmlns:xlink="http://www.w3.org/1999/xlink">'
)
_US: bytes = b"https://xbrl.fasb.org/us-gaap/2025/elts/us-gaap-2025.xsd#us-gaap_"
_CHILD: bytes = b'xlink:arcrole="http://www.xbrl.org/2003/arcrole/parent-child"'


def _locator(name: bytes) -> bytes:
    """Return a locator of a US tag, named after the tag."""
    return b'<link:loc xlink:label="' + name + b'" xlink:href="' + _US + name + b'"/>'


def _outlines(xbrl_samples: Path) -> dict[str, tuple[PrintedLine, ...]]:
    """Return the sample report's sections as printed, by their address."""
    instance = read_instance((xbrl_samples / "alph-20251231_htm.xml").read_bytes(), "instance")
    return read_outlines(
        [("alph-20251231.xsd", (xbrl_samples / "alph-20251231.xsd").read_bytes())],
        [("alph-20251231_pre.xml", (xbrl_samples / "alph-20251231_pre.xml").read_bytes())],
        instance.prefixes,
    )


def test_a_section_is_printed_from_its_top_down_each_line_under_its_parent(
    xbrl_samples: Path,
) -> None:
    """The income statement: the heading, the breakdown with its members, then the lines."""
    printed = _outlines(xbrl_samples)[_OPERATIONS]

    assert [(line.tag, line.depth) for line in printed] == [
        ("us-gaap:IncomeStatementAbstract", 0),
        ("us-gaap:StatementTable", 1),
        ("srt:ProductOrServiceAxis", 2),
        ("srt:ProductsAndServicesDomain", 3),
        ("us-gaap:ProductMember", 4),
        ("us-gaap:ServiceMember", 4),
        ("us-gaap:StatementLineItems", 2),
        ("us-gaap:Revenues", 3),
        ("us-gaap:CostOfGoodsAndServicesSold", 3),
        ("us-gaap:GrossProfit", 3),
    ]


def test_a_line_says_which_label_the_report_asks_for_at_its_place(xbrl_samples: Path) -> None:
    """A total's own label, and a line the statement shows with the reverse sign."""
    printed = _outlines(xbrl_samples)

    labels = {line.tag: line.label for line in printed[_OPERATIONS]}
    assert labels["us-gaap:GrossProfit"] == "totalLabel"
    assert labels["us-gaap:Revenues"] is None
    cash_flows = printed["http://www.alpha.example/role/CashFlows"]
    assert cash_flows[-1] == PrintedLine("alph:PurchaseOfEquipmentAndSoftware", 1, "negatedLabel")


def test_lines_are_printed_in_the_order_the_links_give_not_the_order_of_the_file() -> None:
    """A file may list a total before its parts; the place each link states decides."""
    body = (
        _HEAD
        + b'<link:presentationLink xlink:role="http://x/role/A">'
        + _locator(b"Top")
        + _locator(b"Total")
        + _locator(b"Part")
        + b'<link:presentationArc xlink:from="Top" xlink:to="Total" order="2.0" '
        + _CHILD
        + b"/>"
        + b'<link:presentationArc xlink:from="Top" xlink:to="Part" order="1.0" '
        + _CHILD
        + b"/>"
        + b"</link:presentationLink></link:linkbase>"
    )

    printed = read_outlines([], [("pre.xml", body)], {})

    assert [line.tag for line in printed["http://x/role/A"]] == [
        "us-gaap:Top",
        "us-gaap:Part",
        "us-gaap:Total",
    ]


def test_links_that_run_in_a_circle_do_not_stop_the_reading() -> None:
    """A line is never put under itself."""
    body = (
        _HEAD
        + b'<link:presentationLink xlink:role="http://x/role/A">'
        + _locator(b"Top")
        + _locator(b"One")
        + _locator(b"Two")
        + b'<link:presentationArc xlink:from="Top" xlink:to="One" '
        + _CHILD
        + b"/>"
        + b'<link:presentationArc xlink:from="One" xlink:to="Two" '
        + _CHILD
        + b"/>"
        + b'<link:presentationArc xlink:from="Two" xlink:to="One" '
        + _CHILD
        + b"/>"
        + b"</link:presentationLink></link:linkbase>"
    )

    printed = read_outlines([], [("pre.xml", body)], {})

    assert [(line.tag, line.depth) for line in printed["http://x/role/A"]] == [
        ("us-gaap:Top", 0),
        ("us-gaap:One", 1),
        ("us-gaap:Two", 2),
    ]


def _labels(xbrl_samples: Path) -> dict[str, dict[str, str]]:
    """Return the sample report's labels."""
    instance = read_instance((xbrl_samples / "alph-20251231_htm.xml").read_bytes(), "instance")
    return read_labels(
        [("alph-20251231.xsd", (xbrl_samples / "alph-20251231.xsd").read_bytes())],
        [("alph-20251231_lab.xml", (xbrl_samples / "alph-20251231_lab.xml").read_bytes())],
        instance.prefixes,
    )


def test_a_tag_has_the_words_the_company_prints_by_kind_of_label(xbrl_samples: Path) -> None:
    """The ordinary label with its spaces put in order, and a shorter one beside it."""
    labels = _labels(xbrl_samples)

    assert labels["us-gaap:Revenues"] == {STANDARD_LABEL: "Net sales", "terseLabel": "Sales"}
    assert labels["us-gaap:GrossProfit"]["totalLabel"] == "Total gross margin"


def test_a_label_can_say_something_else_than_its_tag(xbrl_samples: Path) -> None:
    """AT&T tags its cost of equipment as the cost of revenue: only the label tells."""
    assert _labels(xbrl_samples)["us-gaap:CostOfGoodsAndServicesSold"] == {
        STANDARD_LABEL: "Cost of equipment"
    }


def test_the_long_explanation_of_a_tag_and_a_label_in_another_language_are_left_out(
    xbrl_samples: Path,
) -> None:
    """Neither is what the statement prints."""
    revenue = _labels(xbrl_samples)["us-gaap:Revenues"]

    assert "documentation" not in revenue
    assert "Chiffre d'affaires" not in revenue.values()


def test_a_companys_own_tag_has_its_label_under_the_tag_as_the_instance_writes_it(
    xbrl_samples: Path,
) -> None:
    """The label file points at the company's schema; the tag is written with its prefix."""
    assert _labels(xbrl_samples)["alph:PurchaseOfEquipmentAndSoftware"] == {
        STANDARD_LABEL: "Purchases of equipment and software",
        "negatedLabel": "Purchases of equipment and software",
    }


def test_labels_kept_inside_a_schema_are_read_too() -> None:
    """A company may put its companion files inside its schema."""
    schema = (
        b'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" '
        b'xmlns:link="http://www.xbrl.org/2003/linkbase" '
        b'xmlns:xlink="http://www.w3.org/1999/xlink" targetNamespace="http://x/own">'
        b"<xs:annotation><xs:appinfo><link:linkbase><link:labelLink>"
        + _locator(b"Assets")
        + b'<link:label xlink:label="l" xlink:role="http://www.xbrl.org/2003/role/label">'
        b"Total assets</link:label>"
        b'<link:labelArc xlink:from="Assets" xlink:to="l"/>'
        b"</link:labelLink></link:linkbase></xs:appinfo></xs:annotation></xs:schema>"
    )

    assert read_labels([("own.xsd", schema)], [], {}) == {
        "us-gaap:Assets": {STANDARD_LABEL: "Total assets"}
    }


def test_an_outline_or_a_label_file_that_is_not_xml_is_refused() -> None:
    """The error names the file."""
    with pytest.raises(SourceError, match=r"pre\.xml cannot be read as XML"):
        read_outlines([], [("pre.xml", b"<not closed")], {})
    with pytest.raises(SourceError, match=r"lab\.xml cannot be read as XML"):
        read_labels([], [("lab.xml", b"<not closed")], {})
