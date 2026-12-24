# ADR 0123: Income taxes are never working capital added

- **Status**: Accepted
- **Date**: 2026-12-24
- **Decided by**: The author chose decision 1 on 2026-12-24, from three choices put to them with the figures below ("Leave tax lines out"). How it is carried out, decisions 2 to 5, is Claude's and has not been read by the author.
- Settles finding 54 of `docs/poc-agent.md` for taxes. Its other lines, an exchange-rate effect, a distribution, a settlement, stay counted: the author did not choose "Leave out more kinds".

## Context

Working capital added is the lines a cash-flow statement prints in its section of changes in operating assets and liabilities (ADR 0119). Many statements print income taxes there, and the line can be far larger than the rest of the figure, for a reason that is no change in working capital:

| Company and year | The line | With it | Without it |
|---|---|---|---|
| RTX 2017 | "Income taxes" 1,579: the tax act's one-time tax, owed over eight years | -1,527 | 52 |
| Abbott 2024 | "Income taxes" 8,028: mostly a deferred tax from a valuation allowance | 9,217 | 1,189 |

The figure is read by the two gates of owner earnings, where a tax accrual of this size reads as cash freed or tied up by the business.

## Decision

| # | Decision |
|---|---|
| 1 | **A line the page names income taxes is never working capital added**, like a contribution to a pension plan (ADR 0119): taxes payable, receivable, accrued or deferred, and "income taxes, net" |
| 2 | **The load leaves such a line out by its tag's words**: a tag that names an income tax or a deferred tax |
| 3 | **The reader of sections takes it out by the page's name** (`pyvalue.poc.section`): a name that speaks of income taxes or deferred taxes and of nothing else. "Accrued expenses and income taxes payable" names another balance too, and stays |
| 4 | **A row never counts a line the meaning leaves out.** The load passes over such a term of a row for working capital added, so that the rows kept before this record need no new answer, and code goes on refusing a new row that names one |
| 5 | **ADR 0121's decision 8 is taken back**: a line under the tag for deferred income taxes that the page names otherwise, Lumentum's "Income taxes, net", is an income-tax line and is left out |

## Alternatives considered

- **Keep the rule as it is.** Put to the author and not chosen.
- **Leave out more kinds**: exchange-rate effects, distributions from investees, one-off settlements. Put to the author and not chosen.
- **Leave out only a tax line that holds a deferred tax.** Not put: no statement says how much of its line is deferred.

## Consequences

- **1,841 yearly amounts of working capital added moved at 170 companies** (`data/poc/all-us-adr-0125/` against `all-us-adr-0122/`), and no gate's readiness: 4,941 of 5,278 can be worked out, as before. RTX 2017 is 52 million and Abbott 2024 is 1,189 million.

| The moved year is held against | Company-years |
|---|---|
| The page of the report that states it | 1,316 |
| The page of a neighbouring yearly report | 56 |
| The tagged outline only, at seven companies | 67 |
| Nothing: older than the ten years a gate reads | 402 |

- **Fourteen companies print income taxes under a tag of another kind**, "Accrued income taxes" under a tag for accrued taxes, "Prepaid income taxes" under one for prepaid taxes. The load reads those tags, the page's name gave them away (decision 3), and the run `issue-4-u` took them out: 14 cases, 14 kept, USD 0.67, prompt 33.
- **Decision 4 moved the rest with no request**: the rows kept before name a tax line at most of the 170 companies.
- **The 67 company-years no page holds were each read by a blind reader**, as ADR 0124 asks: 59 agreed outright. Five of the six that differed were one line at CBRE, which became ADR 0125. At the end 66 agree and one differs (`docs/readings/poc-working-capital-tax-rule-67.csv`): Yum! Brands' 2016, 23 million where the report of 2018 restates the year to 63 under another count of its weeks, which the load does not take for the same year.
- **The readings of working capital made before this record were read under the meaning before it**, with income taxes counted, and are not held against this state.
