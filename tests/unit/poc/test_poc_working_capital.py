"""Tests for ``pyvalue.poc.working_capital``: working capital added from a report's own sum.

Author: Emre Tezel
"""

from pyvalue.poc.mapping import Reading, Term, packaged_plain_mapping
from pyvalue.poc.working_capital import (
    OPERATING_TOTALS,
    is_change_line,
    is_left_out,
    is_lending,
    is_one_line,
    is_own_total,
    names_income_taxes,
    names_lending,
    names_own_total,
    own_sum_reading,
    sold_receivables_weight,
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
    # A tag that names another balance beside the income taxes stays: Corteva's
    # predecessor printed "Accrued interest and income taxes".
    assert not is_left_out("dd:Increasedecreaseinaccruedinterestandincometaxes")
    assert not is_left_out("us-gaap:IncreaseDecreaseInAccruedExpensesAndIncomeTaxesPayable")
    assert not is_left_out("ame:IncreaseDecreaseInPayablesAccrualsAndIncomeTaxes")
    assert not is_left_out(
        "ttwo:AccountsPayableAccruedExpensesIncomeTaxesPayableAndOtherLiabilities"
    )
    assert not is_left_out("cor:IncreaseDecreaseInIncomeTaxesPayableAndOtherLiabilities")
    # Taxes other than income taxes are no income taxes.
    assert not is_left_out("tpl:IncreaseDecreaseInAccruedTaxesOtherThanIncomeTaxes")
    # A retirement plan's line under another word than pension (ADR 0133), and
    # the obligation to retire an asset, which is none.
    assert is_left_out("ibm:IncreaseDecreaseInRetirementRelatedAssetsAndLiabilities")
    assert is_left_out("de:IncreaseDecreaseInRetirementBenefits")
    assert not is_left_out("us-gaap:IncreaseDecreaseInAssetRetirementObligations")
    # Income taxes under a name without the word (ADR 0134).
    assert is_left_out("amgn:IncreaseDecreaseInNoncurrentTaxLiability")
    assert is_left_out("bkng:IncreaseDecreaseinLongtermU.S.transitiontaxliability")
    assert is_left_out("ppl:IncreaseDecreaseInUnrecognizedTaxPositions")
    assert is_left_out(
        "mco:UnrecognizedTaxBenefitsAndOtherNonCurrentTaxLiabilitiesPeriodIncreaseDecrease"
    )
    # The receivable booked for receivables a company sold is a line of the
    # section; what was collected on them under investing is taken off the
    # figure by the load, and is no line of it (ADR 0137).
    assert not is_left_out("us-gaap:IncreaseDecreaseInAccountsReceivableFromSecuritization")
    for label, weight in (
        ("Proceeds from Collection of Retained Interest in Securitized Receivables", 1),
        ("Cash receipts on sold receivables", 1),
        ("Collection of DPP, net", 1),
        ("Cash collections of deferred purchase price", 1),
        ("Proceeds related to beneficial interests in securitization transactions", 1),
        ("Beneficial interest collected in exchange for securitized trade receivables", 1),
        ("Proceeds from interests in trade accounts receivable conduits", 1),
        ("Collection of deferred proceeds on sale of receivables", 1),
        ("Investments in retained interest in securitized receivables", -1),
        ("Repurchase of sold receivables", -1),
        # The receivable booked at the sale is no cash, and other lines are other things.
        ("Deferred proceeds on sale of receivables", 0),
        ("Increase in Deferred Purchase Price", 0),
        ("Beneficial interest obtained in exchange for securitized accounts receivable", 0),
        ("Payment of deferred purchase price related to acquisitions", 0),
        ("Principal payments received on and proceeds from sale of beneficial interests", 0),
        ("Proceeds from sales and maturities of customer credit trust investments", 0),
        ("Proceeds from accounts receivable securitization facility", 0),
        ("Sold receivables", 0),
    ):
        assert sold_receivables_weight(label) == weight, label
    # Lending under other words, by the tag and by the page (ADR 0135).
    assert is_left_out("hpq:IncreaseDecreaseInNetInvestmentInLeases")
    assert is_left_out("pcar:IncreaseDecreaseInSalesTypeFinanceLeaseAndDealerDirectLoanReceivables")
    assert is_left_out("gen:IncreaseDecreaseInReceivablesPurchaseAgreementAdvancesHeldForSale")
    assert is_left_out("tost:IncreaseDecreaseInMerchantCashAdvancesRepaid")
    assert is_lending("hpq:IncreaseDecreaseInNetInvestmentInLeases")
    for label, lending in (
        ("Financing receivables", True),
        ("Financed receivables", True),
        ("Net investment in leases from integrated financing", True),
        ("Sales-type finance leases and dealer direct loans on new trucks", True),
        ("Receivables (including financing receivables)", False),
        ("Trade, notes and financing receivables related to sales", False),
        ("Accounts and loans receivable", False),
        ("Accounts receivable", False),
    ):
        assert names_lending(label) is lending, label
    for label, alone in (
        ("Long-term tax liabilities", True),
        ("Long-term U.S. transition tax liability", True),
        ("Uncertain tax positions", True),
        ("Income tax assets and liabilities, net", True),
        ("Accrued taxes", False),
        ("Taxes payable", False),
        ("Income and other taxes payable", False),
        ("Accrued expenses and income taxes payable", False),
    ):
        assert names_income_taxes(label) is alone, label
    # One balance of income taxes, however it is named, stays out.
    assert is_left_out("us-gaap:IncreaseDecreaseInIncomeTaxesPayableAndReceivable")
    assert is_left_out("cboe:IncreaseDecreaseLiabilityForUncertaintyInIncomeTaxes")
    assert is_left_out("rop:IncomeTaxesPaidOnDispositionOfBusiness")
    assert is_left_out("us-gaap:DeferredIncomeTaxesAndTaxCredits")
    assert is_left_out("us-gaap:IncreaseDecreaseInIncomeTaxesPayableNetOfIncomeTaxesReceivable")
    assert is_left_out("us-gaap:IncreaseDecreaseInDeferredIncomeTaxes")
    assert is_left_out("abc:increasedecreaseinincometaxes")
    # A page's name for a line: income taxes and nothing else (ADR 0123, ADR 0126).
    assert names_income_taxes("Accrued income taxes (current and long-term)")
    assert names_income_taxes("Deferred and income taxes payable, net")
    assert not names_income_taxes("Accrued expenses and income taxes payable")
    assert not names_income_taxes("Increase (decrease) in income and other taxes payable")
    assert not names_income_taxes("Taxes accrued")
    # Lending is told apart from the other kinds left out (ADR 0128).
    assert is_lending("gm:Increasedecreaseinpurchasesofwholesalereceivablesnet")
    assert not is_lending("us-gaap:IncreaseDecreaseInDeferredIncomeTaxes")
    # Ford's lending to its dealers and Darden's life insurance (ADR 0126).
    assert is_left_out("f:NetIncreaseDecreaseInWholesaleReceivables")
    assert is_left_out("dri:IncreaseDecreaseInTrustOwnedLifeInsuranceValue")
    # CBRE: what funds the mortgage loans it holds for sale is borrowing.
    assert is_left_out("us-gaap:IncreaseDecreaseInWarehouseLinesOfCredit")
    assert not is_left_out(_RECEIVABLES)


def test_a_companys_own_total_is_told_by_how_its_name_ends() -> None:
    """Chevron: `cvx:IncreaseDecreaseinOperatingWorkingCapital` (ADR 0126).

    Its long-term receivables and deferred charges, printed beside the
    line, were added to it: 102 million in 2017 where the line gives -520.
    """
    own = "cvx:IncreaseDecreaseinOperatingWorkingCapital"
    receivables = "us-gaap:IncreaseDecreaseInLongTermReceivablesCurrent"
    signed = {_OPERATING: {(own, 1), (receivables, 1)}}

    assert is_own_total(own)
    assert is_own_total("mar:IncreaseDecreaseInWorkingCapital")
    assert not is_own_total("us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet")
    # A line of "other working capital" is a part and no total.
    assert not is_own_total("abc:IncreaseDecreaseInOtherWorkingCapital")
    assert own_sum_reading(signed, {_OPERATING, own, receivables}) == Reading((Term(own, -1),), 1)
    # Under a standard tag the statement's own words say it: Chevron's report of 2018.
    standard = "us-gaap:IncreaseDecreaseInOperatingCapital"
    by_its_words = {_OPERATING: {(standard, 1), (receivables, 1)}}
    named = {standard: "Net decrease (increase) in operating working capital"}
    both = {_OPERATING, standard, receivables}
    assert own_sum_reading(by_its_words, both, named) == Reading((Term(standard, -1),), 1)
    assert own_sum_reading(by_its_words, both) == Reading(
        (Term(receivables, -1), Term(standard, -1)), 1
    )
    assert names_own_total("Working capital changes")
    assert not names_own_total("Other working capital")
    # Darden: current assets and liabilities are working capital by their meaning.
    assert names_own_total("Change in current assets and liabilities")
    assert not names_own_total("Change in other assets and liabilities")
    # One line for every change: a company's own total, or a standard tag for the whole.
    assert is_one_line(own)
    assert is_one_line("us-gaap:IncreaseDecreaseInOperatingCapital")
    assert not is_one_line(_RECEIVABLES)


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
