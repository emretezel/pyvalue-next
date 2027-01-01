# ADR 0164: Short-term debt is taken out of the second trial

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2027-01-01
- **Decided by**: The author for decision 1, on 2027-01-01, after asking whether any gate reads the figure. The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Replaces decision 2 of [ADR 0141](0141-the-second-trial-reads-total-debt-asked-directly-on-a-shorter-exchange.md), by which short-term debt stayed in the code and ran only when a run named it. The other decisions of ADR 0141 stand.
- Changes [ADR 0139](0139-the-second-trial-starts-with-short-term-debt-and-the-kind-of-company.md) in the figure its first phase reads: that figure is no longer in the code. What the phase found stands as a record.

## Context

The second trial began with one figure, short-term debt (ADR 0139). Total debt followed as a figure of its own, asked directly and never worked out from short-term debt (ADR 0141, decision 1), and ten figures after it. ADR 0141 kept short-term debt in the code, run only when a run names it, with its saved answers as a check at no cost: total debt is never below short-term debt.

Measured on 2027-01-01, with no request and nothing written:

| What | Found |
|---|---|
| The gates that read debt | Gates 1, 2, 8, 9 and 13, and each reads total debt (`docs/qarp-screen.md`, ADR 0150, 0160, 0163) |
| The runs `pyvalue poc2 gates` takes | Eleven, one for each other figure. None of short-term debt |
| The check of ADR 0141, decision 2 | Made once by hand, on the 80 days both blind readings hold (`docs/readings/README.md`): total debt is below short-term debt on none. No code makes it |
| What the code holds for short-term debt alone | Its description (`pyvalue.poc2.figures`); the place "current liabilities" with the lines picked for it (`lines.current_lines`, `Line.is_current_total`); the rule "only what falls due within a year" (`FigureSpec.within_a_year`), which passes over a line named long-term, asks about a note's line that says it is due within a year and adds a sentence to the doubt about a line named from outside the place (`pyvalue.poc2.place_doubts`); and the words that tell when a line is due (`borrowing.due_within_a_year`, `borrowing.due_later`) |
| The tests that use short-term debt | About 130 of the 797 of the second trial. Most test what every figure shares, with short-term debt as the example |
| The saved runs that hold it | Twelve under `data/poc2/runs/`: `try-apple`, `second`, `third`, `fourth`, `fifth`, `sixth`, `seventh`, `picked-1`, `picked-2`, `drawn-1`, `hard-1` and `ford-1` |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Short-term debt is no figure of the second trial.** Its description is deleted; `pyvalue poc2 run` and `pyvalue poc2 score` refuse its name as they refuse any figure the trial does not have. Eleven figures remain | The author, 2027-01-01 |
| 2 | **What the code holds for short-term debt alone is deleted with it**: the place "current liabilities", the rule "only what falls due within a year" with the doubt about a note's line, and the words that tell when a line is due. No other figure reads any of them | Claude. Code no figure reaches is not kept |
| 3 | **The statements' figure of the same name stays** (`Figure.SHORT_TERM_DEBT` in `pyvalue.statements`), and the first trial with it: its plain mapping reads short-term and long-term debt and adds them, and it is the yardstick (ADR 0138) | Claude |
| 4 | **The record stays**: the sections of `docs/poc2.md` on the runs of short-term debt, its 80 blind readings (`docs/readings/poc2-short-term-debt-80.csv`) and the twelve saved runs. No command reads them any more: such a run can be neither scored nor judged again | Claude. ADR 0140 and ADR 0141 rest on what those runs found; the saved runs are not in the repository and were paid for |
| 5 | **The words of the other figures do not change, nor their versions**: every saved answer is found as before | Claude |
| 6 | **A test of what every figure shares is moved to total debt; a test of what only short-term debt had is deleted.** A regression test that is moved is shown to fail with its fix switched off | Claude |
| 7 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2027-01-01 |
| 2 | The code: the description, the place, the rule and the words deleted | Done on 2027-01-01 |
| 3 | The tests: moved to total debt, or deleted with what they tested | Done on 2027-01-01: 3,321 tests before and 3,309 after, twelve deleted with what they tested |
| 4 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2027-01-01: the words and versions of the eleven figures are the same; the 72 saved answers on total debt, cash and equity are judged to the same bytes; each of the eight regression tests that were moved fails with its fix switched off |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author:

| What | Why |
|---|---|
| Total debt's words are written out in `pyvalue.poc2.figures`, in place of the form the two figures of debt shared | The form had one user left. The words are the same bytes, which their hash and a test hold |
| `can_be_debt` and `can_be_total_debt` are one function | The first was short-term debt's list, and the second added the financing obligations to it |
| The saved answers of the three figures that stand on a balance sheet were judged by the code before and after | The doubts of a figure's place were changed, and a test on made-up reports does not say what they raise on the reports of 24 companies |
| `docs/operations.md` names interest expense among the figures and its blind readings | It was missing there since ADR 0161, and the two sentences were rewritten for this |

## How it is measured

No conversation is held and no database is opened.

| Measure | Against |
|---|---|
| A hash of the words of each of the eleven figures, and their versions | Those taken before the change: the same |
| The saved answers of the newest runs of total debt, cash and equity (`debt-3`, `cash-4`, `equity-5`), judged with no request | What the code before the change makes of them: the same bytes |
| The whole suite, and the four other tools of the quality gate | No error |
| Each regression test that is moved, with the line of its fix switched off | It fails |
| `pyvalue poc2 run --help` | Eleven figures |

## Alternatives considered

| Alternative | Why not |
|---|---|
| Leave the figure in the code, as ADR 0141 decided | The author's choice went the other way. It is read by no gate, and three mechanisms are kept for it alone |
| Delete the description and keep the rule "only what falls due within a year" for a figure to come | No figure of the screen is such a figure. A rule no figure uses is tested by nothing real |
| Delete the blind readings and the saved runs too | They are the record the phase was measured by, and the runs cannot be brought back |
| Keep a made-up figure of the current liabilities for the tests | The tests would then keep alive what the trial no longer has. Total debt is put through the same code |

## Not decided here

- Whether the statements keep three figures of debt (the author's choice 1 of 2026-12-07, `docs/metric-inputs.md`) once the second trial's design replaces the first.
