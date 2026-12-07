# ADR 0041: A source, its documents and the figures they state are stored in five tables

- Status: Accepted. Nothing of it is built yet: each table is created with the code that first fills it (steps 5 to 7 of ADR 0038). ADR 0045 settles three points this record left to the first adapter: how saved files are named, what the download saves about each file, and which of the SEC's services lists a company's filings. It differs from this record in two points: what the download knows about a file is kept inside the filing's zip, not beside the file; and the period a report covers is read from the file by the load, not saved by the download. The download of the SEC's yearly reports was built on 2026-12-06; it writes none of these tables. On 2026-12-07 four records changed it: ADR 0049 gives the mapping, and the sign of a figure is its tag's own; ADR 0050 settles that the newer report wins, and replaces the two points on the length of a row and the currency of a period; ADR 0051 also keeps a main-statement line shown only split up, and replaces `share_class` with `breakdown`; ADR 0052 replaces the section on the statement tables, and points `figure_source` at a row of the table of figures. ADR 0055 changed two points on 2026-12-07: an amount with a fraction is rounded to whole units instead of making the report unreadable, and the figures are rebuilt by reading the files again, not from `reported_fact` alone.
- Date: 2026-12-06
- Settles: the open point of ADR 0038 on the tables of the three layers, and two points ADR 0039 left to the data model: where a security's ticker comes from, and that nothing collected is lost when the fund moves. What the universe tables lose, what happens to `exchange` and `listing`, and that the migrations start again are ADR 0042.
- Builds on: ADR 0029, whose four statement tables keep their shape. It ends what ADR 0034 says on proving the length of a period. ADR 0011 stands.

## Decision

On 2026-12-06 the author agreed the tables behind the three layers of ADR 0038, after the proposal had been tested on real documents of the four tagged sources (see Evidence).

| # | Decision |
|---|---|
| 1 | Five new tables hold where statements are read from, what was downloaded, and what each document states |
| 2 | A figure is kept as a fact when a document states it for the company as a whole, or for one class of its shares, and it is an amount of money or a number of shares. Every such figure is kept, not only the 28 that pyvalue uses |
| 3 | The four statement tables of ADR 0029 keep their shape. Their rows are worked out from the facts, and a table says which facts each figure came from |
| 4 | The downloaded files are the lasting layer. A download saves files and never writes the database; a load fills the tables from the files |
| 5 | A company is found at a source by code. The ticker that two sources need for that is asked from OpenFIGI when needed and is not stored |
| 6 | Where a company has two tagged sources, the SEC is read first |

The five tables:

| Table | One row is |
|---|---|
| `source` | A place statements are read from: the SEC, EDINET, the European store of tagged filings, Korea's DART |
| `company_source` | The identifier one source knows one company by |
| `document` | One downloaded file of one filing |
| `reported_fact` | One figure, exactly as a document states it |
| `figure_source` | That one figure of the statement tables was worked out from one reported fact |

## Diagram

```mermaid
erDiagram
    source ||--o{ company_source : "knows a company as"
    company ||--o{ company_source : "is known as"
    company_source ||--o{ document : "filed"
    document ||--o{ reported_fact : "states"
    company ||--o{ reporting_period : "reports to"
    reporting_period ||--o{ figure_source : "has figures traced by"
    reported_fact ||--o{ figure_source : "is used by"

    source {
        TEXT source_code PK "our short code for the source"
        TEXT name UK "required"
    }
    company {
        INTEGER company_id PK "defined in ADR 0001"
    }
    company_source {
        TEXT source_code PK, FK "the source"
        TEXT source_identifier PK "the source's own identifier for the company"
        INTEGER company_id FK "required, the company"
    }
    document {
        INTEGER document_id PK
        TEXT source_code FK "with source_identifier, who filed it"
        TEXT source_identifier FK "the filer, as the source knows it"
        TEXT source_document_id "required, the source's own number for the filing"
        INTEGER tagged "required, 1 a parser reads it, 0 an agent"
        TEXT kind "required, yearly or interim"
        TEXT period_end "required, the period the report is for"
        TEXT published_on "required"
        TEXT address "required, where it was fetched from"
        TEXT fetched_on "required"
        TEXT checksum UK "required, of the file"
        TEXT read_by "optional, what read it"
    }
    reported_fact {
        INTEGER fact_id PK
        INTEGER document_id FK "required, the document that states it"
        TEXT tag "required, the document's tag for the figure"
        TEXT label "optional, the printed line"
        TEXT period_start "optional, empty for a balance"
        TEXT period_end "required"
        TEXT unit "required, a currency or shares"
        INTEGER value "required, whole units"
        INTEGER rounded_to "optional, the rounding the document states"
        TEXT consolidation "required, group or parent"
        TEXT share_class "optional, one class of share"
        INTEGER page "optional, where an agent read it"
    }
    reporting_period {
        INTEGER company_id PK, FK "defined in ADR 0029"
        TEXT period_end PK
    }
    figure_source {
        INTEGER company_id FK "with period_end, the reporting period"
        TEXT period_end FK "the period of the figure"
        INTEGER months "optional, empty for a balance-sheet figure"
        TEXT figure "required, one of the 28"
        INTEGER fact_id FK "required, a fact it came from"
    }
```

`PK` is a primary key, `FK` a foreign key, `UK` a column that is unique. `company` and `reporting_period` are the tables of ADR 0001 and ADR 0029, shown with their keys only.

## Tables

How to read the tables below:

- **Key**: `PK` is the primary key; where several columns are marked `PK`, together they are the key. `FK` is a foreign key.
- **Required**: "yes" means the column can never be empty. "no" means an empty value is a valid state, which the Meaning column explains.
- **A column whose name starts with `source_`** holds the source's own value, written the way the source writes it.
- **Example rows** are real: they were read from the documents listed under Evidence. The ids are made up.

### `source`

One row per place statements are read from. The load writes the rows from the adapters that exist in the code.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `source_code` | TEXT | PK | yes | Upper-case letters, digits and `_` | Our short code for the source |
| `name` | TEXT | | yes | Unique. Not empty, no spaces around it | What the source is called |

| `source_code` | `name` |
|---|---|
| `SEC` | The SEC's EDGAR |
| `EDINET` | Japan's EDINET |
| `XBRL_ORG` | filings.xbrl.org, the European store of tagged filings |
| `DART` | Korea's DART |

### `company_source`

One row per source and identifier. It says which company of ours a source's identifier stands for.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `source_code` | TEXT | PK, FK → `source.source_code` | yes | The source must exist | The source |
| `source_identifier` | TEXT | PK | yes | Not empty, no spaces around it | The identifier the source knows the company by, as the source writes it |
| `company_id` | INTEGER | FK → `company.company_id` | yes | The company must exist | The company |

One identifier at one source stands for one company. A company may have several rows: one for each source it files at, and now and then two at one source.

| `source_code` | `source_identifier` | `company_id` | Read as |
|---|---|---|---|
| `SEC` | `0000320193` | 101 (Apple) | The SEC's company number for Apple |
| `SEC` | `0001094517` | 205 (Toyota) | Toyota files a yearly report with the SEC |
| `EDINET` | `E02144` | 205 (Toyota) | And with EDINET, under EDINET's code |
| `XBRL_ORG` | `IOG4E947OATN0KJYSD45` | 310 (LVMH) | The European store keeps a company under its legal-entity identifier |
| `DART` | `00164779` | 402 (SK hynix) | DART's company code |
| `SEC` | `0002115436` | 150 (ExxonMobil) | The holding company that registered in 2026 |
| `SEC` | `0000034088` | 150 (ExxonMobil) | The registrant that holds its earlier yearly reports |

### `document`

One row per downloaded file. A filing that comes as a tagged file and as a document for people is two rows.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `document_id` | INTEGER | PK | yes | | Our number for the file. It changes when the database is rebuilt |
| `source_code` | TEXT | FK, with `source_identifier` → `company_source` | yes | The pair must be a row of `company_source` | The source the file was fetched from |
| `source_identifier` | TEXT | FK, as above | yes | As above | Who filed it, as the source knows the filer |
| `source_document_id` | TEXT | | yes | Not empty. Unique together with `source_code` and `tagged` | The source's own number for the filing |
| `tagged` | INTEGER | | yes | 0 or 1 | 1: the file carries tagged figures and a parser reads it. 0: it is a document for people, and the reader agent reads it |
| `kind` | TEXT | | yes | `yearly` or `interim` | Whether it is a yearly report |
| `period_end` | TEXT | | yes | A date written as `YYYY-MM-DD` | The last day of the period the report is for |
| `published_on` | TEXT | | yes | A date. After `period_end` | The day the source dates the filing. For a store that gives no such day, the day the store added it |
| `address` | TEXT | | yes | Starts with `https://` | Where the file was fetched from. It never carries a key |
| `fetched_on` | TEXT | | yes | A date | The day it was downloaded |
| `checksum` | TEXT | | yes | Unique. 64 lower-case hexadecimal digits | The SHA-256 checksum of the file. Two rows never stand for the same file |
| `read_by` | TEXT | | no | Not empty | What read the file into `reported_fact`: a parser and its version, or a model and the version of its prompt. Empty while no reading is stored |

Example rows. The address and the checksum are shortened here.

| `source_code` | `source_identifier` | `source_document_id` | `tagged` | `kind` | `period_end` | `published_on` | `read_by` | Read as |
|---|---|---|---|---|---|---|---|---|
| `SEC` | `0000320193` | `0000320193-26-000026` | 1 | `yearly` | `2026-09-26` | `2026-11-03` | `xbrl-instance/1` | Apple's yearly report for the year to September 2026 |
| `EDINET` | `E04147` | `S100AH7O` | 1 | `yearly` | `2017-03-31` | `2017-06-23` | `xbrl-instance/1` | JR East's yearly report, the tagged package |
| `EDINET` | `E02144` | `S100AKEX` | 1 | `yearly` | `2017-03-31` | `2017-06-23` | `xbrl-instance/1` | Toyota's 2017 report at EDINET. Its statements are not tagged there |
| `EDINET` | `E02144` | `S100AKEX` | 0 | `yearly` | `2017-03-31` | `2017-06-23` | | The same filing as a PDF, not read yet |
| `XBRL_ORG` | `IOG4E947OATN0KJYSD45` | `IOG4E947OATN0KJYSD45-2024-12-31-ESEF-FR-0` | 1 | `yearly` | `2024-12-31` | `2025-04-15` | `xbrl-json/1` | LVMH's yearly report for 2024 |

### `reported_fact`

One row per figure a document states.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `fact_id` | INTEGER | PK | yes | | Our number for the fact. It changes when the facts are loaded again |
| `document_id` | INTEGER | FK → `document.document_id` | yes | The document must exist | The document that states the figure |
| `tag` | TEXT | | yes | Not empty | The tag the document gives the figure, with the prefix of its vocabulary: `us-gaap:Assets`, `ifrs-full:Revenue`, `jppfs_cor:Assets`. A company's own tag carries the company's prefix: `aapl:`, `LVM:` |
| `label` | TEXT | | no | Not empty | The line as printed, where the file read gives it. Empty where it does not, as in the tagged files of the SEC and of EDINET |
| `period_start` | TEXT | | no | A date, before `period_end` | The first day of the period. Empty for a balance, which is the state on one day |
| `period_end` | TEXT | | yes | A date | The last day of the period, or the day of the balance |
| `unit` | TEXT | | yes | A currency code of three upper-case letters, or `shares` | What the value counts |
| `value` | INTEGER | | yes | A whole number | The amount in whole units of `unit`: dollars, not millions of dollars |
| `rounded_to` | INTEGER | | no | Greater than zero | The rounding the document states: 1000000 for a figure given in millions. Empty where the file does not say |
| `consolidation` | TEXT | | yes | `group` or `parent` | Whether the figure is the group's, or the parent company's alone |
| `share_class` | TEXT | | no | Not empty | The source's name for one class of share, where the figure is stated for that class only. Empty for a figure of the company as a whole |
| `page` | INTEGER | | no | Greater than zero | The page an agent read the figure on. Empty for a tagged file |

A document states a figure once: no two rows agree in document, tag, period, unit, consolidation and class of share.

Example rows:

| `document_id` | `tag` | `period_start` | `period_end` | `unit` | `value` | `rounded_to` | `consolidation` | `share_class` | Read as |
|---|---|---|---|---|---|---|---|---|---|
| 1 (Apple) | `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax` | `2025-09-28` | `2026-09-26` | `USD` | 478834000000 | 1000000 | `group` | | Apple's revenue for the year, 478,834 million dollars |
| 1 (Apple) | `us-gaap:Assets` | | `2026-09-26` | `USD` | 404548000000 | 1000000 | `group` | | Its total assets on the last day of the year |
| 1 (Apple) | `us-gaap:CommonStockSharesOutstanding` | | `2026-09-26` | `shares` | 14532259000 | 1000 | `group` | | Its shares, counted in thousands |
| 2 (Meta) | `us-gaap:CommonStockSharesOutstanding` | | `2025-12-31` | `shares` | 2187000000 | 1000000 | `group` | `us-gaap:CommonClassAMember` | Meta's class A shares. Meta states no count for all classes together |
| 2 (Meta) | `us-gaap:CommonStockSharesOutstanding` | | `2025-12-31` | `shares` | 343000000 | 1000000 | `group` | `us-gaap:CommonClassBMember` | Its class B shares |
| 3 (JR East) | `jppfs_cor:Assets` | | `2017-03-31` | `JPY` | 7911114000000 | 1000000 | `group` | | The group's total assets |
| 3 (JR East) | `jppfs_cor:Assets` | | `2017-03-31` | `JPY` | 7379373000000 | 1000000 | `parent` | | The parent company's, under the same tag |
| 6 (LVMH) | `ifrs-full:Revenue` | `2024-01-01` | `2024-12-31` | `EUR` | 84683000000 | 1000000 | `group` | | LVMH's revenue for 2024 |
| 6 (LVMH) | `ifrs-full:Revenue` | `2023-01-01` | `2023-12-31` | `EUR` | 86153000000 | 1000000 | `group` | | The year before, as the 2024 report states it |

### `figure_source`

One row per figure of the statement tables and fact it was worked out from.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | FK, with `period_end` → `reporting_period` | yes | The pair must be a row of `reporting_period` | The company whose figure it is |
| `period_end` | TEXT | FK, as above | yes | As above | The period end of the statement row |
| `months` | INTEGER | | no | 3, 6, 9 or 12. Empty exactly when the figure is a balance-sheet figure | The length of the statement row. A balance sheet has none |
| `figure` | TEXT | | yes | One of the 28 figures of ADR 0029 | The column of the statement table |
| `fact_id` | INTEGER | FK → `reported_fact.fact_id` | yes | The fact must exist | A fact the figure came from |

A fact is named once for a figure. A figure can come from several facts, and a fact can serve several figures.

| `company_id` | `period_end` | `months` | `figure` | `fact_id` | Read as |
|---|---|---|---|---|---|
| 101 (Apple) | `2026-09-26` | 12 | `revenue` | 1 | Apple's revenue for the year is the fact with the revenue tag |
| 101 (Apple) | `2026-09-26` | | `total_assets` | 2 | A balance-sheet figure has no length |
| 102 (Meta) | `2025-12-31` | | `shares_outstanding` | 5 | Meta's share count is the sum of two facts: class A |
| 102 (Meta) | `2025-12-31` | | `shares_outstanding` | 6 | and class B |

## Rules

### What is kept as a fact

| A figure of the document | Kept |
|---|---|
| An amount of money or a number of shares, stated for the company as a whole | Yes |
| The same, stated for one class of share | Yes, with the class in `share_class` |
| A figure broken down any other way: by segment, by country, by kind of asset | No |
| An amount per share, a ratio, a percentage, a count of anything else | No |
| A figure the document tags and leaves empty | No. It is not a statement of zero |
| Text | No |

The rule is the same for every source. A new mapping rule that needs a figure of the kinds kept is a rebuild of the statement tables from `reported_fact`. A need for a kind that is not kept, such as figures by segment, is a change to this rule and a new reading of the saved files, with no request to a source.

### The value, the unit and the rounding

- **Whole units.** `value` is the amount in single units of `unit`. A file that writes 8000000000.0 states the whole number 8000000000. A value with a real fraction of a unit is refused, and the document is reported as one that could not be read.
- **The unit** is the currency's ISO 4217 code or the word `shares`, whatever spelling the source uses for it.
- **The sign** is the document's. A cash-flow item can be written as a positive payment by one source and as a negative flow by another; the mapping rule of a source knows which.
- **The rounding** is information about how exact the value is, not a factor: `value` is already in whole units. It decides which statement is kept where a figure is stated twice, and how far a sum may be off.

### A figure stated twice

A document can state one figure in several places. Most of the time the values are equal. Now and then they differ in rounding: Apple's report gives its unrecognised tax benefits as 22,487 million in a table and as 22.5 billion in the text.

The reader keeps one row: the most exactly stated. Where two statements are equally exact and differ, the document is reported and neither is kept.

### Group or parent

`consolidation` says whose figure it is. EDINET and DART publish the parent company's own statements beside the group's, under the same tags. In JR East's report 340 of the 754 kept figures are the parent's.

| Source | How the file says it |
|---|---|
| EDINET | A member of its own axis for consolidated or not |
| DART | Separate statements, named consolidated and separate |
| The SEC, the European store | Not at all: the statements are the group's. A parent-only schedule is a breakdown and is not kept |

The statement tables are built from the group's figures. A company that has no subsidiaries files `parent` figures only, and the mapping of its source takes those.

### The class of share

A company with several classes of share may state a share count for each class and none for all of them: Meta and Berkshire Hathaway do. So a figure broken down by class of share is kept, and by nothing else. `share_class` holds the source's own name for the class.

How the classes add up to one count is the mapping's work. For Meta it is a sum. For Berkshire a class B share is a fraction of a class A share.

### A document an agent reads

The reader agent of ADR 0038 fills the same table. Its row carries the printed line in `label`, the page in `page`, the rounding the page states in `rounded_to`, and in `tag` the name of the pyvalue figure the agent was asked for, with pyvalue's own prefix: `pyvalue:revenue`. The value is multiplied out to whole units by code, not by the agent.

This part was not tested: no agent exists yet. Step 7 of ADR 0038 designs the agent's answer, and may change these columns in a record of its own.

### Files and tables

| Thing | Kept as | Why |
|---|---|---|
| A downloaded document | A file under `data/`, named by the source's own identifier for the company and its own number for the filing | The company ids of the database change on every rebuild. The source's numbers do not |
| What the download knows about a file: who filed it, the source's number, the kind, the period, the day published, the address, the day fetched, the checksum | Saved by the download beside the file | The load must be able to write every column of `document` without a request |
| A source's own lists: the SEC's list of tickers, EDINET's list of filers and of each day's filings, the European store's list | Files under `data/` | The same |
| `document`, `reported_fact`, `figure_source` and the statement tables | Tables, written by a load from the files | They can always be built again |
| `source`, `company_source` | Tables, written by the load from the adapters, the saved lists and a decisions file | The same |
| An agent's saved answers and the ledger of its cost | Files (ADR 0038) | A rebuild must not lose what was paid for |

So a rebuild of the database, and the fund's move to a new filing each quarter (ADR 0039), fetch nothing that is already saved. A company that leaves the fund keeps its files; they are not loaded while no company of the universe stands behind them.

How the files are named, and where the download keeps what it knows about each, is decided with the first adapter (step 5).

### How a company is found at a source

| Source | Found by | Where that comes from |
|---|---|---|
| The SEC | The security's US ticker, looked up in the SEC's own list of tickers. The company number counts only when it files a yearly report (form 10-K, 20-F or 40-F) | OpenFIGI, asked by ISIN for the US market |
| EDINET | The security's Japanese securities code, looked up in EDINET's own list of filers | OpenFIGI, asked by ISIN for the Japanese market |
| The European store | The company's legal-entity identifier, as the fund filed it | `company.lei` |
| DART | DART's company code | The hand-kept list has one Korean company |

- **The ticker is not stored.** It is a key for one lookup. OpenFIGI's answers are saved as files, like every download.
- **A decisions file settles what code cannot find,** one row per security, keyed by its ISIN like the other decision files: the source and the identifier, with the evidence. A row can also give a company a second identifier at a source, as for ExxonMobil above.
- **The legal-entity identifier stays what the fund filed** (ADR 0011). Where the European store keeps a company under another identifier, a decision row gives it; it goes into `company_source`, never into `company.lei`.

### Two sources for one company

The order of ADR 0038 stands: tagged data, then an official document store, then the company's own site. Among the tagged sources the order is fixed in code: the SEC, EDINET, the European store, DART.

For each fiscal year the figures are taken from the first source in that order that has the year tagged. The other sources' documents are still catalogued and their facts kept, for the comparison.

The choice of a source does not choose a share or a currency. Toyota's statements are in yen at the SEC and at EDINET alike, and the security of the universe is the Tokyo share.

### The statement tables

`reporting_period`, `income_statement`, `cash_flow_statement` and `balance_sheet` stay as ADR 0029 made them, with the `kind` column of ADR 0034.

- **The length of a row** is taken from the start and the end the document states, rounded to 3, 6, 9 or 12 months. The proofs of ADR 0034 are not needed: no length is guessed any more.
- **The currency of a period** is the unit of the facts its statements are built from.
- **Every figure has its facts.** The load writes `figure_source` with the statement rows, in one transaction.

## What the schema does not enforce

| Not enforced | Consequence |
|---|---|
| That an identifier has the shape its source uses | The adapter of the source checks it |
| That an address carries no key | The download never puts one into what it saves. EDINET takes its key in the address, so its adapter saves the address without it |
| That `checksum` is the checksum of the saved file | The load works it out again for every file and stops on a difference |
| That a fact's document belongs to the company whose figure it is traced to | The load builds a company's figures from that company's documents only |
| That a figure of `figure_source` has a value in its statement table | The load writes both together. The schema checks that the period exists |
| That `rounded_to` is a power of ten | The reader works it out from what the file states |
| That a tagged document is read by a parser and an untagged one by an agent | The load decides by `tagged`; `read_by` records it |
| That a company has an identifier at any source | A company without one has no documents, and report A of ADR 0038 lists it |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `source (source_code)` | The primary key | A source by its code |
| `company_source (source_code, source_identifier)` | The primary key | The company an identifier stands for |
| `company_source (company_id)` | `company_source_company_id` | The identifiers of one company; the foreign-key check when a company is deleted |
| `document (checksum)` | The unique constraint | Whether a file is already catalogued |
| `document (source_code, source_document_id, tagged)` | The unique constraint | Whether a filing is already catalogued in that form |
| `document (source_code, source_identifier)` | `document_filer` | The documents of one company; the foreign-key check when an identifier is deleted |
| `reported_fact (document_id, tag, period_end, period_start, unit, consolidation, share_class)` | `reported_fact_once`, unique | The facts of one document; that a document states a figure once; the foreign-key check when a document is deleted |
| `figure_source (company_id, period_end, months, figure, fact_id)` | `figure_source_once`, unique | The facts behind one figure, or behind all figures of one company; the foreign-key check when a period is deleted |
| `figure_source (fact_id)` | `figure_source_fact_id` | The figures a fact is used for; the foreign-key check when a fact is deleted |

The two unique indexes compare an empty `period_start`, `share_class` or `months` as one fixed value, because SQLite treats every empty value in a unique index as different from every other.

No index on `tag`: asking which documents state a tag is a question for the work on mapping rules, and reading the whole table once is fast enough for it. An index is added when a command needs one.

## Normalisation

All five tables are in Boyce-Codd normal form.

| Point | Reasoning |
|---|---|
| A document's company is stored once | `document` holds the source and the filer's identifier. The company follows from `company_source`. A `company_id` on `document` would say the same thing twice |
| A fact's source and filer are stored once | They are the document's. `reported_fact` holds the document only |
| Who read a document is stored once | One file is read by one reader, so `read_by` is a fact about the document, not about each of its figures |
| A fact as stated, and a figure as worked out, are different things | `reported_fact.value` is what a document says. A column of a statement table is what pyvalue takes. The same amount in both is not a repeated fact: the second is derived by a rule, and `figure_source` says from what |
| One row per figure and fact | A figure can rest on several facts, and a fact can serve several figures. That is a relationship, so it has a table |
| Surrogate keys on `document` and `reported_fact` | A document's natural key is its checksum, 64 characters. A fact's is seven columns, two of them optional. Millions of rows point at each |

One deliberate choice on the type of money: `value` is a whole number of main units, as in the statement tables (ADR 0029). No kept value of the documents read had a fraction of a unit.

## Why this design

- **The author agreed it** on 2026-12-06: "yes to all 8".
- **Every figure that is kept, not only the 28.** Which tag is which figure differs by vocabulary and by company. With all whole-company figures in one table, that is a query over every company at once, and a new rule is a rebuild. With only the mapped figures kept, each new rule would mean reading about 11,000 files again.
- **Files last, tables do not.** The only step that costs a request, or money, is the download and the agent's reading. Everything else is built again from files in minutes, with new ids each time. So nothing in a file may depend on a database id.
- **A table for sources, not a fixed list in the schema.** A new source is a new adapter. With a list in the schema each one would also need a migration.
- **The company's identifier at a source is its own table.** A company has several, one per source, and at the SEC sometimes two. The legal-entity identifier on `company` is one such identifier among others, and the only one a fund files.
- **A trace as a table.** "Where does this figure come from" is asked of every odd figure. As rows it is one query from a figure to its document's address.
- **No ticker and no listing.** Two sources need a ticker once, to find a company. Nothing else reads one until prices are decided (ADR 0042).

## Evidence

Measured on 2026-12-06. Nothing in the repository was changed by the test.

**The documents read into the columns of `reported_fact`.**

| Source | Document | Facts in the file | Kept: whole company | Kept: by class of share | Rows, one per figure |
|---|---|---|---|---|---|
| The SEC | Apple, year to September 2026 | 1,242 | 566 | 0 | 484 |
| The SEC | Alphabet, 2025 | 1,861 | 761 | 123 | 780 |
| The SEC | Meta, 2025 | 1,337 | 637 | 43 | 585 |
| The SEC | Berkshire Hathaway, 2025 | 3,408 | 557 | 58 | 532 |
| EDINET | JR East, year to March 2017, Japanese rules | 1,518 | 754 | 0 | 731 |
| EDINET | Mitsubishi Heavy, year to March 2026, international standards | 2,237 | 835 | 4 | 791 |
| EDINET | Toyota, year to March 2017, US rules | 737 | 274 | 0 | 269 |
| The European store | LVMH, 2024 | 678 | 380 | 0 | 354 |
| DART | SK hynix, 2016, the income statement of the bulk file | 30 rows of three years each | | | |

| Fact | Measurement |
|---|---|
| Rows a report | About 600. For about 11,000 yearly reports that is 6 to 7 million rows |
| Values with a fraction of a unit | None of 4,992 kept values. Some are written with `.0` |
| Figures stated more than once in a document | 51 to 68 in a SEC report, 4 to 38 at EDINET, 23 for LVMH. With different values: 2 to 4 in each SEC report, each time the same figure at another rounding; none elsewhere |
| Share counts for the company as a whole | Apple and Alphabet state one. Meta and Berkshire Hathaway state counts by class only |
| The parent company's figures | 340 of JR East's 754 kept figures and 319 of Mitsubishi Heavy's 835, under the same tags as the group's |
| A company's own tags | 45 of Apple's 566 kept figures (26 tags) and 94 of LVMH's 380 (31 tags), LVMH's operating profit among them |
| EDINET's two tagged forms | The package of tagged files states each figure's dates and rounding. The table form states neither: its periods are named "this year" and "the year before" |
| Korea's bulk file | Fits: one row gives a tag, a printed line and three years. Group and parent statements are separate files. The download answered with an error page on the day, so the file of the day before was read |
| A rough list of standard tags for the 28 figures | Found 25 figures for Apple, 25 for Alphabet, 22 for Meta, 21 for JR East, 18 for Mitsubishi Heavy and 18 for LVMH. The rest need sums, a company's own tag or a rule: the mapping's work |

**The tables were run in a scratch SQLite database** with rows from those documents. 28 valid statements were accepted, and 47 invalid ones were each refused by the constraint meant for it: an identifier at a source that does not exist, one identifier for two companies, a document of an unknown filer, the same file twice, the same filing twice in one form, a kind that is neither yearly nor interim, a date that does not exist, a day of publication before the period's end, an address that is not `https`, a malformed checksum, a figure stated twice (for a period, for a balance and for a class of share), a value with a fraction, a unit that is no currency, a period that starts after it ends, a figure pyvalue does not have, a balance-sheet figure with a length, an income figure without one, and deletes of anything a row still points at. A value written as `8000000000.0` was stored as the whole number. Each query of the Indexes table searched the index named there.

**Finding a company by code,** on the 1,089 securities of ADR 0039. OpenFIGI was asked 1,240 times in 124 requests.

| Source | Found by code | Left for the decisions file |
|---|---|---|
| EDINET | 151 of 151 Japanese securities, each with the EDINET code step 2 had found by another way | None |
| The SEC | 561 of the 570 securities whose company files there | 9. Six have an ISIN that OpenFIGI no longer knows or that is a receipt's (Brookfield Corporation, Kenvue, ONEOK, Teva, Warner Bros. Discovery, argenx). Three registered in 2026 and have no yearly report of their own yet (ExxonMobil Holdings, Honeywell Aerospace, SpaceX) |

111 other securities have a US ticker that is in the SEC's list although the company files no yearly report there: a foreign company whose shares trade over the counter. That is why the company number counts only with a yearly report. The same check found one company step 2 had missed, Brookfield Renewable, which files form 20-F.

**Two sources for one company,** on Toyota.

| | The SEC | EDINET |
|---|---|---|
| The statements | The same audited statements, in yen | The same, in yen |
| 13 core figures for the year to March 2025 | Revenue 48,036,704 million yen, net income 4,765,086 million, total assets 93,601,350 million and ten more | All 13 identical to the yen |
| Tagged figures for that year | 273 | 191 |
| Tagged years of the ten | The oldest report in the saved indexes (filed June 2016, under US rules) is tagged in full, as is the newest. The ones between were not opened | Seven. The years to March 2017, 2018 and 2019 are under US rules, which EDINET does not tag |

**One filing, two files.** EDINET tags the group statements in full under Japanese rules (94 of 147 reports filed in 2017), under international standards only from the reports filed in 2019, or 2020 for a year that ends in December, and under US rules not at all. For those years the tagged file holds about ten figures of the group, and the statements have to be read from the PDF of the same filing. The count of such reports is in the status line of ADR 0040.

## Consequences

- **The database grows.** 6 to 7 million facts are well under a gigabyte. The statement tables stay small.
- **The load becomes two steps:** files into `document` and `reported_fact`, then facts into the statement tables with their trace. The second can run alone after a change of rule.
- **A document that cannot be read is a finding, not a crash:** a value with a fraction, a figure stated twice with two values, a file whose checksum differs. Report A of ADR 0038 lists it.
- **The mapping is not designed here.** These tables hold what the rules read and what they produce. Which tag is which figure, for three vocabularies and for companies' own tags, is the work of steps 5 and 6.
- **A file per filing is what `document` holds.** At the SEC that is each filing's own tagged file, which is what was read here. The SEC's per-company service was not looked at: it is on a host the contact string is not cleared for, and by its description it leaves out breakdowns and companies' own tags.
- **EDINET's adapter reads the package of tagged files,** not the table form.
- **Korea needs a key.** DART's per-company service gives one file per filing, which fits `document`; the bulk file does not, and failed on the day. The author has to register for the key before SK hynix is read.
- **Nine securities need a decision row** before their company is found at the SEC.
- **`pyvalue.providers.statements`** keeps the names of the 28 figures. What it says about a provider's reader is replaced with the adapter's interface in step 5.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep only the facts a mapping rule names | About a tenth of the rows. But finding the rule is the hard part, and every new rule would mean reading every saved file again |
| Keep every fact, with all its breakdowns | Two to five times the rows (Berkshire Hathaway: 2,907 against 615), for figures nothing reads. A need for one more breakdown is a new reading of saved files |
| The value as text, exactly as written | Proposed first. Every value read was a whole number, and a number can be summed and compared in a query |
| A value and a scale to multiply it by | Two ways to write one amount. The tagged files give whole units already; the rounding is kept as what it is |
| No table for the trace: work it out again when asked | Lighter. But then no query leads from a figure to its document, and a report on where figures come from needs the whole build run again |
| Three trace tables, one per statement table | Each could point at its own statement row. Three tables and three repositories for one relationship |
| `company_id` on `document` | The company follows from the filer's identifier. Stored twice, the two could disagree |
| The ticker and the securities code stored on the security | Nothing reads them after the company is found, and they change. A stored one would need keeping up to date |
| The source's order as a column of `source` | The order is a rule of the code that builds the statements. In a table it could be changed without the code knowing |
| EDINET first for a Japanese company that also files at the SEC | The figures are the same. The SEC has every year tagged where EDINET has none under US rules |

## Not decided here

- **The rules that turn tags into the 28 figures,** for each vocabulary, and how a company's own tag is recognised. Steps 5 and 6.
- **Whether a figure that a later report states again replaces the first one.** Step 5, with the SEC's data in hand.
- **How saved files are named,** and the form of what the download saves beside each. Step 5.
- **Which of the SEC's services lists a company's filings.** The contact string is cleared for `www.sec.gov` only (ADR 0009); another host needs the author's word.
- **The reader agent's answer,** and how a document from a source that has no number for a filing, such as a company's website, gets its row. Step 7.
- **How a correction from the agent that looks into a finding is traced.** Step 7.
- **Interim periods:** `kind` allows them, and nothing here reads them yet (ADR 0040).
- **Prices, and with them where a security trades.** ADR 0042 and step 8.

## Appendix: SQL

The exact statements, for SQLite. They say the same as the tables above. `company` is as in ADR 0001 and `reporting_period` as in ADR 0029.

```sql
CREATE TABLE source (
    source_code TEXT NOT NULL PRIMARY KEY
                CHECK (source_code <> '' AND source_code NOT GLOB '*[^A-Z0-9_]*'),
    name        TEXT NOT NULL UNIQUE CHECK (name <> '' AND name = trim(name))
) STRICT;

CREATE TABLE company_source (
    source_code       TEXT NOT NULL REFERENCES source (source_code) ON UPDATE CASCADE ON DELETE RESTRICT,
    source_identifier TEXT NOT NULL
                      CHECK (source_identifier <> '' AND source_identifier = trim(source_identifier)),
    company_id        INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    PRIMARY KEY (source_code, source_identifier)
) STRICT;

CREATE INDEX company_source_company_id ON company_source (company_id);

CREATE TABLE document (
    document_id        INTEGER PRIMARY KEY,
    source_code        TEXT NOT NULL,
    source_identifier  TEXT NOT NULL,
    source_document_id TEXT NOT NULL
                       CHECK (source_document_id <> '' AND source_document_id = trim(source_document_id)),
    tagged             INTEGER NOT NULL CHECK (tagged IN (0, 1)),
    kind               TEXT NOT NULL CHECK (kind IN ('yearly', 'interim')),
    -- IS, not =: date() of a malformed text is NULL, and a comparison with
    -- NULL does not fail a CHECK.
    period_end         TEXT NOT NULL CHECK (period_end IS date(period_end)),
    published_on       TEXT NOT NULL CHECK (published_on IS date(published_on)),
    address            TEXT NOT NULL CHECK (address GLOB 'https://?*' AND address = trim(address)),
    fetched_on         TEXT NOT NULL CHECK (fetched_on IS date(fetched_on)),
    checksum           TEXT NOT NULL UNIQUE
                       CHECK (length(checksum) = 64 AND checksum NOT GLOB '*[^0-9a-f]*'),
    read_by            TEXT CHECK (read_by <> '' AND read_by = trim(read_by)),
    UNIQUE (source_code, source_document_id, tagged),
    FOREIGN KEY (source_code, source_identifier)
        REFERENCES company_source (source_code, source_identifier) ON UPDATE CASCADE ON DELETE RESTRICT,
    -- A report is published after the period it reports on has ended.
    CHECK (published_on > period_end)
) STRICT;

CREATE INDEX document_filer ON document (source_code, source_identifier);

CREATE TABLE reported_fact (
    fact_id       INTEGER PRIMARY KEY,
    document_id   INTEGER NOT NULL REFERENCES document (document_id) ON DELETE RESTRICT,
    tag           TEXT NOT NULL CHECK (tag <> '' AND tag = trim(tag)),
    label         TEXT CHECK (label <> '' AND label = trim(label)),
    period_start  TEXT CHECK (period_start IS NULL OR period_start IS date(period_start)),
    period_end    TEXT NOT NULL CHECK (period_end IS date(period_end)),
    unit          TEXT NOT NULL CHECK (unit = 'shares' OR unit GLOB '[A-Z][A-Z][A-Z]'),
    value         INTEGER NOT NULL,
    rounded_to    INTEGER CHECK (rounded_to > 0),
    consolidation TEXT NOT NULL CHECK (consolidation IN ('group', 'parent')),
    share_class   TEXT CHECK (share_class <> '' AND share_class = trim(share_class)),
    page          INTEGER CHECK (page > 0),
    -- Passes for a balance, whose period_start is NULL.
    CHECK (period_start < period_end)
) STRICT;

-- One row per figure a document states. The two columns that may be empty are
-- compared as '' here, because a unique index treats every NULL as different.
CREATE UNIQUE INDEX reported_fact_once ON reported_fact (
    document_id, tag, period_end, coalesce(period_start, ''), unit, consolidation, coalesce(share_class, '')
);

CREATE TABLE figure_source (
    company_id INTEGER NOT NULL,
    period_end TEXT NOT NULL,
    months     INTEGER CHECK (months IN (3, 6, 9, 12)),
    figure     TEXT NOT NULL CHECK (figure IN (
                   'revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'pretax_income',
                   'income_tax', 'net_income', 'interest_expense',
                   'operating_cash_flow', 'capital_expenditure', 'depreciation_amortization',
                   'dividends_paid', 'net_share_sales',
                   'total_assets', 'total_liabilities', 'equity', 'minority_interest', 'cash',
                   'short_term_investments', 'cash_and_short_term_investments', 'short_term_debt',
                   'long_term_debt', 'total_debt_stated', 'lease_obligations', 'current_assets',
                   'current_liabilities', 'noncurrent_liabilities', 'shares_outstanding')),
    fact_id    INTEGER NOT NULL REFERENCES reported_fact (fact_id) ON DELETE RESTRICT,
    FOREIGN KEY (company_id, period_end)
        REFERENCES reporting_period (company_id, period_end) ON DELETE RESTRICT,
    -- A balance-sheet figure has no length; every other figure has one.
    CHECK ((months IS NULL) = (figure IN (
               'total_assets', 'total_liabilities', 'equity', 'minority_interest', 'cash',
               'short_term_investments', 'cash_and_short_term_investments', 'short_term_debt',
               'long_term_debt', 'total_debt_stated', 'lease_obligations', 'current_assets',
               'current_liabilities', 'noncurrent_liabilities', 'shares_outstanding')))
) STRICT;

-- A fact is named once for a figure. The empty length of a balance-sheet
-- figure is compared as 0 here, for the same reason as above.
CREATE UNIQUE INDEX figure_source_once ON figure_source (
    company_id, period_end, coalesce(months, 0), figure, fact_id
);

CREATE INDEX figure_source_fact_id ON figure_source (fact_id);
```
