# ADR 0055: How the statements load reads the SEC's reports, makes the quarterly rows and runs

- Status: Accepted. Built on 2026-12-07 in part 3 of step 5, in the order of the plan approved the same day. ADR 0056 adds a column to the mapping file (`shown`) and refines rule 16.
- Date: 2026-12-07
- Settles: what ADR 0049 left to part 3's plan (where the mapping file lives and its columns), what ADR 0050 left to the load of quarterly reports (whether an absent line means zero), and what ADR 0051 left to the reader (which breakdowns are added up).
- Changes ADR 0041 in two points: an amount with a fraction is rounded, not a reason to refuse the report; and the figures are rebuilt by reading the files again, not from `reported_fact` alone.
- Refines ADR 0050 in one point: a figure stated twice that differs only by rounding is not a restatement.
- Goes with: ADR 0048 to ADR 0054.

## Decision

On 2026-12-07 the author asked for part 3's plan ("plan part 3"), and then for the quarterly reports to be downloaded first (ADR 0054). Four questions came up while it was planned; the author answered each on a small example:

| # | Question | The author's answer |
|---|---|---|
| A | An amount with a fraction, such as an option's exercise price of 54.64 dollars. ADR 0041 refused the whole report | "Round to whole units" |
| B | Rio Tinto plc and Rio Tinto Limited file one combined report, and the database holds a report once | "Rio Tinto plc only", the filer the report names |
| C | A newer report's figure that differs from an older one only by rounding: 211,000,000 in millions against 210,736,000 in thousands | "Same figure": the more exact one is kept |
| D | A line the yearly report prints and the quarterly reports leave out | "Unknown: one 12-month row", never zero |

The plan was approved the same day with the points below.

### What a report states

| # | Rule |
|---|---|
| 1 | **A flow** is stated for the periods a report's income or cash-flow statement shows; **a balance** on the days its balance sheet shows. The amount may come from a note, but only for such a period or day. A cash-flow statement's opening cash two years back is therefore not a statement of that day's balance |
| 2 | **The report's currency** is the one most of its main-statement amounts are in. Amounts in another currency stay facts and give no figure (ADR 0050) |
| 3 | **An amount with a fraction** is rounded to whole units, half away from zero (answer A). Its rounding, `rounded_to`, is then 1 |
| 4 | **Only reports with tagged statements are read.** The 391 yearly reports without wait for the agent that reads pages (ADR 0046) |
| 5 | **A report saved under two SEC numbers is read once**, under the filer the report names on its cover. Dow's reports are saved under both its numbers and read once for Dow. Rio Tinto's combined report is read for Rio Tinto plc; Rio Tinto Limited gets no figures and is reported as a company with no fiscal years (answer B) |

### Fiscal years and quarterly rows

| # | Rule |
|---|---|
| 6 | **The fiscal years** come from the yearly reports: each report's own year, the latest period its income and cash-flow statements cover, and its comparative years of 12 months, give or take a week, that overlap no other year. A transition report's short year is a year of its own; a stub of a few months in a comparative column is not. The running year starts the day after the last year ended |
| 7 | **A quarterly report's year to date starts on a year's first day.** A period that overlaps a fiscal year without matching it is reported as `year_differs` and gives no row |
| 8 | **A year's rows are made from its year-to-date figures.** Each report gives those it prints, and those it gives as a difference: a third-quarter report's nine months less its third quarter is a first half. For each, the newest report's figure is taken, unless the newer figure differs from an older one only within the coarser rounding of the two, when the more exact one stays (answer C). Consecutive year-to-date figures make the rows |
| 9 | **A stretch a newer report restates without splitting it is one longer row** (ADR 0050, the author's Option A): the older split inside it goes. A stretch is restated when the newer report's figure for it differs, beyond rounding, from the older report's own |
| 10 | **A row is `stated`** where one report prints exactly its period and both its ends come from that report; otherwise `subtracted` (ADR 0052). Its trace names every fact its two ends rest on |
| 11 | **A line a quarterly report leaves out gives no year-to-date figure there** (answer D). The row becomes longer, up to the whole year; nothing is read as zero |
| 12 | **"Newer"** is filed later. Of two reports filed the same day, the one under the company's current SEC number, found by its ticker, is newer than one under a former number, found by a decision row. An amended report is later than the original |
| 13 | **A figure the newest report states but the checks leave out stays absent** for that period: no older statement takes its place (ADR 0050) |
| 14 | **Share counts** are taken from every report as stated, the newer report winning for each count, day, period and class (ADR 0052) |

An example, with made-up figures of net income:

| Report | States |
|---|---|
| First quarter | Q1 100 |
| Second quarter | Q2 110, first half 210 |
| Third quarter | Q3 120, nine months 330 |
| Yearly | The year 460 |

The rows are Q1 100, Q2 110 and Q3 120, `stated`, and Q4 130, `subtracted`. Had the third-quarter report said nine months 310, its first half would be 190, not 210: the first half would be one row of 190, Q3 120 and Q4 150. A cash-flow statement prints the year to date only, so after the first its quarters are `subtracted`: Q1 50, first half 120, nine months 200 and the year 280 give 50, 70, 80 and 80.

### Tags into figures

| # | Rule |
|---|---|
| 15 | **One tag of a report for a figure and period**: among the mapped tags the report states, a tag the report's own sums put under another is dropped; then a tag its main statement shows comes before one only in a note; then the order of the file. A stated total always comes before a sum of parts |
| 16 | **Parts are added only from the lines a main statement shows**, so that a detail of a note is never added beside the line that holds it |
| 17 | **A line shown only split up** is added over the members of an allowed breakdown, the ones the statement shows: product or service (`srt:ProductOrServiceAxis`), and class of share (`us-gaap:StatementClassOfStockAxis`). A subsidiary's own lines (`dei:LegalEntityAxis`) and any other breakdown are never added. A new breakdown is added to the list in code, on the author's word |
| 18 | **The second pass runs on the rows**, after the newer report has won: a rule reads figures of the same company and period, in one currency (ADR 0049) |

### The mapping file

| # | Rule |
|---|---|
| 19 | **The file is `src/pyvalue/statements/decisions/mapping.csv`**, read by `mapping.py` beside it, as the decisions files of the other two packages are |
| 20 | **Its columns**: `tag`; `figure`; `kind`, `states` or `part`; `order`; `at_least`, how many parts of a group must be shown for their sum to count; `direction`, `same`, or `opposite` where the tag's sign is the reverse of the figure's; `company`, `SEC:` and the SEC's number for a company's own tag, empty for a standard one; `sign`, empty or `negative_is_error` (ADR 0049); `note`; `date`; `evidence` |
| 21 | **A standard tag is named by its vocabulary** (`us-gaap`, `ifrs-full`, `dei`, `srt`), whatever prefix a file declares for it. **A company's own tag is matched by its name and the company**, whatever prefix the company uses that year: Meta's own prefix changed from `fb` to `meta` |
| 22 | **A figure found under a tag of direction `opposite`** is `stated`, with the sign turned: `us-gaap:InterestIncomeExpenseNonoperatingNet` of 20 is a `net_interest_expense` of −20 |

### The run

| # | Rule |
|---|---|
| 23 | **The load reads the files every time.** Which lines a statement shows, and its sums, are in the files, not in the tables, so the figures are rebuilt by running the load again |
| 24 | **One run, all or nothing**: the documents, facts and figures are emptied and filled again in one transaction. The files are read in parallel processes |
| 25 | **Three findings beyond ADR 0053**: `year_differs` (rule 7); `fact_stated_twice`, a figure a report states twice, equally exactly, with two values, which ADR 0041 already reported; and `report_not_read`, a saved report the reader cannot read, such as one with two data files. `subtracted_negative` comes into use with the quarterly rows |
| 26 | **The trailing-twelve-months function is not built** until a metric calls it; the checks of the load add the rows by hand |
| 27 | **The statements package calls the database and the sources**, as the universe load does, and the command line calls it: two new arrows of ADR 0047 |
| 28 | **`pyvalue.db` is grouped by layer** when its new tables arrive, as ADR 0047 left open: `db/universe/` (`company`, `instrument`, `fund`, `holding`), `db/documents/` (`source`, `company_source`, `document`, `reported_fact`), `db/statements/` (`fiscal_year`, `statement_figure`, `share_count`, `figure_source`) |
| 29 | **The command is `pyvalue statements load`.** It writes `data/reports/statements/findings.csv`, one row per finding, until the form of the agents' work lists is decided (ADR 0053) |

## Why

- **The four answers keep data that is right and leave out nothing a person must settle.** A price in dollars with cents says nothing against the report's revenue; a rounding is not a restatement; a missing line is not a zero.
- **The year-to-date figure is what every report states** (ADR 0050). Making every row from consecutive year-to-date figures gives one rule for income and cash-flow statements, for a missing report, and for a line a report leaves out.
- **A period, not a place, decides what a report states.** A note may carry the amount, but only for a period the statements show; otherwise a cash-flow statement's opening cash, with restricted cash in it, would replace an older balance sheet's cash.
- **Parts from the statement's lines only, and an allowed list of breakdowns,** because a detail added beside the line that holds it counts twice, and a subsidiary's lines are not the group's.
- **One run, from the files**, because the files are the lasting layer (ADR 0041) and a run that stops half way must not leave half a database.

## Evidence

Measured on 2026-12-07.

| Point | Measurement |
|---|---|
| Amounts with a fraction | 1,507 whole-company amounts of money in 325 of the 5,718 tagged yearly reports, and 282 counts of shares in 156; mostly prices per share tagged in a currency. 50 under a tag of the draft mapping, in at most 21 reports; some are scale mistakes, such as a diluted average of 351.8 shares meant as millions |
| Rio Tinto | 13 yearly reports saved under both numbers. The cover of the report for 2025 names 0000863064, Rio Tinto plc, as the filer; it names Rio Tinto Limited as a second registrant |
| Dow | 7 yearly reports saved under both its numbers, Dow Inc. and The Dow Chemical Company, which file one report together |
| Apollo | Two yearly reports for 2022 filed on 1 March 2023: `0001411494-23-000010` under the former number and `0001858681-23-000007` under the current one |
| A figure stated twice by quarterly reports | 732 comparisons of a year to date printed by an older report with the same year to date given as a difference by a newer one (revenue, operating income, net income; 184 quarterly reports of 31 companies): 688 equal, 38 different within the coarser rounding of the two, 6 restated, all Aptiv's |
| A line left out | Interest income missing from 20 of 58 quarterly reports whose yearly report states it (ADR 0050) |
| Size | 373 whole-company facts a quarterly report on average (99 reports), so about 9.6 million facts with the yearly reports |
| Time | The census read the 5,718 yearly reports in under 3 minutes with 7 processes |

## Consequences

- **Part 3 is built in the order of its plan**: this record, the reader with a trial read of every saved report, the tables and the load, the mapping rows the author reviews, and the first full run.
- **A report the reader cannot read stops nothing else:** it is reported. A checksum that does not match its description stops the run (ADR 0041).
- **The database grows to about 2.5 GB.** It is rebuilt by the load, so it needs no backup.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Refuse a report with an amount with a fraction (ADR 0041) | 325 yearly reports would not be read, revenue included |
| Leave out the amount with a fraction | My recommendation; the author chose to round it |
| Give Rio Tinto's figures to both companies | The group would be screened twice, and one company would rest on another's report |
| A rounding is a restatement like any other | About 5% of half years would lose their quarters for nothing |
| A line a quarterly report leaves out is zero | Wrong for interest income, which is earned all year; the load cannot tell when a zero would be right |
| Rows only for fiscal years until later | The load would be built twice (ADR 0054) |
| Parts from every line of the report | A detail of a note would be added beside the line that holds it |
| The second pass before the newer report wins, report by report | My first draft. The author's rule is that it works from the loaded figures (ADR 0049); a rule over one currency keeps two reports' currencies apart |
| Delete and load one company at a time | Deletes through seven tables, and a stopped run would leave old and new figures side by side |

## Not decided here

- **The rows of the mapping file.** The author reviews them in part 3, on a trial run.
- **The form of the findings for agents** (ADR 0053).
- **How the trailing twelve months reads the rows**, beyond ADR 0050. With the metrics.
