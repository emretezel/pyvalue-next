# What was downloaded from the sources

What `pyvalue sources download` saved under `data/sources/`, source by source. This file is a record: no command writes it again. The detail behind every count is in the two files the command writes on each run, `data/reports/sources/sec/securities.csv` and `data/reports/sources/sec/filings.csv`.

The SEC is the first source and the only one so far (ADR 0038, ADR 0045).

## The SEC: yearly reports

The state on 2026-12-07, after the first full run, after the 22 decision rows of that day, and after the pages of the reports without tagged statements were saved (ADR 0046). Nothing was read into the database: the files are saved as the SEC served them, and the analysis of what they hold is the next part of the work (ADR 0045).

### In short

| What | Count |
|---|---|
| Securities of the universe | 1,089, in 1,078 companies |
| Securities found at the SEC | 580 |
| Companies found at the SEC | 577, under 588 of the SEC's numbers |
| Yearly reports filed under those numbers since 1 January 2016 | 6,109 |
| Saved with tagged statements | 5,718 |
| Saved with a data file that holds the cover page only | 108 |
| Saved without tagged data: the filing's folder holds none | 283 |
| Pages saved for those 391 reports without tagged statements | 2,605 |
| Failed, or not downloaded | 0 |
| Size of the 6,109 zips | 3.05 GB; the same files as served are 52.6 GB |

ADR 0040 expected about 567 companies. Code found 566, and the decision rows added 11.

### The runs

| Run | What happened |
|---|---|
| Trial, 2026-12-06 | The 44 quarterly indexes and the SEC's list of tickers were fetched, and OpenFIGI was asked about all 1,089 securities (109 requests). The filings of 20 companies were downloaded: 211 saved, one failed |
| Full run, 2026-12-07 | From 00:18 to 04:31, 4 hours 13 minutes. 5,714 filings saved. 34 failed: the SEC answered a file with a gateway error (HTTP 502 or 504) three times in a row |
| Second run, the same morning | The 34 were saved; none failed. It fetched the current quarter's index and the list of tickers and nothing else |
| Run after the decision rows, the same morning | The 150 filings under the 22 added numbers were saved in 8 minutes; none failed |
| Pages run, the same morning | From 09:00 to 09:47. The zips of the 391 reports without tagged statements were set aside, and the reports were fetched again with their pages (ADR 0046). 383 saved. 8 failed, again with a gateway error three times in a row |
| Run after it | The 8 were saved in a minute; none failed |

The tagged data took 40,430 requests to `www.sec.gov`: the listing of each filing's folder, and 34,321 tagged files. The pages run took about 3,900 more. The pace was five requests a second at most.

### How the securities were found

| How | Securities |
|---|---|
| By code: OpenFIGI's US ticker, then the SEC's list of tickers, then a yearly report under that number in the indexes | 569 |
| By a decision row alone | 11 |
| **Found** | **580** |

Eleven of the 569 have a second number from a decision row: the former number of the same company.

| Why a security was not found | Securities |
|---|---|
| OpenFIGI names a US ticker, and the SEC's list does not hold it | 398 |
| The ticker leads to a number, and no yearly report is filed under it | 106 |
| OpenFIGI names no US ticker | 5 |
| **Not found** | **509** |

By the country of the ISIN:

| Country | Found | Not found |
|---|---|---|
| United States | 426 | 2 |
| Canada | 46 | 25 |
| United Kingdom | 20 | 35 |
| Ireland | 17 | 2 |
| Netherlands | 14 | 16 |
| Japan | 9 | 142 |
| Switzerland | 7 | 32 |
| Israel | 6 | 2 |
| Australia | 4 | 31 |
| France | 4 | 39 |
| Germany | 2 | 43 |
| Sweden | 1 | 36 |
| Elsewhere | 24 | 104 |

The two US securities not found are Honeywell Aerospace and SpaceX. Each has a number and no yearly report yet; code finds them once they file.

The SEC's own name for each of the 566 numbers code found was compared with the company's stored name. All 566 are the same company. Two differ in wording: BRHC Holdings Ltd. is filed as Brookfield Renewable Corp, and NTT, Inc. as Nippon Telegraph & Telephone Corp.

### The decision rows

Code finds a company through the ticker of today. It cannot find a company whose ISIN OpenFIGI gives no US ticker, and it cannot find the number a company filed under before it re-registered. The author approved 22 rows of `src/pyvalue/sources/decisions/identifier.csv` on 2026-12-07. Each number was confirmed on the SEC's own company page, and each row states the reports the indexes list under it. A 23rd row was added on the author's word on 2026-12-24: Westar Energy's number `0000054507` for Evergy, whose first yearly report prints 2016 and 2017 for that predecessor and no balance sheet of 2016. Its 43 filings since 2016 were saved the same day, by a run for Evergy's two numbers alone.

Seven companies that file at the SEC and that code did not find:

| Company | The SEC's number | Yearly reports |
|---|---|---|
| Brookfield Corporation | `0001001085` | 14, 2016 to 2026 |
| argenx | `0001697862` | 9, 2018 to 2026 |
| Kenvue | `0001944048` | 3, 2024 to 2026 |
| ONEOK | `0001039684` | 11, 2016 to 2026 |
| Teva | `0000818686` | 11, 2016 to 2026 |
| Warner Bros. Discovery | `0001437107` | 11, 2016 to 2026 |
| ExxonMobil Holdings | `0000034088`, Exxon Mobil Corp | 11, 2016 to 2026 |

The ticker of ExxonMobil Holdings leads to the number of the new holding company, under which no yearly report is filed yet.

Eleven companies code found under their number of today, whose older reports are under a former number:

| Company | Former number | The SEC's name for it today | Yearly reports |
|---|---|---|---|
| Walt Disney | `0001001039` | TWDC Enterprises 18 Corp. | 3, 2016 to 2018 |
| Cigna | `0000701221` | Cigna Holding Co | 3, 2016 to 2018 |
| Broadcom | `0001649338` | Broadcom Pte. Ltd. | 2, 2016 to 2017 |
| STERIS | `0001624899` | STERIS Ltd | 3, 2016 to 2018 |
| Marvell | `0001058057` | MARVELL TECHNOLOGY GROUP LTD | 7, 2016 to 2021 |
| BlackRock | `0001364742` | BlackRock Finance, Inc. | 9, 2016 to 2024 |
| Bunge | `0001144519` | BUNGELTD | 8, 2016 to 2023 |
| Ferguson | `0001832433` | Ferguson (Jersey) Ltd | 3, 2021 to 2023 |
| Texas Pacific Land | `0000097517` | TEXAS PACIFIC LAND TRUST | 5, 2016 to 2020 |
| Apollo | `0001411494` | Apollo Asset Management, Inc. | 9, 2016 to 2023 |
| Dow | `0000029915` | DOW CHEMICAL CO /DE/ | 11, 2016 to 2026 |

Dow Chemical files its reports together with Dow Inc. since 2020. Those seven filings are saved twice, once under each number; the four before 2020 are its own.

Four companies that filed yearly reports at the SEC for some years and stopped:

| Company | The SEC's number | Yearly reports |
|---|---|---|
| BT Group | `0000756620` | 7, 2016 to 2020 |
| AltaGas | `0001695519` | 5, 2019 to 2023 |
| Sands China | `0001755281` | 3, 2019 to 2023 |
| ARC Resources | `0001029509` | 2, 2016 to 2017 |

Left out on purpose, because the older reports are those of a different business before a merger or a split: the former numbers behind Corteva, Linde, Baker Hughes, DuPont de Nemours, Evergy, Constellation Energy and Fox. Also left out: Hydro One Inc., which is a subsidiary and not the company, and NEC, Nidec, Nippon Steel and Tele2, with one or two old reports each.

The former numbers were found by searching the indexes for a like name, among the companies whose reports start late. A company that re-registered under an unlike name can have been missed.

### The filings by form

The three states are the three values of `status` in `filings.csv`: `saved`, `no_tagged_statements` and `no_tagged_data`.

| Form | Filings | With tagged statements | Cover page only | Without tagged data |
|---|---|---|---|---|
| 10-K | 4,721 | 4,714 | 1 | 6 |
| 10-K/A | 199 | 45 | 86 | 68 |
| 10-KT | 4 | 4 | 0 | 0 |
| 10-KT/A | 1 | 0 | 0 | 1 |
| 20-F | 720 | 615 | 1 | 104 |
| 20-F/A | 68 | 27 | 7 | 34 |
| 40-F | 374 | 308 | 9 | 57 |
| 40-F/A | 22 | 5 | 4 | 13 |
| **All** | **6,109** | **5,718** | **108** | **283** |

### The filings by the year they were filed

| Year | Filings | With tagged statements | Cover page only | Without tagged data |
|---|---|---|---|---|
| 2016 | 514 | 421 | 0 | 93 |
| 2017 | 517 | 426 | 0 | 91 |
| 2018 | 543 | 508 | 0 | 35 |
| 2019 | 542 | 512 | 0 | 30 |
| 2020 | 552 | 525 | 16 | 11 |
| 2021 | 561 | 540 | 11 | 10 |
| 2022 | 567 | 547 | 17 | 3 |
| 2023 | 577 | 560 | 16 | 1 |
| 2024 | 585 | 556 | 20 | 9 |
| 2025 | 578 | 564 | 14 | 0 |
| 2026 | 573 | 559 | 14 | 0 |

A data file with the cover page only appears from 2020 on: since then the SEC has the cover page of a yearly report tagged, so an amendment or a report whose statements are filed elsewhere carries tags for its cover and for nothing else (the SEC's rule as I know it, not something measured here).

### What a zip holds

Every zip holds its description (`manifest.json`) and the SEC's listing of the folder (`index.json`).

**A report with tagged statements** (5,718) holds one data file and these companion files, and no page:

| Tagged files in the zip | Filings |
|---|---|
| The data file, the schema and all four companion files | 5,583 |
| The data file and the schema only | 131 |
| All but the file of sums | 4 |

The 131 with the data file and the schema only are full reports whose company folds the companion files into the schema. Such a zip is 0.51 MB on average, 0.45 MB at the median, and 3.9 MB at most.

**A report without tagged statements** (391) holds its tagged files where it has any, and its pages (ADR 0046):

| In the 391 zips | Files |
|---|---|
| The SEC's page of the filing's documents, which states what each file is | 391, one per filing |
| Web pages the company filed | 2,596 |
| PDFs the company filed | 9 |
| Tagged files of the 108 reports with a cover page only | 541 |

- The 2,605 pages are 1.33 GB as served, and the 391 zips are 0.11 GB.
- Such a zip is 0.28 MB on average and 4.5 MB at most. The largest page is Royal Dutch Shell's report for 2016, 24 MB.
- No filing among the 391 is without a page.
- Images are not saved (ADR 0046). The saved listing names them.

### The 391 filings without tagged statements

No tagged statements does not mean no statements. The statements are in the filing as pages without tags, or in another filing the report points to. Since the pages run, the pages are saved, for an agent to read later.

**108 have a data file that holds the cover page and nothing else:** the company's name, its fiscal year, its shares.

| Kind | Reports |
|---|---|
| Amended reports | 97 |
| Original reports | 11: Canadian National 2021 to 2026, Descartes 2023 to 2025, GE HealthCare 2023, Genmab 2025 |

For the eleven the statements have to be found in another filing.

**283 have no tagged data at all.** The folder of each was looked at again in the saved listing: none holds a tagged file. They fall into three groups.

| Group | Filings | What it is |
|---|---|---|
| Amended reports | 116 of 290 | An amendment often adds a missing part or an exhibit, and no statements |
| Foreign companies' reports filed in 2016 and 2017 | 131 of 185 | Forms 20-F and 40-F of 67 companies. The SEC asked companies that report under international standards to tag their statements only from fiscal years ending on or after 15 December 2017 (the SEC's rule as I know it, not something measured here) |
| Other reports | 36 | See below |

The 36 other reports:

| Case | Reports |
|---|---|
| Foreign companies' reports for fiscal 2017, filed in 2018, still untagged | 18: Novartis, Novo Nordisk, Unilever, InterContinental Hotels, Rio Tinto (two companies, one filing), Sanofi, GSK, Anheuser-Busch InBev, Ericsson, Orange, Eni, Nebius, Diageo, BT Group, Canadian National, Alamos Gold, Brookfield Corporation |
| The statements are in another filing, year after year | Canadian National 2019 and 2020, Novo Nordisk 2019 to 2021, Genmab 2021 to 2024 |
| One year of a foreign company | Telus 2020, Nebius 2020 |
| A company's first yearly report after it was listed | Revolution Medicines 2020, Airbnb 2021, Grab 2021, Samsara 2022, Flutter 2024 |
| Older 10-K | Block 2016, HP Inc. 2017 |

Novo Nordisk's report filed in 2021 was opened to confirm the second case. It says that the financial statements "accompany this annual report in the form of our Annual Report 2020", which the company filed at the SEC on another form.

### How many years a company covers

Counted on reports that are not amendments and have tagged statements, by the year they were filed. A company with two numbers is counted once.

| Years with such a report, of the eleven from 2016 to 2026 | Companies |
|---|---|
| 11 | 399 |
| 10 | 19 |
| 9 | 57 |
| 8 | 29 |
| 5 to 7 | 40 |
| 1 to 4 | 30 |
| 0 | 3 |

- 410 companies have such a report in each of the ten years 2016 to 2025.
- 567 of the 577 filed a yearly report in 2025 or 2026. The ten that stopped: ARC Resources, MinebeaMitsumi and NTT (last report 2017), Kyocera (2018), BT Group (2020), AltaGas, Canon and Sands China (2023), ABB and Orange (2024).
- Three companies have no such report. MinebeaMitsumi and ARC Resources filed in 2016 and 2017 only, untagged. Canadian National files every year, and in no year are its statements tagged in the yearly form: untagged until 2018, in another filing since.
- 87 companies filed their first yearly report after mid-2017. Most were listed or spun off later. Some may have filed earlier under a former number that the name search did not find.

### Checks made on the saved files

| Check | Result |
|---|---|
| Every zip opens, and every file in it has the size and the checksum its description states | All 6,109 zips, 43,426 files |
| Every row of `filings.csv` has its zip, and every zip its row | Yes |
| The size of each tagged file against the size the SEC's listing states | Equal for all but one. For Allegion's report of 2025-02-18 the listing states six bytes more than the SEC serves; the file was fetched again and is the same |
| The size of each page against the size the SEC's listing states | The 9 PDFs and 41 web pages are equal. 2,555 web pages are 109 bytes longer than listed, each by the same script tag (see below) |
| A tagged file in a folder that was not saved | None. The only other `.xml` in the folders is the SEC's own summary of the rendered pages, `FilingSummary.xml` |
| Three filings fetched again whole after the first run: Apple 2016, Allegion 2025, an amended report of Canadian Pacific Kansas City 2026 | The same bytes, file by file |
| Three of the 391 fetched again whole after the pages run: Novo Nordisk 2021, Canadian National 2026, an amended report of eBay 2025 | The same bytes, file by file, pages included |
| The 5,718 zips of reports with tagged statements, before and after the pages run | Unchanged: the same files, the same day of download, the same size |
| The 391 zips fetched again, against the ones set aside | The same tagged files and the same listing; the pages are new |
| A report with tagged statements that has a page, or one without that has none | None |
| The database | Not written: last changed on 2026-12-06, before the first download |

### The script tag in the saved web pages

The SEC's site adds one line to a web page as it serves it: a script tag of 109 bytes, put just before the end of the page's body. It is not part of what the company filed.

| Measure | Result |
|---|---|
| Web pages with the tag | 2,555 of 2,596, once each |
| Web pages without it | 41. None has a page body: they are plain text under a `.htm` name |
| The tag itself | The same in every page, and the same when three filings were fetched again |
| Other script tags in the pages | None in any of the 2,596 |
| The SEC's page of the filing's documents | Has the tag too, in all 391 |
| Tagged files, PDFs, the folder listing | Never: their sizes are as listed |
| What the tag points at | A script on `www.sec.gov`: 708 KB of unreadable JavaScript on one line. It was fetched once to look at and was not run |

**What it is for.** By its form, and by the name `bmak` that appears in it 41 times, it is the script with which the network that delivers the SEC's site tells people's browsers from programs (Akamai's bot detection, as far as I know; the SEC does not document it). The site puts the tag into every web page with a page body, whoever asks. The download never runs a script, so it is not affected.

**The author's decision, 2026-12-07: "leave it."** The pages stay as the SEC served them, which is the rule for every saved file (ADR 0045), and the tag stays in the zips.

- Without the tag each page has exactly the size the SEC's listing states.
- The address inside the tag may change over time. The checksum of a saved web page therefore proves what was served on the day of the download, not byte for byte what was filed.

### What is open

- **What an agent is given.** The script tag is noise, not content, and can be told apart exactly. Whether code drops it when a page is prepared for an agent is decided with the form of the agents' work lists (ADR 0046). Until then nothing reads the pages.
- **Statements in another filing.** Canadian National, Novo Nordisk, Genmab and Descartes file a yearly form that refers to statements filed elsewhere. The saved pages say where. Finding those filings is looked at in the analysis.
- **Untagged foreign reports before 2018.** They are read from documents later, like every company without tagged data (ADR 0040).
- **Two sources for one European company.** 79 European companies are found at the SEC, and the SEC comes before the European store (ADR 0041). 44 of them file their statements there under international standards, 32 under US rules, and 3 changed from one to the other. Whether the two stores give the same figures for the same year is compared in the analysis.
- **Former numbers not found.** See the end of the section on the decision rows.

## The SEC: quarterly reports

The state on 2026-12-08, after the full run of the quarterly reports (ADR 0054) and the runs that saved what had failed. The forms are 10-Q and its amendment 10-Q/A, filed since 1 January 2016 under the 588 numbers the yearly reports are found under. Nothing was read into the database by the download.

### In short

| What | Count |
|---|---|
| Companies found at the SEC | 577, the same as for the yearly reports |
| Of them, companies with quarterly reports | 466: every company that files the yearly form 10-K, and no other |
| Quarterly reports filed under their numbers since 1 January 2016 | 14,356 |
| Saved with tagged statements | 14,326 |
| Saved with a data file that holds the cover page only | 14 |
| Saved without tagged data | 16 |
| Pages saved for those 30 reports without tagged statements | 146 |
| Failed, or not downloaded | 0 |
| Size of the 14,356 zips | 3.75 GB; the same files as served are 63.1 GB |

The other 111 companies file the yearly forms 20-F or 40-F. Their interim reports are furnished on form 6-K without tagged statements, and are not taken (ADR 0054).

ADR 0054 counted 14,355 quarterly reports in the indexes to 7 December 2026. The one more is Ross Stores' report filed on 7 December, which the current quarter's index listed when it was fetched again.

### The runs

| Run | What happened |
|---|---|
| Trial, 2026-12-07 | `--limit 3`: the 99 quarterly reports of Abbott Laboratories, IDEX and Monolithic Power Systems were saved in under four minutes, all with tagged statements |
| Full run, 2026-12-07 to 2026-12-08 | From 18:04 to 15:59 the next day, 21 hours 55 minutes. 14,014 reports saved. 242, of 185 companies, failed: the SEC answered one of their files with a gateway error three times in a row (HTTP 502 for 116, HTTP 504 for 126) |
| Second run, 2026-12-08 | Stopped before any request: the database was still at schema version 2, and the code needs version 3 since part 3's tables were added (ADR 0055). The database was brought to version 3 with `pyvalue db migrate`; the four statement tables it drops were empty |
| Third run | From 16:00 to 16:22. The 242 were saved, with Ross Stores' new report. One failed: Archer-Daniels-Midland's report of 31 July 2018, with a gateway time-out on its file of labels |
| Fourth run | The one was saved; none failed |

The pace was half the yearly run's. The first two hours saved about 1,000 reports an hour, as fast as the trial; from then on between 480 and 700 an hour, about 640 on average. ADR 0054 expected about 10 hours. What slowed it was not measured: the requests go one at a time, so a slow answer slows the run, and so do the waits of 5 and 60 seconds before a failed request is made again.

The quarterly reports took about 99,200 requests to `www.sec.gov`: 14,356 listings of a filing's folder, 84,709 tagged files, and for the 30 reports without tagged statements 30 pages of the filing's documents and 146 pages.

### The filings by form

| Form | Filings | With tagged statements | Cover page only | Without tagged data |
|---|---|---|---|---|
| 10-Q | 14,290 | 14,290 | 0 | 0 |
| 10-Q/A | 66 | 36 | 14 | 16 |
| **All** | **14,356** | **14,326** | **14** | **16** |

Every original quarterly report has tagged statements. The 30 without are all amendments.

### The filings by the year they were filed

| Year | Filings | With tagged statements | Cover page only | Without tagged data |
|---|---|---|---|---|
| 2016 | 1,198 | 1,192 | 0 | 6 |
| 2017 | 1,220 | 1,217 | 0 | 3 |
| 2018 | 1,229 | 1,226 | 0 | 3 |
| 2019 | 1,274 | 1,268 | 2 | 4 |
| 2020 | 1,289 | 1,285 | 4 | 0 |
| 2021 | 1,318 | 1,317 | 1 | 0 |
| 2022 | 1,338 | 1,338 | 0 | 0 |
| 2023 | 1,350 | 1,349 | 1 | 0 |
| 2024 | 1,366 | 1,364 | 2 | 0 |
| 2025 | 1,394 | 1,391 | 3 | 0 |
| 2026 | 1,380 | 1,379 | 1 | 0 |

### What a zip holds

**A report with tagged statements** (14,326) holds one data file and these companion files, and no page:

| Tagged files in the zip | Filings |
|---|---|
| The data file, the schema and all four companion files | 13,996 |
| The data file and the schema only | 330 |

Such a zip is 0.26 MB on average, 0.23 MB at the median, and 1.8 MB at most: half the size of a yearly report's.

**A report without tagged statements** (30) holds the SEC's page of the filing's documents, the web pages the company filed (146 in all, no PDF), and, for the 14 with a cover page only, their 73 tagged files.

### The 30 amendments without tagged statements

| Kind | Reports |
|---|---|
| A data file with the cover page only, filed 2019 to 2026 | 14: AST SpaceMobile 2025, Coca-Cola 2024, Duke Energy 2020, Expedia 2020, Fair Isaac 2023, Genuine Parts 2019, Hershey 2025 (two), Honeywell 2026, II-VI 2021, Starbucks 2024, Steel Dynamics 2020, T-Mobile US 2020, Zoetis 2019 |
| No tagged data, filed 2016 to 2019 | 16: Arista Networks 2016 (two), Carnival 2016, Deere 2018, EQT 2016, Fastenal 2017, Fidelity National Information Services 2016, Genuine Parts 2019, Incyte 2017, MercadoLibre 2018, Micron 2016, Natera 2018 and 2019, Take-Two 2017, Vistra 2019 (two) |

As with the yearly amendments, an amendment often adds an exhibit or a missing part and no statements. Their pages are saved for an agent to read later (ADR 0046).

### How many quarterly reports a company files in a year

A company files three quarterly reports a year, and its yearly report for the fourth quarter. Counted on original reports by the year they were filed, from 2016 to 2025:

| Quarterly reports in the year | Company years |
|---|---|
| 3 | 4,254 |
| 1 or 2 | 37, mostly a company's first year of them: after a listing, a spin-off or a merger, or after it moved from the foreign forms to 10-K, as NXP in 2019 and Atlassian in 2022 |
| 4 to 6 | 19 |

The years with more than three:

- **Two numbers, one company.** Dow Inc. and The Dow Chemical Company file one report together since 2019, saved under both numbers (six a year). Apollo's former number and its current one each filed a report in 2022 and 2023; of two reports filed the same day the one under the current number is the newer (ADR 0055).
- **Late reports filed together.** Trimble filed three on 16 January 2025 and none in 2024; Super Micro Computer two on 25 February 2025; Marvell two on 21 July 2016.
- **A fiscal quarter that ends near the turn of the year.** Its report is filed early in one year and late in the next, as for Micron, Nike, Darden, Global Payments and FTAI Aviation.

### Checks made on the saved files

| Check | Result |
|---|---|
| Every zip opens, and every file in it has the size and the checksum its description states | All 14,356 quarterly zips, 99,241 files; and the 6,109 yearly zips again, checked in the same run |
| Every row of `filings.csv` has its zip, and every zip its row | Yes: 20,465 rows and 20,465 zips |
| The 10-Q and 10-Q/A rows of the saved indexes, under the 588 numbers, filed since 1 January 2016, counted apart from the download's code | 14,356: the same filings as `filings.csv`, none more and none fewer |
| The 6,109 zips of the yearly reports | Unchanged: none was written after the morning of 2026-12-07 |
| A report with tagged statements that has a page, or one without that has none | None |
| The database | Not written by the download. Migrated to schema version 3 on 2026-12-08, before the second run |

## The SEC: the pages of the proof of concept's companies

The state on 2026-12-18, after the reports of the seven companies of the proof of concept (ADR 0068) were fetched again with the pages a person reads (ADR 0069): Nvidia, Adobe, Microsoft, Apple, AT&T, Caterpillar and Broadridge. No other company's saved report was fetched again or changed, and nothing was read into the database.

### In short

| What | Count |
|---|---|
| Reports of the seven companies fetched again | 308: 77 of form 10-K, 230 of form 10-Q, one 10-Q/A. All have tagged statements |
| Pages saved for them | 2,104: 2,037 web pages and 67 PDFs |
| The SEC's page of a filing's documents | 308, one in each zip |
| Size of the pages | 1.18 GB as served, 115 MB in the zips |
| Size of the 308 zips | 212 MB, where they were 95 MB; the same files as served are 2.95 GB |
| Files in the 308 zips | 4,828: a description and a listing each, 1,800 tagged files, 308 pages of documents, 2,104 pages |
| Failed, or not downloaded | 0 |

| Company | Reports | Pages | Of them PDFs | Pages as served | Zips before | Zips now |
|---|---|---|---|---|---|---|
| Nvidia | 43 | 270 | 0 | 79 MB | 9.7 MB | 16.0 MB |
| Adobe | 44 | 324 | 44 | 160 MB | 11.9 MB | 45.9 MB |
| Microsoft | 44 | 315 | 0 | 237 MB | 13.4 MB | 23.6 MB |
| Apple | 44 | 241 | 0 | 73 MB | 9.4 MB | 14.7 MB |
| AT&T | 45 | 331 | 0 | 181 MB | 16.2 MB | 28.3 MB |
| Caterpillar | 44 | 310 | 23 | 340 MB | 23.5 MB | 64.2 MB |
| Broadridge | 44 | 313 | 0 | 106 MB | 10.9 MB | 19.0 MB |
| **All** | **308** | **2,104** | **67** | **1.18 GB** | **95.1 MB** | **211.8 MB** |

A report has between 4 and 16 pages: the report itself and its exhibits. In the zip the web pages take a seventeenth of their size (1,049 MB as served, 62 MB), and the PDFs two fifths (128 MB, 54 MB), which is why Adobe's and Caterpillar's zips grew most. Both file a report a second time as a PDF: Adobe every one of its 44, 48 MB in all, and Caterpillar 23 of its reports until 2021, 80 MB.

### The runs

| Run | What happened |
|---|---|
| Before | The seven companies' 308 zips were moved out of `data/sources/` to a folder beside it. The trial's check and score were written to a scratch folder, plain and with the rows of the run `claude-opus-5-5` |
| First run, 16:19 to 16:28 | The ordinary command. It saved 65 of the 308 (Caterpillar's 44 and 21 of Apple's), and six reports other companies had filed since 2026-12-08: Applied Materials, Kroger, HEICO, Nordson, General Mills and Deere. The author did not want anything of the other companies fetched, and the run was stopped. The six are whole zips of tagged data and stay |
| Second run, 16:30 to 17:08 | `--poc-only`, the flag added for it (ADR 0069). 238 saved: 237 of the 308, and a quarterly report Nvidia filed on 2026-12-09. 6 failed: the SEC answered one of their files with a gateway error three times in a row (HTTP 502 for three, HTTP 504 for three) |
| Third run, 17:10 to 17:11 | `--poc-only`. The 6 were saved; none failed |

The 308 took about 4,500 requests to `www.sec.gov`: 308 listings, 1,800 tagged files, 308 pages of documents and 2,104 pages. The pace was a little over six reports a minute.

17 reports that other companies filed between 2026-12-08 and 2026-12-17 (ten of form 10-Q, six of form 10-K, one 40-F) are listed in `filings.csv` as `not_downloaded`. A run without `--poc-only` fetches them.

### Checks made on the saved files

| Check | Result |
|---|---|
| All 308 are back, each `saved` in `filings.csv` | Yes |
| Every tagged file against the copy set aside: name, kind, size, checksum, order | The same for all 1,800 |
| Every file in the 308 zips has the size and the checksum its description states | All 4,520 files the descriptions list |
| The pages in each zip against the pages the rule chooses from the listing saved on 2026-12-07 | The same names in the same order, in all 308 |
| An image among the pages | None: 2,037 names end `.htm`, 67 `.pdf` |
| Each description is of layout 2 and says the statements are tagged | All 308 |
| The size of each page against the size the SEC's listing states | The 67 PDFs are equal. Each of the 2,037 web pages is 119 bytes longer than listed (see below) |
| The trial's check and score on the 308 fetched again, against the state before: `figures.csv`, `years.csv`, `problems.csv`, `scorecard.csv` and `score.csv`, plain and with the rows of the run `claude-opus-5-5` | Byte for byte the same, all ten files |
| A saved report of another company fetched again or written | None of the 20,157 |
| The database | Not written |

When the checks held, the 308 copies set aside were deleted.

### What the run found

- **The script tag is now 119 bytes.** On 2026-12-07 the SEC's site added a script tag of 109 bytes to each web page it served; on 2026-12-18 the tag has 119. It is one tag in each of the 2,037 web pages and in each of the 308 pages of documents, none in a PDF. The record of 2026-12-07 said the address inside the tag may change, and it has. A saved web page is therefore the filed page plus that one line, and a page saved on another day can differ from it in that line.
- **The SEC lists two more files in a folder.** 307 of the 308 listings name two files they did not name on 2026-12-07: `<filing number>-index.json` and `<filing number>.zip`. Both are the SEC's own, neither is a page a company filed, and the download takes neither. No name was taken away, and the tagged files and the pages are the same. The saved listing is the new one.
- **The statements are not always in the main document.** AT&T's four yearly reports filed from 2016 to 2019 have theirs in exhibit 13, a page of 2.4 to 3.5 MB, beside a main document of about 0.3 MB.
- **Nvidia's quarterly report filed on 2026-12-09** is new since the last download: the quarter that ended on 2026-10-25. With it the trial's newest period moves on, and the two rows of the answer key for Nvidia's trailing twelve months to 2026-07-26 (revenue and capital expenditure) are marked `absent` where they were `right`, both for the plain load and with the rows of the run `claude-opus-5-5`. Nothing else of `score.csv`, `problems.csv` or `scorecard.csv` changes. The author decided the same day that the trial reads it ("trial can read latest nvidia reports it is fine"), so the trial now reads 309 reports. The two rows were read again in the pages: the year from the yearly report filed on 2026-02-25, the two nine months from the new report.

  | Figure, twelve months to 2026-10-25 | The year | Less nine months to 2025-10-26 | Plus nine months to 2026-10-25 | Answer |
  |---|---|---|---|---|
  | Revenue | 215,938 | 147,811 | 293,681 | 361,808 |
  | Purchases related to property and equipment and intangible assets | 6,042 | 4,758 | 8,856 | 10,140 |

  In millions of US dollars. The plain load makes the same two amounts. With the two rows read again, every state scores as it did on the 308 reports: the plain load 11 right, 7 wrong and 18 absent, and each of the five runs saved under `data/poc/runs/` 31 right. No model was asked: each run's saved rows were applied.

### What is open

- **Whether the trial is pinned to the reports it was scored on.** It reads whatever is saved, so a new report of one of the seven moves its newest period, as Nvidia's did. The agent's cases for Nvidia may be asked again by the next `pyvalue poc fix`; they cost between USD 0.01 and USD 0.27 in the five runs so far.
- **Who reads the pages.** Since 2026-12-18 a reader in `pyvalue.sources` gives a saved page as lines of text (ADR 0070); see below.
- **The pages of the other companies.** Not asked for then. Every US company's were saved on 2026-12-22 (ADR 0088); see the last section.

### The pages as text, read on 2026-12-18

The reader of ADR 0070 was tried on the saved pages the same day. No request was made.

| Measure | Result |
|---|---|
| The pages of the 309 reports the trial reads, by what the SEC's page of documents says they are | 2,109 in all, five of them of Nvidia's report of 2026-12-09. The report itself as a web page, 309, one for each report; the report a second time as a PDF, 67; exhibit 13, the annual report, 4 (AT&T's yearly reports filed from 2016 to 2019); certifications (exhibits 31 and 32), 1,103; contracts (exhibit 10), 329; other exhibits, 297 |
| Text of a report's web page | Between 56,000 and 532,000 characters |
| A web page read into lines | 0.02 to 0.34 seconds; 2,000 to 3,000 lines for a yearly report |
| Reports whose web page carries its tags | None of those filed in 2016 to 2018; 15 of 29 filed in 2019; all 28 a year since 2020 |
| Tags and breakdowns read from a page against the data file of the same report | 42 reports, the six newest of each company: 48,159 of 48,172 tagged amounts name a tag and breakdown the data file states. The other 13 are amounts in another currency, which the reader of a data file leaves out |
| The 67 PDFs read with `pypdf` 7.4.1 | All open; 0.3 to 4.2 seconds each, 51 to 240 pages |
| PDFs whose text is the report's | 48: every PDF of Caterpillar (23) and Adobe's filed until January 2022 (25). In each, every number of the web page is found in the PDF's text |
| PDFs whose text is noise | 19: every PDF Adobe filed from 2022-03-30 on. They are made by another program than the earlier ones, and their fonts carry no map from a drawn shape to a character. The reader refuses them and says so; the same reports are saved as web pages |

Reading a PDF of the second kind would need the page to be read as an image. That is not built, and nothing is lost by it for these companies: no statement is in a PDF only.

## The SEC: the pages of the 30 companies added to the trial

The state on 2026-12-20, after the reports of the 30 US companies the trial was widened to (ADR 0077) were fetched again with their pages, as the seven's were on 2026-12-18 (ADR 0069). No other company's saved report was fetched again or changed, and nothing was read into the database.

### In short

| What | Count |
|---|---|
| Reports of the 30 fetched again | 1,247: 310 of form 10-K, 3 of form 10-K/A, 933 of form 10-Q, one 10-Q/A. All have tagged statements |
| A report saved for the first time | 1: Costco's 10-Q filed on 2026-12-16, for the quarter to 2026-11-22. It was `not_downloaded` before |
| Pages saved for the 1,248 | 9,873: 9,829 web pages and 44 PDFs |
| The SEC's page of a filing's documents | 1,248, one in each zip |
| Size of the pages | 4.70 GB as served |
| Size of the 1,247 zips | 896 MB, where they were 401 MB |
| Files in the 1,248 zips | 20,873: a description, a listing and a page of documents each, 7,256 tagged files, 9,873 pages |
| Reports without tagged statements | 27, kept as they were: their pages were saved on 2026-12-07 (ADR 0046) |
| Failed, or not downloaded | 0 of the 37 companies |

| Company | Reports | Pages | Of them PDFs | Pages as served | Zips before | Zips now |
|---|---|---|---|---|---|---|
| Abbott | 44 | 301 | 0 | 103 MB | 9.9 MB | 17.4 MB |
| Boeing | 44 | 392 | 0 | 129 MB | 16.6 MB | 26.4 MB |
| Omnicom | 44 | 231 | 0 | 76 MB | 8.4 MB | 13.9 MB |
| HEICO | 44 | 273 | 0 | 85 MB | 11.6 MB | 17.6 MB |
| Lowe's | 44 | 371 | 0 | 84 MB | 8.7 MB | 14.8 MB |
| Northern Trust | 44 | 275 | 0 | 286 MB | 28.4 MB | 44.6 MB |
| Chevron | 45 | 375 | 0 | 142 MB | 13.8 MB | 22.9 MB |
| West Pharmaceutical | 44 | 280 | 0 | 91 MB | 11.8 MB | 18.2 MB |
| Church & Dwight | 44 | 285 | 0 | 149 MB | 9.3 MB | 16.8 MB |
| Williams-Sonoma | 44 | 290 | 0 | 53 MB | 6.0 MB | 11.0 MB |
| Altria | 44 | 424 | 0 | 147 MB | 18.1 MB | 29.1 MB |
| Fastenal | 44 | 188 | 0 | 61 MB | 5.8 MB | 10.3 MB |
| PTC | 44 | 247 | 0 | 156 MB | 11.7 MB | 19.6 MB |
| Incyte | 44 | 298 | 0 | 125 MB | 11.0 MB | 21.9 MB |
| Costco | 43, and the new one | 191, and 5 | 0 | 56 MB | 7.0 MB | 11.2 MB |
| Darden | 44 | 325 | 0 | 90 MB | 10.9 MB | 17.3 MB |
| Rockwell Automation | 44 | 315 | 0 | 96 MB | 11.2 MB | 17.5 MB |
| F5 | 44 | 213 | 0 | 68 MB | 8.9 MB | 14.2 MB |
| Lennox | 44 | 254 | 0 | 98 MB | 12.9 MB | 19.5 MB |
| Edwards Lifesciences | 44 | 249 | 0 | 99 MB | 14.1 MB | 20.9 MB |
| Zimmer Biomet | 44 | 312 | 4 | 202 MB | 12.3 MB | 22.6 MB |
| Ares | 44 | 260 | 0 | 332 MB | 23.0 MB | 40.9 MB |
| Duke Energy | 45 | 1,661 | 0 | 516 MB | 42.8 MB | 70.2 MB |
| Blackstone | 44 | 425 | 27 | 379 MB | 16.6 MB | 73.8 MB |
| Warner Bros. Discovery | 43 | 383 | 0 | 193 MB | 21.0 MB | 33.8 MB |
| Carlyle | 45 | 412 | 13 | 610 MB | 28.0 MB | 230.5 MB |
| Burlington | 44 | 303 | 0 | 149 MB | 9.1 MB | 16.9 MB |
| Toast | 21 | 135 | 0 | 42 MB | 4.6 MB | 8.4 MB |
| Reddit | 11 | 60 | 0 | 20 MB | 2.0 MB | 3.9 MB |
| Rocket Lab | 26 | 140 | 0 | 62 MB | 5.8 MB | 10.0 MB |
| **All** | **1,247** | **9,868** | **44** | **4.70 GB** | **401 MB** | **896 MB** |

A report has between 3 and 53 pages; Duke Energy's are the most, because it files one report for itself and its subsidiaries, each subsidiary with its own certifications. By what the SEC's page of documents says they are: the report itself as a web page, 1,248; the report a second time as a PDF, 44; exhibit 13, 7; certifications (exhibits 31 and 32), 5,738; contracts (exhibit 10), 1,334; other exhibits, 1,502. Carlyle's zips grew most: 13 of its reports are filed a second time as a PDF of up to 63 MB.

### The runs

| Run | What happened |
|---|---|
| Before | The plain state of the 30 was written to a scratch folder (`figures.csv`, `years.csv`, `problems.csv`, `scorecard.csv`). The 1,247 zips of the 30 that held no page were moved out of `data/sources/` to a folder beside it (385 MB) |
| First run, 21:05 to 23:41 | `--poc-only`. 1,228 saved, Costco's new report among them. 20 failed: the SEC answered one of their files with a gateway error three times in a row (HTTP 502 for five, HTTP 504 for fifteen) |
| Second run, 23:42 to 23:44 | `--poc-only`. The 20 were saved; none failed |

The 1,248 took about 19,600 requests to `www.sec.gov`: 1,248 listings, 7,256 tagged files, 1,248 pages of documents and 9,873 pages. The pace was a little under eight reports a minute.

None of the seven filed a report since 2026-12-18, so the answer key needs no row read again. 18 reports that other companies filed between 2026-12-08 and 2026-12-18 are listed in `filings.csv` as `not_downloaded`; a run without `--poc-only` fetches them.

### Checks made on the saved files

| Check | Result |
|---|---|
| All 1,247 are back, each `saved` in `filings.csv` | Yes |
| Every tagged file against the copy set aside: name, kind, size, checksum, order | The same for all 1,247 |
| Every file in the zips has the size and the checksum its description states | All 19,612 of the 1,247 |
| The filer, filing, form and day of each description against the copy set aside | The same for all 1,247 |
| An image among the pages | None: 9,824 names end `.htm`, 44 `.pdf` |
| Each description is of layout 2 and says the statements are tagged | All 1,247 |
| The size of each page against the size the SEC's listing states | The 44 PDFs are equal. Each of the 9,829 web pages is 115 bytes longer than listed: the SEC's script tag, now of 115 bytes (119 on 2026-12-18) |
| The plain state of the 30 against the state before | `problems.csv` and `scorecard.csv` byte for byte the same: 122 cases, 240 of 390 gates. `figures.csv` and `years.csv` differ in Costco only: the new report adds 26 quarterly rows and moves Costco's newest period from 2026-08-30 to 2026-11-22, and 28 rows it states again with the same amount now name it as their report |
| A saved report of another company fetched again or written | None |
| The database | Not written |

When the checks held, the 1,247 copies set aside were deleted.

### The PDFs as text

| Company | PDFs | Read |
|---|---|---|
| Zimmer Biomet | 4, quarterly reports of 2016 and 2017 | All four, 2,000 to 2,500 lines each |
| Blackstone | 27, every report from 2020 to 2026 | All 27, 4,600 to 34,000 lines each |
| Carlyle | 13, every report from 2023 to 2026 | 11. One, the quarterly report to 2025-09-30, is refused as noise, like Adobe's since 2022. One, the quarterly report to 2023-09-30 (63 MB), gives no line at all: its pages carry no text, only drawn shapes |

Every one of the 44 reports is also filed as a web page, so no statement is in a PDF only. A PDF that gives no line is not refused; the page tools look in a report's web page where it has one, and read a PDF only when it is named.

## The SEC: the pages of every US company

The state on 2026-12-22, after the first runs under ADR 0088: every 10-K, 10-KT and 10-Q of a US company, amended or not, has its pages, and a report saved before got its pages alone. A US company is one whose every ISIN begins with `US`. Nothing was read into the database.

### In short

| What | Count |
|---|---|
| US companies | 407, under 415 of the SEC's numbers |
| Their reports saved | 17,142: 4,205 of form 10-K, 158 of 10-K/A, 4 of 10-KT, one 10-KT/A, 12,712 of 10-Q, 62 of 10-Q/A. 31 of them are the same filing under Dow Inc.'s and Dow Chemical's numbers |
| Of them with their pages | All 17,142 |
| Pages of the 17,142 | 129,559, of them 313 PDFs; 56.0 GB as served |
| Reports saved before that were given their pages | 15,457: 116,962 pages, and the SEC's page of documents for each |
| Reports saved for the first time | 19, of any company: those listed as `not_downloaded` since 2026-12-08 |
| All zips of the SEC | 20,492: 11.4 GB, where they were 7.4 GB; the same files as served are 172 GB |
| Failed, or not downloaded | 0 |

A report has between 1 and 120 pages; Exelon's yearly report filed in 2017 has the most.

### The runs

All on 2026-12-22, eight filings side by side at eight requests a second at most.

| Run | Given their pages | Saved for the first time | Failed |
|---|---|---|---|
| 13:47 to 13:53, `--limit 10` | 308 | 0 | 2 |
| 13:53 to 18:44, the full run | 15,013 | 19 | 136 |
| 18:44 to 18:50 | 129 | 0 | 7 |
| 18:50 to 18:52 | 4 | 0 | 3 |
| 18:52 to 18:54 | 2 | 0 | 1 |
| 18:55, less than a minute | 1 | 0 | 0 |

The full run made 52 reports a minute; the runs before ADR 0088 made a little under eight, and fetched each report whole. Of its 136 failures, 135 were a gateway error of the SEC's server, three times in a row for one file (HTTP 504 for 82, HTTP 502 for 53), and one was a name that could not be looked up. The last report, Arista's 10-Q filed on 2021-08-03, failed in four runs on the same file and was saved by the last.

### Checks made on the saved files

The 20,473 zips saved before were copied first, and every one was compared with its copy after the last run.

| Check | Result |
|---|---|
| Zips that were given pages: the description, and the size and checksum (CRC) of every file they had | The same in all 15,457; whatever is new is a page |
| All other zips | Byte for byte the same, all 5,016 |
| The 15,476 zips written on the day, read whole: every file against the SHA-256 its description states | None broken |
| A US company's report without pages | None |
| A half-written file left behind | None |
| The database | Not written |

### What is open

- **The 45 companies that file a 10-K under an ISIN of another country**, Accenture, Aon and CRH among them. Their pages are saved only for a report without tagged statements (ADR 0088).
