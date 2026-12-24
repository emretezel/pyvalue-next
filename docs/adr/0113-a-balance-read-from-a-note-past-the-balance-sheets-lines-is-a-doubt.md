# ADR 0113: A balance read from a note, past the lines of the balance sheet, is a doubt

- Status: Accepted. Decided by Claude on 2026-12-24, under the goal the author set on 2026-12-23 and without a question to the author; the author has not read this record.
- Date: 2026-12-24
- Adds one case to the doubt `off_statement` of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md).
- Follows the blind reading of the debt totals that the run `issue-4-g` moved ([ADR 0110](0110-a-debt-total-beside-liabilities-held-for-sale-is-a-doubt.md)).

## Context

The mapping's ways are tried in their order, and a way counts as soon as a report states one of its tags anywhere ([ADR 0071](0071-the-plain-mapping-leaves-out-little-and-a-sum-is-read-from-its-statement-first.md) prefers the statement's lines within a way, not between ways). So a total in a note, first in the order, is read before the lines the balance sheet itself prints, which are later ways.

| EQT, end of 2018, in millions | Amount |
|---|---|
| Long-term debt as loaded, from a note's tag: senior notes and a note payable | 3,993 |
| The balance sheet's lines: credit facility borrowings 800, senior notes 3,883, note payable 110 | 4,793 |

Its debt was 4,697 million where the balance sheet prints 5,497. `off_statement` did not ask: a line counts as shown when any report of the company shows it on the statement, and EQT's later balance sheets show the tag.

## Decision

| # | Decision |
|---|---|
| 1 | **A balance is a doubt, `off_statement`, where the report it rests on shows none of its tags on the balance sheet, and that balance sheet prints other lines the mapping names for the figure which do not add up to it, within 5%** |
| 2 | **A row of the agent for the figure and the day settles it**, as it settles every `off_statement` |
| 3 | **The agent names the balance sheet's lines where they are the figure, for the days named, and answers "right as loaded" where the note's amount holds them** (prompt 23) |

## Why

- **It is a check and not a change of the order.** Reading the statement's lines before any note, between ways, would move amounts at many companies whose balance sheet prints one small mapped line beside a line under a tag of their own. The author's rule of 2026-12-19: catch the wrong amount after the load, and let the agent decide.
- **A balance rests on one report and one day**, so "the statement of its report" is exact. A flow of a year rests on several reports; ADR 0109 already asks about a line beside the one read there.
- **It is narrow.** Five of the 407 companies, ten days.

## What it costs

Five cases once. Lines that add up to the note's amount are not asked about, so a note that states the statement's lines again raises nothing.

## Consequences

The run `issue-4-i` asked the five, USD 0.14 with one more case. EQT's debt is 5,497 million at the end of 2018 and 7,336 at the end of 2017, as two blind readers have it. United Airlines' long-term debt of 2023 and 2024 is the balance sheet's line with its finance leases and other financial liabilities, as its newer years already were: 31,660 and 28,656 million of debt, which a blind reader read. EMCOR, Eversource and CoStar keep their amounts.
