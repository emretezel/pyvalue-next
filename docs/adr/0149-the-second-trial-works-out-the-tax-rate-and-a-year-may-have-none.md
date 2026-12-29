# ADR 0149: The second trial works out the tax rate, and a year may have none

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-29
- **Decided by**: The author, on 2026-12-29: decisions 1 and 2, each asked between several ways, and decision 8. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0146](0146-the-second-trial-reads-pretax-income-the-line-the-tax-is-taken-from.md) and [ADR 0148](0148-the-second-trial-reads-income-tax-the-line-taken-off-pretax-income.md), whose two figures it divides.

## Context

The first gate divides after-tax operating profit by invested capital. After-tax operating profit is operating profit times (1 less income tax divided by pretax income) (`docs/qarp-screen.md`). The second trial reads all six figures of the gate. ADR 0148 left the rate itself open.

Measured that day on the saved runs, with no request:

| What | Found |
|---|---|
| The 237 fiscal years of the 24 companies both figures were run on (`pt-3`, `tax-2`) | 21 have a loss before tax, 13 a profit and a tax below zero, 13 a rate above 50%. So 47, one in five, have no rate a gate can take as it is |
| The extremes | A benefit of 90% of the profit at Berkshire Hathaway in 2017; a tax of 138% at Caterpillar in 2016 and of 961% at Coeur Mining in 2021 |
| The first trial's 406 US companies, their ten newest fiscal years (`data/poc/all-us-adr-0137/years.csv`) | 3,920 fiscal years: 476 losses, 246 benefits on a profit, 140 rates above 50%. 18 companies have no year with a usable rate |
| Four rules for such a year, tried on the 16 companies that have all six figures | No rule changes a verdict of gate 1. Gate 2 (the worst year at least 7%) turns on the rule at PulteGroup, whose 2017 has a rate of 52%, and at Amazon, whose 2022 is a loss before tax on an operating profit |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **A fiscal year whose own rate cannot be used has no rate.** Nothing stands in for it. What a gate does with such a year is decided with gate 1 | The author, asked between the company's median rate, the nearest usable year, the newest usable year or else 21%, and no rate |
| 2 | **A rate above 50% cannot be used** | The author, asked between 50%, 100% and no limit |
| 3 | **So the tax rate of a fiscal year is its income tax divided by its pretax income, where the pretax income is above zero and the tax is from zero to half of it.** Any other year has no rate, and one reason, looked for in this order: `missing`, `loss`, `benefit`, `above` | Claude's reading of 1 and 2 together: a year above 50% gets no rate either |
| 4 | **Code works it out, and no conversation is held.** It is a ratio of two figures whose lines the agent has named already, and code works out what follows from those (ADR 0138) | Claude's proposal |
| 5 | **By fiscal year only.** Every gate that reads the rate reads fiscal years: 1, 2, 13, 14, and the owner earnings of 12 | Claude's proposal |
| 6 | **The arithmetic is exact**: a fraction of two whole amounts, held against the limit as a fraction, and written as a percentage with two decimals | Claude's proposal |
| 7 | **It is tried on the 24 companies both figures were run on**, 237 fiscal years, from the saved runs `pt-3` and `tax-2`. No run is made and nothing is read blind again: both figures were read blind on the same periods | Claude's proposal |
| 8 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author, as for ADR 0148 |

### Decision 3 on a small example

| Year | Pretax income | Income tax | Tax rate |
|---|---|---|---|
| 1 | 100 | 25 | 25% |
| 2 | -100 | 10 | none: `loss` |
| 3 | 100 | -10 | none: `benefit` |
| 4 | 100 | 60 | none: `above` |
| 5 | 100 | 50 | 50% |
| 6 | 100 | 0 | 0% |

### The reasons a year has no rate

| Reason | When |
|---|---|
| `missing` | The pretax income or the income tax of the year has no amount: no run read it, or the answer leaves the year without one |
| `loss` | The pretax income is zero or below |
| `benefit` | The pretax income is above zero and the income tax is below zero |
| `above` | The income tax is more than half the pretax income |

A period whose income statement prints no tax line has a tax of zero (ADR 0148, decision 2). With a profit before tax its rate is 0%.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-29 |
| 2 | The rule, `pyvalue.poc2.tax_rate`: from two amounts to a rate or a reason, and the fiscal years of two figures paired by company and last day; tested on made-up amounts and by properties | Done on 2026-12-29 |
| 3 | The command `pyvalue poc2 rate`, which reads the two figures from two saved runs and writes `tax_rate.csv` | Done on 2026-12-29: `data/poc2/worked/<name>/tax_rate.csv`, the same bytes when run twice |
| 4 | The measures below, with no request; recorded in `docs/poc2.md` | Done on 2026-12-29: of the 237 fiscal years with both figures 190 have a rate, 21 are `loss`, 13 `benefit` and 13 `above`, as counted. The rule on the blind readings gives the same verdict in 47 of 48 fiscal years; the other is Coeur Mining's 2016, restated later, without a rate either way. On the first trial's 3,920 fiscal years 3,058 have a rate, and 18 of its 406 companies have no year with one. In all 14 years whose two amounts name two reports, the two are the pair one yearly report states, so no check was added |

### What changed while it was built

Added on 2026-12-29 by Claude, not looked at by the author:

| What | Why |
|---|---|
| The file has 255 rows, not 237: the 18 fiscal years of Yum! Brands and Revolution Medicines are in it as `missing` | Income tax was run on 26 companies and pretax income on 24. A year one figure has and the other lacks is said, not dropped |
| A fiscal year that a figure's file holds twice for one company is refused | Which of two amounts is the year's cannot be told |
| The reader of a run's figure file moved from `pyvalue.poc2.score` to `pyvalue.poc2.output` (`read_figure`), and reads a day as a day: a cell that is no day is refused | The score and the tax rate read the same files. Every saved run is read as before |

## How it is measured

| Measure | Against |
|---|---|
| The fiscal years of `pt-3` and `tax-2` | The count made before the decision: 190 with a rate, 21 `loss`, 13 `benefit`, 13 `above` |
| The rule on the blind readings of the two figures, for every fiscal year read for both | The rule on the run, year by year: the same verdict, and a rate within one point |
| The rule on the first trial's fiscal years | The count above |
| The fiscal years whose two amounts are read from two different reports | The rate both amounts of one report give |
| Counted, not decided | At the companies with all six figures: the years without a rate, and how gate 1 and gate 2 stand with those years left out and with them counted as failed. It is what the decision on gate 1 will start from |

No request is made, so the ledger stays at USD 28.73 of 55.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The company's median rate stands in for a year without one | The author's choice went the other way: such a year has no rate |
| The nearest usable year's rate, or the newest one and 21% where there is none (the legacy screen) | The same. The 21% is the rate of one country |
| A limit of 100%, as the legacy screen has, or none | The author chose 50%. With 100%, PulteGroup's 52% of 2017 and Caterpillar's 82% are used as they are |
| The agent reads each year's usual rate from the note that reconciles the tax to the statutory rate | A conversation for every company, and a judgement of what is a one-off, for a figure code divides from two that are read |
| One rate a company for all its years | The definition is a year's own rate, and a change of tax law is real: the two years before 2018 would be taxed at the later rate |

## Not decided here

- What gates 1, 2, 13 and 14 do with a year that has no rate.
- The first gate itself, and where the six figures of several runs come together.
- A one-off under the limit, such as Deere's 42% in 2018.
