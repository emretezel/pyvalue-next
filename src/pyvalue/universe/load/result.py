"""What a load reports: its counts, the lines it did not load, the cases it left for an agent.

Author: Emre Tezel
"""

from dataclasses import dataclass
from enum import StrEnum

from pyvalue.db import Company
from pyvalue.universe.filing.holdings import HoldingLine


class NotLoadedReason(StrEnum):
    """Why a holdings line was not loaded."""

    DEBT_OR_DERIVATIVE = "debt_or_derivative"
    NO_VALID_ISIN = "no_valid_isin"
    RECEIPT_COMPANY_ALREADY_LOADED = "receipt_company_already_loaded"
    EXCLUDED_BY_DECISION = "excluded_by_decision"


class AgentCaseReason(StrEnum):
    """Why a holdings line needs a decision the load does not take."""

    DIFFERENT_LEI = "different_lei"
    LEI_BELONGS_TO_ANOTHER_COMPANY = "lei_belongs_to_another_company"


@dataclass(frozen=True, slots=True)
class NotLoadedLine:
    """A holdings line that was not loaded, and why.

    Attributes:
        fund: The ticker of the fund whose filing holds the line.
        line: The line.
        reason: Why it was not loaded.
    """

    fund: str
    line: HoldingLine
    reason: NotLoadedReason


@dataclass(frozen=True, slots=True)
class AgentCase:
    """A holdings line that contradicts the database, for an agent to decide.

    Attributes:
        fund: The ticker of the fund whose filing holds the line.
        line: The line.
        reason: What the contradiction is.
        company: The company the line's ISIN already belongs to.
        lei_owner: The company that carries the line's legal-entity
            identifier, when there is one. It is never ``company`` itself.
    """

    fund: str
    line: HoldingLine
    reason: AgentCaseReason
    company: Company
    lei_owner: Company | None


@dataclass(frozen=True, slots=True)
class LoadResult:
    """What one load did.

    Attributes:
        lines_read: Lines in all filings, whatever their category.
        securities: Distinct valid ISINs among the lines that are not debt or
            derivatives and not kept out by a decision.
        receipts_recognised: Of those securities, the depositary receipts.
        receipts_kept: Receipts whose company has no other line, so the
            receipt stands for the company and is placed like any security.
        receipts_not_loaded: Receipts of a company that is in the universe
            through its own shares.
        companies_added: Companies this load added.
        instruments_added: Instruments this load added.
        joined_by_lei: New instruments put under an existing company because
            the legal-entity identifier matched.
        joined_by_name: New instruments put under an existing company because
            the name matched.
        leis_filled: Companies without a legal-entity identifier that got one,
            from a line of a security already loaded or from a decision.
        leis_corrected: Companies whose legal-entity identifier a decision
            replaced by another.
        lei_decisions_used: Decisions on legal-entity identifiers about a
            security that these filings hold.
        name_decisions_used: Decisions on company names about a security that
            these filings hold.
        companies_renamed: Companies that a decision gave another name.
        exclusions_used: Securities these filings hold that a decision keeps
            out of the universe.
        ordinary_shares_used: Receipts these filings hold whose lines a
            decision reads as lines of their ordinary share.
        added_by_hand: Securities on the hand-kept list. The same on every
            run: a security that was added on an earlier run counts too.
        companies: Companies in the database after the load.
        instruments: Instruments in the database after the load.
        holdings_stored: Holding lines the load wrote: every line that
            became, or met, an instrument.
        holdings_with_sedol: Of those, the lines that carry a SEDOL.
        instruments_left_over: Instruments in the database that no holding
            line points at and that are not on the hand-kept list. None after
            a rebuild; a database loaded from an earlier filing keeps the
            securities the fund has since sold, and has to be rebuilt.
        not_loaded: Every line that was not loaded, in the order of the
            filings.
        agent_cases: Every case for the agent, in the order of the filings.
    """

    lines_read: int
    securities: int
    receipts_recognised: int
    receipts_kept: int
    receipts_not_loaded: int
    companies_added: int
    instruments_added: int
    joined_by_lei: int
    joined_by_name: int
    leis_filled: int
    leis_corrected: int
    lei_decisions_used: int
    name_decisions_used: int
    companies_renamed: int
    exclusions_used: int
    ordinary_shares_used: int
    added_by_hand: int
    companies: int
    instruments: int
    holdings_stored: int
    holdings_with_sedol: int
    instruments_left_over: int
    not_loaded: tuple[NotLoadedLine, ...]
    agent_cases: tuple[AgentCase, ...]

    def not_loaded_for(self, reason: NotLoadedReason) -> int:
        """Return how many lines were not loaded for the given reason."""
        return sum(1 for entry in self.not_loaded if entry.reason is reason)
