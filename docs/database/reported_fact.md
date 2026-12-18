# `reported_fact`

One row per fact: one number a document states, an amount of money or a number of shares, exactly as the document states it. The words are those of [the glossary](../glossary.md). Decided in ADR 0041, with the breakdown of ADR 0051. Created by migration `0003_documents_facts_and_figures`.

Kept: every fact stated for the company as a whole, under any tag; every fact stated with a breakdown, so that the load can add up a line a statement shows only split up and read share counts by class (ADR 0051, ADR 0055). An amount with a fraction is rounded to whole units (ADR 0055).

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `fact_id` | INTEGER | PK | yes | | Our number for the fact. The load numbers the facts; it changes when they are loaded again |
| `document_id` | INTEGER | FK → `document.document_id` | yes | The document must exist | The document that states the fact |
| `tag` | TEXT | | yes | Not empty | The tag, with the name of its vocabulary: `us-gaap:Assets`, `ifrs-full:Revenue`; a company's own tag with its own prefix, `aapl:...` |
| `label` | TEXT | | no | Not empty | The words printed for its line, where the file read gives them. Empty for a tagged file of the SEC |
| `period_start` | TEXT | | no | A date, before `period_end` | The first day of the period. Empty for a balance |
| `period_end` | TEXT | | yes | A date | The last day of the period, or the day of the balance |
| `unit` | TEXT | | yes | Three upper-case letters, or `shares` | What the value counts |
| `value` | INTEGER | | yes | A whole number | The amount in whole units of `unit`: dollars, not millions |
| `rounded_to` | INTEGER | | no | Above zero | The rounding the document states: 1000000 for a fact given in millions. Empty where the file does not say |
| `consolidation` | TEXT | | yes | `group` or `parent` | A fact of the group, or of the parent company alone. Always `group` at the SEC |
| `breakdown` | TEXT | | no | Not empty, at least one `dimension=member` | The breakdown the fact is stated for, `dimension=member` joined by `\|` in the order of their names. Empty for the company as a whole |
| `page` | INTEGER | | no | Above zero | The page an agent read the fact on. Empty for a tagged file |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example rows

| `document_id` | `tag` | `period_start` | `period_end` | `unit` | `value` | `rounded_to` | `breakdown` | Read as |
|---|---|---|---|---|---|---|---|---|
| 1 (Apple) | `us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax` | `2025-09-28` | `2026-09-26` | `USD` | 478834000000 | 1000000 | | Apple's revenue for the year |
| 1 (Apple) | `us-gaap:Assets` | | `2026-09-26` | `USD` | 404548000000 | 1000000 | | Its total assets |
| 3 (Lockheed) | `us-gaap:CostOfGoodsAndServicesSold` | `2025-01-01` | `2025-12-31` | `USD` | 57020000000 | 1000000 | `srt:ProductOrServiceAxis=us-gaap:ProductMember` | Its cost of sales of products |

## Notes

- **A document states a fact once.** No two rows agree in document, tag, period, unit, consolidation and breakdown. Where a file states a fact twice, the reader keeps the more exact; two equally exact statements that differ are both left out and reported (ADR 0041).

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`document`](document.md) | `reported_fact.document_id` | A document with facts cannot be deleted |
| Referenced by | [`figure_source`](figure_source.md) | `figure_source.fact_id` | Refused while a figure rests on the fact |
| Referenced by | [`share_count`](share_count.md) | `share_count.fact_id` | Refused while a share count is the fact |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `reported_fact (fact_id)` | The primary key | A fact by its number |
| `reported_fact (document_id, tag, period_end, period_start, unit, consolidation, breakdown)` | `reported_fact_once`, unique | That a document states a fact once; the facts of one document; the foreign-key check when a document is deleted |

The unique index compares an empty `period_start` or `breakdown` as `''`, because SQLite treats every empty value in a unique index as different from every other.

## Views

None.
