# ADR 0051: A main-statement line shown only split up is kept as facts, with its breakdown

- Status: Accepted. Nothing of it is built yet: `reported_fact` is created with the code that first fills it, in part 3 of step 5 (ADR 0045). ADR 0055 settles which breakdowns are added up: product or service, and class of share.
- Date: 2026-12-07
- Amends: ADR 0041's rule on what is kept as a fact, and its column `share_class`, which becomes the column `breakdown`. The rest of ADR 0041's `reported_fact` stands.
- Goes with: ADR 0049, whose mapping decides which parts are added up.

## Decision

ADR 0041 keeps every figure a document states for the company as a whole, under any tag, and a figure for one class of share; it leaves out every other breakdown. The census of the SEC's filings found one gap: a company that prints a main-statement line only split up, with no total.

| Lockheed Martin, 2025, million dollars | Stated as |
|---|---|
| Revenue | 75,048, for the company as a whole |
| Cost of sales, products | 57,020, a breakdown |
| Cost of sales, services | 11,339, a breakdown |

Under ADR 0041 the two cost lines are not kept, so Lockheed's cost of revenue (68,359) and gross profit (6,689) could not be made, although its statement shows them. On 2026-12-07 the author agreed:

| # | Decision |
|---|---|
| 1 | **A figure with a breakdown is also kept when its tag is a line of a main statement and that report shows the line only split up.** The rest of ADR 0041's rule stands: segment and regional breakdowns, and everything split up in the notes, stay out |
| 2 | **A fact records the breakdown it belongs to,** as the source writes it: the dimension and the member, such as products within products and services. A class of share is one case of it. The column `breakdown` replaces `share_class` |
| 3 | **Which parts are added up is the mapping's work** (ADR 0049): only the parts of one breakdown, the ones the statement itself shows. The table of figures holds the sum, found as `sum_of_parts`, and the trace names the facts it rests on. A metric never sees a breakdown |

The author asked whether this changes the table of figures. It does not:

| Layer | What it holds for Lockheed's cost of sales |
|---|---|
| Reported facts | Two rows, as the filing states them: 57,020 for products and 11,339 for services, each with its breakdown |
| The trace (`figure_source`) | Two rows, linking the figure to those two facts |
| The table of figures | One row: `cost_of_revenue`, 68,359, found as `sum_of_parts` |

## The column

| Column | Type | Required | Constraint | Meaning |
|---|---|---|---|---|
| `breakdown` | TEXT | no | Not empty; at least one `dimension=member` | The breakdown the figure is stated for, as the source writes it: `srt:ProductOrServiceAxis=us-gaap:ProductMember`. Where a figure is broken down along two dimensions, both, joined by `\|` in the order of their names. Empty for a figure of the company as a whole |

A document states a figure once: no two rows agree in document, tag, period, unit, consolidation and breakdown.

| `tag` | `period_end` | `value` | `breakdown` | Read as |
|---|---|---|---|---|
| `us-gaap:CostOfGoodsAndServicesSold` | `2025-12-31` | 57020000000 | `srt:ProductOrServiceAxis=us-gaap:ProductMember` | Lockheed's cost of sales of products |
| `us-gaap:CostOfGoodsAndServicesSold` | `2025-12-31` | 11339000000 | `srt:ProductOrServiceAxis=us-gaap:ServiceMember` | Its cost of sales of services |
| `us-gaap:CommonStockSharesOutstanding` | `2025-12-31` | 2187000000 | `us-gaap:StatementClassOfStockAxis=us-gaap:CommonClassAMember` | Meta's class A shares, which ADR 0041 kept with `share_class` |

## Why

- **The statement shows the total;** only the tagging splits it. A rule that cannot read it would leave Lockheed, Boeing, General Dynamics, RTX, Thermo Fisher, Verizon, AT&T, General Motors and Disney without a cost of revenue.
- **Small:** 2% more facts, against two to five times as many if every breakdown were kept.
- **One column for one thing.** A class of share is a breakdown like any other; two columns would let a fact carry both kinds in two places.
- **The trace stays whole.** A sum worked out by the reader without keeping its parts would point at nothing.

## Evidence

Measured on 2026-12-07 on the 5,718 tagged reports.

| Point | Measurement |
|---|---|
| Main-statement lines shown only split up, for the report's year | 10,808 of 544,146 (2.0%) |
| Facts it adds | About 99,000 across all periods, against 4.5 million facts of the whole company |
| The lines, by how many reports show them so | Common stock and preferred stock by class of share, 454 and 158 reports; cost of sales by products and services, 425 reports and 59 more under another tag; revenue by products and services, 142 reports, where the total sits under another tag; several hundred lines of a subsidiary that files in the same report as its parent, mostly utilities |
| Recent reports with cost of sales only split up | Lockheed Martin, Boeing, General Dynamics, RTX, Thermo Fisher, Verizon, AT&T, General Motors, Walt Disney, among about 50 filed in 2026 |
| The column | Run in a scratch database with the tables of ADR 0052: a breakdown that is empty, or has no member, was refused; the same fact with the same breakdown twice was refused |

## Consequences

- **The reader of a source keeps these facts** and writes their breakdown; ADR 0041's class of share is read from the same column.
- **A subsidiary's lines in a parent's filing are kept but never added up.** The parent's own total is in the filing.
- **The table of share counts takes its class from the fact's breakdown** (ADR 0052).

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep every breakdown | Two to five times the rows (ADR 0041), for figures nothing reads |
| Add the parts in the reader, and keep only the sum | No fact for the trace to point at |
| Keep `share_class` and add a second column for other breakdowns | Two columns for one kind of thing |

## Not decided here

- **How the reader recognises the breakdown a statement shows,** and which dimensions it reads. With the reader, in part 3.

## Appendix: SQL

`reported_fact` as ADR 0041 gave it, with `breakdown` in place of `share_class`. `document` is as in ADR 0041.

```sql
CREATE TABLE reported_fact (
    fact_id       INTEGER PRIMARY KEY,
    document_id   INTEGER NOT NULL REFERENCES document (document_id) ON DELETE RESTRICT,
    tag           TEXT NOT NULL CHECK (tag <> '' AND tag = trim(tag)),
    label         TEXT CHECK (label <> '' AND label = trim(label)),
    period_start  TEXT CHECK (period_start IS NULL OR period_start IS date(period_start)),
    period_end    TEXT NOT NULL CHECK (period_end IS date(period_end)),
    unit          TEXT NOT NULL CHECK (unit = 'shares' OR unit GLOB '[A-Z][A-Z][A-Z]'),
    value         INTEGER NOT NULL,
    rounded_to    INTEGER CHECK (rounded_to > 0),
    consolidation TEXT NOT NULL CHECK (consolidation IN ('group', 'parent')),
    -- The breakdown a figure is stated for, as the source writes it:
    -- 'dimension=member', several joined by '|' in the order of their names.
    -- Empty for a figure of the company as a whole.
    breakdown     TEXT CHECK (breakdown <> '' AND breakdown = trim(breakdown) AND breakdown GLOB '?*=?*'),
    page          INTEGER CHECK (page > 0),
    -- Passes for a balance, whose period_start is NULL.
    CHECK (period_start < period_end)
) STRICT;

-- One row per figure a document states. The two columns that may be empty are
-- compared as '' here, because a unique index treats every NULL as different.
CREATE UNIQUE INDEX reported_fact_once ON reported_fact (
    document_id, tag, period_end, coalesce(period_start, ''), unit, consolidation, coalesce(breakdown, '')
);
```
