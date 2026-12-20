# ADR 0072: A check raises a line the plain load left out because the report gives it only by a breakdown

- Status: Accepted. Decided by the author on 2026-12-20, in the plan of that day, and built the same day. The measurement on every company with a 10-K found that the guard of decision 3 is not enough outside the seven companies: see "Measured after it was built". A tighter guard is not decided.
- Date: 2026-12-20
- Adds one kind of problem to the check of ADR 0068. It is the first of the three checks ADR 0071 left for a plan of their own, "a sum with a part missing in every year", in one precise form.
- Everything else of ADR 0068, ADR 0070 and ADR 0071 stands: the plain load never reads a breakdown, a row of the agent may, one case per company and figure, and code keeps an answer only when its check holds. The plain mapping, the statements load and the database are not changed.

## Context

A report states some lines only by a breakdown: for each business or product, and with no amount for the company as a whole. In the proof of concept the plain load reads amounts for the whole company only. A row of the agent can name a tag for a part of the company (ADR 0070), and the agent is asked only about a figure a check raises.

That works where the line is the whole figure: the figure is then absent, the check raises it, and the agent writes the row. It fails where the figure is a sum of lines and one of them is given only by a breakdown. The load adds the other lines, and the figure is there, plausible and too small. No check raises it.

It is what is wrong with the two answers of the key that no run has mended (`docs/poc-figures-to-look-into.md`). Caterpillar's balance sheet prints "Long-term debt due within one year" by business only, 35 and 7,085 million at the end of 2025. The plain mapping reads short-term debt as whichever of its tags a report states, so short-term debt is the short-term borrowings alone, 5,514 million where the report prints 12,634, and the debt total is short by the same 7,120.

On 2026-12-20 the author asked whether breakdowns should stay with the agent:

> "Should we keep it as is, i.e. only let agent read the breakdown tags to repair a figure?"

The answer proposed was yes, with a check for this hole. The author then asked what makes the split line a line of its own and not a part of the line beside it:

> "how do you know debt due within a year breakdown is not part of short term borrowings, i.e. isn't the correct amount 100?"

The tags alone do not say. The report's own sum does: a report's tagged data says which lines add up to which total, and two lines of one sum are never one inside the other, or the amount would be in the total twice. With that guard the author agreed:

> "I agree with your additional check that would create a new line in problems.csv for agent"

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **Breakdowns stay with the agent.** The plain load reads no part of a company, and no rule adds up the parts of a tag | The author |
| 2 | **A new kind of problem, `line_left_out`**, raises a figure whose amount leaves out a line that the report gives only by a breakdown | The author |
| 3 | **It is raised only where one sum of the report adds the line and a counted line to the same total.** Where a report states no such sum, the check says nothing | The author, on the question of 2026-12-20 |
| 4 | **It is a doubt**, the fourth beside `far_off`, `comes_and_goes` and `off_statement`: the figure is there, and a reader has to look | The approved plan |
| 5 | **A row that reads the line ends it, and so does a row `as_loaded`. A row that reads other tags and leaves the line out does not** | The approved plan |
| 6 | **It is built on the seven companies and then measured once on every company with a 10-K** | The author |

### The check, on a small example

A balance sheet whose own sum is "Total current liabilities = Accounts payable + Short-term borrowings + Debt due within a year":

| Line | What the report states | What the load counts | What the check says |
|---|---|---|---|
| Short-term borrowings | 100 for the whole company | 100 | Nothing |
| Debt due within a year | Machines 10 and Finance 90, and nothing for the whole company | Nothing | Short-term debt leaves this line out |
| Commercial paper | Not in the report | Nothing | Nothing |

Short-term debt is stored as 100, and the report prints 200. Today the second and the third line look the same to the load. The check tells them apart, and the figure becomes a case for the agent.

### When it is raised

For a figure's amount of one of the ten newest fiscal years, or of the newest period, and a report the amount rests on, all of this holds for some tag:

1. The plain mapping names the tag for the figure, in any of its ways.
2. The tag is not among the tags the amount was read from, in that report and for that period.
3. The report gives the tag no amount for the whole company for that period, and gives it one for a part.
4. The tag is a line of the figure's own statement in that report.
5. One sum of the report adds the tag and a counted line to the same total, with the same sign.

It is not raised for a figure that is worked out, which follows its inputs, as the debt total follows short-term debt. It is not raised for an amount the agent read from a page.

### How it ends

| The agent's answer | What happens |
|---|---|
| A row that names the line for each of its parts, with the other lines | The amount changes, and the problem is gone |
| A row `as_loaded` | The problem is settled on the agent's word: the line is not part of this company's figure. It is listed for reading, as every such row |
| A row that reads other tags and leaves the line out | The problem stays, and the answer is refused |

The third line differs from `off_statement`, where any row of the agent for the figure ends the doubt. A row that leaves the line out is itself the sum with a part missing.

## Why

- **A check and not a rule in the load.** Three figures of the trial were mended by part, in six rows of the run `claude-haiku-5-5-mapping2`. A rule that adds up a tag's parts fits one of them, Caterpillar's long-term debt. AT&T's cost of revenue is the cost of equipment by product plus a second line for the whole company: the rule would store the equipment alone, 25,396 million where the report prints 50,820, and nothing would raise it. Caterpillar's interest expense is two tags, each for another business.
- **An absent figure is raised, a small one is not.** The author's rule of ADR 0071 is to read much and let a check raise what is wrong. A rule for parts would bring wrong amounts that no check names. The check brings none: it changes no amount.
- **The agent is cheap enough.** The newest run cost USD 0.10 for 20 cases. In the statements load's database of 2026-12-11, 60 of 573 companies have a figure that rests on parts.
- **The report's own sum as the guard.** It is the one thing in the tagged data that says the line stands beside the counted one. It is `ReportView.side_by_side`, written for ADR 0062.
- **Stricter than `off_statement`.** There a row means the agent has looked at where the amount comes from. Here the question is whether the sum is whole, and a row that leaves the line out does not answer it.

## Evidence

**Caterpillar's yearly report for 2025** (`0000018230-26-000008`), the balance sheet's own sum of total current liabilities, read from the saved zip on 2026-12-20:

| | USD million |
|---|---|
| Total current liabilities, as stated | 36,558 |
| The seven lines with an amount for the company, short-term borrowings of 5,514 among them | 29,438 |
| Left over | 7,120 |
| `LongTermDebtAndCapitalLeaseObligationsCurrent`, by business only: 35 + 7,085 | 7,120 |

The case where the parts are inside the line is in the same report: the short-term borrowings are tagged 5,514 for the company and again by business, 5,514 and 0. The check does not fire there, because the tag has an amount for the whole company.

**The seven companies**, tried in memory on 2026-12-20 before anything was built: 7 problems, all Caterpillar's short-term debt for fiscal 2019 to 2025, with and without the rows of the run `claude-haiku-5-5-mapping2`. Nothing at the other six companies.

## Measured after it was built

Nothing of the decision changed while it was built. The numbers are in [`docs/poc-agent.md`](../poc-agent.md), under 2026-12-20.

**The seven companies.** The plain check writes the 7 problems for Caterpillar's short-term debt and none for another company: one new case. In the run `claude-haiku-5-5-left-out`, Claude Haiku 5.5 with prompt version 7, the agent answered the case with rows that name the line for each business, and Caterpillar's short-term debt and debt total of 2025 are right for the first time through a case of their own, 12,634 and 43,330 million.

**Every company with a 10-K**, 477 SEC numbers and 19,096 reports, without the agent: 145 problems in 28 companies, 36 new cases among 2,205, and 29 gates fewer that can be worked out, 3,614 of 6,201. The problems rest on 221 lines left out, each in one report for one period. Each was judged by the report's own arithmetic, as Caterpillar's was by hand:

| What the arithmetic says | Lines | Problems | Companies |
|---|---|---|---|
| The total holds only with the line added: a line left out | 14 | 10 | 3: Caterpillar, Northern Trust, Hilton |
| The total holds without the line: a false alarm | 58 | 44 | 13 |
| It holds neither way | 14 | 6 | 3 |
| It cannot be judged: another line of the total has no amount for the company | 135 | 91 | 19 |

**The guard of decision 3 is not enough.** Two lines of one sum are never one inside the other: that is true. But 139 of the 221 lines are stated by legal entity, in combined reports of a parent and its subsidiaries, where one list of sums serves every company of the report. Such a line stands beside the one that was read and is no line of the parent's statement: Exelon's `MembersEquity` is Pepco Holdings', and Exelon's total equity holds without it. Other lines have parts of zero.

On the seven companies this changes nothing: the seven problems are the ones the arithmetic confirms. Before the check is used on more companies it needs a tighter guard. Two were counted, and neither is decided:

| Guard | Problems | Companies | Of them confirmed by the arithmetic |
|---|---|---|---|
| As built | 145 | 28 | 10 |
| Without the lines stated by legal entity | 41 | 15 | 10 |
| Only where the total holds with the line's parts added, and not without | 10 | 3 | 10 |

**A false alarm is not harmless.** A row of the agent that adds the line ends the doubt, and code keeps it. Where the line is a subsidiary's, that row makes the figure too large.

**Found in the same run, and not about this check.** AT&T's cost of revenue of 2024 and 2025 is the cost of equipment alone in the run, where the run before had it right. The agent's row leaves "Other cost of revenues" out, also when it was asked a second time. That line has an amount for the whole company and the plain mapping does not name its tag, so this check does not look at it.

## Consequences

- **`check` takes the plain mapping**, which says which tags a figure is read from.
- **A report as the trial reads it knows its lines given only by a breakdown**, by tag and period.
- **The agent's prompt names the new doubt** and what to do about it. Its version goes from 6 to 7, so every case is asked again in the next run.
- **A gate that reads a figure with this doubt is not ready** until the case is settled, as with every problem the agent is asked about.
- **Caterpillar's reports filed until February 2020 are not raised.** They put the line under the company's own tag, which the plain mapping does not name. The case is raised by the newer reports, and the agent sees the figure's whole history.
- **A line given only by a breakdown that no sum of the report names is not raised.** Code cannot tell whether it is inside the counted line or beside it.

## Alternatives considered

| Alternative | Why not |
|---|---|
| A rule in the plain load that adds up the parts of a tag, as rule 17 of ADR 0055 does in the statements load | Right for one of the trial's three figures by part. For AT&T's cost of revenue it stores a part of the figure, and nothing raises it |
| Raise every tag of the mapping that a report gives only by a breakdown, without the guard | The parts may be a breakdown of a line that is counted. The author's question of 2026-12-20 |
| Let any row of the agent for the figure end the doubt, as `off_statement` does | A row that leaves the line out would close the case without the amount changing |
| Leave it to a second reader | Not decided (ADR 0068). This check is deterministic and costs nothing to run |

## Not decided here

- **Whether a row of the agent names all the parts of a line.** Acceptance checks that each part is in the company's reports, not that the parts are all of them. No run has kept a wrong row for that reason since `read_all`.
- **A tighter guard.** The measurement on every company shows false alarms, and what two guards would leave: see "Measured after it was built".
- **A line with an amount for the whole company that a row of the agent leaves out**, as in AT&T's cost of revenue. Nothing raises it.
- **The other two checks ADR 0071 leaves open**: a net-interest sign typed reversed, and the blind spot of `off_statement`.
- **The statements load**: whether it takes this check.
