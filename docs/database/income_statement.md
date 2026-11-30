# `income_statement`

One row per company, period end and length: a company's income statement for one period, a fiscal year or an interim one. Decided in ADR 0029; the interim rows in ADR 0034. Created by migration `0008_statements`. Filled by `pyvalue fundamentals load`, which replaces it as a whole on every run.

## Columns

Every figure is a whole number in the main unit of the period's currency (dollars, not cents), or empty when it is not known. The figure comes from the field of EODHD's payload named under "From".

| Column | Type | Key | Required | From | Constraint | Meaning |
|---|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK | yes | | With `period_end`, must be a row of `reporting_period` | The company |
| `period_end` | TEXT | PK, FK | yes | `date` | As above | The last day of the period |
| `months` | INTEGER | PK | yes | | 3, 6, 9 or 12 | How many months the row covers, back from `period_end`. 12 is a fiscal year |
| `revenue` | INTEGER | | no | `totalRevenue` | | Revenue |
| `cost_of_revenue` | INTEGER | | no | `costOfRevenue` | Not negative | Cost of the goods and services sold |
| `gross_profit` | INTEGER | | no | `grossProfit` | | Gross profit, as reported |
| `operating_income` | INTEGER | | no | `operatingIncome` | | Operating profit, as reported |
| `pretax_income` | INTEGER | | no | `incomeBeforeTax` | | Profit before income tax |
| `income_tax` | INTEGER | | no | `incomeTaxExpense`, else `taxProvision` | | Income tax charged to the period. Negative for a tax credit |
| `net_income` | INTEGER | | no | `netIncome` | | Net profit |
| `interest_expense` | INTEGER | | no | `interestExpense` | Not negative | Interest charged to the period |

A row must hold at least one figure. The table is `STRICT`: an amount with a fraction is refused.

## Example row

Microsoft, `2026-06-30`, 12 months, in millions here for width. The same date also holds Microsoft's last quarter, with `months` 3:

| `revenue` | `cost_of_revenue` | `gross_profit` | `operating_income` | `pretax_income` | `income_tax` | `net_income` | `interest_expense` |
|---|---|---|---|---|---|---|---|
| 331,839 | 106,374 | 225,465 | 155,237 | 165,934 | 32,185 | 133,749 | 3,051 |

## Notes

- **A row with `months` 12 is a proven fiscal year.** The load stores an income statement only for a year whose year before it was found, a year earlier. A company's oldest year in the payload has none (ADR 0029).
- **A row of 3, 6 or 9 months is an interim row** (ADR 0034). Its length is proven against its fiscal year: the year's figures that add up to it show whether the rows are quarters, half-years or year to date. A quarter is 3 months, a half-year 6, and a year to date 3, 6 or 9 months back from `period_end`. The last quarter of a year sits on the year end beside the 12-month row. One date can hold rows of two lengths, for instance a quarter's figures and another figure reported year to date.
- **An interim figure is not guaranteed to add up to its year.** A figure whose interim values do not add up is kept, with the warning `interim_does_not_add_up` in `data/fundamentals/findings.csv`. A metric that needs the guarantee checks it from this table, which holds both the year and its quarters.
- **The rows after the latest fiscal year are the running year.** They are read the way the latest year's were, so their length rests on that year. Once the year is complete, the next load proves them against it.
- **An empty cell is never a zero.** A figure the load empties is reported in `data/fundamentals/findings.csv` (ADR 0030), as a zero interest expense beside debt is.
- **Nothing is derived.** Gross profit is stored as reported, also where it is not revenue minus cost; the load reports the difference.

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
