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

Code finds a company through the ticker of today. It cannot find a company whose ISIN OpenFIGI gives no US ticker, and it cannot find the number a company filed under before it re-registered. The author approved 22 rows of `src/pyvalue/sources/decisions/identifier.csv` on 2026-12-07. Each number was confirmed on the SEC's own company page, and each row states the reports the indexes list under it.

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
