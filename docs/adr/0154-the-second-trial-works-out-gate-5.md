# ADR 0154: The second trial works out gate 5

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: Claude's proposal, approved by the author with the plan on 2026-12-31 and not looked at one by one. Decision 7 is the author's standing rule.
- Adds a gate to those of [ADR 0150](0150-the-second-trial-works-out-gates-1-2-and-13.md), and takes its rules for a young company, for a missing figure and for the arithmetic.
- Goes with: [ADR 0153](0153-the-second-trial-reads-revenue-the-total-the-costs-are-taken-off.md), which left what a margin means on a revenue of zero or below to the gates that divide by it. This record answers it for gate 5 only.

## Context

Gate 5 of the screen, `operating_margin_floor`, asks whether the business stays profitable in its worst year (`docs/qarp-screen.md`): operating profit divided by revenue, the lowest of seven fiscal years, at least 5%. The second trial reads operating profit (ADR 0145) and, since 2026-12-31, revenue (ADR 0153), each in a run of its own. The gate was not built.

Measured on 2026-12-31, with no request and nothing written:

| What | Found |
|---|---|
| The 22 companies that have both figures (the runs `op-5` and `rev-2`) | Every one has seven fiscal years that follow one another, none lacks a figure in them, and none has a year without revenue. The two figures of a year cover the same days in all of them |
| The gate on the 22, counted by hand | 13 pass and 9 fail |
| The 46 blind readings that fall on a fiscal year the gate reads, 23 of each figure | All agree with the runs |
| The first trial's figures for the same 22 (`data/poc/all-us-adr-0137/years.csv`) | The same verdict, 22 of 22 |
| The first trial's 406 US companies | 223 pass, 165 fail, 18 have fewer than seven years |
| A year whose revenue is zero or below, among the seven read, on the 406 | Five years at three companies: AST SpaceMobile, Revolution Medicines and Rivian. Every one is a year of an operating loss, and each of the three fails on another year too. No verdict turns on decision 2 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The margin of a fiscal year is its operating profit divided by its revenue**, each as the trial reads it (ADR 0145, ADR 0153). **The gate passes where the lowest margin of the seven newest fiscal years is at least 5%** | Claude, from `docs/qarp-screen.md` and the legacy screen's `opm_7y_min` |
| 2 | **A year whose revenue is zero or below has no margin, and counts as below the limit**: the gate fails | Claude. The legacy screen leaves such a year out, which breaks its seven years and leaves the company without the metric |
| 3 | **A company with fewer than seven fiscal years has no verdict**: `not_worked_out`, with the reason `young`. The years are those that follow one another, counted back from the newest | As ADR 0150, decision 6 |
| 4 | **Where a figure of a year has no amount, the gate says only what is certain**: it fails on one year that is below 5% or has no revenue; otherwise it is `not_worked_out`, and names what has no amount | As ADR 0150, decision 7 |
| 5 | **The arithmetic is exact**: fractions of whole amounts, held against the limit as fractions, written as percentages with two decimals | As ADR 0150, decision 8 |
| 6 | **The years are those of operating profit**, joined to revenue by company and fiscal year. A revenue that does not cover the same days as the profit is not the year's: the year's revenue is missing | Claude |
| 7 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

### Decisions 1 and 2 on a small example

| Year | Operating profit | Revenue | Margin | At least 5% |
|---|---|---|---|---|
| 1 | 10 | 100 | 10% | yes |
| 2 | 5 | 100 | 5% | yes |
| 3 | 4 | 100 | 4% | no |
| 4 | -20 | 0 | none: `no_revenue` | no |

A company whose seven years are all like years 1 and 2 passes. One year like 3 or 4 among the seven fails it.

### The verdicts and what a file says

The verdicts are those of ADR 0150: `passes`, `fails`, `not_worked_out`. The gate's value is the lowest margin of the years that have one, and its reason names that year, the years without revenue and what is missing.

A year has a margin, or one reason it has none: `missing`, where a figure has no amount, and then the file names each; or `no_revenue`, where the revenue is zero or below.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | `pyvalue.poc2.margins`: the margin of a fiscal year or the reason it has none, the two figures of two runs joined by company and fiscal year, and the file | Done on 2026-12-31 |
| 3 | `pyvalue.poc2.gates`: gate 5, a verdict, a value and a reason, beside gates 1, 2 and 13 | Done on 2026-12-31 |
| 4 | The command `pyvalue poc2 gates` takes the run revenue is taken from, and writes `margins.csv` | Done on 2026-12-31: `data/poc2/worked/<name>/margins.csv` beside `returns.csv` and `gates.csv`, the same bytes when run twice |
| 5 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2026-12-31: the verdicts, values and lowest years of the 22 are those counted by hand, 13 pass and 9 fail. The rows of gates 1, 2 and 13 and the file of the returns are the same bytes as before. With the 46 blind readings in place of the run's amounts no verdict and no value changes. Six companies pass gates 1, 2, 5 and 13; Amazon passes the other three and fails gate 5 |

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| `company_gates` of `pyvalue.poc2.gates` is now `return_gates`, and `gates_of` takes the years of the margins beside those of the returns. A company's gates are written in the screen's order: 1, 2, 5, 13 | The returns and the margins are two files of years, and one file holds every gate of a company |
| The gates' helpers for a company's years (which follow one another, too few, whose result) take any year that has a company and two days | A year of margins is read by the same rules as a year of returns, with no second copy |
| A note that names one year and counts the others says "1 more year", not "1 more years" | No saved file holds the old wording for one year, so the earlier files are the same bytes |
| A company that is in the returns or in the margins alone gets the gates that can be worked out of it | Both are made from the years of operating profit, so the command never meets it; a caller that does is not refused |

## How it is measured

No request is made, so the ledger stays at USD 41.17 of 55. The sample is the 22 companies that have both figures. The six that have revenue and no operating profit (Altria, Berkshire Hathaway, Blackstone, Kimberly-Clark, Revolution Medicines, Yum! Brands) are not in the files: the years are those of operating profit.

| Measure | Against |
|---|---|
| The verdicts and the lowest years of the 22 | The count made by hand before the code. Pass: Deere 14.43%, PayPal 13.94%, ADP 21.97%, McDonald's 38.13%, Monster Beverage 25.11%, HP 5.13%, PulteGroup 13.12%, Intuit 20.20%, Caterpillar 10.91%, Sempra 10.48%, PACCAR 9.71%, S&P Global 32.17%, HCA Healthcare 13.61%. Fail: Ford -4.90%, Amazon 2.38%, Airbnb -106.27%, CoStar Group -2.22%, Kroger 1.28%, Coeur Mining -46.87%, Insulet 2.88%, Coherent -1.33%, Chevron -7.13% |
| The rows of gates 1, 2 and 13, and the file of the returns | Those of `data/poc2/worked/gates-22-list/`, made from the same six runs: the same bytes |
| The verdicts that rest on a value within 5% of its limit | Named: HP's 5.13% in the year to 2026-10-31, whose two figures were both read blind and agree |
| The command run twice | The same bytes |

## Alternatives considered

| Alternative | Why not |
|---|---|
| A year without revenue clears the limit where its operating profit is above zero, as a profitable year on no capital clears gates 1 and 2 (ADR 0150, decision 2) | A profit on no capital is what those gates look for. A profit on no revenue is no margin of a business that sells: among the first trial's 406 companies no such year exists |
| A year without revenue is left out, and the gate reads the others | The year the gate is for is then not read: a company that sold nothing in a year did not stay profitable in it |
| A year without revenue leaves the gate `not_worked_out` | Nothing is missing: both figures are read, and they say the year was not profitable |
| A command of its own for gate 5 | One file holds every gate of a company, and the gates read the same run of operating profit |

## Not decided here

- Operating profit for the six companies that have revenue alone.
- Gates 3 and 4, and what a margin of the trailing twelve months means on a revenue of zero or below.
- A company left out by its kind (ADR 0139, decision 3): where the kinds are joined to the gates is still open, as in ADR 0150.
- A company that sells at a thin margin by its trade fails the gate as it stands: Kroger's lowest year is 1.28%, and Amazon's 2022 is 2.38%, which takes it off the list of those that pass gates 1, 2 and 13.
