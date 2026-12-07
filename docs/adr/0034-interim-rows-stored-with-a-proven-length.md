# ADR 0034: Interim rows are stored with a proven length, and a figure that does not add up is kept with a warning

- Status: Accepted. Amended three times on 2026-11-30, after the code met the saved payloads and before the load was recorded (`docs/statements.md`): a year to date must build up to the year, because most series whose last value equals the year fall on the way and are quarters with the year written into the last row; an interim row without any figure, or with none but the placeholder capital expenditure of ADR 0030, is not counted as a date, because the provider writes such rows between a half-year reporter's halves; and a balance sheet's year end always counts as a date, because its yearly balance sheet stands on it (Evidence). ADR 0035 adds rules that read a figure whose interim values fit no build (a half-year written as Q2 with the year as Q4, a first quarter that copies the half-year, empty quarters in which nothing was paid, a Chinese half-year of depreciation, a Chinese quarter of capital expenditure that is negative), and migration 0010 allows a negative capital expenditure on an interim row. ADR 0041 ends the proofs of a period's length for figures read from official documents: a document states the start and the end of every period, and the length of a row is taken from them. `reporting_period.kind` stands. The code of the proofs and of the rules was removed on 2026-12-06 with the EODHD code, and ADR 0035 with it (in the repository's history at commit `7f8a640`). The check that lets an interim capital expenditure be negative stays in the schema. Superseded on 2026-12-07 by ADR 0050: figures are stored in-period, made from the year to date, and the newer report always wins. ADR 0052 drops `reporting_period.kind` with its table.
- Date: 2026-11-30
- Settles: the point ADR 0029 left open, how a quarter, a half-year or a year-to-date row is proven against its fiscal year, and what happens in the running year. It also widens ADR 0029's window of fiscal years from 12 to 13, and adds three checks and a column to the report of ADR 0030.

## Decision

The statements load reads the payload's interim rows into the same tables as the fiscal years, as ADR 0029 prepared: an income or cash-flow row with `months` 3, 6 or 9, and a balance sheet on an interim date. The author decided three points on 2026-11-30:

- **The running quarters are always kept.** They are the rows after the latest fiscal year, which no year can prove yet.
- **History as long as the longest QARP metric needs.** The legacy screen's owner-earnings growth gate (`owner_earnings_cagr_10y`) reads up to 10 yearly points. Each point subtracts the average of the three changes in working capital before it, so a full chain needs 13 balance sheets. The window of fiscal years grows from 12 to 13, and interim rows are kept for every year in it.
- **The figures are kept and corrected later.** A figure whose interim values do not add up to its year is stored with a warning, not emptied, because a mismatch does not say which side is wrong. The big patterns among the warnings become rules in the load, and the rest become corrections, by the steps of ADR 0033.

The payload never says how many months an interim row covers. So what the load proves is the length of the rows: from the figures that do add up to the year, it learns how a statement's rows of that year are built, and every figure of those rows is then stored with that length.

### The dates

| Case | Rule |
|---|---|
| Which years | Every proven fiscal year of the window (ADR 0029) whose currency is settled, for a statement whose yearly row of that year is stored. The rows are proven against the stored year: a year left out as off in scale would otherwise prove quarters in the wrong unit. And the running year: the interim dates after the latest fiscal year |
| A finished year | Per statement, the interim dates after the end of the year before, up to and including the year end. A row that holds no figure, or none but a capital expenditure of zero beside no operating cash flow (the placeholder of ADR 0030), is not counted: the provider writes such rows on the quarter ends between a half-year reporter's halves, as for BHP |
| Quarters | Four such dates, each 80 to 100 days after the one before (the first measured from the end of the year before), the last on the year end |
| Halves | Two such dates, each 170 to 195 days after the one before, the last on the year end |
| No interim date | Nothing is stored and nothing is reported: the company reports that statement yearly only |
| Anything else | The statement's interim rows of that year are left out: `interim_dates_irregular` |
| The running year | Its dates must continue the latest year's spacing from its year end: at most four quarters or two halves. Otherwise its rows of that statement are left out: `interim_dates_irregular`, on the newest running date, unless the latest year already has a finding that left the statement's interim rows out |

### How a statement's rows of a year are built

Each figure is compared with the year's figure as reported, in whole units, before any check of ADR 0030 empties it. The comparison is that of ADR 0030: within 1% of the larger amount.

| Build | Fits a figure when | The length of each stored value |
|---|---|---|
| Parts | The interim values add up to the year | Quarters: 3, 3, 3, 3 months. Halves: 6, 6 |
| Year to date | They build up to it: no value is smaller in size than the one before, and the last equals the year. A running total of a figure that cannot be negative never falls, and one of a buyback only grows more negative | Quarters: 3, 6, 9 months; the last is the year itself and is not stored. Halves: 6; the second is not stored |
| Halves inside quarters | Quarters only: the second value plus the fourth equal the year | The second and fourth cover 6 months. The first and third are made up (EODHD fills them with half of the next one) and are not stored |

| Step | Rule |
|---|---|
| The statement's build | The build most of its figures fit on their own, counting only a figure that exactly one build fits. On a tie, parts. When no figure fits a build, the length is not known: the statement's interim rows of that year are left out, with `interim_length_unknown` |
| A figure that one build fits | Stored by that build |
| A figure that several builds fit | Stored by the statement's build when it is one of them. Several builds fit when the first values sum to about zero, such as a dividend paid once a year |
| Any other figure | Stored by the statement's build, with one `interim_does_not_add_up` warning per year, statement and figure. It is a figure no build fits, one missing from the year or from some interim rows, or one whose fitting builds do not include the statement's |
| A figure no interim row reports | Nothing: there is nothing to store |
| The running year | Each figure takes the build it fitted in the latest year, or else that statement's build. A year-to-date value that would cover 12 months is not stored. When the latest year's rows of the statement were left out, the running year's are too |

One date can therefore hold a 3-month and a 6-month row of the same statement, for instance a quarter's operating cash flow beside depreciation to date. The key `(company_id, period_end, months)` of ADR 0029 allows it.

### Balance sheets, currency and checks

| Topic | Rule |
|---|---|
| Interim balance sheets | Stored on the interim dates that the same date rule accepts, per statement. A balance sheet needs no length. A year end keeps its yearly balance sheet, and counts as a date of the rule whether or not the provider repeats it as an interim row |
| The period's kind | `reporting_period` gets a column `kind`: `fiscal_year_end` or `interim`. A date that holds a balance sheet only would otherwise not say whether it ends a fiscal year |
| Currency | A year's currency is settled from its yearly rows alone, as before, so no fiscal year's outcome changes. An interim row without a label takes its fiscal year's currency; a running-year row takes the latest year's. A row labelled with another currency leaves the statement's interim rows of that year out (`currencies_differ`); a label that is not a currency does the same (`no_currency`) |
| Checks of a stored interim value | `impossible_negative`, `absurd_value`, `placeholder_capex` and `zero_interest_with_debt`, the last against the balance sheet of the same date as reported (the yearly one on a year end). The warnings `gross_profit_mismatch` and `balance_sides_differ`, and `sub_unit_label` once per reported row |
| No scale checks | A quarter in another unit does not add up to its year and is reported there. In all payloads only 4 interim balance sheets and 10 running-year revenues are 50 times off their neighbour |
| A row left with no figure | Not stored, and not reported again: the findings that emptied it are its report |

### The report

`data/fundamentals/findings.csv` gets a column `months` after `period_end`: 12 for a yearly income or cash-flow row, 3, 6 or 9 for an interim one, and empty for a balance sheet, for a finding about a whole year's interim rows, and for `length_not_proven`, whose length is the thing not known. The rows are sorted on the typed values, so 3 comes before 12.

| Check | Outcome | Fires when |
|---|---|---|
| `interim_dates_irregular` | `left_out` | A year's interim dates of a statement are neither four quarters nor two halves ending on the year end, or the running year's do not continue them |
| `interim_length_unknown` | `left_out` | No figure of a statement's interim rows of a year adds up to the year in any build |
| `interim_does_not_add_up` | `warning` | A figure is stored by its statement's build without fitting it. The detail gives the interim values and the year |

## Why

- **A wrong length is a silent error.** A depreciation series reported year to date sums to two and a half times its year when it is read as quarters. A half-year reporter's made-up quarters, read as quarters, add half a year that was never reported.
- **A mismatch does not say which side is wrong.** In the check of 20 years against annual reports (`docs/statements.md`), 3 of the 4 wrong years were years whose quarters did not add up: there the year was the bad figure. Emptying the quarters would have thrown away the better number. ADR 0030 empties a figure only when its verdict is certain, and this verdict is not.
- **The length is a fact about a row, not about one figure.** When revenue and net income add up as quarters, the operating income beside them covers the same quarter, even where EODHD places a line differently from the year.
- **The running year is what makes a TTM current.** Without it every TTM would be the last fiscal year, up to twelve months old.
- **The window follows the longest metric.** A window shorter than the owner-earnings chain would cut its points before any data is wrong.

## Evidence

Measured on 2026-11-30 on the 8,374 saved payloads. No request was made.

| Fact | Measurement |
|---|---|
| Proven fiscal years since 2016 whose interim rows are four quarters ending on the year end | 72,254 of the income statements' and 71,874 of the cash flows' (91%) |
| Two halves ending on the year end | 1,984 and 1,979 (2.5%: Australia, London, Paris) |
| Four quarters that add up to the year | Revenue 84%, net income 84%, pre-tax income 85%, gross profit 71%, operating income 70%, operating cash flow 72%, capital expenditure 75%, depreciation 53%, interest expense 48% |
| Year to date, building up to the year, over the 13-year window | Depreciation in 3,667 years, dividends 2,249, capital expenditure 1,650, share sales 1,018, operating cash flow 836, revenue 22 |
| Series whose last value equals the year but that fall on the way | Of the series of a figure that cannot be negative which only this test fits, most fall: depreciation 3,585 of 4,428, dividends 1,445 of 3,694, capital expenditure 655 of 2,305. A running total cannot fall, so these are quarters with the year written into the last row. Read as year to date, their second and third quarters would be stored as six and nine months |
| Halves inside quarters (as BAMNB.AS: 1,484, 2,969, 1,651 and 3,302 against a year of 6,270) | Revenue in 2,624 years, net income 2,663, operating cash flow 2,752 |
| Over the 13-year window, figures of a statement and year that fit exactly one build | 811,700: parts 761,500, halves inside quarters 40,400, year to date 9,800. About 11,000 more fit several |
| Figures that fit none, in a statement whose other figures prove its length | 248,000: stored with a warning |
| Statements and years where no figure fits a build | 6,766, with about 35,000 figures: left out |
| Statements and years with irregular dates | About 7,300: left out |
| A figure's build holds the next year | Revenue 93.4%, net income 93.5%, gross profit 86.6%, operating income 83.4%, operating cash flow 85.9%, capital expenditure 85.4%, depreciation 81.8%, interest 81.2%. Requiring two years would raise this by 1 to 7 points and lose 7% to 36% of the companies |
| Running-year rows that continue the latest year's spacing | 7,126 of 7,175 cash flows of quarterly reporters, 437 of 440 of half-year reporters |
| Interim rows without a currency label | 6%. 482 recent rows carry another currency than their year |
| Half-year reporters' first- and third-quarter balance sheets | About 15% repeat the figures of the next half-year end; under 1% for quarterly reporters |
| Interim rows without any figure | 2,922 in all payloads. Not counting them as dates changes 268 payloads and stores 659 more interim rows; BHP's halves, between empty rows on September and March, are read |
| Interim cash-flow rows whose only figure is a placeholder capital expenditure of zero | 10,699, in 1,964 payloads. Not counting them as dates turns 914 statements and years of unknown length into readable or irregular ones; BHP's cash-flow halves are read |
| A looser walk over the dates, as for the fiscal years | When a quarter is missing it reads a three-month quarter as a half, so it is not used |
| The strict reader of ADR 0029 on every interim list | 25,161 lists read, no error, no date given twice |
| Time | Reading every interim row adds about 30 seconds to the load |

## Consequences

- **An interim figure is not guaranteed to add up to its year.** A row in the tables has still passed every check that leaves out or empties (ADR 0030), and the yearly rows keep every guarantee they had. A metric that needs interim figures to agree with the year checks it from the tables, which hold both. For a TTM, it checks whether the latest year's interim figures add up to the year, and falls back to the year when they do not: the rule agreed for the TTM, which says which basis a result has.
- **The TTM is the metrics' business.** It is four 3-month rows, two 6-month rows, or the year plus a year-to-date row minus the same row a year earlier. Rows dated after the latest fiscal year are the running year.
- **The running year's lengths rest on the year before.** Once the year is complete, the next load proves them against it.
- **The report grows** from 16,099 findings to roughly 330,000, most of them `interim_does_not_add_up` on sub-totals such as operating income, interest and depreciation.
- **The warnings are the input to ADR 0033.** Step 1 samples their patterns too. A pattern the sample explains becomes a rule in the load in step 2, and what is left goes to the corrections of step 3. Step 3's work list needs a narrower rule for interim gaps, decided at step 1.
- **A 13th fiscal year** gives the owner-earnings chain its full ten points. The other rows of the window do not change.
- **The schema changes once**: `reporting_period.kind`, by a migration that rebuilds that table and marks its rows as fiscal year ends, which all of them are until this load runs. No default stays on the column, so a period written without a kind is refused.

## Not decided here

- **The TTM** and its fallback: decided with the metrics.
- **Which warnings become rules**: ADR 0033 step 1.
- **Scale checks on interim rows**, and **quarters made by splitting each half evenly** (the first equals the second, the third the fourth). These add up, so a TTM at the half-year ends is right. About 200 years per figure; a test for them would misfire on dividends paid in equal amounts.
- **Whether a half-year reporter's first- and third-quarter balance sheets are real**: kept as reported.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Empty a figure that does not add up | The first draft. Rejected by the author: the year may be the wrong side, and the corrections of ADR 0033 are the place to settle it |
| Store every interim row as a quarter | A year-to-date series would be read at two and a half times its year, and made-up quarters as real ones |
| Prove each figure on its own, without the statement's build | 248,000 figures would be lost whose row length is known |
| Rest the running year on two years | 1 to 7 points more reliable, but 7% to 36% fewer companies would have a current figure |
| Finished years only | Every TTM would be up to a year old |
| Keep the interim rows of the latest year only | Measured: about 28,000 findings instead of about 330,000. The author chose the window of the longest metric |
| A looser walk over the dates | Reads a three-month quarter as a half when one quarter is missing |
| `kind` added with a default | The default would stay, and a period written without a kind would silently become a fiscal year end |
