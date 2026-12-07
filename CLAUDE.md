# Repository Guidelines

## Project Description
pyvalue is a Python toolkit for value investing: a curated global stock universe, data-quality checks on fundamental data, and quality-at-a-reasonable-price (QARP) screening.

This repository is the ground-up successor to the original pyvalue (version 0.1.0). It is developed under the name `pyvalue-next` and takes over the `pyvalue` name on GitHub at cut-over. The package, import and command name is `pyvalue` throughout, so the cut-over needs no code change.

## Architecture

If this repository does not yet contain a `docs/architecture.md` file, **do not write any implementation code until you have done the following**:

1. Start a conversation with the author to understand the goals, constraints, and non-goals.
2. Propose a high-level architecture: identify the key components and how they communicate.
3. Get the author's sign-off on the high-level design.
4. Break each component down into a more detailed design before touching code.
5. Implement one component at a time, in dependency order (foundations first).
6. Write `docs/architecture.md` once the design is agreed, and keep it up to date as the project evolves.

When the architecture file already exists, read it at the start of every session before making any structural decisions.

Design decisions are recorded as architecture decision records under `docs/adr/`, one decision per file. A decision is agreed with the author before its record is written, and the record is written before the code that implements it.

**Direction since 2026-12-06 (ADR 0038).** EODHD is retired, and its code was removed the same day: the listings, the download and the load of its payloads, its client, and the tables `exchange`, `listing` and the four provider tables. Statements will come from official public sources (the regulator's tagged data, then the filed report in an official store, then the company's own website), each read through a source adapter. Agents written against the Claude API find and read what code cannot, and code checks every answer. The universe becomes 1,078 companies (ADR 0039): the iShares MSCI World fund (URTH) without funds, property trusts, banks, insurers and other lenders, plus SK hynix from a hand-kept list; the fund moves to its newest filing once a quarter. Ten fiscal years of yearly statements are collected first, tagged sources before documents (ADR 0040). The tables are agreed (ADR 0041): `source`, `company_source` (the identifier a source knows a company by), `document` (one downloaded file), `reported_fact` (one figure as a document states it) and `figure_source` (which facts a stored figure rests on); the four statement tables keep their shape. The downloaded files are the lasting layer, kept under the source's own numbers, and a load fills the tables from them. There is no listing until prices are designed (ADR 0042). **The universe load is built for the new fund** (ADR 0044): it reads the iShares filing alone, through the iShares adapter, `fund` and `holding` lost the four columns that fund cannot fill, and `holding` keeps the SEDOL, which the filing carries. The loaded universe is the 1,078 companies of ADR 0039, with one company changed on the author's word: Corebridge Financial is out and Willis Towers Watson is in (ADR 0044). **The first source, the SEC, is being built in three parts** (ADR 0045): save the filings as they are, analyse them, then write the rules and the reports. The first part is built: `pyvalue sources download` finds each company of the universe at the SEC, lists its yearly reports filed since 2016 from the SEC's quarterly indexes, and saves the tagged data of each as one zip under `data/sources/sec/filings/`. For a report without tagged statements it also saves the pages the company filed, for an agent to read later (ADR 0046). It writes no table. The files were downloaded on 2026-12-07: 6,109 yearly reports of 577 companies, of which 391 have no tagged statements (283 have no tagged data and 108 a tagged cover page only), with 2,605 pages saved for those 391 (`docs/sources.md`); 22 decision rows of `identifier.csv` add the companies and the former numbers code cannot find. **Since ADR 0054 the download also takes the quarterly reports** (10-Q and its amendment) filed since 2016 by the same companies, about 14,300, so that part 3's load is built with the quarters from the start; a number still counts only when it files a yearly report, and foreign companies' interim reports (6-K) carry no tagged statements and are not taken. **Part 3 is planned and recorded in ADR 0055** (2026-12-07): the load reads every saved report with tagged statements, makes each year's quarterly rows from the year-to-date figures (a difference only by rounding is not a restatement; a line a quarterly report leaves out is never zero), rounds an amount with a fraction, reads Rio Tinto's combined report for Rio Tinto plc only, keeps the mapping file at `src/pyvalue/statements/decisions/mapping.csv`, runs as `pyvalue statements load` in one transaction, and groups `pyvalue.db` by layer; it is built in five steps, and nothing of it is built yet. **Nothing reads those files into the database yet:** the five tables of ADR 0041, the mapping to the 28 figures and the two reports come with the third part. What exists besides is the database with eight tables and the pieces the new design keeps: the 28 figure names and the checks on a figure in `pyvalue.statements`. The statement tables are empty. **The package was put in order on 2026-12-07** (ADR 0047): `pyvalue.sources` is the one package that makes a request, a module sits at the top of the package only while two packages need it, `pyvalue.universe` has three sub-packages, and tests hold that structure. The order of work is in ADR 0038; each step gets its own plan. **The second part, the analysis of the saved filings, is under way**, with one-off scripts. It works from both ends (the author's points of 2026-12-07): from what the QARP screen reads (`docs/metric-inputs.md`) and from every tag the filings use. Its first plan is done: the census, a first mapping of 231 rows, and the measurements are in `docs/sec-tags.md`, with a proposal the author decided one point at a time on 2026-12-07, recorded the same day in ADR 0048 to ADR 0053: the mapping is a committed file the author reviews, with a company's own tags as rows of the same file; a figure no tag states is worked out in a second pass, from the normalised figures; 43 figures replace the 28, each with one meaning; the newer report wins when a year is stated again; and the statement tables hold in-period figures for every source, made by the load from year-to-date figures, so trailing twelve months is the sum of the newest rows that make 12 months; and one table of figures, one row per company, figure and period, replaces the three statement tables and `reporting_period`, with a table of fiscal years, a table of share counts and views; a main-statement line shown only split up is kept as facts with its breakdown, which replaces the class-of-share column; the newer report always wins, also for a quarter it states, however large the difference; the load reports what a person or an agent has to settle (`docs/sec-tags.md`, proposal 6); and of the checks of ADR 0030 four stay and two go, a figure that cannot be negative is left out when negative, and a mapping row may say that a company's tag carries a wrong sign. Nothing of these records is built: part 3 builds them, with its own plan, and until then the code and the schema keep the 28 figures and the four statement tables of ADR 0029; the one-off scripts wrote four tables under `data/reports/analysis/sec/`. Still to come in this part, each with its own plan: the SEC against the European store, the 391 reports without tagged statements, and the agents' work lists. The normalised figures are designed for the metrics that read them, so the 28 figures, the shape of the statement tables and the checks are open to change; the quarterly reports are downloaded before part 3 is built (ADR 0054, decided by the author on 2026-12-07). Make no request to EODHD.

## Legacy Project

The original pyvalue is kept as a read-only reference, checked out beside this repository (`../pyvalue`; `pyvalue-legacy` on GitHub after cut-over).

- Read it for domain knowledge: metric definitions, known vendor data defects, regression cases, and research notes.
- Never modify it from a session in this repository, and never import from it.
- Do not copy code wholesale. When something is worth carrying over (a regression case, a self-contained module), port it deliberately together with its tests, and say so in the commit message.
- Both projects install a package and a command called `pyvalue`, so each has its own conda environment: `pyvalue-next` here, `pyvalue` there.

## Agent Operating Rules

### Workflow
- Enter plan mode for any non-trivial task. Use plan mode for verification and review work, not only for building.
- Don't create feature branches. Always work on `main` unless the user explicitly instructs otherwise.

### Design & Elegance
- **Pick the right pattern up front.** Before implementing, identify the most appropriate design pattern and apply sound object-oriented (or functional, where idiomatic) principles.
- **Simplest correct solution wins.** Prefer the simplest solution that is correct and maintainable. Do not over-engineer straightforward tasks; skip the elegance pass for simple fixes.
- **Refactoring is part of every feature, not optional.** When adding or changing code, check whether the surrounding design is still the most elegant solution. If not, refactor it before moving on. If the current fix looks hacky, replace it with the elegant solution you would choose knowing everything you know now.
- **File length.** If a Python module grows too long and is becoming hard to maintain, refactor it into multiple modules along its natural responsibility seams. There is no fixed line-count rule — use judgement based on how many distinct responsibilities the file has accumulated and whether readers can still navigate it comfortably.
- **Ongoing design review.** As the project grows, whenever you are working on a part of the code, review whether that part should be refactored to better adhere to established design patterns and object-oriented principles. Long-term maintainability, ease of change, readability, and the ability to add new features without friction are paramount. Do not defer this review — if a structural improvement is warranted, propose it to the author before moving on.
- **Revisit tool and library choices.** As the project grows, periodically reassess the libraries, frameworks, and tools in use. If a better-fit alternative exists, propose the migration to the author with a concrete rationale (what it improves, what it costs, what it breaks) before switching.

## Database and SQL Design

### Schema Design Principles
- **Single source of truth.** Every fact lives in exactly one place. Never replicate a value across tables to avoid a join.
- **One table, one thing.** A table models exactly one entity, event, or relationship. Mixing concerns is a design smell.
- **Normalise to at least 3NF by default.** Deviate only when a clear, justified performance need exists — and document the deviation explicitly.
- **Primary keys: meaningful and minimal.** Prefer natural keys when they are genuinely stable and unique; use surrogate keys only when no natural key exists or the natural key is composite and unwieldy.
- **Always declare foreign keys.** Referential integrity is enforced at the schema level, not in application code. Ensure SQLite is opened with `PRAGMA foreign_keys = ON` so the constraints are actually enforced.
- **Always declare UNIQUE constraints** on every column or combination that is semantically unique, regardless of whether it is also the primary key.
- **Default to NOT NULL.** A column is nullable only when the absence of a value is a meaningful, valid state.
- **Use the most precise data type that correctly represents the domain** (`DATE` / ISO-8601 `TEXT` for dates, integer minor units or `NUMERIC` affinity for money and prices — never `REAL`/floating point for monetary or price values, since floating-point error is unacceptable in a value-investing/trading context).
- **No magic values.** Never use sentinel values (`0`, `-1`, `"N/A"`) to represent absence or special states — use `NULL` or a proper status column with a `CHECK` constraint.
- **Every table is `STRICT`** (ADR 0043). A value of the wrong kind is refused, not stored as it came. A check alone does not stop it: `line_number > 0` is true for a text.
- **CHECK constraints encode invariants.** Domain rules (e.g. `quantity > 0`, `side IN ('BUY','SELL')`, valid enum values, currency code length) must be `CHECK` constraints so the database enforces them.

### Indexes
- Add indexes after the schema is correct. Never let a performance desire drive a denormalisation decision.
- Justify each index: name the query pattern it serves.
- Avoid redundant indexes (e.g. an index whose leading columns are already covered by another).
- Use views to pre-compose common joins or projections without duplicating data.

### Schema Evolution
Whenever features are added or code is refactored, re-evaluate the schema. If the design can be improved, plan and apply the necessary migrations — do not silently preserve a bad design because it already exists.

Migrations live in `src/pyvalue/db/migrations/`, one numbered SQL file each (ADR 0007). To change the schema, add the next numbered file, update the table's file under `docs/database/` in the same commit, and call out any impact on the local database. Never edit a migration that has been applied: its checksum is recorded, and `pyvalue db migrate` refuses a database whose applied migrations no longer match their files. There are two files today. `0001_universe_and_statements.sql` replaced the ten files of the first schema when the EODHD code was removed, the one time applied files were replaced (ADR 0042). It was changed once more the same day, before it was pushed, to make every table strict (ADR 0043). The rule holds from that state of the file on. `0002_fund_and_holding_without_sponsor_columns.sql` takes four columns off `fund` and `holding` (ADR 0044).

### Database Access
All reading and writing of the database goes through the `pyvalue.db` package. The design pattern is **Repository with Unit of Work**: one repository class per table holds every statement for that table, and a unit of work owns the connection and the transaction. The decision and its reasons are in ADR 0008.

- **One home.** Only `pyvalue.db` imports `sqlite3`, holds a connection, or contains SQL. No other package builds a query, not even a `SELECT`. A test enforces the import rule (`tests/unit/test_architecture_rules.py`).
- **One repository class per table.** Each table has exactly one class in `pyvalue.db` that owns it, named after the table: `CompanyRepository` for `company`. Every statement that inserts, updates or deletes rows of a table is a method of its repository and of nothing else, so the answer to "what can change this table?" is one class.
- **Reads go through repositories too.** A query lives in the repository of the table whose rows it returns. A query that joins several tables lives in the repository of the table it is mainly about, or reads a view.
- **Methods say what, not how.** Name a method after what the caller wants (`find_by_isin`, `add`, `set_lei`). It takes and returns ids and typed values. It never takes SQL, a `WHERE` fragment or a column name from its caller, and there is no general `execute` for other packages to use.
- **Typed, immutable records.** A repository returns frozen dataclasses defined in `pyvalue.db`, one per table, or plain values. It never returns a tuple, a `sqlite3.Row` or a cursor.
- **A unit of work owns the transaction.** A component asks `pyvalue.db` for a unit of work, reaches the repositories through it, and leaves it. Everything done inside is committed together, or rolled back together if an exception escapes. All repositories of one unit of work share its connection. A repository never begins, commits or rolls back, and a component never sees a connection.
- **Components decide, repositories store.** A business rule (which company a holdings line belongs to, whether a line is loaded) lives in the component that owns it. A repository does what its method name says and nothing more. The schema's constraints remain the last line of defence, and a violated constraint reaches the component as a `pyvalue.db` error, never as a raw `sqlite3` one.
- **Schema statements belong to migrations.** No repository creates, alters or drops anything.
- **Tests use the same door.** A test of a component works through a unit of work on a temporary migrated database. Only the tests of `pyvalue.db` itself use `sqlite3` directly.

- **One door.** Other packages import from `pyvalue.db` itself, never from a module inside it. They get `Database`, the records and the errors; `connect` is not exported. A test enforces it.
- **Only methods that are called.** A repository gets a method, with its test, when a component first needs it. Do not add `find_by_...` methods in advance.

What a component looks like under this rule:

```python
database = Database(path)
with database.unit_of_work() as work:
    company = work.companies.add(name=name, lei=lei)
    work.instruments.add(company_id=company.company_id, isin=isin)
# Both rows are committed here, or neither is.
```

`unit_of_work()` refuses a missing database and one that is not at the latest schema version. One module per table holds the record and its repository (`db/company.py`: `Company`, `CompanyRepository`), and the `Repository` base class turns every `sqlite3` error into a `pyvalue.db` one.

When adding or changing database access, flag — and correct — any of these:
- SQL, a connection or a `sqlite3` import outside `pyvalue.db`
- A second class that writes a table which already has a repository
- A repository method that commits, or a component that manages a transaction by hand
- A repository method that returns raw rows, or accepts SQL from its caller
- A business decision made inside a repository

### SQL Style
- Write correct SQL first; optimise second.
- Never use `SELECT *` in production code — name every column explicitly.
- Do not repeat logic that belongs in the schema (e.g. filtering soft-deleted rows in every query instead of defining a view).
- Check whether each important query can use an index efficiently; use `EXPLAIN QUERY PLAN` for non-trivial queries.

### Review Expectations
Flag — and propose corrections for — any schema that:
- Duplicates a fact or violates normal form without justification
- Uses an imprecise data type (especially `REAL`/floating point for money or prices)
- Omits a constraint that should exist (NOT NULL, UNIQUE, FOREIGN KEY, CHECK)
- Conflates multiple entities in one table
- Uses magic values instead of proper nullability or `CHECK` constraints

When proposing schema changes, always include:
1. Recommended schema with all constraints stated explicitly
2. Normalisation rationale (target normal form and why)
3. Index recommendations with the query patterns they serve
4. Justification for any deliberate deviation from normal form

## Project Structure & Module Organization

### Layout Principles
- Choose the folder layout that best matches the project type and language conventions. For Python, default to a `src/`-layout package with `tests/` alongside — pyvalue follows this convention.

### The Golden Rule: Review the Package Structure With Every Change
Whenever a module is added, moved or removed, and at every refactoring, look at the package structure again **before the work is called done**. Never leave it for a later clean-up: a layout goes wrong one reasonable step at a time. (The author's rule, restated on 2026-12-07 after a review found the SEC known in three places, shared modules left at the top after their other users were deleted, and a module of 1,053 lines.)

- **Every plan that adds, moves or removes a module has a step for this review.** The summary of the work says what the review found, also when it found nothing.
- **A small finding is fixed in the same piece of work.** A larger one is proposed to the author before moving on, and gets its own plan.

Ask each time:

| Question | What to do |
|---|---|
| Is the new module where it belongs, or only where the smallest change put it? | When a second package needs something another package holds, first decide which package owns it. Lifting it to the top level is the last choice, not the first |
| Does each module directly under `src/pyvalue/` still earn its place? | A module sits there only while two or more packages use it. `config.py` is the one exception. **After code is removed, check again who uses each shared module**, and move one that is down to a single package into that package |
| Is each piece of knowledge still in one place? | A host, an address, a folder layout, a way of saving a file. Two wrappers around one function are the sign that it is not |
| Has a folder become a flat list that hides groups? | Give each group its own package |
| Has a module collected several jobs? | Split it along them (see **File length** above) |
| Does the same role have the same name in every package? | A reader sits beside the file it reads, under the same name. The run a command calls, and the files a run writes, are named alike across packages |

Never answer a crowded folder with a `utils` or `common` package: that moves the clutter one level down under a name that says nothing.

### Current Layout
Update this list in the same commit as any structural change. `docs/architecture.md` describes the components and the rules between them.

- `src/pyvalue/`: the package. Five modules sit directly in it, each needed by two or more packages (the settings are the one exception). Three tests in `tests/unit/test_architecture_rules.py` hold the structure (ADR 0047): one module makes requests, a top-level module is needed by two packages, and packages call each other only along the arrows of `docs/architecture.md`.
  - `db/`: the database. `Database` and the unit of work, one module per table with its record and repository, connections, the migration run, and the migration files under `db/migrations/`. The only package that imports `sqlite3` or contains SQL; its repository classes and unit of work are the only way in (see **Database Access**).
  - `universe/`: the universe load. Gets the pinned SEC holdings filing of the fund of ADR 0039, the iShares MSCI World ETF (URTH), through `pyvalue.sources`, reads it, fills `company` and `instrument` by the rules of ADR 0006 and ADR 0009, and records the fund and the share lines that were loaded in `fund` and `holding` (ADR 0017, ADR 0021, ADR 0022, ADR 0044). A line that was not loaded is not stored; it is listed in `data/reports/universe/lines_not_loaded.csv`. Four modules sit directly in it: `universe/funds.py` holds the fund and the pin of its filing, definitions only, and is the file edited each quarter; `universe/pipeline.py` is the run the command calls; `universe/output.py` writes the two report files; `universe/errors.py` holds its errors. The rest is three sub-packages (ADR 0047):
    - `universe/filing/`: the fund's filing. `pinned.py` knows the filing's address, gets it through `pyvalue.sources` and checks that a file is the pinned one, before it is written and each time it is read. `nport.py` is the reader of the SEC's form, shared by every sponsor. A fund is read through its sponsor's adapter (`holdings.py` defines what an adapter is and the common holding line): `ishares.py` reads the filing alone, takes the SEDOL of a line from the identifier iShares labels "Internal", and stops the load if that identifier no longer looks like a SEDOL.
    - `universe/load/`: the load, along its three parts. `sorting.py` decides for each line whether it is left out, an ordinary security or a depositary receipt, and needs no database; `receipts.py` beside it decides what is a depositary receipt from the filing's label and wording (ADR 0006). `placing.py` finds or adds the company and the instrument of a line and applies the decisions on identifiers and names. `recording.py` writes the fund and its lines as filed. `run.py` joins the three in one unit of work, and `result.py` is what a load reports.
    - `universe/decisions/`: the decisions files, each with its reader beside it under the same name, as `excluded.py` reads `excluded.csv`. `universe/decisions/excluded.csv` lists securities that are kept out of the universe (ADR 0013): funds and property trusts (ADR 0023), banks, insurers and other lenders (ADR 0039), and what is not a share. Many of its rows are about securities the fund does not hold: they were written for the Vanguard universe and stay (ADR 0044). `universe/decisions/added.csv` lists securities no fund holds that the author adds by hand (ADR 0039); it holds SK hynix. Three more decisions files hold their header only at present, and their rules stay in the load: `universe/decisions/lei.csv` settles which legal-entity identifier a company gets when funds disagree (ADR 0010, ADR 0011), `universe/decisions/name.csv` names a company whose filed name is a vendor placeholder (ADR 0012), and `universe/decisions/ordinary_share.csv` pairs a depositary receipt with the ordinary share its lines are read as (ADR 0015).
  - `sources/`: everything that is downloaded, and the sources of companies' statements it comes from (ADR 0038, ADR 0045). **It is the one package that makes a request** (ADR 0047): a component that needs a downloaded file asks it, as the universe load does for the fund's filing. The SEC is the first source. A download saves files under `data/sources/` and never writes the database. What every source shares is here: `sources/http.py` is the one function every request goes through: one named host, HTTPS only, no redirects; a secret part of an address, such as a source's API key, is sent and never put into a message; with a body the request is a POST, which is how OpenFIGI takes its questions; no other module imports the network libraries. `sources/store.py` is the one place that knows the folder layout (who served it, then `lists/`, `filings/<filer>/<filing>` and `funds/`, under the source's own numbers) and how a file is kept: compressed, and whole or absent, written under a temporary name and then renamed; `sources/pace.py` spaces the requests to a source and tries a failed one again; `sources/openfigi.py` asks OpenFIGI for a security's ticker and keeps the answer; `sources/decisions/identifier.py` reads `identifier.csv` beside it, the rows for what code cannot find; it holds 22 rows, approved by the author on 2026-12-07. `sources/sec/` holds the SEC: `source.py` is the one function that asks `www.sec.gov`, with the contact string, and holds the SEC's pace; `index.py` reads the quarterly index and picks the yearly forms (10-K, 10-KT, 20-F, 40-F) and the quarterly one (10-Q), each with its amended form; `lists.py` brings the indexes, the SEC's list of tickers and OpenFIGI's answers up to date, or reads them as saved, asking nobody, for the load; `companies.py` reads the universe's securities and finds a company's number, which counts only when the indexes show a yearly report under it, the same way for the download and the load; `folder.py` chooses the tagged files of a filing's folder (the data file, the schema, four companion files) and checks each is what its name says; it also says whether a data file tags any figure of a statement, and chooses the pages that are kept when none does (every web page and PDF the company filed and the SEC's page of the filing's documents; never an image); `package.py` knows where a filing's zip is kept and builds it, with its description (`manifest.json`) and the SEC's listing inside, and counts its tagged files and its pages apart; `reading.py` beside it reads one saved zip for the load: it checks every file against its checksum (a difference stops the load), reads the data file and the companion files, and tells the three main statements by the SEC's section titles; `saved.py` gives the universe's companies at the SEC and their saved filings, each filing once with every number it is saved under, from saved files alone; `report.py` writes `securities.csv` and `filings.csv`; `download.py` is the run the command calls. `sources/xbrl/` reads XBRL, the format of the SEC's, the European store's and EDINET's tagged reports (ADR 0055): `instance.py` the figures of a data file (amounts of money and numbers of shares, with their period, rounding and breakdown; an amount with a fraction rounded to whole units; a figure stated twice kept once), `linkbase.py` the sections of a report with the lines each shows and its sums, `names.py` one name per standard vocabulary whatever prefix a file declares (`us-gaap`, `ifrs-full`), a company's own prefix as filed. The common adapter interface of ADR 0038 is written when a second source gives it a second case.
  - `statements/`: pyvalue's own view of a company's financial statements, whatever source they are read from. `statements/figures.py` holds the three statements and the 28 figures under pyvalue's names (ADR 0029); each figure is a column of the statement tables, and a test holds the two together. `statements/checks.py` holds the checks that judge a figure by itself (ADR 0030): an impossible value, an absurd one, a jump in scale between years, gross profit against revenue and cost, the two sides of a balance sheet, a zero interest expense beside debt. The figures that cannot be negative are the same list the schema enforces. Nothing calls the checks yet: the load that applies them, and the report of what they find, are built with the first source (ADR 0038, ADR 0041).
  - `cli/`: the `pyvalue` command. Thin commands that call the components. `cli/progress.py` is the progress bar: one line redrawn in place, and nothing when the output is not a terminal. **A command that runs for more than a few seconds shows this bar and prints its counts once at the end; it never prints a line per step** (the author's rule). `pyvalue sources download` shows two, one after the other, each with a label (`SuccessiveBars`): how many filings there are is known only when the lists are in (ADR 0045).
  - `config.py`: reads `private/config.toml`. Never puts a value from that file into a message.
  - `identifiers.py`: whether a text is a valid ISIN, legal-entity identifier or SEDOL, check digits included.
  - `csv_file.py`: reads a committed comma-separated file with a fixed header, and writes a generated one. The decision files start with it; the files a run leaves under `data/` for a person or an agent are written with it.
  - `decision_file.py`: what every decisions file shares: one row per security, keyed by its ISIN, with the day of the decision. The reader of each kind of decision is built on it and names its own error. A shipped file is found beside its reader, under the reader's name.
  - `errors.py`: `PyvalueError`, the base of every error a person can fix. The command line prints such an error as one line. It also holds the steps of a rebuild, which every message that asks for one gives in the same words.
- `tests/`: pytest suite, mirroring the source tree under `tests/unit/`, `tests/regression/`, and `tests/integration/`. Shared fixtures are in `tests/conftest.py`; checked-in sample data is under `tests/fixtures/`. `tests/regression/` is empty at present: the tests it held pinned rules of the EODHD load.
- `docs/`: substantive documentation (see the **Documentation** section); `docs/architecture.md` is the design, `docs/adr/` holds the architecture decision records, `docs/database/` has one file per table, `docs/universe.md` records what the universe held on 2026-12-06, when the load was changed to the iShares fund, `docs/sources.md` records what was downloaded from each source and what the download found, the SEC's yearly reports first and its quarterly reports after them, `docs/metric-inputs.md` is the list of the 43 figures the statements are normalised to, each with one meaning, and the author's decisions of 2026-12-07 on its choices, `docs/metric-design-notes.md` collects what the filings showed and the author decided that a metric has to deal with (a change of reporting currency, restated years, share splits, absent figures), kept for the step that designs the metrics and added to as later steps find more, `docs/sec-tags.md` records what the SEC's tagged reports state (the census of every tag, how each input is found, periods, restated years, signs) and ends with the proposal for the normalised figures as the author decided it on 2026-12-07, `docs/statements.md` is the record of the EODHD statements load that was removed, kept for its readings of companies' own reports, and `docs/readings/` holds the figures read in those reports that are kept as test cases for the new sources (ADR 0038).
- `data/`: local artifacts such as the database (gitignored).
- `private/`: local config and API keys (`private/config.toml`, gitignored).

## Build, Test, and Development Commands
- Use the `pyvalue-next` conda environment (Python 3.14) for all project commands. Never install this package into the legacy project's `pyvalue` environment.
- `conda run -n pyvalue-next sh -c 'UV_PROJECT_ENVIRONMENT="$CONDA_PREFIX" uv sync --locked --extra dev'`: install the editable package and its development tools at the exact versions in `uv.lock` (Python >=3.14). `UV_PROJECT_ENVIRONMENT` points uv at the conda environment; without it uv creates its own `.venv`. The sync is exact: it also removes packages that are not in the lock, and it fails if `uv.lock` is out of date with `pyproject.toml`.
- `conda run -n pyvalue-next pytest`: run the test suite.
- `conda run -n pyvalue-next pyvalue db migrate`: create `data/pyvalue.db`, or bring it up to the latest schema. Re-run the install command above first if the `pyvalue` command is missing.
- `conda run -n pyvalue-next pyvalue universe load`: fill `company`, `instrument`, `fund` and `holding` from the pinned SEC filing of the iShares MSCI World ETF (URTH), and add the securities of the hand-kept list. The first run downloads the filing into `data/sources/sec/funds/` and needs the `[sec] user_agent` line in `private/config.toml`. Later runs download nothing. Running it again adds nothing: the fund's holding lines are replaced by the same lines. Two lines of the output go together. "Securities on the hand-kept list" counts the rows of `added.csv`. "Instruments neither held by a fund nor on the hand-kept list" is 0 on a rebuilt database; on one loaded from an earlier filing, it counts the securities that are left over, and the database should be rebuilt. The fund and its filing are pinned in `src/pyvalue/universe/funds.py`.
- **Rebuilding the database**: set `data/pyvalue.db` aside, then run `pyvalue db migrate` and `pyvalue universe load`. Nothing is downloaded: the filing is a saved file. Every message that asks for a rebuild gives these steps. A rebuilt database gives the companies new ids, so anything loaded after the universe is loaded again.
- `conda run -n pyvalue-next pyvalue sources download`: find each company of the universe at the SEC, and save the tagged data of every yearly and quarterly report it filed since 1 January 2016, one zip per filing (ADR 0045, ADR 0054). A report without tagged statements gets its pages saved too (ADR 0046). It reads the universe from the database and writes nothing to it, so run `pyvalue universe load` first. It needs the `[sec] user_agent` line. The first run fetches about 44 quarterly indexes (160 MB), asks OpenFIGI about every security, and then makes several requests per filing: hours, not minutes. Every later run fetches only what is missing: the current quarter's index, the list of tickers, new securities, new filings and those that failed. `--limit N` keeps the filings to N companies spread evenly over those found, for a trial run. It ends with status 1 when a filing could not be downloaded; run it again. After ten failed filings in a row it stops, because the SEC may be refusing the client for a while. With plain `conda run` the two progress bars do not show; use `conda run --no-capture-output`.
- **Reading what the download found**: `data/reports/sources/sec/securities.csv` has one row per security and SEC number: the US tickers, how the number was found (`ticker` or `decision`), the SEC's own name for it, the days of its first and last yearly filing, how many yearly and how many quarterly reports it filed, and for a security that was not found the reason. `data/reports/sources/sec/filings.csv` has one row per yearly or quarterly report, with its form: `saved` (a data file with statements), `no_tagged_statements` (a data file with the cover page only), `no_data_file`, `no_tagged_data`, `failed` or `not_downloaded`. Its column `documents` counts the pages saved for the filing; it is 0 for `saved`, because pages are kept only for a filing without tagged statements. A company whose first filing is late in the window probably filed its earlier reports under a former number.
- **When code cannot find a company at the SEC**, or finds only its newer number, add a row to `src/pyvalue/sources/decisions/identifier.csv` (ISIN, company name, `SEC`, the SEC's number written with ten digits, date, evidence) and run the download again. A row adds a number and never takes one away. The evidence is the SEC's own page for the number, which names the company. Show the rows to the author before they are committed. One row per security: the reader is widened when a security first needs two (ADR 0045).
- **A saved filing is never fetched again.** To fetch one again, delete its zip. To ask OpenFIGI about a security again, for example after a change of ticker, delete its file under `data/sources/openfigi/tickers/US/`.
- **A database made before the evening of 2026-12-06 cannot be opened.** It was built by the ten migration files that one file replaced (ADR 0042), or by that file before its tables were made strict (ADR 0043), so `pyvalue db migrate` refuses it. Every such copy was deleted on 2026-12-06 on the author's word.
- **When the load reports that two funds file different legal-entity identifiers for a security** (it cannot while one fund is read; the rule stands for the day a second one is), add a row to `src/pyvalue/universe/decisions/lei.csv` (ISIN, identifier, company name, date, evidence) and run the load again. Never change the identifier in the database by hand: a rebuild would lose it. Decide every security of the company that carries the identifier that lost, not only the one that was reported (ADR 0010).
- **When a fund files a placeholder instead of a company name** (such as "New Issuer: BB Company ID:68830100"), add a row to `src/pyvalue/universe/decisions/name.csv` (ISIN, name, date, where the name comes from) and run the load again. Use the company's name from a public source, written like the names around it; where a second fund files a name for the same ISIN, use that one exactly as filed. iShares has filed no placeholder so far. Never rename a company in the database by hand. The file is not for restyling names or for following a rename (ADR 0012).
- **A depositary receipt the fund holds is not paired with its ordinary share at present** (ADR 0044). The fund's receipts are each their company's only line and stay as its security; which line of a company is priced is decided with prices. So add no row to `src/pyvalue/universe/decisions/ordinary_share.csv` without the author's word. The mechanism stays (ADR 0015): a row (the receipt's ISIN, the ordinary share's ISIN, company name, date, evidence) makes the load read the receipt's lines as lines of the ordinary share, and needs a rebuild as for an exclusion. Before a row is added, confirm in a source outside the filings that the first security is a receipt and that the second is the same company's ordinary share: an exchange's own list of securities or OpenFIGI will do; a company name alone will not. Key any identifier or name decision for the company by the ordinary share.
- **To keep a security out of the universe**, add a row to `src/pyvalue/universe/decisions/excluded.csv` (ISIN, company name, date, why) and rebuild the database (see **Rebuilding the database** above). The load never deletes, so it refuses a database that still holds an excluded security. Never delete a row by hand: the next load would add it again. Remove any row for the same ISIN from `lei.csv`, `name.csv` and `added.csv`: the load stops on files that contradict each other. Excluding a security is the author's decision, not something to do on a finding alone (ADR 0013).
- **Funds and property trusts are not part of the universe** (ADR 0023). A security goes out when OpenFIGI gives it the type `REIT`, when it is a stapled security built around a property trust, or when it is a fund in law, such as an infrastructure fund. The test is the legal form, not the business: a trust that owns phone masts is out, a company that owns shopping centres is in. A mixed label is checked against the company's own filings before a row is added.
- **Banks, insurers and other lenders are not part of the universe** (ADR 0039). Who counts is the list of ADR 0031, by business: banks, insurers of every kind, consumer finance, mortgage finance and specialised finance such as leasing go out; asset managers and custody banks, investment banks and brokers, exchanges, payment processors, insurance brokers and holding companies stay. The evidence for a row is the industry the company's regulator states for it, otherwise how its own annual report describes its business; a vendor's label alone has been wrong (ADR 0044).
- **To add a security no fund holds**, add a row to `src/pyvalue/universe/decisions/added.csv` (ISIN, the company's name as it is to be stored, its legal-entity identifier where it has one, date, and the evidence: why it is added and a source that ties the ISIN to the company and the identifier) and run the load again; no rebuild is needed, because the list is placed after the fund's lines. Adding a security is the author's decision, never a finding's (ADR 0039). State the identifier whenever the company has one: without it the load joins by name alone and may start a second company. The load stops when the fund holds a listed security, or when the row contradicts another decisions file or the database; correct the file, never the database (ADR 0044).
- **Moving the fund to a newer filing** is done once a quarter (ADR 0039): the fund files its holdings of the end of February, May, August and November about eight weeks later. The steps:
  1. Find the fund's newest NPORT-P filing at the SEC (series `S000035395`), and pin its filing number and holdings date in `src/pyvalue/universe/funds.py`. Bring the header of `tests/fixtures/nport/URTH.xml` and the test of the pin in `tests/unit/universe/test_funds.py` in line.
  2. List the securities that are new, and classify each: fund or property trust, bank, insurer or other lender, not a share.
  3. Show the rows to the author, then add them to `excluded.csv`.
  4. Take out of `added.csv` any security the fund now holds; the load stops on one.
  5. Rebuild the database, and load again what was loaded after the universe. A company that left the fund leaves the universe with the rebuild; what was downloaded for it stays on disk, and its decision rows stay in the files.

  If the load stops because the internal identifier no longer looks like a SEDOL, iShares has changed what it files there: the adapter in `universe/filing/ishares.py` has to be looked at before anything is loaded (ADR 0044).
- **A decision chooses only among the identifiers the funds filed** (ADR 0011). An outside register is evidence for the choice, never the source of the identifier. Do not replace an identifier the funds agree on, even when a register shows it as retired, and do not check the stored identifiers against a register as a routine: the identifier joins the funds' lines, and finds a company in the European store of filings (ADR 0042). The one exception is a security added by hand: no fund files it, so its row in `added.csv` states the identifier, with the register's entry as evidence (ADR 0039).
- **Dependency versions are locked.** `pyproject.toml` declares the version ranges pyvalue is compatible with; `uv.lock` records the exact version and hashes of every direct and transitive dependency the project is tested with. Never pin with `==` in `pyproject.toml`, and never edit `uv.lock` by hand.
  - After changing any dependency in `pyproject.toml`, run `conda run -n pyvalue-next uv lock` and commit `uv.lock` in the same change.
  - `conda run -n pyvalue-next uv lock --upgrade` (or `--upgrade-package <name>`) moves to newer versions. An upgrade is a deliberate change with its own commit: re-run the install command above, then the full quality gate, before committing.
- **Packaging is a first-class concern.** `pyproject.toml` must always be sufficient on its own to: (a) build a distributable package, (b) carry the project version, (c) install pyvalue for end users (`pip install .`), and (d) install it in development mode for contributors (`pip install -e .[dev]`). Do not introduce setup steps that live outside the project metadata file. `uv.lock` is derived from `pyproject.toml` and adds reproducibility on top of it; a plain `pip install` must keep working without the lock.

## Coding Style & Naming Conventions

### Naming
- Use 4-space indentation and standard Python conventions: `snake_case` for modules/functions, `CapWords` for classes, and `UPPER_SNAKE_CASE` for constants.

### Comments & Documentation in Code
- **Heavily commented — explain the why, not the what.** New code must include comments around non-obvious logic, business rules, sign/unit conventions, currency invariants, and design decisions. Aim at the *motivation*; the line-by-line behaviour should already be clear from the code.
- **Module headers.** Every new module/file must open with a triple-quoted docstring (`""" ... """`) that briefly describes the module's purpose and names the author.
- **Type annotations everywhere.** Every function signature, method, attribute, and module-level constant carries type hints. Full coverage is the standard, and `mypy src/ tests/` enforces it.
- **Public docstrings.** Every public function, method, and class must have a docstring covering its purpose, inputs, outputs, and any non-obvious behaviour.

### Formatting
- Format with `ruff format`; import order is enforced by `ruff` — do not reorder manually.
- Keep diffs consistent with surrounding code.

## Testing Guidelines

### General
- **No change lands without tests.** New functionality → new unit tests. Changed behaviour → updated tests. Bug fix → a regression test that *fails on the buggy code and passes on the fix*.
- The test suite covers both **unit tests** (pure functions, isolated logic) and **regression tests** (one per fixed bug).
- Run the full suite before every commit: `conda run -n pyvalue-next pytest`. A green suite is a prerequisite for pushing, opening a PR, or declaring a task done.
- The canonical test directory layout is documented in `docs/architecture.md` once that file exists. If the layout needs to change, confirm with the author and update `docs/architecture.md` in the same commit.

### Test Structure (Python / pytest)
- Framework: `pytest` (configured in `pyproject.toml`).
- Mirror the source tree under `tests/` with `tests/unit/`, `tests/regression/`, and `tests/integration/` subdirectories. File naming `test_*.py`, function naming `test_*`.
- Tag slow, integration, and regression tests with `pytest.mark` so they can be run selectively during development and run fully in CI. The markers are registered in `pyproject.toml`, and an unregistered marker is an error.
- Prefer fixtures in `tests/conftest.py` over setup/teardown boilerplate — keep tests readable.
- Measure coverage with `pytest-cov`; aim for high coverage on business logic (metrics, normalisation, screening, currency handling, data-quality checks).

### Mandatory Test Categories
Pyvalue computes numerical metrics over a screened universe; the same disciplines a trading system needs apply here:
- **Unit tests for every pure function** — metric calculations, normalisation routines, currency/FX/sign/unit guards, screen evaluators, data-quality checks.
- **Property-based tests** (e.g. via [Hypothesis](https://hypothesis.readthedocs.io/)) for numerical and invariant-bearing code: metric formulas, FX/currency invariants, normalisation idempotence, monotonicity properties of screens.
- **Reproducibility tests** — a fixed input universe plus fixed metric inputs must produce a bit-identical screen output (CSV byte-equal) across runs.
- **Integration tests against a small, checked-in fixture dataset** — exercise the pipeline end-to-end without hitting external APIs.

## Quality Gate

Every commit must pass all five quality-gate checks with **zero errors** before being pushed, opening a PR, or marking work done. Run them in the `pyvalue-next` conda env:

| Tool | Command |
|---|---|
| Format | `conda run -n pyvalue-next ruff format .` |
| Lint | `conda run -n pyvalue-next ruff check .` |
| Type check | `conda run -n pyvalue-next mypy src/ tests/` |
| Tests | `conda run -n pyvalue-next pytest` |
| Lock | `conda run -n pyvalue-next uv lock --check` |

### Universal rule
The whole codebase must be clean — "the file I touched is clean" is not enough. Pre-existing errors are not an excuse to introduce new ones; if you find them, fix them.

### mypy (non-negotiable)
- `mypy src/ tests/` must report zero errors at the end of every change. It runs in `strict` mode.
- Fix mypy errors by correcting the design — **no `# type: ignore`, no `Any` / `object` widening to silence the checker, no removing or loosening annotations**. If mypy is unhappy, the type model is telling you something — fix it.

### ruff
- All code must pass `ruff format` and `ruff check` with no suppressions, except where a suppression has an explicit, documented reason in the surrounding comment.
- Import order is enforced by ruff — do not reorder manually.
- The lint rule set is pinned in `pyproject.toml`. Widening or narrowing it is a deliberate decision, not a side effect of a tool upgrade.

### Lock
- `uv lock --check` fails when `uv.lock` no longer matches the requirements in `pyproject.toml`. Fix it by running `conda run -n pyvalue-next uv lock` and committing the regenerated lock with the change that caused it.

## Commit & Pull Request Guidelines
- Commit messages are concise, imperative, and often scoped (e.g., `universe: add holdings import`, `docs: add ADR 0001`). Keep subjects short and omit trailing periods.
- PRs should include a clear description and relevant command output (e.g., `pytest`).
- If you touch schema or persistence, call out the migration and any impact on the local database.

## Documentation
- **`README.md` stays short.** The repo-root `README.md` covers project purpose, installation instructions, and the two or three most common usage examples — nothing else. Promote longer material to `docs/` rather than letting `README.md` grow. Update `README.md` when the project's purpose, install steps, or headline examples change.
- **Substantive documentation lives under `docs/`.** Keep the tree organised; create a subdirectory whenever a topic area grows beyond two or three files.
- **Architecture: `docs/architecture.md`.** High-level design, component map, and the canonical test layout.
- **Architecture decisions: `docs/adr/`.** One decision per file. An accepted record is not edited in substance; a new record supersedes it. The numbers have gaps: the 14 records that described the EODHD code (ADR 0002, 0005, 0018, 0019, 0024 to 0028, 0032, 0033, 0035 to 0037) were removed with it on 2026-12-06, as ADR 0038 decided. A record that stays may still name one of them; read it in the repository's history at commit `7f8a640`.
- **Database documentation: `docs/database/`.** One Markdown file per table, showing all fields, types, constraints (PK, FK, UNIQUE, CHECK, NOT NULL), indexes, and any views that reference the table.
- **Keep documentation in sync with the code.** When you change behaviour, update the relevant doc file in the same commit (and the per-table file under `docs/database/` for any schema change). For each change, explicitly decide whether docs need an update and locate the canonical file in `docs/` to edit.

## Configuration & Data Notes
- Store credentials in `private/config.toml` (for example `[edinet].api_key`); never commit secrets.
- **No request is made to EODHD** (decided by the author on 2026-12-06, ADR 0038). The code that made them was removed the same day, and the key was taken out of the settings file.
- The SEC contact string is `[sec].user_agent` in the same file. It names a person: send it only as the `User-Agent` header to `www.sec.gov` (never to a fund sponsor's site, never to `data.sec.gov`, never to OpenFIGI), and never print it, log it or put it in an error message. Every request to the SEC goes through `pyvalue.sources.sec.source`.
- OpenFIGI (`api.openfigi.com`) is asked for the US ticker of a security. It is sent ISINs and the market's code and nothing else: no key, no contact line (ADR 0045).
- The EDINET key is `[edinet].api_key` in the same file. EDINET takes it as part of the address, so every request goes through `pyvalue.sources.http` with the key as a secret part: it is sent only to `api.edinet-fsa.go.jp`, and never printed, logged, put into an error message, a file name, a saved file or a stored address (ADR 0041).
- `data/` holds local artifacts and is never committed. It has two halves (ADR 0045). `data/sources/` holds everything downloaded, as it was served, under the name of who served it and under the source's own numbers: the fund's filing under `data/sources/sec/funds/`, the SEC's quarterly indexes and its list of tickers under `data/sources/sec/lists/`, one zip per yearly or quarterly report under `data/sources/sec/filings/<the SEC's company number>/<its filing number>.zip` (the tagged data, and the company's pages when the report has no tagged statements), and OpenFIGI's answers under `data/sources/openfigi/`. `data/reports/` holds what a run writes for a person to read: the load output under `data/reports/universe/`, and the download's two files under `data/reports/sources/sec/`. The tables of the one-off analysis of the SEC's tags are under `data/reports/analysis/sec/`; no command writes them. The database, `data/pyvalue.db`, and the reports are made again by a run; `data/sources/` is what a backup has to hold.
- **`data/` holds nothing of the first design any more.** On 2026-12-06, on the author's word, everything the EODHD code and the Vanguard universe had left there was deleted: EODHD's lists and payloads, the reports under `data/listings/` and `data/fundamentals/` with the record of the corrections run, Vanguard's holdings files, the Vanguard filings, the review files of the old universe, the identifier check, and every earlier database. Two archives on the author's backup drive hold what cannot be made again: the lists, the payloads, Vanguard's files, the filings, the record of the corrections run and the review files. Each archive was compared file by file with the local copies before anything was deleted, and a README beside them says what each holds. The databases and the generated reports are in neither. Nothing in the repository reads any of it; the code that did is in the history at commit `7f8a640`.
- If you import a new third-party package, add it to `pyproject.toml` under `[project].dependencies` and re-lock with `uv lock` in the same commit.
