# ADR 0150: The second trial works out gates 1, 2 and 13

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-29
- **Decided by**: The author, on 2026-12-29: decisions 1, 2 and 3, and decision 9. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md), and takes up what its decision 4 left to the gate: negative capital.
- Goes with: [ADR 0149](0149-the-second-trial-works-out-the-tax-rate-and-a-year-may-have-none.md), which left open what a gate does with a year that has no tax rate.

## Context

Three gates of the screen read the return on capital (`docs/qarp-screen.md`): gate 1 counts the years above 12%, gate 2 reads the worst year, and gate 13 the return on the capital added in five years. The second trial reads their six figures, each in a run of its own: operating profit, pretax income, income tax, debt, cash and equity. The tax rate is worked out (ADR 0149). The gates were not built.

Measured that day, with no request:

| What | Found |
|---|---|
| The 16 companies that have all six figures (the runs `op-4`, `pt-3`, `tax-2`, `stays-1`, `cash-2`, `equity-3`) | All 217 fiscal years of operating profit follow one another, and each has its balances on its last day and on the day before its first, but Airbnb's oldest |
| The first trial's 406 US companies (`data/poc/all-us-adr-0137/years.csv`), with cash as cash and short-term investments | 366 have ten fiscal years. 254 of them have a year without a tax rate, and 19 a year whose invested capital is zero or below |
| Four ways for gates 1 and 2 to read a year without a rate, on the 366 | Such a year always against the company: 87 pass both gates, and Alphabet, Microsoft and Coca-Cola fail on one such year. Such a year left out: 142 pass, among them 3M, Delta and Marriott, each with a year below 7% before any tax. Every such year at 50%: 126. The author's rule, decision 1: 130 |
| A year on no capital, on the 366 | Counted as clearing the limits where it has an operating profit, five more companies pass gates 1 and 2: HP, VeriSign, NetApp and Fortinet among them |
| Five years in which capital did not rise, on the 366 | 38 companies. Among those that pass gates 1 and 2: Adobe, Agilent, Altria, Expeditors and Verisk; with a year on no capital counted as clearing, Fortinet and VeriSign too |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **A year without a tax rate of its own is taxed at 0% where it has a loss before tax or a tax benefit, and at 50% where its tax is above half its pretax income.** The tax rate itself stays as ADR 0149 has it: a rate or a reason. The gate reads the reason | The author's proposal ("would it make sense to use 0% tax rate, or 50% in the cap case?"), in place of Claude's, which read every such year at 50% |
| 2 | **A year whose average invested capital is zero or below clears both limits where its operating profit is above zero**: the business needs no capital. With an operating profit of zero or below it counts against the company | The author, asked between this and the legacy screen's rule, by which such a year always counts against |
| 3 | **In gate 13, five years in which capital did not rise pass where the after-tax operating profit rose**, and fail where it did not | The author, asked between this, the legacy screen's rule, and a fail |
| 4 | **The return of a fiscal year is its operating profit times (1 less the rate the gate reads), divided by the average of the invested capital on the year's last day and on the day before its first.** Invested capital is debt plus equity less cash, read as it is, also where equity is negative | Claude, from `docs/qarp-screen.md` |
| 5 | **Gate 1 passes with seven or more of the ten newest fiscal years above 12%. Gate 2 passes where every one of the ten is at least 7%. Gate 13 holds the newest fiscal year against the fifth before it**: the rise in after-tax operating profit over the rise in invested capital, at the two year ends, is at least 12% | Claude, from `docs/qarp-screen.md` and the legacy screen |
| 6 | **A company with fewer fiscal years than a gate reads has no verdict**: `not_worked_out`, with the reason `young`. Ten years for gates 1 and 2, six for gate 13. The years are those that follow one another, counted back from the newest | Claude, as the first trial |
| 7 | **Where a figure of a year has no amount, a gate says only what is certain.** Gate 1 passes on seven years that are above 12%, and fails where the years above and the years not known are fewer than seven. Gate 2 fails on a year that is below 7%. Gate 13 fails where the profit did not rise. Otherwise the gate is `not_worked_out`, and names what has no amount | Claude |
| 8 | **The arithmetic is exact**, as in ADR 0149: fractions of whole amounts, held against a limit as fractions, written as percentages with two decimals | Claude |
| 9 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

### Decision 1 on a small example

The invested capital is 100 at both ends of every year.

| Year | Operating profit | Tax rate of the year | Rate the gate reads | Return | Above 12% | At least 7% |
|---|---|---|---|---|---|---|
| 1 | 20 | 25% | 25% | 15% | yes | yes |
| 2 | 20 | none: `benefit` | 0% | 20% | yes | yes |
| 3 | 10 | none: `loss` | 0% | 10% | no | yes |
| 4 | 20 | none: `above` | 50% | 10% | no | yes |
| 5 | 10 | none: `above` | 50% | 5% | no | no |

A year whose rate is `missing` has no rate to read: one of its two figures has no amount (decision 7).

### Decisions 2 and 3 on small examples

| Case | Figures | Verdict |
|---|---|---|
| Capital at or below zero | Debt 20, equity -10, cash 30, so capital -20 at both ends; operating profit 50 | The year is above 12% and clears 7% |
| The same, with a loss | Operating profit -5 | The year is not above 12%, and gate 2 fails |
| Gate 13, capital rose | After-tax profit from 100 to 150, capital from 500 to 800 | 50 over 300 is 16.67%: passes |
| Gate 13, capital did not rise | After-tax profit from 100 to 150, capital from 500 to 450 | Passes |
| Gate 13, the profit did not rise | After-tax profit from 150 to 140, whatever the capital | Fails |

### The verdicts and what a file says

| Verdict | When |
|---|---|
| `passes` | The gate's rule holds |
| `fails` | It does not |
| `not_worked_out` | The company is `young`, or a figure the verdict turns on has no amount |

A year has a return, or one reason it has none: `missing`, where a figure has no amount, and then the file names each; or `no_capital`, where the average invested capital is zero or below.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-29 |
| 2 | `pyvalue.poc2.returns`: the rate a gate reads, invested capital, the return of a fiscal year or the reason it has none, and the six figures of six runs joined by company and fiscal year | Done on 2026-12-29 |
| 3 | `pyvalue.poc2.gates`: the three gates, each a verdict, a value and a reason, and the two files | Done on 2026-12-29 |
| 4 | The command `pyvalue poc2 gates` | Done on 2026-12-29: `data/poc2/worked/<name>/returns.csv` and `gates.csv`, the same bytes when run twice |
| 5 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2026-12-30: the verdicts of the 16 are those counted by hand, and six pass all three gates. The returns of the years with a rate of their own are those of the earlier table at all 16. With the 236 blind readings that fall on an amount a gate reads put in place of the run's amounts, no verdict changes and six values do. One value is within 5% of its limit, Deere's worst year of 6.82%, and Deere fails gate 1 too. On the first trial's figures the 16 get the same verdict in 48 of 48 gates, and of its 366 companies with ten years 130 pass gates 1 and 2 and 85 all three |

### What changed while it was built

Added on 2026-12-29 by Claude, not looked at by the author:

| What | Why |
|---|---|
| The files hold 22 companies, not 16: the six that operating profit was run on and another figure was not (PACCAR, Insulet, Coherent, S&P Global, HCA Healthcare, Chevron) have every gate `not_worked_out`, with the figures and the days that have no amount | The years are those of operating profit. A company a figure lacks is said, not dropped, as in the file of the tax rates |
| A gate's reason says more than why it is not worked out: the year the lowest return is of, the two days gate 13 is between, and how many years on no capital were counted as clearing a limit | A reader of `gates.csv` sees what a verdict rests on without opening `returns.csv` |
| Gate 1 has a value also where it is not worked out: the years that are surely above 12% | It is what was counted |
| The tax is taken off an operating loss at the rate read, like off a profit: CoStar Group's 2025, an operating loss in a year whose tax is above half its pretax income, has a return of -0.62% and not -1.24% | The definition is one formula. No verdict of gates 1 and 2 can turn on it: a loss is below both limits at any rate |
| `percent` in `pyvalue.poc2.tax_rate` writes a number below zero with its sign apart, with a regression test | It was written for tax rates. -1.20% came out as `-2.80`, which nothing reached until a return was written with it |
| `fiscal_years` in `pyvalue.poc2.tax_rate` is public, and `WORKED_FOLDER` moved to `pyvalue.poc2.output` | The returns pair fiscal years the same way, and two modules write to that folder |

## How it is measured

No request is made, so the ledger stays at USD 28.73 of 55. The sample is the 16 companies that have all six figures.

| Measure | Against |
|---|---|
| The verdicts of the 16 | A count made by hand before the code: ADP, McDonald's, Monster Beverage, Intuit, PayPal and Amazon pass all three; Caterpillar and PulteGroup pass gate 1 and fail gate 2; HP passes gates 1 and 2 and fails gate 13; Deere, Kroger, CoStar Group, Sempra, Ford and Coeur Mining fail gate 1; Airbnb is `young` for gates 1 and 2 |
| The yearly returns of the years with a rate | The table of `docs/poc2.md`, "What a year without a rate means for the first gate" |
| The gates worked out again with each blind reading in place of the run's amount | The same verdicts |
| The verdicts that rest on a value within 5% of its limit | Named: they are where one figure off by the trial's tolerance changes a verdict |
| The same rule on the first trial's figures for the same 16 | The same verdict, gate by gate |
| The command run twice | The same bytes |

## Alternatives considered

| Alternative | Why not |
|---|---|
| Every year without a rate at 50%, the highest rate a year can have: a gate would hold only what is true at any rate | The author's rule is the plainer one, and reads a loss or a benefit untaxed. On the first trial's 366 companies it passes four more on gates 1 and 2: Amazon, Avery Dennison, Blackstone and TJX |
| A year without a rate always counts against the company | 87 of the 366 pass gates 1 and 2 against 130: the year of a one-off tax charge fails a company whose return was high before and after any tax |
| A year without a rate is left out, and the gates read the others | The year a gate is for is then not read: Caterpillar's 2016 has a return of 2.7% before any tax, and gate 2 would pass on its other years |
| A year on no capital always counts against, as in the legacy screen | The author's choice went the other way. A business that earns a profit on no capital of its own is what the gate looks for |
| Capital that did not rise fails gate 13 | The same: profit that grew with no capital added is the best answer to the gate's question |
| The legacy screen's floor of 1% under which a rise in capital counts as none | It changes no verdict: a small rise under a profit that rose gives a ratio far above the limit |
| A gate with a figure missing is always `not_worked_out` | Seven sure years pass gate 1 whatever an eighth holds, and one sure year below 7% fails gate 2 |

## Not decided here

- A company left out by its kind (ADR 0139, decision 3). None of the 16 is one. Where the kinds are joined to the gates comes with the run of every figure.
- A one-off tax under the limit keeps its rate: Deere's 42% in 2018.
- Gate 13 can pass on the way back from a loss: Airbnb's after-tax profit rose from a loss in 2020, on little added capital.
- The other eleven gates, and where the verdicts of all come together.
