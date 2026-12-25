"""Tests for ``pyvalue.sources.sec.documents``: the pages saved for one filing.

Author: Emre Tezel
"""

import zipfile
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path

import pytest

from pyvalue.sources import PageNotReadableError, SourceError
from pyvalue.sources.errors import SavedFileChangedError
from pyvalue.sources.sec import (
    Industry,
    SavedDocument,
    document_lines,
    filer_industry,
    report_documents,
    saved_documents,
)
from pyvalue.sources.sec.documents import read_document
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import Member, build_package

# Builds a small PDF of one page out of lines of text (``conftest.make_pdf``).
type MakePdf = Callable[[Sequence[str]], bytes]

_ACCESSION: str = "0001001001-26-000001"
_HEADER: str = f"{_ACCESSION}-index-headers.html"
_REPORT: str = "alph-20251231.htm"
_ANNUAL: str = "annual-report-2015.htm"
_PDF: str = "alph10k.pdf"


def _save(folder: Path, members: Sequence[Member], form: str = "10-K") -> Path:
    """Save some pages as the download saves a filing's zip."""
    filing = Filing("0000001001", "ALPHA CORP", form, date(2026, 2, 1), _ACCESSION)
    path = folder / f"{_ACCESSION}.zip"
    path.write_bytes(
        build_package(filing, date(2026, 12, 18), b"{}", members, with_statements=True)
    )
    return path


@pytest.fixture
def saved(saved_pages: Path) -> Path:
    """The sample filing, saved: the SEC's page of documents, three web pages and a PDF."""
    return saved_pages


def test_the_pages_are_listed_with_what_the_sec_says_each_is(saved: Path) -> None:
    """The SEC's page of documents gives each page its type, its place and its description."""
    documents = saved_documents(saved)

    assert [(each.name, each.type, each.description, each.sequence) for each in documents] == [
        (_REPORT, "10-K", "ALPHA CORP 2025 FORM 10-K", 1),
        (_ANNUAL, "EX-13", "ALPHA CORP ANNUAL REPORT", 2),
        ("ex31.htm", "EX-31.1", "", 3),
        (_PDF, "10-K", "UNOFFICIAL PDF OF THE FORM 10-K", 4),
    ]
    assert [each.is_pdf for each in documents] == [False, False, False, True]
    assert documents[0].size == len(read_document(saved, _REPORT))


def test_a_tagged_file_the_secs_page_lists_is_no_page(saved: Path) -> None:
    """The page of documents names the data file too; only what is saved as a page is listed."""
    assert "alph-20251231_htm.xml" not in {each.name for each in saved_documents(saved)}


def test_a_page_the_secs_page_does_not_list_comes_last_without_a_type(tmp_path: Path) -> None:
    """Nothing is guessed about a page the SEC does not describe."""
    path = _save(
        tmp_path,
        [
            Member(
                _HEADER,
                Kind.HEADER,
                b"<pre>&lt;DOCUMENT&gt;\n&lt;TYPE&gt;10-K\n&lt;SEQUENCE&gt;1\n"
                b"&lt;FILENAME&gt;b.htm\n&lt;TEXT&gt;</pre>",
            ),
            Member("a.htm", Kind.DOCUMENT, b"<p>a</p>"),
            Member("b.htm", Kind.DOCUMENT, b"<p>b</p>"),
        ],
    )

    assert saved_documents(path) == (
        SavedDocument("b.htm", "10-K", "", 1, 8),
        SavedDocument("a.htm", "", "", None, 8),
    )


def test_a_filing_saved_without_its_pages_has_none(tmp_path: Path) -> None:
    """Most filings are saved as tagged data alone (ADR 0069)."""
    path = _save(tmp_path, [Member("alph.xml", Kind.INSTANCE, b"<xbrl/>")])

    assert saved_documents(path) == ()


def _with_header(folder: Path, header: bytes) -> Path:
    """Save a filing whose only page is the SEC's page of its documents."""
    folder.mkdir(parents=True, exist_ok=True)
    return _save(folder, [Member(_HEADER, Kind.HEADER, header)])


def test_the_filers_industry_is_read_with_its_code_and_its_words(tmp_path: Path) -> None:
    """As the SEC's page writes it for a person, an ampersand written out (ADR 0139)."""
    path = _with_header(
        tmp_path,
        b"<pre>FILER:\n\n\tCOMPANY DATA:\t\n\t\tCOMPANY CONFORMED NAME:\t\t\tALPHA CORP\n"
        b"\t\tSTANDARD INDUSTRIAL CLASSIFICATION:\tCONSTRUCTION MACHINERY &amp; EQUIP [3531]\n"
        b"\t\tFISCAL YEAR END:\t\t\t1231\n</pre>",
    )

    assert filer_industry(path) == Industry("3531", "CONSTRUCTION MACHINERY & EQUIP")


def test_the_first_filers_industry_is_the_reports(tmp_path: Path) -> None:
    """A filing of several filers states one industry each; the report is the first one's."""
    path = _with_header(
        tmp_path,
        b"<pre>\t\tSTANDARD INDUSTRIAL CLASSIFICATION:\tFARM MACHINERY &amp; EQUIPMENT [3523]\n"
        b"\t\tSTANDARD INDUSTRIAL CLASSIFICATION:\tFINANCE LESSORS [6172]\n</pre>",
    )

    assert filer_industry(path) == Industry("3523", "FARM MACHINERY & EQUIPMENT")


def test_a_code_that_begins_with_a_zero_keeps_it(tmp_path: Path) -> None:
    """A code is a name, not a number: agriculture's begin with a zero."""
    path = _with_header(
        tmp_path,
        b"<pre>STANDARD INDUSTRIAL CLASSIFICATION:\tAGRICULTURAL PRODUCTION-CROPS [0100]</pre>",
    )

    assert filer_industry(path) == Industry("0100", "AGRICULTURAL PRODUCTION-CROPS")


def test_an_industry_stated_as_a_code_alone_has_no_words(tmp_path: Path) -> None:
    """The header's line for a program gives the code where the line for a person is missing."""
    alone = _with_header(
        tmp_path / "a", b"<pre>&lt;ASSIGNED-SIC&gt;6022\n&lt;IRS-NUMBER&gt;1</pre>"
    )
    no_words = _with_header(
        tmp_path / "b", b"<pre>STANDARD INDUSTRIAL CLASSIFICATION:\t[6770]\n</pre>"
    )

    assert filer_industry(alone) == Industry("6022", "")
    assert filer_industry(no_words) == Industry("6770", "")


def test_a_filing_that_states_no_industry_has_none(saved: Path, tmp_path: Path) -> None:
    """A page of documents without the line, and a filing saved without its pages."""
    tagged_alone = _save(tmp_path, [Member("alph.xml", Kind.INSTANCE, b"<xbrl/>")])

    assert filer_industry(saved) is None
    assert filer_industry(tagged_alone) is None


def test_the_report_is_the_page_filed_as_the_form_and_exhibit_13(saved: Path) -> None:
    """ADR 0070: the statements are in the form's own page, or in the annual report beside it."""
    report = report_documents(saved_documents(saved), "10-K")

    assert [each.name for each in report] == [_REPORT, _ANNUAL]


def test_a_second_copy_of_the_report_as_a_pdf_is_not_the_report(saved: Path) -> None:
    """The PDF says the same a second time; it can still be read by its name."""
    assert _PDF not in {each.name for each in report_documents(saved_documents(saved), "10-K")}


def test_a_report_filed_as_a_pdf_alone_is_that_pdf() -> None:
    """Where there is no web page of the report, the PDF is the report."""
    only = (
        SavedDocument("report.pdf", "10-Q", "", 1, 10),
        SavedDocument("ex31.htm", "EX-31.1", "", 2, 10),
    )

    assert report_documents(only, "10-Q") == (only[0],)


def test_the_form_is_matched_exactly_and_an_exhibit_13_by_its_number() -> None:
    """An amended report's page is typed as the amended form; exhibit 13 may carry a part number."""
    documents = (
        SavedDocument("a.htm", "10-K/A", "", 1, 1),
        SavedDocument("b.htm", "10-K", "", 2, 1),
        SavedDocument("c.htm", "EX-13.1", "", 3, 1),
        SavedDocument("d.htm", "EX-10.13", "", 4, 1),
        SavedDocument("e.htm", "ex-13", "", 5, 1),
    )

    assert [each.name for each in report_documents(documents, "10-K/A")] == [
        "a.htm",
        "c.htm",
        "e.htm",
    ]


def test_a_web_page_is_read_into_lines(saved: Path) -> None:
    """One page of the zip, as the reader of web pages gives it."""
    lines = document_lines(saved, _REPORT)

    assert lines[4].text == "Net sales | $1,000 | $900"
    assert lines[4].tagged[0].tag == "us-gaap:Revenues"


def test_a_pdf_is_read_into_lines(saved: Path) -> None:
    """A page whose name ends as a PDF's is read as one."""
    assert [line.text for line in document_lines(saved, _PDF)] == [
        "Alpha Corp",
        "Net sales $ 1,000 $ 900",
    ]


def test_a_pdf_whose_text_is_noise_says_so(tmp_path: Path, make_pdf: MakePdf) -> None:
    """The error names the zip and the page."""
    path = _save(tmp_path, [Member("noise.pdf", Kind.DOCUMENT, make_pdf(["\x01\x02\x01\x03\x01"]))])

    with pytest.raises(PageNotReadableError, match=r"\.zip:noise\.pdf holds no text"):
        document_lines(path, "noise.pdf")


def test_a_name_that_is_no_saved_page_is_refused(saved: Path) -> None:
    """A tagged file is not handed out as a page, and neither is a name the zip does not hold."""
    with pytest.raises(SourceError, match="no page named 'missing.htm'"):
        document_lines(saved, "missing.htm")
    with pytest.raises(SourceError, match="no page named 'manifest.json'"):
        read_document(saved, "manifest.json")


def test_a_page_changed_on_disk_stops_whoever_reads_it(saved: Path, tmp_path: Path) -> None:
    """ADR 0069: a page is checked against its checksum by its reader."""
    changed = tmp_path / "changed.zip"
    with zipfile.ZipFile(saved) as old, zipfile.ZipFile(changed, "w") as new:
        for item in old.infolist():
            body = old.read(item.filename)
            new.writestr(
                item, body.replace(b"1,000", b"9,999") if item.filename == _REPORT else body
            )

    with pytest.raises(
        SavedFileChangedError, match=f"{_REPORT} is not the file the download saved"
    ):
        document_lines(changed, _REPORT)
    # Another page of the same zip is still read: each is checked by itself.
    assert document_lines(changed, "ex31.htm")[0].text == "I, the chief executive, certify."


def test_the_secs_page_of_documents_is_checked_too(saved: Path, tmp_path: Path) -> None:
    """What says which page is the report is read with the same care as a page."""
    changed = tmp_path / "changed.zip"
    with zipfile.ZipFile(saved) as old, zipfile.ZipFile(changed, "w") as new:
        for item in old.infolist():
            body = old.read(item.filename)
            new.writestr(
                item, body.replace(b"EX-13", b"EX-99") if item.filename == _HEADER else body
            )

    with pytest.raises(SavedFileChangedError):
        saved_documents(changed)


def test_a_file_that_is_no_zip_is_refused(tmp_path: Path) -> None:
    """A broken saved filing is an error of the sources, as for the tagged files."""
    path = tmp_path / "broken.zip"
    path.write_bytes(b"not a zip")

    with pytest.raises(SourceError):
        saved_documents(path)
