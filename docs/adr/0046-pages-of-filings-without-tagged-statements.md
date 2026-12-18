# ADR 0046: The pages of a filing without tagged statements are saved too

- Status: Accepted. Built on 2026-12-07 in commit `8faf6e2`. The 391 filings were fetched again the same day: 2,605 pages, 1.33 GB as served, and no filing without a page. What was saved is recorded in [`docs/sources.md`](../sources.md), with one finding this record did not foresee: the SEC's site adds a script tag of 109 bytes to each web page it serves, so a saved page is the filed page plus that line. The author decided the same day to leave the pages as served ("leave it."). Applied to quarterly reports too by ADR 0054. Changed in one point by [ADR 0069](0069-pages-of-the-trials-companies-reports.md) on 2026-12-18: for the companies the download is told, the pages of a filing with tagged statements are kept as well, and a zip's description says outright whether statements are tagged.
- Date: 2026-12-07
- Changes ADR 0045 in one point: of a filing's folder, only the tagged data was kept, and the page a person reads was left for later. For a filing without tagged statements the pages are now kept as well. Everything else of ADR 0045 stands: the folders, one zip per filing, how a company is found, the pace.

## Decision

On 2026-12-07, after the first full download, the author decided what happens with the yearly reports that have no tagged statements.

| # | Decision | The author's words |
|---|---|---|
| 1 | Code downloads the pages of those reports now, so that an agent later reads a saved file and never fetches one | "Should the deterministic code downloaded non-tagged statements so that it is easier for agents to read later?", and "yes" to the proposal |
| 2 | Images are not saved | "leave it out." |

From the plan the author read the same day:

| # | Decision |
|---|---|
| 3 | A filing has no tagged statements when it has no data file, or when its data file holds no figure tagged under US accounting rules or international standards |
| 4 | For such a filing, every web page and PDF the company filed is saved, and the SEC's page that names each document's type |
| 5 | They go into the filing's zip. One filing stays one file |
| 6 | Amended reports are treated like every other report |
| 7 | Nothing changes for a filing with tagged statements |

## The rule

| Point | Rule |
|---|---|
| Which filings | No data file; or a data file in which no figure is tagged from the US taxonomy (`us-gaap`) or the international one (`ifrs-full`). Such a data file holds the cover page: the company's name, its fiscal year, its shares. Code decides by reading the data file it has just downloaded |
| A data file that cannot be read | The file is read up to its first figure of a statement, or to its end when it has none. If it cannot be read that far, the filing fails and the next run fetches it again. So a cover page that was cut off is not taken for a whole one |
| Which files | Every file of the folder whose name ends `.htm`, `.html` or `.pdf`, except the ones the SEC makes itself (below). Plus the SEC's page of the filing's documents, `<filing number>-index-headers.html`, which states for each file whether it is the report or an exhibit, and which exhibit |
| Names | As for the tagged files: compared in lower case, and taken only when made of letters, digits, dots, dashes and underscores |
| Check on a page | It is not empty, and a PDF starts as a PDF does |
| Where | In the filing's zip, under the SEC's own names, after the tagged files: first the SEC's page of documents, then the pages in the order of their names |

### What is left out of such a folder

Measured on the 391 filings the rule applies to today.

| What | Files | Size as served | Why |
|---|---|---|---|
| Images: charts, photos, logos, signatures | 10,682 | 880 MB | An agent reads the text of a page, and the figures are in the text. Images do not compress, so they would make these zips several times larger |
| The SEC's rendering files: a summary, a style sheet, a script, its own zip, a spreadsheet | 632 | 68 MB | The SEC makes them from the tagged cover page, which is saved |
| The SEC's rendered views of the tagged data, `R1.htm` and so on | 137 | 8 MB | The same content as the data file |
| The SEC's index page of the folder | 391 | small | The same list as the folder listing, which is saved |
| The SEC's copy of the whole filing as one text file | 391 | not stated | A second copy of every file in the folder, images included |

Nothing the company filed as text is left out.

### The zip and the reports

- **Two more kinds of file** in a zip's description: `document` for a page, `header` for the SEC's page of documents. The layout number of the description stays 1: every zip saved before is still valid.
- **A zip with pages is a zip without tagged statements.** The description shows it, so a later run learns it without opening a data file.
- **`filings.csv`** gets a status and a column:

  | Status | Meaning |
  |---|---|
  | `saved` | A data file with statements |
  | `no_tagged_statements` (new) | A data file with a cover page only. The pages are saved |
  | `no_tagged_data` | No tagged file. The pages are saved |

  The column `documents` gives the number of pages saved for the filing.

### The filings already saved

A saved filing is never fetched again (ADR 0045), and the command keeps that rule: it has no logic to bring an old zip up to the new rule. The 391 zips saved before this record are deleted once, by a one-off script that applies the same rule, and the command fetches them again with their pages. They hold little: 283 hold the folder listing only, 108 a cover page.

## Why

- **An agent's reading has to be repeatable and checkable.** Code downloads, and an agent reads a saved file with a checksum (ADR 0038). The same bytes can be read again, by another agent or a person, when an answer is doubted.
- **These are the reports an agent will be asked to read.** No tagged statements does not mean no statements: they are in the filing as pages, or in another filing the report points to.
- **It is small.** 1.33 GB as served for 391 filings, against 51 GB for the tagged data of all filings.
- **All pages, because the statements are often in an exhibit.** Many foreign companies file their annual report as an exhibit of the yearly form. Which page holds the statements is for the analysis to find; the download does not guess.
- **The SEC's page of documents, because it says which file is what.** With it, code can later pick the page an agent should get without opening every file.
- **Amended reports too,** because the rule is simpler without an exception, and an amendment can restate the statements.

## Evidence

Measured on 2026-12-07 on the 6,109 saved filings and their folder listings. No request was needed.

| Measure | Result |
|---|---|
| Filings without any tagged data | 283 |
| Data files read to their end | 5,826, none unreadable |
| Data files with no figure from either taxonomy | 108: 11 original reports and 97 amended ones |
| The 11 original reports | Canadian National 2021 to 2026, Descartes 2023 to 2025, GE HealthCare 2023, Genmab 2025 |
| Pages of the 391 filings | 2,605 files, 1.33 GB as served: 2,596 web pages and 9 PDFs |
| Of which original reports | 178 filings, 1,639 pages, 1.06 GB |
| Of which amended reports | 213 filings, 966 pages, 0.27 GB |
| A filing among the 391 without any page | None |
| A page with a name the rule would refuse | None |
| Folders with the SEC's page of documents | All 391 |
| Pages of all 6,109 filings, for comparison | 65,325 files, 34.3 GB as served |

Novo Nordisk's report filed in 2021 was opened to see what such a page holds. It says the financial statements "accompany this annual report in the form of our Annual Report 2020", which the company filed at the SEC on another form.

## Consequences

- **About 3,700 requests once,** to fetch the 391 filings again with their pages. Later runs fetch pages only for a new filing without tagged statements.
- **A zip can now be several megabytes as served for one page.** The largest page among the 391 is 24 MB.
- **The count of tagged files of a zip no longer means "everything but the listing".** It counts the six tagged kinds.
- **For some filings the pages saved do not hold the statements.** They say where the statements are. Finding that other filing is not part of this record.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The pages of every filing | 34 GB as served and about seven hours, for pages that are needed only when a check fails. The SEC keeps its filings, so such a page can be fetched on the day it is needed |
| Fetch a page when an agent asks for it | The agent's run would depend on the network, and what it read would not be on record before it read it |
| Only the main document of a filing | The statements are often in an exhibit, and telling the main document from the rest needs the page of documents anyway |
| Images too | 880 MB that do not compress, for pictures an agent reading text does not use. The saved listing names them, so they can be fetched for one filing if its statements turn out to be pictures |
| A size limit to tell a cover page from a report | A guess. Reading the data file for one tagged figure is exact and costs little |
| Leave amended reports out | An exception in the rule, to save 0.27 GB |
| A second file beside the zip for the pages | Two files for one filing that must stay in step (ADR 0045) |
| Logic in the command that brings old zips up to a new rule | Machinery for one machine and one day. Deleting the zip is the rule ADR 0045 already gives for fetching a filing again |

## Not decided here

- **Where the statements are when the pages point to another filing.** For the analysis. The saved quarterly indexes list every filing of a company.
- **Which page an agent is given, and whether code cuts it down to the statements first.** With the form of the agents' work lists, which the author put off until after the analysis.
- **Pages of a filing with tagged statements,** for the day a check on its figures fails.
- **Whether the other sources' documents for people are kept the same way.** With each source.
