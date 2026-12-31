# ADR 0153: The second trial reads revenue, the total the costs are taken off

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: The author, on 2026-12-31: decisions 1 to 3, each asked on a small example; and earlier, decision 6. The rest is Claude's proposal, approved with the plan and not looked at one by one.
- Adds a phase to those of [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md).
- Goes with: [ADR 0148](0148-the-second-trial-reads-income-tax-the-line-taken-off-pretax-income.md), whose exchange is used and whose reading of a report's own sums is the model for this one; [ADR 0147](0147-a-quarter-worked-out-of-two-reports-is-on-one-basis.md); [ADR 0152](0152-a-figure-that-cannot-be-below-zero-is-never-kept-below-zero.md), which left the kind of revenue to this record.
- Answers open item 18 of `docs/poc-agent.md`: whether an excise tax is taken off revenue.

## Context

The second trial reads seven figures and works out gates 1, 2 and 13. None of the other eleven gates has its figures yet. Revenue is read by gates 3, 4 and 5 (`docs/qarp-screen.md`). Gate 5 divides operating profit by revenue, and operating profit is read already, so revenue is all that gate still lacks.

`docs/metric-inputs.md` gives revenue one meaning: "Sales to customers, after returns and sales taxes". It does not say what revenue is where a statement adds other income into the total its costs are taken off, nor what a sales tax is where a statement prints an excise tax among its costs.

Measured that day on the saved reports and on the first trial's output, with no request:

| What | Found |
|---|---|
| The first trial's 406 US companies (`data/poc/all-us-adr-0137/years.csv`) | 5,390 fiscal years of revenue, read under 53 sets of tags; 295 companies have more than one set over the years |
| Amounts below zero, of the 17,576 of every period (`figures.csv`) | 7. Five are stated so: Blackstone and Carlyle in the first quarter of 2020, EQT in three quarters. Two are made by subtraction and wrong: C.H. Robinson, Emerson |
| A total that holds more than sales | Chevron prints "Total Revenues and Other Income" of 189,031 million in 2025 for sales of 184,432; Deere, Ford, Caterpillar and PACCAR add their lending arms' income into theirs |
| An excise tax among the costs | Altria: net revenues of 23,279 million with excise taxes of 3,140 below them |
| A statement with no revenue line | Revolution Medicines, in five reports |
| A report's own sum names the line its costs are taken off, at the 28 companies below | In 1,127 of 1,200 yearly and quarterly reports, by a first rough rule |

So for most companies revenue is one line. What is left is which line where a statement prints several, a tag that changed, and a check that holds for every period.

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Revenue is the total the income statement takes its costs off, as printed.** A lending arm's interest, other income and gains that the statement adds into that total are in it | The author, asked between this, sales with the finance income, and sales alone |
| 2 | **An excise tax a statement prints among its costs is not taken off** | The author, asked between this and taking it off |
| 3 | **It is tried on 28 companies**: the 26 of income tax, with Altria (an excise tax below its revenue) and Blackstone (a total below zero in a quarter) | The author, asked between the 28 and the 26 |
| 4 | **Where a statement prints a line after a deduction of its own, that net line is revenue**: net sales after excise taxes, revenues after the provision for doubtful accounts (HCA Healthcare before 2018) | Claude's proposal: it is the line the costs are taken off |
| 5 | **A period whose income statement prints no revenue line has a revenue of zero.** The agent answers 'none' for it | Claude's proposal, the mirror of the author's rule for income tax (ADR 0148) |
| 6 | **The latest report wins** where a year was restated, and a quarter worked out of two reports is on one basis (ADR 0147) | The author, earlier |
| 7 | **Revenue can be below zero.** The list of ADR 0052 is unchanged, so no schema changes | Follows from decision 1: Blackstone's total is 3,076 million below zero in the first quarter of 2020 |
| 8 | **The exchange is income tax's**: its own conversation, the lines once with their amounts by quarter and fiscal year, every tag below them, at most 12 requests | Claude's proposal |
| 9 | **Code holds the answer against the line the report's own sums take the costs off** (`top`, below) | Claude's proposal |
| 10 | **It is read blind before its first run**, five periods a company, 140 readings | Claude's proposal, as before |
| 11 | **Nothing is committed or pushed without the author's word** | The author's standing rule |

### Decisions 1 and 2 on a small example

| Line of a made-up income statement | Amount | Revenue |
|---|---|---|
| Sales | 100 | No: a part of the total |
| Finance and interest income | 10 | No: a part of the total |
| Other income and gains | 5 | No: a part of the total |
| Total revenues and other income | 115 | **Yes: 115** |
| Cost of sales | 60 | |
| Excise taxes | 15 | Not taken off |
| Income before income taxes | 40 | The report's own sum: 115 less 60 less 15 |

### Decision 4 on a small example

| Line | Amount | Revenue |
|---|---|---|
| Sales | 120 | No: before the statement's own deduction |
| Excise taxes | 20 | |
| Net sales | 100 | **Yes: 100** |
| Cost of sales | 60 | The costs are taken off the 100 |

### Decision 5 on a small example

| Line | Amount | Revenue |
|---|---|---|
| (no revenue line) | | **0**, answered 'none' |
| Research and development | 80 | |
| Loss from operations | -80 | |

### The doubts of revenue

Those of any figure of a period hold: `empty`, `stated`, `unknown`, `unused`, `twice`, `quoted`, `adds`, `outside`, `same`, `uneven`. Two are its own:

| Key | When | What code does |
|---|---|---|
| `top` | A report's own sum takes its costs off one line, or off several where it prints no total of them, and the answer reads another amount for the period. The newest report that states the period is asked, and none older than the one the period is read from, as for `taxed` (ADR 0146). Also: the answer says 'none' for a period a report states a revenue for, be it zero (`top:none`) | Refuses |
| `zero` | The answer says 'none' for a period no tagged income statement shows | Asks |

`top` sees a part named for the total, a note's line, a line before a deduction and a stale year at once, and on every period a sum covers, not only on those read blind.

No doubt is built for a period below zero. Step 4 counts the periods code works out below zero that no report states so; a doubt is built only if one is found (the two of the first trial are the kind ADR 0147 mends).

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| For a figure of a period, a total named beside a line that a report's sums add into it is refused only where a period reads both (`twice`). It was refused wherever an answer named both | PulteGroup tags its total of revenues one way in its quarterly reports and another in its yearly ones, and its quarterly reports add the second, stated by business, into the first. The answer has to name both, and no period reads both. It holds for operating profit, pretax income and income tax too; none of their 379 saved answers is judged otherwise |
| A cost the statement takes off as a subtotal that no line states is added up by the report's own sum of it | PACCAR takes "costs and expenses" off its revenues and prints no amount for them: none of its 44 reports told the line, and 8 do now. The reading of the tax does not use this |
| A part of a part is not listed in the opening's tables | Where a statement prints a revenue for a part of the company only, its notes split that part again by segment and by country under the same tag. Chevron's tables held 52 lines in 25,500 characters, and hold 6 in 6,600. Every tag is in the list below the tables all the same (ADR 0151) |
| A refused 'none' names the largest revenue line a report states for the period | The first line found was often a part of the total, and the words told the agent to name it |
| Of the lines no income statement shows, only those whose tag is the whole revenue of a period by its standard name are listed in the tables | A note states hundreds of lines that speak of revenue |
| The test fixture of a made-up company may print no revenue line | For the test of 'none' |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | The reading of a report's sums for revenue: the line or lines its costs are taken off, by period. What it shares with the reading of the tax is one piece of code, and every saved answer on operating profit, pretax income and income tax judged again must be the same | Done on 2026-12-31: `pyvalue.poc2.sums` holds what the two readings share (a report's amounts by period, whether a sum adds up, which report is asked of a period), `pyvalue.poc2.revenue_sums` the line the costs are taken off. The 379 saved answers of every run on the three figures, judged by the code before and by the code after, give the same 19,504 lines of verdicts, refusals, doubts and periods, byte for byte |
| 3 | Revenue: its words, names, companies and doubts, tested on made-up reports and a scripted model | Done on 2026-12-31: `pyvalue.poc2.revenue` and `pyvalue.poc2.revenue_doubts`. 2,901 tests |
| 4 | The 28 openings and naive answers judged by code, with no request: no right line refused, every wrong line tried refused; periods below zero counted | Done on 2026-12-31, with no request. An answer made by code, of the line the newest report that states a year takes its costs off, is kept with no doubt at 27 companies, and one written by hand at PulteGroup. All 275 fiscal years both trials have agree within 0.5%. The sums tell the line in 1,038 of 1,200 reports, and were asked for 856 of the 1,232 periods read, 222 of the 275 fiscal years among them. The 65 other lines the tables show, each tried alone, are all refused, and so are a turned sign and 'none' for every period, at each company. One period is below zero, and it is stated so: Blackstone's first quarter of 2020. None is worked out below zero, so no doubt is built for it. The tables are in `docs/poc2.md`, "The eighth figure: revenue" |
| 5 | The blind readings, before any run | Done on 2026-12-31: 140 readings, `docs/readings/poc2-revenue-140.csv`, by five blind readers. All are amounts: one below zero (Blackstone's first quarter of 2020), two of zero (Revolution Medicines, where the line prints a dash), 15 fourth quarters worked out of two reports, and PACCAR's five of two lines added. Code found every number on the line its reader named. 17 have a second reading that the rules do not call for |
| 6 | The runs: the 23 picked to tune the words, then the 28 twice with the words frozen; recorded in `docs/poc2.md` | Done on 2026-12-31: the first run kept all 23 answers and differed from no reading, so no word was changed. Both runs of the 28 keep every answer and agree with 133 of 140 readings. Six quarters have no amount of their own, and one year was restated later (Coeur Mining's 2016). The two runs give the same in 1,466 of 1,471 periods; the five are Intuit's fiscal 2017, read as restated in one run and as first printed in the other, 0.4% apart. All 275 fiscal years agree with the first trial within 0.5%. USD 2.39 for the three runs |

## How it is measured

| Measure | Against |
|---|---|
| Revenue in 140 periods, within 5%: at the 26, the five periods income tax was read in; at the two added, the newest quarter, the newest and the oldest fiscal year, and two quarters, one of Blackstone's being the first of 2020 | The blind readings; the five drawn companies counted apart |
| Two runs of the 28 | Each other, period by period |
| Fiscal years | The first trial's, in `data/poc/all-us-adr-0137/years.csv` |
| Every period a sum covers | The report's own sum: the line its costs are taken off |

The ledger stood at USD 38.78 of 55 before the runs, which stop at USD 6. It stands at USD 41.17 after them.

## Consequences

- **Revenue holds what the operating profit holds.** A lending arm's income and the other income of a total are in both, so a margin divides like by like.
- **Revenue is not always sales.** Chevron's is 2.5% above its sales in 2025, and 4.8% in 2024. A margin on it is that much lower.
- **A margin of a company that prints an excise tax among its costs is lower than on its net sales.** Altria's gross margin is 62% on its net revenues and 72% after the tax. Both clear the 35% of gate 3.
- **A gate that divides by revenue has to say what it does with a revenue of zero or below.** It is decided with the gate.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Sales with the finance income, without other income and gains | The author's choice went the other way. The agent would judge each line, and code could only ask |
| Sales alone, which is never below zero | A lending arm's income would be in the operating profit and not in the revenue |
| The excise tax taken off | The author's choice went the other way: no rule of judgement, and no sum of a report could check it |
| Read the standard tags by code, and ask no agent | Every figure is the agent's (ADR 0138): 53 sets of tags at 406 companies, and other vocabularies have others |
| A doubt for every period below zero | Seven of 17,576 amounts, five of them right as printed. Counted first |

## Not decided here

- Gate 5, which revenue and operating profit make, and what a margin means on a revenue of zero or below.
- Gross profit and cost of revenue, which gates 3 and 4 still need.
