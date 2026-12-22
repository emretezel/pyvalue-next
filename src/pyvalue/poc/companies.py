"""The companies the trial works (ADR 0068, ADR 0077).

The trial's companies are named here with the SEC's number each files under:
the seven the trial was built and tuned on, and the 29 of the 30 it was
widened to that are still in the universe (ADR 0082, ADR 0084). They are
written down because they were chosen: the answer key and every earlier run
are about them.

A company is named by one number in every file of the trial. One that moved
to a new number at a reorganisation has its older reports under a former
one, and is read under both (ADR 0090).

Author: Emre Tezel
"""

from dataclasses import dataclass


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

# The yearly forms the trial reads: a US company's yearly report and the one
# for a changed fiscal year, each with its amended form. A company with none
# of them saved files another yearly form, a 20-F or a 40-F, and the trial
# cannot read it.
YEARLY_FORMS: frozenset[str] = frozenset({"10-K", "10-K/A", "10-KT", "10-KT/A"})
