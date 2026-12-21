# Database

The pyvalue database is one SQLite file, `data/pyvalue.db` by default. Its schema is built by the migration files under `src/pyvalue/db/migrations/` (ADR 0007). This folder documents the schema as it is after the latest migration, one file per table.

## Tables

| Table | One row is | Decided in |
|---|---|---|
| [`company`](company.md) | A legal entity that issues securities | ADR 0001 |
| [`instrument`](instrument.md) | One security of a company, identified by its ISIN | ADR 0003 |
| [`fund`](fund.md) | A fund whose holdings are loaded | ADR 0017, ADR 0044 |
| [`holding`](holding.md) | One loaded share line of a fund's filing | ADR 0017, ADR 0021, ADR 0022, ADR 0044 |
| [`source`](source.md) | A place statements are read from | ADR 0041 |
| [`company_source`](company_source.md) | The identifier one source knows one company by | ADR 0041 |
| [`document`](document.md) | One downloaded file of one filing | ADR 0041 |
| [`reported_fact`](reported_fact.md) | One fact: a number, exactly as a document states it | ADR 0041, ADR 0051 |
| [`fiscal_year`](fiscal_year.md) | One fiscal year of a company | ADR 0052 |
| [`statement_figure`](statement_figure.md) | One figure of a company for one period or day | ADR 0048, ADR 0052, ADR 0076, ADR 0085 |
| [`share_count`](share_count.md) | One share count, as a report states it | ADR 0052 |
| [`figure_source`](figure_source.md) | That a figure rests on one reported fact | ADR 0041, ADR 0052 |
| [`schema_migration`](schema_migration.md) | A migration that has been applied to this database | ADR 0007 |

The universe's four tables are created by the first migration file, `0001_universe_and_statements.sql` (ADR 0042). The second, `0002_fund_and_holding_without_sponsor_columns.sql`, takes four columns off `fund` and `holding` (ADR 0044). The third, `0003_documents_facts_and_figures.sql`, creates the eight tables of the documents and the statements and their views, and drops the four statement tables of ADR 0029, which were never filled (ADR 0052, ADR 0055). The fourth, `0004_statement_figure_takes_nonoperating_income.sql`, builds `statement_figure` again with its rows so that it takes one more figure, and makes the four views again (ADR 0076). The fifth, `0005_statement_figure_takes_working_capital_added.sql`, does the same for the 45th figure (ADR 0085). The tables `exchange` and `listing` and the four provider tables went with the EODHD code: where a security trades is designed again with prices.

The modules of `pyvalue.db` that own the tables are grouped the same way: `db/universe/`, `db/documents/` and `db/statements/` (ADR 0055).

## Views

| View | What it gives | Decided in |
|---|---|---|
| `fiscal_year_figure` | A figure of each closed fiscal year: a flow as the sum of the year's rows, a balance on the year's last day | ADR 0052 |
| `income_statement` | A company's income-statement figures, one line per period and currency | ADR 0052 |
| `cash_flow_statement` | Its cash-flow figures, the same way | ADR 0052 |
| `balance_sheet` | Its balance-sheet figures, one line per day and currency | ADR 0052 |

They read [`statement_figure`](statement_figure.md) and [`fiscal_year`](fiscal_year.md), whose files describe them.

## Diagram

```mermaid
erDiagram
    company ||--o{ instrument : "issues"
    fund ||--o{ holding : "reports"
    instrument ||--o{ holding : "was loaded from"
    source ||--o{ company_source : "knows a company as"
    company ||--o{ company_source : "is known as"
    company_source ||--o{ document : "filed"
    document ||--o{ reported_fact : "states"
    company ||--o{ fiscal_year : "has"
    company ||--o{ statement_figure : "has"
    company ||--o{ share_count : "has"
    statement_figure ||--o{ figure_source : "rests on facts through"
    reported_fact ||--o{ figure_source : "is used by"
    reported_fact ||--o{ share_count : "is taken as"

    company {
        INTEGER company_id PK "assigned by the database"
        TEXT name "required"
        TEXT lei UK "optional, legal-entity identifier"
    }
    instrument {
        INTEGER instrument_id PK "assigned by the database"
        INTEGER company_id FK "required"
        TEXT isin UK "required, ISO 6166"
    }
    fund {
        TEXT fund_code PK "our code for the fund"
        TEXT name "required"
        TEXT sec_series_id UK "required"
        TEXT sec_filing_number UK "required, the filing loaded now"
        TEXT holdings_date "required"
    }
    holding {
        TEXT fund_code PK, FK "the fund"
        INTEGER line_number PK "position in the filing"
        INTEGER instrument_id FK "required, the security it was loaded as"
        TEXT isin "required, as filed"
        TEXT issuer_name "required, as filed"
        TEXT title "optional"
        TEXT lei "optional"
        TEXT cusip "optional"
        TEXT sedol "optional, from the filing's own identifier"
        TEXT asset_category "required, the form's category"
        TEXT currency "required, the currency the fund holds the line in"
    }
    source {
        TEXT source_code PK "our short code for the source"
        TEXT name UK "required"
    }
    company_source {
        TEXT source_code PK, FK "the source"
        TEXT source_identifier PK "the source's own identifier for the company"
        INTEGER company_id FK "required"
    }
    document {
        INTEGER document_id PK
        TEXT source_code FK "with source_identifier, who filed it"
        TEXT source_identifier FK "the filer"
        TEXT source_document_id "required, the source's number for the filing"
        INTEGER tagged "required"
        TEXT kind "required, yearly or interim"
        TEXT period_end "required"
        TEXT checksum UK "required, of the file"
    }
    reported_fact {
        INTEGER fact_id PK
        INTEGER document_id FK "required"
        TEXT tag "required"
        TEXT period_end "required"
        INTEGER value "required, whole units"
        TEXT breakdown "optional"
    }
    fiscal_year {
        INTEGER company_id PK, FK
        TEXT first_day PK
        TEXT last_day UK "optional, empty for the running year"
    }
    statement_figure {
        INTEGER company_id PK, FK
        TEXT figure PK "one of 40 names"
        TEXT first_day "optional, empty for a balance-sheet figure"
        TEXT last_day PK
        INTEGER amount "required, whole units"
        TEXT currency "required"
        TEXT found_as "required"
    }
    share_count {
        INTEGER company_id FK
        TEXT figure "one of 3 names"
        TEXT last_day "required"
        TEXT share_class "optional"
        INTEGER shares "required"
        INTEGER fact_id FK "required"
    }
    figure_source {
        INTEGER company_id PK, FK "with figure and last_day, the figure"
        TEXT figure PK, FK
        TEXT last_day PK, FK
        INTEGER fact_id PK, FK "a fact it rests on"
    }
    schema_migration {
        INTEGER version PK "the migration's number"
        TEXT name UK "required"
        TEXT checksum "required, SHA-256 of the file"
        TEXT applied_at "required, UTC"
    }
```

`PK` is a primary key, `FK` a foreign key, `UK` a unique column. `schema_migration` stands alone: it describes the database itself, not the data in it.

## How to read the table files

- **Key**: `PK` is the primary key; where two columns are marked `PK`, the pair is the key. `FK → table.column` is a foreign key to that column. `UNIQUE` means no two rows share the value.
- **Required**: `yes` means the column can never be empty. `no` means an empty value is a valid state, and the Meaning column says what it stands for.
- **Constraint**: the rule the database enforces, in plain words. The exact SQL is in the migration file.

## Rules that hold for every table

| Rule | What it means |
|---|---|
| Foreign keys are enforced | Every connection is opened with `PRAGMA foreign_keys = ON`. |
| Every table is strict | A value that cannot be stored as the column's type without loss is refused, not stored as it came (ADR 0043). |
| Nothing is deleted implicitly | A row that another row points at cannot be deleted. |
| Ids are never reused | A deleted row's id is never given to a new row. |
| A corrected code follows through | Changing a fund's `fund_code` updates every row that points at it. |
| Check digits are validated in code | The database enforces the shape of an ISIN, a legal-entity identifier and a SEDOL. Their check digits are validated by the code that writes the row. |

## Changing the schema

Add the next numbered file under `src/pyvalue/db/migrations/`, update the table's file here in the same commit, and run `pyvalue db migrate`. A migration that has been applied is never edited. The ten files of the first schema were replaced once, by the first file of ADR 0042; the rule holds from that file on.
