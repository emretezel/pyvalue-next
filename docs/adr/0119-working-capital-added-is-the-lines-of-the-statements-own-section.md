# ADR 0119: Working capital added is the lines of the statement's own section

- Status: Accepted. The author chose it on 2026-12-24, asked two questions with their figures: a pension contribution printed among the changes is left out ("Leave it out"), and a line "other" counts "By the section".
- Date: 2026-12-24
- Changes [ADR 0086](0086-working-capital-added-is-read-from-the-reports-own-sum.md) in what the figure means; how the load reads it stands. Replaces decisions 2 and 3 of [ADR 0118](0118-a-working-capital-line-outside-the-statements-changes-is-a-doubt.md), which Claude had decided without the author.
- Answers finding 52 of `docs/poc-agent.md`.

## Context

The load reads working capital added as every line of a report's own sum of operating cash flow whose tag begins `IncreaseDecrease` (ADR 0086). A reader of the page takes the lines the statement prints in its section of changes in operating assets and liabilities. The two differ both ways, and 11 of 29 readings after ADR 0118 turned on it:

| Company | The line | As loaded | By the section |
|---|---|---|---|
| RTX, 2018 | "Other operating activities, net (867)", printed after the section, under a tag that begins as a change does | 664, with it | -203 |
| PPG, 2021 | "Other 195", printed inside the section, under a tag the load does not read | 188, without it | 383 |
| Howmet, 2016 | "Pension contributions (290)", printed inside the section | 1,590, without it | 1,880 with it |

## Decision

| # | Decision |
|---|---|
| 1 | **Working capital added is the lines a cash-flow statement prints in its section of changes in operating assets and liabilities, whatever their tags, and no line it prints outside it** |
| 2 | **A contribution to a pension or benefit plan is never such a line**, wherever it stands |
| 3 | **The check asks both ways, and the agent decides by the page**: `off_statement` for lines the figure takes from outside the section, a remainder "other" among them, and `line_left_out` for lines of the section it does not read. Each where the lines together are a twentieth of the figure or more, for the ten fiscal years. "Right as loaded" settles either |

Decisions 1 to 3 are the author's. How they are carried out is Claude's, decided the same day without a further question:

| # | Decision |
|---|---|
| 4 | **The load leaves a pension or benefit plan's lines and a maker's financing of its customers out by the tag's words**, with the kinds of ADR 0085, and the mapping loses its three rows for a pension plan's obligations |
| 5 | **Code refuses a row for working capital added** that names a line the meaning leaves out, that takes a line with the sign the statement's own sum of operating cash flow adds it with, or that names a line together with one it is a part of |
| 6 | **A page's lines keep how far in the page sets them**, and the agent's page tool shows it: the lines of a section stand in under its heading, and nothing else says where a section ends (prompt 28) |

## Why

- **The section is what the company itself calls its changes in assets and liabilities.** A tag's name is a filer's choice: Carvana gave an expense such a name, and PPG gave a change another.
- **A pension contribution counted here would be taken off owner earnings twice**: the plan's cost is an expense inside operating profit already.
- **The statement's outline in the tagged data is not always the page's**, so it is a check with the agent behind it, and not a rule of the load: General Dynamics' "other, net" stands in its section on the page and under its adjustments in the outline.
- **Decisions 5 and 6 follow the first run under this record.** It mended 32 of 86 figures and spoiled nine: the agent took the outline's word against the page, which it could not see the layout of, gave one line the wrong sign and counted another twice.

## What it costs

- **Cases for the agent at the companies whose section and tags differ**, once.
- **A statement without a heading for its changes is not looked at.** Its figure is the lines by their tags, as before.

## Consequences

- **The check raised 91 companies**, 224 years with a line from outside the section and 324 with one inside it not read. The run `issue-4-l` asked them under prompt 26 for USD 4.92, more than the USD 1 to 2 put to the author: a case of working capital reads a statement year by year. 86 gave rows, five ended "right as loaded".
- **One year at each of the 86 was read by a blind reader**, in the newest yearly report that states it. 59 agreed outright and 14 with the reader's second reading; the run had mended 32 figures and spoiled nine. ExxonMobil's working capital of 2024 was 1,826 million before, as the page has it, and -484 after: the agent had added "All other items - net", which the outline places in the section and the page prints after it.
- **Decisions 4 to 6 followed.** A refusal of a line's sign was built with them and taken back: it refused no wrong row and two right ones, because Starbucks tags an increase in its prepaid expenses with a minus, and the row that gives what the page prints takes that line with the sum's sign.
- **The 33 companies that differed or broke a rule were asked again** (`issue-4-n`, prompt 27, USD 1.87; `issue-4-o` for three, USD 0.04) from their rows before the first run, and 30 were read again with the page's indentation shown.
- **At the end 72 of the 86 agree outright and eight with the reader's second reading; six differ** (`docs/readings/poc-working-capital-section-86.csv`). What is left is on pages that set no line in: Marathon Petroleum's, Cummins', Xcel Energy's, AT&T's, Consolidated Edison's and Lumentum's statements give no way to tell whether a closing "other" belongs to the section, and two readers of one page differ on it.
- **813 yearly amounts of working capital moved at 105 companies** against the state before (`data/poc/all-us-adr-0120/` against `all-us-adr-0118/`). No gate's readiness changed for it.
