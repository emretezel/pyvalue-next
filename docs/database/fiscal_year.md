# `fiscal_year`

One row per fiscal year of a company, by its first and last day. Decided in ADR 0052. Created by migration `0003_documents_facts_and_figures`.

The statements load writes the years from the yearly reports: each report's own year, the latest period its income and cash-flow statements cover, and its comparative years of about 12 months that overlap no other year; the running year starts the day after the last one ended (ADR 0050, ADR 0055).

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK → `company.company_id` | yes | The company must exist | The company |
| `first_day` | TEXT | PK | yes | A date | The first day of the year |
| `last_day` | TEXT | UNIQUE for the company | no | A date, after `first_day` | The last day of the year. Empty for the running year, until a yearly report states its end |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example rows

| `company_id` | `first_day` | `last_day` | Read as |
|---|---|---|---|
| 1 (Home Depot) | `2025-02-03` | `2026-02-01` | Fiscal 2025, a 52-week year ending on a Sunday |
| 1 (Home Depot) | `2026-02-02` | | The running year, after three quarterly reports |
| 2 (Lockheed Martin) | `2025-01-01` | `2025-12-31` | A calendar year |

## Notes

- **A company has at most one running year.**
- **No year number is stored.** Years are put in order by their days; a 53-week year and a short year need no special case (ADR 0050).
- **That two years of a company do not overlap** is not enforced by the schema. The load reads the years so (ADR 0052).

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`company`](company.md) | `fiscal_year.company_id` | A company with fiscal years cannot be deleted |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `fiscal_year (company_id, first_day)` | The primary key | The years of one company; the foreign-key check when a company is deleted |
| `fiscal_year (company_id, last_day)` | The `UNIQUE` constraint | The year that ends on a day |
| `fiscal_year (company_id) WHERE last_day IS NULL` | `fiscal_year_running`, unique | That a company has one running year |

## Views

`fiscal_year_figure` reads the years (see [`statement_figure`](statement_figure.md)).
