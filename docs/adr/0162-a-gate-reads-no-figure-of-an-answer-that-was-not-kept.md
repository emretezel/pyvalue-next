# ADR 0162: A gate reads no figure of an answer that was not kept

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2027-01-01
- **Decided by**: The author for decision 1, in their words of 2027-01-01: "no gate should use any refused figure". The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Changes what every gate of [ADR 0150](0150-the-second-trial-works-out-gates-1-2-and-13.md), [ADR 0154](0154-the-second-trial-works-out-gate-5.md), [ADR 0156](0156-the-second-trial-works-out-gate-10.md), [ADR 0158](0158-the-second-trial-works-out-gates-6-and-7.md) and [ADR 0160](0160-the-second-trial-works-out-gate-8.md) reads, and the tax rate of [ADR 0149](0149-the-second-trial-works-out-the-tax-rate-and-a-year-may-have-none.md).
- Goes with: [ADR 0163](0163-the-second-trial-works-out-gate-9.md), the first gate one of whose figures has refused answers among the companies it is worked out on.

## Context

A conversation of the second trial ends in one of four ways: code keeps the answer (`kept`), code refuses it (`refused`), the model cannot tell (`cannot_tell`), or no answer came in the requests it had (`not_settled`). `outcomes.csv` of a run says which.

A refused answer is still written out. `output.write_run` puts the amounts code read from its lines into the figure's file, `<figure>.csv`, so that the score can hold it against the blind readings: a refused answer is often right in most periods. But what works the gates out reads the same file through `output.read_figure_with`, and never looked at `outcomes.csv`. So a gate could be worked out of amounts code had refused.

Measured on 2027-01-01, with no request and nothing written:

| What | Found |
|---|---|
| The runs the gates read | Eleven: `op-5`, `pt-4`, `tax-3`, `debt-3`, `cash-4`, `equity-5`, `rev-2`, `ni-2`, `ocf-1`, `da-1` and, for gate 9, `ie-1` |
| Answers not kept in them | Three, all `refused`: Revolution Medicines' depreciation and amortisation in `da-1`, and Ford's and Monster Beverage's interest expense in `ie-1`. Each has rows with amounts in its figure's file. No conversation of the eleven ended `cannot_tell` or `not_settled` |
| Verdicts of gates 1, 2, 5, 6, 7, 8, 10 and 13 that rest on one of them | None. Gate 8 is the one gate that reads depreciation, on 22 companies, and Revolution Medicines is not among them |
| What gate 9 would have made of them | Ford's refused interest gives a cover of -0.85, a failure worked out of a refused answer |
| Every company of a figure's file has a row in the run's `outcomes.csv` | Yes, in all eleven runs |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **No gate uses a figure whose answer was refused** | The author, 2027-01-01 |
| 2 | **Only a kept answer is read.** An answer that ended `refused`, `cannot_tell` or `not_settled` is not: the figure then has no amount at that company, on every day and in every period | Claude. An answer is one reading of a company's reports: where code did not keep it, none of its amounts is vouched for, also those that happen to be right |
| 3 | **A gate still says what is certain without the figure**, as it does of any missing amount (ADR 0150): gate 2 still fails on one sure year below its limit, gate 8 still passes on a debt and a cash that are read. Otherwise it is `not_worked_out` and names the figure as missing | Claude. The gate does not use the figure either way |
| 4 | **The folder of what is worked out says what was left unread**: `refused.csv`, one row for each company and figure, with the run and how its conversation ended | Claude. "Missing" in a gate's reason then has its cause beside it, and is said, not dropped |
| 5 | **The rule sits in the one reader of what code works out of saved runs**, `output.read_figure_with`. The tax rate (`pyvalue poc2 rate`), the returns, the margins, the conversions, the leverage and the interest cover all read through it. `pyvalue poc2 score` reads a refused answer as before: it measures answers, kept or not | Claude. One place, so a new gate cannot forget it |
| 6 | **A run that does not say how a company's conversation on the figure ended is refused whole**: no `outcomes.csv`, or no row for a company the figure's file holds | Claude. Whether the answer was kept cannot be told, and guessing either way would break decision 1 or drop a figure silently |
| 7 | **Ford and Monster Beverage are not asked for their interest expense again** | Claude. Monster Beverage has no net debt and passes gate 9 without its interest (ADR 0163); Ford fails gate 8 and others already. No verdict of the shortlist turns on either |

### On a small example

A run asked three companies for their interest expense. Its files:

| Company | `outcomes.csv` | `interest_expense.csv`, the twelve months | What a gate reads |
|---|---|---|---|
| A | `kept` | 10 | 10 |
| B | `refused` | 12 | No amount: the figure is missing |
| C | `kept`, answered 'none' | 0 | 0 |

`refused.csv` then holds one row: B, interest expense, the run, `refused`.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2027-01-01 |
| 2 | `pyvalue.poc2.output`: `read_figure_with` leaves an answer that was not kept without an amount, and `unread_of` says which were | Done on 2027-01-01, with `write_unread` for the file. 3,321 tests |
| 3 | The command `pyvalue poc2 gates` writes `refused.csv` and prints how many figures it left unread | Done on 2027-01-01 |
| 4 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2027-01-01: the rows of gates 1, 2, 5, 6, 7, 8, 10 and 13 in `data/poc2/worked/gates-30-service/` are those of `gates-30-leverage`, and the files of the returns, the margins, the conversions and the leverage the same bytes. `refused.csv` holds the three answers of the context and no other. The test on a made-up run fails with the rule switched off |

### What changed while it was built

Added on 2027-01-01 by Claude, not looked at by the author:

| What | Why |
|---|---|
| A row left unread has the state `unread`, where the plan said `refused` | An answer is left unread however its conversation ended short of `kept`; the run's own word for it is in `refused.csv` |
| `unread_of` also names a conversation that gave no answer and so wrote no row into the figure's file | The figure is not read for that company either, and a list of what was left unread that skipped it would be short |
| The tests' made-up runs get their `outcomes.csv` from one helper, `keep_answers` in `tests/conftest.py`, where the plan had a file under `tests/unit/poc2/` | The tests of the command, under `tests/unit/cli/`, write runs too |
| The command's table of runs holds each figure's description in place of its name in words | The description already says what the figure is called and what names its file in a run, which `unread_of` needs |

## How it is measured

No conversation is held.

| Measure | Against |
|---|---|
| The rows of gates 1, 2, 5, 6, 7, 8, 10 and 13, and the files of the returns, the margins, the conversions and the leverage | Those of `data/poc2/worked/gates-30-leverage/`: the same rows and the same bytes, since no verdict rested on a refused answer |
| `refused.csv` | The three answers of the context above, and no other |
| A test on made-up runs | A refused answer's amounts reach no gate; the test fails on the code as it was |

## Alternatives considered

| Alternative | Why not |
|---|---|
| A refused answer writes no rows into the figure's file | The score holds a refused answer against the blind readings, and ADR 0161 counted Ford's that way. The file says what code read; whether it is used is the reader's |
| The rows of a company whose answer was not kept are dropped by the reader | The company would then be in no gate that starts from that figure, with no row and no reason. A figure without an amount is said, not dropped |
| Each module that joins figures checks `outcomes.csv` itself | Six places to forget it in |
| A gate fails where a figure it reads was refused | Nothing is known of the figure: a failure would be a verdict worked out of nothing |
| The gate's reason says "refused" in the figure's place | The four modules that join figures hold amounts, not why one is absent; `refused.csv` says it once for every gate |
| Ask Ford and Monster Beverage again until an answer is kept | No verdict of the shortlist turns on it, and Ford's opening is among the long ones that cost five times as much (ADR 0161) |

## Not decided here

- Whether a refused answer that agrees with every blind reading of it should be asked again as a routine before the gates are worked out.
- Revolution Medicines' depreciation and amortisation, refused for a page quote (ADR 0159): it reaches no gate the trial works out.
