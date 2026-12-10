# ADR 0065: The second pass works a figure out over a longer period

- Status: Accepted. Built on 2026-12-10, in the commit that adds this record.
- Date: 2026-12-10
- Adds to ADR 0049: how the second pass reads a figure for a period. No rule and no rule's formula changes.
- Answers the question ADR 0064 left open.
- Goes with: ADR 0050, ADR 0055, ADR 0056.

## Context

The second pass works out what no tag states, from the normalised figures of the same period (ADR 0049). EBIT is pretax income plus interest expense less interest income, where all three are there; gross profit is revenue less cost of revenue. "The same period" meant a row for exactly that period.

The rows of a company's figures do not always have the same lengths. Many companies state interest income only in the yearly report, so it is one row for the year beside four quarters of pretax income. A quarterly report may leave a line out, a restated stretch may be one longer row (ADR 0050), and since ADR 0064 a period that would be negative is part of a longer row. In each case no period has every input, and the figure is absent although every input is there.

Measured after ADR 0064, on the 6,749 closed fiscal years of the companies loaded:

| | Years |
|---|---|
| EBIT can be formed for the year | 2,222 |
| EBIT is absent, and every input has an amount for the year | 732 |
| Gross profit is absent, and both inputs have an amount for the year | 265 |

## Decision

Decided by the author on 2026-12-10, on the example and the trial below.

**For a period, a figure's amount is its row for that period, or the sum of its rows that make the period up. The second pass works a figure out for the shortest period that every input's rows add up to.** A made-up year:

| | Q1 | Q2 | Q3 | Q4 | Year |
|---|---|---|---|---|---|
| Pretax income | 100 | 110 | 120 | 130 | |
| Interest expense | 10 | 10 | 10 | 10 | |
| Interest income | | | | | 8, one row |
| EBIT before | none | none | none | none | none |
| EBIT with the rule | | | | | 492, one row |

What follows:

1. **A sum counts only where the rows fit exactly.** They start on the period's first day, follow each other without a gap, end on its last day, and are in one currency.
2. **Shortest first.** The periods are taken from the shortest to the longest. Where the first quarter has every input and the rest of the year does not, EBIT is one row for the first quarter and one for the other nine months.
3. **Never on top of a row.** A period that a row of the figure covers in part gets nothing, as before. That now counts the rows worked out so far, so a company with every input by quarter keeps its four quarters and gets no year on top.
4. **The periods tried are those of the company's own rows**, of any figure. No period is invented.
5. The row is marked `worked_out`, and rests on the facts of every row it read.
6. The rules of the balance sheet are not touched: a balance is a day, not a period.

## The trial

The rule was run in memory, through the load's own code, on every company.

| | Before | With the rule |
|---|---|---|
| Years with a yearly EBIT | 2,222 | 2,951: 183 companies gain |
| Years with a yearly gross profit | 5,034 | 5,297: 124 companies gain |
| Rows that come | | 1,006: EBIT 740, gross profit 266 |
| All figures | 612,720 | 613,726 |
| Existing rows that change or go | | none |
| Findings that change | | none |

- Of the 1,006 rows, 919 are a whole year, 75 a half-year and 12 nine months.
- No two rows of a figure overlap.
- The three yearly amounts ADR 0064 lost come back: CF Industries' EBIT of 2022 is 5,374 million again.
- Adobe's EBIT of 2023 comes out at 6,643 million, beside its operating income of 6,650 million.
- A new row inherits its inputs. AT&T's gross profit of 2023 comes out at 99,292 million, because its cost-of-revenue line is the cost of equipment only. AT&T's quarters carried that before; it is a matter for the mapping file.

## What else was considered

| Option | Why not |
|---|---|
| Leave it | 992 yearly amounts stay absent although every input is stored |
| Try every fiscal year as a period, also where no row of the company has it | Almost every company has a figure with one row for the year. The rule would need the fiscal years, which the second pass does not know, for the few that have none |
| Work out the year and keep it beside the quarters | Rows of a figure never overlap (ADR 0050); the view that adds a year's rows would count the year twice |

## Consequences

- **The full run after the change** (2026-12-10), compared with the run before it, gave what the trial gave. 1,006 rows come, 740 of EBIT and 266 of gross profit, all marked `worked_out`, in 251 companies: 613,726 figures. No row goes and none changes. 729 years gain a yearly EBIT and 263 a yearly gross profit, and no yearly amount is lost or changed. No two rows of a figure overlap. The fiscal years and the share counts are the same, and the findings file is the same byte for byte.
- **Five years have every input for the year and still no figure**, each by a rule above. Two have their inputs in two currencies: argenx in 2019 and Nebius in 2022 state interest expense in another currency than pretax income. Two have a stated quarter of gross profit inside the year, which nothing is worked out over: Netflix in 2017 and Waters in 2016. One has no row for the period that would fit: Waters' quarters of 2025 are cut a few days apart from figure to figure, so its first half has every input, but no figure has a row for that half.
- **What a worked-out row means.** Its period can be longer than a quarter where one input has only a longer row. Trailing twelve months falls back to the fiscal year there, as for any row that does not land on 12 months.
- **What stays open.** EBIT is still absent in most years because an input is absent, most often interest income: 2,605 of the 6,749 years. That is a question of its own. So is AT&T's cost-of-revenue line.
- No table changes.
- **The code.** `statements/rules.py`: `work_out` takes the periods shortest first, reads a figure for a period as its row or the sum of its rows, and counts the rows it has worked out among those that cover a period.
