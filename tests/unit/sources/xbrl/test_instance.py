"""Tests for ``pyvalue.sources.xbrl.instance``: the figures of a data file.

The sample report is described case by case in ``tests/fixtures/xbrl/README.md``.

Author: Emre Tezel
"""

from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pyvalue.sources import SourceError
from pyvalue.sources.xbrl import SHARES, Fact, Instance, StatedTwice, read_instance

_FY2025: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_END_2025: date = date(2025, 12, 31)


@pytest.fixture
def sample(xbrl_samples: Path) -> Instance:
    """Return what the sample report's data file states."""
    path = xbrl_samples / "alph-20251231_htm.xml"
    return read_instance(path.read_bytes(), str(path))


def _fact(sample: Instance, tag: str) -> list[Fact]:
    """Return the sample's facts under one tag."""
    return [each for each in sample.facts if each.tag == tag]


def test_every_amount_of_money_and_number_of_shares_is_read_once_in_the_order_of_the_file(
    sample: Instance,
) -> None:
    """The whole list: what is kept, with its period, unit, rounding and breakdown."""
    assert sample.facts == (
        Fact(
            "dei:EntityCommonStockSharesOutstanding",
            None,
            date(2026, 2, 1),
            SHARES,
            2500000000,
            1,
            None,
        ),
        Fact("us-gaap:Revenues", *_FY2025, "USD", 1000000000, 1000000, None),
        Fact(
            "us-gaap:Revenues",
            date(2024, 1, 1),
            date(2024, 12, 31),
            "USD",
            900000000,
            1000000,
            None,
        ),
        Fact(
            "us-gaap:CostOfGoodsAndServicesSold",
            *_FY2025,
            "USD",
            400000000,
            1000000,
            "srt:ProductOrServiceAxis=us-gaap:ProductMember",
        ),
        Fact(
            "us-gaap:CostOfGoodsAndServicesSold",
            *_FY2025,
            "USD",
            200000000,
            1000000,
            "srt:ProductOrServiceAxis=us-gaap:ServiceMember",
        ),
        Fact("us-gaap:GrossProfit", *_FY2025, "USD", 400000000, 1000000, None),
        Fact("alph:OptionExercisePrice", *_FY2025, "USD", 55, 1, None),
        Fact("alph:PurchaseOfEquipmentAndSoftware", *_FY2025, "USD", 150000000, 1000000, None),
        Fact("us-gaap:Assets", None, _END_2025, "USD", 5000000000, 1000000, None),
        Fact(
            "us-gaap:CashAndCashEquivalentsAtCarryingValue",
            None,
            _END_2025,
            "USD",
            100123000,
            1000,
            None,
        ),
        Fact(
            "us-gaap:CommonStockSharesOutstanding",
            None,
            _END_2025,
            SHARES,
            1500000000,
            1,
            "us-gaap:StatementBusinessSegmentsAxis=alph:CloudMember"
            "|us-gaap:StatementClassOfStockAxis=us-gaap:CommonClassAMember",
        ),
        Fact(
            "us-gaap:LongTermDebt",
            None,
            _END_2025,
            "USD",
            700000000,
            1000000,
            "alph:TrancheAxis=2030",
        ),
    )


def test_a_standard_vocabulary_is_written_by_its_name_whatever_the_file_declares(
    sample: Instance,
) -> None:
    """ADR 0055: the file declares `gaap`, the tag reads `us-gaap`; the company's stays `alph`."""
    assert sample.prefixes["http://fasb.org/us-gaap/2025"] == "gaap"
    assert sample.prefixes["http://www.alpha.example/20251231"] == "alph"
    assert not [each for each in sample.facts if each.tag.startswith("gaap:")]


def test_the_cover_page_gives_its_text_for_the_company_as_a_whole(sample: Instance) -> None:
    """A subsidiary's registrant name, under its own breakdown, is not the company's."""
    assert sample.cover == {
        "dei:DocumentType": "10-K",
        "dei:EntityCentralIndexKey": "0000001001",
        "dei:EntityRegistrantName": "Alpha Corp",
    }


def test_the_company_that_reports_is_the_identifier_of_its_contexts(sample: Instance) -> None:
    """At the SEC, the filer's number: older reports name it nowhere else (ADR 0055)."""
    assert sample.entity == "0000001001"


def test_an_amount_with_a_fraction_is_rounded_to_whole_units_and_counted(
    sample: Instance,
) -> None:
    """ADR 0055, the author's answer: 54.64 dollars is 55, not a reason to refuse the report."""
    (price,) = _fact(sample, "alph:OptionExercisePrice")
    assert (price.value, price.rounded_to) == (55, 1)
    assert sample.rounded == 1


@pytest.mark.parametrize(
    ("text", "value"),
    [("0.5", 1), ("-0.5", -1), ("1.49", 1), ("2.5", 3), ("-2.5", -3), ("1.0E9", 1000000000)],
)
def test_rounding_is_half_away_from_zero(text: str, value: int) -> None:
    """Not banker's rounding: a half goes away from zero, on either side."""
    body = _instance([("us-gaap:Revenues", None, _END_2025, "USD", text, "2", None)])

    (fact,) = read_instance(body, "made up").facts

    assert fact.value == value


def test_a_figure_stated_twice_keeps_the_more_exact_and_drops_two_that_differ(
    sample: Instance,
) -> None:
    """ADR 0041: equal is kept once; most exact wins; equally exact and different is neither."""
    assert len(_fact(sample, "us-gaap:Revenues")) == 2
    (cash,) = _fact(sample, "us-gaap:CashAndCashEquivalentsAtCarryingValue")
    assert (cash.value, cash.rounded_to) == (100123000, 1000)
    assert not _fact(sample, "us-gaap:Liabilities")
    assert sample.stated_twice == (
        StatedTwice("us-gaap:Liabilities", None, _END_2025, "USD", None, (3000000000, 3100000000)),
    )


def test_what_is_not_an_amount_of_money_or_shares_is_left_out(sample: Instance) -> None:
    """Per share, a ratio, an empty tag, a period forever, a context that is not there."""
    tags = {each.tag for each in sample.facts}

    assert "us-gaap:EarningsPerShareDiluted" not in tags
    assert "us-gaap:EffectiveIncomeTaxRateContinuingOperations" not in tags
    assert "us-gaap:InterestExpense" not in tags
    assert "us-gaap:Goodwill" not in tags


def test_an_amount_too_large_to_store_is_left_out_and_counted(sample: Instance) -> None:
    """The database holds whole numbers below 2^63."""
    assert not _fact(sample, "us-gaap:OtherAssetsNoncurrent")
    assert sample.too_large == 1


@pytest.mark.parametrize("body", [b"", b"not xml", b"<xbrl><unclosed></xbrl>"])
def test_a_file_that_is_not_xml_is_refused(body: bytes) -> None:
    """The message names the file."""
    with pytest.raises(SourceError, match="the data file"):
        read_instance(body, "the data file")


# A fact for the round trip: tag, first day, last day, unit, value as text,
# decimals, breakdown member.
type _Row = tuple[str, date | None, date, str, str, str, str | None]


def _instance(rows: list[_Row]) -> bytes:
    """Write facts as a data file of the SEC's shape, one context and one unit per need."""
    contexts: dict[tuple[date | None, date, str | None], str] = {}
    lines: list[str] = []
    for tag, start, end, unit, text, decimals, member in rows:
        key = (start, end, member)
        context = contexts.setdefault(key, f"c{len(contexts)}")
        lines.append(
            f'<{tag} contextRef="{context}" unitRef="u_{unit}" decimals="{decimals}">'
            f"{escape(text)}</{tag}>"
        )
    context_lines: list[str] = []
    for (start, end, member), identity in contexts.items():
        period = (
            f"<xbrli:instant>{end}</xbrli:instant>"
            if start is None
            else f"<xbrli:startDate>{start}</xbrli:startDate><xbrli:endDate>{end}</xbrli:endDate>"
        )
        segment = (
            ""
            if member is None
            else '<xbrli:segment><xbrldi:explicitMember dimension="srt:ProductOrServiceAxis">'
            f"{member}</xbrldi:explicitMember></xbrli:segment>"
        )
        context_lines.append(
            f'<xbrli:context id="{identity}"><xbrli:entity>'
            '<xbrli:identifier scheme="http://www.sec.gov/CIK">1</xbrli:identifier>'
            f"{segment}</xbrli:entity><xbrli:period>{period}</xbrli:period></xbrli:context>"
        )
    units = (
        '<xbrli:unit id="u_USD"><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unit>'
        '<xbrli:unit id="u_EUR"><xbrli:measure>iso4217:EUR</xbrli:measure></xbrli:unit>'
        '<xbrli:unit id="u_shares"><xbrli:measure>xbrli:shares</xbrli:measure></xbrli:unit>'
    )
    return (
        '<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" '
        'xmlns:xbrldi="http://xbrl.org/2006/xbrldi" '
        'xmlns:iso4217="http://www.xbrl.org/2003/iso4217" '
        'xmlns:us-gaap="http://fasb.org/us-gaap/2025" xmlns:srt="http://fasb.org/srt/2025" '
        'xmlns:ifrs-full="https://xbrl.ifrs.org/taxonomy/2025-03-27/ifrs-full">'
        + "".join(context_lines)
        + units
        + "".join(lines)
        + "</xbrli:xbrl>"
    ).encode()


_TAGS: tuple[str, ...] = ("us-gaap:Revenues", "us-gaap:Assets", "ifrs-full:Revenue")
_MEMBERS: tuple[str | None, ...] = (None, "srt:ProductMember", "srt:ServiceMember")
_DECIMALS: dict[str, int | None] = {"-6": 1000000, "-3": 1000, "0": 1, "INF": 1}


@st.composite
def _rows(draw: st.DrawFn) -> list[_Row]:
    """Draw facts that are each stated once, with whole values."""
    keys = draw(
        st.lists(
            st.tuples(
                st.sampled_from(_TAGS),
                st.one_of(st.none(), st.dates(date(2000, 1, 1), date(2030, 1, 1))),
                st.integers(min_value=1, max_value=400),
                st.sampled_from(("USD", "EUR", "shares")),
                st.sampled_from(_MEMBERS),
            ),
            max_size=12,
            unique=True,
        )
    )
    rows: list[_Row] = []
    for tag, start, days, unit, member in keys:
        # A balance's day is drawn as a count of days, so no two keys share one.
        end = date.fromordinal((start or date(2026, 1, 1)).toordinal() + days)
        value = draw(st.integers(min_value=-(2**62), max_value=2**62))
        decimals = draw(st.sampled_from(sorted(_DECIMALS)))
        rows.append((tag, start, end, unit, str(value), decimals, member))
    return rows


@given(_rows())
def test_facts_written_as_a_data_file_read_back_the_same(rows: list[_Row]) -> None:
    """Every figure comes back once, with its period, unit, value, rounding and breakdown."""
    instance = read_instance(_instance(rows), "made up")

    expected = [
        Fact(
            tag,
            start,
            end,
            SHARES if unit == "shares" else unit,
            int(text),
            _DECIMALS[decimals],
            None if member is None else f"srt:ProductOrServiceAxis={member}",
        )
        for tag, start, end, unit, text, decimals, member in rows
    ]
    assert list(instance.facts) == expected
    assert instance.rounded == 0
    assert instance.too_large == 0
