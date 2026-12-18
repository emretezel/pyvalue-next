# ADR 0070: The agent reads the pages of a report, and decides a figure's amount from a tag, a part or the page

- Status: Accepted. Decided by the author on 2026-12-18, in the plan of that day, and built the same day in four steps, each with its own commit and a run of the agent; what each step gave is recorded in [`docs/poc-agent.md`](../poc-agent.md). Three points were made more exact while building, listed under "Changed while it was built".
- Date: 2026-12-18
- Changes ADR 0068 in one point: its decision 5, "the agent's answer names lines of the company's own filings and holds no amount". An answer may now also name a number printed in a page of a report, and a tag for a part of the company. Code still works out every amount.
- Settles ADR 0069's open point "who reads the pages, and how", and the third finding of the trial, the fourth kind of row (`docs/poc-agent.md`, "For the author").
- Everything else of ADR 0068 stands: the plain load, the check, one case per company and figure, code keeps an answer only when its check holds, the ledger and the limit.

## Context

The agent of the proof of concept sees a company's tagged data: its statements with labels, tags and amounts. Its answer is a row that names tags for the company as a whole. The trial of 2026-12-17 showed two things that are out of such a row's reach:

- **A line given only by a breakdown.** AT&T prints its cost of revenues as two lines, one of them tagged only by product. Caterpillar tags its debt and its interest only by business in its newer reports. All three "cannot tell" answers of Claude Opus 5.5, and both wrong answers of every state, have this one cause.
- **What the tags do not say.** A row says "not printed" on the model's word, without the page a person would open.

Since ADR 0069 the pages are saved for the trial's seven companies, 2,109 pages in 309 zips, and nothing reads them. The author asked on 2026-12-18 for tools that let the agent search them:

> "I want you to plan designing extra tools for agent model to be able to search within these reports to be able to find some figures which would ultimately be used by metrics."

Asked what the agent may do with a figure it finds in a page, on a made-up report that prints "Cost of equipment 40" and "Other cost 60", the author answered:

> "the agent should be able to ultimately decide what a figure amount for a period should be letting the code override that amount. In your example, if for example there is a figure of cost of production, the agent may decide it is 100, either by summing 40+60 from report, or 60 plus breakdown cost figures (which end up at 40). If the tagged data has absolutely no figures agent can use, whether main row or breakdown, then agent should be able to use data found on report pages."

And asked whether the tools read PDFs, all of which are second copies of a report saved as a web page: "PDFs too".

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The agent decides what a figure's amount is, and code puts it in place of the loaded one.** It decides which numbers make the figure up, and each one's sign | The author |
| 2 | **A number comes from one of three places, in this order**: a tag for the company as a whole; a tag for a part of the company, where a report gives the line only by a breakdown; a number printed in a page of the report, where no tag gives it | The author |
| 3 | **The agent names where each number is. Code reads it there and adds the numbers up.** The agent cannot give a number that is in no filing of the company | The approved plan |
| 4 | **Two tools read the pages**: one finds lines in a report's pages, one reads a part of a page | The approved plan |
| 5 | **Web pages and PDFs are read** | The author: "PDFs too" |
| 6 | **Code holds the order of decision 2.** A number from a page is refused where the page itself carries a tag for it, and where the tagged data already gives the figure for that report and period | The approved plan |
| 7 | **A number from a page is quoted as printed, and code checks that it stands in the line the agent names** | The approved plan |
| 8 | **A number from a page is kept in a file of its own**, beside the rows | The approved plan |

### The three places, on a small example

A made-up report prints "Cost of equipment 40" and "Other cost 60". The figure wanted is cost of revenue, 100.

| What the tagged data has | The agent's answer | Code does |
|---|---|---|
| Both lines, for the whole company | A row: `+OtherCost +CostOfEquipment`, as before | Adds the two tagged amounts: 100 |
| "Other cost" whole, equipment only by product | A row: `+OtherCost +CostOfGoodsSold[for the product part]` | Adds 60 and the tagged part 40: 100 |
| Neither line | A page amount: this report, this period, page `report.htm`, line 52 "40" and line 53 "60", in millions | Checks that both numbers stand in those lines, and adds them: 100 |

### What code checks

Beside the four conditions of ADR 0068 (every tag is in the company's filings; the case's problems are gone; no problem is new; no amount is lost):

| For | Check |
|---|---|
| A part of a breakdown | Some report of the company gives that tag an amount for that part |
| A row that names a part | It counts in a report only where the report states every number of the row. A part left out never gives a smaller sum without a word |
| A number from a page | The page is a saved page of that report; the number stands in the named line as the agent quotes it; the report's statements show the period |
| The order of decision 2 | A number that carries a tag inside the page is refused, and the refusal names the tag. A page amount is refused for a report and period the tagged data already gives the figure for |

### The tools

| Tool | Gives |
|---|---|
| `search_pages` | The lines of a report's pages that hold some words, or a number as printed. Each with its page, its line number, the tags of its amounts where the page carries them, and the head of its table. Without a page named: the report itself and, where the filing has one, the annual report filed as exhibit 13. With one: any saved page of the filing, a PDF or another exhibit |
| `read_page` | A part of one page from a line on, as printed |
| `show_statement`, `show_history`, `search_lines` | As before, and a line given only by a breakdown is shown with its parts and their amounts |
| `try_rows`, `submit` | As before; a tag may name a part, and an answer may hold page amounts |

An amount in a page is shown as the page prints it: in its scale, with its brackets. The other tools show amounts as tagged, in millions.

### A page amount

- It is one figure of one report for one period: the numbers it is made of, each with its page, its line, the number as printed and its sign; the scale the page prints them in; and the amount code worked out.
- It stands where a tagged amount of that report would stand, and goes through the same arithmetic: a quarter is the difference of two years to date, and the newest report that states a period wins (ADR 0050, ADR 0068).
- It is kept in `page_amounts.csv`, beside `rows.csv`. A row is a rule for many periods; a page amount is one figure as one document states it, which is what `reported_fact` is in the design of ADR 0041.

## Changed while it was built

| Point | As first written | As built | Why |
|---|---|---|---|
| PDFs | Web pages and PDFs are read | 48 of the 67 PDFs are read; 19 are refused with a message that names the web page of the same report | Every PDF Adobe filed since March 2022 draws its letters with fonts that carry no map from a shape to a character. A program gets noise from them, whichever library reads them. Reading them would mean reading the page as an image, which is not built: each is a second copy of a report saved as a web page |
| Who reads a page for the acceptance | Not said | The saved pages have one reader for the trial, `pyvalue.poc.pages`, which the agent's two tools and the acceptance of a quote share | The acceptance has to find a quoted number in the page the model read it in |
| A row that counts only with every one of its tags | A row that names a part | Also a fourth kind of row, `read_all`, for whole-company tags that are parts of one sum. A row that adds some tags and takes others away is refused as `read_as`. `read_as` means what it meant: whichever of its tags a report states, added up | The run with page amounts kept a `read_as` row of revenue less three cost tags for AT&T's gross profit of 2016 to 2018. The report that states 2017 again gives one of the three cost lines for the company as a whole, so the row read 122,604 million where the lines of the page give 82,736. Nothing raised it. Making every row all-or-nothing would have mended it and broken another run, whose rows for Nvidia's debt name two lines of which a year has either: so the row says which it means, as the plain mapping does for each of its ways |

## Why

- **The agent decides, as the author asked, and still invents nothing.** Naming the place of each number gives the agent every amount a report holds. It takes away only the amount that is in no report, which ADR 0038 rules out: an answer rests on a line of a report, never on memory.
- **Tags first, because a tagged amount is exact.** It has its period, its scale and its sign. A printed number has brackets, a scale in a table's head and a column for a period, and each is a reading.
- **A quote, not a column.** A PDF's text has no cells, so "the third column" cannot be found in it. A number as printed can be looked for in a line of either kind of page, and a mistyped digit is not found.
- **Search and a part of a page, not the page.** A report's page is 100,000 to 530,000 characters of text.
- **All parts or nothing for a row with a part.** A report that states one of two parts would give half the figure, and nothing would say so. An absent figure is one the check sees.
- **The page shows the tag.** Reports filed since 2020 carry their tags inside the page. A line found by its words then names the tag of each amount, so the agent goes from what the company printed to what a row can name.

## Evidence

Measured on 2026-12-18 on the saved files of the seven companies. No request was made.

| Measure | Result |
|---|---|
| Pages saved for the 309 reports | 2,109: 2,042 web pages and 67 PDFs |
| Pages by what they are | The report itself as a web page, 309, one for each report; exhibit 13, 4 (AT&T's yearly reports filed from 2016 to 2019, which hold the statements); certifications (exhibits 31 and 32), 1,103; contracts (exhibit 10), 329; other exhibits, 297; and the 67 PDFs |
| The 67 PDFs | Each is a second copy of a report that is also a web page: 17 yearly and 50 quarterly reports, of Adobe (44) and Caterpillar (23). Found while building, the same day: 19 of them, every one Adobe filed since March 2022, hold no text a program can read, because their fonts carry no map of characters. The reader refuses those and says so (`docs/sources.md`) |
| Text of a report's page | Between 56,000 and 532,000 characters; the middle value by company between 136,000 (Nvidia) and 238,000 (Caterpillar) |
| A page read into lines | 0.06 to 0.26 seconds with Python's own reader of web pages, for pages of 1.7 to 6.1 MB |
| Reports whose page carries its tags | None of those filed in 2016 to 2018; 15 of 29 filed in 2019; all 28 a year since 2020 |
| Tagged amounts in one page | 3,523 in Caterpillar's yearly report filed on 2026-02-13; 1,068 in Apple's filed on 2026-11-03 |

A line of AT&T's yearly report filed on 2026-02-09, as the reader gives it, with the tag each amount carries:

```
Cost of revenues
Equipment | 25,396 | 22,249 | 23,136   [us-gaap:CostOfGoodsAndServicesSold]
Other cost of revenues (exclusive of depreciation and amortization shown separately below) | 25,424 | 26,972 | 26,987   [us-gaap:OtherCostOfOperatingRevenue]
```

## Consequences

- **The pages are read.** By the agent's two tools, through a reader in `pyvalue.sources`; the load still opens the tagged files only (ADR 0069).
- **A new dependency**, `pypdf`, for the text of a PDF. One module imports it.
- **A row can name a part.** Rows kept before read as before.
- **A second file of answers**, `page_amounts.csv`, which `pyvalue poc check` and `pyvalue poc score` apply as they apply `rows.csv`.
- **The scale of a page number is the agent's reading.** A wrong scale is off a thousandfold, which the check `far_off` raises where the year has neighbours. Where it has none, nothing raises it.
- **A case may take 16 requests**, where it took 12: the earlier run on Claude Haiku 5.5 used all 12 in one case, and there are two more tools.
- **For the seven companies a page amount is expected to be rare.** Every amount of their statements carries a tag, whole or by a breakdown. Its use is a report without tagged statements, of which the SEC's saved reports have 391 (ADR 0046).

## Alternatives considered

| Alternative | Why not |
|---|---|
| The pages as evidence only, the answer a row of tags as before | The author: the agent decides the amount, and may use what the pages print |
| The agent types the amount | It could give one that is in no report, and every amount would need a second reading (ADR 0068) |
| A page number named by its line and column | A PDF's text has no columns |
| Page amounts as a fourth kind of row | A row holds for a range of periods and names tags; a page amount is one figure of one report. Two things in one file |
| Web pages only | The author: "PDFs too" |
| Search over every report of a company at once | 44 pages to read first, and hits from ten years side by side. A report is named, as for `show_statement` |
| Every exhibit searched by default | Four fifths of the pages are certifications and contracts. A contract of 500,000 characters answers "interest" with noise. Any page can still be named |

## Not decided here

- **A run with the pages only**, as for a company without tagged statements, scored against the tagged amounts. It would measure what the 391 untagged reports need.
- **The pages of the other companies** (ADR 0069), and images.
- **A saved copy of a page's text on disk.** A page is read when it is first asked for and kept for the run.
- **Whether a row of tags has to name a line of a page** that code can check. Today its label and report are kept as the model wrote them.
- What ADR 0068 left open: go or no-go, the model, a second reader, the full run.
