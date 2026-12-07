# `source`

One row per place statements are read from. Decided in ADR 0041. Created by migration `0003_documents_facts_and_figures`.

The statements load writes the rows from the sources it has code for; today one, the SEC (ADR 0055).

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `source_code` | TEXT | PK | yes | Upper-case letters, digits and `_` | Our short code for the source |
| `name` | TEXT | UNIQUE | yes | Not empty, no spaces around it | What the source is called |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example rows

| `source_code` | `name` |
|---|---|
| `SEC` | The SEC's EDGAR |

ADR 0041 names the others to come: `EDINET`, `XBRL_ORG` for the European store of tagged filings, `DART`.

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| Referenced by | [`company_source`](company_source.md) | `company_source.source_code` | Refused while an identifier names the source; a changed code follows through |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `source (source_code)` | The primary key | A source by its code |
| `source (name)` | The `UNIQUE` constraint | That two sources have two names |

## Views

None.
