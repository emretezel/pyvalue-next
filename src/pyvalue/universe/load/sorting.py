"""Sorting: what happens to each line of a filing (ADR 0006).

The first of the load's three parts, and a pure one. It decides for every
line whether it is left out, is an ordinary security or is a depositary
receipt, and reads a line as the decisions say it is to be read. It needs no
database, so a filing the load cannot handle is refused before a transaction
is opened.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from pyvalue.identifiers import is_valid_isin, is_valid_lei
from pyvalue.universe.errors import UniverseError
from pyvalue.universe.filing.holdings import FundHoldings, HoldingLine
from pyvalue.universe.filing.nport import CONDITIONAL_CATEGORY
from pyvalue.universe.load.receipts import is_receipt
from pyvalue.universe.load.result import NotLoadedLine, NotLoadedReason

# The form's category codes for debt and for the six kinds of derivative. A
# line in one of them is not loaded, even when it carries an ISIN (ADR 0006).
_DEBT_OR_DERIVATIVE: frozenset[str] = frozenset({"DBT", "DCO", "DCR", "DE", "DFE", "DIR", "DO"})

# Categories whose lines are loaded when they have a valid ISIN: common and
# preferred equity, short-term investment vehicles (a fund's cash; where a
# cash fund carries an ISIN, a decision keeps it out), and whatever a filer
# puts in the conditional category.
_LOADABLE: frozenset[str] = frozenset({"EC", "EP", "STIV", CONDITIONAL_CATEGORY})


def name_key(name: str) -> str:
    """Return the form in which two company names are compared.

    Upper and lower case and spacing are ignored and nothing else is:
    punctuation counts, because looser matching joins different companies
    (ADR 0006: Pfizer Inc and Pfizer Ltd, Humana Inc and Humana AB).
    """
    return " ".join(name.casefold().split())


@dataclass(frozen=True, slots=True)
class Candidate:
    """A line that can be loaded: it has a valid ISIN and is not debt or a derivative.

    Attributes:
        fund: The ticker of the fund whose filing holds the line.
        line: The line as filed.
        isin: The line's ISIN, known to be valid.
        lei: The legal-entity identifier the line is read as carrying: the
            decided one when there is a decision for the security, else the
            filed one when it is valid, else ``None`` (a missing one, or a
            placeholder such as ``N/A``).
        name: The company name the line is read as carrying, as it would be
            stored: the decided one when there is a decision for the security,
            else the filed issuer name with runs of spaces reduced to one.
        key: That name as it is compared.
        named: Whether the name comes from a decision. The company such a
            line belongs to is given the name (ADR 0012).
        swapped: Whether ``isin`` is the ordinary share that a decision names
            for the receipt the fund filed (ADR 0015). Such a line is an
            ordinary line, whatever its title or label says.
    """

    fund: str
    line: HoldingLine
    isin: str
    lei: str | None
    name: str
    key: str
    named: bool
    swapped: bool


@dataclass(frozen=True, slots=True)
class SortedLines:
    """Every line of every filing, sorted into what happens to it.

    Attributes:
        lines_read: How many lines there were.
        ordinary: The lines of securities that are not receipts, in the order
            of the filings.
        receipts: The lines of receipts, one group per ISIN, groups in the
            order their ISIN first appears.
        left_out: The lines that cannot be loaded at all.
        lei_decisions_used: How many securities with a decided identifier
            occur among the lines.
        name_decisions_used: How many securities with a decided name occur
            among the lines.
        exclusions_used: How many securities that a decision keeps out occur
            among the lines.
        ordinary_shares_used: How many receipts that a decision reads as
            their ordinary share occur among the lines.
    """

    lines_read: int
    ordinary: tuple[Candidate, ...]
    receipts: tuple[tuple[Candidate, ...], ...]
    left_out: tuple[NotLoadedLine, ...]
    lei_decisions_used: int
    name_decisions_used: int
    exclusions_used: int
    ordinary_shares_used: int


def sort_lines(
    funds: Sequence[FundHoldings],
    decided: Mapping[str, str],
    named: Mapping[str, str],
    excluded: frozenset[str],
    ordinary_of: Mapping[str, str],
) -> SortedLines:
    """Decide for every line whether it is left out, ordinary or a receipt.

    Args:
        funds: The funds, in the order of loading.
        decided: The decided legal-entity identifier of each ISIN that has one.
        named: The decided company name of each ISIN that has one.
        excluded: The ISINs that a decision keeps out of the universe.
        ordinary_of: For each receipt that a decision reads as its ordinary
            share, the ISIN of that share.

    Raises:
        UniverseError: If a line is in a category the load has no rule for.
    """
    lines_read = 0
    candidates: list[Candidate] = []
    left_out: list[NotLoadedLine] = []
    excluded_held: set[str] = set()
    swapped_held: set[str] = set()
    for holdings in funds:
        fund = holdings.fund.code
        for line in holdings.lines:
            lines_read += 1
            if line.category in _DEBT_OR_DERIVATIVE:
                left_out.append(NotLoadedLine(fund, line, NotLoadedReason.DEBT_OR_DERIVATIVE))
            elif line.category not in _LOADABLE:
                # Loading it would be a guess and so would leaving it out.
                # No fund files such a line today.
                raise UniverseError(
                    f"{fund} line {line.number} ({line.issuer_name}) is in category "
                    f"'{line.category}', which the load has no rule for"
                )
            elif line.isin is None or not is_valid_isin(line.isin):
                left_out.append(NotLoadedLine(fund, line, NotLoadedReason.NO_VALID_ISIN))
            elif line.isin in excluded:
                # Asked last, so a line that is left out anyway keeps the
                # reason the filing itself gives. Taken out here, before the
                # receipts are sorted, the line is not a line of its company
                # in the receipt rule either (ADR 0013).
                left_out.append(NotLoadedLine(fund, line, NotLoadedReason.EXCLUDED_BY_DECISION))
                excluded_held.add(line.isin)
            else:
                # A receipt with a known ordinary share is read as that share
                # (ADR 0015). From here on the line is a line of the share:
                # the other decisions are looked up by its ISIN too.
                swapped = line.isin in ordinary_of
                isin = ordinary_of.get(line.isin, line.isin)
                if swapped:
                    swapped_held.add(line.isin)
                lei = line.lei if line.lei is not None and is_valid_lei(line.lei) else None
                # A decision overrules what the fund filed, for the identifier
                # (ADR 0010) and for the name (ADR 0012).
                name = named.get(isin, " ".join(line.issuer_name.split()))
                candidates.append(
                    Candidate(
                        fund=fund,
                        line=line,
                        isin=isin,
                        lei=decided.get(isin, lei),
                        name=name,
                        key=name_key(name),
                        named=isin in named,
                        swapped=swapped,
                    )
                )

    # A security is a receipt when any of its lines says so. One fund may label
    # a receipt that another files as plain common shares, and it is the same
    # security in both.
    # A line read as an ordinary share is not asked: its wording is the
    # receipt's. And a share a decision names as ordinary is ordinary in every
    # fund's filing.
    receipt_isins = {
        candidate.isin
        for candidate in candidates
        if not candidate.swapped and is_receipt(candidate.line)
    } - set(ordinary_of.values())
    receipt_groups: dict[str, list[Candidate]] = {}
    ordinary: list[Candidate] = []
    for candidate in candidates:
        if candidate.isin in receipt_isins:
            receipt_groups.setdefault(candidate.isin, []).append(candidate)
        else:
            ordinary.append(candidate)
    loadable_isins = {candidate.isin for candidate in candidates}
    return SortedLines(
        lines_read=lines_read,
        ordinary=tuple(ordinary),
        receipts=tuple(tuple(group) for group in receipt_groups.values()),
        left_out=tuple(left_out),
        lei_decisions_used=len(decided.keys() & loadable_isins),
        name_decisions_used=len(named.keys() & loadable_isins),
        exclusions_used=len(excluded_held),
        ordinary_shares_used=len(swapped_held),
    )
