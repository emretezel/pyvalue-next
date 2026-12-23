# ADR 0098: A negative amount is a problem where the newest report states it

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Narrows one problem of the check of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md): the amount that is `impossible` because a report states it negative. The rows are unchanged.
- One of seven records, ADR 0095 to ADR 0101, for the 72 gates that were open at 25 US companies that are not young.

## Context

Interest expense cannot be negative. Where a report states it negative, the check raises the amount as impossible, and the agent mends it with a row that turns the sign. Two companies could not be mended that way:

| Company | What its reports state | Why no row helped |
|---|---|---|
| Disney | Its yearly reports of fiscal 2021 and 2022 state interest expense positive. Those of fiscal 2023 and 2024 state the same two years again, negative | A row that turns the sign for those years makes the newer reports' amounts positive, and the older reports' negative |
| Constellation Brands | Its yearly report of fiscal 2025 states the years 2024 and 2025 negative. That of fiscal 2026 states them again, positive | The same, the other way round |

The check raised every negative amount any report states. But the rows are made from the newest report that states a period (ADR 0050). An older report's amount for a period a newer one states again is read by nothing. The author's goal says:

> "agent should think correct sign of figure amounts."

## Decision

| # | Decision |
|---|---|
| 1 | **A negative amount a report states, of a figure that cannot be negative, is a problem where that report is the newest that states the period** |
| 2 | **The agent turns the sign for exactly the periods typed negative**: a row with a minus, with the last day of the period as its first and its last day, one row for each period. The prompt says so, under "Think about the sign" |

On a small example:

| Report | Interest expense of 2022 | With a row that turns the sign for 2022 |
|---|---|---|
| The yearly report of 2022 | 100 | -100, and read by nothing |
| The yearly report of 2024, which states 2022 again | -100 | **100**, the amount of the year |

Before, the first line was a problem as soon as the second was mended.

## Why

- **The check is about what the screen reads**, and it reads the newest report's amount.
- **The smallest change that lets the answer be given.** A row that reads a line "whatever its sign" was the other way. It would be a third kind of sign in every row and in the mapping's file, for two companies.

## Consequences

- **Disney's and Constellation Brands' debt-service gates can be worked out**, each after the agent's answer: six rows for Disney's fiscal years 2021 to 2026, one for Constellation's 2023.
- **Seven problems go on the 407 US companies with no request**: amounts an older report states negative and a newer one positive.
- **Test**: `tests/regression/test_poc_open_gates_of_the_us_companies.py`.
