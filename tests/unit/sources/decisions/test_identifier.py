"""Tests for ``pyvalue.sources.decisions.identifier``: the file for what code cannot find.

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.sources import (
    IdentifierDecision,
    SourceError,
    packaged_identifier_decisions,
    read_identifier_decisions,
)

_HEADER: str = "isin,company,source,identifier,decided_on,evidence\n"


def _file(tmp_path: Path, *rows: str) -> Path:
    """Write a decisions file with the header and the given rows."""
    path = tmp_path / "identifier.csv"
    path.write_text(_HEADER + "".join(f"{row}\n" for row in rows), encoding="utf-8")
    return path


def test_a_row_is_read_as_a_decision(tmp_path: Path) -> None:
    """The security, the source and the source's own identifier for the company."""
    path = _file(
        tmp_path,
        'US00000H0017,Eta Holdings Ltd,SEC,0000001007,2026-12-06,"Made up: the SEC\'s page"',
    )

    assert read_identifier_decisions(path) == (
        IdentifierDecision(
            isin="US00000H0017",
            company="Eta Holdings Ltd",
            source="SEC",
            identifier="0000001007",
            decided_on=date(2026, 12, 6),
            evidence="Made up: the SEC's page",
        ),
    )


def test_the_file_shipped_with_the_package_reads(tmp_path: Path) -> None:
    """Whatever rows it holds, each is a valid decision for a known source."""
    for decision in packaged_identifier_decisions():
        assert decision.source == "SEC"
        assert len(decision.identifier) == 10


@pytest.mark.parametrize(
    ("row", "message"),
    [
        pytest.param(
            "US00000H0018,Eta,SEC,0000001007,2026-12-06,Why", "not a valid ISIN", id="check digit"
        ),
        pytest.param(
            "US00000H0017,Eta,EDGAR,0000001007,2026-12-06,Why", "is not a source", id="source"
        ),
        pytest.param(
            "US00000H0017,Eta,SEC,1007,2026-12-06,Why",
            "is not an identifier of SEC",
            id="not ten digits",
        ),
        pytest.param(
            "US00000H0017,Eta,SEC,000000100X,2026-12-06,Why",
            "is not an identifier of SEC",
            id="a letter",
        ),
        pytest.param(
            "US00000H0017,,SEC,0000001007,2026-12-06,Why", "must both be filled in", id="company"
        ),
        pytest.param(
            "US00000H0017,Eta,SEC,0000001007,2026-12-06, ", "must both be filled in", id="evidence"
        ),
        pytest.param(
            "US00000H0017,Eta,SEC,0000001007,06/12/2026,Why", "is not a date", id="the day"
        ),
    ],
)
def test_an_invalid_row_is_refused_with_its_place(tmp_path: Path, row: str, message: str) -> None:
    """A file has no constraints of its own, so every row is checked."""
    with pytest.raises(SourceError, match=message) as raised:
        read_identifier_decisions(_file(tmp_path, row))

    assert "row 2" in str(raised.value)


def test_a_security_is_decided_once(tmp_path: Path) -> None:
    """ADR 0045: one row per security, until a security first needs two."""
    path = _file(
        tmp_path,
        "US00000H0017,Eta,SEC,0000001007,2026-12-06,Why",
        "US00000H0017,Eta,SEC,0000001008,2026-12-06,Why",
    )

    with pytest.raises(SourceError, match="was already decided in row 2"):
        read_identifier_decisions(path)


def test_a_wrong_header_is_refused(tmp_path: Path) -> None:
    """The columns are fixed."""
    path = tmp_path / "identifier.csv"
    path.write_text("isin,source,identifier\n", encoding="utf-8")

    with pytest.raises(SourceError, match="the first row must be"):
        read_identifier_decisions(path)
