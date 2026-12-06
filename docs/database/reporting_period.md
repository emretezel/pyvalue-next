# `reporting_period`

One row per company and date its financial statements are drawn up to, with the one currency they are in and whether the date ends a fiscal year. Decided in ADR 0029; the kind in ADR 0034. Created by migration `0001_universe_and_statements`. Nothing fills it at present: the load that read a provider's payloads went with the EODHD code, and the load that reads the figures of official documents is built with the first source (ADR 0041). That load replaces the table as a whole on every run.

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK → `company.company_id` | yes | The company must exist | The company |
| `period_end` | TEXT | PK | yes | A date written as `YYYY-MM-DD` | The date the statements are drawn up to |
| `currency` | TEXT | | yes | Three upper-case letters | The ISO 4217 code of the currency the statements of that date are in. Never a sub-unit such as `GBX` |
| `kind` | TEXT | | yes | `fiscal_year_end` or `interim`; no default | `fiscal_year_end` when the date ends one of the company's fiscal years; `interim` when it ends a quarter or a half-year inside a fiscal year, or after the latest one |

The table is `STRICT`: a value of the wrong kind is refused, not converted.

## Example rows

| `company_id` | `period_end` | `currency` | `kind` | Read as |
|---|---|---|---|---|
| 4120 (Microsoft) | `2026-09-30` | `USD` | `interim` | The first quarter of Microsoft's fiscal year to June 2027, the running year |
| 4120 (Microsoft) | `2026-06-30` | `USD` | `fiscal_year_end` | Microsoft's fiscal year to June 2026 is reported in US dollars |
| 4120 (Microsoft) | `2026-03-31` | `USD` | `interim` | The third quarter of that year |
| 5210 (SK Hynix) | `2025-12-31` | `KRW` | `fiscal_year_end` | SK Hynix reports in won |

The company ids are made up.

## Notes

- **A period has one currency, for all its statements.** It is stored here once, and the three statement tables reach it through their foreign key (ADR 0029).
- **The kind says what a date is, whatever is stored on it.** A fiscal year end may carry its yearly statements and the last quarter's 3-month rows; an interim date carries interim rows and the balance sheet of that day. A date with a balance sheet only would not say which it is without this column. The last fiscal year end of a company is the newest `fiscal_year_end`; the periods after it are the running year (ADR 0034).
- **A row exists only with at least one statement.** A load writes a period together with its statements. The schema would accept a period without one.
- **Nothing is converted.** A company that changed its reporting currency has periods in two currencies.
- **The table is rebuilt by every load.** Company ids change when the database is rebuilt, and a load derives them afresh.

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`company`](company.md) | `company_id` | A company with periods cannot be deleted |
| Referenced by | [`income_statement`](income_statement.md), [`cash_flow_statement`](cash_flow_statement.md), [`balance_sheet`](balance_sheet.md) | `company_id` and `period_end` together | A period with statements cannot be deleted |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `reporting_period (company_id, period_end)` | The primary key | The periods of one company; the foreign-key checks of the three statement tables and of `company` |

## What the schema does not enforce

| Not enforced | Consequence |
|---|---|
| That a period has a statement | A load writes a period only with one |
| That `currency` exists | The schema checks the shape. A load takes the unit a document states (ADR 0041) |
| That a 12-month row sits on a `fiscal_year_end` period, and a 3-, 6- or 9-month row on an interim date or a year end | A load has to guarantee it (ADR 0029, ADR 0034) |

## Views

None.
