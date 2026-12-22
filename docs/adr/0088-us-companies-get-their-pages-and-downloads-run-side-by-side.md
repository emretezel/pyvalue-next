# ADR 0088: Every report of a US company is saved with its pages, and downloads run side by side

- Status: Accepted. The author chose the companies and the pace on 2026-12-22 and approved the plan the same day.
- Date: 2026-12-22
- Changes [ADR 0069](0069-pages-of-the-trials-companies-reports.md) in three points: which companies' reports are saved with their pages (its decisions 1 and 4), and its decision 6, "the command gets no logic that adds pages to a saved zip".
- Changes ADR 0045 in two points: the pace of the requests to the SEC, and "a saved filing is never fetched again", which now holds for its tagged files.
- Everything else of ADR 0045, ADR 0046, ADR 0054 and ADR 0069 stands: the folders, one zip per filing, which files are pages, no images, the zip's description, the flag `--poc-only`.

## Context

The agent reads the pages of a report as well as its tagged data (ADR 0070). Pages are saved for the trial's 36 companies only. The next size of the trial is every US company (`docs/flywheel.md`), and their pages have to be saved first: about 15,500 reports of 407 companies.

By ADR 0069 a report saved without its pages gets them only when its zip is deleted and everything in it is fetched again. And the download asks for one file at a time. On 2026-12-07 and 2026-12-08 that gave one to three answers a second where five were allowed, and a request that waited a minute before its next try held up everything else (`docs/sources.md`). The author asked:

> "Can we change the code to only download the additional reports we don't have and download in parallel to save time?"

## Decision

| # | Decision |
|---|---|
| 1 | **Every yearly and quarterly report of a US company is saved with its pages**, whether or not its statements are tagged. A US company is one whose every ISIN in the universe begins with `US`, the rule of the trial's draw (ADR 0077). The forms are 10-K, 10-KT and 10-Q, amended or not |
| 2 | **A saved report that should have its pages and has none gets them added.** Which pages it has is read from the SEC's listing inside its zip, and only those pages are fetched. The zip is written again with the files it had and the pages after them, under the same name, whole or not at all |
| 3 | **The description keeps the day the tagged files were fetched**, which is what the database records of the report. So the statements load gives the same tables before and after |
| 4 | **Eight filings are downloaded side by side**, and share one limit of eight requests a second. The SEC allows ten |
| 5 | **A page that cannot be fetched leaves the saved zip as it was.** The report is listed as failed in that run, and the next run tries again |

The download is told a rule in place of a list of numbers. It asks the rule about each report, with the ISINs of the report's company. The command line passes the rule of decision 1 on every run, with `--poc-only` and without.

### What a run asks for

An example, a quarterly report with six tagged files and eight pages:

| | The listing | Tagged files | Pages | Requests |
|---|---|---|---|---|
| By ADR 0069, its zip deleted | 1 | 6 | 8 | 15 |
| By this record | | | 8 | 8 |

## Why

- **The author chose the companies.** Offered every company at the SEC or those that file a 10-K, the author answered: "Our US universe circa 400 companies". The rule of ADR 0077 gives 407 of them on 2026-12-22, and the trial's 36 are all among them.
- **A rule, not a longer list.** Which companies file a 10-K is known only once the indexes are read, inside the download. And a company that joins the universe falls under a rule at once.
- **ADR 0069 left this door open.** It turned down logic that adds pages to a saved zip because it would save a few minutes for 308 filings, "worth another look only if the pages of every company are wanted". For 15,500 reports it saves about 120,000 requests.
- **Side by side fills the limit; it does not raise it.** One request at a time waits for each answer, so it never reaches the limit. The limit itself went from five to eight a second on the author's choice.
- **What is saved stays trusted.** A file taken over from the old zip is checked against its checksum first, and the new zip is given its name in one step.

## Consequences

- **A zip with its pages added is the zip a download with pages would have saved that day**, byte for byte.
- **Ten failures in a row still stop a run, and come sooner.** Side by side, a few minutes without answers from the SEC are enough, where it took over ten. The command is then run again.
- **About 7 GB more on disk**, estimated from the trial's companies.
- **45 companies file a 10-K and have an ISIN of another country**, Accenture, Aon and CRH among them. Their pages are saved only for a report without tagged statements, as before.
- **The number of a company with a former number counts too.** The draw of ADR 0077 left nine such companies out, because the trial's company has one number. Their pages are saved under both.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The pages of every company at the SEC | Offered as the simpler rule. The author chose the US companies |
| Delete the zips and let the command fetch them again | About 120,000 more requests, and for a while the only copy of the tagged data is gone |
| The day the pages were added, in the description | A third layout for a day nothing reads. A filing at the SEC does not change once it is filed |
| Stay at five requests a second | Offered: about nine hours in place of about five. The author chose eight |
| Several requests at once within one filing | More to get right, and eight filings side by side reach the limit already |

## Not decided here

- **Running the agent's cases side by side**, and the run on every US company. Each gets its own plan.
- **The pages of the 45 companies** that file a 10-K under an ISIN of another country.
