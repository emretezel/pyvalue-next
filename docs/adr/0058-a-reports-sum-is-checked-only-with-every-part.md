# ADR 0058: A report's sum is checked only where the report states every part

- Status: Accepted. Built on 2026-12-08, in the commit that adds this record.
- Date: 2026-12-08
- Narrows ADR 0053: the finding `filing_sum_differs` is written only for a sum whose every part has an amount.
- Goes with: ADR 0055, ADR 0057.

## Context

A report says which of its lines add up to which total, and the load checks each such sum of the three main statements where the total or a part is a line the mapping places (ADR 0053). A sum that does not hold is written to the findings file as `filing_sum_differs`. It changes no figure: what is stored is the amount the report states.

The first full run, on 2026-12-08, wrote 10,769 of these findings, in 5,278 reports. They were measured, each with the parts its report gives no amount for:

| Why the sum does not hold | Findings |
|---|---|
| Every part has an amount, and they do not add up | 1,308 |
| The report gives no single amount for a part, for that period | 9,461 |

The check counted a part without an amount as nothing. Most often the part is a line the report shows only split up: cost of sales by product and service (2,211 sums), common stock by class of share (1,050), revenue by product and service (686). Thermo Fisher's report for 2025 states total costs of 36,810 million; its sum has four parts, cost of sales is shown only split, and the other three add to 10,491. Nothing is wrong with that report.

On a small example, a report whose sum says that total costs are cost of sales, selling costs and research:

| Case | Cost of sales | Selling costs | Research | Total, as stated | Before | Now |
|---|---|---|---|---|---|---|
| 1 | 80 | 15 | 5 | 100 | Nothing reported | The same |
| 2 | 80 | 15 | 5 | 110 | Reported: the parts add to 100 | The same |
| 3 | No single amount: products 60, services 20 | 15 | 5 | 100 | Reported: the parts add to 20 | Not checked |

## Decision

**A sum is checked only where the report states an amount, for the company as a whole and for the same period, for every part the sum names.** A part without one is not read as zero, and the sum is not judged. Decided by the author on 2026-12-08, on the example above.

The author also asked what the check is for, when a stated total is stored as it is. It is for one thing: a typing error in a report, such as a wrong sign on a line, which only the report's own arithmetic shows. Packaging Corporation of America's report for the second quarter of 2024 tags its income tax as −68 million; net income is 199 and the parts add to 334. How often the check finds an error that reaches a stored figure is not known. 69 sums hold once the sign of a line the load keeps is turned, and 16 of them were looked at. In 14 the report defines its own sum with the wrong sign for the line, and the figure is right (Tyson, Emerson, Halliburton, Dow, Church & Dwight). The other two are Packaging Corporation's error, in the quarter and in the half-year; a later report states the quarter again with the right sign, so the stored figure is right too. So the 1,308 findings that stay were sampled before the check itself was kept or dropped.

### The check stays

**Decided by the author on 2026-12-08, on the sample.** One pattern was tested on all 1,308: does the sum hold once the sign of one line the load keeps is turned? It does for 73 sums:

| What the 73 are | Sums |
|---|---|
| A typing error in the report, and the stored figure is right: in 26 a later report states the period again with the right sign, and two are Trane's half-year and nine months of 2019, whose year is stored right | 28 |
| A typing error, and the stored figure is wrong | 5 |
| The line has the sign it has in the company's other periods, and the report defines its own sum wrongly | 40 |

The five lead to eight wrong rows, because the same error sits in neighbouring years the check did not flag: Grab's pretax income of 2021 (+3,552 where −3,552 is right; its net income is −3,555), Emera's net interest expense of 2019 to 2021 (−738, −679, −611, where 2018 and 2022 are 713 and 709), and TFI International's of 2019 to 2022 (−62, −54, −73, −80, where 2023 is 81). All three figures can rightly be negative, so no other check of ADR 0053 sees them. The other 1,235 sums were tested for this one pattern only.

## What else was considered

| Option | Why not |
|---|---|
| Add a part shown only split up, as the load adds it for a figure (ADR 0055, rule 17) | It settles 3,090 of the 9,461 sums: 2,947 then hold and 143 do not. In the companies looked at among the 143 (Caterpillar, Hilton, Tesla) the split line belongs to two subtotals, so the difference is no error. The other 6,371 are split along another breakdown, or not stated at all, and still could not be judged. More code for 143 findings that mostly mislead |
| Leave the check as it was | 88% of its findings are false alarms that look like the others |
| Drop the check | The sample found wrong stored figures that nothing else finds |

## Consequences

- The findings of this kind fall from 10,769 to 1,308, and the findings of every kind from 31,226 to 21,765. The full run after the change, compared with the run before it, wrote the same figures, fiscal years and share counts, and no finding that was not there before.
- A sum with a part left out and a total that is really wrong is no longer reported. Before, it was reported among 9,461 false alarms it could not be told from.
- How the wrong signs the sample found are corrected is decided apart, with its own record.
- The check of a line shown only split up against its total is given up. The measurement holds the 143 cases, should a figure made from a split ever be doubted.
