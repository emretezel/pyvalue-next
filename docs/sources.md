# What was downloaded from the sources

What `pyvalue sources download` saved under `data/sources/`, source by source. This file is a record: no command writes it again. The detail behind every count is in the two files the command writes on each run, `data/reports/sources/sec/securities.csv` and `data/reports/sources/sec/filings.csv`.

The SEC is the first source and the only one so far (ADR 0038, ADR 0045).

## The SEC: yearly reports

The state on 2026-12-07, after the first full run. Nothing was read into the database: the files are saved as the SEC served them, and the analysis of what they hold is the next part of the work (ADR 0045).

### In short

| What | Count |
|---|---|
| Securities of the universe | 1,089, in 1,078 companies |
| Securities found at the SEC | 569 |
| Companies found at the SEC | 566, each under one of the SEC's numbers |
| Yearly reports they filed since 1 January 2016 | 5,959 |
| Saved with a data file | 5,687 |
| Saved without tagged data: the filing's folder holds none | 272 |
| Failed, or not downloaded | 0 |
| Size of the 5,959 zips | 2.86 GB; the same files as served are 49.9 GB |

ADR 0040 expected about 567 companies; code found 566.

### The runs

| Run | What happened |
|---|---|
| Trial, 2026-12-06 | The 44 quarterly indexes and the SEC's list of tickers were fetched, and OpenFIGI was asked about all 1,089 securities (109 requests). The filings of 20 companies were downloaded: 211 saved, one failed |
| Full run, 2026-12-07 | From 00:18 to 04:31, 4 hours 13 minutes. 5,714 filings saved. 34 failed: the SEC answered a file with a gateway error (HTTP 502 or 504) three times in a row |
| Second run, the same morning | The 34 were saved; none failed. It fetched the current quarter's index and the list of tickers and nothing else |

The filings took 39,454 requests to `www.sec.gov`: the listing of each filing's folder, and 33,495 tagged files. The pace was five requests a second at most.

### How the securities were found

Every one of the 569 was found by code: OpenFIGI's US ticker, then the SEC's list of tickers, then a yearly report under that number in the indexes. The decisions file `identifier.csv` was empty.

| Why a security was not found | Securities |
|---|---|
| OpenFIGI names a US ticker, and the SEC's list does not hold it | 402 |
| The ticker leads to a number, and no yearly report is filed under it | 107 |
| OpenFIGI names no US ticker | 11 |
| **Not found** | **520** |

By the country of the ISIN:

| Country | Found | Not found |
|---|---|---|
| United States | 421 | 7 |
| Canada | 43 | 28 |
| United Kingdom | 19 | 36 |
| Ireland | 17 | 2 |
| Netherlands | 13 | 17 |
| Japan | 9 | 142 |
| Switzerland | 7 | 32 |
| Israel | 6 | 2 |
| Australia | 4 | 31 |
| France | 4 | 39 |
| Germany | 2 | 43 |
| Sweden | 1 | 36 |
| Elsewhere | 23 | 105 |

The SEC's own name for each of the 566 numbers was compared with the company's stored name. All 566 are the same company. Two differ in wording: BRHC Holdings Ltd. is filed as Brookfield Renewable Corp, and NTT, Inc. as Nippon Telegraph & Telephone Corp.

### The filings by form

| Form | Filings | With a data file | Without tagged data |
|---|---|---|---|
| 10-K | 4,616 | 4,610 | 6 |
| 10-K/A | 197 | 130 | 67 |
| 10-KT | 4 | 4 | 0 |
| 10-KT/A | 1 | 0 | 1 |
| 20-F | 700 | 599 | 101 |
| 20-F/A | 66 | 32 | 34 |
| 40-F | 356 | 304 | 52 |
| 40-F/A | 19 | 8 | 11 |
| **All** | **5,959** | **5,687** | **272** |

### The filings by the year they were filed

| Year | Filings | With a data file | Without tagged data |
|---|---|---|---|
| 2016 | 496 | 407 | 89 |
| 2017 | 499 | 412 | 87 |
| 2018 | 524 | 491 | 33 |
| 2019 | 527 | 497 | 30 |
| 2020 | 537 | 526 | 11 |
| 2021 | 546 | 537 | 9 |
| 2022 | 555 | 552 | 3 |
| 2023 | 564 | 563 | 1 |
| 2024 | 576 | 567 | 9 |
| 2025 | 570 | 570 | 0 |
| 2026 | 565 | 565 | 0 |

### What a zip holds

Every zip holds its description (`manifest.json`) and the SEC's listing of the folder (`index.json`). The 5,687 with a data file hold one data file each, and these companion files:

| Tagged files in the zip | Filings |
|---|---|
| The data file, the schema and all four companion files | 5,485 |
| The data file and the schema only | 134 |
| All but the file of sums | 45 |
| The data file, the schema, the labels and the order of lines | 23 |

Of the 134 with the data file and the schema only, 129 are full reports whose company folds the companion files into the schema. The other five are amended reports with a small data file, under 100 KB.

A zip with a data file is 0.50 MB on average, 0.45 MB at the median, and 3.9 MB at most.

### The 272 filings without tagged data

The folder of each was looked at again in the saved listing: none holds a tagged file. They fall into three groups.

| Group | Filings | What it is |
|---|---|---|
| Amended reports | 113 of 283 | An amendment often adds a missing part or an exhibit, and no statements |
| Foreign companies' reports filed in 2016 and 2017 | 125 of 177 | Forms 20-F and 40-F of 66 companies. The SEC asked companies that report under international standards to tag their statements only from fiscal years ending on or after 15 December 2017 (the SEC's rule as I know it, not something measured here) |
| Other reports | 34 | See below |

The 34 other reports:

| Case | Reports |
|---|---|
| Foreign companies' reports for fiscal 2017, filed in 2018, still untagged | 16: Novartis, Novo Nordisk, Unilever, InterContinental Hotels, Rio Tinto (two companies, one filing), Sanofi, GSK, Anheuser-Busch InBev, Ericsson, Orange, Eni, Nebius, Diageo, Canadian National, Alamos Gold |
| The statements are in another filing, year after year | Canadian National 2019 and 2020, Novo Nordisk 2019 to 2021, Genmab 2021 to 2024 |
| One year of a foreign company | Telus 2020, Nebius 2020 |
| A company's first yearly report after it was listed | Revolution Medicines 2020, Airbnb 2021, Grab 2021, Samsara 2022, Flutter 2024 |
| Older 10-K | Block 2016, HP Inc. 2017 |

Eleven more reports have a data file that holds the cover page and no statements: Canadian National 2021 to 2026, Descartes 2023 to 2025, GE HealthCare 2023 and Genmab 2025. They count as saved with a data file. For these too the statements have to be found in another filing.

### How many years a company covers

Counted on reports that are not amendments and have a data file, by the year they were filed.

| Years with such a report, of the eleven from 2016 to 2026 | Companies |
|---|---|
| 11 | 387 |
| 10 | 18 |
| 9 | 56 |
| 8 | 31 |
| 5 to 7 | 42 |
| 1 to 4 | 31 |
| 0 | 1 |

- 397 companies have such a report in each of the ten years 2016 to 2025.
- 560 of the 566 filed a yearly report in 2025 or 2026. The six that stopped: NTT (last report 2017), MinebeaMitsumi (one untagged report, 2017), Kyocera (2018), Canon (2023), Orange and ABB (both 2024).
- 93 companies filed their first yearly report under their number after mid-2017. Some were listed or spun off later. Others filed their earlier reports under a former number, which code cannot find.

### Checks made on the saved files

| Check | Result |
|---|---|
| Every zip opens, and every file in it has the size and the checksum its description states | All 5,959 zips, 39,454 files |
| Every row of `filings.csv` has its zip, and every zip its row | Yes |
| The size of each tagged file against the size the SEC's listing states | Equal for all but one. For Allegion's report of 2025-02-18 the listing states six bytes more than the SEC serves; the file was fetched again and is the same |
| A tagged file in a folder that was not saved | None. The only other `.xml` in the folders is the SEC's own summary of the rendered pages, `FilingSummary.xml` |
| Three filings fetched again whole: Apple 2016, Allegion 2025, an amended report of Canadian Pacific Kansas City 2026 | The same bytes, file by file |
| The database | Not written: last changed on 2026-12-06, before the first download |

### What is open

- **Companies that file and were not found.** Seven: Brookfield Corporation, argenx, Kenvue, ONEOK, Teva, Warner Bros. Discovery and ExxonMobil Holdings. Honeywell Aerospace and SpaceX have a number and no yearly report yet; code finds them once they file.
- **Former numbers.** A company that re-registered under a new holding company keeps its older reports under the old number. Rows for the decisions file were proposed to the author on 2026-12-07 for these and for the seven above. None was in the file on the day of this record.
- **Statements in another filing.** Canadian National, Novo Nordisk, Genmab and Descartes file a yearly form that refers to statements filed elsewhere. Where they are is looked at in the analysis.
- **Untagged foreign reports before 2018.** They are read from documents later, like every company without tagged data (ADR 0040).
