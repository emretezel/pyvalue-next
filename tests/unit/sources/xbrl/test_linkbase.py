"""Tests for ``pyvalue.sources.xbrl.linkbase``: the sections of a report, their lines and sums.

Author: Emre Tezel
"""

from pathlib import Path

import pytest

from pyvalue.sources import SourceError
from pyvalue.sources.xbrl import Section, Sum, read_instance, read_sections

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
