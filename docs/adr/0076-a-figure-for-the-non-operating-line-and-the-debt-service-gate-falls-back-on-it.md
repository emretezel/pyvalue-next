# ADR 0076: A figure for the non-operating line, and the debt-service gate falls back on it

- Status: Accepted. Decided by the author on 2026-12-20, in the review of the run `sweep-high-16k` of the proof of concept.
- Date: 2026-12-20
- Changes ADR 0048 in one point: there are 44 figures, not 43. Changes ADR 0052 in one point: `statement_figure` takes 41 names, not 40. Changes the screen of ADR 0068 in one gate, the debt service.
- Everything else of those records stands: each figure has one meaning, a figure that is absent is not zero, and the trial does not change the statements load.

## Context

The run `sweep-high-16k` leaves one gate of 91 that cannot be worked out: Apple's debt service, which divides operating profit by interest expense. The agent had answered that Apple prints no interest expense from fiscal 2024 on. That answer was checked against everything Apple filed:

| What was looked at | What it showed |
|---|---|
| Every file of the 12 reports Apple filed since February 2024, 3 yearly and 9 quarterly: the pages, the exhibits and the tagged data | No amount and no tag for interest expense, interest income or interest paid |
| The last report that prints them | The yearly report for fiscal 2023: interest expense of 3,933 million |
| The 450 tags Apple has used since 2024 | `InterestExpense`, `InterestCostsIncurred`, `InterestPaidNet`, `InvestmentIncomeInterestAndDividend` and `OtherNonoperatingIncomeExpense` are gone. What is left is `NonoperatingIncomeExpense`, the line Apple labels "Other income/(expense), net" |
| What that line holds | Apple's own calculation file of fiscal 2023 defines it: interest and dividend income, less interest expense, plus other items. It was −565 million in fiscal 2023, 269 in 2024, −321 in 2025 and 1,174 in 2026 |

So the agent is right, and no tool is missing: the company stopped printing the line. The gate needs another reading for such a company.

## Decision

| # | Decision | The author's words |
|---|---|---|
| 1 | **The debt-service gate gets a fallback.** Where a company prints neither interest expense nor a net interest line, the gate reads the non-operating line, the tag `NonoperatingIncomeExpense` | "gate should have this fallback"; "what i meant was to use NonoperatingIncomeExpense instead, as that is a non-operating figure" |
| 2 | **Where that line is positive, there is no net debt service, and the gate passes** | "if it is positive debt means for that gate there is no net debt service, it should pass the gate" |
| 3 | **Nothing is divided by zero.** Where the interest the gate reads is zero or below, the gate passes without a division. This holds for all three readings | "Should avoid divide by zero" |
| 4 | **The line is a figure of its own, the 44th**, and not a reading of an existing figure | Chosen by the author over a row that read the tag as net interest expense |
| 5 | **Only the trial's plain mapping gets a row for it.** The reviewed mapping of the statements load gets none | Chosen by the author: "Trial's mapping only" |

### The gate, on an example

| Company | Prints | Operating profit | Interest the gate reads | Gate |
|---|---|---|---|---|
| A | Interest expense of 10 | 100 | 10 | 100 / 10 = 10, passes |
| B | No interest line; non-operating line of −10 | 100 | 10 | 10, passes |
| C | No interest line; non-operating line of −40 | 100 | 40 | 2.5, fails |
| D | No interest line; non-operating line of +10 | 100 | −10 | Passes, nothing divided |
| E | Interest expense of 0 | 100 | 0 | Passes, nothing divided |

Apple's newest twelve months are case D: its line is +1,174 million.

## The figure

| | |
|---|---|
| Name | `nonoperating_income` |
| Its one meaning | What a company books between its operating line and its pretax income, as the one net line it prints: interest, gains and losses on investments, currency effects and the like |
| Sign | Positive where it adds to profit, negative where it takes away. It may be negative |
| Kind | A flow of the income statement, stored by period like revenue |
| Found as | Stated. It is never worked out, and it is absent where a company prints no such line |
| Read by | The debt-service gate, as its last reading. No other gate and no rule reads it |

## The gate

| Order | The gate reads | As interest |
|---|---|---|
| 1 | `interest_expense` | The amount |
| 2 | `net_interest_expense`, where the company prints only one net interest line | The amount |
| 3 | `nonoperating_income`, where the company prints neither | Minus the amount |

- **A company whose leverage is at most 1.5 passes without the test**, as before.
- **Where the interest read is zero or below, the gate passes** and nothing is divided.
- **Otherwise** operating profit divided by the interest has to be at least 6, as before.

### In the trial

The trial does not work a gate out: it says whether a gate can be worked out (ADR 0068). For the third reading that means:

| Rule | Why |
|---|---|
| The check still asks for an interest line where neither of the first two readings has an amount | A printed line comes first. Many companies print one under a tag of their own, which only the agent finds |
| The third reading serves once the agent has answered "not printed" | Until then the question is open, and a gate with an open question cannot be worked out |
| A doubt about `nonoperating_income` keeps the gate from being worked out only where that figure is what serves | At a company that prints interest expense the gate does not read it |

## The schema

```mermaid
erDiagram
    company ||--o{ statement_figure : "has"
    statement_figure ||--o{ figure_source : "rests on"

    statement_figure {
        INTEGER company_id PK, FK
        TEXT figure PK "one of 41 names, one more than before"
        TEXT first_day "empty for a balance"
        TEXT last_day PK
        INTEGER amount "required"
        TEXT currency "required"
        TEXT found_as "required"
    }
    figure_source {
        INTEGER company_id PK, FK
        TEXT figure PK, FK
        TEXT last_day PK, FK
        INTEGER fact_id PK, FK
    }
```

`PK` is a primary key, `FK` a foreign key. One table changes, in one constraint.

### `statement_figure`

| Column | Type | Key | Required | What happens |
|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK → `company.company_id` | yes | Stays |
| `figure` | TEXT | PK | yes | **The list of names it takes has one more: `nonoperating_income`.** 41 names |
| `first_day` | TEXT | | no | Stays. The new figure is a flow, so its rows have a first day: it is not in the list of balance-sheet figures |
| `last_day` | TEXT | PK | yes | Stays |
| `amount` | INTEGER | | yes | Stays. The new figure may be negative: it is not in the list of figures that cannot be |
| `currency` | TEXT | | yes | Stays |
| `found_as` | TEXT | | yes | Stays |

| Point | |
|---|---|
| Normal form | Unchanged, third. A figure is a value of the key column, not a new column or table |
| Indexes | None new. The primary key serves the same queries |
| Views | `income_statement` gets a column `nonoperating_income`, between net interest expense and pretax income. `fiscal_year_figure`, `cash_flow_statement` and `balance_sheet` are made again as they were |
| Deviation from the schema rules | None. The table stays strict |

SQLite cannot change a `CHECK` in place, so migration `0004_statement_figure_takes_nonoperating_income.sql` builds the table again and copies its rows. The migration run switches the enforcement of foreign keys off while it applies a file and checks every reference before it commits, so `figure_source` is not touched.

## Why

- **A fallback, because a company may stop printing interest.** Nothing is missing in the tools: the line is in no file. Without a fallback the gate stays open for such a company for good.
- **The non-operating line, because it is the smallest line that still holds the interest.** Apple's own calculation file says what is in it.
- **Positive passes, because the gate asks about a burden.** A company whose non-operating line adds to its profit pays nothing net to its lenders and others below the operating line.
- **A figure of its own, because a figure has one meaning (ADR 0048).** Read as net interest expense, the line would have given that figure an amount that is not net interest at most companies. That was measured, see the alternatives.
- **Last, and only after the agent's answer, because the line holds more than interest.** A printed interest line is always the better reading.

## The known weakness

The line holds more than interest. A one-off gain can hide real interest, and a one-off loss can fail a sound company. In Apple's fiscal 2023 the other items were −382 million where the net interest was −183 million. The fallback is good enough to sort a shortlist; what a metric does about it is decided when the metrics are built.

## Consequences

- **44 figures**: 41 of the three statements and 3 share counts. `docs/metric-inputs.md` lists the new one.
- **A database has to be migrated to version 4** before a command opens it again. `pyvalue db migrate` keeps every row; it rebuilds one table, of 616,847 rows in the load of 2026-12-11.
- **The statements load stores no row of the new figure**: its mapping has no row for it.
- **The agent's prompt names the new figure with its meaning**, which makes it version 8. A run of the agent after this asks every case anew.
- **The trial's plain mapping has 145 rows.**
- **The word "gate" joins the glossary**: the author asked what a gate is, and the glossary did not say.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The sentence each yearly report of Apple prints on the interest of its notes payable within 12 months | It is next year's cash on the notes, without commercial paper and without the swaps. Against the two years where the expense is known it said 2.9 billion for 2.9 and 2.9 for 3.9. It is yearly only, so there is no trailing twelve months after the next quarterly report |
| Debt times its rate | The reports give the effective rate only as a range, 0.56% to 5.13% |
| Operating profit less pretax income, worked out | The first proposal. The author wanted the tagged line itself, not a difference of two figures |
| One row of the plain mapping that reads the tag as `net_interest_expense` | Tried in memory on the seven companies on 2026-12-20: 91 of 91 gates and no new problem. But that figure then held the whole non-operating line at five of the seven, −31,735 million at Nvidia, and EBIT changed in seven years of two companies |
| Leaving the gate open and applying the leverage rule alone | Passes Apple, whose leverage is 0.14, but not a company above 1.5 that prints no interest line |

## Not decided here

- **A row for the figure in the reviewed mapping of the statements load.**
- **Whether the scorecard applies the gate's other rule**, leverage at most 1.5.
- **What a metric does about the weakness**, and whether another gate or a rule may read the figure.
- **How many companies print no interest line.** It was not measured beyond the seven.

## Appendix: SQL

Migration `0004_statement_figure_takes_nonoperating_income.sql`, the part that changes:

```sql
DROP VIEW fiscal_year_figure;
DROP VIEW income_statement;
DROP VIEW cash_flow_statement;
DROP VIEW balance_sheet;

CREATE TABLE statement_figure_new (
    company_id INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    figure     TEXT NOT NULL CHECK (figure IN (
                   'revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'ebit',
                   'interest_expense', 'interest_income', 'net_interest_expense', 'nonoperating_income',
                   'pretax_income', 'income_tax', 'net_income', 'net_income_to_parent',
                   -- the cash-flow and balance-sheet names, as in migration 0003
                   ...)),
    -- every other column and constraint as in migration 0003
    ...
) STRICT;

INSERT INTO statement_figure_new (
    company_id, figure, first_day, last_day, amount, currency, found_as
)
SELECT company_id, figure, first_day, last_day, amount, currency, found_as
FROM statement_figure;

DROP TABLE statement_figure;

ALTER TABLE statement_figure_new RENAME TO statement_figure;

-- The four views again. `income_statement` has one more column:
--     max(CASE WHEN figure = 'nonoperating_income' THEN amount END) AS nonoperating_income,
```

Tried on SQLite 3.54.1 against the schema of migration 0003 with the rows of the schema tests: the 12 rows of figures and the 2 rows of traces are kept as they were, the foreign-key check and the integrity check are clean, the table is strict and its index keeps its name. A row of the new figure is taken, also a negative one; an unknown name is refused.
