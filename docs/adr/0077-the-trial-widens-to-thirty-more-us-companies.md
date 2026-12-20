# ADR 0077: The trial widens to 30 more US companies, drawn evenly and measured by a sample of pages

- Status: Accepted. Decided by the author on 2026-12-20, in the plan of that day.
- Date: 2026-12-20
- Changes ADR 0068 in one point: the trial's companies are 37, the seven and 30 more.
- Widens decision 1 of ADR 0069 on the author's word: the companies the download is told, whose every report is saved with its pages, are the same 37.
- Everything else of ADR 0068 to ADR 0076 stands: the plain load, the plain mapping, the checks, the agent's tools and prompt, the setting of ADR 0075, the answer key of 36 figures, the ledger and its limit.

## Context

The trial ran on seven companies, and its mapping, its checks and its prompt were tuned on them: ten of eleven runs at the agreed setting have every answer of the key right (ADR 0075). That says little about a company nothing was tuned on. The working guide ([`docs/flywheel.md`](../flywheel.md)) widens the loop in steps, each with a fresh sample: 7 companies, about 30, every US company, the next source.

The author asked on 2026-12-20:

> "As the next step for poc I would like to choose 30 other us stocks, download htm and pdf report files we have not downloaded before, load, check, repair with agent, check agents results."

Two points were put to the author as questions, and both answers are below.

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The trial's companies are 37: the seven of ADR 0068 and 30 more** | The author |
| 2 | **The 30 are drawn evenly, not picked**: from the US companies of the universe that file a 10-K under one SEC number, the seven left out, in the order of the SEC's numbers, every company at the position `k × 405 // 30` for k from 0 to 29 | The author: "This draw" |
| 3 | **Every report of the 30 is saved with its pages**, as ADR 0069 decided for the seven and by its way: the saved zips are set aside, fetched again, and each tagged file is compared with the one set aside before the copies are deleted | The author |
| 4 | **One run of the agent works all 37 at the setting of ADR 0075.** The seven are asked again: they are the control, held against the answer key | Proposed in the plan, approved |
| 5 | **The answer key stays the seven's.** The 30 are measured by a sample of amounts read in the pages the companies filed | The author: "A sample of pages" |
| 6 | **Nothing is changed for what the 30 show**: no mapping row, no check, no word of the prompt. It is reported, and a change is the next turn | Proposed in the plan, approved |

### The draw

| Rule | Why |
|---|---|
| Every ISIN of the company begins with `US` | "US stocks" |
| The company files a 10-K | The trial reads the forms 10-K and 10-Q only (ADR 0068) |
| One SEC number | The trial's company has one number. Nine US companies with a former number are left out by it |
| Not one of the seven | A fresh sample |
| By position in the order of the SEC's numbers | The way the download's trial run spreads its companies (`--limit`). The SEC gave its numbers in the order companies registered, so the draw goes from old companies to new ones, and no seed and no hand decides |

405 companies are left to draw from. 353 of them have ten yearly reports with their quarters; the draw does not ask for it, so that a young company is in it as often as among all US companies.

| SEC number | Company | | SEC number | Company |
|---|---|---|---|---|
| 0000001800 | Abbott | | 0000940944 | Darden |
| 0000012927 | Boeing | | 0001024478 | Rockwell Automation |
| 0000029989 | Omnicom | | 0001048695 | F5 |
| 0000046619 | HEICO | | 0001069202 | Lennox |
| 0000060667 | Lowe's | | 0001099800 | Edwards Lifesciences |
| 0000073124 | Northern Trust | | 0001136869 | Zimmer Biomet |
| 0000093410 | Chevron | | 0001176948 | Ares |
| 0000105770 | West Pharmaceutical | | 0001326160 | Duke Energy |
| 0000313927 | Church & Dwight | | 0001393818 | Blackstone |
| 0000719955 | Williams-Sonoma | | 0001437107 | Warner Bros. Discovery |
| 0000764180 | Altria | | 0001527166 | Carlyle |
| 0000815556 | Fastenal | | 0001579298 | Burlington |
| 0000857005 | PTC | | 0001650164 | Toast |
| 0000879169 | Incyte | | 0001713445 | Reddit |
| 0000909832 | Costco | | 0001819994 | Rocket Lab |

Three have fewer than ten years of reports: Toast (first yearly report in 2022), Reddit (2025) and Rocket Lab (2021). Duke Energy files one report for itself and its subsidiaries. Northern Trust is a custody bank, and Ares, Blackstone and Carlyle manage funds they partly consolidate.

Before anything was fetched, the plain load read the 30 from the tagged data already saved: 1,247 reports, 122 cases for the agent.

### The sample

| What is read in the pages | Periods | About |
|---|---|---|
| Every figure the agent decided: a row code kept, whether it reads tags, says "not printed" or says "right as loaded" | The newest fiscal year, the trailing twelve months, and the fiscal year five years before the newest | 122 figures, three periods each |
| Two figures per company that no check raised, taken by a fixed rotation over the figures the gates read | The newest fiscal year | 60 |

| Rule | |
|---|---|
| Who reads | A reader that is given the figure's meaning and the saved pages, and not the amount the run has |
| What a reading holds | The page, the line, the number as printed, or "not printed" |
| What code does | Confirms that each number stands in the line named, and marks the run against the readings with the answer key's own marking |
| What counts as wrong | A difference over 5% (the author's tolerance of 2026-12-20). Each one is read again in the page before it is counted |
| Where the readings are kept | `docs/readings/poc-sample-30.csv`, in the answer key's columns. Whether they join the key is the author's to decide, with the 18 amounts of ADR 0075 |

## Why

- **A fresh sample, because the seven can no longer tell a good setting from a lucky one.** Their key is saturated.
- **Drawn, not picked, so that it says something about every US company.** A hand picks companies it knows.
- **The seven in the same run, because a turn needs a measure that was there before it.** They cost about a quarter of a dollar.
- **A sample of pages, because a check sees only what it asks about.** A figure that is there, plausible and wrong is raised by nothing, and the 30 have no key.
- **Nothing changed in this turn, so that the numbers are of the state the seven were tuned to.** A fix made while measuring would be measured on the companies it was made for.

## Consequences

- **`pyvalue sources download --poc-only` is for 37 companies.** The first run after this record fetches about 1,250 reports of the 30 again, about three hours at the SEC's pace.
- **`pyvalue poc check` and `pyvalue poc fix` work 37 companies**: about two and a half minutes to read them, and about 145 cases for a run of the agent, where there were 23.
- **`pyvalue poc score` reads the companies the answer key has rows for**, the seven, and takes as long as before.
- **The trial's files hold 37 companies.** The numbers of the earlier records, 91 gates and 36 answers, are the seven's: they are read from the same files by company.
- **The runs saved before are of seven companies** and stay as they are.

## Not decided

- Whether the sample's readings join the answer key.
- Pages added to a saved zip without its tagged files being fetched again, which ADR 0069 decided against. It would matter before every US company.
- Cases worked side by side inside one run.
- A company with more than one SEC number.
