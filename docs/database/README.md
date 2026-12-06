# Database

The pyvalue database is one SQLite file, `data/pyvalue.db` by default. Its schema is built by the migration files under `src/pyvalue/db/migrations/` (ADR 0007). This folder documents the schema as it is after the latest migration, one file per table.

## Tables

| Table | One row is | Decided in |
|---|---|---|
| [`company`](company.md) | A legal entity that issues securities | ADR 0001 |
| [`instrument`](instrument.md) | One security of a company, identified by its ISIN | ADR 0003 |
| [`fund`](fund.md) | A fund whose holdings are loaded | ADR 0017, ADR 0044 |
| [`holding`](holding.md) | One loaded share line of a fund's filing | ADR 0017, ADR 0021, ADR 0022, ADR 0044 |
| [`reporting_period`](reporting_period.md) | A date a company's statements are drawn up to, with their currency | ADR 0029, ADR 0034 |
| [`income_statement`](income_statement.md) | A company's income statement for one period | ADR 0029 |
| [`cash_flow_statement`](cash_flow_statement.md) | A company's cash-flow statement for one period | ADR 0029 |
| [`balance_sheet`](balance_sheet.md) | A company's balance sheet on one date | ADR 0029 |
| [`schema_migration`](schema_migration.md) | A migration that has been applied to this database | ADR 0007 |

The eight data tables are created by the first migration file, `0001_universe_and_statements.sql` (ADR 0042). The second, `0002_fund_and_holding_without_sponsor_columns.sql`, takes four columns off `fund` and `holding` (ADR 0044). The tables `exchange` and `listing` and the four provider tables went with the EODHD code: where a security trades is designed again with prices. The five tables of ADR 0041 are added with the code that first fills them.

## Views

None.

## Diagram

```mermaid
erDiagram
    company ||--o{ instrument : "issues"
    fund ||--o{ holding : "reports"
    instrument ||--o{ holding : "was loaded from"
    company ||--o{ reporting_period : "reports to"
    reporting_period ||--o{ income_statement : "has"
    reporting_period ||--o{ cash_flow_statement : "has"
    reporting_period ||--o| balance_sheet : "has"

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
    reporting_period {
        INTEGER company_id PK, FK "the company"
        TEXT period_end PK "the date the statements are drawn up to"
        TEXT currency "required, ISO 4217"
        TEXT kind "required, fiscal_year_end or interim"
    }
    income_statement {
        INTEGER company_id PK, FK "with period_end, the period"
        TEXT period_end PK, FK "the last day of the period"
        INTEGER months PK "3, 6, 9 or 12"
        INTEGER revenue "optional, like every figure; eight figures"
    }
    cash_flow_statement {
        INTEGER company_id PK, FK "with period_end, the period"
        TEXT period_end PK, FK "the last day of the period"
        INTEGER months PK "3, 6, 9 or 12"
        INTEGER operating_cash_flow "optional, like every figure; five figures"
    }
    balance_sheet {
        INTEGER company_id PK, FK "with period_end, the period"
        TEXT period_end PK, FK "the day of the snapshot"
        INTEGER total_assets "optional, like every figure; fifteen figures"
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
