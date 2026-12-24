# Architecture

pyvalue is a value-investing toolkit: a curated global stock universe, data-quality checks on fundamental data, and quality-at-a-reasonable-price screening. This document describes how the code is organised. The reasons behind each decision are in the records under [`docs/adr/`](adr/).

Only what has been agreed is described as designed. Everything else is listed as planned or not designed yet.

## Direction

On 2026-12-06 the author decided to stop using EODHD ([ADR 0038](adr/0038-official-sources-adapters-and-api-agents.md)). The same day the new universe was decided ([ADR 0039](adr/0039-universe-from-the-ishares-world-fund-and-a-hand-kept-list.md)), what is collected for it first ([ADR 0040](adr/0040-ten-fiscal-years-of-yearly-statements-first.md)), and the tables of the new design ([ADR 0041](adr/0041-sources-documents-and-reported-facts.md), [ADR 0042](adr/0042-no-listing-until-prices-and-migrations-start-again.md), [ADR 0044](adr/0044-the-ishares-filing-alone-and-the-sedol-stays.md)), and how the first source is started and where downloads are kept ([ADR 0045](adr/0045-downloads-under-sources-one-zip-per-filing.md)).

The EODHD code was removed the same day: the listings, the download and the load of the provider's payloads, its client, six tables, and the 14 records that described them. All of it is in the repository's history at commit `7f8a640`. The universe load was then changed to the new fund. What is built today is the database, that load, the download of the SEC's yearly reports, and a few pieces the new design keeps. Nothing reads the downloaded reports yet.

| Today | Where it is going |
|---|---|
| 1,055 large and mid-sized companies of the developed markets: the iShares MSCI World fund (URTH) without funds, property trusts, banks, insurers and other lenders (ADR 0039), and since 2026-12-21 without custody banks, investment banks, brokers and asset managers that carry a life insurer (ADR 0082, ADR 0084), plus SK hynix from a list kept by hand (ADR 0039) | The same. The fund moves to its newest filing once a quarter |
| No statements: the four statement tables are empty | Ten fiscal years of yearly statements first; interim periods later, but the SEC's quarterly reports before the load is built (ADR 0054). Companies with no tagged source are read last |
| One source, saved and not yet read: the yearly and quarterly reports of the companies that file at the SEC, one zip of tagged data per filing (ADR 0045, ADR 0054) | Official sources, in this order: the regulator's tagged data, the filed report in an official document store, the company's own website. One adapter per source behind one interface |
| The statement tables alone | Three layers: the documents as downloaded, the facts each document states, the normalised figures. Each is rebuilt from the one before. The normalised figures are 43, in one table of figures, one row per company, figure and period, with tables of fiscal years and share counts (ADR 0048 to ADR 0052) |
| Eight tables | Five more: `source`, `company_source` (the identifier a source knows a company by), `document` (one downloaded file), `reported_fact` (one number as a document states it) and `figure_source` (which facts a stored figure rests on). Each is added with the code that first fills it |
| Downloads under `data/sources/`, by who served them and under the source's own numbers: the fund's filing and the SEC's yearly and quarterly reports | The same shape for every source. The downloaded files are the lasting layer, and a load fills the tables from them |
| A holding line says in which currency the fund holds a share, and by its SEDOL on which market (ADR 0044). Nothing else says where a security trades | No listing until the source of prices is known. A ticker is asked from OpenFIGI when a source needs one to find a company, and is not stored |
| Two migration files | Numbered files after them, as before |
| No agents | Agents written against the Claude API find a document, read an untagged one and look into a finding; code checks every answer before it is stored |

The order of work is in ADR 0038. Its step 5, the SEC, is done in three parts (ADR 0045): save the filings, analyse them, then write the rules and the reports. The first part is built. No request is made to EODHD.

## Components

| Component | Package | What it does | Status |
|---|---|---|---|
| Database | `pyvalue.db` | Opens the SQLite file, applies migrations, owns every SQL statement | Built: connections, migrations, the unit of work, and a repository for every table: `company`, `instrument`, `fund`, `holding`, and the four statement tables of ADR 0029: `reporting_period`, `income_statement`, `cash_flow_statement` and `balance_sheet`. A repository gets a method when a component first needs it |
| Command line | `pyvalue.cli` | Thin commands that call the components | Built: `pyvalue db migrate`, `pyvalue universe load`, `pyvalue sources download`. A command that runs for a while shows a progress bar, redrawn in place (`pyvalue.cli.progress`). The download shows two, one after the other: one for the lists, one for the filings |
| Universe load | `pyvalue.universe` | Gets the SEC holdings filing of the iShares MSCI World fund through `pyvalue.sources`, reads it through the sponsor's adapter, records the fund and the share lines that were loaded in `fund` and `holding`, and fills `company` and `instrument`, applying the decisions files on securities kept out, on securities added by hand, on legal-entity identifiers, on company names and on receipts read as their ordinary share (ADR 0039, ADR 0044, ADR 0017, ADR 0021, ADR 0022, ADR 0006, ADR 0009 to ADR 0015, ADR 0023) | Built |
| Settings | `pyvalue.config` | Reads `private/config.toml` | Built: the SEC contact line |
| Statements | `pyvalue.statements` | pyvalue's own view of a company's statements, and the load that makes them: the 45 figures under pyvalue's names, the mapping file of tags to figures, how a year's rows are made from what each report states, the rules that work a figure out from others, the checks that judge a figure by itself, and the load that fills the documents, facts and figures from the saved reports (ADR 0048 to ADR 0066) | Built: `pyvalue statements load` reads the SEC's saved reports in parallel and writes every company in one transaction, with a findings file. The mapping file holds the rows the author reviewed on 2026-12-07 (ADR 0056), and from the first full run three rows for Edison International (ADR 0057) and two sign rows, for NetApp and ICL Group. A sign a report types reversed is turned where its own arithmetic shows it (ADR 0059). Net interest expense is read only from a line of the income statement (ADR 0060), and such a line typed with the reverse sign is turned where the report's own sum shows it (ADR 0061). The amortization of intangibles that a report's sum adds beside depreciation and amortization is part of that figure (ADR 0062). A figure that cannot be negative has no negative row: a difference within rounding is zero (ADR 0063), and a period that would be negative by more is inside a longer row (ADR 0064). The second pass works a figure out for the shortest period that every input's rows add up to (ADR 0065) |
| Sources | `pyvalue.sources` | Everything that is downloaded: the one package that makes a request (ADR 0047). One adapter per source: find the company, list its filings, download them, read the tagged facts (ADR 0038, ADR 0041) | Built in part: the SEC's yearly and quarterly reports are found, listed and downloaded (ADR 0045, ADR 0054), and a saved report is read without a request: its facts, the lines of its statements and its sums (`sources/xbrl/`, `sources/sec/reading.py`, ADR 0055). For US companies, every report is saved with the pages a person reads (ADR 0069, ADR 0088), and a saved page is read into lines of text, a web page or a PDF, with the tags a newer report carries inside its page (`sources/pages/`, `sources/sec/documents.py`, ADR 0070); the agent of the proof of concept searches and reads them through two tools. Not built: the other sources, and the interface they share, which is written when a second source gives it a second case |
| Agents | | Find a document, read an untagged document, look into a finding; each a call to the Claude API whose answer code accepts or refuses (ADR 0038) | Designed, not built |
| Proof of concept of an agent | `pyvalue.poc` | A trial on 36 US companies, the seven it was built on and 29 of the 30 drawn on 2026-12-20 (ADR 0077, ADR 0082, ADR 0084), beside the statements load and without changing it: a plain load into quarter rows, a check of what the screen's gates read, and an agent that answers each problem with a row code accepts or refuses (ADR 0068) | Built on 2026-12-17: `pyvalue poc check`, the plain load of quarter rows and the check, and `pyvalue poc fix`, the agent, each with its files under `data/poc/`. The agent was run on three models that day. On 2026-12-18 it got two tools that read the saved pages, rows that name a part of a breakdown, and answers that quote a number from a page (ADR 0070), and was run again after each. On 2026-12-19 the plain mapping was widened to leave out as little as it can, and the load reads a way of it from the figure's own statement first (ADR 0071). On 2026-12-20 the check got a fourth doubt, for an amount that leaves out a line a report states only by a breakdown (ADR 0072), and the cap of a reply became a setting of a run, with the ledger knowing the higher prices of a long prompt (ADR 0074); after twelve runs at four efforts the author chose Claude Haiku 5.5 at high effort with a reply of at most 16,000 tokens for the trial to go on with (ADR 0075). The same day the debt-service gate got a last reading for a company that prints no interest line: a 44th figure, the non-operating line, with a row in the trial's mapping only (ADR 0076). The same day the trial was widened to 30 more US companies, drawn evenly over the SEC's numbers and measured by a sample of amounts read in the pages they filed (ADR 0077). On 2026-12-21 cost of revenue got an economic meaning for the agent: the lines wholly a cost of what is sold, where a company prints its costs one by one (ADR 0078). The same day debt the agent answered is not printed became zero for the screen, and with it the interest of such a company (ADR 0079, ADR 0080), and four of the 30 left the trial when custody banks and asset managers left the universe (ADR 0082). The same day the gross-margin gates came to read operating margin for a company the agent answers prints no gross profit, such as a payment network or an exchange (ADR 0083), and Ares, Blackstone and Carlyle came back to the universe and the trial with the asset managers (ADR 0084), and gates 12 and 14 came to read a 45th figure, working capital added, from the cash-flow statement in place of current assets and current liabilities (ADR 0085), read since 2026-12-22 from the lines the report's own sum adds (ADR 0086). The same day the agent got a tool that shows a total's lines over ten years, `show_sum`, and `search_pages` came to search every yearly report at once (ADR 0087). The same day a run came to work several companies at the same time, each by one agent and eight where it is not told, with the cases of one company still one after another; a company is read when its turn comes and let go when it is done, and one that fails is listed while the others are worked (ADR 0089). On 2026-12-23 a company that changed its SEC number came to be read under its former number too (ADR 0090), and `pyvalue poc fix --all-us` came to work every US company of the universe in place of the trial's 36: the list is made when a run starts, from the universe and the SEC's saved lists, with no request (ADR 0091). The same day a gate came to read an input's newest fiscal year where its newest twelve months cannot be formed, with a fifth kind of row for the agent to say that a quarter of them is in no report (ADR 0092); EBIT came to be worked out without an interest income the agent answered is not printed (ADR 0093); and a company whose debt total is zero came to pay no interest for the screen (ADR 0094). The same day seven changes took up the 72 gates still open at 25 companies that are not young: the newest twelve months are also formed from the years to date (ADR 0095), a quarter that a quarterly report tags as a fiscal year is not read (ADR 0096), a balance is read on the days beside a balance sheet, from a tag or a page, and a dash is quoted as nothing (ADR 0097), a negative amount is a problem only where the newest report states it (ADR 0098), a quarter two years to date make negative is a doubt the agent can settle (ADR 0099), the gross-margin gates read the operating margin where some years print no gross profit (ADR 0100), and a case may take 32 requests and a reply 64,000 tokens, with the model told its requests and the prompt at version 13 (ADR 0101). The same day, after four companies were found to pass gate 3 on a gross profit made with one or two lines of their costs, the plain mapping came to add a health insurer's benefit expense to the cost line beside it (ADR 0102), and a gross profit made with under 30% of the operating costs, where no line states it, became a doubt the agent settles, with the prompt at version 15 (ADR 0103). On 2026-12-23 and 2026-12-24 the figures the samples had found wrong with nothing raising them each became a check or a wider one: a line left out beside other lines stated by part, or read for the company where that amount is one part (ADR 0104); a gross profit read from lines that are not the company's cost of sales, with every utility read by its operating margin (ADR 0105); debt answered "not printed" in a period with interest (ADR 0106); a net interest figure beside an income statement that prints interest gross (ADR 0107); a company's own total of its working capital changes read alone (ADR 0108); and a line the mapping names that stands beside the one read, as the amortisation of intangibles beside depreciation (ADR 0109), with the prompt at version 20. The same turn read the first random sample of the whole run against the pages: 59 of 60 figures agree. On 2026-12-24 a second round took up what that sample and a sample of 100 older years left: a debt total beside liabilities held for sale is a doubt (ADR 0110); a year a last resort is stated for only by a part is asked about (ADR 0111); a company whose newest quarterly reports are on another basis than its newest yearly report, after a spin-off, is read up to the report before them, by `pyvalue.poc.basis` in front of the load and the check (ADR 0112); and a balance read from a note past the lines of the balance sheet is a doubt (ADR 0113), with the prompt at version 23. The same day the author answered four questions the round had left: no gate is worked out for a company on two bases until its next yearly report (ADR 0114), a group whose large businesses print one line of all their expenses is read by its operating margin (ADR 0115, prompt 24), Liberty Media's tracking share is left out of the trial, which then reads 406 US companies (ADR 0116), and Evergy is read under its predecessor's SEC number too. Then a gate was made to wait only for what it reads (ADR 0117), a third sample read a figure at each company no sample had reached, and working capital added lost the lines that are no change in it (ADR 0118). The author answered two more questions: working capital added is the lines of the statement's own section (ADR 0119), and a year-end balance may be quoted from a yearly report without tagged statements (ADR 0120). Last, where a section ends is read from the page's layout (ADR 0121), after the page reader was found to miss the padding most pages write. 4,941 of the 5,278 gates of the 406 can be worked out, and the 337 that cannot are 294 for a company's age, 39 for two bases and four for an amount no report the trial reads prints. The results are in `docs/poc-agent.md`, and what follows from them is not decided |
| Prices, metrics, screens | | | Not designed yet |

## How the components fit together

```mermaid
flowchart LR
    cli["Command line<br/>pyvalue.cli"]
    universe["Universe load<br/>pyvalue.universe"]
    statements["Statements load<br/>pyvalue.statements"]
    poc["Proof of concept<br/>pyvalue.poc"]
    db["Database<br/>pyvalue.db"]
    sources["Sources<br/>pyvalue.sources"]
    file[("data/pyvalue.db")]
    saved[("data/sources/")]
    sec(("sec.gov"))
    figi(("openfigi.com"))

    cli --> db
    cli --> universe
    cli --> sources
    cli --> statements
    statements --> db
    statements --> sources
    cli --> poc
    poc --> statements
    poc --> sources
    poc --> db
    universe --> db
    universe --> sources
    sources --> db
    sources --> sec
    sources --> figi
    sources --> saved
    db --> file
```

An arrow means "calls". Nothing calls back up the arrows. The proof of concept of ADR 0068 reads saved reports through the sources and takes the statements' figure names, period arithmetic and pure checks; of the database it uses only the name of how a row was found, and it opens none. For a run on every US company it asks the sources which companies those are, and they read the universe (ADR 0091). The statements load reads the saved reports through the sources component, which finds them without a request, and writes the documents, facts and figures (ADR 0055). The sources component reads the universe from the database and writes nothing to it. Only the sources component makes a request: the universe load gets the fund's filing through it (ADR 0047). Six small modules are left out because more than one package needs them: `pyvalue.errors`, the base of pyvalue's own errors; `pyvalue.config`, the settings, which the command line alone reads; `pyvalue.identifiers`, the checks of an ISIN, of a legal-entity identifier and of a SEDOL; `pyvalue.csv_file`, the reader every committed file starts with and the writer of every generated one; `pyvalue.decision_file`, what the decisions files share; and `pyvalue.side_by_side`, the one loop for work that is done several at a time, which the download and the agent's run use (ADR 0088, ADR 0089). None of them imports a package.

Inside `pyvalue.universe` three sub-packages hold the groups its modules fall into (ADR 0047): `filing` gets the fund's pinned filing and reads it, `decisions` holds the decisions files with the reader of each beside it, and `load` holds the load along its three parts: sorting the lines, placing each with its company, and recording the fund and its lines. Inside `pyvalue.sources`, `sec` holds the first source and `decisions` its decisions file; `xbrl` reads the format the tagged sources share, and `pages` reads a page a company filed, a web page or a PDF, into lines of text; what every source shares sits beside them.

The pattern for database access is Repository with Unit of Work (ADR 0008). The working rules are in [ADR 0008](adr/0008-repositories-and-unit-of-work.md).

## Rules

| Rule | What it means |
|---|---|
| One home for database access | Only `pyvalue.db` imports `sqlite3`, holds a connection or contains SQL. A test enforces the import rule. |
| One repository class per table | Each table has one class in `pyvalue.db` that owns it. Every statement that reads or changes the table is a method of that class, and it returns typed, immutable records. |
| A unit of work owns the transaction | A component asks `pyvalue.db` for a unit of work and reaches the repositories through it. What it does inside is committed together or rolled back together. Repositories never commit, and components never see a connection. |
| Ids downstream | Code past the entry point works with row ids. An ISIN, a ticker or an exchange code is turned into an id once, at the boundary where it comes in. |
| Dependencies point one way | The command line calls the universe load, the sources and the database. The universe load calls the sources and the database. The sources call the database. Nothing calls back, and `pyvalue.db` and `pyvalue.statements` call no other package. A test lists the arrows; a new one is a decision (ADR 0047). |
| One package downloads | Only `pyvalue.sources` makes a request, and only its `http.py` imports the network libraries. A component that needs a downloaded file asks it. A test enforces the import rule (ADR 0047). |
| One module asks a model | Only `pyvalue.poc.agent.model` imports Anthropic's library. It asks a model and downloads nothing; every other module, and every test, speaks records of pyvalue's own. A test enforces the import rule (ADR 0068). One client serves every conversation, also those of agents that work side by side, and a failed request is made five times in all (ADR 0089). A reply is streamed and taken whole at its end, the most tokens it may be is a setting of the run, and the module holds each model's prices, with a second list where a long prompt costs more (ADR 0074). |
| The top level is for what is shared | A module sits directly under `src/pyvalue/` only while two or more packages need it; `pyvalue.config` is the exception. A test enforces it, so a shared module does not stay at the top when its other users are deleted (ADR 0047). |
| One door into the database | Other packages import from `pyvalue.db` itself, never from a module inside it. What they get is `Database`, the records and the errors. A test enforces it. |
| Errors a person can fix are pyvalue's own | They derive from `PyvalueError`. The command line prints such an error as one line and exits with status 1. |
| Transactions are explicit | Connections are opened without implicit transactions, so nothing is committed except where a unit of work, or the migration run, says so. |
| Foreign keys are always on | Every connection is opened with enforcement on, and opening fails if SQLite cannot enforce them. |

## The universe, as built

The load reads the SEC holdings filing of one fund, the iShares MSCI World fund, through the sponsor's adapter. Nothing else is read: no file of the sponsor's own.

| Step | What happens |
|---|---|
| The filing | Downloaded once from the SEC, through `pyvalue.sources`, checked against the pin before it is written, and kept as a file; every later run reads the file |
| The adapter | Turns the filing's lines into the lines the load reads. It knows what iShares puts into the fields the form leaves open: the identifier labelled "Internal" is the SEDOL of a line that is not a US one. It stops the load if that stops being so |
| The lines | A share line fills `company` and `instrument`. Debt, derivatives and lines without a valid ISIN are left out |
| A depositary receipt | Recognised by the filer's label or by wording. It is left out when the company's own share is in the fund, and stands for the company when it is the company's only line |
| The record | The fund, and each line that was loaded, are stored in `fund` and `holding`. A line that was not loaded is listed in an output file instead |
| The hand-kept list | A security no fund holds gets a company and an instrument after the fund's lines, by the same joins, and no holding line |

Five decisions files correct what the rules work out:

| File | What a row does | Rows today |
|---|---|---|
| `excluded.csv` | Keeps a security out: funds and property trusts (ADR 0023), banks, insurers and other lenders (ADR 0039), custody banks, investment banks, brokers and asset managers that carry a life insurer (ADR 0082, ADR 0084), and what is not a share | 676, of which the fund meets 218 |
| `added.csv` | Adds a security no fund holds (ADR 0039) | 1: SK hynix |
| `lei.csv` | Chooses between legal-entity identifiers two funds file | None: one fund is read |
| `name.csv` | Gives a company its name where a fund files a placeholder | None: iShares files no placeholder |
| `ordinary_share.csv` | Reads a depositary receipt as its ordinary share | None: pairing waits for prices (ADR 0044) |

The rows of `excluded.csv` that the fund does not meet were written for the Vanguard universe. They stay: a property trust that enters the fund at a later move is then kept out without being classified again.

The records are ADR 0039 and ADR 0044 for the fund and how its filing is read, and ADR 0006, ADR 0009 to ADR 0015, ADR 0017, ADR 0021, ADR 0022 and ADR 0023 for the rules. ADR 0016's two Vanguard funds, and ADR 0020's reading of Vanguard's own name for a security, are superseded.

## The download of the SEC's yearly and quarterly reports, as built

`pyvalue sources download` saves files and writes no table (ADR 0045, ADR 0046, ADR 0054, ADR 0069, ADR 0088). It can be run again at any time and fetches only what is missing.

| Step | What happens |
|---|---|
| The universe | The securities and their companies are read from the database |
| The lists | The SEC's quarterly indexes since 2016 say who filed what. A finished quarter's index is fetched once; the current quarter's on every run, until its own header states the quarter's last day. The SEC's list of tickers is fetched on every run |
| The ticker | OpenFIGI is asked for each security's US ticker, once. It is sent ISINs and nothing else |
| The company | The ticker gives the SEC's number. A number counts only when the indexes show a yearly report under it; its quarterly reports are taken with it, never on their own. A row of `identifier.csv` adds a number code cannot find, and never takes one away |
| The filings | The yearly forms 10-K, 10-KT, 20-F and 40-F, and the quarterly form 10-Q (ADR 0054), with the amended form of each, filed since 1 January 2016. Foreign companies' interim reports (6-K) carry no tagged statements and are not taken |
| One filing | The SEC's listing of the folder is fetched, then the tagged files it names: the data file, the company's schema, four companion files. Each is checked to be what its name says. All of it is saved as one zip, whole or not at all |
| A filing without tagged statements | It has no data file, or a data file that tags the cover page and no fact of a statement; code tells by reading the data file. Its statements are in the pages, which an agent will read, so the pages the company filed are saved in the same zip: every web page and PDF, and the SEC's page that says which file is the report and which is which exhibit. Images are not saved (ADR 0046) |
| A filing with tagged statements | Its pages are not saved, unless it is a US company's. One can be fetched under the same filing number on the day a check needs it |
| A US company | Every 10-K, 10-KT and 10-Q of a company whose every ISIN begins with `US` is saved with its pages, tagged statements or not: the same pages, by the same rule, in the same zip (ADR 0069, ADR 0088). The command line hands the download this rule on every run |
| A report saved before without its pages | It gets them added when it should have them. The SEC's listing in its zip names them, so only the pages are fetched; the zip is written again with the files it had, each checked against its checksum, and the day those were fetched stays (ADR 0088) |
| `--poc-only` | The run downloads filings for the proof of concept's 36 companies alone, and what the others filed since the last run waits for a run without the flag (ADR 0069) |
| The zip's description | Says whether a data file of the zip tags statements, since pages no longer mean that none does (layout 2). A zip saved before 2026-12-18 is of layout 1 and is read by the rule it was written under: a data file and no page |
| A failure | A request is tried three times. A filing that still fails is listed and tried again by the next run. Ten failed filings in a row stop the run: no further one is started, and those under way end |
| The output | How each security was found, and what is saved for each yearly and quarterly report |

Eight filings are downloaded side by side. Together they make at most eight requests a second to the SEC, which allows ten (ADR 0088). Those to OpenFIGI are made one at a time, one every 2.6 seconds.

## Statements, as designed

Of the statements only the download of the first source is built (see above). The design is in these records:

| Topic | Decision | Record |
|---|---|---|
| Where statements come from | Official sources, each read through an adapter; agents for what code cannot read | ADR 0038 |
| What is collected first | Ten fiscal years of yearly statements, tagged sources before documents; the SEC's quarterly reports of the same ten years before its load is built | ADR 0040, ADR 0054 |
| How it is stored | The downloaded files; the tables `source`, `company_source`, `document`, `reported_fact` and `figure_source`. The four statement tables are replaced by ADR 0052 | ADR 0041 |
| Where downloads are kept, and how the first source is started | `data/sources/`, one zip per filing under the source's own numbers; the SEC in three parts: save, analyse, then rules and reports | ADR 0045 |
| What the statements are normalised to | 45 figures, each with one meaning; a figure read two ways is kept as two. The 44th is the non-operating line, which the debt-service gate reads where a company prints no interest line; the 45th is working capital added, the change the cash-flow statement prints, which owner earnings subtract | ADR 0048, ADR 0076, ADR 0085 |
| How tags become figures | A committed mapping file the author reviews, a company's own tag as a row naming it, the filing's own sums choosing the total; a second pass works out what no tag states from the figures | ADR 0049 |
| Periods | In-period rows made from the year to date; the newer report always wins; trailing twelve months sums the newest rows that make 12 months | ADR 0050 |
| What is kept as a fact | Also a main-statement line shown only split up, with its breakdown | ADR 0051 |
| The tables of figures | One table of figures, a table of fiscal years, a table of share counts, and views | ADR 0052 |
| What the load settles and reports | Code settles what needs no judgement; a mapping row, a person or an agent the rest; four checks stay | ADR 0053 |
| The SEC's quarterly reports | Ten years, downloaded before the load is built | ADR 0054 |
| How the load reads the SEC's reports and runs | Periods a report states; fiscal years and quarterly rows from year-to-date figures; one tag per figure; the mapping file's place and columns; one run from the files, all or nothing | ADR 0055 |
| The mapping file's rows | The author's answers on the rows that gave a figure another meaning; a row may count only where its figure's statement shows the line; a part another part takes away is added back; the group's total equity as a seventh rule | ADR 0056 |
| A company's row against a standard row | Where a company's own row makes a tag a part of a figure, the standard row by which the tag states the figure does not apply to it; Edison International's income for common shareholders, with its own preferred dividends added back | ADR 0057 |
| Which of a report's sums are checked | Only a sum whose every part the report gives an amount for; a part left out is not read as zero | ADR 0058 |
| A sign a report types reversed | Pretax income less income tax is net income. Where that holds only with one sign turned, and a second column of the report or another report of the company agrees, the load turns the sign and marks the figure `sign_corrected`. Two reports with opposite signs that nothing settles are reported as `sign_differs` | ADR 0059 |
| Where net interest expense is read | Only where the income statement shows the line: the five rows of the mapping file that state it are marked `on_statement`. In a note a net-interest tag is often another interest line, such as the company's interest income | ADR 0060 |
| A net-interest line typed with the reverse sign | The profit sum does not name the line, so the report's own sums are asked: a column says "turned" where a sum that names the line holds only with it turned. The load turns the line where two columns of a report say so and none holds as typed, or where another report of the company proves the opposite sign. For net interest only: on other lines a report's sum is sometimes defined with a wrong weight | ADR 0061 |
| A line beside the one that states a figure | A third kind of row in the mapping file, `beside`: the tag is added to the figure a tag states, where one sum of the report adds both lines with the same sign. One row has it, the amortization of intangibles beside depreciation and amortization. Without a sum nothing is added, as for a line in a note | ADR 0062 |
| A small negative made by subtraction | Where a figure cannot be negative, a negative difference no larger than the rounding of the two year-to-date amounts it is made from is zero, and nothing is reported | ADR 0063 |
| A larger negative made by subtraction | Where a figure cannot be negative, a period whose amount would be negative by more than that rounding has no row of its own. A year-to-date amount that a later one falls below is not used, so the period is joined with the one before it into one longer row; a year's first period is joined with the one after. The finding names the period and the amount as before | ADR 0064 |
| A figure worked out over a longer period | For a period, a figure's amount is its row for that period, or the sum of its rows that make the period up exactly, in one currency. The second pass takes the periods of the company's rows from the shortest, and never works a figure out over a period that one of its rows already covers in part. A company that states interest income only for the year gets its EBIT for the year, and one with every input by quarter keeps its quarters | ADR 0065 |
| EBIT of a company that prints interest as one net line | Where pretax income plus interest expense less interest income gives no EBIT, EBIT is pretax income plus net interest expense. The first way runs over every period first, and the second fills only the periods no row of EBIT covers. Interest income a report does not print is never counted as none | ADR 0066 |
| The pages a person reads, for a report with tagged statements | Every report of a US company is saved with its pages, in its zip. The zip's description says whether statements are tagged, and the reader of a report opens the tagged files only | ADR 0069, ADR 0088 |
| A proof of concept of an agent | A plain pipeline beside the load, which stays as it is: yearly and quarterly reports into quarter rows, a check by gate, and an agent whose answer is a row that names lines and holds no amount. Code keeps a row only when its check holds. ADR 0067, the agent on every company, stays proposed until this trial's numbers | ADR 0068 |
| What the agent's answer may rest on | The agent decides a figure's amount by naming where each number is, and code reads and adds them: a tag for the whole company, then a tag for a part of the company where a line is given only by a breakdown, then a number printed in a saved page where no tag gives it. Two tools read the pages, web pages and PDFs. Built on 2026-12-18 in four steps, each with a run of the agent recorded in `docs/poc-agent.md` | ADR 0070 |
| The trial on 30 more companies | The trial's companies were 37: the seven, and 30 US companies drawn evenly over the SEC's numbers, a fresh sample nothing was tuned on. Their reports are saved with their pages, one run of the agent works all of them, the answer key stays the seven's, and the 30 are measured by a sample of amounts read in the filed pages. Since 2026-12-21 they are 36: Northern Trust, Ares, Blackstone and Carlyle left the universe, and the trial with it (ADR 0082); the three asset managers came back the same day (ADR 0084), and nothing was drawn in place of Northern Trust | ADR 0077, ADR 0082, ADR 0084 |
| Cost of revenue of a company that prints its costs one by one | In the trial, the sum of the lines that are wholly a cost of making or delivering what is sold, labor included; a mixed line is left out; absent only where the business has no such cost. The agent's meaning; the plain mapping and the statements load are unchanged | ADR 0078 |
| Debt answered "not printed" | Zero for the screen: a company without borrowings prints no debt line. Only debt, only on the agent's answer; the load keeps it absent | ADR 0079 |
| Interest of a company without debt | Zero for the screen where debt is answered "not printed" and no interest line or non-operating line serves; a printed interest line is read as printed | ADR 0080 |
| A line EBIT lacks | Where a gate reads operating profit and neither the operating line nor EBIT has an amount, the trial's check raises the line of EBIT that has none, so the agent is asked for it | ADR 0081 |
| A company that changed its SEC number | In the trial, its reports are those saved under any of its numbers, a filing under two of them once. The number it files under today names it in every file | ADR 0090 |
| The agent's run on every US company | `pyvalue poc fix --all-us` works each company of the universe whose every ISIN begins with `US`, that is found at the SEC, and of which a 10-K is saved. The list is not kept anywhere: it is made from the universe and the saved lists when a run starts. A company of the trial keeps the trial's name | ADR 0091 |
| The newest period of a gate | In the trial, an input's trailing twelve months; where they cannot be formed, its newest closed fiscal year, input by input, and the scorecard says which. The check still asks about the twelve months; the agent settles it with a row `quarters_missing`, which changes no amount and holds to the last day it names | ADR 0092 |
| EBIT without a printed interest income | In the trial, pretax income plus interest expense where the agent has answered that the company prints no interest income, and only where no net interest line gives EBIT. The figure itself stays absent | ADR 0093 |
| Interest of a company whose debt is zero | Zero for the screen, as where debt is answered "not printed", where no interest line or non-operating line serves | ADR 0094 |
| The newest twelve months of a flow | In the trial, the sum of its newest rows that make twelve months; where those cannot be formed, the newest fiscal year plus this year to date less the same stretch of the year before, as the newest report gives it. Kept beside the rows, never among them | ADR 0095 |
| A quarter tagged as a fiscal year | In the trial, a quarterly report's amounts for a closed fiscal year are not read where they are the amounts it gives a shorter period that begins with the year. Any other year a quarterly report states again is read, and wins | ADR 0096 |
| A balance beside the balance sheet | In the trial, a report states balances also for the days that open or close a period of its other statements: the plain mapping reads the balance sheet's lines there, a row of the agent any tag, and a page amount may be for such a day. They fill a day with no amount and never replace one. A dash quoted from a table's cell is zero | ADR 0097 |
| A negative amount a report states | In the trial's check, a problem where that report is the newest that states the period | ADR 0098 |
| A quarter two years to date make negative | In the trial's check, a doubt of its own kind, `negative_quarter`, which "right as loaded" settles; an amount a report states negative stays impossible | ADR 0099 |
| Gross profit printed in some years only | In the trial, the gross-margin gates read operating profit for every period they read, where each period without gross profit is answered "not printed" | ADR 0100 |
| The limits of a case | 32 requests, and a reply of at most 64,000 tokens where a run does not say; the model is told the number, and again from four left | ADR 0101 |
| A health insurer's cost of revenue | In the trial's plain mapping, a cost-of-sales line plus the benefit expense where a report states both: five ways, each one cost tag with the benefit tags beside it, every tag asked for. A benefit expense alone is left to the agent | ADR 0102 |
| A gross profit made with a small part of the costs | In the trial's check, a doubt of its own kind, `small_cost`: no line states the gross profit, and the cost it is made with is under 30% of revenue less operating profit. Judged for the ten fiscal years and the newest twelve months. "Right as loaded" settles it; "not printed" takes the figure away, and the gates read the operating margin | ADR 0103 |
| A line left out beside other lines by part | In the trial's check, `line_left_out` works a report's sum out also where another of its lines is stated only by a breakdown, split one way; a line with no amount for the period, and a subsidiary's line, count as nothing. A line read for the company is left out in part where the sum holds only with the line's parts. For working capital added the lines are those the report's own sum of operating cash flow adds. A fiscal year is judged by the yearly report's amount | ADR 0104 |
| A gross profit read from lines that are not the company's cost of sales | In the trial's check, `small_cost` is raised also where the income statement prints a line of the company's staff or of operation and maintenance that the cost leaves out, whatever the cost's size, and where a cost under 60% of the operating costs is not read from lines the company calls its cost of sales for the whole company. The check reads the statement's labels for these two tests. A utility is answered "not printed", and read by its operating margin | ADR 0105 |
| Debt answered "not printed" in a period with interest | In the trial's check, a doubt of its own kind, `interest_without_debt`, where the period that ends on the day has interest of a million or more. An amount for the day ends it, or "right as loaded" for the debt total | ADR 0106 |
| A net interest figure beside gross interest | In the trial's check, a problem of its own kind, `net_beside_gross`: net interest expense read from beside the income statement, in a period whose statement prints interest expense. Only "not printed" for the net figure ends it. A page amount for an interest line is refused where the table's row is called net | ADR 0107 |
| A company's own total of working capital | In the trial's load, working capital added is the company's own total of its working capital changes alone, where the report's own sum of operating cash flow adds one: a tag that ends `IncreaseDecreaseInWorkingCapital` | ADR 0108 |
| A mapped line beside the one read | In the trial's check, `line_left_out` is raised also for a line the plain mapping names in another of its ways, which the figure's own statement states for the company and a sum of that statement adds beside a line that was read, with the same sign. Not for working capital added | ADR 0109 |
| Debt beside liabilities held for sale | In the trial's check, a doubt of its own kind, `debt_held_for_sale`: the balance sheet of a report the debt total rests on prints liabilities held for sale, or of a disposal group, of a fifth of that total or more. "Right as loaded" settles it, or a row that reads the debt total on the day. A row for it that covers another day is refused | ADR 0110 |
| A year a last resort is stated for only by a part | In the trial's check, `comes_and_goes` is raised for a fiscal year in which a last resort has no amount, where a report states a tag of the figure for that year only for parts of the company and the figure has an amount in another of the ten years. Otherwise a last resort is not judged for coming and going (ADR 0076) | ADR 0111 |
| The reports a company is read from | The trial reads a company up to its newest report on the basis of its newest yearly report: `pyvalue.poc.basis` leaves out the quarterly reports from the first one that states last year's revenue otherwise, by more than 5%, before the load, the check and the agent see them. `pyvalue poc check` names each company read so | ADR 0112 |
| A company on two bases | In the trial's scorecard, no gate of a company is worked out where reports were left out for their basis (ADR 0112): each gate says why, until the next yearly report | ADR 0114 |
| A group with a railroad or a utility inside | In the trial's prompt: where the businesses whose one line of expenses is left out of the cost make a tenth of revenue or more, the agent answers that no gross profit is printed, and gates 3 and 4 read the operating margin | ADR 0115 |
| US companies the trial does not read | `LEFT_OUT` in `pyvalue.poc.companies`, by the SEC's number: Liberty Media, whose share in the universe is a tracking share | ADR 0116 |
| What holds a gate | In the trial's scorecard, a doubt holds a gate only where the gate reads the period it is about; the price gate reads debt and cash on the newest day alone; debt service needs no interest line where leverage can be worked out and is at most 1.5 | ADR 0117 |
| A working-capital line outside the statement's changes | In the trial's check, `off_statement` is raised for working capital added in a fiscal year where it takes lines the cash-flow statement prints outside its own heading of changes in assets and liabilities, a twentieth of the figure or more, a remainder "other" apart. Three kinds more are left out of working capital by the tag's words: loans originated for sale, a tax receivable agreement, share-based compensation | ADR 0118 |
| What working capital added is | The lines a cash-flow statement prints in its section of changes in operating assets and liabilities, whatever their tags, and none outside it; never a pension or benefit plan's line. The trial's check raises `off_statement` for a line taken from outside the section and `line_left_out` for a line of it not read, by the statement's outline; the load leaves pension and customer-financing lines out by the tag's words; code refuses a row that names such a line or a line with one it is a part of | ADR 0119 |
| A yearly report without tagged statements | `pyvalue.poc.filings` gives it as a report with no amount (`Report.pages_only`); the agent may quote a balance from its pages for the last day of a fiscal year that no tagged report gives the figure for | ADR 0120 |
| A page's indentation | `pyvalue.sources.pages` keeps how far in a page sets each row of a table (`PageLine.indent`, in points, from the styles of the cell and of what is in it, a padding given for all four sides included, and from an empty cell before the row's words), and the agent's page tool shows it: the lines of a statement's section stand in under its heading | ADR 0119, ADR 0121 |
| Where a statement's section ends | `pyvalue.poc.section` reads the section of changes in assets and liabilities off a yearly report's page: the rows set in under a heading that speaks of changes, in the first table that holds the total of operating cash flow. It answers only where the page says so. The check of working capital goes by it before the tagged outline, and "right as loaded" does not settle a doubt raised from it | ADR 0121 |
| A balance read from a note past the balance sheet's lines | In the trial's check, `off_statement` is raised also for a balance whose report shows none of its tags on the balance sheet, where that balance sheet prints other lines the mapping names for the figure that do not add up to it within 5% | ADR 0113 |

The figures that were read in companies' own reports while the statements came from EODHD are kept as test cases for the new sources: [`docs/readings/`](readings/README.md) and [`docs/statements.md`](statements.md).

## Where things live

| Thing | Place | Committed |
|---|---|---|
| The database | `data/pyvalue.db`, relative to the folder pyvalue is run from. `--db PATH` points a command elsewhere | No |
| The downloaded SEC filing | `data/sources/sec/funds/`, one file per filing, named by the fund's code and the filing number (ADR 0045) | No |
| The load output | `data/reports/universe/lines_not_loaded.csv` and `data/reports/universe/cases_for_agent.csv`, rewritten by every load (ADR 0045) | No |
| The SEC's lists | `data/sources/sec/lists/`: one quarterly index per quarter since 2016, as the SEC served it, and its list of tickers | No |
| The yearly and quarterly reports | `data/sources/sec/filings/<the SEC's company number>/<its filing number>.zip`: the tagged data of one filing, with a description of the download and the SEC's listing of the folder inside (ADR 0045). For a filing without tagged statements, the company's pages as well (ADR 0046), and for every report of a US company (ADR 0069, ADR 0088). A page is read out of the zip under the SEC's name for it: `unzip -p <zip> <page>` | No |
| OpenFIGI's answers | `data/sources/openfigi/tickers/US/`, one file per security | No |
| The download's output | `data/reports/sources/sec/securities.csv` (how each security was found at the SEC) and `filings.csv` (what is saved for each yearly and quarterly report), rewritten by every run | No |
| Identifiers code cannot find | `src/pyvalue/sources/decisions/identifier.csv`, one row per security, shipped inside the package: the identifier a source knows the company by (ADR 0041, ADR 0045). It holds 22 rows, all for the SEC, approved by the author on 2026-12-07: seven companies code does not find, eleven former numbers of companies it finds, and four companies that filed there for some years | Yes |
| Migrations | `src/pyvalue/db/migrations/`, one numbered SQL file each (ADR 0007, ADR 0042) | Yes |
| Securities added by hand | `src/pyvalue/universe/decisions/added.csv`, one row per security no fund holds, shipped inside the package. A row states the company's name and its legal-entity identifier itself (ADR 0039, ADR 0044) | Yes |
| Decisions on legal-entity identifiers | `src/pyvalue/universe/decisions/lei.csv`, one row per security, shipped inside the package (ADR 0010). A row names only an identifier a fund filed (ADR 0011) | Yes |
| Decisions on company names | `src/pyvalue/universe/decisions/name.csv`, one row per security, shipped inside the package. For a company whose filed name is a vendor placeholder (ADR 0012) | Yes |
| Securities kept out of the universe | `src/pyvalue/universe/decisions/excluded.csv`, one row per security, shipped inside the package. The load does not load them; a database that already holds one has to be rebuilt (ADR 0013). Funds and property trusts are kept out this way (ADR 0023), and so are banks, insurers and other lenders (ADR 0039) | Yes |
| Receipts read as their ordinary share | `src/pyvalue/universe/decisions/ordinary_share.csv`, one row per receipt, shipped inside the package. The load reads the receipt's lines under the ordinary share's ISIN; a database that already holds the receipt has to be rebuilt (ADR 0015) | Yes |
| Readings from companies' own reports | `docs/readings/corrections.csv`: 977 figures and rows read in companies' reports, kept as test cases for the new sources (ADR 0038). `docs/readings/README.md` says what the columns mean | Yes |
| The record of the EODHD statements load | `docs/statements.md`: what the load that was removed stored and found, and the 365 blind readings of companies' reports. A record, not regenerated by a command | Yes |
| What the first design left behind | Nothing under `data/`. On 2026-12-06, on the author's word, the files of the EODHD code and of the Vanguard universe were deleted. Two archives on the author's backup drive hold what cannot be made again: EODHD's lists and payloads, Vanguard's holdings files, the Vanguard filings, the record of the corrections run and the review files of the old universe. The databases and the generated output are in neither | No |
| Credentials and the SEC contact line | `private/config.toml` | No |
| Table documentation | `docs/database/`, one file per table | Yes |
| How to run and keep pyvalue | `docs/operations.md`: setting up, the commands and what their output says, the quarterly move of the fund, the universe's decisions files, the settings and credentials, and the `data/` folder | Yes |
| The words for a company's statements | `docs/glossary.md`: report, line, label, tag, fact, figure, amount and output, each with one meaning, agreed with the author on 2026-12-18. New text uses them so; the records keep the wording they were written in | Yes |
| What was downloaded from the sources | `docs/sources.md`: for the SEC, how the securities were found, the 22 decision rows, the yearly reports by form and by year, those without tagged statements and the pages saved for them, the quarterly reports the same way, the checks made on the saved files, and the pages of the proof of concept's seven companies. A record of 2026-12-07, 2026-12-08 and 2026-12-18, not regenerated by a command | Yes |
| What the universe holds | `docs/universe.md`: the counts, what is kept out and on what evidence, the securities by currency, the receipts, and the company added by hand. A record of 2026-12-06, not regenerated by a command | Yes |

Keep the database out of folders that a sync service copies while files are open, such as iCloud or Dropbox: a SQLite file can be corrupted there.

## The database

- **Schema.** Defined by the migration files. The tables are documented one per file under [`docs/database/`](database/).
- **Migrations.** `pyvalue db migrate` creates the database if it is missing and applies every migration it has not yet received, each in its own transaction. Applied migrations are recorded in the `schema_migration` table and are never edited afterwards. To change the schema, add the next numbered file to `src/pyvalue/db/migrations/`, update the table's file under `docs/database/`, and say in the commit message what the migration does to a local database. There are four files today. The first replaced the ten files of the first schema when the EODHD code was removed, the one time applied files were replaced (ADR 0042); every table it creates is strict (ADR 0043). The second takes four columns off `fund` and `holding` (ADR 0044). A database made by the old ten files is refused; it is set aside and a new one is created. The third creates the tables of the documents, the facts and the figures, with their views, and drops the four statement tables of ADR 0029, which were never filled (ADR 0052, ADR 0055). The fourth builds `statement_figure` again with its rows, so that it takes one more figure, and makes the views again (ADR 0076).

### How a component uses the database

```python
database = Database(path)
with database.unit_of_work() as work:
    company = work.companies.add(name=name, lei=lei)
    work.instruments.add(company_id=company.company_id, isin=isin)
# Both rows are saved here, or neither is.
```

| Topic | How it works |
|---|---|
| One module per table | `pyvalue/db/universe/company.py` holds the `Company` record and `CompanyRepository`. The record sits beside its repository. |
| Which methods exist | Only the ones a component calls. A method is added, with its test, when it is first needed. |
| Errors | The `Repository` base class turns every `sqlite3` error into a `pyvalue.db` one. A row the schema refuses arrives as `ConstraintError`. |
| A database that is not ready | `unit_of_work()` refuses a missing file, without creating it, and a database that is not at the latest schema version. The message says to run `pyvalue db migrate`. |
| After the block | The connection is closed. A repository kept from an ended unit of work raises an error. |

## Tests

| Directory | Holds |
|---|---|
| `tests/unit/` | Tests of single functions and modules. Its tree mirrors `src/pyvalue/`: `tests/unit/db/` tests `pyvalue.db` |
| `tests/regression/` | One test per fixed bug, marked `regression`. The tests it held before pinned rules of the EODHD load and went with it; since 2026-12-18 it holds the case of a row of the agent that gave a part of its sum |
| `tests/integration/` | End-to-end runs on a small checked-in dataset, marked `integration` |
| `tests/fixtures/` | Checked-in sample data: one small made-up holdings filing, with sample decisions and the output files it should give |
| `tests/conftest.py` | Shared fixtures, such as a temporary database at the latest schema version |

No test touches `data/pyvalue.db`. Every test that needs a database builds a temporary one.
