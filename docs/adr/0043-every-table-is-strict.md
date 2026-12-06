# ADR 0043: Every table is strict

- Status: Accepted. Built with this record.
- Date: 2026-12-06
- Supersedes: one point of ADR 0042, that the first new migration file creates `company`, `instrument`, `fund` and `holding` exactly as they were. Their columns, keys and constraints are as they were; the tables are now `STRICT`. The table definitions in the appendices of ADR 0001, ADR 0003 and ADR 0017, and the history table of ADR 0007, gain that one word.
- Builds on: ADR 0029, which made the four statement tables strict, and ADR 0041, whose five tables are strict.

## Decision

On 2026-12-06 the author decided: "make tables strict".

| # | Decision |
|---|---|
| 1 | `company`, `instrument`, `fund` and `holding` are `STRICT` tables, like the four statement tables |
| 2 | `schema_migration`, the table the migration run creates for itself, is strict too |
| 3 | Every table added from now on is strict |
| 4 | The change is made in the first migration file, not by a second one |

## What a strict table does

A column of an ordinary SQLite table has a type, but takes a value of any kind: SQLite converts the value when it can and stores it as it came when it cannot. A strict table refuses a value it cannot convert without loss.

Measured on SQLite 3.54, on a table with no other constraint:

| Value given | Column | Ordinary table | Strict table |
|---|---|---|---|
| The text `nine` | INTEGER | Stored as text | Refused |
| `9.5` | INTEGER | Stored as a fraction | Refused |
| Bytes | INTEGER | Stored as bytes | Refused |
| `9.0`, or the text `9` | INTEGER | Stored as the whole number 9 | The same |
| Bytes | TEXT | Stored as bytes | Refused |
| A number | TEXT | Stored as its text | The same |

A strict table still does not tell a number from its text in a text column. The constraints on each column do that, as before.

## What changes in the five tables

Wrong values that were stored before and are refused now:

| Column | What it took |
|---|---|
| `holding.line_number` | The text `nine`, `9.5` and bytes. The check `line_number > 0` did not stop a text, because SQLite orders any text above any number |
| `fund.fund_code` | Bytes that spell a valid code |
| `holding.trading_country` | Bytes that spell a valid country |

Every other wrong value that was tried was refused before as well, by a check or a foreign key. It is now refused for its type, which is looked at first:

| Table | Columns |
|---|---|
| `company` | `name`, `lei` |
| `instrument` | `company_id`, `isin` |
| `fund` | Every other column |
| `holding` | Every other column but `line_number` and `trading_country` |
| `schema_migration` | `name`, `checksum`, `applied_at` |

No column, key, constraint or index changes. Every valid row is accepted as before.

## How it was done

The first migration file, `0001_universe_and_statements.sql`, was changed in place on the day it was written, before it was pushed. Commit `531508e` holds the file without the word `STRICT` on the four tables; the commit of this record holds it with the word.

ADR 0007 says an applied migration is never changed, and ADR 0042 says that rule holds from the new first file on. The file had been applied to one database, the author's, built that afternoon from saved files. That database was set aside and built again. The rule holds from this state of the file on.

## Why

- **The author decided it.**
- **One rule for every table.** Eight tables were of two kinds for no reason but their age: the first four were written before the project used strict tables. The five tables of ADR 0041 will be strict. A reader should not have to remember which table checks its types.
- **A typed column that takes any value is not the most precise type.** The project's own rule asks for the most precise type that represents the domain.
- **It closes the gaps that were found.** A line number could be stored as a text or a fraction, and two codes as bytes.
- **It cost nothing on this day.** No data had to be moved. Later it would mean building four tables again that other tables refer to, as the ninth migration of the first schema did for one.

## Evidence

| Fact | Measurement |
|---|---|
| Wrong values tried | 116: in each column of the five tables, the values of another kind than the column's. For a whole-number column: a text, a text that is a number, a fraction, a whole number written as a fraction, bytes. For a text column: a fraction, a whole number written as a fraction, a whole number, bytes |
| Outcomes that changed | 33. In 5 of them, in the three columns above, a wrong value had been stored. In the other 28 only the reason for the refusal changed |
| Outcomes that did not change | 83. A number given for a text column is stored as its text, or refused by the column's check, in both kinds of table |
| Tests | All 1,021 passed with the strict tables before any test was changed |
| The universe load on the rebuilt database | The same companies, securities, funds and holding lines as before |

## Consequences

- **A value of the wrong kind reaches a component as `ConstraintError`,** like any row the schema refuses. The message names the column.
- **The database built on 2026-12-06 before this change is refused,** because the file's checksum changed. It was rebuilt the same day.
- **A strict table allows only the column types INTEGER, REAL, TEXT, BLOB and ANY.** Every table uses INTEGER and TEXT alone.
- **SQLite 3.37 or newer is needed.** It already was, since ADR 0029.
- **`docs/database/` says so for each table,** and `CLAUDE.md` gains the rule.

## Alternatives considered

| Alternative | Why not |
|---|---|
| A second migration file that builds the four tables again | It follows ADR 0007 to the letter. But it is four rebuilds, with foreign keys between the tables, to change a file that was hours old and applied to one database that is built from saved files in seconds |
| Leave the four tables as they are | Two kinds of table for no reason, and the three gaps stay |
| Make only new tables strict | The same |

## Appendix: SQL

Each of the four `CREATE TABLE` statements of `0001_universe_and_statements.sql` ends in `) STRICT;` where it ended in `);`. The history table of `pyvalue.db.migrate` ends in `) STRICT`.
