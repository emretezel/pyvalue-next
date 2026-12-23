# ADR 0106: Debt answered "not printed" in a period with interest is a doubt

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Adds an eleventh kind of problem, `interest_without_debt`, to the check of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md).
- Guards the rule of [ADR 0079](0079-debt-answered-not-printed-counts-as-zero-for-the-screen.md), which the author decided: debt answered "not printed" is no debt for the screen. The rule is unchanged.
- Answers finding 34 of `docs/poc-agent.md`.
- One of four records, ADR 0104 to ADR 0107, for the figures that were wrong with nothing raising them.

## Context

A company without borrowings prints no debt line, the agent answers "not printed", and the screen counts its debt as zero (ADR 0079). The same answer was given where a company had debt and no balance sheet showed the day:

| Company | Day | Answered | What its reports print |
|---|---|---|---|
| Bloom Energy | End of 2016 | Not printed, so zero | Interest expense of 81 million in 2016; the selected data of its first yearly report prints a long-term portion of debt of 773 million |
| Evergy | End of 2016 | Not printed, so zero | Interest expense of 162 million; "Total long-term obligations at year end" of 3,699 million |

Both answers were given before a balance of an oldest year could be quoted from a page (ADR 0097), and nothing asked again. A small made-up example:

| Year | Interest expense | Debt on the balance sheet | Agent's answer | Screen reads | Check |
|---|---|---|---|---|---|
| 2023 | 8 | No balance sheet shows the day | Not printed | 0 | Raised: the company paid interest |
| 2024 | 8 | 250 | | 250 | |

## Decision

| # | Decision |
|---|---|
| 1 | **The debt total is a doubt of its own kind, `interest_without_debt`, on a day it is answered "not printed" for, where the period that ends on that day has interest of a million or more.** The interest is interest expense, or the net interest line where there is none. The ten newest fiscal years are judged by the year's interest, and the newest balance sheet by that of the newest twelve months |
| 2 | **An amount for the day ends it.** A page amount for the debt total stands where a row says "not printed" (ADR 0070) |
| 3 | **"Right as loaded" for the debt total ends it**, for a company whose interest is not on borrowings: on a lease, a tax, a customer's deposit |
| 4 | **Where a report prints only a part of the borrowings for the day, the agent quotes that part** (prompt version 17): a long-term portion, or one line of long-term obligations. Borrowings a little short are far nearer the truth than none |

## Why

- **It is the one "not printed" that becomes a number.** Every other absent figure stays absent. This one is read as zero by four gates, so a wrong answer is a wrong amount.
- **Interest is the evidence the reports already hold.** A company that paid 81 million of interest had borrowings, whatever its balance sheets show.
- **A million is under what any borrowing costs and above a fee.** Of the 37 companies the check first found, eight had interest under a million: a fee on a credit line nobody drew.
- **Decision 4 trades exactness for nearness.** The pilot run ended both cases as "cannot tell": the selected data of each prints the long-term part only, and the agent would not call it the total. Left so, the debt stays zero. Evergy's 3,699 million leaves out its commercial paper and holds its capital leases; the true total is some hundredths away, and zero is all of it.

## What it costs

- **Most of what is raised is right as it is.** Vertex, Regeneron and Meta paid interest on finance leases in years without borrowings. Each is one case for the agent.
- **A quoted part is not the total.** The row's reason says what the line leaves out, and a reader of the rows sees it; the figure does not.

## Consequences

- **Raised at 29 companies** of the 407, with the floor of a million.
- **30 cases, 20 kept and 10 "cannot tell"**, after the pilot's two "cannot tell" were asked again under prompt 17 and kept. An amount for the day at five: Bloom Energy (773 million, the long-term portion of its selected data), Evergy (3,699 million of long-term obligations), Uber (3,048 million at the end of 2017), Circle and Paychex. "Right as loaded" at fifteen whose interest is on a lease or on borrowings repaid before the year's end: Vertex, Regeneron, Meta, Incyte and others. Arista was first given its lease financing obligation as a debt, because it calls it indebtedness; a blind reader read none, prompt 18 says a lease obligation is no borrowing, and the case asked again is "right as loaded".
- **The ten "cannot tell" are at ten young companies** whose first yearly report prints no borrowings for its oldest year: AppLovin, CoreWeave, CrowdStrike, Ferguson, GE HealthCare, Medline, Rivian, Sunbelt Rentals, Vertiv, and Constellation Energy, whose first report tags its balance sheet for its predecessor only. Their debt of that day is no longer read as zero: nine gates that could be worked out wrongly are open, at five of them. They are for a person.
- **Tests**: `tests/unit/poc/test_poc_checks.py`, `tests/regression/test_poc_figures_nothing_raised.py`.
