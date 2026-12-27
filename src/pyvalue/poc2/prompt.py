"""What the model is told in the second trial: the kind's words, and the openings (ADR 0139, 0141).

A company has a conversation on its kind and one on each figure asked for,
each with its own words. The words of a figure, which say what it means and
what it is for, are in its description (``figures``); those of the kind are
here. They hold no list of tags: which lines a company prints is for the
agent to see.

Author: Emre Tezel
"""

from collections.abc import Sequence
from datetime import date

from pyvalue.poc.agent.views import reports_list
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc2.figures import FigureSpec
from pyvalue.poc2.lines import Line
from pyvalue.poc2.views import census_text, over_time_text, profile_text

# The version of the words on the kind of company. A saved answer is named by
# it: a change of those words makes every company be asked again. Each figure
# has a version of its own (``figures.FigureSpec``).
KIND_VERSION: str = "4"

SYSTEM_KIND: str = """\
You decide one thing about one company for a stock screen: what kind of business it is, as \
far as its invested capital goes, and whether it is left out.

WHAT IT IS FOR
The screen's first gate divides a company's after-tax operating profit by its invested \
capital: debt plus equity less cash. Ask of the company: does that sum say how much capital \
this business uses to earn its operating profit? For some kinds of business it does not, and \
the gate would judge them by a number that means nothing.

THE KINDS
- ordinary: the sum says it. Nearly every maker, seller and service company.
- lender_or_insurer: borrowed money is the raw material of the business: a bank, a lender, \
an insurer, a broker, a custody bank. Always left out.
- lending_arm: a maker or seller that also lends to its customers through an arm of its own, \
whose borrowings are in the company's debt.
- client_money_in_cash: the company holds its customers' money inside its own cash line, so \
that the cash the sum takes away is not idle cash of the company. Money held for customers \
that is printed as a line of its own, apart from cash and with a liability to match, does \
not touch the sum: that company is ordinary.
- large_stakes: much of the capital is stakes in companies it does not consolidate, whose \
income is not in its operating profit.

WHETHER IT IS LEFT OUT
Left out means the whole company leaves the screen, so leave one out only where the sum \
clearly misleads. For the three kinds in the middle, look at how large the thing is beside \
the whole: the arm's receivables and debt beside total assets and total debt, the customers' \
money beside the cash, the stakes beside total assets. An arm, a float or a stake that is \
small beside the whole changes little: such a company is ordinary. Say in your reason what \
you measured.

NOT YOUR CALL
Negative or small equity, from buybacks or old losses, is no kind. Code sees it from the \
figures. Do not leave a company out for it.

HOW TO ANSWER
The opening words show the industry the SEC assigns the company, its balance sheet with each \
line's share of total assets, now and five years before, and the parts it reports by. Look \
further with the tools where that does not settle it: how the company describes its business \
is in its yearly report. Then call submit_kind with the kind, whether the company is left \
out, your reason, and a line as evidence: a tag, or words quoted from a line of a page. An \
ordinary company needs no evidence.
"""


def budget_words(max_turns: int) -> str:
    """Say, at the end of the opening words, how many requests the conversation may take."""
    return (
        f"You may make {max_turns} requests in this conversation, each with several tool calls. "
        "Keep the last for your answer."
    )


def figure_opening(
    spec: FigureSpec,
    filings: CompanyFilings,
    lines: Sequence[Line],
    days: Sequence[date],
    max_turns: int,
) -> str:
    """Write the opening words of the conversation on a figure.

    The reports, the lines that stand where the figure does on every wanted
    day, and the lines that can be the figure: the picture before the first
    request, so that no request is spent on finding out what there is.

    The lines that cannot be the figure are counted and not listed (ADR
    0141). The list of every line was 47,000 of the 55,000 characters of an
    opening, every later request reads the opening again, and a request
    over 100,000 tokens costs five times as much. The tool that lists lines
    still shows every one.

    Args:
        spec: The figure.
        filings: The company and its reports.
        lines: Every line the company states a balance for, and the parts of
            those a balance sheet prints by parts only (``Desk.listed``).
        days: The wanted days, the oldest first.
        max_turns: The most requests the conversation may take.
    """
    under = over_time_text(spec.place.lines(lines), days, spec.place.opening_head)
    listed = [line for line in lines if spec.listed(line)]
    head = f"THE LINES THAT CAN BE {spec.name.upper()}: {spec.listed_words}."
    left = len(lines) - len(listed)
    if left:
        head += (
            f" The company states a balance for {left} more lines, which are not listed "
            "here: list_lines with no words lists every line."
        )
    return "\n\n".join(
        (
            f"The company is {filings.company.name}. Name the lines its {spec.name} is read "
            f"from, for each of {len(days)} wanted days from {days[0].isoformat()} to "
            f"{days[-1].isoformat()}.",
            "ITS REPORTS, the newest first:\n" + reports_list(filings),
            under,
            f"{head}\n{census_text(listed, days)}",
            budget_words(max_turns),
        )
    )


def kind_opening(filings: CompanyFilings, max_turns: int) -> str:
    """Write the opening words of the conversation on the kind of a company.

    Args:
        filings: The company and its reports.
        max_turns: The most requests the conversation may take.
    """
    return "\n\n".join(
        (
            f"The company is {filings.company.name}. Say what kind of business it is, and "
            "whether it is left out.",
            profile_text(filings),
            "ITS REPORTS, the newest first:\n" + reports_list(filings),
            budget_words(max_turns),
        )
    )
