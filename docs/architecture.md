# Architecture

pyvalue is a value-investing toolkit: a curated global stock universe, data-quality checks on fundamental data, and quality-at-a-reasonable-price screening. This document describes how the code is organised. The reasons behind each decision are in the records under [`docs/adr/`](adr/).

Only what has been agreed is described as designed. Everything else is listed as planned or not designed yet.

## Direction

On 2026-12-06 the author decided to stop using EODHD ([ADR 0038](adr/0038-official-sources-adapters-and-api-agents.md)). The same day the new universe was decided ([ADR 0039](adr/0039-universe-from-the-ishares-world-fund-and-a-hand-kept-list.md)), what is collected for it first ([ADR 0040](adr/0040-ten-fiscal-years-of-yearly-statements-first.md)), and the tables of the new design ([ADR 0041](adr/0041-sources-documents-and-reported-facts.md), [ADR 0042](adr/0042-no-listing-until-prices-and-migrations-start-again.md)).

The EODHD code was removed the same day: the listings, the download and the load of the provider's payloads, its client, six tables, and the 14 records that described them. All of it is in the repository's history at commit `7f8a640`. What is built today is the database, the universe load and a few pieces the new design keeps. Nothing of the new design is built yet.

| Today | Where it is going |
|---|---|
| About 11,500 companies of every size, from two Vanguard funds | 1,078 large and mid-sized companies of the developed markets: the iShares MSCI World fund (URTH) without banks, insurers and other lenders, plus SK hynix from a list kept by hand. The fund moves to its newest filing once a quarter |
| Lenders and insurers in the universe | Lenders and insurers out of the universe, like funds and property trusts |
| No statements: the four statement tables are empty | Ten fiscal years of yearly statements first; interim periods later. Companies with no tagged source are read last |
| No source of statements | Official sources, in this order: the regulator's tagged data, the filed report in an official document store, the company's own website. One adapter per source behind one interface |
| The statement tables alone | Three layers: the documents as downloaded, the figures as each document states them, the statement tables. Each is rebuilt from the one before |
| Eight tables | Five more: `source`, `company_source` (the identifier a source knows a company by), `document` (one downloaded file), `reported_fact` (one figure as a document states it) and `figure_source` (which facts a stored figure rests on). Each is added with the code that first fills it |
| One download, of the funds' filings | The same pattern for every source: the downloaded files are the lasting layer, kept under the source's own numbers, and a load fills the tables from them |
| Nothing says where a security trades | No listing until the source of prices is known. A ticker is asked from OpenFIGI when a source needs one to find a company, and is not stored |
| `fund` and `holding` carry the fund's scope, the trading country, a SEDOL and a ticker | They lose those five columns when the load is changed: the new fund's filing gives none of them |
| One migration file | Numbered files after it, as before |
| No agents | Agents written against the Claude API find a document, read an untagged one and look into a finding; code checks every answer before it is stored |

The order of work is in ADR 0038. Next is the universe load, which moves to the new fund; then the first source, the SEC. No request is made to EODHD.

## Components

| Component | Package | What it does | Status |
|---|---|---|---|
| Database | `pyvalue.db` | Opens the SQLite file, applies migrations, owns every SQL statement | Built: connections, migrations, the unit of work, and a repository for every table: `company`, `instrument`, `fund`, `holding`, and the four statement tables of ADR 0029: `reporting_period`, `income_statement`, `cash_flow_statement` and `balance_sheet`. A repository gets a method when a component first needs it |
| Command line | `pyvalue.cli` | Thin commands that call the components | Built: `pyvalue db migrate`, `pyvalue universe load`. A command that runs for a while shows one progress bar, redrawn in place (`pyvalue.cli.progress`); no command needs it at present |
| Universe load | `pyvalue.universe` | Downloads the SEC holdings filings of VTI and VXUS and Vanguard's own holdings files, reads each fund through its sponsor's adapter, records the funds and the share lines that were loaded in `fund` and `holding`, and fills `company` and `instrument`, applying the decisions files on legal-entity identifiers, on company names, on securities kept out and on receipts read as their ordinary share (ADR 0016, ADR 0017, ADR 0021, ADR 0022, ADR 0006, ADR 0009 to ADR 0015, ADR 0023) | Built. It moves to the fund of ADR 0039 next |
| Settings | `pyvalue.config` | Reads `private/config.toml` | Built: the SEC contact line |
| Statements | `pyvalue.statements` | pyvalue's own view of a company's statements: the 28 figures under pyvalue's names, each a column of the statement tables (ADR 0029), and the checks that judge a figure by itself, such as an impossible value, a jump in scale, or the two sides of a balance sheet (ADR 0030) | Built: the names and the checks. Nothing calls the checks until the load of the first source is built |
| Sources | | One adapter per source: find the company, list its filings, download them, read the tagged facts (ADR 0038, ADR 0041) | Designed, not built |
| Agents | | Find a document, read an untagged document, look into a finding; each a call to the Claude API whose answer code accepts or refuses (ADR 0038) | Designed, not built |
| Prices, metrics, screens | | | Not designed yet |

## How the components fit together

```mermaid
flowchart LR
    cli["Command line<br/>pyvalue.cli"]
    universe["Universe load<br/>pyvalue.universe"]
    db["Database<br/>pyvalue.db"]
    file[("data/pyvalue.db")]
    sec(("sec.gov"))
    sponsor(("investor.vanguard.com"))

    cli --> db
    cli --> universe
    universe --> db
    universe --> sec
    universe --> sponsor
    db --> file
```

An arrow means "calls". Nothing calls back up the arrows. `pyvalue.statements` is not in the picture: nothing calls it yet. Seven small modules are left out because everything may use them: `pyvalue.errors`, the base of pyvalue's own errors; `pyvalue.config`, the settings; `pyvalue.http`, the one function every download goes through; `pyvalue.identifiers`, the checks of an ISIN and of a legal-entity identifier; `pyvalue.csv_file`, the reader every committed file starts with and the writer of every generated one; `pyvalue.saved_file`, which keeps a downloaded answer as a file that is whole or absent, and which the downloads of the new sources will save with; and `pyvalue.decision_file`, what the decisions files share.

The pattern for database access is Repository with Unit of Work (ADR 0008). The working rules, with what to flag in review, are in the **Database Access** section of [`CLAUDE.md`](../CLAUDE.md).

## Rules

| Rule | What it means |
|---|---|
| One home for database access | Only `pyvalue.db` imports `sqlite3`, holds a connection or contains SQL. A test enforces the import rule. |
| One repository class per table | Each table has one class in `pyvalue.db` that owns it. Every statement that reads or changes the table is a method of that class, and it returns typed, immutable records. |
| A unit of work owns the transaction | A component asks `pyvalue.db` for a unit of work and reaches the repositories through it. What it does inside is committed together or rolled back together. Repositories never commit, and components never see a connection. |
| Ids downstream | Code past the entry point works with row ids. An ISIN, a ticker or an exchange code is turned into an id once, at the boundary where it comes in. |
| Dependencies point one way | Command line, then components, then database. The database package knows nothing about the others. |
| One door into the database | Other packages import from `pyvalue.db` itself, never from a module inside it. What they get is `Database`, the records and the errors. A test enforces it. |
| Errors a person can fix are pyvalue's own | They derive from `PyvalueError`. The command line prints such an error as one line and exits with status 1. |
| Transactions are explicit | Connections are opened without implicit transactions, so nothing is committed except where a unit of work, or the migration run, says so. |
| Foreign keys are always on | Every connection is opened with enforcement on, and opening fails if SQLite cannot enforce them. |

## The universe, as built

The load reads the SEC holdings filings of VTI and VXUS through a sponsor adapter, which adds ticker, SEDOL and Vanguard's own name for the security from Vanguard's own holdings file. That name is one of the things the receipt check reads. The lines fill `company` and `instrument`; the funds, and each line that was loaded, are recorded in `fund` and `holding`. A line that was not loaded is listed in an output file instead.

Four decisions files correct what the rules work out. Where a fund files a placeholder instead of a company name, one gives the name. A second lists securities that are kept out of the universe, among them every fund and property trust (ADR 0023). A third reads a depositary receipt as its ordinary share. The fourth chooses between legal-entity identifiers; it stays for the day two sponsors disagree.

The records are ADR 0016, ADR 0017, ADR 0021, ADR 0022, ADR 0006, ADR 0009 to ADR 0015, ADR 0020 and ADR 0023. ADR 0039 replaces the two funds by one, and ADR 0042 takes five columns off `fund` and `holding`; neither is built yet.

## Statements, as designed

Nothing is built. The design is in three records:

| Topic | Decision | Record |
|---|---|---|
| Where statements come from | Official sources, each read through an adapter; agents for what code cannot read | ADR 0038 |
| What is collected first | Ten fiscal years of yearly statements, tagged sources before documents | ADR 0040 |
| How it is stored | The downloaded files; the tables `source`, `company_source`, `document`, `reported_fact` and `figure_source`; the four statement tables as they are | ADR 0041 |

The figures that were read in companies' own reports while the statements came from EODHD are kept as test cases for the new sources: [`docs/readings/`](readings/README.md) and [`docs/statements.md`](statements.md).

## Where things live

| Thing | Place | Committed |
|---|---|---|
| The database | `data/pyvalue.db`, relative to the folder pyvalue is run from. `--db PATH` points a command elsewhere | No |
| Downloaded SEC filings | `data/sec/`, one file per filing, named by ticker and filing number | No |
| Vanguard's own holdings files | `data/vanguard/`, one file per fund, named by fund code (ADR 0016) | No |
| The load output | `data/universe/lines_not_loaded.csv` and `data/universe/cases_for_agent.csv`, rewritten by every load | No |
| Migrations | `src/pyvalue/db/migrations/`, one numbered SQL file each (ADR 0007, ADR 0042) | Yes |
| Decisions on legal-entity identifiers | `src/pyvalue/universe/decisions/lei.csv`, one row per security, shipped inside the package (ADR 0010). A row names only an identifier a fund filed (ADR 0011) | Yes |
| Decisions on company names | `src/pyvalue/universe/decisions/name.csv`, one row per security, shipped inside the package. For a company whose filed name is a vendor placeholder (ADR 0012) | Yes |
| Securities kept out of the universe | `src/pyvalue/universe/decisions/excluded.csv`, one row per security, shipped inside the package. The load does not load them; a database that already holds one has to be rebuilt (ADR 0013). Funds and property trusts are kept out this way (ADR 0023) | Yes |
| Receipts read as their ordinary share | `src/pyvalue/universe/decisions/ordinary_share.csv`, one row per receipt, shipped inside the package. The load reads the receipt's lines under the ordinary share's ISIN; a database that already holds the receipt has to be rebuilt (ADR 0015) | Yes |
| Readings from companies' own reports | `docs/readings/corrections.csv`: 977 figures and rows read in companies' reports, kept as test cases for the new sources (ADR 0038). `docs/readings/README.md` says what the columns mean | Yes |
| The record of the EODHD statements load | `docs/statements.md`: what the load that was removed stored and found, and the 365 blind readings of companies' reports. A record, not regenerated by a command | Yes |
| What EODHD's code left behind | `data/eodhd/` (the lists and the payloads), `data/listings/`, `data/fundamentals/` and the database copies beside `data/pyvalue.db`. Nothing reads them; they stay as files (ADR 0038, ADR 0042) | No |
| Credentials and the SEC contact line | `private/config.toml` | No |
| Table documentation | `docs/database/`, one file per table | Yes |
| What the universe holds | `docs/universe.md`: the counts, the companies by country, how that compares with what is listed, and what the review of 2026-11-26 found. A record of 2026-11-26, not regenerated by a command | Yes |

Keep the database out of folders that a sync service copies while files are open, such as iCloud or Dropbox: a SQLite file can be corrupted there.

## The database

- **Schema.** Defined by the migration files. The tables are documented one per file under [`docs/database/`](database/).
- **Migrations.** `pyvalue db migrate` creates the database if it is missing and applies every migration it has not yet received, each in its own transaction. Applied migrations are recorded in the `schema_migration` table and are never edited afterwards. To change the schema, add the next numbered file to `src/pyvalue/db/migrations/`, update the table's file under `docs/database/`, and say in the commit message what the migration does to a local database. There is one file today: the ten files of the first schema were replaced by it when the EODHD code was removed, the one time applied files were replaced (ADR 0042). Every table it creates is strict (ADR 0043). A database made by the old files is refused; it is set aside and a new one is created.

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
| One module per table | `pyvalue/db/company.py` holds the `Company` record and `CompanyRepository`. The record sits beside its repository. |
| Which methods exist | Only the ones a component calls. A method is added, with its test, when it is first needed. |
| Errors | The `Repository` base class turns every `sqlite3` error into a `pyvalue.db` one. A row the schema refuses arrives as `ConstraintError`. |
| A database that is not ready | `unit_of_work()` refuses a missing file, without creating it, and a database that is not at the latest schema version. The message says to run `pyvalue db migrate`. |
| After the block | The connection is closed. A repository kept from an ended unit of work raises an error. |

## Tests

| Directory | Holds |
|---|---|
| `tests/unit/` | Tests of single functions and modules. Its tree mirrors `src/pyvalue/`: `tests/unit/db/` tests `pyvalue.db` |
| `tests/regression/` | One test per fixed bug, marked `regression`. Empty at present: the tests it held pinned rules of the EODHD load and went with it |
| `tests/integration/` | End-to-end runs on a small checked-in dataset, marked `integration` |
| `tests/fixtures/` | Checked-in sample data, such as two small made-up holdings filings |
| `tests/conftest.py` | Shared fixtures, such as a temporary database at the latest schema version |

No test touches `data/pyvalue.db`. Every test that needs a database builds a temporary one.
