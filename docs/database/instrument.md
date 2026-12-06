# `instrument`

One row per security of a company, identified by its ISIN. Decided in ADR 0003. Created by migration `0001_universe_and_statements`.

An instrument exists as soon as a holdings source names it, or the hand-kept list of ADR 0039 adds it. Where it trades is not stored: the table `listing` went with the EODHD code, and a listing is designed again when the source of prices is known (ADR 0042).

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `instrument_id` | INTEGER | PK | yes | Assigned by the database, never reused | pyvalue's own id for the security |
| `company_id` | INTEGER | FK → `company.company_id` | yes | The company must exist | The company that issued the security |
| `isin` | TEXT | UNIQUE | yes | 12 characters: two letters, nine letters or digits, one digit | The security's ISO 6166 identifier |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example rows

| `instrument_id` | `company_id` | `isin` |
|---|---|---|
| 1 | 1 (Berkshire Hathaway) | `US0846707026` |
| 2 | 2 (Alphabet) | `US02079K3059` |
| 3 | 2 (Alphabet) | `US02079K1079` |
| 4 | 3 (SAP) | `DE0007164600` |
| 5 | 4 (Toyota) | `JP3633400001` |

## Notes

- **Several instruments per company.** A company has one row per security: Alphabet's two share classes above, a common and a preferred share, or a Chinese company's mainland and Hong Kong shares.
- **`instrument_id` is a surrogate key.** The ISIN is unique but can change after a corporate action. When it changes, the row is updated and `instrument_id` stays the same.
- **`isin` is unique**, so the same security can never be entered twice, however many exchanges it trades on.

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`company`](company.md) | `instrument.company_id` | A company with instruments cannot be deleted |
| Referenced by | [`holding`](holding.md) | `holding.instrument_id` | Refused while a holding line points at the instrument |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `instrument (instrument_id)` | The primary key | Find an instrument by id |
| `instrument (isin)` | The `UNIQUE` constraint | Find an instrument by ISIN when holdings are loaded |
| `instrument (company_id)` | `instrument_company_id` | List a company's instruments; check the foreign key when a company is deleted |

## Views

None.
