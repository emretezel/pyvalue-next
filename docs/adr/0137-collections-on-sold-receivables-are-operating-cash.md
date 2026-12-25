# ADR 0137: What a company collects on receivables it sold is operating cash

- **Status**: Accepted
- **Date**: 2026-12-25
- **Decided by**: The author, on 2026-12-25, from a question put to them with the figures below ("Count as operating"). How it is carried out, decisions 2 to 4, is Claude's and has not been read by the author.
- Supersedes how decision 1 of ADR 0136 is carried out. That decision stands: the receivable booked for sold receivables is never working capital added.

## Context

A company that sells its receivables is paid a part at once and the rest as its customers pay. Since 2018 a cash-flow statement shows that rest under investing. Operating cash flow then lacks it, and the changes in receivables read as cash tied up:

| Made-up example | As printed | With the collections counted |
|---|---|---|
| Net income | 100 | 100 |
| Collections on sold receivables, under investing | 80 | |
| Operating cash flow | 20 | 100 |
| Working capital added | 80 | 0 |

ADR 0136 took Archer-Daniels-Midland's line out of working capital added. Its operating cash flow stayed as printed, and other companies print no line of their own for it: T-Mobile's sits inside its receivables. The two cash-conversion gates and the price gate read operating cash flow, and the two owner-earnings gates read working capital added.

## Decision

| # | Decision |
|---|---|
| 1 | **The cash a company collects on receivables it sold, less what it pays into them, is operating cash**: the author's choice. Operating cash flow has it added and working capital added has it taken off, for the same period |
| 2 | **The line is told by the name the statement prints for it**, among the lines of the cash-flow statement that are no change in an operating asset or liability: cash receipts, collections or proceeds on sold receivables, on a deferred purchase price, on beneficial or retained interests in securitized receivables, on receivable conduits; and what is paid into them, an investment in a retained interest or a repurchase of sold receivables |
| 3 | **The tag does not tell it.** The companies file the line under a dozen tags, and PG&E files the purchases and sales of a trust's investments under the standard ones. A tag for payments states cash paid as a positive amount, whatever the line is called |
| 4 | **Archer-Daniels-Midland's own line is counted again**, and the collections are taken off: the two are the same amount in each year, so the figure of ADR 0136 stands. The mapping's row for the standard tag is back |

## Alternatives considered

- **Leave the figures as printed.** Put to the author and not chosen.
- **Tell the line by the two standard tags.** Tried and taken back: PG&E's trust investments and XPO's cross-currency swaps of 2022 stand under them, and Dow, Jabil, Howmet, AT&T, AMD and Teva file the line under other tags.

## Consequences

- **149 amounts moved at 15 companies** (`data/poc/all-us-adr-0137/` against `all-us-adr-0136/`): 72 years of operating cash flow and 71 of working capital added, and six amounts of the newest twelve months. 133 of the years are among the ten a gate reads. No gate's readiness changed: 4,942 of 5,278, and 18 doubts asked.

| Company and year | Operating cash flow, as printed | Now | Working capital added, before | Now |
|---|---|---|---|---|
| T-Mobile, 2018 | 3,899 | 9,305 | 5,909 | 529 |
| Constellation Energy, 2023 | -5,301 | 2,039 | 10,145 | 2,805 |
| Kraft Heinz, 2017 | 501 | 2,787 | 3,364 | 1,078 |
| Jabil, fiscal 2017 | -1,464 | 1,257 | 2,464 | -257 |
| Howmet, 2018 | 217 | 1,233 | 1,008 | -8 |
| Archer-Daniels-Midland, 2018 | -4,784 | 3,054 | 794 | 794 |
| Exelon, 2020 | 4,235 | 8,006 | 4,338 | 567 |

  The others are Alliant Energy, AT&T, Dow, DuPont, Teva, AMD, XPO and Roper.
- **T-Mobile's smaller figure brought three of its years under the check**: a line the page sets outside the section was a twentieth of them. The agent took it out (run `issue-4-ak`: one case, kept, USD 0.04; the ledger stands at USD 47.43 of 60).
- **Exelon's 2020 is no longer left as it was** (ADR 0136, last consequence): the collections its statement shows under investing are taken off.
- **A third random sample of 60 years of working capital was read under this rule** (`docs/readings/poc-working-capital-random-third-60.csv`), at 30 companies no reader had read: 59 agree outright, Dow's 2018, Jabil's 2017 and Kraft Heinz's 2017 among them, and one by the second reading, a tax line Marsh & McLennan files as income taxes. The reader of Kraft Heinz said the amounts of 2017 had reached it with its task.
