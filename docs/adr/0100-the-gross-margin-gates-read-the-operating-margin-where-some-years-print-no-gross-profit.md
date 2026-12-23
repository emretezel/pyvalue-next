# ADR 0100: The gross-margin gates read the operating margin where some years print no gross profit

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Widens [ADR 0083](0083-a-company-that-sells-nothing-at-a-cost-is-read-by-its-operating-margin.md) by one case: gross profit answered "not printed" for some of the periods a gate reads, and there for the others. The gates' limits are the author's of ADR 0083 and do not change.
- One of seven records, ADR 0095 to ADR 0101, for the 72 gates that were open at 25 US companies that are not young.

## Context

ADR 0083 reads a company's operating margin in the gross margin's place where the agent has answered that it prints no gross profit, for every period the gate reads. Where that held for some periods only, the gate read gross profit as before, and was open for the years without one, with nothing asked. Four companies:

| Company | Gross profit | Open |
|---|---|---|
| Booking | Printed to 2017. From 2018 its cost of revenues is among its operating expenses | The steadiness of ten years |
| Arthur J. Gallagher | To 2022 revenue less the cost of its clean-coal business, which then ended. A broker has no cost of sales | The same |
| Elevance | No cost of products sold before 2017 | The same |
| Alnylam | No product sold, and no cost of goods, before 2017 | The same |

The author's goal says to "consider fallbacks".

## Decision

| # | Decision |
|---|---|
| 1 | **Where gross profit is answered "not printed" and has no amount for a period a gate reads, and every other period the gate reads has gross profit or the same answer, the gate reads operating profit for every one of its periods** |
| 2 | **Where a period has neither an amount nor the answer, the gate reads gross profit and is open**, as before |
| 3 | **Each gate by itself.** The gate of the newest period reads one period; the steadiness gate reads ten years |

On a small example, the steadiness gate over three years:

| Year | Gross profit | Operating profit | Read |
|---|---|---|---|
| 2023 | 40 | 20 | 20 |
| 2024 | answered "not printed" | 22 | 22 |
| 2025 | answered "not printed" | 21 | 21 |

## Why

- **One measure for all the years of a gate.** A gross margin in some years and an operating margin in others would make a spread of two measures, which is why ADR 0083 asked for every period.
- **The operating margin is the one every year has**, and it is never above the gross margin: the gate is not made easier.
- **No request.** The agent's answers are right as they stand: Booking does print no cost of revenues since 2018.

## What it costs

The gate of the newest period may read a gross margin where the steadiness gate reads the operating margin, at Elevance and Alnylam. Each gate is then read against its own limit by its own measure, and `scorecard.csv` does not say which. A metric built on the gates has to.

## Consequences

- **Four gates can be worked out with no request.**
- **No other gate of the 407 US companies moves by this rule.**
- **Test**: `tests/regression/test_poc_open_gates_of_the_us_companies.py`.
