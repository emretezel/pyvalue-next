# ADR 0081: The check asks for a missing line of EBIT where a company prints no operating line

- Status: Accepted. Decided by the author on 2026-12-21, in the plan of that day.
- Date: 2026-12-21
- Widens the check of ADR 0068 by one case of `absent` and `no_trailing_twelve_months`. The load, the agent's prompt (version 9) and its tools are unchanged.
- Settles finding 14 of `docs/poc-agent.md`, "For the author".

## Context

Chevron had 8 of its 13 gates open: every gate that reads operating profit. It is not losses: Chevron made money in eight of the ten years, and a loss is an amount too. Operating profit is the operating line a company prints, or EBIT, which code works out as pretax income plus interest expense less interest income (ADR 0049, ADR 0066). Chevron prints no operating line; the agent rightly answered "not printed". Pretax income and "Interest and debt expense" are there, and interest income is not. Chevron books it inside "Other income (loss)" and prints it only in a footnote of the segment note: "Includes interest income of $257 in 'All Other'". The amount is tagged `InvestmentIncomeInterest` for the part `StatementBusinessSegmentsAxis=AllOtherSegmentsMember`, in every 10-K and 10-Q. The plain load reads amounts for the whole company only.

The check raised the operating line, which the agent settled, and nothing else. It raises what a gate reads directly, and EBIT is worked out, not read, so the line EBIT lacked never reached the agent.

The author, offered to raise a missing part of a worked-out input or to count unprinted interest income as zero:

> "plan the first"

## Decision

| # | Decision |
|---|---|
| 1 | **For the input operating profit, for each fiscal year a gate reads and for the newest period, where neither the operating line nor EBIT has an amount, the check raises each line EBIT is worked out from that has none**: pretax income, interest expense, interest income. A fiscal year gives `absent`, the newest period `no_trailing_twelve_months`, and the problem is asked |
| 2 | **Nothing is raised for a line the agent has answered "not printed"** for that period |
| 3 | **It is raised whether or not the operating line is answered yet** |
| 4 | **Only EBIT, the one worked-out reading that is an input's second.** An input's first reading is raised already, and the agent mends a worked-out first reading, such as gross profit or debt, by its inputs |
| 5 | **EBIT's lines are named once**: `statements/rules.py` holds them as `EBIT_INPUTS`, which its own rule and the check read. The load does not change |

The problem's words tell the agent why it is asked: "no interest income for the fiscal year: operating profit is EBIT where no operating line is printed, and EBIT needs it".

## Why

- **Ask, rather than count unprinted interest income as zero.** Chevron prints the amount, only not where the load looks. Zero would be a guess, and for a company with a large cash pile it would overstate EBIT by its whole interest income.
- **Whether or not the operating line is answered**, because otherwise the agent's answer "operating income not printed" would itself make the interest-income problems appear, and code would refuse that answer as one that makes a problem new.
- **Only EBIT**, because the other worked-out second reading, equity, is worked out from the group's equity less minority interest, and a company without minority shareholders has no minority interest to ask for.
- **The prompt unchanged.** The agent already reads a line given for one part of the company (ADR 0070); what it lacked was the question.

## Consequences

- **Measured before the change, the check reaches two companies of the 37.** Chevron: interest income in all ten years and the twelve months. Ares: interest expense and interest income in five years and the twelve months, of which the rows of `wider-37` leave interest income for the twelve months. No problem of the seven or of the other 28 changes.
- **Interest income the agent reads may be the wider line its meaning allows** where a company prints no interest line of its own (ADR 0071). For Chevron, "Other income (loss)" would make EBIT about 6% low. The run records which line it takes.
