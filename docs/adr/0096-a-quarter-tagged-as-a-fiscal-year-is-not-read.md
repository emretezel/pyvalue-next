# ADR 0096: A quarter that a quarterly report tags as a fiscal year is not read

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- An exception to "the newer report wins" ([ADR 0050](0050-in-period-rows-and-the-newer-report-wins.md)) in the plain load of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md), for one defect of a report's tagging. Settles finding 26 of `docs/poc-agent.md`.
- One of seven records, ADR 0095 to ADR 0101, for the 72 gates that were open at 25 US companies that are not young.

## Context

Comfort Systems' report of the first quarter of 2026 prints two columns: the first quarter of 2026 and the first quarter of 2025. Its tagged data gives the second column twice: for January to March 2025, and again for the whole year 2025. Ten lines carry the same amount under both periods.

| Line | January to March 2025 | The year 2025, in this report | The year 2025, in the yearly report |
|---|---|---|---|
| Revenue | 1,831.3 | 1,831.3 | 9,101.6 |
| Operating income | 209.1 | 209.1 | 1,314.6 |

The newer report wins, so the year 2025 was the quarter's amounts in every figure of the income statement, and the newest twelve months could not be formed: ten gates. The agent read the yearly report's page and said so, and had no way to say it in a row: a row names tags, and the tags were the right ones.

A quarterly report can state a whole year for good reason. Axon's report of the third quarter of 2024 revises 2021, 2022 and 2023, each with amounts of its own.

## Decision

| # | Decision |
|---|---|
| 1 | **In a quarterly report, the amounts tagged for a closed fiscal year are not read where they are the amounts the same report gives a shorter period that begins with that year** |
| 2 | **Told by the lines both periods have**: at least five lines carry the same amount under both, and at least nine in ten of the lines both periods have. Comfort's year column also holds two amounts of a note that are the year's own |
| 3 | **The whole column is left out**, for every figure |
| 4 | **Any other amount a quarterly report gives a fiscal year is read as before**, and wins as the newer report |

## Why

- **A year's revenue is not its first quarter's.** The rule reads no judgement into a report: it sees one column under two periods.
- **In the load, not with the agent.** The agent found it in one case and could not mend it. A load rule mends it at every company, with no request.
- **Narrow on purpose.** The first form of the rule read no fiscal year from any quarterly report. On the 407 companies it moved nine amounts of Axon's year 2021 back from the revised figures to the first ones. That was wrong, and the comparison of every amount found it.

## Consequences

- **Comfort Systems' year 2025 is the yearly report's**: eight amounts move, revenue from 1,831.3 to 9,101.6 million. Seven of its ten gates can be worked out with no request, and the other three after the agent's answer on depreciation.
- **No other amount of the 407 US companies moves by this rule.**
- **Test**: `tests/regression/test_poc_open_gates_of_the_us_companies.py`, with a year stated again as Axon states it.
