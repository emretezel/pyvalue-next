"""Tests for ``pyvalue.poc2.parts``: parts of a company, told apart and looked up.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import Term, tag_key
from pyvalue.poc2.parts import amounts_on, by_tag_and_day, is_part_of, of_one_kind, pairs

DEBT: str = "us-gaap:DebtCurrent"
PAYABLES: str = "us-gaap:AccountsPayableCurrent"
_BY_SEGMENT: str = "us-gaap:StatementBusinessSegmentsAxis"
_SEGMENTS: str = "srt:ConsolidationItemsAxis=us-gaap:OperatingSegmentsMember"
MAKER_2024: str = f"{_BY_SEGMENT}=alph:MakerMember"
BANK_2024: str = f"{_BY_SEGMENT}=alph:BankMember"
MAKER_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:MakerMember"
BANK_2025: str = f"{_SEGMENTS}|{_BY_SEGMENT}=alph:BankMember"
UNSECURED: str = f"us-gaap:LongtermDebtTypeAxis=us-gaap:UnsecuredDebtMember|{MAKER_2025}"

type MakeCompany = Callable[..., CompanyFilings]


def test_a_part_is_what_it_names_whatever_the_order_and_the_companys_prefix() -> None:
    """Parts are matched as the load matches them (``mapping.breakdown_key``)."""
    turned = f"{_BY_SEGMENT}=alph:MakerMember|{_SEGMENTS}"

    assert pairs(MAKER_2025) == pairs(turned)
    assert len(pairs(MAKER_2025)) == 2
    # A company's own member is the same under the prefix of another year.
    assert pairs(f"{_BY_SEGMENT}=alpha:MakerMember") == pairs(MAKER_2024)


def test_a_part_of_a_part_names_all_the_other_names_and_more() -> None:
    """The maker's unsecured debt is a part of the maker's debt, and not the other way round."""
    assert is_part_of(UNSECURED, MAKER_2025)
    assert not is_part_of(MAKER_2025, UNSECURED)
    assert not is_part_of(MAKER_2025, MAKER_2025)
    assert not is_part_of(BANK_2025, MAKER_2025)
    # The same part spelled with one axis more is, by its names, a part of it:
    # whether both count is told by what one report states, not by the names.
    assert is_part_of(MAKER_2025, MAKER_2024)


def test_two_parts_are_of_one_kind_where_they_differ_in_a_member_only() -> None:
    """The maker and the bank, both by segment."""
    assert of_one_kind(MAKER_2024, BANK_2024)
    assert of_one_kind(MAKER_2025, BANK_2025)
    assert not of_one_kind(MAKER_2024, MAKER_2024)
    assert not of_one_kind(MAKER_2024, BANK_2025)
    assert not of_one_kind(UNSECURED, MAKER_2025)


def test_what_the_reports_state_for_a_line_is_looked_up_day_by_day(
    poc2_by_parts: CompanyFilings,
) -> None:
    """For the company as a whole or for a part; a day no report states is left out."""
    days = [date(2024, 12, 31), date(2025, 3, 31), date(2025, 12, 31)]

    maker = amounts_on(poc2_by_parts, Term(DEBT, 1, MAKER_2024), days)
    bank = amounts_on(poc2_by_parts, Term(DEBT, 1, BANK_2025), days)
    whole = amounts_on(poc2_by_parts, Term(DEBT, 1), days)
    payables = amounts_on(poc2_by_parts, Term(PAYABLES, 1), days)

    assert maker == {date(2024, 12, 31): 100_000_000}
    assert bank == {date(2025, 3, 31): 950_000_000, date(2025, 12, 31): 950_000_000}
    assert whole == {}
    assert payables == {
        day: amount * 1_000_000 for day, amount in zip(days, (50, 60, 60), strict=True)
    }


def test_the_parts_a_report_states_are_gathered_by_tag_and_day(
    poc2_by_parts: CompanyFilings,
) -> None:
    """The newest report states the debt for three parts on its last day."""
    stated = by_tag_and_day(poc2_by_parts.reports[-1])

    facts = stated[(tag_key(DEBT), date(2025, 12, 31))]
    assert sorted(fact.value for fact in facts) == [5_000_000, 110_000_000, 950_000_000]
    assert (tag_key(PAYABLES), date(2025, 12, 31)) not in stated
