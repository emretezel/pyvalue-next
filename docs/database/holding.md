# `holding`

One row per line of a fund's loaded filing that became a security of the universe, or met one already there. A line that was not loaded has no row. Decided in ADR 0017, ADR 0021, ADR 0022 and ADR 0044. Created by migration `0001_universe_and_statements`; migration `0002_fund_and_holding_without_sponsor_columns` took off `ticker` and `trading_country`.

A row records what the fund's filing says about the line. The only thing in it that pyvalue decided is which instrument the line was loaded as.

## Columns

Every value but the two marked as ours comes from the fund's SEC holdings filing.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `fund_code` | TEXT | PK, FK → `fund.fund_code` | yes | The fund must exist | The fund that reports the line. Ours |
| `line_number` | INTEGER | PK | yes | Greater than zero | The line's position in the filing, counted from 1 |
| `instrument_id` | INTEGER | FK → `instrument.instrument_id` | yes | The instrument must exist | The security the line was loaded as. Ours |
| `isin` | TEXT | | yes | 12 characters: two letters, nine letters or digits, one digit | The ISIN as filed |
| `issuer_name` | TEXT | | yes | Not empty, no leading or trailing spaces | The issuer's name as filed |
| `title` | TEXT | | no | Not empty when present | The security's title. Empty when the filing gives none |
| `lei` | TEXT | | no | 20 upper-case letters or digits, the last two digits | The issuer's legal-entity identifier. Empty when the filing gives none or a placeholder such as `N/A` |
| `cusip` | TEXT | | no | Nine characters | The US security number. Empty when the filing gives none or a placeholder |
| `sedol` | TEXT | | no | Seven letters or digits | The London Stock Exchange's security number of the line: it names the share on one market. Empty on a US line |
| `asset_category` | TEXT | | yes | `EC`, `EP`, `STIV` or `OTHER` | The form's asset category: common share, preferred share, short-term investment vehicle, or the filer's own category |
| `currency` | TEXT | | yes | Three upper-case letters | The ISO 4217 code of the currency the fund holds the line in |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example rows

| `fund_code` | `line_number` | `instrument_id` | `isin` | `issuer_name` | `title` | `lei` | `cusip` | `sedol` | `asset_category` | `currency` |
|---|---|---|---|---|---|---|---|---|---|---|
| `URTH` | 44 | 40 (Apple) | `US0378331005` | APPLE INC. | APPLE INC | `HWUPKR0MPOU8FGXBT394` | `037833100` | | `EC` | `USD` |
| `URTH` | 746 | 640 (Toyota) | `JP3633400001` | TOYOTA MOTOR CORPORATION | TOYOTA MOTOR CORP | `5493006W3QUS5LMH6R84` | | `6900643` | `EC` | `JPY` |
| `URTH` | 891 | 760 (Teva) | `US8816242098` | TEVA PHARMACEUTICAL INDUSTRIES LIMITED | TEVA PHARMACEUTICAL INDUSTRIES LTD | `549300BAFGM4RC74ZJ94` | `881624209` | | `OTHER` | `USD` |

The lines are those of the iShares filing of 31 August 2026; the instrument ids are made up. The first is a US line: it has a CUSIP and no SEDOL. The second is held in yen, so it carries the SEDOL of its Tokyo line. The third is a depositary receipt, which iShares files in its own category with the label `ADR`; it is Teva's only line in the fund and so stands for the company (ADR 0044).

## Where the SEDOL comes from

The form has no field for a SEDOL. Every line of an iShares filing carries one more identifier besides its ISIN, which iShares labels "Internal" (ADR 0044):

| Line | The internal identifier | `sedol` |
|---|---|---|
| A share line not held in US dollars | A valid SEDOL, on every such line of the filing of 2026 | That SEDOL |
| A line held in US dollars | The CUSIP, repeated. Four such lines carry a SEDOL instead | Empty, or the SEDOL where there is one |

The fund's adapter keeps the value only when it is a valid SEDOL, check digit included. It stops the load when fewer than 98 in 100 of the share lines not held in US dollars carry one: iShares would then have changed what it files there.

## Which lines get a row

| Line of the filing | Row |
|---|---|
| A share line that the load turns into an instrument, or that names an instrument already there | Yes |
| A depositary receipt read as its ordinary share (ADR 0015) | Yes. It points at the ordinary share and keeps the ISIN the fund filed |
| A share line of a security kept out by `excluded.csv` (ADR 0013, ADR 0039) | No |
| A depositary receipt whose company is already in the universe through its own shares (ADR 0006, ADR 0014, ADR 0020) | No |
| A line without a valid ISIN | No |
| A line the filing classifies as debt or as a derivative | No |

Every line that gets no row is listed with its reason in `data/reports/universe/lines_not_loaded.csv`, which each load writes (ADR 0009).

A security the author added by hand (`added.csv`, ADR 0039) is not a line of any filing. It has a company and an instrument and no row here.

The number of shares, the value and the share of the fund are not stored for any line.

## Notes

- **The key is the pair `fund_code` plus `line_number`.** It is the line's own identity in the filing, so no numeric id is added. Nothing refers to a holding row.
- **Every row is a line of a security in the universe.** `instrument_id` is never empty, so the lines of a security are simply the rows that point at it.
- **`isin` is what the fund filed.** It equals the instrument's ISIN except for a receipt read as its ordinary share (ADR 0015), of which there is none at present.
- **`lei` and `issuer_name` are what the fund filed.** The company's stored identifier and name can differ, where a decision of ADR 0010 or ADR 0012 applies.
- **A placeholder is stored as empty,** never as the text `N/A`.
- **A newer filing replaces the fund's lines.** The rows of a fund are deleted and written again in one transaction. Companies and instruments are never deleted, so an instrument whose fund no longer holds it has no holding line.
- **The filer's own label and the issuer type are not stored** (ADR 0022). The load still reads the label from the filing for the receipt check, so a row in the category `OTHER` is a receipt, units or rights: the row does not say which.
- **`asset_category` no longer marks a preferred share.** iShares files preference shares as common shares (ADR 0044), so every share row of this fund says `EC` or `OTHER`.
- **No ticker and no country** (ADR 0044). The filing has no ticker. The country it gives is where the issuer is registered, not where the line trades, and it is not stored. The currency and the SEDOL are what the row says about the market.
- **Not enforced by the schema:** that `isin` belongs to the instrument the row points at, that `sedol` belongs to the line and passes its check digit, and that `lei` passes its check digits. The load guarantees all of them.

## Relationships

| Direction | Table | Through | On delete | On a changed key |
|---|---|---|---|---|
| References | [`fund`](fund.md) | `holding.fund_code` | A fund with holding lines cannot be deleted | A corrected `fund_code` is copied here |
| References | [`instrument`](instrument.md) | `holding.instrument_id` | An instrument a line points at cannot be deleted | |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `holding (fund_code, line_number)` | The primary key | Read or replace the lines of one fund; the foreign-key check when a fund is deleted |
| `holding (instrument_id)` | `holding_instrument_id` | The holding lines of a security; the foreign-key check when an instrument is deleted |

No index on `isin`: nothing looks a line up by its filed ISIN.

## Views

None.
