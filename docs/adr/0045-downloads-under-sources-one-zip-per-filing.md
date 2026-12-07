# ADR 0045: Downloads are kept under `data/sources/`, one zip per filing, and the SEC is the first source saved

- Status: Accepted. Built on 2026-12-06: the two folders moved in commit `2548c73`, and the download with its command in the commit after it. The files were downloaded on 2026-12-07: 6,109 yearly reports of 577 companies, 2.94 GB, of which 150 reports of 22 numbers come from the decision rows the author approved that day. What the download found is recorded in [`docs/sources.md`](../sources.md). Changed in one point by ADR 0046: for a filing without tagged statements the pages are saved too; with them the 6,109 zips are 3.05 GB. Widened by ADR 0054 on 2026-12-07: the quarterly reports (10-Q and 10-Q/A) filed since 1 January 2016 are downloaded too, and saved the same way.
- Date: 2026-12-06
- Settles: three points ADR 0041 left to the first adapter: how saved files are named, what the download saves about each file, and which of the SEC's services lists a company's filings. It also settles how step 5 of ADR 0038 is cut into parts.
- Differs from ADR 0041 in two points, both about where a fact is kept and neither about a table: what the download knows about a file is kept inside the zip, not beside the file; and the period a report covers is read from the file by the load, not saved by the download.
- Replaces the two folder names of ADR 0009 and ADR 0021: `data/sec/` and `data/universe/`.

## Decision

On 2026-12-06 the author decided how the first source is started, and approved the plan of the download.

| # | Decision | The author's words |
|---|---|---|
| 1 | Step 5 of ADR 0038 is done in three parts: save the filings as they are, analyse them, then write the rules and the reports the agents work from | "Should we first focus on saving the SEC payloads as is before we analyse the data and see whether we can come up with deterministic rules" |
| 2 | A company's filings are listed from the SEC's quarterly index on `www.sec.gov`. No request goes to a second SEC server | "quarterly index is fine" |
| 3 | The saved payloads are compressed | "I want the payloads compressed" |
| 4 | The folders under `data/` are designed as a whole, not grown file by file | "Think of elegant folder architecture" |

Approved with the plan of the download:

| # | Decision |
|---|---|
| 5 | `data/` has two halves: `sources/` for everything downloaded, and `reports/` for what a run writes for a person to read |
| 6 | Everything saved for one filing is one ordinary zip, named by the source's own numbers, with a description of itself inside |
| 7 | Of a filing's folder, the tagged data is kept: the data file, the company's schema and the four companion files. Nothing else |
| 8 | A company is found at the SEC by its US ticker, and counts only when it files a yearly report. A decisions file adds what code cannot find |
| 9 | Yearly reports filed since 1 January 2016 are downloaded, amended ones included |
| 10 | The download writes no table. Part 3 builds the load |

## The folders

```
data/
├── pyvalue.db                            the database: rebuilt from the rest
├── sources/                              everything downloaded, as it was served
│   ├── sec/
│   │   ├── funds/
│   │   │   └── URTH_0001004726-26-010092.xml      the fund's holdings filing
│   │   ├── lists/
│   │   │   ├── company_tickers.json.gz            the SEC's list of tickers and company numbers
│   │   │   └── full-index/
│   │   │       ├── 2016-QTR1.gz                   every filing of one quarter
│   │   │       └── ...
│   │   └── filings/
│   │       └── 0000320193/                        one folder per company: the SEC's number for it
│   │           ├── 0000320193-26-000026.zip       one file per filing: the SEC's number for it
│   │           └── ...
│   └── openfigi/
│       └── tickers/US/
│           └── US0378331005.json.gz               one saved answer per security
└── reports/                              what a run writes for a person to read
    ├── universe/                         lines not loaded, cases for an agent
    └── sources/sec/
        ├── securities.csv                one row per security: how it was found at the SEC
        └── filings.csv                   one row per yearly filing: saved, without tagged data, or failed
```

| Rule | What it means |
|---|---|
| Two halves | `sources/` holds what cost a request. `reports/` and the database are made again by a run. So a backup is `sources/` and nothing else, until the agents' saved answers get a folder of their own (ADR 0038) |
| Who served it comes first | Below `sources/`, the first folder is the place a file came from. A later source gets its own folder with the same shape: `lists/` for what the source says about who files what, and `filings/` |
| The source's own names | A company's folder is the source's identifier for the company, and a file is the source's number for the filing. No id of the database appears in a path: those change on every rebuild (ADR 0041) |
| One filing, one file | Everything saved for a filing is inside one zip. No second file stands beside it that could go missing or out of step |
| Compressed, and still openable | A filing is an ordinary zip. A list is kept byte for byte where the source serves it compressed, and gzipped where it does not |

The SEC's number for a company is written with ten digits, `0000320193`, and its number for a filing with its dashes, `0000320193-26-000026`. These are the values `company_source.source_identifier` and `document.source_document_id` will hold (ADR 0041).

Two folders that existed move into the tree: the fund's filing from `data/sec/` to `data/sources/sec/funds/`, and the universe load's output from `data/universe/` to `data/reports/universe/`. The fund's filing stays an uncompressed file of 1.3 MB: compressing it would change how the universe load reads and checks it, for nothing.

## The zip of one filing

| Inside | What it is |
|---|---|
| `manifest.json` | What the download knows: the format's number, the source, the company's number, the filing's number, the form, the day filed, the day fetched, the address of the folder, and for each file its name, its kind, its size and the SHA-256 checksum of its bytes as served |
| `index.json` | The SEC's own listing of the filing's folder |
| The tagged files | Under the SEC's own names |

Rules:

| Topic | Rule |
|---|---|
| A filing without tagged data | It still gets its zip, with the first two entries only. A second run does not ask for it again, and the gap is on record |
| Whole or absent | The zip is built in memory and saved through `pyvalue.saved_file`, so a file with the final name is always complete |
| The checksum | Taken of each file's bytes as the SEC served them, never of the zip. The zip's own bytes depend on the version of the compression library |
| The same input, the same zip | Files are written in a fixed order with a fixed date, so two builds on one machine are byte for byte the same |
| The listing is kept | A later change of the rule below can be judged without a request: the listing says what else the folder held |

### Which files of a folder are kept

A filing's folder holds 11 to 584 files. The tagged data is at most a handful of them.

| File | Recognised by | What it is |
|---|---|---|
| The data file | A name ending `_htm.xml`. Where a folder has none, an `.xml` file named like a schema: `aapl-20160924.xml` beside `aapl-20160924.xsd` | Every tagged figure of the report, with its period, its unit and its rounding |
| The schema | A name ending `.xsd` | The company's own tags |
| Four companion files | Names ending `_cal.xml`, `_def.xml`, `_lab.xml`, `_pre.xml` | Which lines add up to which total; the breakdowns; the printed label of each tag; which statement a line is on, and in what order |

- A name is compared in lower case, and is taken only when it is made of letters, digits, dots, dashes and underscores.
- Each file is checked after it is fetched: its first element has to be what its kind promises. A page of text under the name of a data file fails the filing, and nothing is saved for it.
- Images, exhibits, the rendered pages, the spreadsheet and the SEC's own zip are not kept.

The page a person reads is not saved either. It can be fetched later under the same filing number, when an agent needs a page.

## How a company is found at the SEC

```mermaid
flowchart TD
    db["The universe<br/>securities, from the database"]
    figi["OpenFIGI<br/>ISIN to US ticker"]
    tickers["The SEC's ticker list<br/>ticker to company number"]
    index["The SEC's quarterly indexes<br/>2016 to today"]
    decisions["Decisions file<br/>what code cannot find"]
    found["Companies that file<br/>a yearly report"]
    filings["Their yearly filings"]
    zip["One zip per filing"]

    db --> figi --> tickers --> found
    index --> found
    decisions --> found
    found --> filings
    index --> filings
    filings --> zip
```

| Step | Rule |
|---|---|
| Ticker | OpenFIGI is asked for each security's US ticker, ten securities a request. An answer is saved per security and asked for once. OpenFIGI is sent ISINs and nothing else: no contact line, no key |
| Company number | The ticker is looked up in the SEC's list of tickers, which is fetched fresh on every run. OpenFIGI writes a class of share as `BRK/B` and the SEC as `BRK-B`; the two are read as one |
| Does it file there | A number counts only when the indexes show a yearly form for it. A foreign company can have a US ticker and a number and file no yearly report (ADR 0041) |
| What code cannot find | A row of `src/pyvalue/sources/decisions/identifier.csv`: the security, the company, the source, the identifier, the day, the evidence. A row adds an identifier and never takes one away |
| A company with two numbers | Its numbers are the one code finds, if that one shows a yearly form, and every decision row's. A company that re-registered under a new holding company keeps its older reports under the former number, so it needs one row |
| Which forms | 10-K, 10-KT, 20-F and 40-F, and the amended form of each |
| Since when | Filed on or after 1 January 2016 |

A ticker that changed is repaired by a decision row, or by deleting the security's saved answer so that it is asked again.

### The quarterly index

| Topic | Rule |
|---|---|
| The file | `https://www.sec.gov/Archives/edgar/full-index/<year>/QTR<n>/master.gz`: every filing made in one quarter, with the company's number and name, the form, the day filed and where the filing is kept |
| Kept as | The bytes the SEC served, under `lists/full-index/<year>-QTR<n>.gz` |
| When a saved one is final | When its own header states the last day of its quarter as the day of its last data. Until then it is fetched again on every run. No clock is read for this |
| The newest quarter | May not be served yet in its first days. That is no error |
| A row | Read by one pattern that names the forms exactly, so a notice of a late filing ("NT 10-K") never counts, and a company name with a bar in it does not break the row |

### Pace and failures

| Topic | Rule |
|---|---|
| Pace | At most five requests a second to the SEC, which allows ten, and one every 2.6 seconds to OpenFIGI |
| A failed request | Tried again twice, after a wait. An address the source says it does not have is not asked again |
| A filing that still fails | Counted and listed in `filings.csv`, and the run goes on. The next run tries it again |
| Ten failed filings in a row | The run stops, writes its reports and ends as failed. A client the SEC has blocked must not keep asking |
| A failure while the lists are read | Stops the run. Without the lists nothing can be decided |
| The contact string | Goes to `www.sec.gov` and nowhere else, through one shared function, and into no message (ADR 0009) |

## The command

`pyvalue sources download` does all of it and can be run again at any time: it fetches what is missing. `--limit N` keeps the filings to N companies spread evenly over those found, for a trial run. It shows two progress bars, one after the other: the first for the lists and the tickers, the second for the filings, whose number is known only when the lists are in. It prints its counts once.

## Why

- **The author decided the order, the index, the compression and that the folders be designed.**
- **Saving first costs nothing later.** A tagged file holds every figure a company filed. Any rule thought of afterwards is a new reading of saved files.
- **A layout by who served a file, under the source's own numbers, survives every rebuild.** Company ids change with each one; the SEC's numbers do not. The same two levels, the filer and the filing, exist at every source ADR 0041 names.
- **Two halves answer the question that came up the same day:** what has to be backed up, and what may be deleted. The answer is now a folder name.
- **One file per filing cannot be half there.** Two files side by side can: the payload without its description, or the reverse.
- **The SEC's own zip does not hold the data.** Since reports are tagged inside the page, it carries the page, every image and every exhibit, and leaves the extracted data file out.
- **The companion files are what make a company's own tag readable.** Without them a tag like `aapl:` plus a made-up word has no label and no place on a statement. They also carry the company's own statement of which lines add up, which part 2 can check sums and signs against.
- **An ordinary zip opens everywhere.** The denser kind is about 40% smaller and needs a special program.
- **The index gives the day a report was filed, not its fiscal year.** So the cut is by day. For a company whose year ends in December this is one report more than ADR 0040 asks for, and it brings the balance sheet at the end of fiscal 2015 that ADR 0040 left open.
- **An amended report can only be judged when it is there.** Whether it replaces the original is a rule of part 3.

## Evidence

Measured on 2026-12-06 on twelve yearly reports of six companies, filed in 2016, 2017 and 2026, and on six quarterly indexes. Nothing in the repository was changed by it.

| Fact | Measurement |
|---|---|
| A quarterly index | 2.7 to 4.5 MB as served, 18 to 33 MB as text, 199,000 to 370,000 rows. 44 of them cover 2016 to 2026: about 160 MB |
| Yearly forms in one quarter (2026 Q1) | 10-K 5,387; 20-F 376; 10-K/A 122; 40-F 117; 20-F/A 22; 10-KT 8; 40-F/A 4 |
| The header of an index | A finished quarter states its last day ("March 31, 2026"; "December 31, 2016", a Saturday). The current one stated the day before the request |
| A filing's folder | 11 to 584 files, 0.6 to 90 MB |
| The data file | 1.6 to 13.5 MB, 1,242 to 3,408 facts. Until about 2019 it is named like the schema; since then its name ends `_htm.xml` and cannot be foreseen (`d101983d20f_htm.xml`) |
| Companion files folded into the schema | Toyota, Berkshire Hathaway and Thomson Reuters file a schema of 3 to 4 MB and no companion file |
| The SEC's own zip | For the reports of 2016 and 2017, exactly the six tagged files (0.3 to 0.6 MB). For those of 2026, the page, its exhibits and its images without the data file: 0.5 to 20 MB (ASML: 429 files) |
| The six files of a filing | 3.5 to 17 MB as served; 0.23 to 0.71 MB as a zip; 0.16 to 0.41 MB with the denser compression. The data file alone, gzipped: 0.07 to 0.49 MB |
| All filings, estimated | About 6,500. About 2 to 3 GB as zips, 1.2 to 1.8 GB with the denser compression, about 50 GB as served |
| A yearly form without statements | Canadian National's 40-F of 2026 carries 41 cover facts; its statements are in a 6-K of the same day. Its 40-F of 2017 has no tagged file. Nutrien, Suncor, Barrick, Thomson Reuters and Canadian Natural carry a full data file in the 40-F |
| The SEC's list of tickers | 0.8 MB, 10,341 entries |
| Finding by ticker (measured for ADR 0041) | 561 of the 570 securities whose company files at the SEC |

## Consequences

- **A new package, `pyvalue.sources`,** and a command. No table and no migration.
- **The first run is long:** about 39,000 requests to the SEC, two to three and a half hours, after about 160 MB of indexes and about five minutes of questions to OpenFIGI. Every later run asks for what is new.
- **`pyvalue.http` learns to send a body,** which OpenFIGI's service needs.
- **The contact string gets one home.** The function that sends it moves out of the universe package, so that both the universe load and the download use the same one.
- **More decision rows are expected than the seven companies known today.** The report shows, for each number, the SEC's own name and the days of its first and last yearly filing. A company whose filings start late, or a ticker that led to the wrong company, is seen there.
- **Some filings will be saved without tagged data,** and some with a cover page only. Where those companies' statements are is a question for part 2.
- **A filing two companies of the universe file together is saved once under each.** It is rare and small. The `document` table allows a filing once, so part 3 decides which one the load takes.
- **The quarterly reports need no new list.** The same indexes name them.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The SEC's page of one company's filings | About 570 requests for what 44 files give for all companies |
| The SEC's data file per company on `data.sec.gov` | A second server for the contact string, which the author's rule does not allow |
| The SEC's per-company file of all figures | It leaves out breakdowns by class of share and companies' own tags (ADR 0041) |
| The SEC's own zip of a filing as the payload | It lacks the data file for every report since about 2019, and carries up to 20 MB of images |
| The data file alone | A third of the size. But a company's own tags would have no label and no place on a statement |
| The denser compression inside the zip | About 1 GB saved in all. The files would open only with Python 3.14 or a special program |
| No bundle: each file gzipped in a folder per filing | Six files and a description per filing, 40,000 in all, and a filing that can be half there |
| A description file beside each payload, as ADR 0041 worded it | Two files that must stay in step. Inside the zip they are whole or absent together |
| Folders by our own company id | Ids change on every rebuild (ADR 0041) |
| One folder per kind of data, sources mixed | Every source has its own identifiers and its own formats; a path would need a second key to say whose a number is |
| Keep only the index rows of yearly forms | A tenth of a percent of the size. But the file would no longer be what the SEC served, and the quarterly reports would need the download again |
| Cut by fiscal year | The index does not state it; every filing would have to be opened before it could be skipped |
| Parallel downloads from the start | Simplest first. The trial run measures the speed |
| The common interface of ADR 0038 for all sources now | With one source it would be a guess. It is written when EDINET gives it a second case |

## Not decided here

- **The tables,** and the load that fills them from these files. Part 3.
- **Whether an amended report replaces the original,** and whether a later report's figure for an earlier year replaces the first one. Part 3, with the numbers of part 2.
- **Where the statements of a company are whose yearly form has none.** Part 2.
- **Which of two companies' copies of a shared filing the load takes.** Part 3.
- **How the other sources' files fit the same tree,** and whether a document for people is kept the same way. With each source.
- **A second decision row for one security.** The reader allows one row per security. It is widened when a security first needs two.
- **Where agents' saved answers are kept.** Step 7 of ADR 0038.
