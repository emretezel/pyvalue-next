# ADR 0144: The second trial reads equity, asked directly, and checked by the balance sheet's own sum

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-28
- **Decided by**: The author, on 2026-12-28: decisions 1 to 3, and those under "Decided by the author after the runs". The rest is Claude's proposal, approved with the plan and not looked at one by one.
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
| `balance:<day>` | The report the day is read from states total liabilities and total assets, and the equity read is not their difference, beyond rounding. Where that report prints no balance sheet of the day, the sums are those of the newest report that does | Refuses |
| `unnamed:<tag>` | A line of the owners' side whose name speaks of a total of equity, minority interests, redeemable interests or preferred stock, that the answer neither names nor holds in a named total | Asks for a reason |
| `outside:<tag>` | A named line that only a note states, or that stands among the assets or liabilities | Asks for a reason |
| `above` | More than total liabilities and equity | Refuses |

`balance` was built to ask for a reason, as a report may tag a total of liabilities that leaves something out. Since the author's decision of 2026-12-28, after the runs, it refuses: the agent mends its lines, or after three answers the company goes to a person.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-28 |
| 2 | A figure's side of the balance sheet is one of three: owed, owned, the owners'. No change for debt and cash | Done on 2026-12-28: `Side` in `pyvalue.poc2.lines`. The openings on both debts and on cash and 265 saved answers of 20 runs, judged before and after: byte for byte the same |
| 3 | Equity: its words, names, place, companies and the doubt `balance`. Tested on a scripted model | Done on 2026-12-28: `pyvalue.poc2.equity`; Coherent and S&P Global in `pyvalue.poc2.companies`; `off_balance` in `pyvalue.poc2.place_doubts`. `pyvalue poc2 run --figure total_equity`. What was changed beside the plan is under "Changed while it was built" |
| 4 | The 22 openings and a naive answer judged by code, with no request | Done on 2026-12-28; the results are under "Equity tried with no request" |
| 5 | The blind readings, before any run | Done on 2026-12-28: 110 readings in `docs/readings/poc2-equity-110.csv`, committed before any model was asked for equity. No day drawn at Coherent has its preferred stock, so the balance check alone tells on it there |
| 6 | The runs: the 17 picked to tune the words, then the 22 twice with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-28: five runs, USD 0.33. Equity agrees with all 110 blind readings in both full runs, which give the same amount on all 934 days. What was changed between the runs is under "Changed by the runs" |

### Changed while it was built

| Seen | Changed |
|---|---|
| The statement of equity tags retained earnings as a part of equity, 44,595 million at McDonald's where the whole is below 10,000 | The doubt about a part larger than the whole is not asked of equity |
| McDonald's equity fell below zero in 2016 and was taken for a line gone missing | A stretch of days below zero is not `low` |
| The check for a line left out on a day failed with an error where equity is below zero and the line is not stated | Mended, with a regression test. Debt and cash could not meet it |
| Airbnb's balance sheet of the end of 2019 is only in a report in pages. Its preferred stock, 3,232 million, stands beside an equity of 808 million below zero | The doubt `no_sheet` of cash is asked of equity too. The plan had left it to cash |
| The words of `low` spoke of borrowings for every figure | They name the figure. One saved answer on cash reads its doubt in other words; its judgement is the same |

### Equity tried with no request

Three made-up answers at each of the 22 companies, each one line read as a sum.

| Answer | Found |
|---|---|
| The total stated on every day, with every line between the liabilities and equity | Kept with no doubt at 18. The four others are right to ask: PayPal, CoStar Group and Coherent, whose total stated on every day lacks the minority shareholders on some, and Airbnb, whose oldest day is in pages |
| That total alone | Asked about at Deere, Ford, Sempra, S&P Global and Coherent, which print a line between the two, and at PayPal, CoStar Group and Airbnb as above |
| Both totals added up | Kept at none of the ten companies that state both. Nine are refused; ADP, which prints no sum of the two, is asked for a reason under three keys |

The doubt `balance` was raised at no right answer. An opening is 6,000 characters on average, that of cash 5,877.

### Changed by the runs

The words are version 3 since the third run on the picked companies, and were frozen for the two full runs. All of this is Claude's.

| Seen | Changed |
|---|---|
| McDonald's equity of 2018-03-31 was read as 4,718.8 million above zero in the first run. The page and the balance sheet's tag say below zero. A report of 2019 tags the day with the wrong sign, the opening showed that later amount, and the agent turned the sign of what code read. No blind reading was of that day | The tables show the amount code reads: a report whose balance sheet shows the day goes before a later one that states it elsewhere, as the load has it (ADR 0097). The words say that the sign is always `+` |
| The same change reaches debt and cash | Twelve lines of their tables change, such as Northern Trust's deposits with banks, 17.5 million to 13,535.5. None of the 265 saved answers changes in an amount, a doubt or its judgement. The two debts and cash were not asked again |
| ADP's equity of four days, 2017-06-30 to 2018-03-31, was read in the second run as what a note of a later year restates it to, 4,984 million for 3,977. The agent did it on purpose and said so | The words keep to the balance sheet's total, and `balance` looks at the day's own balance sheet where the report read from has none |

### Decided by the author after the runs

On 2026-12-28:

| Decision | Why |
|---|---|
| **Equity is read as the balance sheet of the day prints it**, not as a later report restates it | Debt and cash are read so |
| **`balance` refuses, and no reason is taken** | In the run `equity-picked-2` the agent saw that ADP's equity was not the balance sheet's, and explained it away. The words are version 4 for it. No answer of the two full runs is refused, and a third with these words, `equity-3`, gives the same amounts |
| **Operating profit waits** | The author's word |

## How it is measured

| Measure | Against |
|---|---|
| Equity on 110 days, within 5% | The blind readings |
| Two runs of the 22 | Each other, day by day |
| Year-ends | The first trial's, in `data/poc/all-us-adr-0137/years.csv` |
| Requests, tokens and cost a company | Those of cash |

The ledger stood at USD 22.72 of 55 before the runs and stands at USD 23.05 after them. They were to stop at USD 4.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Code works equity out as total assets less total liabilities, with no question | 7 of the 20 state no total liabilities; and a check that is also the answer checks nothing |
| The parent's shareholders' equity alone | Debt and cash are the whole group's, so the capital would lack a part |
| Operating profit first | It needs quarters worked out from the year to date. Equity completes invested capital with what is built |

## Not decided here

- Invested capital and the gates that read it.
