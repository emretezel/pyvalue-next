# ADR 0108: A company's own total of its working capital changes is the figure alone

- Status: Accepted. Decided by Claude on 2026-12-24, under the goal the author set on 2026-12-23 and without a question to the author; the author has not read this record.
- Date: 2026-12-24
- Narrows the reading of [ADR 0086](0086-working-capital-added-is-read-from-the-reports-own-sum.md): working capital added is read from the lines a report's own sum of operating cash flow adds, and where one of them is the company's own total of its working capital changes, from that line alone.
- Holds the load to the figure's meaning of [ADR 0085](0085-working-capital-added-is-read-from-the-cash-flow-statement.md): "the printed total where there is one, otherwise every line of that section".
- Follows the sample of [ADR 0104](0104-a-line-left-out-is-found-where-a-sum-has-other-lines-by-part.md) to [ADR 0107](0107-a-net-interest-figure-beside-an-income-statement-that-prints-interest-gross-has-no-amount.md): `docs/poc-agent.md`, "The figures that were wrong and not raised".

## Context

Marriott's cash-flow statement of 2025 prints, among its adjustments:

| Line | 2025 |
|---|---|
| Liability for guest loyalty program | 473 |
| Contract acquisition costs | (434) |
| Working capital changes | (147) |

The load took every line of the report's own sum whose tag begins `IncreaseDecrease`: the three together. The loyalty line is stated only by a part, so the plain load read 581 million, the check of ADR 0104 raised the line left out, and the agent's row gave 108. A blind reader read 147: the line the company itself calls its working capital changes, and named 108 second.

The figure's meaning already says which is right. The load did not follow it for a total that is a company's own tag.

## Decision

| # | Decision |
|---|---|
| 1 | **Where a report's own sum of operating cash flow adds a line that is the company's own total of its working capital changes, working capital added is that line alone**, with the opposite of its sign. The lines beside it are what the company itself keeps out of its working capital |
| 2 | **The total is told by its name**: a tag that ends `IncreaseDecreaseInWorkingCapital`, whatever its vocabulary and its capitals. A line of "other operating capital, net" is a remainder and no total |
| 3 | **The prompt says so** (version 19): a line the company calls its working capital changes is the printed total, and the lines beside it are not added to it |

## Why

- **It is the meaning, applied.** The standard total, `us-gaap:IncreaseDecreaseInOperatingCapital`, was already read first where it is a sum of the other lines. A company's own total that stands beside other lines was not.
- **The company says what its working capital is.** Marriott's loyalty programme is a liability of several billion that grows every year, and its contract acquisition costs are money paid to win hotel contracts. It prints both apart from working capital, and an owner would count the second with what the business has to spend to grow.
- **It is narrow.** On the 407 US companies it moves Marriott's figure and no other.

## What it costs

- **A deferred item a company prints apart is left out.** Marriott's loyalty liability released 473 million of cash in 2025 that this figure does not count. The figure's meaning names "accrued and deferred items"; where the company prints a total, the total wins.

## Consequences

- **Marriott's working capital added of 2025 is 147 million**, of 2024 82 and of 2023 a release of 69, as its line "Working capital changes" prints them. The agent's rows of the run `issue-4-a` for it were set aside.
- **No other company's amount moved.**
- **Tests**: `tests/unit/poc/test_poc_working_capital.py`.
