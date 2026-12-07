# `document`

One row per downloaded file of a filing. Decided in ADR 0041. Created by migration `0003_documents_facts_and_figures`.

For a tagged report of the SEC, the document is its data file; the schema and the companion files are read with it (ADR 0055). The statements load writes the rows from the saved zips. The reports without tagged statements are not catalogued yet: an agent reads them (ADR 0046).

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `document_id` | INTEGER | PK | yes | | Our number for the file. The load numbers the documents; it changes when they are loaded again |
| `source_code` | TEXT | FK, with `source_identifier` → `company_source` | yes | The pair must be a row of `company_source` | The source the file was fetched from |
| `source_identifier` | TEXT | FK, as above | yes | As above | Who filed it, as the source knows the filer |
| `source_document_id` | TEXT | | yes | Not empty. Unique together with `source_code` and `tagged` | The source's own number for the filing |
| `tagged` | INTEGER | | yes | 0 or 1 | 1: a parser reads the file. 0: it is a document for people, which an agent reads |
| `kind` | TEXT | | yes | `yearly` or `interim` | Whether it is a yearly report |
| `period_end` | TEXT | | yes | A date | The last day of the period the report is for, read from the dates of its figures |
| `published_on` | TEXT | | yes | A date, after `period_end` | The day the source dates the filing |
| `address` | TEXT | | yes | Starts with `https://` | Where the file was fetched from. It never carries a key |
| `fetched_on` | TEXT | | yes | A date | The day it was downloaded |
| `checksum` | TEXT | UNIQUE | yes | 64 lower-case hexadecimal digits | The SHA-256 checksum of the file. The load works it out again and stops on a difference |
| `read_by` | TEXT | | no | Not empty | What read the file into `reported_fact`, and its version. Empty while nothing has |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example rows

The address and the checksum are shortened.

| `document_id` | `source_code` | `source_identifier` | `source_document_id` | `tagged` | `kind` | `period_end` | `published_on` | `read_by` | Read as |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `SEC` | `0000320193` | `0000320193-26-000026` | 1 | `yearly` | `2026-09-26` | `2026-11-03` | `xbrl-instance/1` | Apple's yearly report for the year to September 2026 |
| 2 | `SEC` | `0000863064` | `0001628280-26-009531` | 1 | `yearly` | `2025-12-31` | `2026-02-19` | `xbrl-instance/1` | The report Rio Tinto plc and Limited file together, read for plc |

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`company_source`](company_source.md) | `document.source_code`, `document.source_identifier` | An identifier with documents cannot be deleted |
| Referenced by | [`reported_fact`](reported_fact.md) | `reported_fact.document_id` | Refused while a fact names the document |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `document (document_id)` | The primary key | A document by its number |
| `document (checksum)` | The `UNIQUE` constraint | Whether a file is already catalogued |
| `document (source_code, source_document_id, tagged)` | The `UNIQUE` constraint | Whether a filing is already catalogued in that form |
| `document (source_code, source_identifier)` | `document_filer` | The documents of one company; the foreign-key check when an identifier is deleted |

## Views

None.
