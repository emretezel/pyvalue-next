# Glossary

- Status: **Agreed with the author on 2026-12-18.** The word **gate** was added on 2026-12-20, when the author asked what a gate is and the glossary did not say (ADR 0076).
- The words for a company's statements, from what the company files to what a metric reads. Each word has one meaning.
- New text uses the words this way. What was written before and keeps its wording is listed under [Older wording](#older-wording).

## The example

Every word below is shown on one made-up report: a company's yearly report for 2026, whose income statement prints two lines.

| | 2026 | 2025 |
|---|---|---|
| Net sales | 110 | 100 |
| Interest paid | 7 | 9 |

The company gave "Net sales" the tag `us-gaap:Revenues`. It gave "Interest paid" no tag.

## The words in short

| Word | Meaning | In the example |
|---|---|---|
| **report** | What a company publishes about one fiscal year or one quarter | The yearly report for 2026 |
| **line** | A row of a report as printed: a label with its numbers | "Net sales 110 100" |
| **label** | The words the company prints for a line | "Net sales", "Interest paid" |
| **tag** | The name a company attaches to a line so that a program can recognise it | `us-gaap:Revenues` |
| **fact** | One number as one report states it, for one line and one period | "Net sales for 2026 is 110" |
| **figure** | One of pyvalue's own 44 definitions, the same for every source | `revenue`, `interest_expense` |
| **amount** | What a figure is for one company and one period | `revenue` of 110 for 2026 |
| **gate** | One pass-or-fail test of the screen, worked out from figures. A company has to pass every gate | "Is operating profit at least 6 times `interest_expense`?" |
| **output** | What a run of pyvalue writes for a person to read | `findings.csv` |

A report has lines, labels, tags and facts. Only pyvalue has figures.

Three more words are about how a report is stored: **filing**, **document** and **page**. They are needed only when it matters which zip or which file is meant.

## What a company files

### Report

What a company publishes about one fiscal year or one quarter: its statements and its notes.

| What holds for a report | In the example |
|---|---|
| It is for one period | The fiscal year 2026 |
| It is yearly or quarterly | Yearly. At the SEC a yearly report is a 10-K, 10-KT, 20-F or 40-F, and a quarterly report is a 10-Q |
| It states more periods than its own | It prints 2026 and 2025, so it holds facts for both years |
| Every fact belongs to one report | "Net sales for 2025 is 100" is stated by the report for 2025 and again by the report for 2026. That is two facts |

"Report" is the everyday word: it is used whenever the subject is what a company states.

### Statement

One of the three main tables of a report: the income statement, the balance sheet and the cash flow statement. The notes are not statements. A company's statements are the three together, which is what `pyvalue.statements` normalises.

### Filing

A report as it was handed in to a source, under the source's own number, with everything attached to it. pyvalue saves one zip per filing (ADR 0045).

Report and filing are one thing seen two ways: the report is what the company says, the filing is how it arrived. Not every filing is a report. The fund's holdings filing, which the universe is loaded from, is a filing and no report.

### Document

One downloaded file of a filing, as the database lists it in `document` (ADR 0041). One report is one or two documents:

| Document | Who reads it |
|---|---|
| The tagged file | A program |
| The file for people, a web page or a PDF | A person or an agent |

The database needs the word because it records which file a number was read from, with the file's checksum and what read it. That is why `reported_fact` points at a document and not at a report.

### Page and data file

A **page** is one file of a filing that a person reads: a web page or a PDF (ADR 0046, ADR 0069). A PDF is one page, however many sheets it has. A page is read into lines of text, numbered from 1 (ADR 0070).

The **data file** is the file of a filing that a program reads: it holds every tagged fact of the report.

## What a report states

### Line

One row of a report as a person reads it: a label with its numbers. The example has two lines. A line stands in a statement or in a note.

### Label

The words the company prints at the start of a line: "Net sales". Every line has one.

A label is the company's own wording. It is "Net sales" one year and "Revenue" the next, and "Other" stands in many places of one report. So nothing lasting is built on a label.

### Tag

The name a company attaches to a line so that a program can recognise it: `us-gaap:Revenues`. A tag holds no number.

| What holds for a tag | |
|---|---|
| Where it comes from | A standard vocabulary (`us-gaap`, `ifrs-full`), or the company itself for a tag of its own (`aapl:...`) |
| Which lines have one | Not all. In the example "Interest paid" has none |
| How it relates to the label | They name the same row: the label for a person, the tag for a program |
| Whether it lasts | Mostly. Another company prints "Revenue" or "Turnover" and uses the same tag |

Because a tag lasts, a rule can be written on it. A row of the mapping file says which figure a tag gives, and holds for every report (ADR 0049).

A report has **tagged statements** when the lines of its statements carry tags. A PDF and an older web page carry none. A web page filed at the SEC since about 2020 carries its tags inside the page (ADR 0070).

### Fact

In full, **reported fact**. One number as one report states it: one line, one period. The example has four facts.

| What holds for a fact | In the example |
|---|---|
| It is **tagged** when its line has a tag | 110 and 100 |
| It is **untagged** when its line has none | 7 and 9 |
| Its period is a stretch of days, or one day for a balance | The year 2026 |
| It is for the company as a whole, or for a part of it, which a report calls a breakdown (ADR 0051) | Both lines are for the whole company |
| It belongs to one report | A newer report that states the same line and period again states a second fact, and the newer report wins (ADR 0050) |

The table `reported_fact` holds one row per fact.

## What pyvalue keeps

### Figure

In full, **normalised figure**. One of pyvalue's own definitions of what a company's statements say, each with one meaning, the same for every source and every company: `revenue`, `interest_expense`. A figure names no tag and no source. The figures are what the metrics read.

There are 44 (ADR 0048, ADR 0076). Their meanings are in [`metric-inputs.md`](metric-inputs.md), and their names in `pyvalue.statements.figures`. Forty-one are amounts of money, stored in `statement_figure`. Three are share counts, stored in `share_count` (ADR 0052).

### Amount

The number a figure has for one company and one period, or on one day for a balance: `revenue` of 110 for 2026. It is stored in whole units of the company's currency.

An amount rests on facts. The table `figure_source` says which, and the column `found_as` says how the amount was found: stated, or worked out from other figures, for example.

### From a fact to a figure

| Fact | How it gives a figure its amount |
|---|---|
| Tagged | By a rule. A row of the mapping file names the tag and the figure, and holds for every report (ADR 0049) |
| Untagged | One at a time. A person or an agent names the fact by its label and by where it is printed, the page and the line number, and says which figure it is. In the trial of ADR 0070 this is a page amount |

## What reads the figures

### Gate

One pass-or-fail test of the QARP screen, worked out from figures: "is operating profit at least 6 times `interest_expense`?". The screen has 14 gates, and a company has to pass every one. [`qarp-screen.md`](qarp-screen.md) says what each gate asks, how it is worked out and which figures it reads over which periods.

| What holds for a gate | |
|---|---|
| It reads figures, never a report | The amounts of some figures, for some fiscal years or for the trailing twelve months |
| It can be worked out or not | It cannot where a figure it reads has no amount for a period it reads. That is not the same as failing |
| It passes or fails | Only once it can be worked out |

## What a run writes

### Output

What a run of a pyvalue command writes for a person or an agent to read: findings, counts, cases to look into. `findings.csv` of the statements load is output.

## Rules of use

| Rule | Why |
|---|---|
| "Figure" is never used for something in a filing | A filing has lines, labels, tags and facts. Only pyvalue has figures |
| "Report" is never used for what pyvalue writes | A report is a company's. What a run writes is its output |
| Where a reader could mix the two up, they are written in full: "reported fact", "normalised figure" | In everyday English "fact" and "figure" are close |
| "Report" is the everyday word. "Filing", "document" and "page" are used only when it matters which zip or which file | A report is what a company states, however it is stored |

## Older wording

What was written before 2026-12-18 is read with these notes:

| Where | What it says | What it means |
|---|---|---|
| The decision records under `docs/adr/`, and the dated records (`sources.md`, `sec-tags.md`, `statements.md`, `poc-agent.md`) | "A figure a document states", "a tagged figure" | A fact. A record keeps the wording it was written in |
| The comments of the migration files | "One figure, exactly as a document states it" | A fact. An applied migration file is never edited |
| The folder `data/reports/` and the module `pyvalue.sources.sec.report` | "Reports" | Output. The names stay until they are changed in a piece of work of their own |
| The proof of concept (ADR 0070) | "Page amount" | One or more untagged facts of one report, added up and read as what that report states for one figure and one period. The trial keeps the name |
| The universe load | "Line", "filing" | A holding line of the fund's holdings filing. No company's report is meant |
