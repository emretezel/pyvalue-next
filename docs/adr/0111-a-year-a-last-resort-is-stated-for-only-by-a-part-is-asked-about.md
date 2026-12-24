# ADR 0111: A year a last resort is stated for only by a part is asked about

- Status: Accepted. Decided by Claude on 2026-12-24, under the goal the author set on 2026-12-23 and without a question to the author; the author has not read this record.
- Date: 2026-12-24
- Adds one case to the doubt `comes_and_goes` of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md). Leaves the rule of [ADR 0076](0076-a-figure-for-the-non-operating-line-and-the-debt-service-gate-falls-back-on-it.md) as it is: a last resort is not judged for coming and going.

## Context

The non-operating line is the last resort of the interest gate: it is read where a company prints no interest line. Because a gate reads it, the check never asked about a hole in its years.

| Edwards Lifesciences, non-operating income | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|
| Printed in the segment note of the report | 19.7 | 19.1 | 11.7 | 18.9 |
| Loaded | none | none | none | 21.1 |

The older reports tag the line for the reconciling items of the segment note alone; the newer ones tag it for the company. The plain load reads no part, so six years stayed empty beside four that have the line. No gate reads those years today.

Asking about every hole of a last resort was measured twice. It raised 29 companies, moved Edwards not at all and lost two gates at Monster and Twilio, where the agent filled years with a line that is not the company's.

## Decision

| # | Decision |
|---|---|
| 1 | **A fiscal year for which a last resort has no amount is asked about, as `comes_and_goes`, where a report states a tag of the figure for that year only for parts of the company**, and the figure has an amount in another of the ten years |
| 2 | **An amount settles it, and so do "not printed" and "right as loaded"** for the year |
| 3 | **The agent reads the part where it is the company's whole line, and answers "not printed" where the parts are the lines of several businesses** (prompt 22) |

## Why

- **The reports themselves say the line is there.** The check asks only where a tag of the figure is stated for the year, so it is not a guess about what a company might print.
- **A year without the line beside years with it is a figure a later metric would read wrongly**, as a company without the line.
- **It is narrow.** Four of the 407 companies: Edwards, Fiserv, Kimberly-Clark and Lennar, 19 years.

## What it costs

- **Four cases once.**
- **No gate verdict moves**: the years are older than the newest period, which is all the interest gate reads.

## Consequences

The run `issue-4-h` filled all 19 years, USD 0.06. Edwards 2020 is 19.1 and 2021 is 11.7, as the pages print them.
