# ADR 0144: The second trial reads equity, asked directly, and checked by the balance sheet's own sum

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-28
- **Decided by**: The author, on 2026-12-28: decisions 1 to 3. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: ADR 0141 and ADR 0143 (total debt and cash, asked directly; their words and saved answers are unchanged).

## Context

The return on invested capital divides after-tax operating profit by debt plus equity less cash. The second trial reads debt and cash. Equity is the last part of invested capital it lacks, and is a balance of one day like the other two.

Measured that day on the saved reports of the 20 companies of cash, with no request:

| What | Found |
|---|---|
| A total of equity | Stated on every wanted day at all 20 |
| Two totals, with and without the minority shareholders' part | Stated on the same day at 9 of the 20, on 14 to 44 days. Added up they count equity twice |
| Total liabilities | Stated at 13 of the 20. There total assets less total liabilities was equity with the redeemable lines, in every report checked |
| The same sum across two reports | Fails on some days of ADP, Ford and Intuit, 2015 to 2018: probably a later report restated equity. The reason was not looked up |
| Lines printed between the liabilities and equity | Redeemable minority interests at Deere, Ford and Sempra. No preferred stock at any of the 20 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Equity is the next figure, before operating profit** | The author |
| 2 | **Equity is all that belongs to owners: the parent's shareholders, the minority shareholders, and the redeemable minority interests and preferred stock printed between the liabilities and equity** | The author, asked about the last two |
| 3 | **It is tried on 22 companies**: the 20 of cash, with Coherent (preferred stock between the liabilities and equity) and S&P Global (redeemable minority interests) added | The author, asked between the 22 and the 20 |
| 4 | **The exchange is that of cash** (ADR 0143): the lines once, with their amount on every day, no tool to try an answer, at most 12 requests, no conversation on the kind | Claude's proposal |
| 5 | **Code holds the answer against the balance sheet's own sum**: total assets less total liabilities, both of the report the day is read from | Claude's proposal |
| 6 | **Equity is read blind before its first run**, five days a company | Claude's proposal, as ADR 0139's decision 7 |

### On a small example

| Line of a made-up balance sheet | 2025 | Equity |
|---|---|---|
| Total assets | 300 | |
| Total liabilities | 177 | |
| Redeemable minority interests | 5 | Yes |
| Preferred stock, printed below the liabilities | 8 | Yes |
| Shareholders' equity of the parent | 100 | Yes |
| Minority interests | 10 | Yes |
| Total equity | 110 | The two lines above it; named in their place |
| **Equity, as code reads it** | **123** | 300 less 177 |

Negative equity stays negative. Preferred stock among the liabilities is no equity, and preferred stock inside the total of equity is counted with it.

### The doubts of equity

The doubts any figure has hold as they are. Those of a figure's place take equity's form:

| Key | For equity | What code does |
|---|---|---|
| `balance:<day>` | The report the day is read from states total liabilities and total assets, and the equity read is not their difference, beyond rounding | Asks for a reason |
| `unnamed:<tag>` | A line of the owners' side whose name speaks of a total of equity, minority interests, redeemable interests or preferred stock, that the answer neither names nor holds in a named total | Asks for a reason |
| `outside:<tag>` | A named line that only a note states, or that stands among the assets or liabilities | Asks for a reason |
| `above` | More than total liabilities and equity | Refuses |

`balance` asks and does not refuse: a report may tag a total of liabilities that leaves something out.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-28 |
| 2 | A figure's side of the balance sheet is one of three: owed, owned, the owners'. No change for debt and cash | To do |
| 3 | Equity: its words, names, place, companies and the doubt `balance`. Tested on a scripted model | To do |
| 4 | The 22 openings and a naive answer judged by code, with no request | To do |
| 5 | The blind readings, before any run | To do |
| 6 | The runs: the 17 picked to tune the words, then the 22 twice with the words frozen; recorded in `docs/poc2.md` | To do |

## How it is measured

| Measure | Against |
|---|---|
| Equity on 110 days, within 5% | The blind readings |
| Two runs of the 22 | Each other, day by day |
| Year-ends | The first trial's, in `data/poc/all-us-adr-0137/years.csv` |
| Requests, tokens and cost a company | Those of cash |

The ledger stands at USD 22.72 of 55. The runs stop and are reported where they pass USD 4.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Code works equity out as total assets less total liabilities, with no question | 7 of the 20 state no total liabilities; and a check that is also the answer checks nothing |
| The parent's shareholders' equity alone | Debt and cash are the whole group's, so the capital would lack a part |
| Operating profit first | It needs quarters worked out from the year to date. Equity completes invested capital with what is built |

## Not decided here

- Whether `balance` should refuse.
- Invested capital and the gates that read it.
