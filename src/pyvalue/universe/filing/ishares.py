"""The adapter for iShares' funds.

It carries what is particular to an iShares filing: the identifier the form
calls "other", which iShares labels "Internal", is the SEDOL of the line
wherever the line is not a US one, and merely repeats the CUSIP where it is
(ADR 0044). The SEDOL is the one thing in the filing that says on which
market the fund holds a share, so the adapter hands it to the load.

iShares has a holdings file of its own as well. It is not read: it names a
security by ticker and name alone, and it shows the latest day only
(ADR 0039).

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.identifiers import is_valid_sedol
from pyvalue.universe.errors import UniverseError
from pyvalue.universe.filing.holdings import FundHoldings, HoldingLine
from pyvalue.universe.filing.nport import FiledLine
from pyvalue.universe.funds import FundDefinition

# The form's two categories for shares: common and preferred.
_SHARE_CATEGORIES: frozenset[str] = frozenset({"EC", "EP"})

# A line held in US dollars is a US line, and there the internal identifier
# repeats the CUSIP. A few lines in dollars trade elsewhere and do carry a
# SEDOL; they are too few to tell anything.
_US_DOLLAR: str = "USD"

# How many in a hundred of the share lines not held in US dollars must carry
# a valid SEDOL for the adapter to go on trusting the field. In the filings
# of 2026 it is every one of them.
_MIN_SEDOL_PERCENT: int = 98


def sedol_of(line: FiledLine) -> str | None:
    """Return the SEDOL an iShares line carries, or ``None``.

    Args:
        line: One line of an iShares filing.

    Returns:
        The line's internal identifier when it is a valid SEDOL, check digit
        included. ``None`` for a US line, whose internal identifier is its
        CUSIP, and for a line that gives none.
    """
    identifier = line.other_identifier
    return identifier if identifier is not None and is_valid_sedol(identifier) else None


def check_identifier_meaning(fund_code: str, filed: Sequence[FiledLine]) -> None:
    """Stop if the internal identifier no longer looks like a SEDOL.

    iShares does not label the field as a SEDOL, and a check digit alone
    proves little: one random code in ten carries the right one. What makes
    the reading safe is that the field holds a valid SEDOL on every share
    line that is not a US one. If that stops being so, iShares has changed
    what it files there, and storing the value as a SEDOL would be wrong.

    Args:
        fund_code: The fund, for the message.
        filed: The lines of the fund's filing.

    Raises:
        UniverseError: If fewer than 98 in a hundred of the lines in the
            form's two share categories that are not held in US dollars
            carry a valid SEDOL. A filing with no such line passes.
    """
    checked = [
        line for line in filed if line.category in _SHARE_CATEGORIES and line.currency != _US_DOLLAR
    ]
    with_sedol = sum(1 for line in checked if sedol_of(line) is not None)
    if with_sedol * 100 < _MIN_SEDOL_PERCENT * len(checked):
        raise UniverseError(
            f"{fund_code}: only {with_sedol:,} of {len(checked):,} share lines not held in US "
            f"dollars carry a valid SEDOL as their internal identifier, fewer than "
            f"{_MIN_SEDOL_PERCENT} in a hundred; the identifier in this filing may no longer be "
            "a SEDOL"
        )


def ishares_holdings(fund: FundDefinition, filed: Sequence[FiledLine]) -> FundHoldings:
    """Return an iShares fund's holdings as common lines.

    Args:
        fund: The fund.
        filed: The lines of the fund's SEC filing, in order.

    Returns:
        One common line per filed line, in the same order, with the SEDOL
        where the line carries one. No country is handed over: the country
        an iShares filing gives is where the issuer is registered, not where
        the line trades, and nothing reads it (ADR 0044).

    Raises:
        UniverseError: If the internal identifier no longer looks like a
            SEDOL on the lines where it should be one.
    """
    check_identifier_meaning(fund.code, filed)
    return FundHoldings(
        fund=fund,
        lines=tuple(
            HoldingLine(
                number=line.number,
                issuer_name=line.issuer_name,
                title=line.title,
                lei=line.lei,
                isin=line.isin,
                cusip=line.cusip,
                category=line.category,
                category_label=line.category_label,
                currency=line.currency,
                sedol=sedol_of(line),
            )
            for line in filed
        ),
    )
