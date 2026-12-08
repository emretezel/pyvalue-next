# ADR 0059: A report's reversed sign is told by its own arithmetic

- Status: Accepted. Built on 2026-12-08, in the commit that adds this record.
- Date: 2026-12-08
- Adds to ADR 0053: a rule of the load that turns a sign, and the finding `sign_differs`.
- Widens ADR 0052 in one word: `found_as = 'sign_corrected'` is also what this rule's figures are marked.
- Goes with: ADR 0050, ADR 0055, ADR 0058.

## Context

The sample of the sum check (ADR 0058) found stored figures with a wrong sign, and the author asked for them to be corrected. A correction by hand in the database is lost at the next run, so the cause was looked for.

A report sometimes types a line with the reverse sign, and then usually in every column. The newer report wins (ADR 0050), so its column for the year before overwrites the older report's right figure. Where no later report states that period again, the wrong sign stays:

| Report | Income tax for 2018 |
|---|---|
| The 2018 report | +50 |
| The 2019 report, in its column for the year before | −50 |

The 2019 report is newer, so 2018 is stored as −50.

Measured on the first full run (2026-12-08): 211 periods of 59 companies are stated by two reports of one company with the same amount and opposite signs, under a tag the mapping places. One of the two is a typing error each time. 77 of the 10,939 `restated` findings are such reversals. For a figure that can never be negative the load already leaves the negative one out (ADR 0053). For a figure that can rightly be either sign, such as income tax, it could not tell which report is right, and took the newer.

### What tells which report is right

Three kinds of evidence were measured.

| Evidence | What the data says |
|---|---|
| The sign most of the company's reports use | Wrong for TFI International: four reports in a row type its net finance cost one way, the two newest the other, and the two are right |
| The report's own sums | Not enough alone. Hilton's reports of 2019 type income tax with the reverse sign and define their sum to match, so the sum holds. And a sum that fails says only that one of its lines is wrong (ADR 0058) |
| The profit sum: pretax income − income tax = net income | It holds in 51,000 columns of the reports, and tells the reversed sign apart cleanly once a second piece of evidence is asked for. This is the rule below |

A column *speaks for a turned sign* when the profit sum holds only with the sign of one of its three figures turned: not as typed, and not with another one turned. One such column can be a coincidence. Another line between pretax income and net income, such as equity earnings or a discontinued business, happens to be twice the tax. The reports have dozens of such columns in more than 20 companies: Sempra in five reports, Johnson Controls in four. So one column is not enough.

## Decision

Decided by the author on 2026-12-08, on the examples and the trial below.

**The load turns a sign that a report's own arithmetic shows to be reversed, where a second piece of evidence agrees.** The figures are pretax income, income tax and net income. Net income is the group's, or the parent's share where a report states only that. The sum holds when it is true within the rounding of its three amounts.

| Second evidence | What is turned |
|---|---|
| (a) A second column of the same report speaks for the same sign, and no column of the report holds as typed | Every amount of that figure in the report: the report types the line reversed |
| (b) Another report of the company states that column's period with the same amount and the opposite sign, and its own column does not speak for a turned sign | Every amount of that figure in the report if none of its columns holds as typed; otherwise that one amount |

On made-up numbers, a whole report (a). The 2019 report, as tagged:

| | 2019 | 2018 |
|---|---|---|
| Pretax income | 100 | 90 |
| Income tax | −30 | −25 |
| Net income | 70 | 65 |

100 − (−30) is 130, not 70. With the tax sign turned, 100 − 30 = 70. Both columns say so and none holds as typed. The load reads +30 and +25.

One amount (b):

| Report | Income tax for 2016 | Does the profit sum hold? |
|---|---|---|
| The 2017 report | +49 | Yes |
| The 2019 report | −49 | Only with the sign turned |

The 2019 report's other columns hold as typed, so only this amount is turned, to +49.

What follows:

1. A turned amount is marked `sign_corrected`, as an amount a sign row turns (ADR 0049). The fact stays stored as the report typed it, and the figure is traced to it.
2. The rule runs when a company's reports are put together, before the newer report wins. (a) is applied first, and (b) reads the amounts as (a) left them.
3. A column where the sum holds in two ways is no evidence. A tax line of zero is the common case.
4. A column where the sum holds in no way is no evidence either: something else stands between pretax income and net income.
5. **Two reports that state a period with the same amount and opposite signs, where nothing settles which is right, are reported as `sign_differs`**, not as `restated`. One of them is a typing error; the newer one is stored, as before.

## The trial

The rule was run in memory, through the load's own code, on 35 companies: every one where it acts, 15 where a column speaks for a turned sign by coincidence, and nine more where two reports disagree on a sign. It turned 26 whole reports and 5 single amounts, and nothing in the 15. Million, in the company's currency:

| Company | Stored before | With the rule |
|---|---|---|
| Hilton, income tax | 2016: −557; 2017: +336; 2018: −309; 2019 and 2020 one row each | 557; −336; 309; 2019 and 2020 have their quarters |
| Cardinal Health, income tax, quarters of fiscal 2020 | 423, −59, −127, −316 | −423, 59, 127, 158; the year, −79, was right |
| Dover, income tax, quarters of 2018 | −24.8, −45.0, −35.7, 239.8 | 24.8, 45.0, 35.7, 28.7 |
| Chipotle, income tax | 2018: −92; 2018 to 2020 one row each | 92; the quarters of the three years |
| Grab, pretax income; `ebit` follows | 2020: +2,743; 2021: +3,552 | −2,743; −3,552 |
| Packaging Corporation of America, income tax 2023 | first quarter −63.2, second 191.5 | 63.2, 65.1 |
| Carnival, income tax 2016 | −49, one row | 49, four quarters |
| Rocket Lab, income tax 2022 | first quarter 0.2, second +2.1 | 4.4, −2.1 |
| Goldman Sachs, net income 2020 | nine months: −4,953 | quarters 1,213, 373, 3,367, 4,506 |
| AST SpaceMobile, income tax 2022 | four quarters under 2 million each, wrong sign | right sign |

The reports the rule turns: twelve of Hilton, from its third quarter of 2018 to its second of 2021 (`0001585689-18-000143` to `0001585689-21-000100`); Dover's four of April 2019 to April 2020; AST SpaceMobile's three; Cardinal Health's two of 2021 (`0000721371-21-000011`, `0000721371-21-000041`); Grab's yearly reports for 2022 and 2023 (`0000950170-23-014551`, `0000950170-24-037611`); Chipotle's yearly report for 2020 (`0001058090-21-000010`); Packaging Corporation's second quarter of 2024 (`0000950170-24-093466`); Apollo's first quarter of 2018 (`0001411494-18-000022`), which changes no stored row. Single amounts: Carnival's 2016 in its report for 2018, Rocket Lab's second quarter of 2022 in its report a year later, and three of Goldman Sachs in its reports of August and November 2021.

The fourth quarters, which the load works out by subtraction, show the effect: Dover's 239.8 becomes 28.7, beside 24.8, 45.0 and 35.7.

## What else was considered

| Option | Why not |
|---|---|
| Correct the rows by hand | Lost at the next run, and the same pattern returns with every new report |
| A row per report in a decisions file: this report types this tag reversed | Hilton alone needs twelve, and a person has to find each. The reports say it themselves |
| Turn a sign on one column's evidence | Dozens of coincidences would be turned |
| Take the sign most of the company's reports use | Wrong where a company typed a line reversed for years (TFI International) |
| Take the older report where two disagree | The error is also found in the older report: Packaging Corporation's report for the second quarter of 2024 types that quarter's tax reversed, and the report a year later states it right (ADR 0058) |

## Consequences

- **The full run after the change** (2026-12-08), compared with the run before it, gave what the trial gave. The figures of the ten companies in the table differ, 37 rows gone and 58 new, and one row of Apollo is now marked `sign_corrected` with the amount it had. No figure of any other company differs, and the fiscal years and the share counts are the same. There are 614,299 figures, 21 more: quarters that come back. 51 rows are marked `sign_corrected`, where 29 were.
- **The findings** fall from 21,765 to 21,725. Of the 77 reversals that were reported as `restated`, 37 are settled and 40 are now `sign_differs`: 29 on net interest expense, 4 on interest income, 3 on IonQ's net income, 2 on Corteva's pretax income, one each on Fox's stock-based compensation and Starbucks's operating cash flow. Seven other `restated` findings rested on a wrong sign. Four of them are real restatements and are still reported, now with the right amounts: Dover's income tax for the first quarter of 2018, 24.8 where 29.3 was stated first, and three of Hilton. The other three are gone.
- No table changes. `sign_corrected` now marks a figure turned by a sign row or by this rule; `docs/database/statement_figure.md` says so.
- A new module, `statements/load/signs.py`, holds the rule; the arithmetic is in `statements/checks.py`.
- **Net interest expense is not settled here.** It has no sum of its own in most reports, and the measurement showed a wider problem than two reports that disagree: 1,621 of its 6,290 stored rows are negative, and a company can type the line reversed in every report (36 of Zoetis's 38 rows are negative, beside its debt). Emera's four wrong years (2017, 2019 to 2021) and TFI International's (2019 to 2022) stay wrong until it is decided, as the next finding of the run.
- **What the rule cannot reach.** It needs the three figures in one column. Two wrong figures are known to stay: Corteva's pretax income for the second quarter of 2022, whose net income holds a discontinued business, and IonQ's net income for the first nine months of 2021, in a report without a tax line. Both are listed under `sign_differs`.
- A figure that can never be negative is not touched by this rule: a negative one is left out (ADR 0053), and a sign row turns it.
