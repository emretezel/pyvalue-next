# ADR 0158: The second trial works out gates 6 and 7

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: The author for decisions 2 and 10, each asked on 2026-12-31, the first on a small example, and for the standing rule of decision 11. The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Adds two gates to those of [ADR 0150](0150-the-second-trial-works-out-gates-1-2-and-13.md), [ADR 0154](0154-the-second-trial-works-out-gate-5.md) and [ADR 0156](0156-the-second-trial-works-out-gate-10.md), and takes their rules for a young company and for the arithmetic.
- Goes with: [ADR 0157](0157-the-second-trial-reads-operating-cash-flow-as-printed.md), which left open what gate 6 says where the net income of the twelve months is zero or below. This record answers it. And with [ADR 0155](0155-the-second-trial-reads-net-income-the-groups-as-printed.md), whose figure the two gates divide by.

## Context

Gates 6 and 7 of the screen, `cash_conversion` and `cash_conversion_ten_years`, ask whether the profits arrive as cash (`docs/qarp-screen.md`): operating cash flow divided by net income, at least 0.90. Gate 6 reads the trailing twelve months, and gate 7 the middle value of the same ratio over ten fiscal years, loss years left out. The second trial reads net income since ADR 0155 and operating cash flow since ADR 0157, each in runs of its own. The gates were not built.

They are the first gates of the second trial that read the trailing twelve months: gates 1, 2, 5, 10 and 13 read fiscal years alone.

Measured on 2026-12-31, with no request and nothing written:

| What | Found |
|---|---|
| The 28 companies that have both figures (the runs `ni-1`, `ocf-picked-1` and `ocf-drawn-1`) | Each has the twelve months of both, on the same days. All 275 fiscal years of net income have an operating cash flow of the same days, and none lacks an amount. No net income is exactly zero |
| T-Mobile and Archer-Daniels-Midland | Operating cash flow is read (ADR 0157), net income is not: no gate 6 or 7 as the runs stand |
| Gate 6 on the 28, counted by hand | 21 pass and 7 fail: five below 0.90 (Coherent -0.06, Berkshire Hathaway 0.58, Yum! Brands 0.59, PulteGroup 0.78, Blackstone 0.87), and two on a loss in the twelve months (Ford, Revolution Medicines) |
| Gate 7 on the 28, counted by hand | 23 pass, 3 fail (Blackstone 0.57, Berkshire Hathaway 0.68, PulteGroup 0.84), and 2 have too few years (Airbnb, Revolution Medicines) |
| A loss in the twelve months, on the first trial's 406 US companies (`data/poc/all-us-adr-0137/years.csv`, the group's net income) | 27 companies. 21 of them have an operating cash flow above zero: Ford's loss is 7,776 million and its cash 14,972. Four of the 27 have no loss among their ten fiscal years, so gate 10 does not fail them: Fiserv, Gilead, Global Payments and Trimble |
| Loss years among the ten fiscal years, on the same 406 | 232 companies have none and 56 have one. 17 have fewer than six years with a profit, and 15 of those would pass gate 7 on the years they have (Twilio and Alnylam on one year each). Five have no year with a profit |
| Verdicts of the whole screen that turn on decisions 4 and 5 | None: gate 10 reads the same ten fiscal years of the same net income, and fails on one year below zero (ADR 0156) |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The cash conversion of a period is its operating cash flow divided by its net income**, each as the trial reads it: the cash as printed, a sold business in it, with what a company collects on receivables it sold added (ADR 0157, ADR 0137); the group's net income, as printed (ADR 0155). **Gate 6 passes where the conversion of the trailing twelve months is at least 0.90** | Claude, from `docs/qarp-screen.md` and the legacy screen's `cfo_to_ni_ttm` |
| 2 | **Where the net income of the twelve months is zero or below, gate 6 fails**, whatever the cash: nothing is divided | The author, 2026-12-31, on the example below |
| 3 | **Gate 7 passes where the middle value of the conversions of the ten newest fiscal years is at least 0.90.** A year whose net income is zero or below has no conversion and is left out. Of an even number of years the middle value is halfway between the two in the middle | Claude, from `docs/qarp-screen.md` and the legacy screen's `cfo_to_ni_10y_median` |
| 4 | **Gate 7 asks for no least number of years with a profit.** The legacy screen asked for six of ten | Claude: the rule would be one more, and no verdict of the screen turns on it |
| 5 | **Where none of the ten years has a profit, gate 7 fails**: both figures are read, and no profit arrived as cash | Claude, as ADR 0154, decision 2 |
| 6 | **A company with fewer than ten fiscal years has no verdict in gate 7**: `not_worked_out`, with the reason `young`. The years are those that follow one another, counted back from the newest. Gate 6 reads no fiscal year and has no such rule | As ADR 0150, decision 6, and ADR 0156, decision 2 |
| 7 | **Where an amount is missing, a gate is not worked out, and names what is missing.** Gate 6: where a figure has no twelve months, or the two do not cover the same days. It still fails on a net income that is read and is zero or below, whatever the cash. Gate 7: where a year it reads lacks an amount its conversion needs. A year whose net income is read and is zero or below is left out whether its cash is read or not | Claude. A middle value cannot be told to be sure with a year unknown, so gate 7 has no rule of "only what is certain" |
| 8 | **The periods are those of net income**, joined to operating cash flow by company, kind of period and last day. A cash flow that does not cover the same days as the net income is not the period's: it is missing | As ADR 0154, decision 6, and ADR 0156, decision 5 |
| 9 | **The arithmetic is exact**: fractions of whole amounts, held against the limit as fractions, written as a ratio with two decimals | As ADR 0150, decision 8 |
| 10 | **Net income is read for T-Mobile and Archer-Daniels-Midland**, so that the gates are worked out on the 30 companies of operating cash flow. Two conversations | The author, 2026-12-31, asked between this and the 28 alone |
| 11 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

### Decisions 1 to 6 on a small example

| Company | Net income and operating cash flow | Gate |
|---|---|---|
| A, the twelve months | 100 and 110 | Gate 6 passes: 1.10 |
| B, the twelve months | 100 and 70 | Gate 6 fails: 0.70 |
| C, the twelve months | -50 and 80 | Gate 6 fails: no profit |
| D, ten years | Conversions of 0.80, 1.00, 1.20 and seven of 1.10 | Gate 7 passes: 1.10 |
| E, ten years | Nine conversions of 1.10 and one loss year | Gate 7 passes: 1.10, on nine years |
| F, ten years | Ten loss years | Gate 7 fails: no year with a profit |
| G, eight years | Any | Gate 7 is `not_worked_out`: `young` |

The author was asked about C, between failing, passing where the cash is above zero, and no verdict.

### The verdicts and what a file says

The verdicts are those of ADR 0150: `passes`, `fails`, `not_worked_out`. Two rows a company in `gates.csv`, between the rows of gates 5 and 10, in the screen's order. Gate 6's value is the conversion of the twelve months, and its reason names their last day, or says that they hold no profit. Gate 7's value is the middle value, and its reason counts the years it is of and the years left out.

A period has a conversion, or one reason it has none: `missing`, where an amount the ratio needs is not there, and then the file names each; or `no_profit`, where the net income is zero or below. `conversions.csv`, beside `returns.csv` and `margins.csv`, holds one row a fiscal year and one for the twelve months of each company.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | The runs: `ni-2`, the 28 saved answers of `ni-1` replayed and net income asked of T-Mobile and Archer-Daniels-Midland; `ocf-1`, the 30 saved answers of `ocf-picked-1` and `ocf-drawn-1` replayed with no request. Net income's companies in `pyvalue.poc2.companies` become the 30 | Done on 2026-12-31: 30 answers kept in each run. The two conversations took one request each and USD 0.019, and the ledger stands at USD 42.38 of 55. The rows of the companies read before are those of the earlier runs: 1,471 of net income and 1,579 of operating cash flow |
| 3 | `pyvalue.poc2.conversion`: the conversion of a period or the reason it has none, the two figures of two runs joined, and the file | Done on 2026-12-31 |
| 4 | `pyvalue.poc2.gates`: gates 6 and 7, a verdict, a value and a reason each, beside gates 1, 2, 5, 10 and 13 | Done on 2026-12-31 |
| 5 | The command `pyvalue poc2 gates` takes the run operating cash flow is taken from, and writes `conversions.csv` | Done on 2026-12-31: `--operating-cash-flow-run`, `data/poc2/worked/<name>/conversions.csv` beside the other files, the same bytes when run twice |
| 6 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2026-12-31: the verdicts and the values of the 28 are those counted by hand. On the 30, 22 pass gate 6 and 8 fail; 25 pass gate 7, 3 fail and 2 are too young. T-Mobile passes both, 2.54 and 3.15; Archer-Daniels-Midland fails gate 6 at 0.59 and passes gate 7 at 1.47. The rows of gates 1, 2, 5, 10 and 13 of the 28 are the same, and the files of the returns and the margins the same bytes. The first trial's figures give the same verdict in all 60 gates. The 118 blind readings of a fiscal year change no verdict in the run's place; none is of the twelve months, so gate 6 is held against the first trial alone. The six companies that pass gates 1, 2, 5, 10 and 13 pass gates 6 and 7 too |

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| Two helpers in `pyvalue.poc2.output`: `periods_of`, a figure's periods of one kind by company and last day, and `two_decimals`, a fraction as text. `tax_rate.fiscal_years` and `tax_rate.percent` now call them, with the same results | The twelve months need the guard the fiscal years have against a period read twice, and a ratio the rounding a percentage has, each with no second copy |
| `gates_of` of `pyvalue.poc2.gates` takes the conversions beside the returns, the margins and net income. A company met only in its twelve months gets gate 6 alone | Gate 7 reads fiscal years, and a company without one has none to count. The command never meets it |
| A period whose net income is read and is zero or below has no profit whether its cash is read or not, in the file too | Decision 7, said once, in `Conversion.verdict` |
| `ni-2` was first replayed on the 28 alone, under a limit of USD 42.41, before net income's companies became the 30; then run on the 30 under USD 42.55, which asked the two. `ocf-1` was replayed under USD 42.43. Each one company at a time | A saved answer that was not found would have been asked: the limits kept that to one conversation, and showed the 28 were found before the two were asked |
| `ni-2` and `ocf-1` were scored against the blind readings: 135 of 140 agree and none differ, and 137 of 150 agree and four differ | The same as the runs they are made of |
| The test of operating cash flow's companies says they are those of revenue and the two added, where it said those of net income | Net income's companies are now the same 30 |
| `docs/operations.md` names the run of net income among the command's options | It was left out when gate 10 was built |

## How it is measured

Two conversations are held, on net income at T-Mobile and Archer-Daniels-Midland; the ledger stands at USD 42.36 of 55 before them and at USD 42.38 after. Everything else is made with no request. The sample is the 30 companies of operating cash flow.

| Measure | Against |
|---|---|
| The verdicts and the values of the 28 | The count made by hand before the code, in the context above |
| T-Mobile and Archer-Daniels-Midland | Named. Archer-Daniels-Midland's gate 7 turned on the collections in the first trial's fiscal years: -0.27 as printed and 1.47 with them counted (ADR 0157) |
| The net income of the two | The first trial's fiscal years. No blind reading of it was made for them |
| The rows of `ni-2` and `ocf-1` for the companies read before | Those of `ni-1`, `ocf-picked-1` and `ocf-drawn-1`: the same |
| The rows of gates 1, 2, 5, 10 and 13, and the files of the returns and of the margins | Those of `data/poc2/worked/gates-28/`: the same bytes |
| The blind readings of the two figures that fall on a period the gates read | The run's amounts, and each verdict that changes with a reading in their place |
| The same code on the first trial's figures of the same 30 | The verdicts, each difference named |
| The verdicts that rest on a value within 5% of the limit | Named |
| The command run twice | The same bytes |

## Alternatives considered

| Alternative | Why not |
|---|---|
| A loss in the twelve months passes gate 6 where the cash is above zero: the cash is then more than the profit | The author's choice went the other way. 21 of the first trial's 27 would pass a gate that asks whether profits arrive as cash with no profit to show |
| A loss in the twelve months leaves gate 6 `not_worked_out` | The author's choice went the other way. Nothing is missing: both figures are read |
| Gate 7 asks for six years with a profit of the ten, as the legacy screen did | One more rule, and gate 10 fails every company it would touch. It can be added where gate 7 is read without gate 10 |
| A loss year counts as below the limit in gate 7 | The screen's words leave it out, and gate 10 is where a loss year is judged. Of the first trial's 406, 20 verdicts of gate 7 would turn, all at companies gate 10 fails |
| Gate 6 reads the newest fiscal year where the twelve months cannot be made (ADR 0092) | Not needed by any of the 30, and by one of the first trial's 406. Left to when a company needs it |
| A file of years and a file of the twelve months | One file with the kind of period in a column, as a run's file of a figure has it |
| The gates on the 28, without the two conversations | The author's choice went the other way: Archer-Daniels-Midland is the company whose gate 7 turns on the rule of ADR 0137 |

## Not decided here

- Gate 6 where no twelve months can be made: the newest fiscal year in their place (ADR 0092). Such a company's gate 6 is `not_worked_out` as this stands.
- A business that is old and counts as young: a spin-off, or a company under a new SEC number (`docs/poc-agent.md`, open item 20).
- A company left out by its kind (ADR 0139, decision 3): where the kinds are joined to the gates is still open, as in ADR 0150.
- A company whose net income holds gains that are no cash from operating: Berkshire Hathaway's holds the change in the value of its shares, and Blackstone's the gains of its funds. Both fail the two gates as they stand.
