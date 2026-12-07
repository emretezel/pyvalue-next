# ADR 0050: Figures are stored in-period, made from the year to date, and the newer report always wins

- Status: Accepted. Nothing of it is built yet: the load comes with part 3 of step 5 (ADR 0045). The quarterly reports are downloaded later; until they are, a company's flow figures are one row per fiscal year. ADR 0054 decided on 2026-12-07 that the SEC's quarterly reports of ten years are downloaded before the load is built, which settles this record's first open point for the SEC. ADR 0055 says how the rows are made step by step, and settles two points with the author: a figure stated twice that differs only by rounding is not a restatement, and a line a quarterly report leaves out is never read as zero.
- Date: 2026-12-07
- Supersedes: ADR 0034 as a whole; ADR 0029's rows of 3, 6, 9 or 12 months and its one currency per period; the two points of ADR 0041 on the length of a row and the currency of a period. ADR 0041's open point, whether a figure that a later report states again replaces the first, is settled here.
- Builds on: ADR 0040, whose order stands: yearly statements first, interim periods later, source by source. This record says how interim periods are stored when they are read.
- Goes with: ADR 0052, which gives the tables.

## Decision

On 2026-12-07 the author decided how a figure's periods are stored, after asking for a convention that does not depend on the source:

> "The metrics don't know and care the source of statement data whether it is from SEC or europe of from japan, or from agents, so it needs to know the convention, whether figures are in period values, or ytd values. [...] Ideally we want a convention in our statement tables convinient for all sources"

I recommended storing the year to date, with a view that shows it in-period. The author chose: "I choose in-period rows stored."

| # | Decision |
|---|---|
| 1 | **A flow figure is stored as in-period rows, for every source.** A balance-sheet figure is stored on its date. A source's reader delivers to this convention; a metric sees only the convention |
| 2 | **A figure's rows never overlap, and together they cover the time line.** A fiscal year known only from its yearly report is one row of 12 months. With quarterly reports it is four rows of 3 months, with half-yearly reports two of 6 |
| 3 | **The load makes the rows** from what the reports state: the year to date, and the period itself where a report states it |
| 4 | **The newer report always wins**, for every period it states, however large the difference, whether it states the figure directly or as the difference of two figures it states |
| 5 | **A stretch a newer report restates without splitting it becomes one longer row.** So does a stretch with a missing report |
| 6 | **Every row keeps its first and last day**, as filed. Its length in months is worked out from them |
| 7 | **The fiscal year is read from the dates of the figures.** The cover data is a check, not the source |
| 8 | **Trailing twelve months is the sum of the newest rows whose months make 12.** Where they do not land on 12, it is the last fiscal year, and the result says so |
| 9 | **Every figure carries its currency.** A second currency in one report is not read, and nothing is converted |

### What a report states

| Source | Interim reports | Income statement | Cash-flow statement |
|---|---|---|---|
| The SEC, US companies | Quarterly | Three months, and the year to date | The year to date only |
| The SEC, foreign companies | None in this form | | |
| Japan (EDINET) | Half-yearly since April 2024, quarterly before | The year to date; the quarter alone was optional | The year to date; required only at the half-year |
| Europe (the ESEF store) | Half-year reports, as documents, not tagged | The period, and the year to date | The year to date |
| Korea (DART) | Quarterly | Three months, and the year to date | The year to date |

Only the SEC's row is measured on files; the others come from each market's reporting rules and are checked when that source's interim reports are first read. No source states a last quarter or a second half. The year to date is the one period every source states for every flow figure, which is why the load starts from it.

### How the rows of a year are made

The author's rule: "If the newer report include an earlier report figure no matter how differnet it should be assumed this is a restatement and the newer report should win."

| Step | Rule |
|---|---|
| What counts as a statement of a period | Every period a report states, its comparative periods included: a quarterly report's figures for the same period of the year before are statements of that period, newer than the year's own reports |
| Which statement of a period wins | The newest report's. An amended report counts as a later report. The older statement stays a reported fact (ADR 0041); no row uses it |
| A row | The newest statement of its period, or the newest year to date less the newest year to date before it in the same fiscal year. The first row of a year is the stated figure itself |
| A stretch the newer report restates without splitting it | One longer row. A third-quarter report whose nine months less its three months give a new first half turns the first two quarters into one row of six months |
| A missing report | One longer row: rows of 3, 6 and 3 months where the second quarter's report is absent |
| What always holds | The rows of a fiscal year add up to the newest statement of its year to date |
| How each row was found | `stated` where a report states its period; `subtracted` where it is the difference of two years to date (ADR 0052) |

A small example, with made-up figures. The second-quarter report restates the first quarter:

| Report | States |
|---|---|
| First-quarter report | First quarter 100 |
| Second-quarter report | Second quarter 110, first half 190 |

The rows are 80 (190 less 110, from the newer report) and 110. The 100 stays a fact. Subtracting the old first quarter would have made a second quarter of 90.

The author chose the longer row over keeping the older split ("Option A"), because a row that mixes an old and a new figure can be wrong, and a longer row cannot.

### The fiscal year

- **The fiscal year** is the period the yearly report's income and cash-flow statements cover, read from the dates of the figures. Each row falls inside exactly one fiscal year, through the table of fiscal years (ADR 0052). No fiscal-year number is stored: years are put in order by their last day.
- **The running year**, before its yearly report, is known by its first day, the day after the last fiscal year ended.
- **A year that is not 12 months** needs no special case: a 53-week year and a short year are rows with their own first and last day.

### Trailing twelve months

Taken from the newest rows of a figure, counting back until their months make 12. A metric reads one function for it, never the rows. A balance-sheet figure is the newest balance sheet.

| Case | Result |
|---|---|
| The rows land on 12 months | Their sum. Home Depot's net income after its report for the nine months to 1 November 2026: 2,571 + 3,289 + 4,766 + 3,713 = 14,339 million dollars |
| A company with yearly reports only | The last 12-month row: the fiscal year |
| The rows do not land on 12, as after a longer row | The last fiscal year, and the result says it is a fallback |
| The rows are in two currencies | The last fiscal year, as above |

### Currency

| Point | Rule |
|---|---|
| A report's currency | The currency most of its figures are in |
| A second currency in a report | A translation, not read: 20 reports of 6 companies state their figures again in US dollars |
| A figure's currency | Its own, stored on its row. A change of reporting currency restates the two years before it, so with the newer report winning a figure the newer report does not state again keeps the old currency |
| Conversion | None. A measure across a change of currency is the metric's to handle |

### Share counts

A share count is not a flow: an average cannot be added or subtracted across periods, and a count is on one day. Share counts are stored as the reports state them, for the periods they state (ADR 0052), and the newer report wins for each, which also puts a split company's earlier counts on the newer basis.

## Why

- **One convention for every source,** as the author asked: a metric does not know where a figure came from.
- **Adding rows is the simplest thing a metric can do.** The author's reason for in-period rows over the year to date.
- **The newer report knows more.** A restatement follows a sale of a business or a new accounting rule; the older figure describes a company that no longer exists in that form.
- **The year to date is what every source states.** Starting from it, the rows of a year always add up to what the company reports for the year.
- **Dates, not lengths.** A 53-week year of 371 days and a first year of 98 days fit without rounding rules; Home Depot's year runs from 3 February 2025 to 1 February 2026.

## Evidence

Measured on 2026-12-07. The quarterly check fetched the latest three quarterly reports of 30 US companies once into a scratch folder, through the download's own function and pace; 85 of the 90 arrived.

| Point | Measurement |
|---|---|
| What a quarterly report states | Every one of the 85: the income statement for three months, and from the second quarter the year to date; the cash-flow statement for the year to date only. No report covers a fourth quarter |
| Trailing twelve months, from one yearly and one quarterly report | Built in every case where the figure was found: revenue 82 of 82, net income 85 of 85, operating income 72 of 72, operating cash flow 79 of 79, capital expenditure 79 of 79 |
| A quarter made from two reports against the three months the newer report states | Revenue: 45 of 50 equal, 4 off by one in the last digit, 1 restated. Net income 48 of 53 equal, operating income 38 of 45, income tax 47 of 53; the others differ by rounding, except Aptiv's operating income and tax, restated with its revenue |
| The restated one | Aptiv, 2026, after a business was spun off: the first-quarter report states 5,086 million dollars for the first quarter; the second-quarter report states 3,274 for the second quarter and 6,306 for the first half, so 3,032 for the first quarter. Subtracting the old first quarter would have made a second quarter of 1,220 |
| Figures a quarterly report leaves out | Interest income in 20 of 58 quarterly reports where the yearly report states it (7 companies), stock-based compensation in 11 of 78 (4), share repurchases in 9 of 55 (3) |
| Later reports restating earlier years | Of the periods stated by two or more yearly reports: revenue changed in 10.7%, by more than 5% in 4.7%; operating income 18.2% and 6.8%; total assets 12.2% and 0.8%. IBM's revenue of 2020: 73,620 million as first reported, 55,179 million a year later, after the spin-off of Kyndryl |
| Amended reports | 77 saved, 73 with statements: 43 state the same core figures as the original, 11 change one |
| Length of a yearly report's year | 363 to 366 days in 5,563 reports, 367 to 373 in 135 (53-week years), shorter in 13 (shortest 98 days) |
| The cover data | Its period end is not the statements' in 3 original reports (NRG's report filed in February 2016 states 31 December 2016). Its fiscal-year number is the year before the period's end in 201 reports, for years that end in January |
| Two currencies | 20 reports of 6 companies. 7 of 585 companies changed their reporting currency in the ten years: Diageo, CRH, Rentokil, argenx, Genmab and Nebius to US dollars, Fresenius Medical Care to euros. Diageo's year to June 2023: 23,515 million pounds in its report of 2023, 28,270 million dollars in its report of 2024 |

## Consequences

- **A single row is weaker than a sum.** A cash-flow statement states no three months, so a cash-flow row can take up a restatement it cannot see, and can even be negative, while the year's sum is right. A row made by subtraction may therefore be negative; it is stored and reported (ADR 0052, ADR 0053). No QARP metric reads a single quarter.
- **A year keeps catching up.** Next year's quarterly reports state this year's quarters again as comparisons, and each replaces the older figure.
- **The load reports every change of more than 5%** between a period's first and newest statement, so a step in a history is visible (ADR 0053).
- **The fiscal-year figure is a view,** the sum of a year's rows; it is not stored a second time (ADR 0052).
- **Foreign companies at the SEC, and Europe,** have no tagged interim reports: their trailing twelve months is the fiscal year.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Store the year to date, with a view that shows it in-period | My recommendation: the load stores only stated figures. Same sums. The author chose in-period rows stored |
| Store only what each report states, as it states it | Overlapping rows; a metric would need to know each source's habits |
| Keep every report's statement of a period as a normalised figure | My proposal for choice 7. The author: "the newer reports figure should win" |
| Use the three months a report states only as a check of the made quarter | My first rule for the quarters. It makes Aptiv's second quarter 1,220 instead of 3,274. The author: the newer report always wins |
| Keep the older split of a restated stretch | It mixes an old and a new figure in one row, which can be wrong |
| A length of 3, 6, 9 or 12 months as the key, as in ADR 0029 | Needs rounding rules for 53-week and short years; dates need none |
| The fiscal year from the cover data | Wrong in 3 reports, and a year number that means the year before in 201 |
| One currency for a whole period | A figure the newer report does not restate keeps the old currency |

## Not decided here

- **When quarterly and half-yearly reports are downloaded,** and for which sources (ADR 0040).
- **Whether an absent line in a quarterly report means zero for the period,** figure by figure. With the load of quarterly reports.
- **How a metric reads a history across a change of currency.** With the metrics and prices.
