# ADR 0102: A benefit expense is a cost of revenue

- Status: Accepted. Agreed with the author on 2026-12-23: the author asked whether the load needs more mappings for costs it leaves out, was shown "a row that adds the benefit-expense tag to cost of products sold where a statement has both", and answered yes. Which tags, and the ways for the older shapes of the same statement, are Claude's, from a census of the 407 US companies' reports; the author has not read this record.
- Date: 2026-12-23
- Changes the plain mapping of [ADR 0071](0071-the-plain-mapping-leaves-out-little-and-a-sum-is-read-from-its-statement-first.md): five ways more to read cost of revenue, eleven rows.
- Rests on [ADR 0078](0078-a-company-that-prints-its-costs-one-by-one-has-a-cost-of-revenue.md): cost of revenue is the lines that are wholly a cost of what is sold.
- Goes with [ADR 0103](0103-a-gross-profit-made-with-a-small-part-of-the-costs-is-a-doubt.md), the check for the shapes no row names.

## Context

A health insurer sells cover, and what it pays for its members' care is the cost of that. It prints the amount as "Medical costs", "Benefit expense" or "Health care costs", on a line of its own. Most of them also sell drugs through a pharmacy business, and print "Cost of products sold" beside it.

The plain mapping read the second line and not the first. The cost-of-sales tag is in the mapping, the benefit tag was not, so the load found a cost of revenue and stopped:

| Company, 2025 | Revenue | Cost of products sold | Benefit expense | Gross margin loaded | With both |
|---|---|---|---|---|---|
| UnitedHealth | 448 | 51 | 314 | 89% | 19% |
| Elevance | 199 | 21 | 148 | 89% | 15% |

Amounts in billions of USD. Gate 3 asks for 35% and passed both.

The agent already builds this sum where it is asked: Centene's cost of revenue is its medical costs plus its cost of services, by a row. It was asked there because a year had no amount. At UnitedHealth and Elevance every year had one.

A census of the income statements of the 407 US companies found a benefit line at seven:

| Company | Benefit line, as tagged | Cost line beside it |
|---|---|---|
| UnitedHealth | `PolicyholderBenefitsAndClaimsIncurredHealthCare` to 2024, `…Net` since | `CostOfGoodsSold` to 2018, `CostOfGoodsAndServicesSold` since |
| Elevance | `…Net` | none to 2019, `CostOfGoodsAndServicesSold` since |
| CVS | `…Net` in yearly reports, `…HealthCare` in quarterly ones to 2024 | `CostOfGoodsAndServicesSold` |
| Cigna | `…HealthCare` and `…Other` to 2018, `…Net` since | `CostOfGoodsSold` to 2018, `CostOfGoodsAndServicesSold` since |
| Centene | `…HealthCare` to 2024, `…Net` since | `CostOfServices` to 2018, `CostOfGoodsAndServicesSold` since |
| Humana | `…HealthCare` to 2024, `…Net` since | none |
| Berkshire Hathaway | its life and annuity benefits | cost of sales, stated by business only |

No report prints two of the benefit tags on one statement, but for Cigna's two to 2018, which are two lines.

## Decision

| # | Decision |
|---|---|
| 1 | **Cost of revenue is a cost-of-sales line plus the benefit expense, where a report states both.** Five ways, tried after the tag for a total cost of revenue and before a cost-of-sales line alone |
| 2 | **Each way names one cost tag and the benefit tags that stand beside it in some report, and counts only where the report states every one**: `CostOfGoodsAndServicesSold` with `…Net`; the same with `…HealthCare`; `CostOfGoodsSold` with `…HealthCare` and `…Other`; `CostOfGoodsSold` with `…HealthCare`; `CostOfServices` with `…HealthCare` |
| 3 | **A benefit expense alone is not read by the mapping.** A company that prints one and no cost-of-sales line has no cost of revenue from the plain load, as before, and the agent is asked: Humana, and Elevance to 2018 |
| 4 | **The check for these rows is `off_statement`**, which is there already: where a way takes the benefit expense from a note because the statement shows the cost line only, the amount rests on a line the statement does not show, and the agent is asked |

## Why

- **It is a cost of what is sold, wholly.** A benefit expense is paid for the members who bought cover, and for nothing else. That is the meaning of ADR 0078, and what the agent already answers where it is asked.
- **The mapping leaves out as little as it can** (ADR 0071). A tag that states a figure's line at most companies that have it belongs in the file.
- **One cost tag is always asked for.** A way of benefit tags alone would add a note's total to the statement's line where a report states both, and count the benefit expense twice.
- **A way for each shape, not one wide way.** A way counts when enough of its tags are stated, whichever they are. One way with every cost tag and every benefit tag would add a cost-of-sales total to its own part at a company that prints both.

## What it costs

- **Eleven rows for six companies.** Each is a shape a report prints. A seventh shape will not be read, and nothing says so unless the cost that is read is small (ADR 0103).
- **A note's benefit expense can be added to a statement's cost line** at a company that is no insurer. The census found no such report, and the `off_statement` doubt would raise one.

## Consequences

- **Tests**: `tests/unit/poc/test_poc_mapping.py`, `tests/regression/test_poc_gross_profit_from_few_costs.py`.
- **100 amounts moved at five companies**, cost of revenue and gross profit only: UnitedHealth, Cigna, CVS, Elevance, and two years of Centene before the ten the screen reads. No other company's amounts moved.
- **The gross margin of the newest twelve months**: UnitedHealth 88% to 20%, Elevance 89% to 15%, CVS 44% to 14%, Cigna 21% to 9%. Gate 3 turns from pass to fail at the first three. CVS was not among the four that were found: its cost of products sold is 56% of its costs, so no look at a small cost would have raised it.
- **One problem came**: a row kept for CVS's gross profit of 2016 and 2017, revenue less the cost of products alone, contradicted the new cost of revenue. The agent was asked and mended it in the run `issue-3-a`.
- The record is in `docs/poc-agent.md`, "A gross profit made with few of the costs".
