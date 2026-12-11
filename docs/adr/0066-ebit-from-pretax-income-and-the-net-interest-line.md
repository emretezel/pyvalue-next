# ADR 0066: EBIT from pretax income and the net interest line

- Status: Accepted. Built on 2026-12-11, in the commit that adds this record.
- Date: 2026-12-11
- Adds to ADR 0049: a second way to EBIT. The first way and every other rule stay as they are.
- Answers what ADR 0049 left open: "EBIT where a company prints only net interest".
- Goes with: ADR 0048, ADR 0056, ADR 0060, ADR 0061, ADR 0065.

## Context

EBIT is worked out in the second pass as pretax income plus interest expense less interest income, where all three are there (ADR 0049). Many companies print interest as one net line on the income statement, and no interest income beside it. They get no EBIT. ADR 0049 left that open, and ADR 0048 named a report that states no interest income as one of EBIT's two weak spots.

Measured after ADR 0065, on the 6,749 closed fiscal years of the companies loaded:

| | Years |
|---|---|
| EBIT can be formed for the year | 2,951, in 325 companies |
| No EBIT, but operating income has the year | 3,188 |
| Neither | 610, in 75 companies |

Net interest expense is a figure of its own (ADR 0048). It is read only where the income statement shows the line (ADR 0060), and a report that types it with the reverse sign is put right from the report's own sums (ADR 0061).

## Decision

Decided by the author on 2026-12-11, on the example and the measurement below, among three options: this one, this one with an unprinted interest income counted as none, and leaving EBIT as it was.

**Where pretax income plus interest expense less interest income gives no EBIT, EBIT is pretax income plus net interest expense.** It is the same figure: net interest expense is interest expense less interest income. Three made-up companies:

| | Company 1 | Company 2 | Company 3 |
|---|---|---|---|
| Pretax income | 100 | 100 | 100 |
| Interest expense | not printed | 10 | 10 |
| Interest income | not printed | not printed | 4 |
| Interest expense, net | 6 | not printed | 7 |
| EBIT before | none | none | 106 |
| EBIT with the rule | 106 | none | 106, as before |

What follows:

1. **A net line that is income is a negative expense.** Pretax income of 100 and net interest income of 6 give 94.
2. **The first way keeps its place.** It runs over every period of the company first. The second way then fills only periods that no row of EBIT covers. Company 3 keeps 106, although its net line would give 107.
3. **A period is read as ADR 0065 says**: a figure's row for it, or the sum of its rows that make it up; the shortest period first; never on top of a row.
4. The row is marked `worked_out` and rests on the facts of pretax income and of the net line. The facts tell which way made it.
5. **An unprinted interest income is never counted as none.** Company 2 stays without EBIT. The author chose "strict" for interest income (ADR 0056, answer 2), and one meaning for each figure (ADR 0048).

## The trial

Both orders were run in memory, through the load's own code, on every company.

| | Before | With the rule |
|---|---|---|
| Years with a yearly EBIT | 2,951, in 325 companies | 3,885, in 397 companies |
| Years with neither EBIT nor operating income | 610, in 75 companies | 455, in 58 companies |
| Rows that come | | 3,121, all of EBIT |
| All figures | 613,726 | 616,847 |
| Existing rows that change or go | | none |
| Findings that change | | none |

- Of the 3,121 rows, 2,811 are quarters, 21 half-years, 2 nine months and 287 whole years. A company whose net line is in its quarterly reports gets EBIT by quarter, so also for the trailing twelve months.
- 934 years gain a yearly EBIT, in 114 companies. No two rows of a figure overlap.
- Nike prints no operating income and prints interest only net, so it had neither figure. It gets 13 years: fiscal 2025 is pretax income of 3,885 million less net interest income of 107, so 3,778.
- **Against operating income**, in the 779 gained years that have one: EBIT is within 5% of it in 554 (71%) and within 10% in 617 (79%). The EBIT of the first way is within 5% in 63% and within 10% in 77% of its 2,452 years. TransDigm's fiscal 2025 comes out at 4,201 million beside an operating income of 4,165. Where the two are far apart, the company books large items below its operating line: AbbVie's 2023 is 7,934 beside 12,757.
- **Against the first way**, in the 622 years where both can be formed for the year: within 1% in 437, more than 5% apart in 89, in 22 companies.

| The tag of the net line | Years gained | Both ways can be formed | Within 1% | More than 5% apart |
|---|---|---|---|---|
| `us-gaap:InterestIncomeExpenseNonoperatingNet` | 452 | 151 | 110 | 7 |
| `us-gaap:InterestIncomeExpenseNet` | 373 | 170 | 128 | 25 |
| The two above in one year | 46 | 15 | 11 | 2 |
| `ifrs-full:FinanceIncomeCost` | 42 | 245 | 148 | 55 |
| `us-gaap:InterestRevenueExpenseNet`, alone or with another | 21 | 41 | 40 | 0 |

## What else was considered

| Option | Why not |
|---|---|
| Leave it, and let each metric choose what it reads where EBIT is absent | 610 years have neither EBIT nor operating income; a figure that is the same by definition is better worked out once, in the load |
| Count an unprinted interest income as none | It adds 2,245 more years. EBIT is then too high by the interest income inside another line: where interest income is printed, it is 2% of EBIT in the median year and above 10% in one year in six. It gives EBIT a second meaning (ADR 0048, ADR 0056) |
| Try both ways period by period, the first way before the second | A quarter that has the net line would take the year from the first way, which often has interest income only for the year. Measured: 162 stored rows are replaced, 53 yearly amounts are lost (Colgate-Palmolive 2023 and 2024, eight years of Edwards Lifesciences) and 67 change (Morgan Stanley 2023 from 40,848 to 3,583 million) |
| The second way wherever it can be formed, in place of the first | The first way is the one the author agreed (ADR 0048), and it rests on two lines with one meaning each |

## Consequences

- **The full run after the change** (2026-12-11), compared with the run before it, gave what the trial gave. 3,121 rows come, all of EBIT and all marked `worked_out`, in 131 companies: 616,847 figures, 59,689 of them worked out. No row goes and none changes. 934 years gain a yearly EBIT, in 114 companies, and no yearly amount is lost or changed. No two rows of a figure overlap. The fiscal years and the share counts are the same, and the findings file is the same byte for byte.
- **A new row has the period of its inputs.** Eight of the 3,121 are neither a quarter, a half-year, nine months nor a year, each because the company's own period is: the 16-week quarters of Kroger and Yum! Brands, and the months around a change of fiscal year at FedEx and Ferguson.
- **A new row inherits its inputs.** Three things a metric has to know, recorded in `docs/metric-design-notes.md`:
  - **Where a company's business is earning interest, EBIT is not a measure of its operations.** The net line of a custody bank or a broker is its net interest income, a line of its revenue. Northern Trust gets 13 years, Goldman Sachs 8, Robinhood 3 and Morgan Stanley 1: Northern Trust's 2025 is pretax income of 2,340 million less net interest income of 2,411, so minus 72. The first way has the same weakness where such a company prints both lines. It is the second weak spot of ADR 0048. A rule over figures does not know a company's business; a guard is a matter for the metrics.
  - **42 of the 934 years rest on the net line of international standards**, "net finance costs", in 7 companies (Equinor, Ferrovial, Gildan, Nokia, Suncor, Magnum Ice Cream, argenx). That line can hold currency effects, and it is the least exact of the net lines in the table above. Whether it is read as net interest at all is a question for the mapping file, still to be put to the author.
  - **375 of the 455 years that still have neither figure** have interest expense and no interest income. 65 have no pretax income for the year.
- **What a worked-out row of EBIT rests on** says which way made it: interest expense and interest income, or the net line.
- No table changes.
- **The code.** `statements/rules.py`: a rule `_ebit_from_net_interest`, in a second list, `SECOND_WAYS`, which `work_out` runs over every period after `RULES` has run over every period.
