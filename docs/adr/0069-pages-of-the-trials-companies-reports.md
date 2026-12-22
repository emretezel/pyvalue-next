# ADR 0069: The pages of the trial's companies' reports are saved too

- Status: Accepted. Decided by the author on 2026-12-18, in the plan of that day, and built and run the same day: the 308 reports of the seven companies were fetched again with 2,104 pages, 1.18 GB as served and 115 MB in the zips, and every tagged file is the one saved before. What the run saved and found is recorded in [`docs/sources.md`](../sources.md). One decision was added during the run, the flag `--poc-only`. Changed in three points by [ADR 0088](0088-us-companies-get-their-pages-and-downloads-run-side-by-side.md) on 2026-12-22: the pages are kept for every US company by a rule in place of the trial's list, and a saved report without its pages gets them added.
- Date: 2026-12-18
- Changes ADR 0046 in one point: its decision 7, "nothing changes for a filing with tagged statements". For the companies the download is told, the pages of such a filing are now kept as well. It settles, for those companies, ADR 0046's open point "pages of a filing with tagged statements".
- Changes ADR 0045 and ADR 0046 in the zip's description: it says outright whether statements are tagged, under a second layout number.
- Goes with: ADR 0068, whose seven companies are the ones told today.
- Everything else of ADR 0045, ADR 0046 and ADR 0054 stands: the folders, one zip per filing, which files are pages, no images, a saved filing never fetched again.

## Context

`pyvalue sources download` keeps a filing's tagged data. The pages a person reads were kept only for a filing without tagged statements (ADR 0046), which left the day "a check on its figures fails" open.

The proof of concept of ADR 0068 is that day. Its answer key of 36 figures was read in pages the companies filed, and each row its agent gives names a line of a report. Whoever doubts an answer, a person today and perhaps a reader of pages later, has to open the page. The author asked on 2026-12-18:

> "When downloading sec filings, we also need to download, save, compress, reports (htm files) that persons would read. Plan this feature. Only download for the 7 test stocks we picked for testing poc agent repair feature."

## Decision

| # | Decision |
|---|---|
| 1 | **For a company the download is told, every report gets its pages saved**, whether or not its statements are tagged. Today the companies told are the seven of the trial: Nvidia, Adobe, Microsoft, Apple, AT&T, Caterpillar and Broadridge |
| 2 | **Which pages is ADR 0046's rule, unchanged:** every web page and PDF the company filed, the report and its exhibits alike, and the SEC's page that says which file is the report and which is which exhibit. Images are not saved. A page is kept as served |
| 3 | **They go into the filing's zip**, after the tagged files, compressed as every file in it is. One filing stays one file |
| 4 | **The download is told the companies by their SEC numbers**, as an argument. The command line passes the numbers of the trial's companies on every run. The sources know no trial |
| 5 | **A zip's description says whether a data file tags statements** (`"tagged_statements"`). It is layout 2. A zip of layout 1 is still read, by the rule it was written under: a data file and no page |
| 6 | **The zips those companies already have are fetched again once.** They are set aside, the command fetches them with their pages, and each tagged file is compared with the one set aside before the copies are deleted. The command gets no logic that adds pages to a saved zip |
| 7 | **The reader of a saved report reads and checks the tagged files only.** A page is checked by whoever reads it |

### The description, layout 2

| Key | Layout 1 | Layout 2 |
|---|---|---|
| `format` | `1` | `2` |
| `tagged_statements` | absent. Told by the files: a data file and no page | `true` or `false`, as the download found when it read the data file |
| Everything else | | unchanged |

Every zip saved from this record on is of layout 2, for every company. A zip of layout 1 that is not fetched again stays as it is and stays valid.

### The report files and the command

- **`filings.csv`:** a row of status `saved` can now have a number in `documents`. Before, that column was 0 for every such row.
- **The command prints two counts of pages**: those of filings without tagged statements, as before, and those of filings with tagged statements.

## Added during the first run

The first run was the ordinary command. Beside the seven companies' filings it began to save what the other companies had filed since 2026-12-08, as every run does. The author stopped that:

> "It is only doing it for 7 companies correct? I don't want the universe re-downloaded"

> "only care for now the 7 companies because we are working on poc"

The run was stopped after 65 of the 308 filings, and one decision was added:

| # | Decision |
|---|---|
| 8 | **The command has a flag, `--poc-only`, that keeps a run to the trial's companies.** With it the lists are still brought up to date, and filings are downloaded only under the seven numbers. What the other companies filed since the last run waits for a run without the flag. The pages of the seven are kept with the flag and without it |

The download takes the numbers as a second argument (`only`), beside the one that says whose pages are kept. Six reports of other companies were saved before the run was stopped: Applied Materials, Kroger, HEICO, Nordson, General Mills and Deere. Each is a whole, valid zip of tagged data, the one a later run would have fetched, and they stay.

## Why

- **Every page, because the statements are not always in the main document.** AT&T's yearly report filed on 2016-02-18 has a main document of 0.33 MB; its statements are in exhibit 13, `ex13.htm`, of 3.4 MB. Its four yearly reports filed from 2016 to 2019 are made that way; from 2020 the statements are in the main document. Telling which exhibit matters is the reader's work, and the SEC's page of documents is saved for it.
- **In the zip, because a filing's pages then live in one place.** The 391 filings without tagged statements keep theirs there (ADR 0046). A second file for the others would be a second place for one kind of thing.
- **An argument, not a second list.** `pyvalue.sources` may not import `pyvalue.poc` (ADR 0047), and the seven are named once, in `poc/filings.py`. The command line may call both, so it hands the numbers over.
- **On every run, not behind a flag.** A saved filing is never fetched again (ADR 0045). A run without the flag would save a company's next report without its pages, for good.
- **The description has to say it.** Until now "a zip with pages has no tagged statements" held, and the load and the report files relied on it. With this record it no longer holds, and opening a data file to find out would cost every run 20,000 files.
- **Fetching again is cheap for seven companies.** About 4,600 requests, a quarter of an hour. Logic that brings a saved zip up to a new rule is machinery for one day, as ADR 0046 found.
- **The reader does not pay for pages.** `pyvalue poc check` and the statements load read every saved report of a company. Unpacking and hashing 1.18 GB of pages they never look at would be waste.

## Evidence

Measured on 2026-12-18 from the folder listings inside the saved zips of the seven companies. No request was made.

| Company | Filings | Pages | Size as served | Zips before |
|---|---|---|---|---|
| Nvidia | 43 | 270 | 79 MB | 9.7 MB |
| Adobe | 44 | 324 | 160 MB | 11.9 MB |
| Microsoft | 44 | 315 | 237 MB | 13.4 MB |
| Apple | 44 | 241 | 73 MB | 9.4 MB |
| AT&T | 45 | 331 | 181 MB | 16.2 MB |
| Caterpillar | 44 | 310 | 340 MB | 23.5 MB |
| Broadridge | 44 | 313 | 106 MB | 10.9 MB |
| **All** | **308** | **2,104** | **1.18 GB** | **95 MB** |

| Measure | Result |
|---|---|
| The 308 filings by form | 77 of form 10-K, 230 of form 10-Q, one 10-Q/A |
| Of them with tagged statements | All 308 |
| Of them with a page saved before | None |
| The SEC's page of documents | In all 308 folders |
| The largest page | 11.3 MB, a quarterly report of Caterpillar |

What a folder holds beside its pages, on Apple's yearly report filed on 2026-11-03: 108 files, of which 12 are pages (the report of 1.65 MB and eleven exhibits), and the rest images, the tagged files, and the SEC's rendered views `R1.htm` and so on, which are left out as before.

## Consequences

- **The seven companies' zips grow.** What the run saved is recorded in [`docs/sources.md`](../sources.md).
- **A zip with pages no longer means "no tagged statements".** Code asks the description (`Manifest.with_statements`), never the count of pages.
- **A page that was changed on disk does not stop the load.** It stops whoever reads that page. Nothing reads one yet.
- **To get the pages of another company's saved reports**, the company is told to the download and its zips are deleted, which is the rule ADR 0045 gives for fetching a filing again.
- **If the trial's package goes, the command tells the download no company.** The pages already saved stay; a new report of the seven is then saved without them.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Only the main document of a filing | AT&T's statements of 2015 to 2018 are in an exhibit. Telling the main document from the rest needs the SEC's page of documents, which is saved with the pages |
| A second file beside the zip for the pages | Two places for a filing's pages, one for the 391 filings without tagged statements and one for the others (ADR 0046 turned it down too) |
| Logic in the command that adds pages to a saved zip | It would save fetching the tagged files of 308 filings again, a few minutes. Worth another look only if the pages of every company are wanted |
| A list of the companies inside `pyvalue.sources` | The seven would be named twice |
| A flag of the command | A run without it saves a new filing without pages, and that filing is never fetched again |
| The pages of every company | For the 6,109 yearly reports alone ADR 0046 measured 34 GB as served. The author asked for the seven |
| Keep layout 1 and add the key | A reader could not tell a zip written under the old rule from a new one with the key left out by mistake |

## Not decided here

- **Whether the trial is pinned to the reports it was scored on.** Nvidia filed a quarterly report on 2026-12-09, and the run saved it. The author decided the same day that the trial reads it: "trial can read latest nvidia reports it is fine". The two rows of the answer key for Nvidia's trailing twelve months were read again in the new report's page (`docs/sources.md`). A rule for the next such report is not decided: today the trial reads whatever is saved.
- **Who reads the pages, and how.** A reader that gives one page of a saved filing, and whether the agent is shown a page, come with the step that needs them.
- **The pages of the other companies.**
- **Images.** Left out as before; the saved listing names them.
