# ADR 0148: The second trial reads income tax, the line taken off pretax income

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-29
- **Decided by**: The author, on 2026-12-29: decisions 1 to 3, each asked between two ways; and earlier, decision 6. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0146](0146-the-second-trial-reads-pretax-income-the-line-the-tax-is-taken-from.md), whose exchange and whose reading of a report's own sums are used, and [ADR 0147](0147-a-quarter-worked-out-of-two-reports-is-on-one-basis.md).

## Context

The first gate divides operating profit after tax by debt plus equity less cash. The tax on it is worked out with a rate: income tax divided by pretax income. The second trial reads operating profit, pretax income and the three balances. Income tax is the last of the six figures the gate reads. Gates 12, 13 and 14 read it too (`docs/qarp-screen.md`).

Measured that day on the saved reports, with no request:

| What | Found |
|---|---|
| The tax line in the income statement's own sum, at the 24 companies of pretax income | One tag, `us-gaap:IncomeTaxExpenseBenefit`, in every yearly report |
| The first trial's 406 US companies (`data/poc/all-us-adr-0137/years.csv`) | 5,393 of 5,395 amounts read from that tag, none raised |
| The two that are not | Yum! Brands 2016: stated only for continuing operations, by a part. Revolution Medicines 2018: no tagged amount, a page quoted |
| Fiscal years with a tax below zero, a benefit | 525, at 222 of the 406 companies |
| Printed names that turn the sign | HP "(Provision for) benefit from taxes", Coeur Mining "Income and mining tax (expense) benefit", Insulet, Sempra |
| Other tax lines a wrong answer could name | Deferred and current tax in notes and on the cash-flow statement, the tax of discontinued operations (Kroger, Kimberly-Clark), taxes other than on income (Chevron, Sempra) |

So it is the plainest figure so far. What is left is the few cases the one tag does not reach, and a check that holds for every period.

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **It is tried on 26 companies**: the 24 of pretax income, with Yum! Brands and Revolution Medicines, the two of 406 the plain tag does not reach | The author, asked between the 26 and the 24 |
| 2 | **A period whose income statement prints no income tax line has a tax of zero.** The agent answers 'none' for it, and code checks it (`zero`, below) | The author, asked on the example below between zero and no amount |
| 3 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author |
| 4 | **Income tax is the line the income statement takes off its pretax income**, as printed: current and deferred together, one-off tax charges included, for continuing operations. Not the tax of discontinued operations, not taxes other than on income, not the tax paid in cash | Claude's proposal, the mirror of decision 2 of ADR 0146 |
| 5 | **An expense is above zero and a benefit below**, whatever sign the page prints (`docs/metric-inputs.md`) | As already recorded |
| 6 | **The latest report wins** where a year was restated, and a quarter worked out of two reports is on one basis (ADR 0147) | The author, earlier |
| 7 | **The exchange is pretax income's**: its own conversation, the lines once with their amounts, quarters and fiscal years, at most 12 requests | Claude's proposal |
| 8 | **Where a report states the line only for a part of the company** (Yum! Brands 2016, continuing operations), that part is named | Claude's proposal |
| 9 | **It is read blind before its first run**, five periods a company, 130 readings | Claude's proposal, as before |

### Decision 2 on a small example

| Line of a made-up income statement | Amount | Income tax |
|---|---|---|
| Loss before income tax | -100 | |
| (no income tax line) | | **0**, answered 'none' |
| Net loss | -100 | The report's own sum: -100 less 0 |

### Decision 4 on a small example

| Line | Amount | Income tax |
|---|---|---|
| Income before income taxes | 100 | |
| Provision for income taxes | 20 | **Yes: 20** |
| Income from continuing operations | 80 | The report's own sum: 100 less 20 |
| Discontinued operations, net of tax of 3 | 6 | No |
| Deferred income taxes, on the cash-flow statement | 5 | No: a part of the 20 |

### The doubts of income tax

Those of any figure of a period hold: `empty`, `stated`, `unknown`, `unused`, `twice`, `quoted`, `adds`, `outside`, `same`, `uneven`. Two are its own:

| Key | When | What code does |
|---|---|---|
| `tax` | A report's own sum takes one line off its pretax income, and the answer reads another amount for the period from another line. The newest report that states the period is asked, and none older than the one the period is read from, as for `taxed` (ADR 0146). Also: the answer says 'none' for a period a report states an income tax for, be it zero (`tax:none`) | Refuses |
| `zero` | The answer says 'none' for a period, and no sum of a report shows that its profit after tax is its pretax income | Asks |

`tax` sees a wrong line, a wrong sign and a stale year at once, and on every period a sum covers, not only on those read blind. Both read the sum that `taxed` reads (`pyvalue.poc2.tax_sums`), so the two figures the tax rate is made of are held to one line of one report each.

### What changed while it was built

Added on 2026-12-29 by Claude, not looked at by the author:

| What | Why |
|---|---|
| `zero` asks and does not refuse, and a 'none' for a period a report states a tax for is refused under `tax` | The approved plan had `zero` refuse both. Where no sum of a report covers the period, code cannot tell whether a tax is charged, so the agent says where the statement shows it. Where a report states a tax, the fault is a wrong line |
| Of the lines no income statement shows, only those whose tag is the whole tax are listed | A note states dozens of lines that speak of income tax. Without them an opening is about 4,500 characters |
| `tax` says nothing where a report states the tax only by a part of the company | Its sum does not add up without an amount for the whole company: Yum! Brands' 2016. That year is among the blind readings |
| A part is named only for the fiscal years no report states the whole for | Yum! Brands' report for 2018 states both, and an answer that names both for every year reads 594 million for 297. `tax` refuses it |
| A mend outside the figure, in `pyvalue.poc2.bases` (ADR 0147): a stretch may read one tag for the whole company and for a part | The answer above stopped that code with an error before any doubt was raised. A regression test holds it |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-29 |
| 2 | One reading of a report's sums gives both lines: the pretax income and the tax taken off it. Every saved answer on operating profit and pretax income judged again must be the same | Done on 2026-12-29: the 234 saved answers of all runs on the two figures, judged before and after, give the same 12,506 lines of verdicts, refusals, doubts and periods |
| 3 | Income tax: its words, names, companies and doubts, tested on made-up reports and a scripted model | Done on 2026-12-29 |
| 4 | The 26 openings and naive answers judged by code, with no request | Done on 2026-12-29: the one standard tag alone is kept at 24 companies, and the two added keep the answers their reports call for (Yum! Brands the part until 2016, Revolution Medicines 'none' for 2018). The sums tell the tax line for every wanted fiscal year but Yum! Brands' 2016. The 110 wrong lines tried at the 26 are all refused by `tax` (deferred and current tax, the tax paid, the tax of discontinued operations, taxes other than on income, the tax on other comprehensive income), and so are a turned sign and 'none' for every period, at each company |
| 5 | The blind readings, before any run | Done on 2026-12-29: 130 readings, `docs/readings/poc2-income-tax-130.csv`: 127 amounts, 13 of them below zero, and three periods without a tax. At the 24 companies of pretax income each agrees with the tax the blind reader of pretax income had noted |
| 6 | The runs: the 21 picked to tune the words, then the 26 twice with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-29: the first run kept all 21 answers and differed from no reading, so no word was changed. Both runs of the 26 keep every answer, agree with 122 of 130 readings and give the same in all 1,363 periods. Seven quarters have no amount of their own, and one year was restated later. USD 0.19 for the three runs |

## How it is measured

| Measure | Against |
|---|---|
| Income tax in 130 periods, within 5%: at the 24, the five periods pretax income was read in; at the two added, the newest quarter, the newest and the oldest fiscal year, and two quarters drawn at random | The blind readings; the five drawn companies counted apart |
| Two runs of the 26 | Each other, period by period |
| Fiscal years | The first trial's, in `data/poc/all-us-adr-0137/years.csv` |
| Every period a sum covers | The report's own sum: its pretax income less the tax is the profit after tax it prints |
| Counted, not decided | Income tax divided by pretax income by fiscal year: years of a loss, rates below zero or above 50%. It is what the decision on the tax rate will start from |

The ledger stood at USD 28.54 of 55 before the runs, which stop at USD 1.50. It stands at USD 28.73 after them.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Read the one tag by code, and ask no agent | Every figure is the agent's (ADR 0138), and other vocabularies may state no such tag. As a check, the report's own sum is worth the same |
| Ask pretax income and income tax in one conversation | One figure a conversation is the author's choice (ADR 0138) |
| No amount where a statement prints no tax line | The author's choice went the other way: such a period has a tax, and it is zero |
| Read other periods than pretax income's blind | Both sides of the tax rate are then read on the same periods |

## Not decided here

- The tax rate: income tax divided by pretax income, and what it is in a year of a loss or of a one-off tax charge.
- The first gate itself, and gate 13, which reads the same six figures.
- The load drops a year's restated quarters once the yearly report restates the year (left open by ADR 0147).
