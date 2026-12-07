# ADR 0052: One table of figures replaces the three statement tables, with a table of fiscal years and a table of share counts

- Status: Accepted. Nothing of it is built yet: the tables are created by a migration in part 3 of step 5 (ADR 0045), which drops the four tables of ADR 0029. They are empty, so nothing is lost.
- Date: 2026-12-07
- Supersedes: the four tables of ADR 0029 (`reporting_period`, `income_statement`, `cash_flow_statement`, `balance_sheet`) and its `kind` column of ADR 0034; ADR 0041's section on the statement tables, and its `figure_source`, which now points at a row of the table of figures.
- Goes with: ADR 0048 (the figures), ADR 0050 (their periods), ADR 0051 (the facts), ADR 0053 (the checks). The other tables of ADR 0041 stand.

## Decision

On 2026-12-07 the author agreed one table of figures, one row per company, figure and period, in place of three wide tables with a column per figure. The details below the agreed shape were approved with the plan of the same day.

| Table or view | One row is |
|---|---|
| `fiscal_year` | One fiscal year of a company, by its first and last day |
| `statement_figure` | One figure of a company for one period, or on one day: its amount, its currency, and how it was found |
| `share_count` | One share count of a company, as a report states it: on a day, or as an average over a period, for all shares or for one class |
| `figure_source` | That one row of `statement_figure` rests on one reported fact |
| View `fiscal_year_figure` | A figure of a closed fiscal year: a flow as the sum of the year's rows, a balance on the year's last day |
| Views `income_statement`, `cash_flow_statement`, `balance_sheet` | One company's figures of one period, laid out as a statement for a person |

Three decisions made the wide tables unfit:

| Decision | Why it needs a row per figure and period |
|---|---|
| In-period rows made by the load (ADR 0050) | A figure's rows can cover other periods than its neighbours'. Of 85 quarterly reports, interest income is missing from 20: such a company has four 3-month rows of revenue and one 12-month row of interest income. A wide row has one period for all its columns |
| Each figure says how it was found (ADR 0049) | One column of the row, in place of a second column per figure |
| Each figure carries its currency (ADR 0050) | A figure the newer report does not restate after a change of currency keeps the old one |

## Diagram

```mermaid
erDiagram
    company ||--o{ fiscal_year : "has"
    company ||--o{ statement_figure : "has"
    company ||--o{ share_count : "has"
    statement_figure ||--o{ figure_source : "rests on facts through"
    reported_fact ||--o{ figure_source : "is used by"
    reported_fact ||--o{ share_count : "is taken as"

    company {
        INTEGER company_id PK "defined in ADR 0001"
    }
    fiscal_year {
        INTEGER company_id PK, FK
        TEXT first_day PK
        TEXT last_day UK "optional, empty for the running year"
    }
    statement_figure {
        INTEGER company_id PK, FK
        TEXT figure PK "one of 40 names"
        TEXT first_day "optional, empty for a balance-sheet figure"
        TEXT last_day PK
        INTEGER amount "required, whole units"
        TEXT currency "required"
        TEXT found_as "required"
    }
    share_count {
        INTEGER company_id FK
        TEXT figure "one of 3 names"
        TEXT first_day "optional, only for an average"
        TEXT last_day "required"
        TEXT share_class "optional, empty for all classes"
        INTEGER shares "required"
        INTEGER fact_id FK "required, the fact it is"
    }
    figure_source {
        INTEGER company_id PK, FK "with figure and last_day, the figure"
        TEXT figure PK, FK
        TEXT last_day PK, FK
        INTEGER fact_id PK, FK "a fact it rests on"
    }
    reported_fact {
        INTEGER fact_id PK "defined in ADR 0041 and ADR 0051"
    }
```

`PK` is a primary key, `FK` a foreign key, `UK` a column that is unique for its company. `company` and `reported_fact` are shown with their keys only.

## Tables

How to read the tables below:

- **Key**: `PK` is the primary key; where several columns are marked `PK`, together they are the key. `FK` is a foreign key.
- **Required**: "yes" means the column can never be empty. "no" means an empty value is a valid state, which the Meaning column explains.
- **Example rows** are real unless they say otherwise. The ids are made up.

### `fiscal_year`

One row per fiscal year of a company. The load writes the years from the periods the yearly reports' income and cash-flow statements cover (ADR 0050).

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK → `company.company_id` | yes | The company must exist | The company |
| `first_day` | TEXT | PK | yes | A date | The first day of the year |
| `last_day` | TEXT | Unique for the company | no | A date, after `first_day` | The last day of the year. Empty for the running year, until a yearly report states its end |

A company has at most one running year.

| `company_id` | `first_day` | `last_day` | Read as |
|---|---|---|---|
| 1 (Home Depot) | `2025-02-03` | `2026-02-01` | The fiscal year 2025, a 52-week year ending on a Sunday |
| 1 (Home Depot) | `2026-02-02` | | The running year, after three quarterly reports |
| 2 (Lockheed Martin) | `2025-01-01` | `2025-12-31` | A calendar year |

### `statement_figure`

One row per company, figure and period. A flow figure's rows are in-period and never overlap; a balance-sheet figure is on its date (ADR 0050).

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK → `company.company_id` | yes | The company must exist | The company |
| `figure` | TEXT | PK | yes | One of the 40 statement figures of ADR 0048 | The figure |
| `first_day` | TEXT | | no | A date, before `last_day`. Empty exactly when the figure is a balance-sheet figure | The first day of the period |
| `last_day` | TEXT | PK | yes | A date | The last day of the period, or the day of the balance |
| `amount` | INTEGER | | yes | A whole number; not negative for the figures listed under **Signs**, unless made by subtraction; above zero for total assets | The amount in whole units of the currency: dollars, not millions |
| `currency` | TEXT | | yes | Three upper-case letters | The ISO 4217 code of the amount's currency |
| `found_as` | TEXT | | yes | `stated`, `sign_corrected`, `sum_of_parts`, `worked_out` or `subtracted`; `subtracted` only for a period | How the amount was found (below) |

| `found_as` | Meaning |
|---|---|
| `stated` | A report states it under a mapped tag, for this period |
| `sign_corrected` | Stated, with its sign turned by a sign row of the mapping file (ADR 0049) |
| `sum_of_parts` | The sum of the parts of a line a report shows only split up (ADR 0051) |
| `worked_out` | A rule of the second pass, from other figures of the same period (ADR 0049) |
| `subtracted` | The difference of two years to date (ADR 0050) |

| `company_id` | `figure` | `first_day` | `last_day` | `amount` | `currency` | `found_as` | Read as |
|---|---|---|---|---|---|---|---|
| 1 (Home Depot) | `net_income` | `2025-08-04` | `2025-11-02` | 3601000000 | `USD` | `stated` | The third quarter of 2025, as the third-quarter report of 2026 states it beside its own |
| 1 (Home Depot) | `net_income` | `2025-11-03` | `2026-02-01` | 2571000000 | `USD` | `subtracted` | The fourth quarter of 2025: the year, 14,156 million, less its nine months, 11,585 million |
| 1 (Home Depot) | `net_income` | `2026-08-03` | `2026-11-01` | 3713000000 | `USD` | `stated` | The third quarter of 2026 |
| 2 (Lockheed Martin) | `cost_of_revenue` | `2025-01-01` | `2025-12-31` | 68359000000 | `USD` | `sum_of_parts` | Cost of sales of products and of services, added up |
| 3 (Walt Disney) | `interest_expense` | `2022-10-02` | `2023-09-30` | 1973000000 | `USD` | `sign_corrected` | Tagged as -1,973 million |

### `share_count`

One row per share count a report states, as it states it (ADR 0050). An average covers a period; a count is on one day. Counts are not added or subtracted across periods, so a three-month and a nine-month average can both be there.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | FK → `company.company_id` | yes | The company must exist | The company |
| `figure` | TEXT | | yes | `shares_outstanding`, `shares_outstanding_cover` or `diluted_shares_average` | Which count (ADR 0048) |
| `first_day` | TEXT | | no | A date, before `last_day`. Given exactly for `diluted_shares_average` | The first day of the period an average covers |
| `last_day` | TEXT | | yes | A date | The day of the count, or the last day of the average's period |
| `share_class` | TEXT | | no | Not empty | The source's name for one class of share, taken from the fact's breakdown (ADR 0051). Empty for all classes together |
| `shares` | INTEGER | | yes | Above zero | The number of shares |
| `fact_id` | INTEGER | FK → `reported_fact.fact_id` | yes | The fact must exist | The fact the count is: the newest report's statement of it |

A count is stored once: no two rows agree in company, figure, day, period and class.

| `company_id` | `figure` | `first_day` | `last_day` | `share_class` | `shares` | Read as |
|---|---|---|---|---|---|---|
| 4 (Meta) | `shares_outstanding` | | `2025-12-31` | `us-gaap:CommonClassAMember` | 2187000000 | Meta's class A shares; it states no count for all classes |
| 4 (Meta) | `shares_outstanding` | | `2025-12-31` | `us-gaap:CommonClassBMember` | 343000000 | Its class B shares |
| 5 (Apple) | `shares_outstanding` | | `2026-09-26` | | 14532259000 | All of Apple's shares |
| 6 (made up) | `diluted_shares_average` | `2026-07-01` | `2026-09-30` | | 2560000000 | The average of a third quarter |
| 6 (made up) | `diluted_shares_average` | `2026-01-01` | `2026-09-30` | | 2570000000 | The average of the nine months, from the same report |

### `figure_source`

One row per figure and fact it rests on. A figure can rest on several facts, and a fact can serve several figures.

| Column | Type | Key | Required | Constraint | Meaning |
|---|---|---|---|---|---|
| `company_id` | INTEGER | PK, FK, with `figure` and `last_day` → `statement_figure` | yes | The figure must exist | The company whose figure it is |
| `figure` | TEXT | PK, FK, as above | yes | As above | The figure |
| `last_day` | TEXT | PK, FK, as above | yes | As above | The last day of the figure's period |
| `fact_id` | INTEGER | PK, FK → `reported_fact.fact_id` | yes | The fact must exist | A fact it rests on |

| How the figure was found | The facts it names |
|---|---|
| `stated`, `sign_corrected` | The fact under the mapped tag |
| `sum_of_parts` | Each part |
| `subtracted` | The two years to date |
| `worked_out` | The facts of every figure the rule read |

A share count needs no trace: it is one fact, named on its row.

## Rules

### Signs

The figures that cannot be negative, because each is an amount paid, charged or held: `cost_of_revenue`, `interest_expense`, `capital_expenditure`, `intangible_purchases`, `depreciation_amortization`, `dividends_paid`, `share_repurchases`, `share_issuance`, `current_assets`, `cash`, `short_term_investments`, `long_term_marketable_securities`, `goodwill`, `other_intangible_assets`, `current_liabilities`, `short_term_debt`, `long_term_debt`, `total_debt`, `finance_lease_liabilities`, `operating_lease_liabilities`, `total_liabilities`, `preferred_stock`. `total_assets` and `liabilities_and_equity` must be above zero. These are the figures a sign row may be written for (ADR 0049).

A row made by subtraction may be negative: a restatement a cash-flow statement cannot show lands in it, and refusing it would break the year's sum (ADR 0050). The load reports it (ADR 0053). Every other figure can have either sign: revenue, income, tax, equity, net interest, interest income in years of negative rates.

### What a metric reads

| Question | Read from |
|---|---|
| A figure of each fiscal year | The view `fiscal_year_figure` |
| A figure over the trailing twelve months | One function in code, over the newest rows of `statement_figure` (ADR 0050) |
| The newest balance | The newest row of the figure in `statement_figure` |
| A share count | `share_count` |

### The views

| View | What it gives |
|---|---|
| `fiscal_year_figure` | For every closed fiscal year and figure: a flow as the sum of the rows inside the year, given only where they cover the whole year in one currency; a balance on the year's last day. A year whose rows leave a gap, or change currency, has no flow figure there |
| `income_statement` | One line per company, period and currency, with a column per income-statement figure. A figure whose row covers another period, such as a 12-month interest income beside 3-month revenue, is on its own line |
| `cash_flow_statement` | The same for the cash-flow figures |
| `balance_sheet` | One line per company, day and currency, with a column per balance-sheet figure |

The three statement views keep the names of the tables they replace, so a person reading the database finds the statements where they were.

## What the schema does not enforce

| Not enforced | Consequence |
|---|---|
| That a figure's rows do not overlap and leave no gap inside a year | The load makes them so (ADR 0050). The fiscal-year view gives no flow figure for a year with a gap |
| That a row falls inside one fiscal year | The load writes the years with the rows. A row outside every year is in no fiscal-year figure |
| That two fiscal years of a company do not overlap | The load reads them from the yearly reports |
| That a figure of `figure_source` rests on facts of its own company | The load builds a company's figures from that company's documents only |
| That a share count's figure, dates and class are its fact's | The load copies them from the fact |
| That the list of 40 figures is the code's list | A test holds the two together, as for the 28 today |

## Indexes

| Index | Created by | Query it serves |
|---|---|---|
| `fiscal_year (company_id, first_day)` | The primary key | The years of one company; the foreign-key check when a company is deleted |
| `fiscal_year (company_id, last_day)` | The unique constraint | The year that ends on a day |
| `fiscal_year (company_id) WHERE last_day IS NULL` | `fiscal_year_running`, unique | That a company has one running year |
| `statement_figure (company_id, figure, last_day)` | The primary key | The history of one figure, the newest rows for the trailing twelve months, the rows of a fiscal year; the foreign-key checks of `figure_source` and of a deleted company |
| `share_count (company_id, figure, last_day, first_day, share_class)` | `share_count_once`, unique | The counts of one company; that a count is stored once |
| `share_count (fact_id)` | `share_count_fact_id` | The foreign-key check when a fact is deleted |
| `figure_source (company_id, figure, last_day, fact_id)` | The primary key | The facts behind one figure |
| `figure_source (fact_id)` | `figure_source_fact_id` | The figures a fact is used for; the foreign-key check when a fact is deleted |

## Normalisation

All four tables are in Boyce-Codd normal form.

| Point | Reasoning |
|---|---|
| A row does not store its fiscal year | The year follows from the row's dates and `fiscal_year`. A column for it would depend on part of the key, the company and the day, and could disagree with the dates |
| The currency is on the figure's row | It depends on the whole key: after a change of reporting currency, two figures of one period can be in two currencies (ADR 0050) |
| A figure as stated, and a figure as taken, are different things | As ADR 0041 put it for the statement tables: `reported_fact.value` is what a document says; `statement_figure.amount` is what pyvalue takes, by a rule, and `figure_source` says from what |
| A share count names its fact | Each count is one fact, chosen by the rule that the newer report wins. The row repeats the fact's day and number so a metric reads counts without a join, as `statement_figure` repeats a stated amount |
| No surrogate keys | Each table's natural key is short and stable within a load |

## Why

- **The author agreed the shape:** "yes", after the three reasons above.
- **A new figure is a name, not a column.** The screen will change (ADR 0048); adding a figure changes the list of names in a migration, not the shape of a table.
- **One rule for every period, one rule for signs.** The wide tables needed a period rule per table and a constraint per column.
- **The fiscal year in its own table** says where each year starts and ends, including a 53-week year, a short year and the running year, without a fiscal-year number that the cover data gets wrong.
- **Share counts apart,** because they come by class, the cover page has its own day, and an average cannot be added across periods.

## Evidence

**The SQL in the appendix was run** on 2026-12-07 in a scratch SQLite database (version 3.54.1), with the stubs of `company` and `document` and the `reported_fact` of ADR 0051.

- **29 valid statements were accepted:** Home Depot's fiscal year 2025 and running year, its net income as eight quarters (the fourth quarter of 2025 made by subtraction), a 12-month interest income beside them, a capital expenditure of -20 made by subtraction, Lockheed's cost of sales from two facts with their trace, Disney's corrected interest expense, Meta's counts by class, and a three-month and a nine-month average from one report.
- **30 invalid statements were each refused by the constraint meant for it:** a balance with a first day, a flow without one, a figure pyvalue does not have, a stated negative capital expenditure, a worked-out negative cash, total assets of zero, a currency in lower case, an unknown way of finding, a period that ends before it starts, a date that does not exist, a balance made by subtraction, the same figure and day twice, an amount with a fraction, a figure of a company that does not exist, a second running year, a fiscal year that ends before it starts, two fiscal years ending on one day, a share count of zero, an average without a period, a count on one day with a period, the same count twice, a count of an unknown fact, a trace to a figure or a fact that does not exist, the same trace twice, deleting a traced figure or a fact a figure rests on, an empty breakdown, a breakdown without a member, and the same fact and breakdown twice.
- **The views and the queries gave the expected figures:** `fiscal_year_figure` gave Home Depot's net income of 2025 as 14,156 million from four rows, and Lockheed's cost of revenue as 68,359 million. The newest rows of net income that make 12 months added up to 14,339 million. Three lookups were checked with the query planner, and each searched the index named for it: a figure's history, the figures a fact is used for, and the count a fact is.
- **Size:** at most about two million rows of `statement_figure` once quarterly reports are read for ten years: 1,078 companies, 40 figures, ten years of one to four rows, and a balance on each date.

## Consequences

- **A migration in part 3** drops `reporting_period`, `income_statement`, `cash_flow_statement` and `balance_sheet`, creates these tables and views, and creates `source`, `company_source`, `document` and `reported_fact` of ADR 0041 and ADR 0051 with them. `docs/database/` changes in the same commit.
- **`pyvalue.db` gets a repository per table:** `FiscalYearRepository`, `StatementFigureRepository`, `ShareCountRepository`, `FigureSourceRepository`; the views are read through the repository of the table they are mainly about.
- **The code's list of figures** (`pyvalue.statements.figures`) becomes the 43 names, and says which are balance-sheet figures, which cannot be negative, and which are share counts; a test holds it to the schema.
- **The fiscal-year view is the one place a year's figure is formed;** a metric never adds rows of a year itself.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Three wide tables, one column per figure, as ADR 0029 | A wide row has one period for all its figures; how a figure was found would need a second column per figure; a currency per row cannot follow a figure that was not restated |
| A fiscal-year column on each row of `statement_figure` | Depends on part of the key, and can disagree with the row's dates |
| Share counts as rows of `statement_figure` | They come by class, the cover page's count has its own day, and an average is neither a flow to subtract nor a balance |
| A trace table for share counts | Each count is one fact; its row names it |
| The fiscal-year figures stored as rows | The same amount twice: the year and its quarters. A view gives it from the rows |
| A view for the trailing twelve months | The fallback to the fiscal year, and saying which was taken, is clearer as one function in code |

## Not decided here

- **The names of the repositories' methods,** made when a component first needs each (the project's rule).
- **Where a mapping row's company is recorded in the trace,** if a person needs to see which row was used. The mapping file and the trace together say it today.
- **Prices, and the market value they make with a share count** (ADR 0042).

## Appendix: SQL

The exact statements, for SQLite. They say the same as the tables above. `company` is as in ADR 0001 and `reported_fact` as in ADR 0041 and ADR 0051.

```sql
CREATE TABLE fiscal_year (
    company_id INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    first_day  TEXT NOT NULL CHECK (first_day IS date(first_day)),
    -- Empty for the running year, until a yearly report states its end.
    last_day   TEXT CHECK (last_day IS NULL OR last_day IS date(last_day)),
    PRIMARY KEY (company_id, first_day),
    UNIQUE (company_id, last_day),
    CHECK (first_day < last_day)
) STRICT;

-- A company has at most one running year.
CREATE UNIQUE INDEX fiscal_year_running ON fiscal_year (company_id) WHERE last_day IS NULL;

CREATE TABLE statement_figure (
    company_id INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    figure     TEXT NOT NULL CHECK (figure IN (
                   'revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'ebit',
                   'interest_expense', 'interest_income', 'net_interest_expense', 'pretax_income',
                   'income_tax', 'net_income', 'net_income_to_parent',
                   'operating_cash_flow', 'depreciation_amortization', 'capital_expenditure',
                   'intangible_purchases', 'dividends_paid', 'share_repurchases', 'share_issuance',
                   'stock_based_compensation',
                   'total_assets', 'current_assets', 'cash', 'short_term_investments',
                   'long_term_marketable_securities', 'goodwill', 'other_intangible_assets',
                   'current_liabilities', 'short_term_debt', 'long_term_debt', 'total_debt',
                   'finance_lease_liabilities', 'operating_lease_liabilities', 'total_liabilities',
                   'equity', 'minority_interest', 'preferred_stock', 'total_equity',
                   'liabilities_and_equity', 'temporary_equity')),
    -- Empty for a balance-sheet figure, which is the state on one day.
    first_day  TEXT CHECK (first_day IS NULL OR first_day IS date(first_day)),
    last_day   TEXT NOT NULL CHECK (last_day IS date(last_day)),
    amount     INTEGER NOT NULL,
    currency   TEXT NOT NULL CHECK (currency GLOB '[A-Z][A-Z][A-Z]'),
    found_as   TEXT NOT NULL CHECK (found_as IN (
                   'stated', 'sign_corrected', 'sum_of_parts', 'worked_out', 'subtracted')),
    PRIMARY KEY (company_id, figure, last_day),
    CHECK (first_day < last_day),
    -- A balance-sheet figure has no first day; every other figure has one.
    CHECK ((first_day IS NULL) = (figure IN (
               'total_assets', 'current_assets', 'cash', 'short_term_investments',
               'long_term_marketable_securities', 'goodwill', 'other_intangible_assets',
               'current_liabilities', 'short_term_debt', 'long_term_debt', 'total_debt',
               'finance_lease_liabilities', 'operating_lease_liabilities', 'total_liabilities',
               'equity', 'minority_interest', 'preferred_stock', 'total_equity',
               'liabilities_and_equity', 'temporary_equity'))),
    -- Only a period can be the difference of two years to date.
    CHECK (found_as <> 'subtracted' OR first_day IS NOT NULL),
    -- The figures that cannot be negative. A row made by subtraction may be:
    -- a restatement the cash-flow statement cannot show lands in it.
    CHECK (amount >= 0 OR found_as = 'subtracted' OR figure NOT IN (
               'cost_of_revenue', 'interest_expense',
               'capital_expenditure', 'intangible_purchases', 'depreciation_amortization',
               'dividends_paid', 'share_repurchases', 'share_issuance',
               'current_assets', 'cash', 'short_term_investments', 'long_term_marketable_securities',
               'goodwill', 'other_intangible_assets', 'current_liabilities', 'short_term_debt',
               'long_term_debt', 'total_debt', 'finance_lease_liabilities',
               'operating_lease_liabilities', 'total_liabilities', 'preferred_stock')),
    -- A company has assets.
    CHECK (amount > 0 OR figure NOT IN ('total_assets', 'liabilities_and_equity'))
) STRICT;

CREATE TABLE share_count (
    company_id  INTEGER NOT NULL REFERENCES company (company_id) ON DELETE RESTRICT,
    figure      TEXT NOT NULL CHECK (figure IN (
                    'shares_outstanding', 'shares_outstanding_cover', 'diluted_shares_average')),
    -- Only an average covers a period; a count is on one day.
    first_day   TEXT CHECK (first_day IS NULL OR first_day IS date(first_day)),
    last_day    TEXT NOT NULL CHECK (last_day IS date(last_day)),
    -- The source's name for one class of share; empty for all classes together.
    share_class TEXT CHECK (share_class <> '' AND share_class = trim(share_class)),
    shares      INTEGER NOT NULL CHECK (shares > 0),
    fact_id     INTEGER NOT NULL REFERENCES reported_fact (fact_id) ON DELETE RESTRICT,
    CHECK (first_day < last_day),
    CHECK ((first_day IS NULL) = (figure <> 'diluted_shares_average'))
) STRICT;

CREATE UNIQUE INDEX share_count_once ON share_count (
    company_id, figure, last_day, coalesce(first_day, ''), coalesce(share_class, '')
);
CREATE INDEX share_count_fact_id ON share_count (fact_id);

CREATE TABLE figure_source (
    company_id INTEGER NOT NULL,
    figure     TEXT NOT NULL,
    last_day   TEXT NOT NULL,
    fact_id    INTEGER NOT NULL REFERENCES reported_fact (fact_id) ON DELETE RESTRICT,
    PRIMARY KEY (company_id, figure, last_day, fact_id),
    FOREIGN KEY (company_id, figure, last_day)
        REFERENCES statement_figure (company_id, figure, last_day) ON DELETE RESTRICT
) STRICT;

CREATE INDEX figure_source_fact_id ON figure_source (fact_id);

-- A figure of each closed fiscal year: a flow is the sum of the year's rows,
-- given only where they cover the whole year in one currency; a balance is
-- the amount on the year's last day.
CREATE VIEW fiscal_year_figure AS
SELECT y.company_id, y.first_day, y.last_day, f.figure,
       sum(f.amount) AS amount, min(f.currency) AS currency, count(*) AS rows
FROM fiscal_year AS y
JOIN statement_figure AS f
  ON f.company_id = y.company_id
 AND f.first_day >= y.first_day
 AND f.last_day <= y.last_day
WHERE y.last_day IS NOT NULL
GROUP BY y.company_id, y.first_day, y.last_day, f.figure
HAVING count(DISTINCT f.currency) = 1
   AND min(f.first_day) = y.first_day
   AND max(f.last_day) = y.last_day
   -- Rows never overlap, so they cover the year when their days add up to its days.
   AND sum(julianday(f.last_day) - julianday(f.first_day) + 1)
       = julianday(y.last_day) - julianday(y.first_day) + 1
UNION ALL
SELECT y.company_id, y.first_day, y.last_day, f.figure, f.amount, f.currency, 1
FROM fiscal_year AS y
JOIN statement_figure AS f
  ON f.company_id = y.company_id
 AND f.first_day IS NULL
 AND f.last_day = y.last_day;

-- The three statements laid out for a person, one line per company and period.
CREATE VIEW income_statement AS
SELECT company_id, first_day, last_day, currency,
       max(CASE WHEN figure = 'revenue' THEN amount END) AS revenue,
       max(CASE WHEN figure = 'cost_of_revenue' THEN amount END) AS cost_of_revenue,
       max(CASE WHEN figure = 'gross_profit' THEN amount END) AS gross_profit,
       max(CASE WHEN figure = 'operating_income' THEN amount END) AS operating_income,
       max(CASE WHEN figure = 'ebit' THEN amount END) AS ebit,
       max(CASE WHEN figure = 'interest_expense' THEN amount END) AS interest_expense,
       max(CASE WHEN figure = 'interest_income' THEN amount END) AS interest_income,
       max(CASE WHEN figure = 'net_interest_expense' THEN amount END) AS net_interest_expense,
       max(CASE WHEN figure = 'pretax_income' THEN amount END) AS pretax_income,
       max(CASE WHEN figure = 'income_tax' THEN amount END) AS income_tax,
       max(CASE WHEN figure = 'net_income' THEN amount END) AS net_income,
       max(CASE WHEN figure = 'net_income_to_parent' THEN amount END) AS net_income_to_parent
FROM statement_figure
WHERE figure IN ('revenue', 'cost_of_revenue', 'gross_profit', 'operating_income', 'ebit',
                 'interest_expense', 'interest_income', 'net_interest_expense', 'pretax_income',
                 'income_tax', 'net_income', 'net_income_to_parent')
GROUP BY company_id, first_day, last_day, currency;

CREATE VIEW cash_flow_statement AS
SELECT company_id, first_day, last_day, currency,
       max(CASE WHEN figure = 'operating_cash_flow' THEN amount END) AS operating_cash_flow,
       max(CASE WHEN figure = 'depreciation_amortization' THEN amount END) AS depreciation_amortization,
       max(CASE WHEN figure = 'capital_expenditure' THEN amount END) AS capital_expenditure,
       max(CASE WHEN figure = 'intangible_purchases' THEN amount END) AS intangible_purchases,
       max(CASE WHEN figure = 'dividends_paid' THEN amount END) AS dividends_paid,
       max(CASE WHEN figure = 'share_repurchases' THEN amount END) AS share_repurchases,
       max(CASE WHEN figure = 'share_issuance' THEN amount END) AS share_issuance,
       max(CASE WHEN figure = 'stock_based_compensation' THEN amount END) AS stock_based_compensation
FROM statement_figure
WHERE figure IN ('operating_cash_flow', 'depreciation_amortization', 'capital_expenditure',
                 'intangible_purchases', 'dividends_paid', 'share_repurchases', 'share_issuance',
                 'stock_based_compensation')
GROUP BY company_id, first_day, last_day, currency;

CREATE VIEW balance_sheet AS
SELECT company_id, last_day, currency,
       max(CASE WHEN figure = 'total_assets' THEN amount END) AS total_assets,
       max(CASE WHEN figure = 'current_assets' THEN amount END) AS current_assets,
       max(CASE WHEN figure = 'cash' THEN amount END) AS cash,
       max(CASE WHEN figure = 'short_term_investments' THEN amount END) AS short_term_investments,
       max(CASE WHEN figure = 'long_term_marketable_securities' THEN amount END) AS long_term_marketable_securities,
       max(CASE WHEN figure = 'goodwill' THEN amount END) AS goodwill,
       max(CASE WHEN figure = 'other_intangible_assets' THEN amount END) AS other_intangible_assets,
       max(CASE WHEN figure = 'current_liabilities' THEN amount END) AS current_liabilities,
       max(CASE WHEN figure = 'short_term_debt' THEN amount END) AS short_term_debt,
       max(CASE WHEN figure = 'long_term_debt' THEN amount END) AS long_term_debt,
       max(CASE WHEN figure = 'total_debt' THEN amount END) AS total_debt,
       max(CASE WHEN figure = 'finance_lease_liabilities' THEN amount END) AS finance_lease_liabilities,
       max(CASE WHEN figure = 'operating_lease_liabilities' THEN amount END) AS operating_lease_liabilities,
       max(CASE WHEN figure = 'total_liabilities' THEN amount END) AS total_liabilities,
       max(CASE WHEN figure = 'equity' THEN amount END) AS equity,
       max(CASE WHEN figure = 'minority_interest' THEN amount END) AS minority_interest,
       max(CASE WHEN figure = 'preferred_stock' THEN amount END) AS preferred_stock,
       max(CASE WHEN figure = 'total_equity' THEN amount END) AS total_equity,
       max(CASE WHEN figure = 'liabilities_and_equity' THEN amount END) AS liabilities_and_equity,
       max(CASE WHEN figure = 'temporary_equity' THEN amount END) AS temporary_equity
FROM statement_figure
WHERE first_day IS NULL
GROUP BY company_id, last_day, currency;
```
