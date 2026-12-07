# `figure_source`

One row per figure and fact it rests on: the trace from a normalised figure back to what the documents state. Decided in ADR 0041 and ADR 0052. Created by migration `0003_documents_facts_and_figures`.

The statements load writes the trace with the figures, in one transaction (ADR 0055).

## Columns

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK, with `figure` and `last_day` → `statement_figure` | yes | The figure must exist | The company whose figure it is |
| `figure` | TEXT | PK, FK, as above | yes | As above | The figure |
| `last_day` | TEXT | PK, FK, as above | yes | As above | The last day of the figure's period, or its day |
| `fact_id` | INTEGER | PK, FK → `reported_fact.fact_id` | yes | The fact must exist | A fact it rests on |

The table is `STRICT`: a value of the wrong kind is refused, not stored as it came (ADR 0043).

| How the figure was found | The facts it names |
|---|---|
| `stated`, `sign_corrected` | The fact under the mapped tag |
| `sum_of_parts` | Each part |
| `subtracted` | The facts of the two years to date, each with the facts it rests on |
| `worked_out` | The facts of every figure the rule read |

A share count needs no trace: it is one fact, named on its row.

## Example rows

| `company_id` | `figure` | `last_day` | `fact_id` | Read as |
|---|---|---|---|---|
| 2 (Lockheed Martin) | `cost_of_revenue` | `2025-12-31` | 31 | Cost of sales of products |
| 2 (Lockheed Martin) | `cost_of_revenue` | `2025-12-31` | 32 | and of services |

## Notes

- **That a figure rests on facts of its own company** is not enforced by the schema; the load builds a company's figures from that company's documents only.

## Relationships

| Direction | Table | Through | On delete |
|---|---|---|---|
| References | [`statement_figure`](statement_figure.md) | `figure_source.company_id`, `figure`, `last_day` | A traced figure cannot be deleted |
| References | [`reported_fact`](reported_fact.md) | `figure_source.fact_id` | A fact a figure rests on cannot be deleted |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `figure_source (company_id, figure, last_day, fact_id)` | The primary key | The facts behind one figure |
| `figure_source (fact_id)` | `figure_source_fact_id` | The figures a fact is used for; the foreign-key check when a fact is deleted |

## Views

None.
