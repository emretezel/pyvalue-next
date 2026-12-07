"""Tests for ``pyvalue.universe.filing.ishares``: the adapter for iShares' funds (ADR 0044).

Author: Emre Tezel
"""

from pathlib import Path

import pytest

from pyvalue.identifiers import is_valid_sedol
from pyvalue.universe import FUNDS, FiledLine, HoldingLine, UniverseError, ishares_holdings
from pyvalue.universe.filing.ishares import check_identifier_meaning, sedol_of
from pyvalue.universe.filing.pinned import read_pinned_filing

# A made-up SEDOL with a correct check digit, and the CUSIP of a US line.
_SEDOL: str = "B000010"
_CUSIP: str = "00000A001"


def _filed(
    number: int = 1,
    *,
    other_identifier: str | None = _SEDOL,
    currency: str = "GBP",
    category: str = "EC",
) -> FiledLine:
    """Build a filed line: a share held in pounds with a SEDOL unless stated otherwise."""
    return FiledLine(
        number=number,
        issuer_name="DELTA PLC",
        title="DELTA PLC",
        lei="549300DELTA000000010",
        isin="GB00000D0016",
        cusip=None,
        category=category,
        category_label="UNITS" if category == "OTHER" else None,
        other_identifier=other_identifier,
        currency=currency,
    )


# --- The SEDOL of a line ------------------------------------------------------------------------


def test_a_valid_sedol_in_the_internal_identifier_is_the_lines_sedol() -> None:
    """On a line that is not a US one, iShares files the SEDOL there."""
    assert sedol_of(_filed()) == _SEDOL


@pytest.mark.parametrize(
    "identifier",
    [
        pytest.param(None, id="no identifier"),
        pytest.param(_CUSIP, id="the CUSIP repeated, as on a US line"),
        pytest.param("B000011", id="seven characters with a wrong check digit"),
        pytest.param("GAMMA-CVR", id="the filer's own code"),
        pytest.param("USD", id="a currency balance"),
        pytest.param("b000010", id="lower case"),
    ],
)
def test_anything_else_is_no_sedol(identifier: str | None) -> None:
    """The value is kept only when it is a SEDOL, check digit included."""
    assert sedol_of(_filed(other_identifier=identifier)) is None


def test_a_dollar_line_with_a_sedol_keeps_it() -> None:
    """A few lines held in dollars trade outside the US and do carry one."""
    assert sedol_of(_filed(currency="USD")) == _SEDOL


# --- The guard ----------------------------------------------------------------------------------


def test_a_filing_whose_lines_all_carry_a_sedol_passes() -> None:
    """The filings of 2026: every share line not in dollars carries one."""
    check_identifier_meaning("URTH", [_filed(number) for number in range(1, 51)])


def test_one_line_in_fifty_without_a_sedol_is_let_through() -> None:
    """A single slip of the filer does not stop the load: 49 of 50 is 98 in a hundred."""
    lines = [_filed(number) for number in range(1, 50)] + [_filed(50, other_identifier="X1")]

    check_identifier_meaning("URTH", lines)


def test_two_lines_in_fifty_without_a_sedol_stop_the_load() -> None:
    """Below 98 in a hundred the field can no longer be taken for a SEDOL."""
    lines = [_filed(number) for number in range(1, 49)] + [
        _filed(49, other_identifier="X1"),
        _filed(50, other_identifier=None),
    ]

    with pytest.raises(
        UniverseError,
        match="URTH: only 48 of 50 share lines not held in US dollars carry a valid SEDOL",
    ):
        check_identifier_meaning("URTH", lines)


def test_a_filing_whose_internal_identifiers_are_not_sedols_stops_the_load() -> None:
    """What the guard is for: iShares putting something else into the field."""
    lines = [_filed(number, other_identifier=f"ID{number:05d}") for number in range(1, 31)]

    with pytest.raises(UniverseError, match="may no longer be a SEDOL"):
        check_identifier_meaning("URTH", lines)


def test_lines_in_dollars_and_lines_that_are_not_shares_are_not_asked() -> None:
    """A US line repeats its CUSIP, and a derivative or a balance has no SEDOL to give.

    Here the one line the guard looks at has a SEDOL; forty others have none.
    """
    lines = (
        [_filed(1)]
        + [_filed(n, other_identifier=_CUSIP, currency="USD") for n in range(2, 22)]
        + [_filed(n, other_identifier="FUT", category="DE") for n in range(22, 32)]
        + [_filed(n, other_identifier="EUR", category="OTHER") for n in range(32, 42)]
    )

    check_identifier_meaning("URTH", lines)


def test_a_filing_without_a_line_to_ask_passes() -> None:
    """A fund of US shares alone has nothing the guard could judge."""
    check_identifier_meaning("URTH", [_filed(other_identifier=_CUSIP, currency="USD")])
    check_identifier_meaning("URTH", [])


# --- The adapter --------------------------------------------------------------------------------


def test_a_filed_line_becomes_a_common_line_with_its_sedol() -> None:
    """Everything the filing states is handed on; the identifier becomes the SEDOL."""
    (fund,) = FUNDS

    holdings = ishares_holdings(fund, [_filed(7)])

    assert holdings.fund is fund
    assert holdings.lines == (
        HoldingLine(
            number=7,
            issuer_name="DELTA PLC",
            title="DELTA PLC",
            lei="549300DELTA000000010",
            isin="GB00000D0016",
            cusip=None,
            category="EC",
            category_label=None,
            currency="GBP",
            sedol=_SEDOL,
        ),
    )


def test_the_adapter_runs_the_guard() -> None:
    """A filing the guard refuses gives no holdings at all."""
    (fund,) = FUNDS
    lines = [_filed(number, other_identifier=None) for number in range(1, 11)]

    with pytest.raises(UniverseError, match="URTH: only 0 of 10 share lines"):
        ishares_holdings(fund, lines)


def test_the_sample_filing_is_read_line_for_line(filings_dir: Path) -> None:
    """One common line per filed line, in order; a SEDOL where the sample carries one."""
    (fund,) = FUNDS
    filed = read_pinned_filing(filings_dir / fund.filing_file_name, fund)

    holdings = ishares_holdings(fund, filed)

    assert [line.number for line in holdings.lines] == list(range(1, 32))
    with_sedol = {line.number: line.sedol for line in holdings.lines if line.sedol is not None}
    assert with_sedol == {
        8: "B000010",
        9: "B000021",
        11: "B000032",
        15: "B000043",
        16: "B000054",
        17: "B000065",
        18: "B000076",
        19: "B000087",
        20: "B000098",
        21: "B000106",
        22: "B000117",
        # The label of this line is spelled INTERNAL, as on four real lines.
        24: "B000128",
        26: "B000139",
        27: "B000140",
        # A line held in dollars that carries a SEDOL.
        31: "B000151",
    }
    assert all(is_valid_sedol(sedol) for sedol in with_sedol.values())
    # The future on line 6 names its underlying by a SEDOL further down. That
    # one is not the line's own.
    assert holdings.lines[5].sedol is None
