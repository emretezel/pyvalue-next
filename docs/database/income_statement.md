# `income_statement`

One row per company, period end and length: a company's income statement for one period, a fiscal year or an interim one. Decided in ADR 0029; the interim rows in ADR 0034. Created by migration `0001_universe_and_statements`. Nothing fills it at present: the load that read a provider's payloads went with the EODHD code, and the load that reads the figures of official documents is built with the first source (ADR 0041). That load replaces the table as a whole on every run.

## Columns

Every figure is a whole number in the main unit of the period's currency (dollars, not cents), or empty when it is not known.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK | yes | With `period_end`, must be a row of `reporting_period` | The company |
| `period_end` | TEXT | PK, FK | yes | As above | The last day of the period |
| `months` | INTEGER | PK | yes | 3, 6, 9 or 12 | How many months the row covers, back from `period_end`. 12 is a fiscal year |
| `revenue` | INTEGER | | no | | Revenue |
| `cost_of_revenue` | INTEGER | | no | Not negative | Cost of the goods and services sold |
| `gross_profit` | INTEGER | | no | | Gross profit, as reported |
| `operating_income` | INTEGER | | no | | Operating profit, as reported |
| `pretax_income` | INTEGER | | no | | Profit before income tax |
| `income_tax` | INTEGER | | no | | Income tax charged to the period. Negative for a tax credit |
| `net_income` | INTEGER | | no | | Net profit |
| `interest_expense` | INTEGER | | no | Not negative | Interest charged to the period |

A row must hold at least one figure. The table is `STRICT`: an amount with a fraction is refused.

## Example row

Microsoft, `2026-06-30`, 12 months, in millions here for width. The same date also holds Microsoft's last quarter, with `months` 3:

| `revenue` | `cost_of_revenue` | `gross_profit` | `operating_income` | `pretax_income` | `income_tax` | `net_income` | `interest_expense` |
|---|---|---|---|---|---|---|---|
| 331,839 | 106,374 | 225,465 | 155,237 | 165,934 | 32,185 | 133,749 | 3,051 |

## Notes

- **A row with `months` 12 is a fiscal year.** Rows of 3, 6 or 9 months are interim rows (ADR 0034): a quarter is 3 months, a half-year 6, and a year to date 3, 6 or 9 months back from `period_end`. The last quarter of a year sits on the year end beside the 12-month row, and one date can hold rows of two lengths.
- **The length comes from the document.** An official filing states the start and the end of every period, so `months` is taken from them and needs no proof (ADR 0041). Yearly rows are collected first; interim rows come later (ADR 0040).
- **An empty cell is never a zero.** It means the figure was not reported, or that a check found it impossible (ADR 0030).
- **Nothing is derived.** Gross profit is stored as reported, also where it is not revenue minus cost.
- **Which reported facts a figure rests on** is recorded in `figure_source`, once that table is built (ADR 0041).

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`reporting_period`](reporting_period.md) | `company_id` and `period_end` together | A period with statements cannot be deleted |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `income_statement (company_id, period_end, months)` | The primary key | The income statements of one company, by date; the foreign-key check when a period is deleted |

## Views

None.
