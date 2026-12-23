# ADR 0094: A company whose debt total is zero pays no interest

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Widens [ADR 0080](0080-interest-is-zero-where-debt-is-answered-not-printed.md) by one case: a debt total of zero. Everything else of ADR 0080 stands. The load is unchanged.

## Context

ADR 0080 reads a company's interest as zero where the agent has answered that it prints no debt total, and nothing else serves the input. It turns on the answer "not printed".

Lululemon has no borrowings and prints no interest line in any year. But its balance sheet does print a debt line: the borrowings under its credit line, with an amount of zero. So its debt total is zero, not "not printed", the rule did not apply, and its debt-service gate stayed open with nothing asked. It is one of the 15 companies of the author's goal of 2026-12-23, which says:

> "Check whether certain assumptions can be made for example assuming a figure zero."

## Decision

| # | Decision |
|---|---|
| 1 | **Where a company's debt total is zero on the last day of a period, the screen reads its interest for that period as zero**, where none of interest expense, net interest expense and the non-operating line has an amount |
| 2 | **Everything else is as in ADR 0080.** An interest line the company prints is read as printed. An open question about interest still holds the gate. A debt answered "not printed" counts as before |
| 3 | **The fiscal year comes first.** Where the newest twelve months have no interest and the newest fiscal year has, the year is read (ADR 0092) |

In code the input's field is `zero_without`: the figures without which the input is zero. A company is without one where the agent answered that it prints none, or where its amount is zero.

## Why

- **No debt, no interest**, whether the balance sheet says so with a missing line or with a zero.
- **A printed zero is the stronger of the two.** "Not printed" rests on the agent's word; a zero is the company's own figure.
- **At the period's end only**, which can miss a loan drawn and repaid inside the period. A company with such a loan prints its interest, and a printed line is read as printed.

## Consequences

- **Lululemon's debt-service gate can be worked out**: 13 of 13.
- **No other gate of the 407 US companies moves by this rule** with the rows of the run on every US company.
- **`docs/qarp-screen.md` says so** beside the rule of ADR 0080.
