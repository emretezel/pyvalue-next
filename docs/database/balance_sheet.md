# `balance_sheet`

One row per company and date: a company's balance sheet, on a fiscal year end or an interim date. Decided in ADR 0029; the interim balance sheets in ADR 0034. Created by migration `0001_universe_and_statements`. Nothing fills it at present: the load that read a provider's payloads went with the EODHD code, and the load that reads the figures of official documents is built with the first source (ADR 0041). That load replaces the table as a whole on every run.

## Columns

Every figure is a whole number in the main unit of the period's currency, or empty when it is not known. The share count is a number of shares.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK | yes | With `period_end`, must be a row of `reporting_period` | The company |
| `period_end` | TEXT | PK, FK | yes | As above | The day of the snapshot |
| `total_assets` | INTEGER | | no | Above zero | Total assets |
| `total_liabilities` | INTEGER | | no | Not negative | Total liabilities |
| `equity` | INTEGER | | no | | Equity of the company's own shareholders. Can be negative |
| `minority_interest` | INTEGER | | no | | Equity that belongs to outside shareholders of subsidiaries |
| `cash` | INTEGER | | no | Not negative | Cash |
| `short_term_investments` | INTEGER | | no | Not negative | Short-term investments |
| `cash_and_short_term_investments` | INTEGER | | no | Not negative | The stated total of the two |
| `short_term_debt` | INTEGER | | no | Not negative | Borrowings due within a year |
| `long_term_debt` | INTEGER | | no | Not negative | Borrowings due later |
| `total_debt_stated` | INTEGER | | no | Not negative | The stated total of debt. It is not the sum of the two columns before it |
| `lease_obligations` | INTEGER | | no | Not negative | Lease liabilities |
| `current_assets` | INTEGER | | no | Not negative | Current assets |
| `current_liabilities` | INTEGER | | no | Not negative | Current liabilities |
| `noncurrent_liabilities` | INTEGER | | no | Not negative | Liabilities due after a year |
| `shares_outstanding` | INTEGER | | no | Above zero | The number of shares outstanding |

A row must hold at least one figure. The table is `STRICT`.

## Example row

Microsoft, `2026-06-30`, in millions (shares in millions of shares). Minority interest is empty:

| `total_assets` | `total_liabilities` | `equity` | `cash` | `short_term_investments` | `cash_and_short_term_investments` | `short_term_debt` | `long_term_debt` | `total_debt_stated` | `lease_obligations` | `current_assets` | `current_liabilities` | `noncurrent_liabilities` | `shares_outstanding` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 758,376 | 315,989 | 442,387 | 20,935 | 55,908 | 76,843 | 18,905 | 31,067 | 128,808 | 16,532 | 207,710 | 168,825 | 147,164 | 7,453 |

## Notes

- **A balance sheet is a snapshot, so it has no length.** It is stored for a fiscal year end, and for an interim date once interim periods are read (ADR 0034, ADR 0040). Whether a date ends a fiscal year is `reporting_period.kind`.
- **Debt is stored twice, as it is stated.** Its two parts and a stated total need not agree. A metric chooses.
- **The stated total of liabilities and equity is not stored.** It is compared with total assets, and a difference is reported (ADR 0030).

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`reporting_period`](reporting_period.md) | `company_id` and `period_end` together | A period with a balance sheet cannot be deleted |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `balance_sheet (company_id, period_end)` | The primary key | The balance sheets of one company, by date; the foreign-key check when a period is deleted |

## Normalisation

All four statement tables are in Boyce-Codd normal form: every figure is a fact about one company and one date, and for a flow, one length. The two totals stored beside their parts, `cash_and_short_term_investments` and `total_debt_stated`, are figures a company states on their own, not sums of the columns beside them (ADR 0029).

## Views

None.
