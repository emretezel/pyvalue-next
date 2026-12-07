# ADR 0054: The SEC's quarterly reports of ten years are downloaded before the load is built

- Status: Accepted. Built on 2026-12-07: the download takes the quarterly reports in the commit that adds this record. What the full run saved is recorded in [`docs/sources.md`](../sources.md).
- Date: 2026-12-07
- Changes ADR 0040 in its order: the interim periods of the SEC come before the yearly statements of the other sources.
- Widens ADR 0045 by one form: the quarterly report, saved exactly as a yearly report is. ADR 0046 applies to it unchanged.
- Settles, for the SEC, ADR 0050's first open point: when quarterly reports are downloaded.

## Decision

ADR 0050 decided that flow figures are stored as in-period rows, made from what each report states for the year to date. Before part 3 of step 5 (ADR 0045) was planned in detail, the author asked:

> "Before we start implementing part 3, should we first implement loading of quarterly filings so the data is there beforehand. Part 3 needs to store in period so would require quarterly data."

I agreed, and proposed the reports of the last two years, which is what trailing twelve months needs. The author chose ten: "We might as well download all 10 years."

| # | Decision |
|---|---|
| 1 | **The SEC's quarterly reports are downloaded now**, before the load of part 3 is built and before the yearly reports of EDINET and the European store |
| 2 | **The forms are 10-Q and its amendment 10-Q/A**, filed since 1 January 2016: the window of the yearly reports (ADR 0045). A notice that a report will be late (NT 10-Q) is not a report and is never taken |
| 3 | **Only under the SEC numbers already found.** A number counts when it files a yearly report (ADR 0045); a number that files quarterly reports only is not one of our companies at the SEC |
| 4 | **A quarterly report is saved as a yearly one is:** one zip in the company's folder under the SEC's number for the filing, its form written in the zip's description, and a row of `filings.csv`. A quarterly report without tagged statements gets its pages saved (ADR 0046) |
| 5 | **No report of form 6-K.** Foreign companies furnish their interim reports in it without tagged statements, so their trailing twelve months stays their last fiscal year, as ADR 0050 decided |

## Why

- **The load is built once.** With yearly reports only, it would make one 12-month row a year, and be rebuilt for the year to date, the subtraction, the longer rows and the running year when the quarters came. With the files on disk, those are built and tested on real reports from the start.
- **The mapping is reviewed once.** The trial runs of part 3 count the tags of the quarterly reports beside those of the yearly ones.
- **The download is part 1's.** The quarterly indexes already saved list every quarterly report; the download needed one more form.
- **Ten years rather than two** was the author's choice. Two would have served trailing twelve months; ten give every fiscal year as quarters, at about 10 hours of downloading, once.

## Evidence

Counted on 2026-12-07 in the 44 quarterly indexes saved by part 1, for the 588 SEC numbers the download found.

| Year filed | 10-Q | 10-Q/A | Numbers filing a 10-Q | 6-K, not taken |
|---|---|---|---|---|
| 2016 | 1,187 | 11 | 396 | 3,468 |
| 2017 | 1,208 | 12 | 405 | 3,443 |
| 2018 | 1,224 | 5 | 411 | 3,500 |
| 2019 | 1,261 | 13 | 425 | 3,718 |
| 2020 | 1,283 | 6 | 431 | 3,704 |
| 2021 | 1,315 | 3 | 440 | 3,622 |
| 2022 | 1,337 | 1 | 447 | 4,082 |
| 2023 | 1,347 | 3 | 450 | 3,741 |
| 2024 | 1,361 | 5 | 456 | 3,983 |
| 2025 | 1,389 | 5 | 463 | 3,882 |
| 2026, to 7 December | 1,377 | 2 | 467 | 3,446 |
| **All** | **14,289** | **66** | | |

The yearly reports took 4 hours 13 minutes for 5,714 filings at no more than five requests a second (`docs/sources.md`), so the quarterly reports were expected to take about 10 hours and, at the yearly reports' size, about 5 GB.

## Consequences

- **`pyvalue sources download` takes yearly and quarterly reports** in one run. Its first run after this change fetches the quarterly reports; later runs fetch what is new.
- **The report files name the two apart:** `filings.csv` gives each report's form, and `securities.csv` counts a number's yearly and quarterly reports in two columns.
- **Part 3's plan is reworked** so that the load makes quarterly rows from the start (ADR 0050).

## Alternatives considered

| Alternative | Why not |
|---|---|
| Build the load for yearly reports first, download the quarterly reports after | The load's periods would be built twice |
| The quarterly reports of the last two years, about 2,800 | My recommendation: enough for trailing twelve months, about 2 hours. The author chose ten years |
| The 6-K reports of foreign companies | They carry no tagged statements |
| A folder of its own for quarterly reports | The SEC's number for a filing is unique and the zip's description gives its form; a second folder would be a second layout for one kind of file |

## Not decided here

- **When the other sources' interim reports are downloaded:** EDINET's, the European store's and DART's. With each source.
