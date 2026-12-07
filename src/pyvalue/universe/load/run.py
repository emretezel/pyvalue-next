"""The load itself: sorting, placing and recording, saved whole or not at all.

This is the function the rest of pyvalue calls. It checks that the decisions
do not contradict each other, sorts the lines, and then places and records
them in one unit of work, so a load is saved whole or not at all (ADR 0009).
The three parts are in the modules beside this one; what the load does, rule
by rule, is described where the package is.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence, Set

from pyvalue.db import Database
from pyvalue.errors import REBUILD_STEPS
from pyvalue.universe.decisions.added import Addition
from pyvalue.universe.decisions.excluded import Exclusion
from pyvalue.universe.decisions.lei import LeiDecision
from pyvalue.universe.decisions.name import NameDecision
from pyvalue.universe.decisions.ordinary_share import OrdinaryShare
from pyvalue.universe.errors import UniverseError
from pyvalue.universe.filing.holdings import FundHoldings
from pyvalue.universe.load.placing import Placer
from pyvalue.universe.load.recording import record
from pyvalue.universe.load.result import LoadResult, NotLoadedLine, NotLoadedReason
from pyvalue.universe.load.sorting import Candidate, name_key, sort_lines

# What the load says when the database holds a security it is no longer to
# hold. Taking a row out would be the load's first delete, with rules of its
# own for a company left without securities; a rebuild does it in seconds.
_REBUILD: str = f"The load does not delete rows, so the database has to be rebuilt: {REBUILD_STEPS}"


def _refuse_contradictions(
    decided_on: Set[str],
    excluded: frozenset[str],
    ordinary_of: Mapping[str, str],
    added: Set[str],
) -> None:
    """Stop the load when the decisions files say two things about one security.

    Each file is checked on its own when it is read. What no single reader
    can see is a security that two files treat differently. Left in, such a
    row could never apply and would mislead whoever reads the files.

    Args:
        decided_on: The ISINs that have an identifier or a name decision.
        excluded: The ISINs that are kept out of the universe.
        ordinary_of: For each receipt read as its ordinary share, that share.
        added: The ISINs on the hand-kept list.

    Raises:
        UniverseError: Naming the securities and what the files say of them.
    """
    receipts = ordinary_of.keys()
    checks: tuple[tuple[Set[str], str], ...] = (
        (
            excluded & decided_on,
            "kept out of the universe by one decisions file and given an identifier or a "
            "name by another",
        ),
        (
            excluded & receipts,
            "kept out of the universe by one decisions file and read as an ordinary share "
            "by another",
        ),
        (
            receipts & decided_on,
            "read as an ordinary share, so a decision on the identifier or the name has to "
            "be keyed by that share",
        ),
        (
            set(ordinary_of.values()) & (receipts | excluded),
            "named as an ordinary share by one row and listed as a receipt or kept out of "
            "the universe by another",
        ),
        (
            added & excluded,
            "added to the universe by one decisions file and kept out of it by another",
        ),
        (
            # Left in, the first load would add the security and every later
            # one would refuse the database for holding a paired receipt.
            added & receipts,
            "added to the universe by one decisions file and read as an ordinary share by another",
        ),
        (
            # The hand-kept list states the name and the identifier itself:
            # one fact, one place.
            added & decided_on,
            "on the hand-kept list, which states the name and the identifier itself, and "
            "given an identifier or a name by another decisions file",
        ),
    )
    for isins, what in checks:
        if isins:
            raise UniverseError(
                f"{', '.join(sorted(isins))}: {what}; the files contradict each other"
            )


def load_holdings(
    database: Database,
    funds: Sequence[FundHoldings],
    lei_decisions: Sequence[LeiDecision] = (),
    name_decisions: Sequence[NameDecision] = (),
    exclusions: Sequence[Exclusion] = (),
    ordinary_shares: Sequence[OrdinaryShare] = (),
    additions: Sequence[Addition] = (),
) -> LoadResult:
    """Load the holdings of the funds into the database.

    Companies and instruments are added by the steps of ADR 0006: lines that
    are debt, derivatives or without a valid ISIN are left out; ordinary
    securities are loaded in the order of the funds; a depositary receipt is
    loaded only when no ordinary line of this run belongs to a company with
    its identifier or its name, or carries its name itself (ADR 0014).

    Decisions overrule the filings, on legal-entity identifiers (ADR 0010)
    and on company names (ADR 0012): first the company of every decided
    security already loaded is given its decided identifier or name, then the
    lines are placed, a line of a decided security being read as carrying the
    decided value.

    A security that a decision keeps out of the universe is not loaded
    (ADR 0013). A receipt that a decision pairs with its ordinary share is
    loaded as that share (ADR 0015). The load never deletes: a database that
    already holds a security of either kind is refused and has to be rebuilt.

    A security of the hand-kept list is added after every line of the funds
    (ADR 0039, ADR 0044): it joins a company by the same rules, or starts
    one, and gets an instrument and no holding line. The receipt rule does
    not see it, so it never changes what happens to a line of a fund.

    The funds and their lines are recorded as well (ADR 0017, ADR 0021): one
    ``fund`` row per fund, and one ``holding`` row per line that was loaded.
    A line that was not loaded gets no row; it is in the result, and in the
    output file written from it. A fund's rows are a copy of the loaded part
    of its filing, so each load replaces them as a whole.

    Everything is written in one unit of work. Loading the same holdings
    with the same decisions again changes nothing: no company or instrument
    is added, and the rows of ``fund`` and ``holding`` come out the same.

    Args:
        database: The database to load into.
        funds: The funds, in the order they are to be loaded. The first fund
            that names a company decides how its name is stored.
        lei_decisions: The decisions on legal-entity identifiers, at most
            one per ISIN. None by default.
        name_decisions: The decisions on company names, at most one per ISIN.
            None by default.
        exclusions: The securities that are kept out of the universe. None by
            default.
        ordinary_shares: The receipts that are read as their ordinary share,
            at most one decision per receipt. None by default.
        additions: The securities added by hand, at most one row per ISIN.
            None by default.

    Returns:
        What the load did, including the lines it did not load and the cases
        it left for the agent.

    Raises:
        UniverseError: If a line is in a category the load has no rule for,
            two decisions of one kind are about the same ISIN, two name
            decisions call one company by different names, the decisions
            files contradict each other about a security, a fund holds a
            security of the hand-kept list, a row of that list contradicts
            the database, or the database already holds a security that is
            kept out or read as its ordinary share. Nothing is written.
        DatabaseError: If the database is not ready or refuses a row. Nothing
            is written.
    """
    # Sorting comes first and needs no database, so a filing the load cannot
    # handle is refused before a transaction is even opened.
    decided = {decision.isin: decision.lei for decision in lei_decisions}
    if len(decided) != len(lei_decisions):
        raise UniverseError("two decisions are about the same ISIN; a security has one issuer")
    named = {decision.isin: decision.name for decision in name_decisions}
    if len(named) != len(name_decisions):
        raise UniverseError("two name decisions are about the same ISIN; a company has one name")
    excluded = frozenset(exclusion.isin for exclusion in exclusions)
    ordinary_of = {decision.isin: decision.ordinary_isin for decision in ordinary_shares}
    if len(ordinary_of) != len(ordinary_shares):
        raise UniverseError(
            "two decisions name an ordinary share for the same receipt; a receipt stands for one"
        )
    added = frozenset(addition.isin for addition in additions)
    if len(added) != len(additions):
        raise UniverseError(
            "two rows of the hand-kept list are about the same ISIN; a security is added once"
        )
    _refuse_contradictions(decided.keys() | named.keys(), excluded, ordinary_of, added)
    lines = sort_lines(funds, decided, named, excluded, ordinary_of)
    # A security a fund holds needs no row, and the row would hide the day
    # the fund sells it (ADR 0039). Asked of the ISIN each line is read as, so
    # a share held through a paired receipt counts as held.
    held_and_added = [
        candidate
        for candidate in (*lines.ordinary, *(line for group in lines.receipts for line in group))
        if candidate.isin in added
    ]
    if held_and_added:
        where = ", ".join(
            f"{candidate.isin} ({candidate.fund} line {candidate.line.number})"
            for candidate in held_and_added
        )
        raise UniverseError(
            f"the hand-kept list names a security a fund holds: {where}. Take its row out of "
            "added.csv"
        )
    not_loaded = list(lines.left_out)
    receipts_kept = 0
    receipts_not_loaded = 0
    # Report in the order of the filings, whatever order the steps reach the
    # lines in.
    fund_order = {holdings.fund.code: position for position, holdings in enumerate(funds)}

    with database.unit_of_work() as work:
        placer = Placer(work)
        # Saying so beats leaving the rows in silently (ADR 0013, ADR 0015).
        held = placer.held(excluded)
        if held:
            raise UniverseError(
                f"{database.path} holds securities that a decision keeps out of the universe: "
                f"{', '.join(held)}. {_REBUILD}"
            )
        held = placer.held(frozenset(ordinary_of))
        if held:
            raise UniverseError(
                f"{database.path} holds receipts that a decision reads as their ordinary share: "
                f"{', '.join(held)}. {_REBUILD}"
            )
        # Decisions first, so that every line below is compared with the
        # identifiers and names as they have been decided (ADR 0010, ADR 0012).
        placer.settle(lei_decisions)
        placer.settle_names(name_decisions)

        # Step 4 of ADR 0006: ordinary lines. The companies they belong to are
        # what "already in the universe through its own shares" means below.
        own_share_companies: set[int] = set()
        placed: list[Candidate] = []
        for candidate in lines.ordinary:
            own_share_companies.add(placer.place(candidate))
            placed.append(candidate)
        own_share_leis = {
            company.lei
            for company in map(placer.company, own_share_companies)
            if company.lei is not None
        }
        own_share_names = {
            name_key(placer.company(company_id).name) for company_id in own_share_companies
        }
        # The stored name is one fund's spelling. Another fund's line for the
        # same share joined by its ISIN, and its spelling was dropped, yet
        # that fund files the very same spelling on the company's receipt. So
        # every name an ordinary line carries counts as a name of its company
        # (ADR 0014).
        own_share_names.update(candidate.key for candidate in lines.ordinary)

        # Step 5: a receipt stands in for its company only when the company
        # has no line of its own.
        for group in lines.receipts:
            if any(
                candidate.lei in own_share_leis or candidate.key in own_share_names
                for candidate in group
            ):
                receipts_not_loaded += 1
                not_loaded.extend(
                    NotLoadedLine(
                        candidate.fund,
                        candidate.line,
                        NotLoadedReason.RECEIPT_COMPANY_ALREADY_LOADED,
                    )
                    for candidate in group
                )
            else:
                receipts_kept += 1
                for candidate in group:
                    placer.place(candidate)
                    placed.append(candidate)

        # The hand-kept list comes last (ADR 0044): a company that a fund
        # also names keeps the fund's spelling, and a row that is added later
        # gives the database a rebuild would give.
        for addition in additions:
            placer.add_by_hand(addition)

        # Recording (ADR 0017, ADR 0021). Every instrument exists by now.
        rows = record(work, funds, placed, placer.instrument_id)
        # Read back, not counted from this run's rows: the table may hold the
        # lines of a fund that an earlier version of the load knew. A security
        # added by hand has no line and is accounted for all the same, so
        # that what is left over is only what a rebuild would remove.
        accounted_for = {row.instrument_id for row in work.holdings.all()}
        accounted_for.update(placer.instrument_id(addition.isin) for addition in additions)
        instruments_left_over = placer.instrument_count - len(accounted_for)

    return LoadResult(
        lines_read=lines.lines_read,
        securities=len({candidate.isin for candidate in lines.ordinary}) + len(lines.receipts),
        receipts_recognised=len(lines.receipts),
        receipts_kept=receipts_kept,
        receipts_not_loaded=receipts_not_loaded,
        companies_added=placer.companies_added,
        instruments_added=placer.instruments_added,
        joined_by_lei=placer.joined_by_lei,
        joined_by_name=placer.joined_by_name,
        leis_filled=placer.leis_filled,
        leis_corrected=placer.leis_corrected,
        lei_decisions_used=lines.lei_decisions_used,
        name_decisions_used=lines.name_decisions_used,
        companies_renamed=placer.companies_renamed,
        exclusions_used=lines.exclusions_used,
        ordinary_shares_used=lines.ordinary_shares_used,
        added_by_hand=len(additions),
        companies=placer.company_count,
        instruments=placer.instrument_count,
        holdings_stored=len(rows),
        holdings_with_sedol=sum(1 for row in rows if row.sedol is not None),
        instruments_left_over=instruments_left_over,
        not_loaded=tuple(
            sorted(not_loaded, key=lambda entry: (fund_order[entry.fund], entry.line.number))
        ),
        agent_cases=tuple(
            sorted(placer.agent_cases, key=lambda case: (fund_order[case.fund], case.line.number))
        ),
    )
