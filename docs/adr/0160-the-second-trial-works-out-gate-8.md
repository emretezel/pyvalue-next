# ADR 0160: The second trial works out gate 8

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: The author for decisions 2 and 4, each asked on 2026-12-31, the first on a small example, and for the standing rule of decision 8. The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Adds one gate to those of [ADR 0150](0150-the-second-trial-works-out-gates-1-2-and-13.md), [ADR 0154](0154-the-second-trial-works-out-gate-5.md), [ADR 0156](0156-the-second-trial-works-out-gate-10.md) and [ADR 0158](0158-the-second-trial-works-out-gates-6-and-7.md), and takes their rules for the arithmetic and for a period that is joined by its days.
- Goes with: [ADR 0159](0159-the-second-trial-reads-depreciation-and-amortisation.md), which read the one figure the gate lacked and left open what the gate says where the earnings are zero or below, or where cash is above debt. This record answers both.

## Context

Gate 8 of the screen, `leverage`, asks whether the debt is small against what the business earns (`docs/qarp-screen.md`): net debt divided by operating profit plus depreciation and amortisation, of the trailing twelve months, at most 2.5. The second trial reads total debt (ADR 0141), cash (ADR 0143), operating profit (ADR 0145) and, since ADR 0159, depreciation and amortisation, each in runs of its own. The gate was not built.

Gate 9, `debt_service`, passes a company whose gate 8 is at most 1.5 without reading its interest, so gate 8 comes before it.

Measured on 2026-12-31, with no request and nothing written:

| What | Found |
|---|---|
| The companies that have all four figures | 22: those of operating profit (the run `op-5`). Each has the twelve months of operating profit and of depreciation and amortisation on the same days, and a total debt (`debt-3`) and a cash (`cash-4`) on their last day. No amount is missing |
| The other ten of depreciation's 32 | No debt, cash or operating profit read: Altria, Archer-Daniels-Midland, Berkshire Hathaway, Blackstone, CME Group, Kimberly-Clark, Netflix, Revolution Medicines, T-Mobile and Yum! Brands |
| Depreciation and amortisation | Read in two runs, `da-picked-1` of 27 companies and `da-drawn-1` of five; the command takes one run a figure |
| Gate 8 on the 22, counted by hand | 17 pass and 5 fail. Three have cash at or above their debt: Monster Beverage, Airbnb and Coeur Mining. Five are above 2.5: McDonald's 2.52, HCA Healthcare 3.11, Deere 4.54, Sempra 8.32 and Ford 180.89. None has earnings of zero or below: Ford's operating loss of 7,136 million is less than its depreciation of 7,849 |
| The six companies that pass gates 1, 2, 5, 6, 7, 10 and 13 | Four pass gate 8: Monster Beverage, ADP 0.25, Intuit 0.17 and PayPal 0.02. McDonald's fails by 0.02 and HCA Healthcare at 3.11 |
| Earnings of zero or below in the twelve months, on the first trial's 406 US companies (`data/poc/all-us-adr-0137/years.csv`; cash there is cash and short-term investments) | 13 companies. Eight have cash above their debt: Cloudflare, Insmed, IonQ, Natera, Revolution Medicines, Rivian, Roblox and Rocket Lab. Five have net debt: AST SpaceMobile, International Paper, Snowflake, Strategy and Kraft Heinz. All 13 have a loss year among their ten, so gate 10 fails each |
| Cash above debt with earnings above zero, on the same 406 | 89 companies |
| Within 5% of the limit, on the same 406 | 18 companies, McDonald's among them at 2.52 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The leverage of a company is its net debt divided by its earnings.** Net debt is total debt less cash on the last day of the newest twelve months, each as the trial reads it: financing obligations in the debt and leases out (ADR 0141, ADR 0142); cash with short-term investments and long-term marketable securities (ADR 0143). The earnings are the operating profit of those twelve months (ADR 0145) plus their depreciation and amortisation, of property and of intangible assets (ADR 0159). **Gate 8 passes where the leverage is at most 2.5** | Claude, from `docs/qarp-screen.md` and the legacy screen's `net_debt_to_ebitda` |
| 2 | **Where the cash is at or above the debt, gate 8 passes, whatever the earnings**: nothing is divided | The author, 2026-12-31, on company E of the example below |
| 3 | **Where the net debt is above zero and the earnings are zero or below, gate 8 fails**: nothing is divided | Claude, as ADR 0158, decision 2: a debt that nothing earned stands against is not small |
| 4 | **The gate is worked out on the 22 companies that have all four figures.** Debt, cash and operating profit are not asked of the other ten, and they have no row of gate 8 | The author, 2026-12-31, asked between this, all 32 and the 22 with seven more |
| 5 | **The periods are the twelve months of operating profit**, joined to depreciation and amortisation by company and last day, and to total debt and cash by company and that day. A depreciation that does not cover the same days is not the period's: it is missing | As ADR 0158, decision 8 |
| 6 | **Where an amount is missing, the gate is not worked out, and names what is missing.** It still passes on a debt and a cash that are read where the cash is at or above the debt, whatever else is missing. Where operating profit has no twelve months, the gate is not worked out | Claude. Decision 2 needs no earnings; nothing else is sure with an amount unknown. The newest fiscal year in the twelve months' place (ADR 0092) is not built, as for gate 6 |
| 7 | **The arithmetic is exact**: fractions of whole amounts, held against the limit as fractions, written as a ratio with two decimals | As ADR 0150, decision 8 |
| 8 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

### Decisions 1 to 3 on a small example

| Company | Debt | Cash | Earnings | Gate 8 |
|---|---|---|---|---|
| A | 300 | 100 | 100 | Passes: 2.00 |
| B | 400 | 100 | 100 | Fails: 3.00 |
| C | 100 | 150 | 100 | Passes: no net debt |
| D | 300 | 100 | -20 | Fails: no earnings |
| E | 100 | 150 | -20 | Passes: no net debt |

The author was asked about E, between passing, failing and no verdict.

### The verdicts and what a file says

The verdicts are those of ADR 0150: `passes`, `fails`, `not_worked_out`. One row a company in `gates.csv`, between the rows of gates 7 and 10, in the screen's order. The value is the leverage, where one was divided, and the reason names the twelve months by their last day, or says that there is no net debt, or no earnings.

A company's twelve months have a leverage, or one reason they have none: `no_net_debt`, where the cash is at or above the debt; `no_earnings`, where the net debt is above zero and the earnings are zero or below; or `missing`, and then the file names each amount. `leverage.csv`, beside `returns.csv`, `margins.csv` and `conversions.csv`, holds one row a company: the four amounts, the net debt, the earnings and the leverage.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | The run `da-1`: the 32 saved answers of `da-picked-1` and `da-drawn-1` copied in and replayed with no request | Done on 2026-12-31: 31 answers kept and Revolution Medicines' refused, as in `da-picked-1`. No row was added to the ledger, and the 1,687 rows are those of the two runs |
| 3 | `pyvalue.poc2.leverage`: the leverage of a company's twelve months or the reason it has none, the four figures of four runs joined, and the file | Done on 2026-12-31 |
| 4 | `pyvalue.poc2.gates`: gate 8, a verdict, a value and a reason, beside gates 1, 2, 5, 6, 7, 10 and 13 | Done on 2026-12-31 |
| 5 | The command `pyvalue poc2 gates` takes the run depreciation and amortisation is taken from, and writes `leverage.csv` | Done on 2026-12-31: `--depreciation-run`, `data/poc2/worked/<name>/leverage.csv` beside the other files, the same bytes when run twice |
| 6 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2026-12-31: the verdicts and the values of the 22 are those counted by hand, 17 pass and 5 fail. The rows of the other seven gates are the same, and the files of the returns, the margins and the conversions the same bytes as in `gates-30`. The first trial's figures give the same verdict at all 22. The 56 blind readings that fall on the period change no verdict in the run's place; none is of the twelve months of operating profit. McDonald's, at 2.52, is the one verdict within 5% of the limit. Of the six companies that pass gates 1, 2, 5, 6, 7, 10 and 13, four pass gate 8 |

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| A helper in `pyvalue.poc2.output`, `days_of`: the amounts of a balance by company and day. It was `returns._days`, and `returns` now calls it, with the same results | Gate 8 reads a balance on one day as the returns do, with no second copy |
| A company whose operating profit has fiscal years and no twelve months gets a row of gate 8 that is `not_worked_out` and says so, made by `gates._no_twelve_months`, which gate 6 now calls too | Decision 6. The leverages hold one row for each twelve months of operating profit, so such a company is in none of them, and would have had no row and no reason |
| A company met only in the leverages gets gate 8 alone | As a company met only in its twelve months gets gate 6 alone (ADR 0158). The command never meets it |
| The context's count by hand was first made on the runs `op-4`, `stays-2` and `cash-3`, and made again on `op-5`, `debt-3` and `cash-4`, which the folder `gates-30` is made from, before this record was written | The plan named the older runs. The verdicts are the same on both; PulteGroup's value is 0.33 on the newer runs and 0.34 on the older |
| The folder the command writes is `gates-30-leverage` | The companies are the 30 of `gates-30`: gate 8 adds a row to 22 of them and no company |
| `docs/qarp-screen.md` gives gate 8's periods as the trailing twelve months, with debt and cash on their last day | The balances are of one day, as gate 12's row says of its own |

## How it is measured

No conversation is held: the ledger stands at USD 43.92 of 55 before and after. The sample is the 22 companies that have all four figures.

| Measure | Against |
|---|---|
| The verdicts and the values of the 22 | The count made by hand before the code, in the context above |
| The rows of `da-1` | Those of `da-picked-1` and `da-drawn-1`: the same |
| The rows of gates 1, 2, 5, 6, 7, 10 and 13, and the files of the returns, the margins and the conversions | Those of `data/poc2/worked/gates-30/`: the same bytes |
| The blind readings of the four figures that fall on the twelve months or on their last day | The run's amounts, and each verdict that changes with a reading in their place |
| The same code on the first trial's figures of the same 22 | The verdicts, each difference named |
| The verdicts that rest on a value within 5% of the limit | Named |
| The command run twice | The same bytes |

## Alternatives considered

| Alternative | Why not |
|---|---|
| Cash above debt fails where the earnings are zero or below, as twelve months without a profit fail gate 6 | The author's choice went the other way: the gate asks about the debt, and there is none to hold against anything. Gates 5, 6 and 10 judge the losses |
| Cash above debt with no earnings leaves the gate `not_worked_out` | The author's choice went the other way. Nothing is missing: all four figures are read |
| The ratio is divided where the net debt is zero or below, and written below zero | A leverage of -3.18 says nothing that "no net debt" does not, and with earnings below zero the ratio would come out above zero |
| Debt, cash and operating profit asked of the other ten companies, or of seven of them | The author's choice went the other way: 21 to 30 conversations, and the six companies that pass every gate built so far are all among the 22 |
| The legacy rule: earnings of zero or below give no metric, and the screen fails | The same as decision 3 for a company with net debt. For one without, the author's choice is decision 2 |
| Gate 8 reads the newest fiscal year where the twelve months cannot be made (ADR 0092) | Not needed by any of the 22. Left to when a company needs it, as for gate 6 |
| The amounts of gate 8 in a file with the conversions | They are of one day and one period a company, and of other figures: a file of their own, as the returns and the margins have |

## Not decided here

- What gate 9 makes of a company that passes gate 8 with no net debt and no earnings: the first trial spared such a company nothing (`pyvalue.poc.cases`).
- Whether lease liabilities count as debt (ADR 0142 leaves them out). McDonald's is 0.02 above the limit without them.
- Gate 8 for the ten companies without debt, cash and operating profit.
- A maker with a lending arm (Deere, Ford, Caterpillar, PACCAR): the arm's debt is in the figure, and such a company stays in the screen (ADR 0142). Deere and Ford fail gate 8 as it stands.
- Gate 8 where no twelve months can be made: the newest fiscal year in their place (ADR 0092).
- The figure's basis where a business was sold: a cash-flow statement may add back the depreciation of a business the operating profit leaves out (ADR 0159, S&P Global).
- A company left out by its kind (ADR 0139, decision 3): where the kinds are joined to the gates is still open, as in ADR 0150.
