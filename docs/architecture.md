# Architecture

pyvalue is a value-investing toolkit: a curated global stock universe, data-quality checks on fundamental data, and quality-at-a-reasonable-price screening. This document describes how the code is organised. The reasons behind each decision are in the records under [`docs/adr/`](adr/).

Only what has been agreed is described as designed. Everything else is listed as planned or not designed yet.

## Direction

On 2026-12-06 the author decided to stop using EODHD ([ADR 0038](adr/0038-official-sources-adapters-and-api-agents.md)). The same day the new universe was decided ([ADR 0039](adr/0039-universe-from-the-ishares-world-fund-and-a-hand-kept-list.md)), what is collected for it first ([ADR 0040](adr/0040-ten-fiscal-years-of-yearly-statements-first.md)), and the tables of the new design ([ADR 0041](adr/0041-sources-documents-and-reported-facts.md), [ADR 0042](adr/0042-no-listing-until-prices-and-migrations-start-again.md)). Nothing of the new design is built yet, so everything below this section still describes the code as it is.

| Today | Where it is going |
|---|---|
| About 11,500 companies of every size, from two Vanguard funds | 1,078 large and mid-sized companies of the developed markets: the iShares MSCI World fund (URTH) without banks, insurers and other lenders, plus SK hynix from a list kept by hand. The fund moves to its newest filing once a quarter |
| Lenders and insurers in the universe, kept out of the QARP screen | Lenders and insurers out of the universe, like funds and property trusts |
| 13 fiscal years, with interim rows | Ten fiscal years of yearly statements first; interim periods later. Companies with no tagged source are read last |
| Statements from one paid provider's payloads | Statements from official sources, in this order: the regulator's tagged data, the filed report in an official document store, the company's own website |
| One provider, one reader | One adapter per source behind one interface |
| The payload, then the statement tables | Three layers: the documents as downloaded, the figures as each document states them, the statement tables. Each is rebuilt from the one before |
| Four provider tables | Five tables: `source`, `company_source` (the identifier a source knows a company by), `document` (one downloaded file), `reported_fact` (one figure as a document states it) and `figure_source` (which facts a stored figure rests on). The four statement tables keep their shape |
| A download that fills nothing but files, and loads that read them | The same, for every source: the downloaded files are the lasting layer, kept under the source's own numbers, and a load fills the tables from them |
| `exchange` and `listing`: where a security trades and under which ticker | No listing until the source of prices is known. A ticker is asked from OpenFIGI when a source needs one to find a company, and is not stored |
| `fund` and `holding` carry the fund's scope, the trading country, a SEDOL and a ticker | They lose those five columns: the new fund's filing gives none of them |
| Ten migrations | One file that creates the tables that are left, written when the EODHD code is removed; numbered files after it as before |
| Rules and a corrections file repair the provider's figures; the agent is a session of Claude Code | Code does what a rule can do. Agents written against the Claude API find a document, read an untagged one and look into a finding; code checks every answer before it is stored |

The listings, `exchange` and `listing`, the provider tables and the EODHD client go; the database package, the universe load, the statement tables and their checks stay. The order of work is in the record. No further request is made to EODHD.

## Components

| Component | Package | What it does | Status |
|---|---|---|---|
| Database | `pyvalue.db` | Opens the SQLite file, applies migrations, owns every SQL statement | Built: connections, migrations, the unit of work, and a repository for every table: `company`, `instrument`, `fund`, `holding`, `exchange`, `provider`, `provider_exchange`, `provider_symbol`, `listing`, `provider_listing`, and the four statement tables of ADR 0029: `reporting_period`, `income_statement`, `cash_flow_statement` and `balance_sheet`. A repository gets a method when a component first needs it |
| Command line | `pyvalue.cli` | Thin commands that call the components | Built: `pyvalue db migrate`, `pyvalue universe load`, `pyvalue symbols download`, `pyvalue symbols load`, `pyvalue listings fill`, `pyvalue fundamentals download`, `pyvalue fundamentals load`. A command that runs for a while shows one progress bar, redrawn in place (`pyvalue.cli.progress`) |
| Universe load | `pyvalue.universe` | Downloads the SEC holdings filings of VTI and VXUS and Vanguard's own holdings files, reads each fund through its sponsor's adapter, records the funds and the share lines that were loaded in `fund` and `holding`, and fills `company` and `instrument`, applying the decisions files on legal-entity identifiers, on company names, on securities kept out and on receipts read as their ordinary share (ADR 0016, ADR 0017, ADR 0021, ADR 0022, ADR 0006, ADR 0009 to ADR 0015, ADR 0023) | Built |
| Settings | `pyvalue.config` | Reads `private/config.toml` | Built: the SEC contact line and the EODHD key |
| Listings | `pyvalue.listings` | Keeps our exchanges, stores the provider's symbol lists, applies the automatic rule and the decisions file (ADR 0018, ADR 0019, ADR 0024, ADR 0025, ADR 0026, ADR 0027) | Built: the reader of our exchanges file; the symbols download, which keeps the provider's exchange list and symbol lists as files; the symbols load, which fills `exchange`, `provider` and `provider_exchange` from the two committed files and stores the saved symbol lists in `provider_symbol`; and the listing fill, which gives a security its listing by the rule of ADR 0019 or by a decision, and writes the securities it could not fill to a report. The first lists were downloaded on 2026-11-27 and the first pass of the agent was made the same day; `docs/listings.md` records what the listings hold |
| Fundamentals | `pyvalue.fundamentals` | Downloads the provider's fundamentals payload of every line a listing is on and keeps each as a file (ADR 0028), then reads each company's fiscal years and interim rows from them into the statement tables, fixing the provider's big patterns by rule, applying the corrections file and checking every row (ADR 0029, ADR 0030, ADR 0034, ADR 0035, ADR 0036) | Built: the download, which requests the payload of every provider line without a saved file, in batches on a few threads, inside the day's allowance, and never writes the database; and the statements load, which works out each company's fiscal years, settles each year's currency, reads the interim rows with the length their year proves, fixes nine known patterns of the provider's by rule, applies the committed corrections file, checks every row, replaces the four statement tables as a whole and writes its findings to a report |
| Providers | `pyvalue.providers` | A provider's exchange codes, its client, and the reader of its financial statements | Built: the reader of a provider's exchange file; the EODHD client for its exchange list, its symbol lists, the fundamentals of one security and the account's daily allowance (ADR 0028); and the reader of the yearly and interim statements of a saved EODHD payload, into the figures pyvalue keeps under its own names (ADR 0029, ADR 0034). The first download was made on 2026-11-27, and the client read every list as it came (ADR 0027) |
| Prices, metrics, screens | | | Not designed yet |

## How the components fit together

```mermaid
flowchart LR
    cli["Command line<br/>pyvalue.cli"]
    universe["Universe load<br/>pyvalue.universe"]
    listings["Listings<br/>pyvalue.listings"]
    fundamentals["Fundamentals<br/>pyvalue.fundamentals"]
    providers["Providers<br/>pyvalue.providers"]
    db["Database<br/>pyvalue.db"]
    file[("data/pyvalue.db")]
    sec(("sec.gov"))
    sponsor(("investor.vanguard.com"))
    eodhd(("eodhd.com"))

    cli --> db
    cli --> universe
    cli --> listings
    cli --> fundamentals
    universe --> db
    universe --> sec
    universe --> sponsor
    listings --> db
    listings --> providers
    fundamentals --> db
    fundamentals --> providers
    providers --> eodhd
    db --> file
```

An arrow means "calls". Nothing calls back up the arrows. Seven small modules are left out of the picture because everything may use them: `pyvalue.errors`, the base of pyvalue's own errors; `pyvalue.config`, the settings; `pyvalue.http`, the one function every download goes through; `pyvalue.identifiers`, the checks of an ISIN and of a legal-entity identifier; `pyvalue.csv_file`, the reader every committed file starts with and the writer of every generated one; `pyvalue.saved_file`, which keeps a downloaded answer as a file that is whole or absent; and `pyvalue.decision_file`, what the decisions files share.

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

## The universe, as designed

The data model and the steps are fixed by the records. All four steps are built and have run on live lists: [`docs/listings.md`](listings.md) records what the listings held after the first download and the agent's first pass.

| Step | What happens | Record |
|---|---|---|
| 1. Load | The SEC holdings filings of VTI and VXUS are read through a sponsor adapter, which adds ticker, SEDOL and Vanguard's own name for the security from Vanguard's own holdings file. That name is one of the things the receipt check reads. The lines fill `company` and `instrument`; the funds, and each line that was loaded, are recorded in `fund` and `holding`. A line that was not loaded is listed in an output file instead. Where a fund files a placeholder instead of a company name, a decisions file gives the name. A second lists securities that are kept out of the universe, among them every fund and property trust (ADR 0023), and a third reads a depositary receipt as its ordinary share. The file that chooses between legal-entity identifiers stays for the day two sponsors disagree | ADR 0016, ADR 0017, ADR 0021, ADR 0022, ADR 0006, ADR 0009 to ADR 0015, ADR 0020, ADR 0023 |
| 2. Look up | The provider's exchange list and symbol lists are downloaded and kept as files. From the files, the common and preferred shares on our exchanges are stored in `provider_symbol`, one list as a whole at a time; our exchanges and the provider's codes for them come from two committed files. Downloading and loading are separate commands, so that the load never contacts the provider | ADR 0018, ADR 0024 |
| 3. Fill | A listing is written when exactly one of the provider's lines in the security's home market carries its ISIN and the fund's ticker does not contradict it. A security whose market the provider does not serve gets none, and one whose symbol list is not stored yet waits. Every other security goes on a report | ADR 0019, ADR 0026 |
| 4. Decide | An agent works through the report one reason at a time: Claude Code in a session of this repository, with no command of its own. It proposes a decision with its evidence, or leaves the security on the report, and the author approves each batch. The decisions are kept in a committed file, which the fill applies before the rule | ADR 0019, ADR 0026, ADR 0027 |

## Fundamentals, as designed

The download first ran on 2026-11-27 and saved a payload for every one of the 8,309 listings: [`docs/fundamentals.md`](fundamentals.md) records it. The load reads the fiscal years of those payloads into tables. It first ran on 2026-11-27: [`docs/statements.md`](statements.md) records it. Since 2026-11-30 it also reads the interim rows (quarters, half-years and year-to-date rows) against their fiscal years (ADR 0034), and fixes nine of the provider's patterns by rule (ADR 0035).

| Step | What happens | Record |
|---|---|---|
| Download | For every provider line that a listing is on and that has no saved payload, the provider's fundamentals are requested and the answer is kept as one compressed file. An answer gets a file only if it is a payload for the symbol that was asked for. The run takes the lines in batches of 500 on 8 threads; before each batch it asks the account what is left of the day's allowance and takes only what fits, 5,000 short of the limit. A saved payload is never overwritten: to fetch one again, a person sets its file aside. The listings without a payload are written to a report | ADR 0028 |
| Load | The saved payloads are read into the statement tables, one company at a time. One payload per company is read: a common share's before a preferred share's, then the one with more fiscal years. The company's fiscal years are worked out from the dates, walking back a year at a time; a year is proven twelve months long when the year before it is there. Each year gets one currency, and nothing is converted. An income or cash-flow row is stored only for a proven year; a balance sheet for every year, 13 years at most. The interim rows of each proven year are read against it: their dates must be four quarters or two halves, and the figures that add up to the year show how long each row is (3, 6 or 9 months); a figure that does not add up is kept with a warning. Nine rules fix the provider's big patterns, each read in the companies' own reports: on the figures as reported (Korean quarterly operating income, the Chinese yearly interest, a short-term debt that is minus the deferred revenue), on a payload's first year, and on how a figure's interim values are read (a half-year written into the second quarter, a first quarter that copies it, empty quarters in which nothing was paid, a Chinese half-year of depreciation, a Chinese capital expenditure quarter whose sign was dropped); every change goes to the report. The rows after the latest fiscal year are read the way that year's were. A committed corrections file then fixes single cases the rules cannot, each read in the company's own report and accepted by checks of its order of magnitude (ADR 0037): it sets or empties a figure, leaves a row out, or keeps a row a check leaves out. It is applied after the rules and before the checks, a fiscal year's figures before either reader starts and an interim value once its length is known, and each of its rows is applied only while the load reads the value it replaces. Every row is checked: one that cannot be used is left out, an impossible figure is left empty unless a rule or a correction set it, an odd one is stored with a warning, and everything found, every row of the corrections file among it, goes to a report. The tables are replaced as a whole on every run | ADR 0029, ADR 0030, ADR 0034, ADR 0035, ADR 0036 |

## Where things live

| Thing | Place | Committed |
|---|---|---|
| The database | `data/pyvalue.db`, relative to the folder pyvalue is run from. `--db PATH` points a command elsewhere | No |
| Downloaded SEC filings | `data/sec/`, one file per filing, named by ticker and filing number | No |
| The load output | `data/universe/lines_not_loaded.csv` and `data/universe/cases_for_agent.csv`, rewritten by every load | No |
| The listing report | `data/listings/cases_for_agent.csv`: the securities the listing fill could not fill, one row per line each could be, with the reason. Rewritten by every `pyvalue listings fill` (ADR 0026) | No |
| Migrations | `src/pyvalue/db/migrations/`, one numbered SQL file each (ADR 0007) | Yes |
| Decisions on legal-entity identifiers | `src/pyvalue/universe/decisions/lei.csv`, one row per security, shipped inside the package (ADR 0010). A row names only an identifier a fund filed (ADR 0011) | Yes |
| Decisions on company names | `src/pyvalue/universe/decisions/name.csv`, one row per security, shipped inside the package. For a company whose filed name is a vendor placeholder (ADR 0012) | Yes |
| Securities kept out of the universe | `src/pyvalue/universe/decisions/excluded.csv`, one row per security, shipped inside the package. The load does not load them; a database that already holds one has to be rebuilt (ADR 0013). Funds and property trusts are kept out this way (ADR 0023) | Yes |
| Receipts read as their ordinary share | `src/pyvalue/universe/decisions/ordinary_share.csv`, one row per receipt, shipped inside the package. The load reads the receipt's lines under the ordinary share's ISIN; a database that already holds the receipt has to be rebuilt (ADR 0015) | Yes |
| Decisions on listings | `src/pyvalue/listings/decisions/listing.csv`, one row per security, shipped inside the package: the provider's line the security is listed on, or that it gets no listing (ADR 0019, ADR 0026) | Yes |
| Vanguard's own holdings files | `data/vanguard/`, one file per fund, named by fund code (ADR 0016) | No |
| The exchange reference files | `src/pyvalue/listings/reference/exchange.csv` for our exchanges and `src/pyvalue/providers/eodhd_exchange.csv` for the provider's codes, both shipped inside the package (ADR 0018). In the provider's file a row without a market leaves a code, or the lines with one venue label, out on purpose (ADR 0024) | Yes |
| The provider's downloaded lists | `data/eodhd/`: `exchanges.json` and one `symbols_<CODE>.json` per exchange code, each the provider's answer as it arrived (ADR 0018, ADR 0024). `pyvalue symbols download` writes them and `pyvalue symbols load` reads them | No |
| The fundamentals payloads | `data/eodhd/fundamentals/<CODE>/<SYMBOL>.json.gz`: one file per provider line a listing is on, the provider's answer as it arrived, gzip-compressed. `pyvalue fundamentals download` writes the missing ones and never replaces one. Outside a subscription they are the only copy (ADR 0028) | No |
| The fundamentals download's report | `data/fundamentals/not_downloaded.csv`: the listings that have no saved payload, with the reason. Rewritten by every `pyvalue fundamentals download` | No |
| The statements load's findings | `data/fundamentals/findings.csv`: one row per finding of the load, with the security's ISIN and provider line, the statement, the period, the check, what it did and the values. Rewritten by every `pyvalue fundamentals load` (ADR 0030) | No |
| What the first fundamentals download saved | `docs/fundamentals.md`: the counts, the sizes, the checks, and what the next step has to deal with. A record of 2026-11-27, not regenerated by a command | Yes |
| What the first statements load stored and found | `docs/statements.md`: the counts, the findings by check, a comparison with the legacy database and with 20 annual reports. A record of 2026-11-27, not regenerated by a command | Yes |
| Credentials and the SEC contact line | `private/config.toml` | No |
| Table documentation | `docs/database/`, one file per table | Yes |
| What the universe holds | `docs/universe.md`: the counts, the companies by country, how that compares with what is listed, what the review of 2026-11-26 found, and the points carried into the listing step. A record of 2026-11-26, not regenerated by a command | Yes |

Keep the database out of folders that a sync service copies while files are open, such as iCloud or Dropbox: a SQLite file can be corrupted there.

## The database

- **Schema.** Defined by the migration files. The tables are documented one per file under [`docs/database/`](database/).
- **Migrations.** `pyvalue db migrate` creates the database if it is missing and applies every migration it has not yet received, each in its own transaction. Applied migrations are recorded in the `schema_migration` table and are never edited afterwards. To change the schema, add the next numbered file to `src/pyvalue/db/migrations/`, update the table's file under `docs/database/`, and say in the commit message what the migration does to a local database.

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
| `tests/regression/` | One test per fixed bug, marked `regression` |
| `tests/integration/` | End-to-end runs on a small checked-in dataset, marked `integration` |
| `tests/fixtures/` | Checked-in sample data, such as two small made-up holdings filings |
| `tests/conftest.py` | Shared fixtures, such as a temporary database at the latest schema version |

No test touches `data/pyvalue.db`. Every test that needs a database builds a temporary one.
