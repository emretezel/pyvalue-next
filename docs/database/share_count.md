# `share_count`

One row per share count a report states, as it states it: on a day, or as an average over a period; for all shares, or for one class. Decided in ADR 0052. Created by migration `0003_documents_facts_and_figures`.

The statements load writes the counts from every report, the newer report winning for each count, day, period and class (ADR 0050, ADR 0055). Counts are not added or subtracted across periods, so a three-month and a nine-month average can both be there.

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | FK → `company.company_id` | yes | The company must exist | The company |
| `figure` | TEXT | | yes | `shares_outstanding`, `shares_outstanding_cover` or `diluted_shares_average` | Which count (ADR 0048) |
| `first_day` | TEXT | | no | A date, before `last_day`. Given exactly for `diluted_shares_average` | The first day of the period an average covers |
| `last_day` | TEXT | | yes | A date | The day of the count, or the last day of the average's period |
| `share_class` | TEXT | | no | Not empty | The source's name for one class of share, taken from the fact's breakdown. Empty for all classes together |
| `shares` | INTEGER | | yes | Above zero | The number of shares |
| `fact_id` | INTEGER | FK → `reported_fact.fact_id` | yes | The fact must exist | The fact the count is: the newest report's statement of it |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

## Example rows

| `company_id` | `figure` | `first_day` | `last_day` | `share_class` | `shares` | Read as |
|---|---|---|---|---|---|---|
| 4 (Meta) | `shares_outstanding` | | `2025-12-31` | `us-gaap:CommonClassAMember` | 2187000000 | Meta's class A shares; it states no count for all classes |
| 5 (Apple) | `shares_outstanding` | | `2026-09-26` | | 14532259000 | All of Apple's shares |
| 6 (made up) | `diluted_shares_average` | `2026-07-01` | `2026-09-30` | | 2560000000 | The average of a third quarter |
| 6 (made up) | `diluted_shares_average` | `2026-01-01` | `2026-09-30` | | 2570000000 | The average of the nine months, from the same report |

## Notes

- **A count is stored once:** no two rows agree in company, figure, day, period and class.
- **That a count's figure, days and class are its fact's** is not enforced by the schema; the load copies them from the fact.

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`company`](company.md) | `share_count.company_id` | A company with share counts cannot be deleted |
| References | [`reported_fact`](reported_fact.md) | `share_count.fact_id` | A fact that is a share count cannot be deleted |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `share_count (company_id, figure, last_day, first_day, share_class)` | `share_count_once`, unique | The counts of one company; that a count is stored once |
| `share_count (fact_id)` | `share_count_fact_id` | The foreign-key check when a fact is deleted |

## Views

None.
