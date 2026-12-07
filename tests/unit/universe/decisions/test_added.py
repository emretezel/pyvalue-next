"""Tests for ``pyvalue.universe.decisions.added``: reading the hand-kept list (ADR 0039, ADR 0044).

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path

import pytest

from pyvalue.identifiers import is_valid_isin, is_valid_lei
from pyvalue.universe import Addition, UniverseError
from pyvalue.universe.decisions.added import packaged_additions, read_additions
from pyvalue.universe.decisions.excluded import packaged_exclusions
from pyvalue.universe.decisions.lei import packaged_lei_decisions
from pyvalue.universe.decisions.name import packaged_name_decisions
from pyvalue.universe.decisions.ordinary_share import packaged_ordinary_shares

_HEADER: str = "isin,name,lei,decided_on,evidence\n"
_LEI: str = "549300PI000000000010"
_GOOD_ROW: str = f"KR70000P0005,Pi Semiconductor Inc,{_LEI},2026-12-06,The author follows it\n"


def _write(tmp_path: Path, text: str) -> Path:
    """Write a hand-kept list into the temporary folder and return its path."""
    path = tmp_path / "added.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_a_file_is_read_row_by_row(nport_samples: Path) -> None:
    """The sample file that goes with the sample filing."""
    additions = read_additions(nport_samples / "decisions" / "added.csv")

    assert additions == (
        Addition(
            isin="KR70000P0005",
            name="Pi Semiconductor Inc",
            lei=_LEI,
            decided_on=date(2026, 12, 6),
            evidence="Made up: a company the author follows and the sample fund does not hold",
        ),
    )


def test_a_file_with_only_the_header_adds_nothing(tmp_path: Path) -> None:
    """Before the first decision, the file is its header."""
    assert read_additions(_write(tmp_path, _HEADER)) == ()


def test_an_empty_identifier_means_the_company_has_none(tmp_path: Path) -> None:
    """Many companies have no legal-entity identifier; the cell is then left empty."""
    path = _write(tmp_path, _HEADER + "KR70000P0005,Pi Semiconductor Inc,,2026-12-06,Why\n")

    (addition,) = read_additions(path)

    assert addition.lei is None


@pytest.mark.parametrize(
    ("content", "message"),
    [
        pytest.param("", "the first row must be isin,name,lei,decided_on,evidence", id="empty"),
        pytest.param(_GOOD_ROW, "the first row must be", id="no header"),
        pytest.param(
            "isin,company,decided_on,evidence\n",
            "the first row must be isin,name,lei,decided_on,evidence",
            id="the header of the exclusions file",
        ),
        pytest.param(
            _HEADER + "KR70000P0005,Pi Semiconductor Inc,2026-12-06,Why\n",
            "row 2 has 4 cells where 5 are expected",
            id="a cell missing",
        ),
        pytest.param(
            _HEADER + f"KR70000P0006,Pi Semiconductor Inc,{_LEI},2026-12-06,Why\n",
            "row 2: 'KR70000P0006' is not a valid ISIN",
            id="ISIN with a wrong check digit",
        ),
        pytest.param(
            _HEADER + f"KR70000P0005,,{_LEI},2026-12-06,Why\n",
            "row 2: the name must not be empty and must not carry stray spaces, got ''",
            id="no name",
        ),
        pytest.param(
            _HEADER + f"KR70000P0005,Pi  Semiconductor Inc,{_LEI},2026-12-06,Why\n",
            "row 2: the name must not be empty and must not carry stray spaces",
            id="two spaces inside the name",
        ),
        pytest.param(
            _HEADER + f"KR70000P0005, Pi Semiconductor Inc,{_LEI},2026-12-06,Why\n",
            "row 2: the name must not be empty and must not carry stray spaces",
            id="a padded name",
        ),
        pytest.param(
            _HEADER + "KR70000P0005,Pi Semiconductor Inc,549300PI000000000011,2026-12-06,Why\n",
            "row 2: '549300PI000000000011' is not a valid legal-entity identifier",
            id="identifier with wrong check digits",
        ),
        pytest.param(
            _HEADER + "KR70000P0005,Pi Semiconductor Inc,N/A,2026-12-06,Why\n",
            "row 2: 'N/A' is not a valid legal-entity identifier",
            id="a placeholder for the identifier",
        ),
        pytest.param(
            _HEADER + "KR70000P0005,Pi Semiconductor Inc, ,2026-12-06,Why\n",
            "row 2: ' ' is not a valid legal-entity identifier",
            id="a blank identifier cell",
        ),
        pytest.param(
            _HEADER + f"KR70000P0005,Pi Semiconductor Inc,{_LEI},2026-12-06, \n",
            "row 2: the evidence must be filled in",
            id="blank evidence",
        ),
        pytest.param(
            _HEADER + f"KR70000P0005,Pi Semiconductor Inc,{_LEI},6 December 2026,Why\n",
            "row 2: '6 December 2026' is not a date",
            id="a date in words",
        ),
        pytest.param(
            _HEADER + _GOOD_ROW + f"KR70000P0005,Pi Semiconductor Inc,{_LEI},2026-12-07,Why\n",
            "row 3: KR70000P0005 was already decided in row 2",
            id="the same security twice",
        ),
    ],
)
def test_a_bad_file_is_refused_with_the_row_that_is_wrong(
    tmp_path: Path, content: str, message: str
) -> None:
    """A file has no constraints, so the reader is the check."""
    path = _write(tmp_path, content)

    with pytest.raises(UniverseError, match=message) as raised:
        read_additions(path)

    assert str(path) in str(raised.value)


def test_a_missing_file_is_refused(tmp_path: Path) -> None:
    """A path that does not exist is reported in pyvalue's own words."""
    with pytest.raises(UniverseError, match="cannot read the decisions file"):
        read_additions(tmp_path / "absent.csv")


def test_the_list_shipped_with_the_package_is_valid() -> None:
    """The real file is read with the same checks on every test run."""
    additions = packaged_additions()

    assert all(is_valid_isin(addition.isin) for addition in additions)
    assert all(addition.lei is None or is_valid_lei(addition.lei) for addition in additions)
    assert len({addition.isin for addition in additions}) == len(additions)


def test_the_shipped_list_does_not_contradict_the_other_shipped_files() -> None:
    """ADR 0044: what the load would refuse, found before anyone runs it.

    A security that is added is not also kept out, is not a receipt that is
    read as its ordinary share, and has no identifier or name decision: the
    list states both itself.
    """
    added = {addition.isin for addition in packaged_additions()}
    excluded = {exclusion.isin for exclusion in packaged_exclusions()}
    receipts = {decision.isin for decision in packaged_ordinary_shares()}
    decided = {decision.isin for decision in packaged_lei_decisions()} | {
        decision.isin for decision in packaged_name_decisions()
    }

    assert not added & excluded
    assert not added & receipts
    assert not added & decided
