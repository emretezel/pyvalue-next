# ADR 0155: The second trial reads net income, the group's, as printed

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: The author, on 2026-12-31: decisions 1 to 3, each asked on a small example; and earlier, decisions 6 and 11. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0153](0153-the-second-trial-reads-revenue-the-total-the-costs-are-taken-off.md), whose exchange is used; [ADR 0148](0148-the-second-trial-reads-income-tax-the-line-taken-off-pretax-income.md), whose reading of a report's own sums is the model for this one; [ADR 0147](0147-a-quarter-worked-out-of-two-reports-is-on-one-basis.md).
- Answers a choice `docs/qarp-screen.md` left open for the metrics: whether net income is the group's or the parent shareholders' part.

## Context

The second trial reads eight figures and works out gates 1, 2, 5 and 13. Of the ten gates left, gate 10 (`no_loss_year`) needs one figure more and nothing else: net income, in ten fiscal years. Gates 6 and 7 divide operating cash flow by it (`docs/qarp-screen.md`).

`docs/metric-inputs.md` keeps two net incomes (choice 4): the group's, and the part of it that belongs to the parent company's shareholders. It expected a loss year to be told by the shareholders' part and cash conversion by the group's, and left that to the metrics. `Figure.NET_INCOME` is the group's, so no schema changes.

Measured that day on the saved reports and on the first trial's output, with no request:

| What | Found |
|---|---|
| Gate 10 by the group's figure and by the shareholders' part, on the first trial's 406 US companies (`data/poc/all-us-adr-0137/years.csv`) | The same verdict at 404. Omnicom and Williams pass by the group's and fail by the shareholders' part |
| Fiscal years where one of the two is a loss and the other is not | 13 of 5,359 |
| Fiscal years where the two are more than 5% apart | 677, at 134 companies |
| The 1,200 tagged reports of revenue's 28 companies | 564 print one net income. 576 print the group's line. 410 have a sum that takes the outside owners' part off and adds up |
| The shapes among the 28 | 12 companies print both figures. Ford, Caterpillar and Sempra tag the shareholders' part as income available to common shareholders. Monster Beverage tags its only line so. Coherent and Sempra take preferred dividends off below |
| A conversation on revenue | USD 0.025 to 0.033 |

So the 28 companies of revenue hold every shape, and none is added.

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Net income is the group's**: before the part of the outside owners of subsidiaries is taken off. It is one figure, for gates 10, 6 and 7 | The author, asked between this, the shareholders' part, and both as two figures |
| 2 | **It is as printed, with a business the company sold or closed in it** | The author, asked between this and the profit of the continuing business |
| 3 | **It is tried on 28 companies, those of revenue, in one pass**: the 23 picked, then the 5 drawn with the words frozen. The runs stop at USD 1.50 | The author, asked between this and the three runs of revenue |
| 4 | **Where a statement prints one net income only, that line is the figure** | Claude's proposal: the company has no outside owners, and the one number counts as both (`docs/metric-inputs.md`, choice 4) |
| 5 | **It is before preferred dividends.** Income available to common shareholders is not the figure where a net income stands above it | Claude's proposal |
| 6 | **The latest report wins** where a year was restated, and a quarter worked out of two reports is on one basis (ADR 0147) | The author, earlier |
| 7 | **It can be below zero.** Every income statement prints it, so an answer of 'none' is refused | Claude's proposal |
| 8 | **The exchange is revenue's**: its own conversation, the lines once with their amounts by quarter and fiscal year, every tag below them, at most 12 requests | Claude's proposal |
| 9 | **Code holds the answer against the line the report's own sums end in** (`bottom`, below) | Claude's proposal |
| 10 | **It is read blind before its first run**, in the five periods a company that revenue was read in, 140 readings | Claude's proposal, as before |
| 11 | **Nothing is committed or pushed without the author's word** | The author's standing rule |

### Decisions 1, 2 and 5 on a small example

| Line of a made-up income statement | Amount | Net income |
|---|---|---|
| Income before income taxes | 18 | |
| Income taxes | -4 | |
| Income from continuing operations | 14 | No: the sold business is not in it |
| Loss of a sold business | -20 | |
| Net income (loss) | -6 | **Yes: -6** |
| Part of the outside owners | 1 | Not taken off |
| Part of the company's shareholders | -7 | No |
| Preferred dividends | 2 | Not taken off |
| Available to common shareholders | -9 | No |

### Decision 4 on a small example

| Line | Amount | Net income |
|---|---|---|
| Income before income taxes | 18 | |
| Income taxes | -4 | |
| Net income | 14 | **Yes: 14**, whatever its tag |

### The doubt of net income

Those of any figure of a period hold: `empty`, `stated`, `unknown`, `unused`, `twice`, `quoted`, `adds`, `outside`, `same`, `uneven`. One is its own:

| Key | When | What code does |
|---|---|---|
| `bottom` | A report's own sums end in one line: the line the outside owners' part is taken off, or the last profit where none is taken off, before preferred dividends. The answer reads another amount for the period. The newest report that states the period is asked, and none older than the one the period is read from, as for `top` (ADR 0153). Also: the answer says 'none' for a period (`bottom:none`) | Refuses |

`bottom` sees the shareholders' part named where the two differ, the profit of the continuing business named where a sold business follows, income available to common shareholders, a stale year and a turned sign, on every period a sum covers and not only on those read blind.

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| A report whose sums take an owner's part off names the line by that sum alone. The way up from the sum that takes the tax off is followed only in a report whose sums divide nothing | Kimberly-Clark's quarterly reports of 2020 leave out the sum that adds its share of affiliates' profit. Followed from the tax, the way ended a line too early there, and a right answer would have been refused |
| Where the way from the tax ends, and the statement states a last profit of another amount under one of the three standard tags, code says nothing of the period | ADP's quarterly reports of 2016 leave out the sum that adds its sold business in |
| A sum that takes the tax and an owner's part off at once says nothing | No line of such a statement is the group's profit |
| The sum that takes the tax off is told as the reading of the tax tells it: off a line that is a pretax income by its name. `pyvalue.poc2.tax_sums.taxed_sums` holds that telling for both readings | Altria's operating income takes a cost of an "income tax sharing agreement" off, which the tag alone told as a tax. The plan said `pyvalue.poc2.sums` is not changed, and it is not; the reading of the tax was taken apart in two functions and says what it said (see step 2) |
| The tables show the part of the company's own shareholders and the income available to common shareholders beside the group's line | Each is the one net income of some statements: McDonald's, Monster Beverage. The part of the outside owners is not shown |
| An answer of 'none' is refused by code, and the answer's form still offers it | One form serves every figure, and the model's interface takes one strict form a conversation |
| The made-up company of the tests and the end-to-end test are as they were | The fixture takes any tag, any printed name and any sum |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | The reading of a report's sums for net income: the line they end in, by period. It is built on `pyvalue.poc2.sums`, which is not changed; if it has to be, every saved answer on the other figures of a period is judged again and must be the same | Done on 2026-12-31: `pyvalue.poc2.net_income_sums`. It names a line in 1,146 of the 1,200 tagged reports of the 28 companies, and says nothing of the others. The reading of the tax was taken apart in two functions for it (`tax_sums.taxed_sums`): the 458 saved answers of every run on operating profit, pretax income, income tax and revenue, judged by the code before and by the code after, give the same 24,028 lines of verdicts, refusals, doubts and periods, byte for byte |
| 3 | Net income: its words, names, companies and doubt, tested on made-up reports and a scripted model | Done on 2026-12-31: `pyvalue.poc2.net_income` and `pyvalue.poc2.net_income_doubts`. 2,975 tests |
| 4 | The 28 openings and answers made by code, judged with no request: the right line kept, every wrong line tried refused; the fiscal years held against the first trial's and against pretax income less income tax | Done on 2026-12-31, with no request. An answer made by code, of the line the newest report that states a year ends in, is kept with no doubt at all 28. Of the 275 fiscal years both trials have, 274 agree within 0.5%; Yum! Brands' 2016 is 0.9% apart, restated later. The same lines with the sign turned are refused at 28, and so is 'none'. The 17 other lines the tables show, each tried alone, are all refused: the shareholders' part at the twelve companies that print both, and the income available to common shareholders. Of 237 fiscal years, 201 are the pretax income less the income tax of the saved runs; 35 of the other 36 differ by a line the statement prints, a share of affiliates' profit or a sold business, and one is a year no sum tells. The tables are in `docs/poc2.md`, "The ninth figure: net income" |
| 5 | The blind readings, before any run | Done on 2026-12-31: 140 readings, `docs/readings/poc2-net-income-140.csv`, by five blind readers. All are amounts, 19 below zero; 15 are fourth quarters worked out of two reports. Code found every number on the line its reader named. One has a second reading: Yum! Brands' 2016, whose one printed net income is after the outside owners' part of the business it spun off |
| 6 | The runs: the 23 picked to tune the words, then the 5 drawn with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-31: the run of the 23 kept every answer and differed from no reading, so no word was changed. The run of the 5 drawn kept every answer too. Together they agree with 135 of 140 readings; the other five are quarters inside a year a later report restated without its quarters. 274 of 275 fiscal years agree with the first trial within 0.5%; Yum! Brands' 2016 is 0.6% apart. In no conversation did `bottom` have to refuse a line. USD 0.44 for the two runs |

## How it is measured

| Measure | Against |
|---|---|
| Net income in 140 periods, within 5%, in the five periods a company that revenue was read in; the five drawn companies counted apart | The blind readings |
| Fiscal years | The first trial's group net income, in `data/poc/all-us-adr-0137/years.csv` |
| Every period a sum covers | The report's own sums: the line they end in |
| Fiscal years | Pretax income less income tax of the saved runs: a difference has to be a line the statement prints |

Two runs are not held against each other: the author chose one pass. The ledger stood at USD 41.17 of 55 before the runs, which stop at USD 1.50. It stands at USD 41.60 after them.

## Consequences

- **Gate 10 counts a loss of the group.** A year in which the group earned a profit and the shareholders' part was a loss is no loss year: Omnicom and Williams pass by it, of the first trial's 406.
- **A loss on a business sold or closed makes a loss year.** The gate asks whether the company avoids losses, and the statement's last line is what it lost.
- **Gates 6 and 7 divide like by like.** The cash-flow statement covers the whole group and opens with the group's net income.
- **The shareholders' part is not read.** A metric by share would need it as a figure of its own.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The shareholders' part | The author's choice went the other way. Gates 6 and 7 would divide the whole group's cash flow by a part of its profit, too small where the outside owners are large (HCA Healthcare, Blackstone) |
| Both, as two figures | The author's choice went the other way: twice the conversations and the readings, for two verdicts of 406 on gate 10 |
| The profit of the continuing business | The author's choice went the other way. Many statements print no such line, so the figure would be a mix |
| Pretax income less income tax, by code, with no conversation | It leaves out a business sold or closed and equity earnings a statement adds after the tax |
| The runs of revenue: the picked, then all twice | The author's choice went the other way, for the money left. For income tax and revenue the second run found nothing the first had not |

## Not decided here

- Gate 10, and what it says of a company with fewer than ten fiscal years.
- Gates 6 and 7, and operating cash flow.
