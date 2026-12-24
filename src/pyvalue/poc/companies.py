"""The companies the trial works: its own 36, and every US company of the universe.

The trial's companies are named here with the SEC's number each files under:
the seven the trial was built and tuned on, and the 29 of the 30 it was
widened to that are still in the universe (ADR 0068, ADR 0077, ADR 0082,
ADR 0084). They are written down because they were chosen: the answer key and
every earlier run are about them.

Every US company of the universe is not written down anywhere: the universe
says which companies there are, and the SEC's saved lists under which numbers
each files (ADR 0091). ``us_companies`` works the list out from the two when
a run of the agent asks for it, with no request, the way the download and the
statements load find a company.

A company is named by one number in every file of the trial. One that moved
to a new number at a reorganisation has its older reports under a former
one, and is read under both (ADR 0090).

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pyvalue.db import Database
from pyvalue.sources import IdentifierDecision
from pyvalue.sources.sec import FoundBy, SavedCompany, is_us_company, saved_at_sec


@dataclass(frozen=True, slots=True)
class Company:
    """One company the trial works.

    Attributes:
        name: Its name, as the files of the trial write it.
        number: The SEC's number that names it, ten digits: in the rows, the
            saved answers, the ledger and every file of the trial. It is the
            number the company files under today.
        former: The numbers it filed under before, where a reorganisation
            gave it a new one. They say only where its older reports are
            saved (ADR 0090).
    """

    name: str
    number: str
    former: tuple[str, ...] = ()

    @property
    def numbers(self) -> tuple[str, ...]:
        """Every number its reports are saved under, the one that names it first."""
        return (self.number, *self.former)


# The seven companies the author chose on 2026-12-17: Nvidia and Adobe by
# name, Microsoft and Apple as companies the author knows, and three hard
# cases (ADR 0068). The plain mapping, the checks and the prompt were tuned
# on them, and the answer key is about them alone.
FIRST_SEVEN: tuple[Company, ...] = (
    Company("Nvidia", "0001045810"),
    Company("Adobe", "0000796343"),
    Company("Microsoft", "0000789019"),
    Company("Apple", "0000320193"),
    Company("AT&T", "0000732717"),
    Company("Caterpillar", "0000018230"),
    Company("Broadridge", "0001383312"),
)

# The companies the trial was widened to on 2026-12-20 (ADR 0077): a fresh
# sample nothing was tuned on. Thirty were drawn, not picked: from the 405 US
# companies of the universe that file a 10-K under one SEC number, the seven
# left out, in the order of the SEC's numbers, the company at each position
# `k * 405 // 30`. So they stand here in the order of their numbers, from
# companies registered long ago to ones registered lately. Four of the thirty
# left the universe on 2026-12-21 with the custody banks and asset managers,
# and left the trial with it (ADR 0082). Ares, Blackstone and Carlyle came
# back the same day with the asset managers (ADR 0084); Northern Trust, a
# custody bank, stays out, and nothing was drawn in its place.
DRAWN: tuple[Company, ...] = (
    Company("Abbott", "0000001800"),
    Company("Boeing", "0000012927"),
    Company("Omnicom", "0000029989"),
    Company("HEICO", "0000046619"),
    Company("Lowe's", "0000060667"),
    Company("Chevron", "0000093410"),
    Company("West Pharmaceutical", "0000105770"),
    Company("Church & Dwight", "0000313927"),
    Company("Williams-Sonoma", "0000719955"),
    Company("Altria", "0000764180"),
    Company("Fastenal", "0000815556"),
    Company("PTC", "0000857005"),
    Company("Incyte", "0000879169"),
    Company("Costco", "0000909832"),
    Company("Darden", "0000940944"),
    Company("Rockwell Automation", "0001024478"),
    Company("F5", "0001048695"),
    Company("Lennox", "0001069202"),
    Company("Edwards Lifesciences", "0001099800"),
    Company("Zimmer Biomet", "0001136869"),
    Company("Ares", "0001176948"),
    Company("Duke Energy", "0001326160"),
    Company("Blackstone", "0001393818"),
    Company("Warner Bros. Discovery", "0001437107"),
    Company("Carlyle", "0001527166"),
    Company("Burlington", "0001579298"),
    Company("Toast", "0001650164"),
    Company("Reddit", "0001713445"),
    Company("Rocket Lab", "0001819994"),
)

# Every company of the trial, the seven first: what a check or a run of the
# agent works where it is not told a company, and whose every report the
# download saves with its pages (ADR 0069, ADR 0077).
COMPANIES: tuple[Company, ...] = FIRST_SEVEN + DRAWN

# US companies of the universe that the trial does not read, by the SEC's
# number, each for a reason the author gave. Liberty Media's share in the
# universe is its Formula One tracking share, and its reports are of the
# whole company, which held Sirius XM and the Braves in older years: every
# figure would be read for a share that is a part of it. It is left out
# until tracking shares are designed (ADR 0116).
LEFT_OUT: frozenset[str] = frozenset({"0001560385"})

# The yearly forms the trial reads: a US company's yearly report and the one
# for a changed fiscal year, each with its amended form. A company with none
# of them saved files another yearly form, a 20-F or a 40-F, and the trial
# cannot read it.
YEARLY_FORMS: frozenset[str] = frozenset({"10-K", "10-K/A", "10-KT", "10-KT/A"})


def _named_by(company: SavedCompany) -> str:
    """Return the number that names a company in the trial's files (ADR 0090).

    The one found by its ticker is the number it files under today; a former
    number, and a number code cannot find, come from a decision row. Where
    no ticker leads to a number, the highest is taken: the SEC gives its
    numbers in rising order, so it is the one registered last.
    """
    by_ticker = [number for number, found in company.numbers if found is FoundBy.TICKER]
    return max(by_ticker or [number for number, _ in company.numbers])


def us_companies(
    database: Database,
    sources_dir: Path,
    *,
    today: date | None = None,
    decisions: Sequence[IdentifierDecision] | None = None,
) -> tuple[Company, ...]:
    """List every US company of the universe that the trial can read, with no request (ADR 0091).

    A company is on the list when every one of its ISINs begins with ``US``,
    it is found at the SEC, a yearly report the trial reads is saved under
    one of its numbers, and the author has not left it out (``LEFT_OUT``). A
    company of the trial has the name the trial's files give it, so that it
    is called one thing in every run; each other company has the universe's
    name.

    Args:
        database: The database the universe is read from.
        sources_dir: The folder of everything downloaded.
        today: The day of the run, which says which of the SEC's quarterly
            lists there are; today when not given.
        decisions: The decisions on identifiers. Defaults to the ones
            shipped with the package; tests pass their own.

    Returns:
        The companies in the order of the numbers that name them.

    Raises:
        SourceError: If the universe is empty, or a list is not saved.
        DatabaseError: If the database is not ready.
    """
    saved = saved_at_sec(database, sources_dir, today=today, decisions=decisions)
    # The numbers a readable yearly report is saved under. A report two
    # numbers file together counts for both.
    with_yearly = {
        number
        for each in saved.filings
        if each.filing.form in YEARLY_FORMS
        for number in each.numbers
    }
    trial_names = {company.number: company.name for company in COMPANIES}
    listed: list[Company] = []
    for each in saved.companies:
        numbers = [number for number, _ in each.numbers]
        if not is_us_company(each.isins) or with_yearly.isdisjoint(numbers):
            continue
        named_by = _named_by(each)
        if named_by in LEFT_OUT:
            continue
        listed.append(
            Company(
                trial_names.get(named_by, each.name),
                named_by,
                tuple(number for number in numbers if number != named_by),
            )
        )
    return tuple(sorted(listed, key=lambda company: company.number))
