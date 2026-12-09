# ADR 0061: A net-interest line typed with the reverse sign is told by the report's own sum

- Status: Accepted. Built on 2026-12-09, in the commit that adds this record.
- Date: 2026-12-09
- Adds to ADR 0059: a second test of a sign, for net interest expense only. The rule of ADR 0059 itself is not changed.
- Goes with: ADR 0050, ADR 0053, ADR 0058, ADR 0060.

## Context

Since ADR 0060 net interest expense is read only from a line of the income statement. Ten yearly figures in four companies were still stored with the wrong sign, as if the company earned interest. Million, in the company's currency:

| Company | Stored | Right |
|---|---|---|
| Emera, 2017 and 2019 to 2021 | −698, −738, −679, −611 | 698, 738, 679, 611 |
| TFI International, 2019 to 2022 | −62.1, −53.9, −73.0, −80.4 | 62.1, 53.9, 73.0, 80.4 |
| Barrick, 2023 | −170 | 170 |
| Burlington, fiscal 2013 | −127.7 | 127.7 |

Each time a report types the line reversed, and the newer report wins with it (ADR 0050). The profit sum of ADR 0059 does not name the line, so that rule cannot tell. Eleven of the 22 `sign_differs` findings were on this figure.

### The report's own sum

A report says which lines add up to which total. Net interest is a part of pretax income in most reports, and in some the total of interest income less interest expense. Emera's report of March 2021 (`0001193125-21-102229`), for 2019:

| Line | As typed |
|---|---|
| Operating income | 1,343 |
| Equity earnings | 154 |
| Other income | 12 |
| Net interest, a tag that means income less expense | +738 |
| Pretax income | 771 |

The four lines add up to 2,247, not 771. With the net-interest line turned they give 771. The column for 2020 says the same.

ADR 0059 found a report's own sums not enough alone for income tax: Hilton types the tax reversed and defines its sum to match, so the sum holds. For net interest it was measured again, on the 14,254 columns the reports state of the figure:

| What the sums that name the line say | Columns |
|---|---|
| The sum holds as typed | 12,944 |
| It holds only with this one line turned | 13 |
| It holds both ways, because the line is as small as the rounding | 34 |
| It holds as typed, beside an interest expense typed negative | 4 |
| It holds in no way, or with another line turned | 26 |
| No sum that can be judged names the line (ADR 0058) | 1,233 |

The 13 are all in the four companies. No report defines its sum to match a reversed net-interest line but TFI's of 2023 and 2024. Those type finance costs, finance income and the net line all reversed, so the sum holds: they are the 4 columns of the fourth row, and a negative interest expense, which cannot be, tells them.

### Only for net interest

The same test was run on every line of every report. Of 26 cases on a mapped figure where a sum holds only with one line turned, 7 would be turned wrongly: operating cash flow of Dow, Emerson (twice), Philips and Tyson (twice), and TFI's net income. Those reports define the sum with a wrong weight; the amount is right. For net interest the weights do not vary.

## Decision

Decided by the author on 2026-12-09, on the example and the trial below. The three guards came from a review of the design after the question; the author approved the plan with them in view.

**The load turns a net-interest line that the report's own sum shows to be reversed, where a second piece of evidence agrees.** On made-up numbers, a tag that means interest income less interest expense:

| | 2021 | 2020 |
|---|---|---|
| Operating income | 500 | 450 |
| Net interest, as typed | +100 | +90 |
| Pretax income | 400 | 360 |

500 + 100 is not 400, and 500 − 100 is. Both columns speak for a turned line.

**What one column says.** The load looks at every sum of the report that names the tag which gave the figure, as a part or as the total. A sum is judged only where the report gives every part an amount (ADR 0058), and holds when it is true within the rounding of its amounts.

| The sum | The column says |
|---|---|
| Holds as typed | As typed |
| Holds only with this one line turned | Turned |
| Holds both ways | Nothing |
| Holds as typed, beside a line of interest expense typed negative | Nothing |
| Anything else | Nothing |

Where two sums name the line and one says "as typed" and another "turned", the column says nothing.

**When the load turns.**

| Step | Evidence | What is turned |
|---|---|---|
| 1 | Two columns of one report say "turned", and none says "as typed" | Every amount of net interest in the report. Its columns that said "turned" then count as proven |
| 2 | Two reports state a period with the same amount and opposite signs, and only one of the two columns is proven: it says "as typed", or step 1 turned it | The other report's amount. Every amount of net interest in that report where nothing speaks for it; that one amount otherwise |

Something speaks for a report when one of its columns is proven, or when a proven column of another report states one of its amounts with the same sign.

Three guards:

1. **An amount a proven report states with the same sign is never turned.** A made-up report with no sum types −100 for 2021 and +90 for 2020; a proven report states +100 and +90. Only the −100 is turned: the report typed one amount wrong, not the line throughout.
2. **A report step 1 turned is not turned again by step 2.** Where one of its amounts then disagrees with a proven report, the two are reported as `sign_differs`.
3. **A sum that holds both ways says nothing**, as in ADR 0059: a line of zero, or as small as the rounding of the sum.

What follows:

1. A turned amount is marked `sign_corrected`. Its fact stays stored as the report typed it, and the figure is traced to it.
2. The rule runs when a company's reports are put together, after the rule of ADR 0059 and before the newer report wins. Step 2 reads the amounts as step 1 left them, and each step is applied once: a turn of step 2 is never the evidence for another.
3. A column is judged only where one tag states the figure. A figure added up from parts, or left out by the checks, says nothing; a turn of a whole report turns it like the others.
4. Two reports that still state a period with opposite signs are reported as `sign_differs`, as before.

## The trial

The rule was run in memory, through the load's own code, on the 576 companies with saved reports, with the guards and without them. Both gave the same.

| | Before | With the rule |
|---|---|---|
| Of the ten figures, stored with the wrong sign | 10 | 0 |
| Reports turned | | 11 |
| `sign_differs` findings | 22 | 12 |
| Rows of net interest expense | 5,069 | 5,075 |

Six reports are turned by step 1 and five by step 2:

| Company | Step 1 | Step 2 |
|---|---|---|
| Emera | Its yearly reports for 2020 to 2022 (`0001193125-21-102229`, `0001193125-22-042278`, `0001193125-23-048555`) | The report for 2018 (`0001193125-19-092628`): the reports before and after it are proven and state 2017 and 2018 with the opposite sign |
| TFI International | The reports for 2020 and 2021 (`0001564590-21-006695`, `0001193125-22-074819`): the net line is typed +73.0 where finance income of 5.1 less finance costs of 78.1 is −73.0 | The reports for 2022 and 2023 (`0001193125-23-046368`, `0000950170-24-016307`), each as a whole |
| Barrick | The report for 2024 (`0001193125-25-054500`) | |
| Burlington | | The report for fiscal 2015 (`0001564590-16-014854`) as a whole, and one amount, fiscal 2021, of the report of March 2022 (`0000950170-22-003963`) |

Only the four companies change. No other figure, no fiscal year, no share count and no fact differs.

## What the trial showed that the question did not

**Burlington gets its quarters back for two years.** Fiscal 2015 and fiscal 2021 were stored as one yearly row each, 59.0 and 67.5 million, with the right sign. An older report stated each with the reverse sign, so the load saw a year stated again with another amount and kept one row for the stretch (ADR 0050). With that report turned nothing was stated again, and the four quarters stay: 14.8, 14.6, 14.8 and 14.8 million for fiscal 2015. The year's total is the same. Two rows go and eight come.

**Step 2 has to turn a whole report.** With the one amount only, eight of the ten figures are corrected. Burlington's fiscal 2013 and TFI's 2022 stay wrong: no other report proves them, and each stands in a report whose other column is proven reversed. Three amounts are turned this way without a proof of their own, and each has a tell. Burlington's own sum says "turned" in that one column, and TFI's two stand beside a negative interest expense.

## What else was considered

| Option | Why not |
|---|---|
| Leave them as `sign_differs` findings for a person or an agent | Ten wrong figures stay until then, and the reports say it themselves |
| The same test on every line | 7 wrong turns in 26, where a report defines a sum with a wrong weight |
| Step 2 turns the one amount only | Two of the ten figures stay wrong |
| Step 2 without the guards | The same result today. A report with no sum and one amount typed wrong would lose its right amounts too |
| Read a sum beside a negative interest expense as "turned" | It would settle TFI's reports of 2023 and 2024 by step 1. Step 2 settles them already, and the smaller claim is that such a sum proves nothing |
| The guards for the rule of ADR 0059 as well | Its second evidence asks more before it turns a whole report: the column itself must speak for a turned sign. The full run found no wrong turn. Left as it is |

## Consequences

- **The full run after the change** (2026-12-09), compared with the run before it, gave what the trial gave. There are 613,084 figures where 613,078 were, and 5,075 rows of net interest expense, 1,028 of them negative where 1,038 were. Only rows of net interest expense of the four companies differ: ten change their sign and are marked `sign_corrected`, and Burlington's two yearly rows give way to eight quarterly ones. 61 rows are marked `sign_corrected`, where 51 were. The fiscal years and the share counts are the same.
- **The findings** fall from 21,648 to 21,638: ten `sign_differs` on the figure are gone, and none is new. Every other finding is the same, the 1,308 `filing_sum_differs` among them: the sum check reads the same sums as before. 12 `sign_differs` stay: one on net interest expense (Burlington), four on interest income (two of TFI International, one each of Fresenius Medical Care and Trane), three on IonQ's net income, two on Corteva's pretax income, one each on Fox's stock-based compensation and Starbucks's operating cash flow.
- **The run's time** is the same: 364 seconds, where the run before took 359.
- **What the rule cannot reach.** One figure of the kind is known to stay wrong: Burlington's fiscal 2019, −50.8 million. Three reports state it, two with +50.8 and the newest with −50.8, and a part of the sum has no amount in any of them, so no column is proven. It stays a `sign_differs` finding.
- **Interest income is not touched.** TFI's for 2021 and 2022 and Fresenius Medical Care's for 2018 are stored negative, and are among the `sign_differs` that stay.
- **The 1,233 columns no sum judges stay as typed.**
- **ADR 0060 said that TFI's line is in no sum in its reports of 2021 to 2024.** It is the total of a sum of its own in each: finance income less finance costs.
- No table changes. `sign_corrected` now also marks a net-interest amount this rule turned.
- **The code.** A report's own sums are judged in one place, `statements/load/report_view.py`, which the sum check of ADR 0058 (`lines.py`) now reads too. A new module of a report's first pass, `statements/load/net_interest.py`, says what the sums say of the net-interest line; `statements/load/signs.py` holds the two steps.
