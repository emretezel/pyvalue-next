"""Tests for ``pyvalue.poc.working_capital``: working capital added from a report's own sum.

Author: Emre Tezel
"""

from pyvalue.poc.mapping import Reading, Term, packaged_plain_mapping
from pyvalue.poc.working_capital import (
    OPERATING_TOTALS,
    is_change_line,
    is_left_out,
    is_own_total,
    own_sum_reading,
)
from pyvalue.statements.figures import Figure

_OPERATING: str = OPERATING_TOTALS[0]
_NET: str = "us-gaap:ProfitLoss"
_RECEIVABLES: str = "us-gaap:IncreaseDecreaseInAccountsReceivable"
_PAYABLES: str = "us-gaap:IncreaseDecreaseInAccountsPayable"
_TOTAL: str = "us-gaap:IncreaseDecreaseInOperatingCapital"
# Lennox's own tag for its line "Leases, net", with its own capitals.
_LEASES: str = "lii:IncreaseDecreaseinOperatingleaseassetandliabilitynet"


def test_each_line_is_taken_with_the_opposite_of_its_sign_own_tags_included() -> None:
    """Receivables up 8 is printed (8) and payables up 3 is printed 3: 5 tied up.

    Lennox's lease line is its own tag; a mapping row could not name it.
    """
    signed = {_OPERATING: {(_NET, 1), (_RECEIVABLES, -1), (_PAYABLES, 1), (_LEASES, 1)}}
    lines = {_OPERATING, _NET, _RECEIVABLES, _PAYABLES, _LEASES}

    reading = own_sum_reading(signed, lines)

    assert reading == Reading(
        (Term(_LEASES, -1), Term(_PAYABLES, -1), Term(_RECEIVABLES, 1)),
        1,
    )
    assert (
        sum(
            term.weight * {_RECEIVABLES: 8, _PAYABLES: 3, _LEASES: 0}[term.tag]
            for term in reading.terms
        )
        == 5
    )


def test_a_change_line_that_is_a_sum_is_taken_whole() -> None:
    """The total's parts are not added a second time."""
    signed = {_OPERATING: {(_TOTAL, -1)}, _TOTAL: {(_RECEIVABLES, -1), (_PAYABLES, 1)}}
    lines = {_OPERATING, _TOTAL, _RECEIVABLES, _PAYABLES}

    assert own_sum_reading(signed, lines) == Reading((Term(_TOTAL, 1),), 1)


def test_a_line_of_another_kind_that_is_a_sum_is_gone_through() -> None:
    """A company's own subtotal of the section, under a name of its own."""
    section = "abc:ChangesInOperatingAssetsAndLiabilities"
    signed = {_OPERATING: {(_NET, 1), (section, 1)}, section: {(_RECEIVABLES, -1)}}
    lines = {_OPERATING, _NET, section, _RECEIVABLES}

    assert own_sum_reading(signed, lines) == Reading((Term(_RECEIVABLES, 1),), 1)


def test_what_the_meaning_leaves_out_stays_out() -> None:
    """Costco's deferred income taxes stand among its adjustments, under such a tag."""
    taxes = "us-gaap:IncreaseDecreaseInDeferredIncomeTaxes"
    restricted = "us-gaap:IncreaseDecreaseInRestrictedCash"
    signed = {_OPERATING: {(_RECEIVABLES, -1), (taxes, -1), (restricted, -1)}}
    lines = {_OPERATING, _RECEIVABLES, taxes, restricted}

    assert own_sum_reading(signed, lines) == Reading((Term(_RECEIVABLES, 1),), 1)
    assert is_left_out(taxes)
    assert is_left_out("abc:IncreaseDecreaseInRestrictedCASH")
    # The author's rule of ADR 0123: income taxes, payable, receivable or deferred.
    assert is_left_out("us-gaap:IncreaseDecreaseInAccruedIncomeTaxesPayable")
    assert is_left_out("tdy:IncreaseDecreaseInDeferredAndIncomeTaxesPayable")
    assert is_left_out("tw:IncreaseDecreaseInDeferredTaxAssets")
    assert not is_left_out("us-gaap:IncreaseDecreaseInAccruedTaxesPayable")
    # CBRE: what funds the mortgage loans it holds for sale is borrowing.
    assert is_left_out("us-gaap:IncreaseDecreaseInWarehouseLinesOfCredit")
    assert not is_left_out(_RECEIVABLES)


def test_the_sum_of_net_income_is_not_followed_into_the_income_statement() -> None:
    """Only the cash-flow statement's lines are gone through and taken."""
    elsewhere = "us-gaap:IncreaseDecreaseInSomethingOfTheIncomeStatement"
    signed = {_OPERATING: {(_NET, 1), (_RECEIVABLES, -1)}, _NET: {(elsewhere, 1)}}
    lines = {_OPERATING, _NET, _RECEIVABLES}

    assert own_sum_reading(signed, lines) == Reading((Term(_RECEIVABLES, 1),), 1)


def test_a_report_without_the_sum_or_without_a_change_line_gives_none() -> None:
    """The mapping's rows are read then (ADR 0086)."""
    assert own_sum_reading({}, set()) is None
    assert own_sum_reading({_OPERATING: {(_NET, 1)}}, {_OPERATING, _NET}) is None


def test_a_change_line_is_told_by_its_name_whatever_its_vocabulary_and_capitals() -> None:
    """Lennox writes `IncreaseDecreasein`; Blackstone's tag has no `In`."""
    assert is_change_line(_LEASES)
    assert is_change_line("us-gaap:IncreaseDecreaseDueFromAffiliates")
    assert not is_change_line(_NET)


def test_the_mapping_rows_leave_out_the_same_kinds() -> None:
    """ADR 0085's rows and ADR 0086's reading leave out the same lines."""
    tags = [
        term.tag
        for reading in packaged_plain_mapping()[Figure.WORKING_CAPITAL_ADDED]
        for term in reading.terms
    ]

    assert [tag for tag in tags if is_left_out(tag)] == []
    assert all(is_change_line(tag) for tag in tags)


def test_a_change_in_cash_and_a_consolidated_funds_item_stay_out() -> None:
    """Found by the sample of 2026-12-22 (ADR 0086).

    Blackstone's cash relinquished with the funds it deconsolidated made its
    2025 69.5 million too high; Carlyle's lines held at its consolidated
    funds made it −588.8 million where the page gives −248.9.
    """
    assert is_left_out("bx:IncreaseDecreaseInCashOfDiscontinuedOperations")
    assert is_left_out("cg:IncreaseDecreaseInCashAndCashEquivalentsHeldAtConsolidatedFunds")
    assert is_left_out("cg:IncreaseDecreaseOtherLiabilitiesHeldAtConsolidatedFunds")
    assert is_left_out("us-gaap:IncreaseDecreaseInBrokerDealerRelatedReceivablesPayablesNet")
    assert not is_left_out("us-gaap:IncreaseDecreaseCashCollateralFromCounterparties")


def test_a_companys_own_total_of_working_capital_is_the_figure_alone() -> None:
    """Marriott: "Working capital changes" of (147), beside its loyalty programme and key money.

    The cash-flow statement adds the liability for the guest loyalty
    programme, 473, takes the contract acquisition costs away, 434, and
    prints "Working capital changes" of (147) on a line of its own. The
    company's total is the figure: 147 tied up, not 108.
    """
    total = "mar:IncreaseDecreaseInWorkingCapital"
    loyalty = "mar:IncreaseDecreaseInContractWithCustomerLiabilityCash"
    key_money = "mar:IncreaseDecreaseInCapitalizedContractCostsNet"
    signed = {_OPERATING: {(_NET, 1), (loyalty, 1), (key_money, -1), (total, -1)}}
    lines = {_OPERATING, _NET, loyalty, key_money, total}

    assert own_sum_reading(signed, lines) == Reading((Term(total, 1),), 1)
    # Without such a total, every line of the section is taken.
    without = {_OPERATING: {(_NET, 1), (loyalty, 1), (key_money, -1)}}
    assert own_sum_reading(without, lines) == Reading((Term(key_money, 1), Term(loyalty, -1)), 1)


def test_a_total_of_working_capital_is_told_by_its_name_and_a_remainder_is_not() -> None:
    """A line of other operating capital, net, is what is left over, and no total."""
    assert is_own_total("mar:IncreaseDecreaseInWorkingCapital")
    assert is_own_total("abc:increasedecreaseinworkingcapital")
    assert not is_own_total("us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet")
    assert not is_own_total("us-gaap:IncreaseDecreaseInAccountsReceivable")
