# ADR 0060: Net interest expense is read only from the income statement's own line

- Status: Accepted. Built on 2026-12-09, in the commit that adds this record.
- Date: 2026-12-09
- Changes five rows of the mapping file of ADR 0056: they get the mark `on_statement`, which that record introduced.
- Goes with: ADR 0048, ADR 0050, ADR 0059.

## Context

ADR 0059 left net interest expense open: 1,621 of its 6,290 stored rows were negative, as if those companies earned more interest than they paid, and a company can have the figure wrong in every report. It was measured as the next finding of the first full run (2026-12-08).

The figure is stored for 250 companies. Where its amount comes from:

| Where the report has the line | Rows | Negative | What the data says |
|---|---|---|---|
| On the income statement | 5,004 | 1,033 | Reliable. Where the report's own sum names the line, the sum holds with the line as typed in 12,799 of 12,869 columns |
| In a note only | 1,237 | 582 | Often not the company's net interest: see below |
| Both, in different reports | 49 | | |

A note row was compared with the interest expense and the interest income stored for the same period:

| What the note's line is | Rows |
|---|---|
| The figure: interest expense less interest income | 482 |
| Most likely the company's interest income, typed under a net-interest tag | 294 |
| The right amount with the reverse sign | 17 |
| Cannot be judged, because the gross figures are not both stored | about 440 |

A real case of the second kind is PPL's first quarter of 2023. Its income statement shows interest expense of 164 million. A note has 9 million under `InterestIncomeExpenseNet`. The mapping reads that tag as income less expense, so the load stored net interest expense of −9 million. NiSource, RPM, Zoetis, Aptiv and Medtronic are stored the same way; it explains Zoetis's 36 negative rows of 38.

The tags say "net interest", and a note uses them for whatever interest line it has: the income from a deposit, the interest of one segment, a line of a table of other income. On the income statement the line stands between the profit lines, and the report's sums hold it in place.

## Decision

Decided by the author on 2026-12-09, on the example and the trial below.

**Net interest expense is read only where the income statement shows the line.** The five rows of the mapping file that state the figure get the mark `on_statement` (ADR 0056):

| Tag | Read as |
|---|---|
| `us-gaap:InterestIncomeExpenseNet` | The opposite sign |
| `us-gaap:InterestIncomeExpenseNonoperatingNet` | The opposite sign |
| `us-gaap:InterestRevenueExpenseNet` | The opposite sign |
| `us-gaap:InterestExpenseNet` | As typed |
| `ifrs-full:FinanceIncomeCost` | The opposite sign |

No code changes: a marked row counts only for a line its figure's own statement shows, as for cash with restricted cash and for long-term debt.

On made-up numbers, two companies:

| | Income statement | A note, under a net-interest tag | Stored before | Stored now |
|---|---|---|---|---|
| Company 1 | Interest expense 100 | 5, its interest income | −5, wrong | Nothing |
| Company 2 | Interest expense 100, interest income 20 | 80 | 80, right | Nothing; 100 − 20 still gives 80 |

The wrong figure of company 1 goes. So does the right figure of company 2, and that is the cost: the load cannot tell the two notes apart, and a metric can work the figure out where the two gross figures are stored.

## The trial

The five marks were tried in memory, through the load's own code, on the 250 companies that have the figure.

| | Before | With the marks |
|---|---|---|
| Rows of net interest expense | 6,290 | 5,069 |
| Companies with the figure | 250 | 188 |
| Negative rows | 1,621 | 1,038 |
| `restated` findings on the figure | | 59 fewer |
| `sign_differs` findings on the figure | 29 | 11 |

1,257 rows go, 36 come and 8 change. 62 companies lose the figure, and 28 more lose some of its rows. No other figure, no fiscal year and no share count differs. Million, in the company's currency:

| Company | Before | With the marks |
|---|---|---|
| Medtronic, quarters of fiscal 2024 | −111, −148, −170: its interest income | Nothing |
| Atmos Energy, fourth quarter of fiscal 2020 | −71.9 | Nothing |
| CVS Health, first three quarters of 2018 | −42, −202, 1,645 | 473, 475, 453 |
| Dover, 2014 | −127 | 127 |
| CSX, 2017 | One row | Its four quarters |

Rows come where a note had stood in the way: a newer report's note stated a year the older reports give by quarter, or stated it with another amount.

## What the trial showed that the question did not

**Right rows go where a company moves the line between its statement and a note.** On made-up numbers:

| Report | Where the line is | Before | With the marks |
|---|---|---|---|
| The quarterly reports | On the income statement: 30, 30, 30 | 30, 30, 30 | 30, 30, 30 |
| The yearly report | In a note: 125 | The year is 125, so the fourth quarter is 35 | No year, no fourth quarter |

FedEx is the real case: nine of its fourth quarters go, and the first three quarters of those years stay. Cboe, Motorola Solutions, Keurig Dr Pepper, Copart and Nokia lose right rows the same way. It is 234 rows in 28 companies. Of the ten that were looked at, seven lose right rows and three wrong ones: Medtronic, Atmos Energy and Howmet.

**TechnipFMC's quarters of 2020 fall back to older amounts.** Its reports of 2021 state 2020 again without the business it spun off, 23.0, 26.6 and 23.1 million, in a note. The load no longer reads the note, so the line of the 2020 reports' income statements stays: 72.3, 74.4 and 91.8 million. Three rows; the trial found no other company where an older amount takes a newer one's place for the worse.

The author approved the change with both in view.

## What else was considered

| Option | Why not |
|---|---|
| Keep the notes | About 310 rows known to be wrong stay, among 440 nobody can judge |
| Tell what a note's line is from the gross figures: a note amount equal to the interest income is not net interest | A new rule, and it judges only where both gross figures are stored: about 440 rows stay unjudged |
| A row per company in the mapping file for each wrong note | More than 60 companies, each found by hand, and the next report can use the tag differently |
| A note counts where another report of the same company shows the same tag on its income statement | It would keep about 150 of the right rows, FedEx's among them. It needs new code: a report would have to know the company's other reports before its figures are read. Left until a metric misses these rows |

## Consequences

- **The mapping file** has the mark on ten rows where it had it on five: cash with restricted cash, long-term debt, the three debt totals, and now the five rows of net interest expense.
- **The full run after the change** (2026-12-09), compared with the run before it, gave what the trial gave. There are 613,078 figures where 614,299 were, and 5,069 rows of net interest expense in 188 companies. Only rows of net interest expense differ: 1,257 gone, 36 new, 8 changed, 7 of them in their amount. The fiscal years and the share counts are the same.
- **The findings** fall from 21,725 to 21,648: 59 `restated` and 18 `sign_differs` on the figure are gone, and none is new. 22 `sign_differs` stay, 11 of them on net interest expense: four each of Emera and Burlington, two of Barrick, one of TFI International.
- **62 companies have no net interest expense any more**, which is 1,023 of the rows that went. Among them are those whose note held another line (PPL, NiSource, RPM, Zoetis, Aptiv, Ciena, Xcel Energy) and those whose note was right (Pfizer, PPG, IDEXX, Marriott, Raymond James). 26 more companies have the figure for fewer periods; CSX and Dover lose rows and get more back.
- **What a metric still has there.** Interest expense is stored for the same period for 1,028 of the 1,257 rows that went, and interest income as well for 468. `docs/metric-design-notes.md` says what a metric has to deal with.
- **Net interest expense is now a line of the income statement wherever it is stored.** Where a sum of the report names the line, the sum can judge its sign; the next question of this finding rests on that.
- No table changes, no code changes, and no module is added, moved or removed.
- **What stays open, as the next question of the same finding:** the lines on the income statement that are typed with the reverse sign. Emera's and Barrick's reports hold their own sums only with the line turned. TFI International's line is in no sum in its reports of 2021 to 2024. Burlington has four periods that two of its reports state with opposite signs. Rows from a line of the income statement that no sum names stay as they are.
