# `statement_figure`

One row per company, figure and period: one of the 42 figures of the three statements, with its amount, its currency and how it was found. Decided in ADR 0048 and ADR 0052; ADR 0076 added the 41st figure, `nonoperating_income`, and ADR 0085 the 42nd, `working_capital_added`. Created by migration `0003_documents_facts_and_figures`, and built again with its rows by migrations `0004_statement_figure_takes_nonoperating_income` and `0005_statement_figure_takes_working_capital_added`, because SQLite cannot change the list of names in place.

A flow figure's rows are in-period and never overlap: a fiscal year known only from its yearly report is one row of 12 months, a year with quarterly reports is up to four rows (ADR 0050). A balance-sheet figure is on its day. The statements load writes the rows, with their trace in `figure_source` (ADR 0055).

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK → `company.company_id` | yes | The company must exist | The company |
| `figure` | TEXT | PK | yes | One of the 42 statement figures of ADR 0048, ADR 0076 and ADR 0085 | The figure |
| `first_day` | TEXT | | no | A date, before `last_day`. Empty exactly when the figure is a balance-sheet figure | The first day of the period |
| `last_day` | TEXT | PK | yes | A date | The last day of the period, or the day of the balance |
| `amount` | INTEGER | | yes | A whole number; not negative for the figures that cannot be, unless made by subtraction; above zero for total assets and for liabilities and equity | The amount in whole units of the currency |
| `currency` | TEXT | | yes | Three upper-case letters | The ISO 4217 code of the amount's currency |
| `found_as` | TEXT | | yes | `stated`, `sign_corrected`, `sum_of_parts`, `worked_out` or `subtracted`; `subtracted` only for a period | How the amount was found |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

| `found_as` | Meaning |
|---|---|
| `stated` | A report states it under a mapped tag, for this period |
| `sign_corrected` | Stated, with its sign turned: by a sign row of the mapping file (ADR 0049), or by the load where the report's own arithmetic shows that it typed the line with the reverse sign (ADR 0059; for net interest expense ADR 0061) |
| `sum_of_parts` | The sum of the parts of a line a report shows only split up (ADR 0051) |
| `worked_out` | A rule of the second pass, from other figures of the same period (ADR 0049). A figure is read for the period as its row, or as the sum of its rows that make the period up, so the period is longer than a quarter where one input has only a longer row (ADR 0065) |
| `subtracted` | The difference of two years to date (ADR 0050) |

The figures that cannot be negative: `cost_of_revenue`, `interest_expense`, `capital_expenditure`, `intangible_purchases`, `depreciation_amortization`, `dividends_paid`, `share_repurchases`, `share_issuance`, `current_assets`, `cash`, `short_term_investments`, `long_term_marketable_securities`, `goodwill`, `other_intangible_assets`, `current_liabilities`, `short_term_debt`, `long_term_debt`, `total_debt`, `finance_lease_liabilities`, `operating_lease_liabilities`, `total_liabilities`, `preferred_stock`.

The check lets one of these be negative when it is made by subtraction. Since ADR 0064 the load stores no such amount: a period that would be negative is part of a longer row, and a negative difference within rounding is zero (ADR 0063). The check is to be tightened in one migration when the causes of the `subtracted_negative` findings are settled.

## Example rows

| `company_id` | `figure` | `first_day` | `last_day` | `amount` | `currency` | `found_as` | Read as |
|---|---|---|---|---|---|---|---|
| 1 (Home Depot) | `net_income` | `2025-08-04` | `2025-11-02` | 3601000000 | `USD` | `stated` | The third quarter of 2025 |
| 1 (Home Depot) | `net_income` | `2025-11-03` | `2026-02-01` | 2571000000 | `USD` | `subtracted` | The fourth quarter: the year less its nine months |
| 2 (Lockheed Martin) | `cost_of_revenue` | `2025-01-01` | `2025-12-31` | 68359000000 | `USD` | `sum_of_parts` | Cost of sales of products and of services |
| 3 (Walt Disney) | `interest_expense` | `2022-10-02` | `2023-09-30` | 1973000000 | `USD` | `sign_corrected` | Tagged as -1,973 million |

## Notes

- **That a figure's rows do not overlap** is not enforced by the schema; the load makes them so (ADR 0050).
- **The code's list of figures** is `pyvalue.statements.figures`; a test holds it to this table's lists.
- **`nonoperating_income` and `working_capital_added` have no row from the statements load**: the load's mapping file has no row for them (ADR 0076, ADR 0085). The trial of ADR 0068 reads them, and that trial opens no database.

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`company`](company.md) | `statement_figure.company_id` | A company with figures cannot be deleted |
| Referenced by | [`figure_source`](figure_source.md) | `figure_source.company_id`, `figure`, `last_day` | Refused while a trace names the figure |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `statement_figure (company_id, figure, last_day)` | The primary key | The history of one figure; the newest rows for the trailing twelve months; the rows of a fiscal year; the foreign-key checks of `figure_source` and of a deleted company |

## Views

| View | What it gives |
|---|---|
| `fiscal_year_figure` | For every closed fiscal year and figure: a flow as the sum of the rows inside the year, given only where they cover the whole year in one currency; a balance on the year's last day. A metric reads a year's figure here, never adding rows itself (ADR 0052) |
| `income_statement` | One line per company, period and currency, a column per income-statement figure, `nonoperating_income` among them since migration 0004. A figure whose row covers another period is on its own line |
| `cash_flow_statement` | The same for the cash-flow figures, `working_capital_added` among them since migration 0005 |
| `balance_sheet` | One line per company, day and currency, a column per balance-sheet figure |

The three statement views keep the names of the tables of ADR 0029 they replace, so a person reading the database finds the statements where they were.
