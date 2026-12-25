"""The companies of the second trial's first phase: a sample of sixteen (ADR 0139).

They are written down because they were chosen. Eleven were picked for a
difficulty known beforehand, and the prompt and the tools are tuned on them.
Five were drawn, and are run once with the prompt frozen: a measure nothing
was tuned to.

Author: Emre Tezel
"""

from collections.abc import Sequence

from pyvalue.poc.companies import COMPANIES, Company
from pyvalue.poc2.errors import Poc2Error

# The eleven the author approved on 2026-12-25, each with why it was picked.
PICKED: tuple[Company, ...] = (
    # A maker with a lending arm that carries much of its debt.
    Company("Deere", "0000315189"),
    Company("Ford", "0000037996"),
    # Client money on the balance sheet: is it inside the cash line?
    Company("PayPal", "0001633917"),
    Company("ADP", "0000008670"),
    # Negative equity from buybacks: it must stay (decision 4).
    Company("McDonald's", "0000063908"),
    # The current part of its debt is stated in a note only.
    Company("Amazon", "0001018724"),
    # No debt.
    Company("Monster Beverage", "0000865752"),
    # One yearly report saved in pages only: HP's of 2017, Airbnb's of 2021.
    Company("HP", "0000047217"),
    Company("Airbnb", "0001559720"),
    # Left the universe on 2026-12-21 (ADR 0082), and should be left out
    # here: a custody bank and a broker. Their reports stay on disk; the
    # broker's were saved before the pages were, as tagged data alone.
    Company("Northern Trust", "0000073124"),
    Company("Charles Schwab", "0000316709"),
)

# The five drawn with `random.Random(20261225).sample`, from the 361 US
# companies of the universe that are neither among the first trial's 36 nor
# among the picked, in the order of their SEC numbers.
DRAWN: tuple[Company, ...] = (
    Company("CoStar Group", "0001057352"),
    Company("Kroger", "0000056873"),
    Company("PulteGroup", "0000822416"),
    Company("Coeur Mining", "0000215466"),
    Company("Intuit", "0000896878"),
)

# The whole sample, the picked first.
SAMPLE: tuple[Company, ...] = PICKED + DRAWN

# Every company a run can be asked for by name: the sample, and the first
# trial's companies, on one of which the conversation is first tried live.
KNOWN: tuple[Company, ...] = SAMPLE + COMPANIES


def named(names: Sequence[str]) -> tuple[Company, ...]:
    """Return the companies some names stand for, in the order they are known in.

    Args:
        names: Names as the trial writes them, such as `Deere`.

    Raises:
        Poc2Error: If a name is none of the companies the trial knows. The
            words list those it does.
    """
    by_name = {company.name: company for company in KNOWN}
    unknown = sorted(set(names) - set(by_name))
    if unknown:
        raise Poc2Error(
            f"the second trial knows no company named {', '.join(unknown)}; it knows: "
            + ", ".join(by_name)
        )
    wanted = set(names)
    return tuple(company for company in by_name.values() if company.name in wanted)
