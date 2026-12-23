# ADR 0099: A quarter that two years to date make negative is a doubt

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Changes the check of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md): a ninth kind of problem, `negative_quarter`, taken out of `impossible`. The load is unchanged: such a quarter still has no row (ADR 0064).
- Goes with [ADR 0095](0095-the-newest-twelve-months-are-formed-from-the-years-to-date-too.md), which forms the twelve months without that quarter.
- One of seven records, ADR 0095 to ADR 0101, for the 72 gates that were open at 25 US companies that are not young.

## Context

Where a figure cannot be negative and a year to date is above a later one, the quarter between them would be negative. The load makes no such row, and the check raised the quarter as an amount that is `impossible`. Nothing settles an impossible amount but a row that changes it.

At four companies both reports print the line as the tags give it, and no row changes anything:

| Company | Figure | The two amounts | Why, as the reports say |
|---|---|---|---|
| West Pharmaceutical | Interest expense | 0.7 for nine months of 2025, 0.5 for the year | The line is net of interest capitalised, and more was capitalised at the year's end |
| MongoDB | Interest expense | 3.3 for nine months, 3.1 for the year | The reports give no reason |
| Neurocrine | Capital expenditure | 36.4 for nine months of 2025, 34.0 for the year | The reports give no reason; the same in 2022 |
| Honeywell | Capital expenditure | 538 for six months of 2026, 369 for nine | The later report moved businesses to discontinued operations |

The agent read all four rightly and answered "cannot tell": six gates.

A quarter is not what the screen reads. It reads fiscal years and the newest twelve months. So a quarter that would be negative is not itself a wrong figure. It is a sign that the two amounts around it may not be the same line: Comfort Systems' depreciation was one line for nine months and another for the year.

## Decision

| # | Decision |
|---|---|
| 1 | **A quarter that the difference of two years to date makes negative is a doubt of its own kind, `negative_quarter`**, for a figure that cannot be negative. It is asked where the quarter is one of the newest four, and counted where it is older, as before |
| 2 | **"Right as loaded" settles it**, for the period of that quarter: the agent looked at both reports, and they print one line with the amounts the tags give |
| 3 | **Where the two reports print different lines, the agent mends it with rows**, as before |
| 4 | **An amount a report states negative stays `impossible`**, and "right as loaded" does not settle it |
| 5 | **The prompt says what the doubt is and when each answer is right**, with the three reasons found: a line moved within the year, interest net of what was capitalised, a business moved to discontinued operations |

## Why

- **It was never impossible.** Two amounts a company printed cannot be impossible; their difference is a quarter nobody printed.
- **Asked, not dropped.** The same sign showed a wrong tag at Comfort Systems. The agent tells the two apart by reading both reports, which it did in every case.
- **The twelve months do not need the quarter** (ADR 0095): they are the year, plus this year to date, less last year's.

## What it costs

Honeywell's twelve months of capital expenditure, 980 million, add a year on the old basis to a difference on the new one. The yearly report of 2026 will restate the year. Until then no report gives the twelve months on one basis, and the fiscal year 2025 is 986.

## Consequences

- **Six gates can be worked out** after the agent's four answers: West, MongoDB, Neurocrine and Honeywell.
- **45 quarters of older years are `negative_quarter` and not `impossible`** on the 407 US companies; they were not asked before and are not asked now.
- **Tests**: `tests/unit/poc/test_poc_checks.py`, `tests/regression/test_poc_open_gates_of_the_us_companies.py`.
