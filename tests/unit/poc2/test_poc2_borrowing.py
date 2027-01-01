"""Tests for ``pyvalue.poc2.borrowing``: which lines speak of borrowed money, by their names.

Author: Emre Tezel
"""

from pyvalue.poc2.borrowing import (
    about_the_debt,
    speaks_of_a_financing_obligation,
    speaks_of_a_repurchase_agreement,
    speaks_of_borrowing,
    speaks_of_something_else,
)


def test_the_words_that_tell_a_borrowing() -> None:
    """Printed names and the names of tags, in small letters."""
    assert speaks_of_borrowing("short-term borrowings us-gaap:shorttermborrowings")
    assert speaks_of_borrowing("notes payable own:notespayable")
    assert speaks_of_borrowing("current maturities of long-term obligations")
    # Money lent or invested is not owed.
    assert not speaks_of_borrowing("loans receivable us-gaap:loansreceivable")
    assert not speaks_of_borrowing("available-for-sale debt securities")
    assert not speaks_of_borrowing("accounts payable us-gaap:accountspayablecurrent")


def test_what_is_about_a_debt_is_not_the_debt() -> None:
    """Its fair value, what is left to draw, its interest: a note states them beside the debt."""
    assert about_the_debt("short-term debt, fair value us-gaap:shorttermdebtfairvalue")
    assert about_the_debt("line of credit, unused capacity")
    assert about_the_debt("long-term debt, excluding current maturities")
    assert not about_the_debt("commercial paper us-gaap:commercialpaper")


def test_money_taken_against_securities_to_be_bought_back_is_told_by_its_name() -> None:
    """A broker's borrowing, which the words of a borrowing do not tell (ADR 0141).

    Charles Schwab's "Broker-Dealer Repurchase Agreement Liability" was the
    one line an answer named that the list of the lines that can be a debt
    would have left out.
    """
    schwab = (
        "broker-dealer repurchase agreement liability schw:brokerdealerrepurchaseagreementliability"
    )
    assert not speaks_of_borrowing(schwab)
    assert speaks_of_a_repurchase_agreement(schwab)
    assert speaks_of_a_repurchase_agreement("securities sold under agreements to repurchase")
    # Buying back its own shares is no such agreement.
    assert not speaks_of_a_repurchase_agreement("accrued share repurchases")


def test_a_name_that_speaks_of_something_besides_borrowing() -> None:
    """A line that joins debt with a lease or an accrual is read whole only on purpose."""
    assert speaks_of_something_else("current portion of debt and finance lease obligations")
    assert speaks_of_something_else("accrued expenses and other")
    assert not speaks_of_something_else("commercial paper")


def test_a_financing_obligation_is_told_from_a_lease_and_from_what_is_still_to_be_paid() -> None:
    """What is owed on a building the company is held to own (ADR 0142)."""
    tell = speaks_of_a_financing_obligation
    assert tell("financing obligations, current amzn:financingobligationscurrent")
    assert not tell("financing obligations, future minimum payments due")
    assert not tell("finance lease, liability us-gaap:financeleaseliability")
    assert not tell("supplier finance program obligation us-gaap:supplierfinanceprogramobligation")
