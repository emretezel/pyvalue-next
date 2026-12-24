# ADR 0109: A line the mapping names that stands beside the one read is left out

- Status: Accepted. Decided by Claude on 2026-12-24, under the goal the author set on 2026-12-23 and without a question to the author; the author has not read this record.
- Date: 2026-12-24
- Widens the check `line_left_out` of [ADR 0072](0072-a-check-raises-a-line-the-plain-load-left-out.md) a third time, after [ADR 0104](0104-a-line-left-out-is-found-where-a-sum-has-other-lines-by-part.md): to a line a report states for the company as a whole.
- Answers finding 7 of `docs/poc-agent.md`, which had asked whether a check looks at a line left out that has an amount for the whole company.
- Follows the first random sample of the run on every US company: `docs/poc-agent.md`, "A random sample of every US company".

## Context

The first random sample of the whole run, 60 figures at 60 companies, found one that was wrong:

| Company and figure | Loaded | The page |
|---|---|---|
| CME Group, depreciation and amortisation of 2025 | 107.5 million: "Depreciation and amortization" | 330.9: with "Amortization of purchased intangibles", 223.4, the line above it on the cash-flow statement |

The plain mapping reads a figure by the first of its ways a report has the tags for. Its first way for depreciation and amortisation is one tag, which CME states, so it stopped there. A later way names the amortisation of intangibles, beside plain depreciation. CME prints it beside a line that already says "and amortization". Nothing raised it: the figure was there, on its statement and steady.

A small made-up example, a cash-flow statement that adds back two lines:

| Line | Amount | The mapping | Before | Now |
|---|---|---|---|---|
| Depreciation and amortization | 12 | Its first way | Read: 12 | Read |
| Amortization of purchased intangibles | 4 | Named in another way | Not looked at | Raised: the statement's sum adds the two with one sign |

## Decision

| # | Decision |
|---|---|
| 1 | **A line is left out where a report states it for the company on the figure's own statement, the plain mapping names it for the figure in any of its ways, the amount was not read from it, and a sum of that statement adds it beside a line that was read, with the same sign** |
| 2 | **A line under a total that was read does not stand beside it**: in the report's sums it is a part of that total. Two lines added with opposite signs are not two lines of one kind |
| 3 | **Not for working capital added**, whose lines the report's own sum chooses (ADR 0086, ADR 0108) |
| 4 | **"Right as loaded" settles it, or a row that reads both**, as for every line left out. The prompt (version 20) says which: both lines where the second is part of the figure by its meaning; "right as loaded" where it is the purchase of a business beside capital expenditure, or a line the first already holds |

## Why

- **It is the mapping's own knowledge, used a second time.** The mapping already says that the amortisation of intangibles can be part of this figure. It only never looked for it once another tag had answered.
- **The report's sum is the guard, as in ADR 0073.** Two lines that a sum adds with one sign are siblings: neither holds the other. Without a sum code cannot tell a second line from a part of the first, and raises nothing.
- **The agent decides, because the lines are not alike.** Additions to oil and gas properties beside other property are capital expenditure. "Purchases of restaurant businesses" under the tag for other productive assets are not.

## What it costs

- **61 cases at 54 companies** on the 407 US companies, once. Many are right as loaded: a purchase of other productive assets that is a takeover, a deposit that is no short-term investment.

## Consequences

- **Raised at 54 companies** of the 407, 61 cases, with the rows of the run `issue-4-e`: capital expenditure at 25, depreciation and amortisation at 20, long-term debt at 5, short-term investments and interest income at 3 each, short-term debt at 2, and one each of cost of revenue, minority interest and revenue.
- **The run `issue-4-f` answered them**: 65 cases with those of young companies that the new prompt asked again, 62 kept, USD 0.94. Depreciation and amortisation got rows at 15 companies and "right as loaded" at 5; capital expenditure rows at 14 and "right as loaded" at 11.
- **CME Group's depreciation and amortisation of 2025 is 330.9 million.** The same line was missing at General Electric (1,220 with 357 of intangibles), Marsh & McLennan (910 with 549), Marvell (1,291 with 942), MSCI, Jacobs, Verisk, PACCAR, Zscaler and six more. EOG's capital expenditure is 6,594 million with its additions to oil and gas properties, where 479 of other property was loaded.
- **208 amounts moved, no gate was lost**, and the 4,771 gates of the companies that are not young all still work out (`data/poc/all-us-adr-0109/`).
- **Sixteen of the figures it moved were read against the pages** by two blind readers, the newest fiscal year of each: all sixteen agree, fourteen to the tenth of a million (`docs/readings/poc-beside-line-16.csv`). American Electric Power's and Entergy's capital expenditure are within 1% and 3%: the reader counted nuclear fuel and a plant bought whole.
- **Tests**: `tests/unit/poc/test_poc_checks.py`.
