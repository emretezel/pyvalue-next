"""Which lines speak of borrowed money, told by their names (ADR 0139, 0141, 0142).

The doubts ask about a line that looks like a borrowing and is not named,
and the opening of a conversation on a debt lists the lines of the notes
that can be one. Both tell such a line by its printed name and the name of
its tag, not by a list of tags: a list holds for one vocabulary, and the
trial is meant for every market (ADR 0138).

The word lists are a first version, tuned on the picked companies. Every
text handed in is in small letters.

Author: Emre Tezel
"""

import re

from pyvalue.poc2.lines import name_of

# What a line that is borrowed money is called, in small letters: in its
# printed name, or in its tag's name, which is written without spaces.
_BORROWING: tuple[str, ...] = (
    "borrow",
    "debt",
    "notes payable",
    "note payable",
    "notespayable",
    "loan",
    "commercial paper",
    "commercialpaper",
    "debenture",
    "bonds",
    "credit facilit",
    "line of credit",
    "lines of credit",
    "lineofcredit",
    "overdraft",
    "current maturities",
    # Notes sold to lenders, which a balance sheet prints under these names
    # alone: PulteGroup's and Northern Trust's "Senior Notes" (ADR 0141).
    "senior notes",
    "seniornotes",
    "convertible notes",
    "convertiblenotes",
    "subordinated notes",
    "subordinatednotes",
)

# What makes such a name something else: money lent or invested, not owed.
_NOT_OWED: tuple[str, ...] = (
    "receivable",
    "securities",
    "investment",
    "asset",
    "held for sale",
    "heldforsale",
)

# What says a borrowing is due within a year.
_WITHIN_A_YEAR: tuple[str, ...] = (
    "current",
    "short-term",
    "short term",
    "shortterm",
    "within one year",
    "withinoneyear",
    "next twelve months",
    "nexttwelvemonths",
    "commercial paper",
    "commercialpaper",
)

# What says a borrowing is due later than a year. A balance sheet without a
# current part prints its long-term borrowings among all its liabilities, and
# they are not asked about.
# Notes sold to lenders run for years: the part of them that falls due within
# a year is printed as their current portion, which says so.
_LATER: tuple[str, ...] = (
    "long-term",
    "long term",
    "longterm",
    "noncurrent",
    "non-current",
    "senior notes",
    "seniornotes",
    "convertible notes",
    "convertiblenotes",
    "subordinated notes",
    "subordinatednotes",
)

# What a note's line about debt is called when it is not the debt itself: its
# long-term part, its fair value, what is left to draw, its interest.
_NOT_THE_DEBT: tuple[str, ...] = (
    "noncurrent",
    "non-current",
    "excluding current",
    "net of current",
    "less current",
    "fair value",
    "fairvalue",
    "unamortized",
    "discount",
    "premium",
    "issuance cost",
    "interest",
    "capacity",
    "available",
    "unused",
    "maximum",
    "weighted",
    "repayment",
    "proceeds",
)

# What a printed name speaks of that is no borrowing: a line that joins debt
# with one of these is read whole only on purpose.
_SOMETHING_ELSE: tuple[str, ...] = (
    "lease",
    "accrued",
    "other",
    "deferred",
    "accounts payable",
    "trade",
    "deposit",
    "derivative",
    "customer",
)


# What money taken against securities to be bought back is called. It is a
# borrowing of a broker or a bank, and of few others; the doubts do not ask
# about it, and the list of the lines that can be a debt holds it.
_REPURCHASE_AGREEMENT: tuple[str, ...] = (
    "repurchase agreement",
    "repurchaseagreement",
    "agreements to repurchase",
    "agreementstorepurchase",
)


# What is owed on a building the company is held to own, though another paid
# for it: a loan in all but name, and debt by the author's decision of
# 2026-12-28 (ADR 0142). The payments to come hold interest too, and are not
# what is owed.
_FINANCING_OBLIGATION: tuple[str, ...] = ("financing obligation", "financingobligation")
_TO_BE_PAID: str = "payment"


def speaks_of_borrowing(text: str) -> bool:
    """Say whether a line's name, in small letters, is that of money owed to a lender."""
    return any(word in text for word in _BORROWING) and not any(word in text for word in _NOT_OWED)


def due_within_a_year(text: str) -> bool:
    """Say whether a line's name, in small letters, says it is due within a year.

    `noncurrent` holds the word `current` and means the opposite, so it is
    taken out before the words are looked for.
    """
    cleared = text.replace("noncurrent", "").replace("non-current", "")
    return any(word in cleared for word in _WITHIN_A_YEAR)


def due_later(text: str) -> bool:
    """Say whether a line's name says it is due after a year, and nothing of it within one."""
    return any(word in text for word in _LATER) and not due_within_a_year(text)


def about_the_debt(text: str) -> bool:
    """Say whether a name is of something about a debt that is not the debt itself.

    Its long-term part, its fair value, what is left to draw, its interest.
    """
    return any(word in text for word in _NOT_THE_DEBT)


def speaks_of_a_repurchase_agreement(text: str) -> bool:
    """Say whether a name is of money taken, or given, against securities to be bought back."""
    return any(word in text for word in _REPURCHASE_AGREEMENT)


def speaks_of_a_financing_obligation(text: str) -> bool:
    """Say whether a name, in small letters, is of what is owed under a financing obligation."""
    return any(word in text for word in _FINANCING_OBLIGATION) and _TO_BE_PAID not in text


# How a balance sheet's line of the liabilities of a business held for sale
# is named, whatever its vocabulary: the liabilities of a disposal group, or
# liabilities held for sale. The first trial tells the line the same way
# (ADR 0110, ``pyvalue.poc.checks``).
_LIABILITIES_HELD_FOR_SALE: re.Pattern[str] = re.compile(
    r"disposalgroup\w*liabilit|liabilit\w*disposalgroup|liabilit\w*heldforsale|heldforsale\w*liabilit"
)

# What a line of a business held for sale is called, of whatever kind.
_HELD_FOR_SALE: tuple[str, ...] = ("heldforsale", "disposalgroup")


def liabilities_held_for_sale(tag: str) -> bool:
    """Say whether a tag is the liabilities of a business the company holds for sale.

    Args:
        tag: The tag as a report writes it, with or without its vocabulary.
    """
    return _LIABILITIES_HELD_FOR_SALE.search(name_of(tag).lower()) is not None


def of_a_business_held_for_sale(tag: str) -> bool:
    """Say whether a tag is a line of a business the company holds for sale, of whatever kind."""
    return any(word in name_of(tag).lower() for word in _HELD_FOR_SALE)


def speaks_of_something_else(text: str) -> bool:
    """Say whether a printed name speaks of something that is no borrowing: a lease, an accrual."""
    return any(word in text for word in _SOMETHING_ELSE)
