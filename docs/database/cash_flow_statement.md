# `cash_flow_statement`

One row per company, period end and length: a company's cash-flow statement for one period, a fiscal year or an interim one. Decided in ADR 0029; the interim rows in ADR 0034. Created by migration `0001_universe_and_statements`. Nothing fills it at present: the load that read a provider's payloads went with the EODHD code, and the load that reads the figures of official documents is built with the first source (ADR 0041). That load replaces the table as a whole on every run.

## Columns

Every figure is a whole number in the main unit of the period's currency, or empty when it is not known. An amount going out, such as capital expenditure, is written as a positive number.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK | yes | With `period_end`, must be a row of `reporting_period` | The company |
| `period_end` | TEXT | PK, FK | yes | As above | The last day of the period |
| `months` | INTEGER | PK | yes | 3, 6, 9 or 12 | How many months the row covers. 12 is a fiscal year |
| `operating_cash_flow` | INTEGER | | no | | Cash from operations |
| `capital_expenditure` | INTEGER | | no | Not negative when `months` is 12 | Cash paid for property, plant and equipment. Negative only on an interim row whose year to date the company revised down |
| `depreciation_amortization` | INTEGER | | no | Not negative | Depreciation and amortisation added back |
| `dividends_paid` | INTEGER | | no | Not negative | Cash dividends paid |
| `net_share_sales` | INTEGER | | no | | Shares sold minus shares bought back. Negative when the company bought back more than it sold |

A row must hold at least one figure. The table is `STRICT`.

## Example row

Microsoft, `2026-06-30`, 12 months, in millions:

| `operating_cash_flow` | `capital_expenditure` | `depreciation_amortization` | `dividends_paid` | `net_share_sales` |
|---|---|---|---|---|
| 182,935 | 115,948 | 38,534 | 26,445 | -22,271 |

## Notes

- **A row with `months` 12 is a fiscal year, and one of 3, 6 or 9 months an interim row,** as for [`income_statement`](income_statement.md). Cash flows are the statement most often reported year to date: such a company's 6- and 9-month rows sit on its second and third quarter ends.
- **An interim capital expenditure can be negative.** Where a company reports its cash flows year to date only, a quarter is one year-to-date figure minus the one before. When the company revises the year to date down, the quarter is negative: a correction of the quarters before, not cash received. A fiscal year's capital expenditure is never negative.

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`reporting_period`](reporting_period.md) | `company_id` and `period_end` together | A period with statements cannot be deleted |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `cash_flow_statement (company_id, period_end, months)` | The primary key | The cash-flow statements of one company, by date; the foreign-key check when a period is deleted |

## Views

None.
