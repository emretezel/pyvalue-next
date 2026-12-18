"""Tests for ``pyvalue.sources.xbrl.names``: one name per vocabulary.

Author: Emre Tezel
"""

import pytest

from pyvalue.sources.xbrl import OWN, breakdown_text, qualified, vocabulary


@pytest.mark.parametrize(
    ("namespace", "name"),
    [
        ("http://fasb.org/us-gaap/2016-01-31", "us-gaap"),
        ("http://fasb.org/us-gaap/2025", "us-gaap"),
        ("http://xbrl.us/us-gaap/2009-01-31", "us-gaap"),
        ("http://fasb.org/srt/2025", "srt"),
        ("http://xbrl.sec.gov/dei/2014-01-31", "dei"),
        ("https://xbrl.ifrs.org/taxonomy/2025-03-27/ifrs-full", "ifrs-full"),
        ("http://xbrl.ifrs.org/taxonomy/2016-03-31/ifrs-full", "ifrs-full"),
        ("http://xbrl.sec.gov/country/2023", "country"),
    ],
)
def test_a_standard_vocabulary_is_named_by_its_address(namespace: str, name: str) -> None:
    """ADR 0055: every year's address of a vocabulary gives one name."""
    assert vocabulary(namespace) == name


@pytest.mark.parametrize(
    "namespace",
    ["http://www.apple.com/20250927", "http://www.fasb.example/us-gaap/2025", "urn:alpha", ""],
)
def test_a_companys_own_vocabulary_is_not_standard(namespace: str) -> None:
    """Only the standard setters' own hosts make a standard vocabulary."""
    assert vocabulary(namespace) is None


def test_a_tag_is_written_with_the_standard_name_or_the_files_own_prefix() -> None:
    """Meta's own prefix changed from `fb` to `meta`; `us-gaap` stays whatever the file declares."""
    prefixes = {"http://fasb.org/us-gaap/2025": "gaap", "http://www.meta.example/2025": "meta"}

    assert qualified("http://fasb.org/us-gaap/2025", "Revenues", prefixes) == "us-gaap:Revenues"
    assert qualified("http://www.meta.example/2025", "Buybacks", prefixes) == "meta:Buybacks"
    assert qualified("http://www.other.example/2025", "Thing", prefixes) == f"{OWN}:Thing"


def test_a_breakdown_is_written_in_the_order_of_its_names() -> None:
    """ADR 0051, ADR 0070: a data file and a page name one part of a company one way."""
    members = [
        ("us-gaap:StatementClassOfStockAxis", "us-gaap:CommonClassAMember"),
        ("srt:Axis", "x:M"),
    ]

    assert breakdown_text(members) == (
        "srt:Axis=x:M|us-gaap:StatementClassOfStockAxis=us-gaap:CommonClassAMember"
    )
    assert breakdown_text(reversed(members)) == breakdown_text(members)


def test_no_member_is_the_company_as_a_whole() -> None:
    """A figure without a breakdown has none, not an empty one."""
    assert breakdown_text([]) is None
