"""The companies of the second trial: sixteen, and more by figure (ADR 0139 to 0165).

They are written down because they were chosen. Eleven were picked for a
difficulty known beforehand, and the prompt and the tools are tuned on them.
Five were drawn, and are run once with the prompt frozen: a measure nothing
was tuned to. Total debt is tried on these sixteen and on two more, picked
for what is hard about total debt. Cash is tried on those eighteen and on
two more.

Author: Emre Tezel
"""

from collections.abc import Mapping, Sequence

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

# The two the author added for total debt on 2026-12-27 (ADR 0141), each
# with why. They are picked, and so tuned on.
ADDED_FOR_TOTAL_DEBT: tuple[Company, ...] = (
    # Its debt is printed by business, and its total debt was wrong in every
    # state of the first trial.
    Company("Caterpillar", "0000018230"),
    # 8,155 million of debt stands inside its liabilities held for sale at
    # the end of 2025 (ADR 0110).
    Company("Sempra", "0001032208"),
)

# The two the author added for cash on 2026-12-28 (ADR 0143), picked and so
# tuned on.
ADDED_FOR_CASH: tuple[Company, ...] = (
    # Its balance sheet prints cash for its trucks and for its financial
    # services, and no amount for the company as a whole.
    Company("PACCAR", "0000075362"),
    # Its cash line holds restricted cash since 2021.
    Company("Insulet", "0001145197"),
)

# The two the author added for equity on 2026-12-28 (ADR 0144), picked and so
# tuned on: none of the others has preferred stock between its liabilities
# and its equity on a balance sheet, and few have redeemable interests there.
ADDED_FOR_EQUITY: tuple[Company, ...] = (
    # Convertible preferred stock, 2,505 million in its report for 2026.
    Company("Coherent", "0000820318"),
    # Redeemable minority interests, 1,080 million growing to 4,917.
    Company("S&P Global", "0000064040"),
)

# The two the author added for operating profit on 2026-12-28 (ADR 0145),
# picked and so tuned on. Neither prints an operating line, nor interest
# income on a line of its income statement.
ADDED_FOR_OPERATING_PROFIT: tuple[Company, ...] = (
    Company("HCA Healthcare", "0000860730"),
    Company("Chevron", "0000093410"),
)

# The two the author added for pretax income on 2026-12-29 (ADR 0146), picked
# and so tuned on.
ADDED_FOR_PRETAX_INCOME: tuple[Company, ...] = (
    # Prints one line before its equity earnings and one after them, and
    # takes the tax from the second.
    Company("Berkshire Hathaway", "0001067983"),
    # Its pretax income has had two tags, and is restated for a business it
    # no longer continues.
    Company("Kimberly-Clark", "0000055785"),
)

# The two the author added for income tax on 2026-12-29 (ADR 0148), picked and
# so tuned on: of the first trial's 406 US companies, the two whose income tax
# the one standard tag does not give in every year.
ADDED_FOR_INCOME_TAX: tuple[Company, ...] = (
    # After it spun off its business in China, its reports for 2016 and 2017
    # state the tax for its continuing operations only by a part.
    Company("Yum! Brands", "0001041061"),
    # No income tax in 2018: its statement goes from the loss before income
    # taxes to the net loss, and states no amount between them.
    Company("Revolution Medicines", "0001628171"),
)

# The two the author added for revenue on 2026-12-31 (ADR 0153), picked and so
# tuned on. Both are among the first trial's companies.
ADDED_FOR_REVENUE: tuple[Company, ...] = (
    # Prints the excise taxes on its products among its costs, below its
    # net revenues: they are not taken off.
    Company("Altria", "0000764180"),
    # Its total of revenues holds its investment income, and is below zero
    # in the first quarter of 2020.
    Company("Blackstone", "0001393818"),
)

# The two the author added for operating cash flow on 2026-12-31 (ADR 0157),
# picked and so tuned on. Both collect on receivables they sold, which counts
# as operating cash (ADR 0137), and none of the others does. Neither is among
# the first trial's 36 companies; both are among its 406.
ADDED_FOR_OPERATING_CASH_FLOW: tuple[Company, ...] = (
    # The largest such amounts: 5,406 million in 2018, under investing as
    # proceeds on beneficial interests in securitization transactions.
    Company("T-Mobile", "0001283699"),
    # The verdict of gate 7 turns on the rule: its cash conversion of ten
    # years is below zero as printed.
    Company("Archer-Daniels-Midland", "0000007084"),
)

# The two the author added for depreciation and amortisation on 2026-12-31
# (ADR 0159), picked and so tuned on. Each prints a form none of the others
# has. Neither is among the first trial's 36 companies; both are among its
# 406.
ADDED_FOR_DEPRECIATION: tuple[Company, ...] = (
    # Prints "Amortization of purchased intangibles" beside "Depreciation
    # and amortization": the first trial read 108 million where 331 is right
    # (ADR 0109).
    Company("CME Group", "0001156375"),
    # Adds back 16,422 million of content amortisation beside 333 of
    # depreciation and amortisation: the content is not the figure.
    Company("Netflix", "0001065280"),
)

# The one the author added for interest expense on 2026-12-31 (ADR 0161),
# picked and so tuned on. It is among the first trial's 36 companies.
ADDED_FOR_INTEREST_EXPENSE: tuple[Company, ...] = (
    # Owes borrowed money and prints no interest expense since its fiscal
    # year 2024, on its income statement or in a note: the figure has no
    # amount there, and is never zero.
    Company("Apple", "0000320193"),
)

# The two the author added for cost of revenue on 2027-01-01 (ADR 0165),
# picked and so tuned on. Each is a kind of company the first trial passed
# at the gross-margin gate with a cost that left most of it out, and none
# of the others is either. Neither is among the first trial's 36 companies;
# both are among its 406.
ADDED_FOR_COST_OF_REVENUE: tuple[Company, ...] = (
    # A health insurer: what it pays for its members' care stands on one
    # line, and the cost of the products it sells on another (ADR 0102).
    Company("UnitedHealth", "0000731766"),
    # A carrier: it lists its costs by their nature, salaries, purchased
    # transportation and fuel, and prints no cost of sales (ADR 0103).
    Company("FedEx", "0001048911"),
)

# The two that are left out of the screen as a bank and a broker (ADR 0139),
# and that operating profit is not tried on.
_LEFT_OUT: frozenset[str] = frozenset({"Northern Trust", "Charles Schwab"})

# The companies operating profit is tried on, of those picked.
_FOR_OPERATING_PROFIT: tuple[Company, ...] = tuple(
    company
    for company in PICKED
    + ADDED_FOR_TOTAL_DEBT
    + ADDED_FOR_CASH
    + ADDED_FOR_EQUITY
    + ADDED_FOR_OPERATING_PROFIT
    if company.name not in _LEFT_OUT
)

# The companies revenue is tried on, of those picked.
_FOR_REVENUE: tuple[Company, ...] = (
    _FOR_OPERATING_PROFIT + ADDED_FOR_PRETAX_INCOME + ADDED_FOR_INCOME_TAX + ADDED_FOR_REVENUE
)

# The companies a figure is tried on, as the picked and the drawn, by what
# names the figure.
PICKED_FOR: Mapping[str, tuple[Company, ...]] = {
    "total_debt": PICKED + ADDED_FOR_TOTAL_DEBT,
    "cash": PICKED + ADDED_FOR_TOTAL_DEBT + ADDED_FOR_CASH,
    "total_equity": PICKED + ADDED_FOR_TOTAL_DEBT + ADDED_FOR_CASH + ADDED_FOR_EQUITY,
    "operating_income": _FOR_OPERATING_PROFIT,
    "pretax_income": _FOR_OPERATING_PROFIT + ADDED_FOR_PRETAX_INCOME,
    "income_tax": _FOR_OPERATING_PROFIT + ADDED_FOR_PRETAX_INCOME + ADDED_FOR_INCOME_TAX,
    "revenue": _FOR_REVENUE,
    # Those of revenue, which hold every form a net income is printed in
    # (ADR 0155), and the two added for operating cash flow (ADR 0158, the
    # author's choice of 2026-12-31): gates 6 and 7 divide the cash by the
    # net income, so the two figures are read on the same companies.
    "net_income": _FOR_REVENUE + ADDED_FOR_OPERATING_CASH_FLOW,
    "operating_cash_flow": _FOR_REVENUE + ADDED_FOR_OPERATING_CASH_FLOW,
    # Those of operating cash flow, whose statement the figure stands on,
    # and the two added for it (ADR 0159, the author's choice of 2026-12-31).
    "depreciation_amortization": (
        _FOR_REVENUE + ADDED_FOR_OPERATING_CASH_FLOW + ADDED_FOR_DEPRECIATION
    ),
    # Those gate 8 is worked out on, which are operating profit's: gate 9
    # reads the figure beside it. And the one added for it (ADR 0161, the
    # author's choice of 2026-12-31).
    "interest_expense": _FOR_OPERATING_PROFIT + ADDED_FOR_INTEREST_EXPENSE,
    # Those of revenue, which the cost is taken off, and the two added for
    # it (ADR 0165, the author's choice of 2027-01-01).
    "cost_of_revenue": _FOR_REVENUE + ADDED_FOR_COST_OF_REVENUE,
    # Every company the trial has read a figure for (ADR 0168, the author's
    # choice of 2027-01-01): 30 picked, and the five drawn beside them. All
    # seven companies that split their shares in the ten years are among
    # them, and the two whose reports state a count a million times off.
    "diluted_shares_average": (
        _FOR_REVENUE
        + ADDED_FOR_OPERATING_CASH_FLOW
        + ADDED_FOR_DEPRECIATION
        + ADDED_FOR_INTEREST_EXPENSE
        + ADDED_FOR_COST_OF_REVENUE
    ),
}


def picked_for(figures: Sequence[str]) -> tuple[Company, ...]:
    """Return the companies picked for some figures, each once, in the order they were picked.

    Args:
        figures: What names the figures a run asks for.
    """
    picked = [company for figure in figures for company in PICKED_FOR[figure]]
    return tuple(dict.fromkeys(picked))


# Every company a run can be asked for by name: the sample, those added,
# and the first trial's companies, on one of which the conversation is first
# tried live. Each once: Caterpillar is among the first trial's too.
KNOWN: tuple[Company, ...] = tuple(
    dict.fromkeys(
        SAMPLE
        + ADDED_FOR_TOTAL_DEBT
        + ADDED_FOR_CASH
        + ADDED_FOR_EQUITY
        + ADDED_FOR_OPERATING_PROFIT
        + ADDED_FOR_PRETAX_INCOME
        + ADDED_FOR_INCOME_TAX
        + ADDED_FOR_REVENUE
        + ADDED_FOR_OPERATING_CASH_FLOW
        + ADDED_FOR_DEPRECIATION
        + ADDED_FOR_INTEREST_EXPENSE
        + ADDED_FOR_COST_OF_REVENUE
        + COMPANIES
    )
)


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
