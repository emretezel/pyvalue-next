# ADR 0073: A line left out is raised only where the report's own sum holds with it and not without

- Status: Accepted. Decided by the author on 2026-12-20, after the measurement of ADR 0072 on every company with a 10-K.
- Date: 2026-12-20
- Changes decision 3 of ADR 0072, the guard of the check `line_left_out`. Everything else of ADR 0072 stands: the kind of problem, that it is a doubt, how a row of the agent ends it, and that the plain load reads no part of a company.

## Context

ADR 0072 raises a figure whose amount leaves out a line that a report states only by a breakdown. Its guard read names only: the check fired where one sum of the report names the line beside a line that was read. The reason given was that two lines of one sum are never one inside the other.

The measurement on all 477 companies with a 10-K showed that this is true and not enough ([`docs/poc-agent.md`](../poc-agent.md), 2026-12-20). The check raised 145 problems in 28 companies. Judged by the report's own arithmetic, 10 of them in 3 companies are a line left out; in 44 the total holds without the line; 91 cannot be judged. Most false alarms are in combined reports of a parent and its subsidiaries, where one list of sums serves every company of the report and a line stated by legal entity is a subsidiary's own. A false alarm is not harmless: a row of the agent that adds the line ends the doubt, and code keeps it.

Three guards were counted, and the author asked for the third to be explained and then decided:

> "add the guard"

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The check does the report's own arithmetic before it raises a line.** It takes a sum of the figure's own statement that adds the line and a line that was read, with the same sign, and works out what the total lacks without the line: the total less its other lines | The author |
| 2 | **The line is left out only where the total does not hold without it, and holds with the line's parts added** | The author |
| 3 | **Where the arithmetic cannot be done, nothing is raised**: the total, or another of its lines, has no amount for the whole company | The author |
| 4 | **The parts are added up on one breakdown.** A line split in more than one way, by business and by region, is tried each way, and one that matches is enough. A part stated for two breakdowns at once is not counted | As explained to the author |
| 5 | **A sum holds within the rounding of its amounts**, as the statements load judges a report's own sum (`sum_tolerance`, ADR 0058) | Built so |

### On three small examples

| | A: a line is left out | B: a subsidiary's line | C: cannot be judged |
|---|---|---|---|
| The report's own sum | Total current liabilities = Accounts payable + Short-term borrowings + Debt due within a year | Total equity = Stockholders' equity + Members' equity | The sum of A |
| The total, as stated | 500 | 500 | 500 |
| Its other lines, for the whole company | 300 and 100 | 500 | 100; accounts payable has no amount for the company |
| What the total lacks | 500 − 300 − 100 = 100 | 500 − 500 = 0 | Cannot be worked out |
| The line's parts | Machines 10 + Finance 90 = 100 | Sub LLC 80 | 10 + 90 = 100 |
| ADR 0072 | Raised | Raised: a false alarm | Raised |
| This record | Raised | Not raised | Not raised |

A line whose parts are zero is B: the total holds without it, and nothing is left out.

## Why

- **The report's own numbers say whether a line is this company's.** In a combined report the list of sums names lines of every company in it. The amounts do not: the parent's total holds without a subsidiary's line.
- **A false alarm invites a wrong row.** The agent ends this doubt by adding the line. Where the line is a subsidiary's, the figure becomes too large and passes.
- **No list of breakdowns to keep.** Leaving out the lines stated by legal entity needs the name of that breakdown, and of every other that is no part of the company. It still left 41 problems of which 10 are confirmed.
- **Silence where it cannot tell.** The check is there to raise what is wrong for certain. What it cannot judge stays as it was before ADR 0072: not raised.

## Evidence

The measurement of ADR 0072, on 477 SEC numbers and 19,096 reports:

| Guard | Problems | Companies | Of them confirmed by the arithmetic |
|---|---|---|---|
| ADR 0072, as built | 145 | 28 | 10 |
| Without the lines stated by legal entity | 41 | 15 | 10 |
| This record | 10 | 3 | 10 |

The three companies are Caterpillar (short-term debt, fiscal 2019 to 2025), Northern Trust (depreciation and amortisation of 2016 and 2017: the amortisation of intangibles is stated by class only) and Hilton (depreciation and amortisation of 2022: an amortisation of contract acquisition costs beside it). What the built code gives is in [`docs/poc-agent.md`](../poc-agent.md).

## Consequences

- **On the seven companies nothing changes**: the seven problems of Caterpillar's short-term debt are the ones the arithmetic confirms. The rows of the run `claude-haiku-5-5-left-out` settle them as before.
- **The agent's prompt is not changed**, and stays at version 7. A problem's words now say that the statement's own sum holds with the line and not without.
- **The 91 problems that cannot be judged are not raised any more.** Some of them may be a line left out. They are as they were before ADR 0072.
- **The sum has to be one of the figure's own statement.** This takes the place of ADR 0072's condition that the line is a line of that statement.
- **A line whose parts include a part that holds other parts** adds up to too much on its breakdown and is not raised.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Leave out the lines stated by legal entity | A list of breakdowns to keep, and 31 of its 41 problems are not confirmed |
| Both guards | The arithmetic alone already leaves out every line stated by legal entity that the total holds without |
| Keep ADR 0072's guard and let the agent answer "right as loaded" | 36 more cases, most of them false, and a wrong row is kept where the agent adds the line |

## Not decided here

- **The lines the arithmetic cannot judge.**
- **A line with an amount for the whole company that a row of the agent leaves out**, as in AT&T's cost of revenue (ADR 0072).
- **The statements load**: whether it takes this check.
