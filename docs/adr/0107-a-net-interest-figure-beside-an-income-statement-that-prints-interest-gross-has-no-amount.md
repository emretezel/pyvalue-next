# ADR 0107: A net interest figure beside an income statement that prints interest gross has no amount

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Adds a twelfth kind of problem, `net_beside_gross`, to the check of [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md), and one reason to refuse a page amount to the acceptance of [ADR 0070](0070-the-agent-reads-the-pages-and-decides-the-amount.md).
- Holds the agent to the meaning of net interest expense in `docs/metric-inputs.md` ([ADR 0048](0048-forty-three-figures-each-with-one-meaning.md)): the figure of a company that prints only the net line on its income statement.
- Answers finding 15 and the open half of finding 30 of `docs/poc-agent.md`.
- One of four records, ADR 0104 to ADR 0107, for the figures that were wrong with nothing raising them.

## Context

Three kept answers gave an interest figure its meaning rules out:

| Company | Figure | Loaded | What the income statement prints |
|---|---|---|---|
| Rockwell Automation | Net interest expense, fiscal 2026 | 118 million, from the segment note's "Interest expense, net" | Interest expense, 134 |
| Duke Energy | Net interest expense, 2025 | 3,583 million: interest expense less a note's interest income of 51 | Interest expense, 3,634 |
| Strategy | Interest expense, 2025 | 65 million, quoted from the discussion's table row "Total interest expense, net" | Only "Interest expense, net", 65 |

The first two were raised as read from beside the statement, and the agent mended the line's sign or built the figure where the right answer was that the company has none. The third was a page amount, which nothing judged by its label. No gate turned: the gates read interest expense first, and Strategy's net line has the same amount.

## Decision

| # | Decision |
|---|---|
| 1 | **Net interest expense is a problem of its own kind, `net_beside_gross`, where it rests on a line no income statement of the company shows, or on a number of a page, in a period whose interest expense rests on lines an income statement shows.** Judged for the ten newest fiscal years and the newest period |
| 2 | **Only the figure's absence ends it**: "not printed" for net interest expense in those periods. "Right as loaded" does not, and a row for the figure does not |
| 3 | **A page amount for interest expense or interest income is refused where the row of the table it is quoted from is called net.** "Net of" is not that: interest net of the amounts capitalised is still interest expense. A sentence of the discussion is not judged: the words around a number say what it is there |
| 4 | **A row for interest expense or interest income that reads the tag of a net interest line alone is refused**, before anything is loaded: the tags the plain mapping names for net interest expense. Ferguson's "Interest expense, net" was read so, with a minus, as its interest expense |
| 5 | **The prompt says so** (version 16, and for decision 4 version 18): where the statement prints interest expense gross, that line is the interest figure, the sign of a note's net line is not mended, and no net figure is worked out from a note's interest income |

## Why

- **The meaning already said it, and the agent did not follow it.** A doubt that "right as loaded" settles leaves the choice to the model. This one has one right answer, which code can tell: so code holds the agent to it, as it holds a row to the tags a report states.
- **A net figure built from parts of the statement is left alone.** One report prints "Interest expense, net" and another its two parts; the agent then builds the net line for the second from the statement's own lines, so that twelve months can be formed (ADR 0092). Those lines are on an income statement, and nothing is raised.
- **Decision 3 is narrow on purpose.** C.H. Robinson's interest expense is quoted from a sentence that begins "Interest and other expenses, net totaled", and is its gross interest. A first form refused it; only a table's row has a label of its own.

## What it costs

- **A figure that is a true number goes.** Duke Energy's interest expense less its interest income is 3,583 million whoever works it out. It is taken away because no statement prints it, and nothing reads it: the gates read the gross line.
- **Where EBIT was worked out from the net figure, the answer has to keep it another way**, or say that it goes too.

## Consequences

- **Raised at 33 companies** of the 407: 20 by the first form of the check, which held a line against the statement of any report, and 13 more once each line was held against the statement of its own report, the form kept. Fiserv was raised by the first form and is not by the second: it prints only the net line since 2023.
- **33 cases, 32 kept**, in the runs `issue-4-pilot`, `issue-4-a` and `issue-4-c`: "not printed" for the periods named. 557 amounts went in the turn's runs together, most of them these. At six companies the note's line was their interest income under a net tag, and the agent read it as that: Atmos Energy, Ciena, Marriott, Parker-Hannifin, RPM and Zoetis.
- **Strategy's interest expense of 2025 has no amount.** The page amount was taken out and the case asked again: "quarters missing", so the gate reads the net line of the fiscal year, 65 million.
- **Ferguson's interest expense has no amount**, and its net line is its net interest expense, after the case was asked again under decision 4.
- **No gate's amount changed**: the gates read interest expense first.
- **Tests**: `tests/unit/poc/test_poc_checks.py`, `tests/unit/poc/test_poc_accept.py`, `tests/regression/test_poc_figures_nothing_raised.py`.
