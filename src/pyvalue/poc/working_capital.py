"""Working capital added, as a report's own sum of operating cash flow gives it (ADR 0086).

A cash-flow statement adds the changes in the operating assets and
liabilities into the cash its operations made: an increase in receivables
is taken away, an increase in payables is added. The report's own sum (its
calculation) names each of those lines and the sign it adds it with, the
company's own tags included. So working capital added, the money the
business tied up, is each such line with the opposite sign.

The lines are the tags whose name begins ``IncreaseDecrease``. Of them, the
figure's meaning leaves out what ADR 0085 left out of the mapping's rows
(non-cash items, restricted cash and investments, investments and trading,
lending and borrowing, a broker's receivables and payables) and, read from
a report's own sum, a change in cash and a consolidated fund's items (ADR
0086). The same words keep them out of the plain mapping's rows, which a
test holds. Only the company's whole amounts are read: a line a report
states only for a part of the company, as Ares states every line of its
own, is the agent's.

Author: Emre Tezel
"""

import re
from collections.abc import Mapping, Set
from functools import cache

from pyvalue.poc.mapping import Reading, Term

# The totals of operating cash flow a report's own sum may have.
OPERATING_TOTALS: tuple[str, ...] = (
    "us-gaap:NetCashProvidedByUsedInOperatingActivities",
    "us-gaap:NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
)

# How the name of a tag for a change in an operating asset or liability
# begins, whatever its vocabulary and its capitals: Lennox writes
# `lii:IncreaseDecreaseinOperatingleaseassetandliabilitynet`.
_CHANGE: str = "increasedecrease"

# Words of a tag the figure's meaning leaves out, whatever its capitals:
# non-cash items (deferred income taxes, the equity funds used during
# construction), restricted cash and investments, investments and trading,
# lending and borrowing, and a broker's receivables and payables. Costco
# tags its deferred income taxes so among its adjustments; read as working
# capital, its fiscal 2026 was 306 million too low (ADR 0085). Read from a
# report's own sum, two kinds more (ADR 0086): a change in cash, which is
# not working capital (Blackstone's cash relinquished with the funds it
# deconsolidated, under its own tag), and the consolidated funds' own items,
# which are not the company's (Carlyle's lines "held at Consolidated
# Funds").
LEFT_OUT: tuple[str, ...] = (
    # Income taxes, payable, receivable, accrued or deferred: the author's
    # rule of 2026-12-24 (ADR 0123). RTX's "Income taxes" of 1,579 million in
    # 2017 was the tax act's one-time tax, and Abbott's of 8,028 million in
    # 2024 mostly a deferred tax; either was several times the rest of the
    # figure. Until then only deferred income taxes were left out (ADR 0085).
    "IncomeTax",
    "DeferredTax",
    # Income taxes under a name without the word (ADR 0134): the tax act's
    # one-time tax on earnings held abroad, owed over eight years, and the
    # taxes a company may yet owe on positions it took in its returns. Amgen
    # prints "Long-term tax liabilities", 7.4 billion of them in 2017;
    # Booking "Long-term U.S. transition tax liability"; Moody's
    # "Unrecognized tax positions and other non-current tax liabilities".
    "TransitionTax",
    "UnrecognizedTax",
    "UncertainTax",
    "NoncurrentTaxLiabilit",
    "AllowanceForEquityFundsUsedDuringConstruction",
    "RestrictedCash",
    "RestrictedInvestments",
    "Securities",
    "FinancialInstruments",
    "LoansHeldForSale",
    "FinanceReceivables",
    # Three more that a company tags with a name that begins
    # ``IncreaseDecrease`` among its adjustments (ADR 0118): the loans PayPal
    # originates for sale, 36.7 billion in 2025 beside working capital of
    # one; Carvana's expense for its tax receivable agreement; Howmet's
    # share-based compensation.
    "FinancingReceivable",
    "TaxReceivableAgreement",
    "ShareBasedCompensation",
    # The author's rule of 2026-12-24 (ADR 0119): a pension or benefit plan's
    # lines are never working capital, since the plan's cost is in the
    # profit already; and a maker's financing of its customers is lending.
    "Pension",
    "Postretirement",
    "RetireeBenefit",
    "DefinedBenefit",
    # The same plans under another word (ADR 0133): IBM prints "Retirement
    # related" in its section under a tag of its own, 936 million of a
    # figure of -8,249 in 2020, and Deere "Retirement benefits". A change in
    # asset retirement obligations is no such line and matches neither.
    "RetirementRelated",
    "RetirementBenefit",
    "CustomerFinanc",
    "LeasingReceivables",
    # The same lending under other words (ADR 0135): HP's "Net investment in
    # leases", the equipment it leases to its customers; PACCAR's "Sales-type
    # finance leases and dealer direct loans on new trucks"; the cash
    # advances Gen Digital and Toast make; Lennar's loans held for
    # investment.
    "NetInvestmentInLeases",
    "DealerDirectLoan",
    "AdvancesHeldForSale",
    "MerchantCashAdvance",
    "LoansHeldForInvestment",
    "Brokerage",
    "BrokerDealer",
    "RepurchaseAgreements",
    "NotesPayable",
    # Two more kinds of lending and investing found by reading every year
    # no page holds (ADR 0126): what a car maker lends its dealers, which
    # Ford prints as "Net change in wholesale and other receivables", and
    # the value of life insurance a company owns, Darden's "(Increase)
    # decrease in trust-owned life insurance value".
    "WholesaleReceivable",
    "LifeInsurance",
    # Borrowing against loans held for sale: CBRE prints the mortgage loans
    # it originates and sells and its "Warehouse lines of credit" among its
    # changes. The loans are left out, so what funds them is too (ADR 0122).
    "WarehouseLine",
    "BookOverdrafts",
    "IncreaseDecreaseInCash",
    "ConsolidatedFund",
)


# What the name of a company's own total of its working-capital changes ends
# with, whatever its vocabulary and its capitals: Marriott prints "Working
# capital changes" as `mar:IncreaseDecreaseInWorkingCapital`. A line of "other
# operating capital, net" is a remainder and no total, and ends otherwise.
# Chevron's ends the same way with a word between,
# `cvx:IncreaseDecreaseinOperatingWorkingCapital`, and its long-term
# receivables and deferred charges printed beside the line were added to it
# until the name was read so (ADR 0126).
# Nothing else may stand between: a line of "other working capital" is a
# part and no total.
_OWN_TOTAL: re.Pattern[str] = re.compile(
    r"increasedecreasein(net|total|operating)*workingcapital(net)?"
)


def is_own_total(tag: str) -> bool:
    """Say whether a tag is a company's own total of its working-capital changes (ADR 0108)."""
    return _OWN_TOTAL.fullmatch(tag.rpartition(":")[2].lower()) is not None


# How a statement names its own total of working capital where the tag is a
# standard one: Chevron's report of 2018 prints "Net decrease (increase) in
# operating working capital" under the standard tag for operating capital,
# and under a tag of its own from 2019 (ADR 0126). Darden prints "Change in
# current assets and liabilities", which is working capital by its meaning,
# with its long-term lines beside it. "Other working capital" is a part.
_NAMES_OWN_TOTAL: re.Pattern[str] = re.compile(
    r"^\W*(net\s+)?((increase|decrease)\s*\(?(increase|decrease)?\)?|changes?)\s+in\s+"
    r"(net\s+)?((operating\s+)?working capital|current assets and liabilities)\b"
    r"|^\W*(operating\s+)?working capital changes\b",
    re.IGNORECASE,
)


def names_own_total(label: str) -> bool:
    """Say whether a statement's words for a line name it the whole change in working capital."""
    return _NAMES_OWN_TOTAL.search(label) is not None


# How a page names income taxes, which are never working capital (ADR
# 0123), and the words such a name is made of. A name with any other word
# names another balance beside the income taxes, "Accrued expenses and
# income taxes payable", or other taxes with them, Chevron's "income and
# other taxes payable", and that line stays.
_TAXES: re.Pattern[str] = re.compile(
    r"income tax|deferred tax|transition tax|unrecognized tax|uncertain tax|tax positions?"
    r"|(?:long[- ]term|non-?current) tax(?:es)? (?:liabilit|payable)",
    re.IGNORECASE,
)
_WORD: re.Pattern[str] = re.compile(r"[a-z]+")
_WORDS_OF_A_TAX_LINE: frozenset[str] = frozenset(
    {
        *("income", "tax", "taxes", "deferred", "accrued", "prepaid", "refundable"),
        *("payable", "receivable", "current", "noncurrent", "non", "long", "term", "net"),
        *("and", "of", "in", "the", "change", "changes", "increase", "decrease"),
        *("federal", "state", "foreign", "us", "u", "s"),
        *("transition", "unrecognized", "uncertain", "position", "positions"),
        *("benefit", "benefits", "asset", "assets", "liability", "liabilities"),
    }
)


def names_income_taxes(label: str) -> bool:
    """Say whether a page's name for a line is income taxes and nothing else."""
    return _TAXES.search(label) is not None and all(
        word in _WORDS_OF_A_TAX_LINE for word in _WORD.findall(label.lower())
    )


# The standard tags of one line for every change in operating assets and
# liabilities, which a statement prints in place of the lines.
_ONE_LINE: frozenset[str] = frozenset(
    {
        "us-gaap:IncreaseDecreaseInOperatingCapital",
        "us-gaap:IncreaseDecreaseInOtherOperatingCapitalNet",
    }
)

# How a cash-flow statement names, under investing, the cash a company
# collected on receivables it sold, and the cash it paid into them (ADR 0137,
# the author's rule). The name tells it and the tag does not: the companies
# use a dozen tags for the line, and PG&E files the purchases and sales of a
# trust's investments under the standard tags for it. Archer-Daniels-Midland
# collected 14,795 million in 2018 and paid in 6,957; T-Mobile collected
# 5,406 million beside an operating cash flow of 3,899.
_COLLECTED: re.Pattern[str] = re.compile(r"\b(?:receipts?|collect\w*|proceeds)\b", re.IGNORECASE)
_PAID_IN: re.Pattern[str] = re.compile(
    r"\b(?:repurchases?|investments? in|payments? to acquire)\b", re.IGNORECASE
)
_SOLD_RECEIVABLES: re.Pattern[str] = re.compile(
    r"sold receivables|sale of receivables|deferred purchase price|\bdpp\b"
    r"|beneficial interests? (?:in securitiz|collected)|retained interests? in securitiz"
    r"|receivable conduits?",
    re.IGNORECASE,
)
# What such words name where the line is another thing: the price of a
# business still owed, a loan's principal, a gain, or the receivable booked
# at the sale, which is no cash.
_NOT_SOLD_RECEIVABLES: re.Pattern[str] = re.compile(
    r"^\W*deferred|acquisition|business|divest|dispos|non-?cash|obtained|principal|\bgain|\bloss",
    re.IGNORECASE,
)


def sold_receivables_weight(label: str) -> int:
    """Say what a page's name for a line does to operating cash under the author's rule (ADR 0137).

    Returns:
        1 where the name says cash collected on receivables the company
        sold, -1 where it says cash paid into them, and 0 for any other
        line.
    """
    if _SOLD_RECEIVABLES.search(label) is None or _NOT_SOLD_RECEIVABLES.search(label):
        return 0
    if _PAID_IN.search(label):
        return -1
    return 1 if _COLLECTED.search(label) else 0


# The standard tags of a change in income taxes, each with the weight that
# takes it out of a figure that holds it: an increase in taxes payable
# released cash, so taking it out adds it back to what was tied up, and an
# increase in a tax receivable the other way.
TAXES_INSIDE_ONE_LINE: Mapping[str, int] = {
    "us-gaap:IncreaseDecreaseInAccruedIncomeTaxesPayable": 1,
    "us-gaap:IncreaseDecreaseInIncomeTaxes": 1,
    "us-gaap:IncreaseDecreaseInIncomeTaxesPayableNetOfIncomeTaxesReceivable": 1,
    "us-gaap:IncreaseDecreaseInIncomeTaxesReceivable": -1,
}


def parts_under(signed: Mapping[str, Set[tuple[str, int]]], total: str) -> set[str]:
    """Every line a report's own sums add into a total, at any depth."""
    found: set[str] = set()
    waiting = [total]
    while waiting:
        for part, _ in signed.get(waiting.pop(), ()):
            if part not in found:
                found.add(part)
                waiting.append(part)
    return found


def is_one_line(tag: str) -> bool:
    """Say whether a tag is one line that stands for all changes in working capital.

    A company's own total of them, or one of the two standard tags for the
    whole change: Coca-Cola prints "Net change in operating assets and
    liabilities" and gives its parts in a note.
    """
    return tag in _ONE_LINE or is_own_total(tag)


def is_change_line(tag: str) -> bool:
    """Say whether a tag is a change in an operating asset or liability, by its name."""
    return tag.rpartition(":")[2].lower().startswith(_CHANGE)


# The words among them that name lending, and what funds it.
_LENDING: tuple[str, ...] = (
    "LoansHeldForSale",
    "FinanceReceivables",
    "FinancingReceivable",
    "CustomerFinanc",
    "LeasingReceivables",
    "WholesaleReceivable",
    "WarehouseLine",
    "NetInvestmentInLeases",
    "DealerDirectLoan",
    "AdvancesHeldForSale",
    "MerchantCashAdvance",
    "LoansHeldForInvestment",
)

# How a page names a line of lending under a tag that does not say so, and
# the words such a name is made of. Rollins prints "Financing receivables",
# what its customers owe on the plans it finances, under a standard tag for
# other receivables (ADR 0135). A name that joins lending with another
# balance is not such a line: IBM's "Receivables (including financing
# receivables)", Deere's "Trade, notes and financing receivables related to
# sales".
_LENDING_NAME: re.Pattern[str] = re.compile(
    r"financ(?:e|ed|ing) receivable|net investment in leases|loans held for|dealer direct loans"
    r"|cash advances",
    re.IGNORECASE,
)
_WORDS_OF_A_LENDING_LINE: frozenset[str] = frozenset(
    {
        *("financing", "finance", "financed", "receivable", "receivables", "net", "investment"),
        *("leases",),
        *("loans", "held", "for", "sale", "dealer", "direct", "cash", "advances", "customer"),
        *("sales", "type", "on", "new", "trucks", "from", "related", "to", "integrated"),
        *("and", "of", "in", "the", "change", "changes", "increase", "decrease"),
    }
)


def names_lending(label: str) -> bool:
    """Say whether a page's name for a line is lending and nothing else (ADR 0135)."""
    return _LENDING_NAME.search(label) is not None and all(
        word in _WORDS_OF_A_LENDING_LINE for word in _WORD.findall(label.lower())
    )


def is_lending(tag: str) -> bool:
    """Say whether a tag names lending, which is never working capital (ADR 0085, ADR 0128)."""
    name = tag.lower()
    return any(word.lower() in name for word in _LENDING)


# The word among them for income taxes, and what a tag's name says of taxes
# that are none: Texas Pacific Land's "Accrued taxes other than income
# taxes" are property and production taxes.
_INCOME_TAX: str = "IncomeTax"
_NOT_INCOME_TAXES: str = "otherthanincometax"


def _only_words_of_a_tax_line(stretch: str) -> bool:
    """Say whether a stretch of a name, written without spaces, is words of a tax line alone."""
    longest = max(len(word) for word in _WORDS_OF_A_TAX_LINE)
    # The places in the stretch a run of tax-line words can end at.
    reached = {0}
    for end in range(1, len(stretch) + 1):
        if any(
            start in reached and stretch[start:end] in _WORDS_OF_A_TAX_LINE
            for start in range(max(0, end - longest), end)
        ):
            reached.add(end)
    return len(stretch) in reached


@cache
def _names_another_balance(tag: str) -> bool:
    """Say whether a tag that names income taxes names another balance beside them.

    The author's rule leaves out a line that names income taxes and nothing
    else (ADR 0123), and a page's name that joins them with another balance
    stays. A tag's name is read the same way (ADR 0132): AMETEK's "Payables,
    accruals and income taxes", Take-Two's "Accounts payable, accrued
    expenses, income taxes payable and other liabilities" and Corteva's
    "Accrued interest and income taxes" are lines of working capital, and
    Take-Two's figure for fiscal 2026 was 642 million without its line and
    is 1,007 million with it.

    A name joins balances with "and", so it names another balance where one
    of the stretches "and" parts it into speaks of no tax and is more than
    words of a tax line: "income taxes payable and receivable" is one
    balance. The name is not split into words: Corteva's is written
    `Increasedecreaseinaccruedinterestandincometaxes`, with no capital to
    split at. A name without "and" stays out, as "Liability for uncertainty
    in income taxes" and "Income taxes paid on disposition of business"
    must.
    """
    name = tag.rpartition(":")[2].lower()
    if _NOT_INCOME_TAXES in name:
        return True
    return any(
        stretch and "tax" not in stretch and not _only_words_of_a_tax_line(stretch)
        for stretch in name.split("and")
    )


def is_left_out(tag: str) -> bool:
    """Say whether the figure's meaning leaves a tag out (ADR 0085)."""
    name = tag.lower()
    return any(
        word.lower() in name and not (word == _INCOME_TAX and _names_another_balance(tag))
        for word in LEFT_OUT
    )


def own_sum_reading(
    signed: Mapping[str, Set[tuple[str, int]]],
    lines: Set[str],
    labels: Mapping[str, str] | None = None,
) -> Reading | None:
    """Return the way a report's own sum gives working capital added; None where it gives none.

    Args:
        signed: The report's own sums: for each total, its parts with the
            sign each is added with (``ReportView.signed``). They hold the
            sums of every statement.
        lines: The lines the report's cash-flow statement shows. Only they
            are gone through and taken, so the sum of net income, which
            operating cash flow starts from, is not followed into the income
            statement. Empty where the statement was not told apart; then
            every line is.
        labels: The words the statement prints for its lines, by tag, where
            they are known: a line they name the whole change in working
            capital is the company's own total, whatever its tag.

    Returns:
        One way to read the figure: every change line the sum of operating
        cash flow adds, at any depth, each with the opposite of the sign it
        is added with, and any of them enough. A change line that is itself
        a sum of others is taken whole, so its parts are not added a second
        time; a line of another kind that is a sum is gone through. Where
        one of the lines is the company's own total of its working-capital
        changes, that line alone (ADR 0108). None where the report has no
        such sum, or the sum adds no change line.
    """
    total = next((each for each in OPERATING_TOTALS if each in signed), None)
    if total is None:
        return None
    found: dict[str, int] = {}
    # Each total once, with the sign it reaches the sum of operating cash
    # flow with; a report's sums are a tree, and this guards against one
    # that is not.
    waiting: list[tuple[str, int]] = [(total, 1)]
    seen: set[str] = {total}
    while waiting:
        tag, sign = waiting.pop()
        for part, weight in sorted(signed.get(tag, ())):
            if part in seen or (lines and part not in lines):
                continue
            seen.add(part)
            if is_change_line(part):
                if not is_left_out(part):
                    found[part] = sign * weight
            else:
                waiting.append((part, sign * weight))
    if not found:
        return None
    # Where the company prints a total of its working-capital changes, that
    # line is the figure, and the lines beside it are what the company
    # itself keeps out of its working capital: Marriott's loyalty programme
    # and its contract acquisition costs (ADR 0108).
    totals = {
        tag: sign
        for tag, sign in found.items()
        if is_own_total(tag) or names_own_total((labels or {}).get(tag, ""))
    }
    if totals:
        found = totals
    # An increase the cash-flow statement takes away is money tied up: the
    # figure takes each line with the opposite of its sign in the sum.
    return Reading(tuple(Term(tag, -sign) for tag, sign in sorted(found.items())), 1)
