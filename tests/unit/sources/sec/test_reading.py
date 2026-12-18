"""Tests for ``pyvalue.sources.sec.reading``: one saved report of the SEC.

The report is the sample of ``tests/fixtures/xbrl``, packed into a zip as the
download packs one.

Author: Emre Tezel
"""

import hashlib
import io
import zipfile
from datetime import date
from pathlib import Path

import pytest

from pyvalue.sources import SourceError
from pyvalue.sources.errors import SavedFileChangedError
from pyvalue.sources.sec import StatementKind, read_printed_report, read_saved_report
from pyvalue.sources.sec.folder import Kind
from pyvalue.sources.sec.index import Filing
from pyvalue.sources.sec.package import Member, build_package
from pyvalue.sources.sec.reading import statements
from pyvalue.sources.xbrl import Section

_FILING = Filing(
    cik="0000001001",
    company="ALPHA CORP",
    form="10-K/A",
    filed_on=date(2026, 2, 20),
    accession="0001001001-26-000003",
)
_FETCHED: date = date(2026, 12, 7)
_LISTING: bytes = b'{"directory": {"item": []}}'

# The sample's files, by the kind the download gives each.
_SAMPLE: tuple[tuple[str, Kind], ...] = (
    ("alph-20251231_htm.xml", Kind.INSTANCE),
    ("alph-20251231.xsd", Kind.SCHEMA),
    ("alph-20251231_cal.xml", Kind.CALCULATION),
    ("alph-20251231_pre.xml", Kind.PRESENTATION),
)


def _members(samples: Path) -> list[Member]:
    """Return the sample's files as members of a zip."""
    return [Member(name, kind, (samples / name).read_bytes()) for name, kind in _SAMPLE]


def _save(
    tmp_path: Path,
    members: list[Member],
    filing: Filing = _FILING,
    with_statements: bool = True,
) -> Path:
    """Write a zip as the download does, and return where it is.

    By default the zip of a report whose data file tags statements.
    """
    path = tmp_path / f"{filing.accession}.zip"
    path.write_bytes(
        build_package(filing, _FETCHED, _LISTING, members, with_statements=with_statements)
    )
    return path


def _rewritten(path: Path, name_part: str, old: bytes, new: bytes) -> None:
    """Change bytes in the files of a saved zip whose names hold a text, behind its description."""
    changed = io.BytesIO()
    with zipfile.ZipFile(path) as original, zipfile.ZipFile(changed, "w") as copy:
        for name in original.namelist():
            body = original.read(name)
            copy.writestr(name, body.replace(old, new) if name_part in name else body)
    path.write_bytes(changed.getvalue())


def test_a_saved_report_gives_its_details_its_figures_and_its_statements(
    tmp_path: Path, xbrl_samples: Path
) -> None:
    """What the load writes into `document`, and what it reads the figures from."""
    report = read_saved_report(_save(tmp_path, _members(xbrl_samples)))

    assert report is not None
    assert (report.filer, report.filing, report.form) == (
        "0000001001",
        "0001001001-26-000003",
        "10-K/A",
    )
    assert (report.filed_on, report.fetched_on) == (date(2026, 2, 20), _FETCHED)
    assert report.yearly
    assert report.address == (
        "https://www.sec.gov/Archives/edgar/data/1001/000100100126000003/alph-20251231_htm.xml"
    )
    instance = (xbrl_samples / "alph-20251231_htm.xml").read_bytes()
    assert report.checksum == hashlib.sha256(instance).hexdigest()
    assert report.named_filer == "0000001001"
    assert len(report.instance.facts) == 12
    # The parenthetical section and the note are no main statements.
    assert [(each.kind, each.section.definition) for each in report.statements] == [
        (StatementKind.INCOME, "0000002 - Statement - CONSOLIDATED STATEMENTS OF OPERATIONS"),
        (StatementKind.BALANCE_SHEET, "0000003 - Statement - CONSOLIDATED BALANCE SHEETS"),
        (StatementKind.CASH_FLOW, "0000005 - Statement - CONSOLIDATED STATEMENTS OF CASH FLOWS"),
    ]


@pytest.mark.parametrize(
    ("cover", "named"),
    [
        # Since 2019 the cover page names the filer: it wins.
        (
            '<dei:EntityCentralIndexKey contextRef="FY2025">0000002002</dei:EntityCentralIndexKey>',
            "0000002002",
        ),
        # Before, only the contexts do, as in Rio Tinto's reports of 2021 to 2023.
        ("", "0000001001"),
    ],
)
def test_the_filer_a_report_names_comes_from_its_cover_or_else_its_contexts(
    tmp_path: Path, xbrl_samples: Path, cover: str, named: str
) -> None:
    """ADR 0055: a report two companies file together is read for the one it names."""
    members = _members(xbrl_samples)
    instance = members[0].body.replace(
        b'<dei:EntityCentralIndexKey contextRef="FY2025">0000001001</dei:EntityCentralIndexKey>',
        cover.encode(),
    )
    members[0] = Member(members[0].name, members[0].kind, instance)

    report = read_saved_report(_save(tmp_path, members))

    assert report is not None
    assert report.named_filer == named


def test_a_quarterly_report_is_not_yearly(tmp_path: Path, xbrl_samples: Path) -> None:
    """ADR 0054: a 10-Q and its amendment are quarterly reports."""
    filing = Filing("0000001001", "ALPHA CORP", "10-Q/A", date(2026, 5, 1), "0001001001-26-000009")

    report = read_saved_report(_save(tmp_path, _members(xbrl_samples), filing))

    assert report is not None
    assert not report.yearly


def test_a_report_without_tagged_statements_is_left_to_the_agent(tmp_path: Path) -> None:
    """ADR 0046: its pages are saved for the agent; the reader does not read it."""
    path = _save(
        tmp_path,
        [
            Member("alph10k.htm", Kind.DOCUMENT, b"<html>The report</html>"),
            Member("alph-20251231.xsd", Kind.SCHEMA, b"<schema/>"),
        ],
        with_statements=False,
    )

    assert read_saved_report(path) is None


# The pages of a report whose statements are tagged (ADR 0069): the SEC's
# page of the filing's documents, and the report a person reads.
_PAGES: tuple[Member, ...] = (
    Member("0001001001-26-000003-index-headers.html", Kind.HEADER, b"<html>10-K/A</html>"),
    Member("alph-20251231.htm", Kind.DOCUMENT, b"<html>The report, for a person</html>"),
)


def test_a_report_saved_with_its_pages_is_read_as_one_without(
    tmp_path: Path, xbrl_samples: Path
) -> None:
    """ADR 0069: the description says the statements are tagged, whatever else the zip holds."""
    for folder in ("plain", "paged"):
        (tmp_path / folder).mkdir()
    plain = read_saved_report(_save(tmp_path / "plain", _members(xbrl_samples)))

    paged = read_saved_report(_save(tmp_path / "paged", [*_members(xbrl_samples), *_PAGES]))

    assert paged is not None
    assert paged == plain


def test_a_page_changed_since_the_download_does_not_stop_the_reading_of_the_figures(
    tmp_path: Path, xbrl_samples: Path
) -> None:
    """ADR 0069: the reader of figures opens the tagged files only; a page's reader checks it."""
    path = _save(tmp_path, [*_members_with_labels(xbrl_samples), *_PAGES])
    _rewritten(path, "alph-20251231.htm", b"for a person", b"for nobody")

    assert read_saved_report(path) is not None
    assert read_printed_report(path) is not None


def test_a_tagged_file_changed_in_a_zip_with_pages_still_stops_the_reading(
    tmp_path: Path, xbrl_samples: Path
) -> None:
    """The pages beside it change nothing for the data file."""
    path = _save(tmp_path, [*_members(xbrl_samples), *_PAGES])
    _rewritten(path, "_htm.xml", b"1000000000", b"2000000000")

    with pytest.raises(SavedFileChangedError, match="alph-20251231_htm.xml"):
        read_saved_report(path)


def test_a_file_changed_since_the_download_stops_the_reading(
    tmp_path: Path, xbrl_samples: Path
) -> None:
    """ADR 0041: a tagged file's checksum is worked out again; a difference stops the load."""
    path = _save(tmp_path, _members(xbrl_samples))
    _rewritten(path, "_htm.xml", b"1000000000", b"2000000000")

    with pytest.raises(SavedFileChangedError, match="alph-20251231_htm.xml"):
        read_saved_report(path)


def test_a_report_with_two_data_files_is_not_read(tmp_path: Path, xbrl_samples: Path) -> None:
    """Which of two data files holds the statements is not for the reader to guess."""
    members = [*_members(xbrl_samples), Member("other_htm.xml", Kind.INSTANCE, b"<xbrl/>")]

    with pytest.raises(SourceError, match="2 data files"):
        read_saved_report(_save(tmp_path, members))


def test_a_zip_that_is_not_one_is_not_read(tmp_path: Path) -> None:
    """A broken file is reported by the load, not passed over silently."""
    path = tmp_path / "broken.zip"
    path.write_bytes(b"not a zip")

    with pytest.raises(SourceError):
        read_saved_report(path)


def _section(definition: str) -> Section:
    """Return a section with nothing in it but its description."""
    return Section(f"role:{definition}", definition, frozenset(), (), ())


@pytest.mark.parametrize(
    ("title", "kind"),
    [
        ("CONSOLIDATED BALANCE SHEETS", StatementKind.BALANCE_SHEET),
        ("Consolidated Statements of Financial Position", StatementKind.BALANCE_SHEET),
        ("Statements of Condition", StatementKind.BALANCE_SHEET),
        ("CONSOLIDATED STATEMENTS OF CASH FLOWS", StatementKind.CASH_FLOW),
        ("Consolidated Statements of Operations", StatementKind.INCOME),
        ("Consolidated Statements of Earnings", StatementKind.INCOME),
        ("Consolidated Income Statement", StatementKind.INCOME),
        ("Consolidated Statements of Operations and Comprehensive Income", StatementKind.INCOME),
        (
            "Consolidated Statement of Profit or Loss and Other Comprehensive Income",
            StatementKind.INCOME,
        ),
        ("CONSOLIDATED BALANCE SHEETS (Parenthetical)", None),
        ("Consolidated Statements of Shareholders' Equity", None),
        ("Consolidated Statements of Changes in Equity", None),
        ("Consolidated Statements of Comprehensive Income", None),
    ],
)
def test_a_statement_is_told_by_its_title(title: str, kind: StatementKind | None) -> None:
    """The SEC's description, "<number> - Statement - <title>": the title says which."""
    sections = (
        _section("0000001 - Document - Cover"),
        _section("0000002 - Statement - Consolidated Statements of Operations"),
        _section(f"0000003 - Statement - {title}"),
        _section(f"0000004 - Disclosure - {title}"),
    )

    chosen = [each.kind for each in statements(sections)[1:]]

    assert chosen == ([] if kind is None else [kind])


def test_comprehensive_income_alone_is_the_income_statement_only_when_there_is_no_other() -> None:
    """224 yearly reports print their income statement under that title (docs/sec-tags.md)."""
    alone = (_section("0000002 - Statement - Consolidated Statements of Comprehensive Income"),)
    beside = (
        _section("0000002 - Statement - Consolidated Statements of Income"),
        *alone,
    )

    assert [each.kind for each in statements(alone)] == [StatementKind.INCOME]
    assert [each.section.definition for each in statements(beside)] == [
        "0000002 - Statement - Consolidated Statements of Income"
    ]


# --- A report with what its pages print (ADR 0068) --------------------------------------------


def _members_with_labels(samples: Path) -> list[Member]:
    """Return the sample's files, the label file included, as members of a zip."""
    name = "alph-20251231_lab.xml"
    return [*_members(samples), Member(name, Kind.LABEL, (samples / name).read_bytes())]


def test_a_printed_report_gives_the_report_the_order_of_its_lines_and_their_labels(
    tmp_path: Path, xbrl_samples: Path
) -> None:
    """What the agent is shown: the same report, its lines in order and in the company's words."""
    path = _save(tmp_path, _members_with_labels(xbrl_samples))

    printed = read_printed_report(path)

    assert printed is not None
    assert printed.report == read_saved_report(path)
    income = next(
        each.section for each in printed.report.statements if each.kind is StatementKind.INCOME
    )
    assert [line.tag for line in printed.outlines[income.role]][-3:] == [
        "us-gaap:Revenues",
        "us-gaap:CostOfGoodsAndServicesSold",
        "us-gaap:GrossProfit",
    ]
    assert printed.labels["us-gaap:CostOfGoodsAndServicesSold"]["label"] == "Cost of equipment"


def test_a_printed_report_without_a_label_file_has_no_labels(
    tmp_path: Path, xbrl_samples: Path
) -> None:
    """A report saved before the labels were asked for is still read."""
    printed = read_printed_report(_save(tmp_path, _members(xbrl_samples)))

    assert printed is not None
    assert printed.labels == {}
    assert printed.outlines


def test_a_filing_without_tagged_statements_is_not_read_as_a_printed_report(
    tmp_path: Path, xbrl_samples: Path
) -> None:
    """Its pages are for the agent that reads untagged reports (ADR 0046)."""
    members = [*_members_with_labels(xbrl_samples), Member("report.htm", Kind.DOCUMENT, b"<html/>")]

    assert read_printed_report(_save(tmp_path, members, with_statements=False)) is None


def test_a_changed_label_file_stops_the_reading(tmp_path: Path, xbrl_samples: Path) -> None:
    """The label file is checked against its checksum like every other file."""
    path = _save(tmp_path, _members_with_labels(xbrl_samples))
    rewritten = io.BytesIO()
    with zipfile.ZipFile(path) as old, zipfile.ZipFile(rewritten, "w") as new:
        for name in old.namelist():
            body = old.read(name)
            new.writestr(name, body + b" " if name.endswith("_lab.xml") else body)
    path.write_bytes(rewritten.getvalue())

    with pytest.raises(SavedFileChangedError, match=r"_lab\.xml is not the file"):
        read_printed_report(path)
