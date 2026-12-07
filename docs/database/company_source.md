# `company_source`

One row per source and identifier: which company of ours a source's identifier stands for. Decided in ADR 0041. Created by migration `0003_documents_facts_and_figures`.

The statements load writes the rows from the saved lists, the way the download found the companies, and from the decision rows of `identifier.csv` (ADR 0045, ADR 0055).

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `source_code` | TEXT | PK, FK → `source.source_code` | yes | The source must exist | The source |
| `source_identifier` | TEXT | PK | yes | Not empty, no spaces around it | The identifier the source knows the company by, as the source writes it: at the SEC, its number with ten digits |
| `company_id` | INTEGER | FK → `company.company_id` | yes | The company must exist | The company |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example rows

| `source_code` | `source_identifier` | `company_id` | Read as |
|---|---|---|---|
| `SEC` | `0000320193` | 101 (Apple) | The SEC's number for Apple |
| `SEC` | `0001751788` | 173 (Dow) | Dow Inc., found by its ticker |
| `SEC` | `0000029915` | 173 (Dow) | The Dow Chemical Company, which filed Dow's reports before 2019 |
| `SEC` | `0000887028` | 455 (Rio Tinto Limited) | Its number. Its reports are filed with Rio Tinto plc's and read for Rio Tinto plc (ADR 0055) |

## Notes

- **One identifier at one source stands for one company.** A company may have several: one per source, and at the SEC a former number beside the current one.

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`source`](source.md) | `company_source.source_code` | A source with identifiers cannot be deleted |
| References | [`company`](company.md) | `company_source.company_id` | A company with identifiers cannot be deleted |
| Referenced by | [`document`](document.md) | `document.source_code`, `document.source_identifier` | Refused while a document names the filer |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `company_source (source_code, source_identifier)` | The primary key | The company an identifier stands for |
| `company_source (company_id)` | `company_source_company_id` | The identifiers of one company; the foreign-key check when a company is deleted |

## Views

None.
