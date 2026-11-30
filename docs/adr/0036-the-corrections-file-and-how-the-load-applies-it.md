# ADR 0036: The corrections file, and how the statements load applies it

- Status: Accepted
- Date: 2026-11-30
- Settles: the corrections file of ADR 0033, the other half of its step 2, and step 3's first work list. Amends two details of ADR 0033: a correction is applied after the rules of ADR 0035, and `replaces` is the value the load reads after them. A row that is not applied is reported as `correction_not_applied`, of which "out of date" is one reason. ADR 0037 (2026-11-30) changes how step 3 fills the file: a row is accepted by code checks, not approved by the author, and the pass starts on the payloads saved on 2026-11-27, before the refresh.

## Decision

The statements load reads a committed file of corrections, `src/pyvalue/fundamentals/decisions/correction.csv`, on every run, and applies each row after the rules and before the checks. The file starts with its header only: rows are added by step 3 of ADR 0033, each approved by the author.

### The file

The columns are ADR 0033's, unchanged: `isin`, `statement`, `period_end`, `months`, `action`, `figure`, `value`, `replaces`, `company`, `decided_on`, `decided_by`, `evidence`. A row names a stored row the way the tables and the findings report do: the security whose payload is read, the statement, the date and the length.

A security has many rows, one per correction, so the file is not one of the decision files keyed by ISIN (`decision_file.read_decisions`). Like them, it has no constraints of its own, and the load refuses to run on a file with an invalid row, naming the row:

| Column | A row is refused when |
|---|---|
| `statement` | It is not `income_statement`, `cash_flow_statement` or `balance_sheet` |
| `months` | It is not 3, 6, 9 or 12 for an income or cash-flow statement, or not empty for a balance sheet |
| `action` | It is not `set`, `empty`, `leave_out` or `keep`; or it is `keep` on an interim income or cash-flow row, which no check leaves out on its own |
| `figure` | It is not a column of that statement, for `set` and `empty`; or it is not empty, for `leave_out` and `keep` |
| `value` | It is not a whole number, for `set`; or it is not empty, for the others. A value the tables would refuse is refused here: below zero for a figure that cannot be (ADR 0029), except an interim capital expenditure (ADR 0035), or absurd (ADR 0030) |
| `replaces` | It is not a whole number or empty, for `set`; it is empty, for `empty`, which must say what it empties; or it is not empty, for `leave_out` and `keep` |
| `company`, `decided_by`, `evidence` | The company or the evidence is empty, or `decided_by` is not `agent` or `author` |

Two rows conflict, and the file is refused, when they name the same row and figure, or when one leaves out a row that the other sets or empties a figure of.

### Where a correction is applied: after the rules, before the checks

| Row | When it is corrected |
|---|---|
| A fiscal year's row, and a balance sheet on a fiscal year end | On the payload's yearly figures, right after the rules on reported figures and before either reader starts. Every step after it sees the corrected figure: the scale test against the years around it, the checks, the zero-interest test against the balance sheet, and the proof of the interim rows against their year |
| An interim income or cash-flow value | When the interim reader has given it its length, by a build or a rule of ADR 0035. The correction applies to the value stored on its date with its `months`; a value stored with another length, or not at all, is not corrected. The running year's values are corrected the same way. A figure's year whose corrected values add up to the year loses its `interim_does_not_add_up` warning |
| An interim balance sheet | When the interim reader places it |

- **A check never undoes a correction** (ADR 0033): a corrected figure is not emptied, and a corrected capital expenditure of zero is not taken for the provider's placeholder. The checks already spare a figure a rule set (ADR 0035); the same mechanism spares both.
- **A rule never undoes a correction either**, because the rules run first. A correction of a figure a rule changed overrides the rule: that is how a rule's known miss, such as Huaxin 2022 (ADR 0035), is fixed.

### `replaces` is the value as the load reads it

`replaces` is compared, in whole units, with the figure the load reads at the point the correction is applied: the payload's value as reported, or, where a rule of ADR 0035 changed it, the rule's value. For a figure no rule touches, which is almost every figure, this is ADR 0033's "the value the payload gives". For one a rule changes, it is the value the tables show. An empty `replaces` says that the load reads no value for the figure: a `set` then fills a figure the payload lacks.

### `keep` overrides two checks

| Check | What `keep` does |
|---|---|
| `length_not_proven` | The fiscal year's income or cash-flow row is stored as twelve months. Each statement needs its own row. The year's interim rows are still not read: a year with no year before it has no interim dates to read |
| `scale_outlier` | The row is stored, and it is a neighbour in the scale test of the year after |

A `keep` whose check did not fire is not applied.

### `leave_out`

The row is not stored. A fiscal year's row left out is no neighbour in the scale test. A fiscal year's income or cash-flow row left out leaves that statement's interim rows of the year unread, since nothing proves them, as a row a check leaves out already does.

### One finding per row of the file

| Check | Outcome | When |
|---|---|---|
| `corrected` | `corrected`, a new outcome | The row was applied, and the row it names is stored as corrected; for `leave_out`, it is not stored |
| `correction_not_applied` | warning | The row was not applied, so the tables hold what the load reads. The detail says why: **out of date**, the load reads another value than the one the row replaces; **another payload is read**, the row names another security of the company, whose statements come from another payload (ADR 0029); **no such row is stored**, the payload has no such row, the load stores it with another length, or a check the file cannot override left it out, whose own finding says which; **nothing to keep**; **no payload of this security is read**, the security has no listing, or its company no fiscal year |

A correction replaces the finding it settles: a figure set or emptied by a correction gets no `impossible_negative`, `absurd_value` or `placeholder_capex`, and a row kept gets no `length_not_proven` or `scale_outlier`. A row of the file whose ISIN is not a listed security is reported under that ISIN, with the file's company name.

### What the file cannot fix

| Gap | Why not | Companies in step 3's work list, 2026-11-30 |
|---|---|---|
| A date off the chain of fiscal years (`off_chain`) | It would add a fiscal year | 74 |
| A year's currency (`currencies_differ`, `no_currency`) | It needs a currency, which the file has no column for | 58 |
| A year's interim rows of a statement left out as a whole (`interim_dates_irregular`, `interim_length_unknown`) | They need a length for each row | Outside the first pass |
| A year the provider dates on another day than the company's year end (Massimo, ADR 0035) | The file cannot move a date | Found when reading a passer |

Step 3's readers note such cases. Each becomes a decision of its own when it is reached.

### Step 3's first pass

The author decided on 2026-11-30 that step 3 first reads the **yearly core**: the companies relevant to QARP (ADR 0031) with a fiscal year left out, or a figure emptied, since 2016, for a reason other than a negative cash or short-term investment. On the load of 2026-11-30 that was 795 of the 1,587 companies with such a gap.

- The other 792, whose only such gap is a negative cash or short-term investment, wait for the screen's decision on which cash figure it reads: if it reads the broad one, they need nothing.
- Interim gaps are left to the rules, to the fallback to the fiscal year, and to reading the screen's passers and near misses before buying, which can add interim corrections.
- The count is taken again after the refresh. Widening the scope is a later decision: the file and the load are the same whatever is read, and every load's findings report lists the gaps that remain.

The pass is otherwise as ADR 0033 decided: one blind reader per company, a pilot of 10 with its token use reported, and batches approved by the author. Its procedure is written into `CLAUDE.md`.

## Why

- **After the rules**, so that a rule cannot undo a correction, and a correction can fix a rule's known miss.
- **Before the checks**, so that a check cannot undo a correction, and a corrected figure is tested like any other by every check that does not empty it.
- **An interim value once its length is known.** Before the interim reader has worked out a year's build, a payload's interim row has no length. A correction applied to the payload's interim row would be read with whatever length the build gives, and could change the build of the statement's other figures. Applied to the stored value, it changes exactly the value it names.
- **A fiscal year's row on the payload's figures.** Its length is known from the start, and the scale test, the zero-interest test and the interim proof read the fiscal year's figures across rows: they should see the corrected figure.
- **`replaces` as the load reads it.** The correction is compared at the one point it is applied, with what the tables would show without it. A rule that changes later makes the correction stand out, as a revision by the provider does.
- **One finding per row** makes the file checkable after every load: a row that no longer applies is never silently dropped.
- **The yearly core first.** It is the gap that removes a company's year or a figure from the metrics, at about half the reading of all yearly gaps. The 792 depend on a decision not yet made.

## Consequences

- **A refresh can stop a correction.** When the provider revises a figure a row corrects, the row is reported as `correction_not_applied` and the provider's new figure is stored, until the row is read again.
- **A correction that is not applied is a warning**, so the load never fails on a row that is merely out of date. It fails only on a file that is invalid.
- **The rules carry the patterns, the file the single cases.** A pattern that keeps appearing among the corrections becomes a rule, and its rows are then removed.
- **The file has a row per correction**, so a misread line of a report costs one figure of one company, and its evidence is beside it.

## Not decided here

- A way to correct a date, a currency or a whole interim year.
- The cash figure the screen reads, which settles the 792.
- Widening step 3 beyond the yearly core.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Apply every row to the payload's figures, as ADR 0033 worded it | An interim value has no length there, so a row's `months` could not be honoured, and a correction could change the build of other figures |
| Compare `replaces` with the payload's raw value | A second point of comparison for the few figures a rule changes, and a rule that changes would go unnoticed |
| One row per security, as the other decision files | A company needs one row per figure it corrects |
| Write the rules' changes into the file as rows | A rule fixes every company, after every refresh, with no rows; tens of thousands of rows would bury the few that need a person's judgement |
| Every yearly gap, 1,587 companies, or every gap, 5,761 | About twice or seven times the reading and the rows to approve; the 792 may need nothing, and interim gaps have the fallback |
