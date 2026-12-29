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
from pyvalue.poc2.flow_views import flows_over_time_text
from pyvalue.poc2.flows import Calendar, FlowLine, in_place
from pyvalue.poc2.lines import Line
from pyvalue.poc2.spec import FigureSpec
from pyvalue.poc2.views import census_text, over_time_text, profile_text

# The version of the words on the kind of company. A saved answer is named by
# it: a change of those words makes every company be asked again. Each figure
# has a version of its own (``figures.FigureSpec``).
#
# Version 5 is the author's rule of 2026-12-28 (ADR 0142): a company with a
# genuine business of its own stays, whatever its lending arm or its stakes.
# Before it, a large arm or a large stake left the company out, and the agent
# drew that line differently from run to run.
KIND_VERSION: str = "5"

SYSTEM_KIND: str = """\
You decide one thing about one company for a stock screen: what kind of business it is, as \
far as its invested capital goes, and whether it is left out.

WHAT IT IS FOR
The screen's first gate divides a company's after-tax operating profit by its invested \
capital: debt plus equity less cash. Ask of the company: does that sum say how much capital \
this business uses to earn its operating profit? For some kinds of business it does not. Your \
answer names the kind, so that whoever reads the screen knows where the gate says little, and \
leaves out the companies that have no place in the screen at all.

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
Left out means the whole company leaves the screen. What decides is the business itself, not \
how badly the sum fits it. Judge it from how the company describes what it does, and from \
what its revenue comes from.
- A company with a genuine business of its own stays: it makes, builds, extracts, supplies or \
sells goods or services. It stays also where the sum means little for it.
- So a lending_arm stays, however large the arm's receivables and debt are, as long as the \
arm is there to help sell what the company makes. A company that earns its living by lending \
is no maker with an arm: it is a lender_or_insurer, and is left out.
- A company of large_stakes stays where it runs a real business of its own beside the stakes. \
It is left out only where holding the stakes is the business.
- A company of client_money_in_cash is left out only where the customers' money is so large \
beside the cash that the sum clearly misleads.

THE KIND IS SAID ALSO WHERE THE COMPANY STAYS
Look at how large the thing is beside the whole: the arm's receivables and debt beside total \
assets and total debt, the customers' money beside the cash, the stakes beside total assets. \
An arm, a float or a stake that is small beside the whole changes little: such a company is \
ordinary. Where it is large, name its kind. Say in your reason what you measured, and what \
the company's own business is.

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
    over_time = spec.place.lines(lines)
    can_be = [line for line in lines if spec.listed(line)]
    # A short exchange shows a line once (ADR 0143): the table of the wanted
    # days says all that the list does.
    shown = {line.written for line in over_time} if spec.short else set()
    listed = [line for line in can_be if line.written not in shown]
    head = f"THE LINES THAT CAN BE {spec.name.upper()}: {spec.listed_words}."
    left = len(lines) - len(listed) - sum(1 for line in lines if line.written in shown)
    if left:
        head += (
            f" The company states a balance for {left} more lines, which are not listed "
            "here: list_lines with no words lists every line."
        )
    # And it shows the notes' lines on every day too: without their amounts the
    # first thing every conversation did was to ask for them.
    rest = (
        over_time_text(listed, days, head) if spec.short else f"{head}\n{census_text(listed, days)}"
    )
    return "\n\n".join(
        (
            f"The company is {filings.company.name}. Name the lines its {spec.name} is read "
            f"from, for each of {len(days)} wanted days from {days[0].isoformat()} to "
            f"{days[-1].isoformat()}.",
            "ITS REPORTS, the newest first:\n" + reports_list(filings),
            over_time_text(over_time, days, spec.place.opening_head),
            rest,
            budget_words(max_turns),
        )
    )


def period_opening(
    spec: FigureSpec,
    filings: CompanyFilings,
    lines: Sequence[FlowLine],
    calendar: Calendar,
    max_turns: int,
) -> str:
    """Write the opening words of the conversation on a figure of a period (ADR 0145).

    The reports, the lines of the income statements that can be the figure
    or a part of it, by fiscal year and by quarter, and then the lines that
    stand elsewhere and can be. No line is shown twice.

    Args:
        spec: The figure.
        filings: The company and its reports.
        lines: Every line the company states for a period (``Desk.flows``).
        calendar: The wanted periods.
        max_turns: The most requests the conversation may take.
    """
    shown = in_place(spec, lines)
    keys = {line.written for line in shown}
    rest = [line for line in lines if spec.listed(line) and line.written not in keys]
    head = f"MORE LINES THAT CAN BE {spec.name.upper()} OR A PART OF IT: {spec.listed_words}."
    left = len(lines) - len(shown) - len(rest)
    if left:
        head += (
            f" The company states {left} more lines for a period, which are not listed here: "
            "list_lines with no words lists every line."
        )
    years = calendar.year_ends
    return "\n\n".join(
        (
            f"The company is {filings.company.name}. Name the lines its {spec.name} is read "
            f"from, for each of {len(years)} fiscal years, the first ending on "
            f"{years[0].isoformat() if years else 'none'}, and of {len(calendar.quarters)} "
            f"quarters, the newest ending on {calendar.quarters[-1].isoformat()}.",
            "ITS REPORTS, the newest first:\n" + reports_list(filings),
            flows_over_time_text(shown, calendar, spec.place.opening_head),
            flows_over_time_text(rest, calendar, head),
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
