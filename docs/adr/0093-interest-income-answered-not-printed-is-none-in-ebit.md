# ADR 0093: Interest income answered "not printed" is none in EBIT

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record. It is the proposal of finding 25 of `docs/poc-agent.md`, which the author had not decided.
- Date: 2026-12-23
- Changes, for EBIT in the proof of concept only, the rule of [ADR 0055](0055-the-statements-load-of-the-sec.md) that a line a report leaves out is never read as none. The statements load and its rules are unchanged.
- Goes with [ADR 0081](0081-the-check-asks-for-a-missing-line-of-ebit.md): the check asks for the line first. Only the agent's answer makes it none.

## Context

Operating profit is the operating line a company prints or, where it prints none, EBIT: pretax income plus interest expense less interest income. The second pass works EBIT out only where all three are there.

A company that prints no operating line and no interest income then has no operating profit at all, although nothing is unknown about it. HCA's income statement goes from its costs to "Income before income taxes" with one interest line between them, "Interest expense". The agent looked at the pages and answered "not printed" for interest income. That settled the question, and left eight gates of HCA open with nothing asked.

On 2026-12-21 the author chose to ask for the missing line before any assumption (ADR 0081). The run on every US company then showed what is left once it has been asked: 56 gates at eight companies (finding 25), and the eight gates of MasTec, one of the 15 companies of the goal of 2026-12-23:

> "Check whether certain assumptions can be made for example assuming a figure zero."

## Decision

| # | Decision |
|---|---|
| 1 | **Where the agent has answered that a company prints no interest income for a period, EBIT of that period is pretax income plus interest expense** |
| 2 | **Only on the answer.** An interest income that is absent with no answer stays a question for the agent (ADR 0081), and gives no EBIT |
| 3 | **Only where EBIT is otherwise absent.** A period whose EBIT is made from the net interest line keeps it: that line is the company's own difference of the two |
| 4 | **Interest income itself stays absent.** No row of zero is stored, and the figure has no amount in any file. The second pass alone reads it as none |

On a small example:

| | Before | Now |
|---|---|---|
| Pretax income | 100 | 100 |
| Interest expense | 10 | 10 |
| Interest income | not printed, answered | not printed, answered |
| EBIT | absent | 110 |

## Why

- **A company that prints no interest income has little of it.** A line that mattered would be on the statement or in a note, and the agent searched both before it answered.
- **The error has one direction and a bound.** EBIT is too high by the interest income the company did not print. Against that, the other choice leaves the company with no operating profit and off every list.
- **After the net line**, because that line is printed and holds the income. The first version of this rule ran before it and moved Devon's EBIT of 2016 from 284 to 55 million; a check of every amount of the 407 companies found it.
- **In the trial's load, not in the rules**, because the rules are the statements load's, which has no agent's answer to turn on.

## Consequences

- **MasTec has an operating profit**: 444.2 million for 2024, as its pretax income of 251.0 plus its interest of 193.3, each rounded here, where its yearly reports print no operating line.
- **The eight companies of finding 25 have theirs**: HCA, Avery Dennison, Genuine Parts, Coherent, Mettler-Toledo, Carvana and Textron by this rule; KLA, whose quarterly reports leave out the interest income its yearly notes print, by the fallback of ADR 0092.
- **An answer for the newest quarter alone is read the same way.** Where a company prints interest income once a year and the agent answered "not printed" for a quarter, that quarter's EBIT is too high by a quarter's interest income. The prompt now asks for `quarters_missing` there (ADR 0092), which gives no EBIT for the quarter.
- **The answer carries more weight.** A wrong "not printed" for interest income now makes a figure, where before it left a gap. It is on the list of rows kept on the model's word (finding 5).
