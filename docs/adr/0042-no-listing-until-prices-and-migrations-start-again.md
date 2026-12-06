# ADR 0042: No listing until prices, a slimmer `fund` and `holding`, and migrations that start again

- Status: Accepted. Built in part on 2026-12-06 (commit `531508e`): `exchange` and `listing` went with the EODHD code, the ten migration files were replaced by `0001_universe_and_statements.sql`, and the database that existed was set aside as `data/pyvalue-eodhd-2026-12-06.db` (deleted the same evening on the author's word, with the other copies that held EODHD's data). The point left to the plan of that step is settled: the first new file has `fund` and `holding` with all their columns, because the universe load still fills them. The second migration file followed on 2026-12-06 with the change of the universe load (commit `fa7c73d`); it drops four columns, not five (see ADR 0044 below). ADR 0043 supersedes one point: the four universe tables are not exactly as they were, they are strict, and the first file was changed once for it on the day it was written. ADR 0044 supersedes another: `holding` keeps `sedol`. The iShares filing does carry one, as the identifier it labels "Internal", so the sentence below that the filing has neither a SEDOL nor a ticker is wrong for the SEDOL. Four columns go, not five.
- Date: 2026-12-06
- Supersedes: the `exchange` table of ADR 0001 and the `listing` table of ADR 0003, and the row of ADR 0038 that kept both in a simpler form. In ADR 0017, the columns `scope` and `sponsor_file_date` of `fund` and `trading_country`, `sedol` and `ticker` of `holding`. For one occasion, the rule of ADR 0007 that an applied migration is never changed.
- Settles: what replaces the trading country and the fund's scope, which ADR 0039 left to the data model; whether the migrations start again, which ADR 0038 left open; and the look at ADR 0011 that ADR 0038 asked for.

## Decision

On 2026-12-06 the author agreed four changes to the tables that are already there. The new tables are in ADR 0041.

| # | Decision |
|---|---|
| 1 | The tables `exchange` and `listing` go with the EODHD code. Where a security trades is designed again when the source of prices is known |
| 2 | `fund` loses `scope` and `sponsor_file_date`. `holding` loses `trading_country`, `sedol` and `ticker`. Nothing takes their place |
| 3 | The legal-entity identifier on `company` stays what the fund filed. ADR 0011 stands |
| 4 | The migrations start again from one file, written when the EODHD code is removed |

## Diagram

The universe tables after the change:

```mermaid
erDiagram
    company ||--o{ instrument : "issues"
    fund ||--o{ holding : "reports"
    instrument ||--o{ holding : "was loaded from"

    company {
        INTEGER company_id PK
        TEXT name "required"
        TEXT lei UK "optional, as the fund filed it"
    }
    instrument {
        INTEGER instrument_id PK
        INTEGER company_id FK "required"
        TEXT isin UK "required"
    }
    fund {
        TEXT fund_code PK
        TEXT name "required"
        TEXT sec_series_id UK "required"
        TEXT sec_filing_number UK "required, the pinned filing"
        TEXT holdings_date "required"
    }
    holding {
        TEXT fund_code PK, FK
        INTEGER line_number PK
        INTEGER instrument_id FK "required"
        TEXT isin "required, as filed"
        TEXT issuer_name "required, as filed"
        TEXT title "optional"
        TEXT lei "optional, as filed"
        TEXT cusip "optional"
        TEXT asset_category "required"
        TEXT currency "required, the currency the fund holds the line in"
    }
```

`PK` is a primary key, `FK` a foreign key, `UK` a column that is unique. `company` and `instrument` are unchanged. Every column that stays keeps the type and the constraints it has (ADR 0001, ADR 0003, ADR 0017).

## What changes

### `exchange` and `listing`

| Topic | Decision |
|---|---|
| What they were | `exchange`: our list of exchanges, by market code. `listing`: the one home listing of a security, with its exchange, ticker and currency. The listing rule of ADR 0019 filled it from the provider's symbol lists |
| What happens | Both tables go, with their repositories, the file of exchanges and the package `pyvalue.listings` |
| When | With the EODHD code, step 4 of ADR 0038 |
| What stays known about a security | Its ISIN, its company, and the currency the fund holds it in |
| When a listing comes back | With prices, step 8 of ADR 0038. The source of prices decides what a listing has to hold: how that source names the security it quotes |
| How the SEC and EDINET find a company without a ticker in the database | They ask OpenFIGI for it when needed (ADR 0041) |

### `fund` and `holding`

| Table | Column | What happens | Why |
|---|---|---|---|
| `fund` | `scope` | Goes | It said whether a fund holds US or non-US shares, and the listing rule read it to find depositary receipts. One world fund holds both, and the rule is gone |
| `fund` | `sponsor_file_date` | Goes | It was the day of the sponsor's own holdings file. The adapter for iShares reads the SEC filing alone (ADR 0039) |
| `holding` | `trading_country` | Goes | It is required today, and iShares' filing does not give it: the country it files is where the issuer is registered. The listing rule was its only reader |
| `holding` | `sedol`, `ticker` | Go | Both came from Vanguard's own file. iShares' filing has neither |
| `fund` | `fund_code`, `name`, `sec_series_id`, `sec_filing_number`, `holdings_date` | Stay | |
| `holding` | `fund_code`, `line_number`, `instrument_id`, `isin`, `issuer_name`, `title`, `lei`, `cusip`, `asset_category`, `currency` | Stay | |

The country iShares files is not stored. Nothing reads it: a company is found at a source by its ticker, its securities code or its identifier, not by a country.

A security the author adds by hand (ADR 0039) has no holding line. It has a company and an instrument only.

The columns go with the change of the universe load, which follows the removal of the EODHD code.

### The legal-entity identifier

ADR 0038 asked for ADR 0011 to be looked at again, because the European store keeps a company's filings under this identifier and so gives it a reader.

| Topic | Decision |
|---|---|
| `company.lei` | Stays what the fund filed, chosen among the filed ones where funds disagree. ADR 0011 stands as it is |
| Finding a company in the European store | By `company.lei` |
| A company the store keeps under another identifier | A decision row gives the store's identifier, with its evidence. It becomes a row of `company_source` (ADR 0041), never a change to `company.lei` |
| Checking the stored identifiers against a register | Still not done as a routine |

### The migrations

| Topic | Decision |
|---|---|
| What happens | The ten migration files are replaced by one, numbered 1, that creates the tables that are left when the EODHD code has gone: `company`, `instrument`, `fund`, `holding` and the four statement tables, as they are then |
| When | In step 4 of ADR 0038, in the commit that removes the last of the tables that go |
| The rule of ADR 0007 | Stands from the new first file on: an applied migration is never changed. This is the one time applied files are replaced |
| The database that exists | Set aside and not migrated. `pyvalue db migrate` refuses it, as it refuses any database whose applied migrations do not match their files. A new database is created and loaded |
| Changes after that | Numbered files after the first, as before: the columns `fund` and `holding` lose, then each table of ADR 0041 with the code that first fills it |
| `docs/database/` | The file of a table that goes is removed with it, and a changed table's file is changed in the same commit, as the rule is today |

## Why

- **The author agreed it** on 2026-12-06: "yes to all 8".
- **Nothing reads a listing any more.** A listing existed to name the provider's line whose payload was downloaded. Statements now come from a source that knows the company by its own identifier (ADR 0041). The next reader of a listing is the price lookup, which is not designed.
- **A listing built now would be a guess at what prices need.** OpenFIGI gives a line for every market a share trades in, so a rule would have to say which one is home, as ADR 0019 did, with decisions for what the rule cannot settle. That work is better done once, against the source that will quote the prices.
- **The source of the statements does not choose the share.** Toyota's statements are read from the SEC, in yen, and the security of the universe is still its Tokyo share. A price in yen then needs no exchange rate and no ratio of receipts to shares.
- **A column the fund cannot fill is worse than no column.** `trading_country` would have to be made optional and left empty, or filled with the issuer's country and be wrong for 67 lines of the first filing.
- **ADR 0011's reasons still hold.** The identifier the fund files is what joins the fund's lines, and it found the 200 European companies that are in the store. A second identifier belongs with the source that uses it.
- **Ten migrations describe a schema that is mostly gone.** Four of the ten create or change tables that are removed. There is one database, the author's, and it is rebuilt in any case: the universe goes from 11,473 companies to 1,078.

## Evidence

| Fact | Measurement |
|---|---|
| What iShares' filing gives | An ISIN on every share line. No ticker and no exchange. The country of the issuer, which differs from the currency's country on 67 of the 1,063 lines held in another currency than the euro (ADR 0039) |
| What reads the five columns today | The listing rule, its plan, its fill and its report in `pyvalue.listings`, and the universe load that writes them. Nothing in the statements load |
| Companies found at a source without a stored ticker | All 151 Japanese securities at EDINET, and 561 of the 570 securities whose company files at the SEC (ADR 0041) |
| Companies found in the European store by the filed identifier | 200. Of the 422 lines of issuers registered in a European country, 5 carry no identifier (ADR 0039) |
| Migration files today | Ten. `0001` creates `exchange`, `listing` and three provider tables with `company` and `instrument`; `0005` to `0007` create and change `provider_symbol` |
| Databases | One, `data/pyvalue.db`, with five earlier copies beside it. None is used by anyone else |

## Consequences

- **pyvalue cannot say where a security trades** until prices are designed. A report names a security by its ISIN and its company's name.
- **`pyvalue.listings` goes as a whole,** with `listings/reference/exchange.csv` and the 402 decisions of `listings/decisions/listing.csv`. ADR 0038 had already ended the listing rule; this record removes the two tables it wrote to. The files stay in the history of the repository.
- **The old database cannot be opened by the new code.** The copies under `data/` stay where they are, as files.
- **The steps of a rebuild get shorter:** the migration, the universe load, then the loads of ADR 0041. `CLAUDE.md` is changed with step 4.
- **The universe load loses its checks on the trading country,** and its tests and sample filings change with it.
- **ADR 0011 gets no new text.** What ADR 0038 said about looking at it again is settled here.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep `exchange` and `listing`, filled from OpenFIGI by a home-market rule | A rule, a decisions file and a pass over the cases it cannot settle, for a table nothing reads. And the source of prices may name a security in a way that listing does not fit |
| Keep both tables, empty | Two tables, two repositories and their tests for nothing |
| Fill a listing from iShares' own holdings file | It has a ticker and an exchange, but no ISIN. Pairing by name and currency found 1,049 of 1,281 lines, some of them wrongly (ADR 0039) |
| Keep `trading_country` and make it optional | Empty for every line of the only fund |
| Store the issuer's country that iShares files | Nothing reads it |
| Replace `company.lei` by the identifier the European store uses | The stored identifier would then come from a register, which ADR 0011 rules out, and the fund's lines would no longer join on it |
| Keep the ten migrations and add files that drop and change | It works. But a new reader would have to follow six tables being created and then removed, for a database that exists once |

## Not decided here

- **Where prices come from, and the listing that goes with them.** Step 8 of ADR 0038.
- **Whether the first new migration file already has `fund` and `holding` without the five columns.** It does if the load is changed in the same step. The plan of step 4 says.
- **The tables of the three layers.** ADR 0041.
