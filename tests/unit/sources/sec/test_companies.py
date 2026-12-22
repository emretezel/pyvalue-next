"""Tests for ``pyvalue.sources.sec.companies``: finding a company at the SEC.

Author: Emre Tezel
"""

import json
from datetime import date

import pytest

from pyvalue.sources import IdentifierDecision, SourceError
from pyvalue.sources.sec.companies import (
    Finding,
    FoundBy,
    Security,
    find_companies,
    is_us_company,
    isins_by_number,
    normal_ticker,
    read_ticker_list,
    report_of_a_us_company,
)
from pyvalue.sources.sec.index import Filing

_ALPHA = Security(isin="US00000A0001", company_id=1, company="Alpha Corp")
_BETA = Security(isin="US00000B0002", company_id=2, company="Beta Plc")

# The SEC's numbers under each ticker, as `read_ticker_list` returns them.
_LIST = {
    "ALPH": frozenset({"0000001001"}),
    "BETA": frozenset({"0000001002"}),
    "BETB": frozenset({"0000001009"}),
}


def _decision(isin: str, identifier: str, source: str = "SEC") -> IdentifierDecision:
    """Return a made-up decision row."""
    return IdentifierDecision(
        isin=isin,
        company="Made up",
        source=source,
        identifier=identifier,
        decided_on=date(2026, 12, 6),
        evidence="Made up for a test",
    )


def test_the_tickers_of_both_lists_are_written_one_way() -> None:
    """OpenFIGI writes a class of share as BRK/B, the SEC as BRK-B."""
    assert normal_ticker("BRK/B") == normal_ticker("BRK-B") == normal_ticker(" brk.b ") == "BRK-B"
    assert normal_ticker("AAPL") == "AAPL"


def test_the_secs_list_gives_the_numbers_under_each_ticker() -> None:
    """The number is an integer in the list and ten digits everywhere else."""
    body = json.dumps(
        {
            "0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
            "1": {"cik_str": 1067983, "ticker": "BRK-B", "title": "BERKSHIRE HATHAWAY INC"},
            "2": {"cik_str": "1067983", "ticker": "BRK-A", "title": "BERKSHIRE HATHAWAY INC"},
            "3": {"cik_str": 1, "ticker": "", "title": "No ticker"},
            "4": {"cik_str": None, "ticker": "NONE", "title": "No number"},
            "5": "not an entry",
        }
    ).encode()

    assert read_ticker_list(body, "the list") == {
        "AAPL": frozenset({"0000320193"}),
        "BRK-B": frozenset({"0001067983"}),
        "BRK-A": frozenset({"0001067983"}),
    }


@pytest.mark.parametrize("body", [b"not json", b"[]", b"{}", b'{"0": {"title": "x"}}'])
def test_bytes_that_are_not_the_list_are_refused(body: bytes) -> None:
    """With an empty list no company would be found, and nothing would say why."""
    with pytest.raises(SourceError, match="the list"):
        read_ticker_list(body, "the list")


def test_a_security_is_found_through_its_ticker() -> None:
    """ISIN to ticker to number, and the number files a yearly report."""
    (finding,) = find_companies(
        [_ALPHA], {_ALPHA.isin: frozenset({"ALPH"})}, _LIST, {"0000001001"}, []
    )

    assert finding.security == _ALPHA
    assert finding.tickers == ("ALPH",)
    assert finding.numbers == (("0000001001", FoundBy.TICKER),)
    assert finding.note == ""


@pytest.mark.parametrize(
    ("tickers", "filers", "note"),
    [
        pytest.param(frozenset(), {"0000001001"}, "OpenFIGI names no US ticker", id="no ticker"),
        pytest.param(
            frozenset({"OTHR"}),
            {"0000001001"},
            "the ticker is not in the SEC's list",
            id="unlisted",
        ),
        pytest.param(
            frozenset({"ALPH"}),
            set(),
            "no yearly report is filed under the ticker's number",
            id="no yearly report",
        ),
        pytest.param(
            frozenset({"BETA", "BETB"}),
            {"0000001002", "0000001009"},
            "the tickers lead to several numbers that file yearly reports",
            id="several",
        ),
    ],
)
def test_what_code_cannot_find_is_reported_with_its_reason(
    tickers: frozenset[str], filers: set[str], note: str
) -> None:
    """ADR 0041: a number counts only when it files a yearly report."""
    (finding,) = find_companies([_ALPHA], {_ALPHA.isin: tickers}, _LIST, filers, [])

    assert finding.numbers == ()
    assert finding.note == note


def test_two_tickers_that_lead_to_one_filer_find_it() -> None:
    """A second ticker with a number that files nothing does not confuse the first."""
    (finding,) = find_companies(
        [_BETA], {_BETA.isin: frozenset({"BETA", "BETB"})}, _LIST, {"0000001002"}, []
    )

    assert finding.numbers == (("0000001002", FoundBy.TICKER),)


def test_a_class_ticker_is_found_whichever_way_it_is_written() -> None:
    """The ticker is compared in its one form."""
    listed = {"EPS-B": frozenset({"0000001005"})}

    (finding,) = find_companies(
        [_ALPHA], {_ALPHA.isin: frozenset({"EPS/B"})}, listed, {"0000001005"}, []
    )

    assert finding.numbers == (("0000001005", FoundBy.TICKER),)


def test_a_decision_gives_the_number_code_could_not_find() -> None:
    """The note stays: it says why the row is needed."""
    (finding,) = find_companies(
        [_ALPHA], {}, _LIST, {"0000001001"}, [_decision(_ALPHA.isin, "0000001007")]
    )

    assert finding.numbers == (("0000001007", FoundBy.DECISION),)
    assert finding.note == "OpenFIGI names no US ticker"


def test_a_decision_adds_a_number_and_never_takes_one_away() -> None:
    """ADR 0045: a company that re-registered files under two numbers."""
    (finding,) = find_companies(
        [_ALPHA],
        {_ALPHA.isin: frozenset({"ALPH"})},
        _LIST,
        {"0000001001", "0000000034"},
        [_decision(_ALPHA.isin, "0000000034")],
    )

    assert finding.numbers == (
        ("0000000034", FoundBy.DECISION),
        ("0000001001", FoundBy.TICKER),
    )
    assert finding.note == ""


def test_a_decision_for_the_number_code_finds_changes_nothing() -> None:
    """The number stays found by ticker: the row is then not needed."""
    (finding,) = find_companies(
        [_ALPHA],
        {_ALPHA.isin: frozenset({"ALPH"})},
        _LIST,
        {"0000001001"},
        [_decision(_ALPHA.isin, "0000001001")],
    )

    assert finding.numbers == (("0000001001", FoundBy.TICKER),)


def test_a_decision_of_another_source_or_security_is_passed_over() -> None:
    """A row stays in the file when its security leaves the universe."""
    decisions = [
        _decision(_ALPHA.isin, "0000001007", source="EDINET"),
        _decision("US00000Z0009", "0000001008"),
    ]

    (finding,) = find_companies([_ALPHA], {}, _LIST, set(), decisions)

    assert finding.numbers == ()


def test_the_findings_come_in_the_order_of_the_isins() -> None:
    """The same universe always gives the same report."""
    findings = find_companies([_BETA, _ALPHA], {}, _LIST, set(), [])

    assert [each.security.isin for each in findings] == [_ALPHA.isin, _BETA.isin]


def _report(form: str) -> Filing:
    """Return a made-up report of one form."""
    return Filing(
        cik="0000001001",
        company="ALPHA CORP",
        form=form,
        filed_on=date(2026, 2, 1),
        accession="0001001001-26-000001",
    )


@pytest.mark.parametrize("form", ["10-K", "10-K/A", "10-KT", "10-KT/A", "10-Q", "10-Q/A"])
def test_the_reports_of_a_us_company_are_told_by_their_form(form: str) -> None:
    """ADR 0088: its yearly and quarterly reports, amended or not."""
    assert report_of_a_us_company(_report(form), frozenset({"US00000A0001"}))


@pytest.mark.parametrize("form", ["20-F", "20-F/A", "40-F", "6-K", "8-K", "NT 10-K"])
def test_no_other_form_is_a_us_companys_report(form: str) -> None:
    """A foreign company's yearly report, or no yearly or quarterly report at all."""
    assert not report_of_a_us_company(_report(form), frozenset({"US00000A0001"}))


@pytest.mark.parametrize(
    ("isins", "expected"),
    [
        ({"US00000A0001", "US00000A0019"}, True),
        # Accenture and Aon file a 10-K under an Irish ISIN.
        ({"IE00000A0001"}, False),
        ({"US00000A0001", "IE00000A0001"}, False),
        (set(), False),
    ],
)
def test_every_isin_of_a_us_company_is_a_us_one(isins: set[str], expected: bool) -> None:
    """The rule of the trial's draw (ADR 0077), for a company and for a report of its own."""
    assert is_us_company(isins) is expected
    assert report_of_a_us_company(_report("10-K"), frozenset(isins)) is expected


def test_a_number_has_every_isin_of_its_company() -> None:
    """Also of a security that led to no number: it can say that the company is no US one."""
    foreign = Security(isin="IE00000A0009", company_id=1, company="Alpha Corp")
    findings = (
        Finding(
            _ALPHA,
            ("ALPH",),
            (("0000001001", FoundBy.TICKER), ("0000001005", FoundBy.DECISION)),
            "",
        ),
        Finding(foreign, (), (), "OpenFIGI names no US ticker"),
        Finding(_BETA, ("BETA",), (("0000001002", FoundBy.TICKER),), ""),
    )

    assert isins_by_number(findings) == {
        "0000001001": frozenset({"US00000A0001", "IE00000A0009"}),
        "0000001005": frozenset({"US00000A0001", "IE00000A0009"}),
        "0000001002": frozenset({"US00000B0002"}),
    }
