# ADR 0115: A group whose large businesses print one line of expenses is read by its operating margin

- Status: Accepted. The author chose it on 2026-12-24, asked how Berkshire Hathaway should be read at the gross-margin gate: "By operating margin".
- Date: 2026-12-24
- Extends [ADR 0105](0105-a-gross-profit-read-from-lines-that-are-not-the-companys-cost-of-sales-is-a-doubt.md), decision 4, from a utility to a group that holds one.
- Answers finding 40 of `docs/poc-agent.md`.

## Context

A line that holds all the operating expenses of one business of a group mixes that business's cost with its administration, and is left out of the cost of revenue (prompt 16). The business's revenue stays in revenue. Where the business is small that moves little. At Berkshire Hathaway it turned a gate:

| Berkshire Hathaway, twelve months to September 2026 | Margin | Gate 3, at least 35% |
|---|---|---|
| Gross margin as loaded, without the expense lines of its railroad and its utilities | 37% | Passes |
| With those two lines counted as cost | about 29% | Fails |
| Operating margin | 26% | Fails |

Its railroad and its utilities make 12% of its revenue.

## Decision

| # | Decision |
|---|---|
| 1 | **Where the businesses whose expense lines are left out so make a tenth of a company's revenue or more, the company prints no gross profit.** The agent answers "not printed" for cost of revenue and gross profit, and gates 3 and 4 read the operating margin (ADR 0083), as for a utility |
| 2 | **Below a tenth the line is left out and the gross profit stands**, as at a homebuilder with a small financial services business |

## Why

- **It is the rule for a utility, applied to the part of a group that is one.** What it costs to deliver the service cannot be told from the line, so no gross margin is read from the rest.
- **Counting the lines as cost would break the figure's meaning**: a line that mixes costs is not cost of revenue (ADR 0078).
- **False passes first.**

## What it costs

- **The rule is in the prompt and not in a check.** It acts where a case is asked. Berkshire's was asked again; no check finds another such group.
- **A tenth is a judgement**, between Lennar's 3% and Berkshire's 12%.

## Consequences

Berkshire Hathaway's gross profit is answered "not printed" (run `issue-4-j`, prompt 24), and it fails gate 3 on an operating margin of 26%.
