# `fund`

One row per fund whose holdings are loaded. Decided in ADR 0017 and ADR 0044. Created by migration `0001_universe_and_statements`; migration `0002_fund_and_holding_without_sponsor_columns` took off `scope` and `sponsor_file_date`.

The fund itself is chosen in ADR 0039: one fund today. The row says which filing the rows of [`holding`](holding.md) come from.

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `fund_code` | TEXT | PK | yes | Upper-case letters and digits only | pyvalue's own code for the fund: its ticker |
| `name` | TEXT | | yes | Not empty, no leading or trailing spaces | The fund's name |
| `sec_series_id` | TEXT | UNIQUE | yes | `S` followed by nine digits | The SEC's id for the fund |
| `sec_filing_number` | TEXT | UNIQUE | yes | Ten digits, two digits, six digits, joined by hyphens | The filing whose lines are in `holding` now |
| `holdings_date` | TEXT | | yes | A date written as `YYYY-MM-DD` | The day that filing states the holdings for |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example row

| `fund_code` | `name` | `sec_series_id` | `sec_filing_number` | `holdings_date` |
|---|---|---|---|---|
| `URTH` | iShares MSCI World ETF | `S000035395` | `0001004726-26-010092` | `2026-08-31` |

## Notes

- **`fund_code` is the primary key.** pyvalue assigns it, so it is stable and meaningful and no numeric id is needed.
- **One filing per fund.** The table says which filing is loaded now, not which were loaded before.
- **A fund keeps its row from load to load.** When a newer filing is loaded the row is updated in place; its holding lines are replaced.
- **The filing number begins with the number of whoever sent the filing in.** For this fund that is a filing agent, not the fund's registrant.
- **Two columns went with ADR 0044.** `scope` said whether a fund held US or non-US shares, for a rule that is gone. `sponsor_file_date` was the day of a sponsor's own holdings file; the fund is read from its SEC filing alone.

## Relationships

| Direction | Table | Through | On delete | On a changed `fund_code` |
|---|---|---|---|---|
| Referenced by | [`holding`](holding.md) | `holding.fund_code` | Refused while the fund has holding lines | The lines follow |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `fund (fund_code)` | The primary key | Find a fund by its code |
| `fund (sec_series_id)` | The `UNIQUE` constraint | Refuse a second fund for one SEC series |
| `fund (sec_filing_number)` | The `UNIQUE` constraint | Refuse one filing loaded as two funds |

## Views

None.
