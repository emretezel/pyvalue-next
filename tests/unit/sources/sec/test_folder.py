"""Tests for ``pyvalue.sources.sec.folder``: which files of a filing are kept.

Author: Emre Tezel
"""

import json

import pytest

from pyvalue.sources import SourceError
from pyvalue.sources.sec.folder import (
    LISTING_NAME,
    TAGGED_KINDS,
    Kind,
    carries_statements,
    folder_address,
    is_kind,
    is_page,
    pages,
    read_listing,
    tagged_files,
)

# A filing's number, as the SEC names its own pages of the folder after it.
_ACCESSION: str = "0000016868-17-000011"


def test_the_folder_of_a_filing_has_the_secs_own_address() -> None:
    """The company's number without its zeros, the filing's without its dashes."""
    assert (
        folder_address("0000320193", "0000320193-26-000026")
        == "https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/"
    )
    assert LISTING_NAME == "index.json"


def test_the_listing_gives_the_names_of_the_files() -> None:
    """As the SEC serves it."""
    body = json.dumps(
        {
            "directory": {
                "item": [
                    {"name": "aapl-20260926_htm.xml", "size": "1634000", "type": "text.gif"},
                    {"name": "R1.htm", "size": "", "type": "text.gif"},
                    {"size": "1"},
                    "not an item",
                ],
                "name": "/Archives/edgar/data/320193/000032019326000026",
            }
        }
    ).encode()

    assert read_listing(body, "the listing") == ("aapl-20260926_htm.xml", "R1.htm")


@pytest.mark.parametrize(
    "body", [b"<html>", b"[]", b"{}", b'{"directory": {}}', b'{"directory": {"item": "x"}}']
)
def test_bytes_that_are_no_listing_are_refused(body: bytes) -> None:
    """An error page must not read as a filing without tagged data."""
    with pytest.raises(SourceError, match="the listing"):
        read_listing(body, "the listing")


def test_a_report_tagged_inside_its_page_gives_the_extracted_data_file() -> None:
    """Since about 2019: a name ending _htm.xml that cannot be foreseen."""
    names = [
        "0000320193-26-000026-index.html",
        "0000320193-26-000026-xbrl.zip",
        "0000320193-26-000026.txt",
        "aapl-20260926.htm",
        "aapl-20260926.xsd",
        "aapl-20260926_cal.xml",
        "aapl-20260926_def.xml",
        "aapl-20260926_g1.jpg",
        "aapl-20260926_htm.xml",
        "aapl-20260926_lab.xml",
        "aapl-20260926_pre.xml",
        "FilingSummary.xml",
        "Financial_Report.xlsx",
        "R1.htm",
        "report.css",
    ]

    assert tagged_files(names) == (
        ("aapl-20260926_htm.xml", Kind.INSTANCE),
        ("aapl-20260926.xsd", Kind.SCHEMA),
        ("aapl-20260926_cal.xml", Kind.CALCULATION),
        ("aapl-20260926_def.xml", Kind.DEFINITION),
        ("aapl-20260926_lab.xml", Kind.LABEL),
        ("aapl-20260926_pre.xml", Kind.PRESENTATION),
    )


def test_an_older_report_gives_the_data_file_named_like_its_schema() -> None:
    """Until about 2019 the data file was filed as such."""
    names = [
        "aapl-20160924.xml",
        "aapl-20160924.xsd",
        "aapl-20160924_cal.xml",
        "aapl-20160924_def.xml",
        "aapl-20160924_lab.xml",
        "aapl-20160924_pre.xml",
        "FilingSummary.xml",
        "R2.xml",
    ]

    chosen = tagged_files(names)

    assert chosen[0] == ("aapl-20160924.xml", Kind.INSTANCE)
    assert [kind for _, kind in chosen] == [
        Kind.INSTANCE,
        Kind.SCHEMA,
        Kind.CALCULATION,
        Kind.DEFINITION,
        Kind.LABEL,
        Kind.PRESENTATION,
    ]
    # The summary and a rendered page are named like nothing that is kept.
    assert all(name not in ("FilingSummary.xml", "R2.xml") for name, _ in chosen)


def test_a_schema_that_holds_the_companion_files_stands_alone_with_the_data_file() -> None:
    """Toyota, Berkshire Hathaway and Thomson Reuters file it so."""
    assert tagged_files(["d101983d20f_htm.xml", "tm-20260331.xsd", "d101983d20f.htm"]) == (
        ("d101983d20f_htm.xml", Kind.INSTANCE),
        ("tm-20260331.xsd", Kind.SCHEMA),
    )


def test_a_yearly_form_with_several_tagged_pages_gives_every_data_file() -> None:
    """A Canadian form can carry its statements in an exhibit of its own."""
    chosen = tagged_files(["a_40f_htm.xml", "a_ex99-2_htm.xml", "abc-20251231.xsd"])

    assert [name for name, kind in chosen if kind is Kind.INSTANCE] == [
        "a_40f_htm.xml",
        "a_ex99-2_htm.xml",
    ]


def test_a_filing_without_tagged_data_gives_nothing() -> None:
    """Canadian National's 40-F of 2017: a page, its exhibits and two images."""
    names = ["a17-3171_140f.htm", "a17-3171_1ex99d3.htm", "g31711bei001.gif", "x.txt"]

    assert tagged_files(names) == ()


def test_names_are_compared_in_lower_case_and_kept_as_they_are() -> None:
    """The SEC's own spelling is what goes into the zip."""
    assert tagged_files(["ABC-20161231.XML", "ABC-20161231.XSD", "ABC-20161231_LAB.XML"]) == (
        ("ABC-20161231.XML", Kind.INSTANCE),
        ("ABC-20161231.XSD", Kind.SCHEMA),
        ("ABC-20161231_LAB.XML", Kind.LABEL),
    )


@pytest.mark.parametrize(
    "name", ["../evil_htm.xml", "a/b_htm.xml", "with space_htm.xml", "", ".hidden_htm.xml"]
)
def test_a_name_that_is_not_plainly_a_file_name_is_passed_over(name: str) -> None:
    """A name out of a listing becomes part of an address and of a zip."""
    assert tagged_files([name, "abc.xsd"]) == (("abc.xsd", Kind.SCHEMA),)


@pytest.mark.parametrize(
    ("body", "kind"),
    [
        (b'<?xml version="1.0"?><xbrl xmlns="http://www.xbrl.org/2003/instance"/>', Kind.INSTANCE),
        (
            b'<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"><a/></xbrli:xbrl>',
            Kind.INSTANCE,
        ),
        (b'<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"/>', Kind.SCHEMA),
        (b'<link:linkbase xmlns:link="http://www.xbrl.org/2003/linkbase"/>', Kind.CALCULATION),
        (b'<linkbase xmlns="http://www.xbrl.org/2003/linkbase"/>', Kind.LABEL),
    ],
)
def test_a_file_that_starts_as_its_kind_does_is_taken(body: bytes, kind: Kind) -> None:
    """Only the first element is read, with or without a prefix."""
    assert is_kind(body, kind)


@pytest.mark.parametrize(
    ("body", "kind"),
    [
        pytest.param(b"<html><body>Too many requests</body></html>", Kind.INSTANCE, id="a page"),
        pytest.param(b"Request Rate Threshold Exceeded", Kind.INSTANCE, id="plain text"),
        pytest.param(b"", Kind.SCHEMA, id="nothing"),
        pytest.param(b"<xbrl/>", Kind.SCHEMA, id="a data file under a schema's name"),
        pytest.param(b"<schema/>", Kind.LABEL, id="a schema under a companion's name"),
        pytest.param(b"<xbrl><unclosed></xbrl>", Kind.LABEL, id="another kind, damaged"),
    ],
)
def test_a_file_that_is_not_what_its_name_says_is_told(body: bytes, kind: Kind) -> None:
    """A server in trouble answers with a page of text under any name."""
    assert not is_kind(body, kind)


def test_the_pages_of_a_folder_are_what_the_company_filed_as_text() -> None:
    """ADR 0046: the report, its exhibits and a PDF; no image and nothing the SEC makes."""
    names = [
        f"{_ACCESSION}-index-headers.html",
        f"{_ACCESSION}-index.html",
        f"{_ACCESSION}.txt",
        "a17-3171_140f.htm",
        "a17-3171_1ex99d3.htm",
        "annual-report.pdf",
        "g31711bei001.gif",
        "photo.jpg",
        "FilingSummary.xml",
        "Financial_Report.xlsx",
        "R1.htm",
        "R12.htm",
        "report.css",
        "Show.js",
    ]

    assert pages(names, _ACCESSION) == (
        (f"{_ACCESSION}-index-headers.html", Kind.HEADER),
        ("a17-3171_140f.htm", Kind.DOCUMENT),
        ("a17-3171_1ex99d3.htm", Kind.DOCUMENT),
        ("annual-report.pdf", Kind.DOCUMENT),
    )


def test_the_pages_come_in_the_order_of_their_names_after_the_secs_page_of_documents() -> None:
    """A fixed order, so two downloads of a filing build the same zip."""
    names = ["z.htm", "b.html", f"{_ACCESSION}-index-headers.html", "a.pdf", "M.HTM"]

    assert [name for name, _ in pages(names, _ACCESSION)] == [
        f"{_ACCESSION}-index-headers.html",
        "M.HTM",
        "a.pdf",
        "b.html",
        "z.htm",
    ]


def test_a_folder_without_the_secs_page_of_documents_still_gives_its_pages() -> None:
    """The page of documents is a help, not a condition."""
    assert pages(["report.htm"], _ACCESSION) == (("report.htm", Kind.DOCUMENT),)


def test_the_index_pages_of_another_filing_are_pages_like_any_other() -> None:
    """Only this filing's own two pages are the SEC's; nothing else is guessed."""
    other = "0000016868-16-000001-index.html"

    assert pages([other], _ACCESSION) == ((other, Kind.DOCUMENT),)


@pytest.mark.parametrize("name", ["R1.htm", "r2.htm", "R137.HTM"])
def test_the_secs_rendered_views_of_the_tagged_data_are_no_pages(name: str) -> None:
    """They say nothing the data file does not."""
    assert pages([name, "R1x.htm", "report.htm"], _ACCESSION) == (
        ("R1x.htm", Kind.DOCUMENT),
        ("report.htm", Kind.DOCUMENT),
    )


@pytest.mark.parametrize("name", ["../evil.htm", "a/b.htm", "with space.htm", "", ".hidden.htm"])
def test_a_page_whose_name_is_not_plainly_a_file_name_is_passed_over(name: str) -> None:
    """As for the tagged files: the name becomes part of an address and of a zip."""
    assert pages([name, "report.htm"], _ACCESSION) == (("report.htm", Kind.DOCUMENT),)


def test_the_pages_and_the_tagged_files_of_a_folder_never_overlap() -> None:
    """A file is one or the other, so a zip never holds a name twice."""
    names = [
        f"{_ACCESSION}-index-headers.html",
        "cnr-20201231.xsd",
        "tm211451d1_40f.htm",
        "tm211451d1_40f_htm.xml",
        "tm211451d1_ex99-3.htm",
    ]

    tagged = {name for name, _ in tagged_files(names)}
    kept_as_pages = {name for name, _ in pages(names, _ACCESSION)}

    assert tagged == {"cnr-20201231.xsd", "tm211451d1_40f_htm.xml"}
    assert kept_as_pages == set(names) - tagged
    assert all(kind in TAGGED_KINDS for _, kind in tagged_files(names))
    assert all(kind not in TAGGED_KINDS for _, kind in pages(names, _ACCESSION))


_COVER_FACT: bytes = (
    b'<dei:EntityRegistrantName xmlns:dei="http://xbrl.sec.gov/dei/2025" contextRef="c">'
    b"Alpha</dei:EntityRegistrantName>"
)


def _data_file(*facts: bytes) -> bytes:
    """Return a made-up data file with the given tagged figures."""
    return (
        b'<xbrl xmlns="http://www.xbrl.org/2003/instance">'
        b'<context id="c"><entity/></context>' + b"".join(facts) + b"</xbrl>"
    )


@pytest.mark.parametrize(
    "fact",
    [
        pytest.param(
            b'<us-gaap:Revenues xmlns:us-gaap="http://fasb.org/us-gaap/2025" contextRef="c">'
            b"1</us-gaap:Revenues>",
            id="US accounting rules",
        ),
        pytest.param(
            b'<us-gaap:Assets xmlns:us-gaap="http://fasb.org/us-gaap/2016-01-31" contextRef="c">'
            b"1</us-gaap:Assets>",
            id="US accounting rules, an older year",
        ),
        pytest.param(
            b'<ifrs-full:Revenue xmlns:ifrs-full="https://xbrl.ifrs.org/taxonomy/2025-03-27/'
            b'ifrs-full" contextRef="c">1</ifrs-full:Revenue>',
            id="international standards",
        ),
        pytest.param(
            b'<a:Equity xmlns:a="http://xbrl.ifrs.org/taxonomy/2017-03-09/ifrs-full" '
            b'contextRef="c">1</a:Equity>',
            id="the taxonomy under another prefix",
        ),
    ],
)
def test_a_data_file_with_one_figure_of_a_statement_carries_statements(fact: bytes) -> None:
    """ADR 0046: the taxonomy is read from the tag's namespace, not from its prefix."""
    assert carries_statements(_data_file(_COVER_FACT, fact), "the data file")


@pytest.mark.parametrize(
    "facts",
    [
        pytest.param((), id="no figure at all"),
        pytest.param((_COVER_FACT,), id="the cover page"),
        pytest.param(
            (
                _COVER_FACT,
                b'<gmab:Shares xmlns:gmab="http://www.genmab.com/20241231" contextRef="c">'
                b"1</gmab:Shares>",
            ),
            id="the cover page and tags of the company's own",
        ),
    ],
)
def test_a_data_file_with_a_cover_page_only_carries_no_statements(facts: tuple[bytes, ...]) -> None:
    """Canadian National's 40-F since 2021, Genmab's 20-F of 2025."""
    assert not carries_statements(_data_file(*facts), "the data file")


def test_a_data_file_that_was_cut_off_is_an_error() -> None:
    """It must not read as a cover page: the filing fails and is fetched again."""
    whole = _data_file(_COVER_FACT)

    with pytest.raises(SourceError, match="the data file cannot be read as a data file"):
        carries_statements(whole[: len(whole) - 10], "the data file")


@pytest.mark.parametrize(
    ("name", "body"),
    [
        ("report.htm", b"<html><body>Annual report</body></html>"),
        ("report.htm", b"Plain text under a page's name"),
        ("0000016868-17-000011-index-headers.html", b"<html><pre>&lt;SEC-HEADER&gt;</pre></html>"),
        ("annual-report.pdf", b"%PDF-1.7 ..."),
        ("ANNUAL-REPORT.PDF", b"%PDF-1.4 ..."),
    ],
)
def test_a_page_that_can_be_what_its_name_says_is_taken(name: str, body: bytes) -> None:
    """Little can be asked of a web page: companies write them in every style."""
    assert is_page(name, body)


@pytest.mark.parametrize(
    ("name", "body"),
    [
        pytest.param("report.htm", b"", id="an empty page"),
        pytest.param("annual-report.pdf", b"", id="an empty PDF"),
        pytest.param("annual-report.pdf", b"<html>Not found</html>", id="a web page as a PDF"),
    ],
)
def test_a_page_that_cannot_be_what_its_name_says_is_told(name: str, body: bytes) -> None:
    """An empty answer, or a web page under the name of a PDF."""
    assert not is_page(name, body)
