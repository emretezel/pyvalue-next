# ADR 0037: Step 3 runs unattended, with readers' answers accepted by code

- Status: Accepted. Run from 2026-11-30 to 2026-12-01: 697 companies read, 965 of 1,526 gaps closed by 975 rows, and an audit of 33 rows in 18 companies with no error found; see `docs/statements.md`, "Step 3's run".
- Date: 2026-11-30
- Settles: how step 3 of ADR 0033 is run on its first work list (ADR 0036). Replaces, for step 3, three details of ADR 0033 and ADR 0036: step 3 starts before the refresh, on the payloads saved on 2026-11-27; a batch is not shown to the author for approval; and there is no pilot for the author to size the batches from. The rest of step 3 stands: one blind reader per company, the corrections file, the work list.

## Decision

On 2026-11-30 the author decided three things:

- **Step 3 starts now, on the payloads saved on 2026-11-27,** not after the refresh before the subscription ends on 2026-12-27. Every row carries the value it replaces (ADR 0036), so a figure EODHD revises later comes back as `correction_not_applied` and is read again.
- **Code accepts a reader's answer when it is very likely right,** without the author's approval of each company or batch. Small errors are acceptable; errors of an order of magnitude are not.
- **All of the yearly core is run in batches without checking in,** with a status and a summary at the end.

### The work list

The yearly core of ADR 0036, taken from the findings report of the load of 2026-11-30: 795 companies with 1,858 gap rows. 98 of them have only gaps the file cannot fix (a date off the chain, a year's currency), and are not read. That leaves **697 companies with 1,526 gap rows**. They are read in the order of `sha256("<exchange code>.<symbol>")`, so a run that stops early has read a fair sample.

### What a reader is asked

One Sonnet reader per company, with all its gaps, as in step 1. It is blind: it is given the company, its code and ISIN, the years and the figures, never a value from the payload, and a script checks every prompt for the payload's values before it is sent. For each figure it returns the value as printed, the unit, the line, the source and the page.

Beside the figure that is missing, it reads an **anchor**: a figure EODHD has right, in the same statement and year, such as total assets beside a negative balance-sheet figure or revenue beside a negative flow figure. The anchor proves the reader's unit and period.

Code fetches the reports first where it can: US annual reports from `www.sec.gov` (the SEC contact string goes there only), Chinese reports from cninfo, Taiwanese ones from MOPS. Elsewhere, and where that fails, the reader finds the report on the company's own site or the exchange's or regulator's filings system. It reads primary sources only, never an aggregator, and a company with no report it can find is left open, with the reason.

### When code accepts an answer

An answer becomes a row of the corrections file only when every check below holds. Otherwise the gap is left open, with the check that failed.

| Check | It holds when | It guards against |
|---|---|---|
| Anchor | The reader's anchor, in units, is within 1% of the payload's, in the same statement and year (for `no_figure`, from another statement of the year) | A misread unit or period: an error of ten times or more |
| The tables accept the value | It is not negative where the figure cannot be, nor absurd (ADR 0029, ADR 0030) | A value the load would refuse |
| Bounds | No balance-sheet figure above ten times total assets, no flow figure above ten times revenue, where these are known | A line of another size |
| Neighbours | The value is within a factor of 50 of the same figure in the year before or after, where the payload has one: the load's own scale limit (ADR 0030) | An order-of-magnitude slip the anchor did not catch |
| The kind's own test | `keep` for a year whose length is not proven needs a 12-month heading and revenue, net income or operating cash flow within 1%; `keep` for a scale outlier needs the outlier's figure within 1%; `empty` needs the reader to say that the report prints neither the line nor its parts | Keeping or emptying on a weak answer |

Two more rules:

- **A sign error.** A `set` that only turns the payload's negative figure into the same positive figure, within 1%, needs no anchor: the size is EODHD's own.
- **A derived value.** A value is derived only as a sum or difference of lines printed in the same report, by the comparing script, with the arithmetic in `evidence`.

Code works out `replaces` from the finding's line in the report or from the payload. `decided_by` is `agent`.

### After every batch

1. The accepted rows are added to the corrections file, and `pyvalue fundamentals load` runs.
2. Every new row must come out `corrected`.
3. No new `scale_outlier`, `scale_step`, `balance_sides_differ` or `gross_profit_mismatch` may appear on its row.
4. A row that fails either test is taken out of the file and its gap left open.
5. The quality gate runs, and the batch is committed on its own.

### The audit, and when the run stops

A second blind reader re-reads 5% of the companies with accepted rows, chosen by hash. Each of its figures is compared with the accepted value: within 1% is confirmed, within ten times is a small error, and ten times or more is an order-of-magnitude error.

The run stops, and the author is told, when:

- the audit finds an order-of-magnitude error;
- the load or the quality gate fails;
- the checks accept under a third of the answers over two batches, a sign that the prompts are failing.

During the run the checks may only be made stricter, and the prompts clearer, never looser.

### How it is run

In a Claude Code session, as ADR 0033 decided: there is no agent code in the repository. The session's scripts fetch, write the prompts, run the blind check, compare and apply the checks. The answers, prompts and decisions of every batch are kept under `data/fundamentals/step3/`, with a ledger of each company read, accepted or left open, so the run can resume after an interruption. The run is recorded in `docs/statements.md` at the end: the companies read, the rows by kind, the gaps closed, the gaps left open by reason, the audit, and the tokens and time it took.

## Why

- **Waiting costs a month for little.** The refresh changes few past figures, and every row names the value it replaces, so a revised figure is found and read again. Starting now keeps the metrics' start near the refresh.
- **Approving about 1,500 rows one by one would not check them.** The author would read the evidence, not the report. Code can check what matters most, the order of magnitude, on every row: the anchor proves the unit and period, the bounds and neighbours catch the rest, and the audit measures what passes.
- **The checks aim at large errors.** The author accepts small errors and refuses errors of an order of magnitude. Each check is built to refuse an answer that could be ten times wrong, and leaves a small misreading to the audit's measure.
- **A gap left open is safe.** It stays as the checks left it, a year left out or a figure empty, which the metrics already handle. A wrong row would be worse than none, so a doubtful answer is never written.

## Consequences

- **Rows enter the file without the author's review.** `decided_by` is `agent`, and every row's evidence names the report and page, so any row can be checked later, and a wrong one taken out.
- **The audit's error rates are the measure of the file's quality,** and are reported with the run.
- **The refresh will make some rows `correction_not_applied`.** They are read again after it.
- **The cost is tokens of the author's plan:** an estimated 60 million Sonnet tokens and 10 to 15 hours of running. The first batch measures it, and the record of the run reports it.

## Not decided here

- The 792 companies whose only gap is a negative cash or short-term investment, the 98 the file cannot fix, and the interim gaps.
- Whether later passes, after the refresh or on a wider scope, run the same way.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Wait for the refresh, as ADR 0033 planned | A month's delay; the rows' `replaces` already catches what the refresh revises |
| The author approves every batch | About 35 approvals of rows the author would not check against the reports; the checks test every row for the errors that matter |
| Accept any answer a reader gives | A misread unit or year would enter the file ten times or a thousand times wrong |
| Two readers for every company | Twice the tokens to catch the errors the anchor already catches; the audit measures the rest at 5% of the cost |
