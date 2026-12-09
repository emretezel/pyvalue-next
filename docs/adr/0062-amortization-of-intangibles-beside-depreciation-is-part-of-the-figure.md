# ADR 0062: Amortization of intangibles that a report adds beside depreciation is part of the figure

- Status: Accepted. Built on 2026-12-09, in the commit that adds this record.
- Date: 2026-12-09
- Adds to ADR 0049 and ADR 0055: a third kind of row in the mapping file, `beside`, and what the load does with it.
- Goes with: ADR 0048, ADR 0056, ADR 0058.

## Context

The first full run reported 325 negative amounts that the load itself made by subtraction, in figures that cannot be negative (`subtracted_negative`). They have several causes. This record settles one.

Depreciation and amortization is one figure (ADR 0048). The load reads it from the one tag that states it, and from parts only where no such tag is found (ADR 0055, rule 15 and 16). Some reports show two lines:

| Line | Amount |
|---|---|
| Depreciation and amortization | 100 |
| Amortization of purchased intangibles | 200 |

The first line's tag states the figure, so the load stored 100 where the company's depreciation and amortization is 300. CME's 2025 was stored as 108 million where 331 is right. The same company's quarterly reports tag the two lines as two parts, which the load adds, so the nine months came to more than the year and the fourth quarter was negative: seven such rows for CME, eleven for MSCI.

A report says which lines add up to which total. Where one of its sums adds both lines, each is a separate amount: a report does not add a total and one of its own parts into the same sum.

## Decision

Decided by the author on 2026-12-09, on the example and the trial below.

**Where a report's own sum adds the amortization of intangibles beside the line that states depreciation and amortization, the figure is the two together.**

It is a row of the mapping file, of a new kind:

| Kind | What the row says |
|---|---|
| `states` | The tag states the figure |
| `part` | The tag is a part of it, added with the others of its group where no tag states the figure |
| `beside` | The tag is added to the figure a tag states, where one sum of the report adds both lines with the same sign |

One row has the kind: `us-gaap:AmortizationOfIntangibleAssets` for `depreciation_amortization`. The tag stays in the file the author reviews; a second line of the kind is a second row.

What follows:

1. The load reads the figure as before. Then, for each `beside` row of the figure whose tag the report states for the same period, it asks the report's sums. The sum may be on any of the three statements: LPL Financial adds the two lines on its income statement.
2. A line the report's sums put inside the stated line is never added.
3. A line the same sum takes away while it adds the other is not beside it.
4. Without a sum nothing changes. That is every report that keeps the second line in a note.
5. The figure is then marked `sum_of_parts`, and traced to both facts.

## The trial

The rule was run in memory, through the load's own code, on every company.

| | Before | With the rule |
|---|---|---|
| Companies where it acts | | 25 |
| Columns of reports where it acts | | 885 |
| Rows of the figure that change | | 443 |
| Negative rows of the figure in those companies | 23 | 15 |
| `subtracted_negative` findings | 325 | 317: 18 go and 10 come |
| `restated` findings | 10,801 | 10,818: 88 go and 105 come |

No other figure, no fiscal year and no share count changes. The line it is added to is `DepreciationDepletionAndAmortization` in 508 columns, `DepreciationAndAmortization` in 221 and `DepreciationAmortizationAndAccretionNet` in 156. Newest year, million:

| Company | Before | With the rule |
|---|---|---|
| CME Group | 108 | 331 |
| MSCI | 23 | 193 |
| Check Point | 25 | 93 |
| LPL Financial | 393 | 630 |
| General Electric | 863 | 1,220 |
| Home Depot | 3,514 | 4,121 |
| Zscaler | 149 | 192 |

## What the trial showed that the question did not

**It acts in 25 companies, where the question said 14.** The 14 were counted in yearly reports and in sums of the cash-flow statement only. The rule reads every report and the sums of all three statements.

**In about half of the 25, not every report shows the two lines side by side.** The rule acts only where a sum is the evidence. Where a company's yearly report keeps the second line in a note, or under a tag of its own, the year stays too low while the quarters become right. On made-up numbers:

| | Before | With the rule |
|---|---|---|
| Three quarterly reports, two lines side by side: 20 + 70 each | 20, 20, 20 | 90, 90, 90 |
| The yearly report, second line in a note: 80 | Year 80, fourth quarter 20 | Year 80, fourth quarter −190 |

Broadridge is the real case: eight new negative fourth quarters. Before, every row of it was too low, 82 million for a year where about 370 is right, and nothing reported it. Marsh McLennan and Marvell get one new negative row each. Verisk, Hilton, Jacobs and PSEG get new `restated` findings, 17, 9, 5 and 5, for the same reason. Eleven of the 25 get no new finding, CME, Check Point, LPL, Zscaler, IDEX and Humana among them, and MSCI's eleven negative rows become two.

The author approved the plan with both in view: the rule makes right what the reports prove, and the new findings point at the companies whose yearly reports need a row of their own.

## What else was considered

| Option | Why not |
|---|---|
| Rows per company, which make the stating tag a part (ADR 0057) | Tried in memory for the 14: right for CME, MSCI, Check Point and General Electric, wrong for Home Depot, PSEG, Verisk, Zscaler and Nova. A company's row applies to all its reports, also the years where the second line does not exist or the first is in a note |
| Count two lines of one cash-flow statement as evidence, also without a sum | Nine more columns, and the same result |
| Add the second line from a note | 5,765 reports have it only in a note, and nothing in such a report says whether it is inside the first line or beside it. It would be counted twice wherever it is inside |
| The same for every part of every figure | Not looked at. "Other depreciation and amortization" stands beside the stating line in eight more companies, and a few rows of debt would change. Each is a row of the kind once it is looked at |
| Leave it | 25 companies keep a figure that is too low, which EBITDA would inherit |

## Consequences

- **The full run after the change** (2026-12-09), compared with the run before it, gave what the trial gave. Only rows of depreciation and amortization differ, in the 25 companies: 270 change their amount, 106 go and 67 come, so there are 613,054 figures where 613,093 were. The fiscal years and the share counts are the same.
- **The findings** rise from 21,627 to 21,636. `subtracted_negative` falls from 325 to 317, and `restated` rises from 10,801 to 10,818. No other kind of finding changes.
- **What stays open.** The companies whose yearly report keeps the second line elsewhere, Broadridge, Verisk, Hilton, Jacobs and others: each needs a look, and often a row for the company's own tag. The other causes of the negative subtracted rows are not touched: amounts subtracted from each other that rest on different tags (92 of the 325), net lines such as shares issued net of the tax withheld, and tiny differences between two reports.
- No table changes: `sum_of_parts` already marks a figure added up from several facts.
- **The code.** The kind is read by `statements/decisions/mapping.py`; `statements/load/report_view.py` says whether a sum adds two lines side by side; `statements/load/tags.py` adds the line. No module is added.
