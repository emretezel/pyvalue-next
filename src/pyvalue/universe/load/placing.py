"""Placing: the company and the instrument of each line (ADR 0006).

The second of the load's three parts, and the one that decides. It finds or
adds the company of a line and adds its instrument, gives a company the
identifier or the name a decision gives it (ADR 0010, ADR 0012), adds the
securities of the hand-kept list (ADR 0044), and leaves a case for an agent
where a line contradicts the database.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import replace

from pyvalue.db import Company, UnitOfWork
from pyvalue.universe.decisions.added import Addition
from pyvalue.universe.decisions.lei import LeiDecision
from pyvalue.universe.decisions.name import NameDecision
from pyvalue.universe.errors import UniverseError
from pyvalue.universe.load.result import AgentCase, AgentCaseReason
from pyvalue.universe.load.sorting import Candidate, name_key


class Placer:
    """Finds or adds the company of a line and adds its instrument.

    It reads both tables once and then answers every lookup from memory. Two
    reasons: comparing names is a business rule and so cannot be a query in a
    repository (ADR 0008), and a query per line would mean tens of thousands
    of them. Every change it makes goes through the repositories of its unit
    of work, and it keeps its own picture in step with them.
    """

    def __init__(self, work: UnitOfWork) -> None:
        """Read the companies and instruments the database already holds."""
        self._work = work
        self._companies: dict[int, Company] = {}
        self._company_by_lei: dict[str, int] = {}
        # Only companies without an identifier are found by name (ADR 0006).
        self._company_by_name: dict[str, int] = {}
        for company in work.companies.all():
            self._remember(company)
        self._company_of_isin: dict[str, int] = {}
        # The id of each instrument, which is what a holding line points at.
        self._instrument_of_isin: dict[str, int] = {}
        for instrument in work.instruments.all():
            self._company_of_isin[instrument.isin] = instrument.company_id
            self._instrument_of_isin[instrument.isin] = instrument.instrument_id
        self.companies_added = 0
        self.instruments_added = 0
        self.joined_by_lei = 0
        self.joined_by_name = 0
        self.leis_filled = 0
        self.leis_corrected = 0
        self.companies_renamed = 0
        self.agent_cases: list[AgentCase] = []
        # The name each company was given by a decision in this run, with the
        # security the decision is about: what tells two decisions apart that
        # call one company by different names.
        self._decided_name: dict[int, tuple[str, str]] = {}

    @property
    def company_count(self) -> int:
        """How many companies the database holds now."""
        return len(self._companies)

    @property
    def instrument_count(self) -> int:
        """How many instruments the database holds now."""
        return len(self._company_of_isin)

    def company(self, company_id: int) -> Company:
        """Return a company as it stands now."""
        return self._companies[company_id]

    def instrument_id(self, isin: str) -> int:
        """Return the id of the instrument with this ISIN, which must be there."""
        return self._instrument_of_isin[isin]

    def held(self, isins: frozenset[str]) -> list[str]:
        """Return which of the given ISINs are instruments already, in order."""
        return sorted(isins & self._company_of_isin.keys())

    def settle(self, decisions: Sequence[LeiDecision]) -> None:
        """Give the company of every decided security its decided identifier.

        Only securities that are already instruments are touched; a decided
        security that is new is placed by its decided identifier when its
        lines are reached. This runs before any line is placed, so that a
        company's other securities are compared with the corrected
        identifier in the same run (ADR 0010).

        A company is left as it is when another company already has the
        decided identifier, or when an earlier decision of this run gave it
        a different one. Both mean that company rows would have to be merged
        or split, which the load does not do; the lines of the security
        then report a case.
        """
        settled: set[int] = set()
        for decision in decisions:
            company_id = self._company_of_isin.get(decision.isin)
            if company_id is None:
                continue
            company = self._companies[company_id]
            if company.lei != decision.lei:
                if company_id in settled or decision.lei in self._company_by_lei:
                    continue
                self._set_lei(company, decision.lei)
            settled.add(company_id)

    def settle_names(self, decisions: Sequence[NameDecision]) -> None:
        """Give the company of every security with a decided name that name.

        Only securities that are already instruments are touched; a new one
        brings its decided name with its line. This runs before any line is
        placed, so that the lines are compared with the names as decided
        (ADR 0012).

        Raises:
            UniverseError: If two decisions call one company by different
                names.
        """
        for decision in decisions:
            company_id = self._company_of_isin.get(decision.isin)
            if company_id is not None:
                self._name(company_id, decision.name, decision.isin)

    def place(self, candidate: Candidate) -> int:
        """Put one line into the database.

        Args:
            candidate: A line that can be loaded.

        Returns:
            The id of the company the line belongs to: the one its ISIN was
            already under, one found by identifier or name, or a new one.
        """
        existing = self._company_of_isin.get(candidate.isin)
        if existing is not None:
            self._meet_again(candidate, self._companies[existing])
            if candidate.named:
                self._name(existing, candidate.name, candidate.isin)
            return existing

        company_id = self._find_company(candidate.lei, candidate.key)
        if company_id is None:
            company_id = self._add_company(candidate.name, candidate.lei)
        if candidate.named:
            # The company may have been found by its identifier under the
            # name another line gave it. A decision names the company of its
            # security, whichever line brought the company in.
            self._name(company_id, candidate.name, candidate.isin)

        self._add_instrument(company_id, candidate.isin)
        return company_id

    def add_by_hand(self, addition: Addition) -> None:
        """Put one security of the hand-kept list into the database (ADR 0044).

        A security that is new finds its company by the joins every line
        uses: by the row's identifier, otherwise by its name among the
        companies without one. Where a company is found it keeps its stored
        name, which is the fund's spelling. On every later run the security
        is there already and nothing changes.

        Args:
            addition: One row of the hand-kept list. The caller has made
                sure that no line of this run carries its ISIN.

        Raises:
            UniverseError: If the security is already in the database under
                a company with another identifier, or the row's identifier
                belongs to another company. Company rows would have to be
                merged or split, which the load does not do, and the file is
                the author's to correct: this is not a case for an agent.
        """
        existing = self._company_of_isin.get(addition.isin)
        if existing is None:
            company_id = self._find_company(addition.lei, name_key(addition.name))
            if company_id is None:
                company_id = self._add_company(addition.name, addition.lei)
            self._add_instrument(company_id, addition.isin)
            return

        company = self._companies[existing]
        if addition.lei is None or addition.lei == company.lei:
            return
        owner_id = self._company_by_lei.get(addition.lei)
        if company.lei is not None:
            raise UniverseError(
                f"the hand-kept list gives {addition.isin} the legal-entity identifier "
                f"{addition.lei}, but the database holds the security under '{company.name}' "
                f"with {company.lei}; correct the row of added.csv"
            )
        if owner_id is not None:
            raise UniverseError(
                f"the hand-kept list gives {addition.isin} the legal-entity identifier "
                f"{addition.lei}, which belongs to '{self._companies[owner_id].name}', but the "
                f"database holds the security under '{company.name}'; correct the row of added.csv"
            )
        self._set_lei(company, addition.lei)

    def _find_company(self, lei: str | None, key: str) -> int | None:
        """Find the company a new security belongs to, by the joins of ADR 0006.

        Args:
            lei: The legal-entity identifier the security's line, or row,
                carries; ``None`` when it carries none.
            key: The company name it carries, as names are compared.

        Returns:
            The company with that identifier; for a security without one, the
            company of that name among those that have no identifier either;
            ``None`` when there is no such company.
        """
        if lei is not None:
            company_id = self._company_by_lei.get(lei)
            if company_id is not None:
                self.joined_by_lei += 1
        else:
            company_id = self._company_by_name.get(key)
            if company_id is not None:
                self.joined_by_name += 1
        return company_id

    def _add_instrument(self, company_id: int, isin: str) -> None:
        """Add a security under a company and take it into the in-memory picture."""
        instrument = self._work.instruments.add(company_id, isin)
        self._company_of_isin[isin] = company_id
        self._instrument_of_isin[isin] = instrument.instrument_id
        self.instruments_added += 1

    def _meet_again(self, candidate: Candidate, company: Company) -> None:
        """Handle a line whose ISIN is already an instrument.

        The same ISIN is the same security, so a differently spelled name is
        not a conflict. Only the legal-entity identifier can add something or
        contradict.
        """
        if candidate.lei is None or candidate.lei == company.lei:
            return
        owner_id = self._company_by_lei.get(candidate.lei)
        owner = None if owner_id is None else self._companies[owner_id]
        if company.lei is not None:
            self._report(candidate, AgentCaseReason.DIFFERENT_LEI, company, owner)
        elif owner is not None:
            self._report(candidate, AgentCaseReason.LEI_BELONGS_TO_ANOTHER_COMPANY, company, owner)
        else:
            self._set_lei(company, candidate.lei)

    def _set_lei(self, company: Company, lei: str) -> None:
        """Give a company a legal-entity identifier: its first, or another one.

        The caller has made sure that no other company has the identifier.
        """
        self._work.companies.set_lei(company.company_id, lei)
        if company.lei is None:
            # The company has an identifier now, so it is no longer one of the
            # companies that are found by name.
            if self._company_by_name.get(name_key(company.name)) == company.company_id:
                del self._company_by_name[name_key(company.name)]
            self.leis_filled += 1
        else:
            # The old identifier no longer leads to this company. A line that
            # still files it for a new security starts a company of its own.
            del self._company_by_lei[company.lei]
            self.leis_corrected += 1
        self._remember(replace(company, lei=lei))

    def _name(self, company_id: int, name: str, isin: str) -> None:
        """Give a company the name a decision gives the company of a security.

        Args:
            company_id: The company the security belongs to.
            name: The decided name.
            isin: The security the decision is about.

        Raises:
            UniverseError: If a decision about another security of the same
                company gave it a different name in this run. Renaming it
                back and forth would make the result depend on the order of
                the lines, so the file has to be put right first.
        """
        earlier = self._decided_name.get(company_id)
        if earlier is not None and earlier[0] != name:
            raise UniverseError(
                f"{earlier[1]} and {isin} are securities of one company, but the name "
                f"decisions call it '{earlier[0]}' and '{name}'"
            )
        self._decided_name[company_id] = (name, isin)
        company = self._companies[company_id]
        if company.name == name:
            return
        self._work.companies.set_name(company_id, name)
        # The old name no longer leads to this company. Only a company
        # without an identifier is found by name at all.
        if self._company_by_name.get(name_key(company.name)) == company_id:
            del self._company_by_name[name_key(company.name)]
        self.companies_renamed += 1
        self._remember(replace(company, name=name))

    def _report(
        self,
        candidate: Candidate,
        reason: AgentCaseReason,
        company: Company,
        lei_owner: Company | None,
    ) -> None:
        """Record a case for the agent; the database is left as it is."""
        self.agent_cases.append(
            AgentCase(
                fund=candidate.fund,
                line=candidate.line,
                reason=reason,
                company=company,
                lei_owner=lei_owner,
            )
        )

    def _add_company(self, name: str, lei: str | None) -> int:
        """Add a company under the name and identifier given, and return its id."""
        company = self._work.companies.add(name, lei)
        self._remember(company)
        self.companies_added += 1
        return company.company_id

    def _remember(self, company: Company) -> None:
        """Take a company, new or changed, into the in-memory picture."""
        self._companies[company.company_id] = company
        if company.lei is not None:
            self._company_by_lei[company.lei] = company.company_id
        else:
            # Should two companies without an identifier share a name (only a
            # hand-made row can cause that), the earlier one is the one found.
            self._company_by_name.setdefault(name_key(company.name), company.company_id)
