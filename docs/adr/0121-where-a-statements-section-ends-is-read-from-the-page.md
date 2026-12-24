# ADR 0121: Where a statement's section ends is read from the page

- **Status**: Accepted
- **Date**: 2026-12-24
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record. It carries out the author's rule of ADR 0119 and changes none of it.

## Context

Working capital added is the lines a cash-flow statement prints in its section of changes in operating assets and liabilities, and none outside it (ADR 0119, the author's rule). The check of that record goes by the statement's outline in the tagged data, and the agent decides by the page.

After two runs, six of 86 figures read by a blind reader still differed, and eight agreed only with the reader's second reading. All fourteen were on pages said to set no line in. They do set their lines in. A small made-up example of what most filed pages write:

| Line of the page | The style of its cell | Read before | Read now |
|---|---|---|---|
| Changes in: | `padding:2px 1pt 2px 7.75pt` | 0 points | 8 points |
| Receivables | `padding:2px 1pt 2px 19pt` | 0 points | 19 points |
| Inventories | `padding:2px 1pt 2px 19pt` | 0 points | 19 points |
| All other, net | `padding:2px 1pt 2px 7.75pt` | 0 points | 8 points |

The page reader looked for `padding-left` alone, and a padding given for all four sides at once was not seen. So "All other, net" looked like a line of the section to the agent and to the readers alike, and where they agreed they could both be wrong.

With the padding read, the newest yearly report of 354 of the 406 companies shows its section by how far in the lines stand, and so do 2,469 of the 3,844 yearly reports of the last ten years. The outline in the tagged data places other lines in the section at about one company in ten.

## Decision

| # | Decision |
|---|---|
| 1 | **The page reader reads a padding or a margin given for all four sides**, and a later word on the left side takes an earlier one's place, as a browser has it. An empty cell before a row's first words sets them in by its padding and by twelve points more: ExxonMobil and PPG set the lines of their sections in by an empty cell alone |
| 2 | **Code reads the section off the page** (`pyvalue.poc.section`). The statement is the first table that holds the total of operating cash flow of the company as a whole. A heading is a row without an amount that speaks of changes; its section is the rows after it that stand further in by two points or more. Headings side by side are one section. A line the page names as a pension or benefit plan's is no working capital wherever it stands |
| 3 | **It answers only where the page says so itself.** No answer where the statement has no such heading, where the first line after the heading stands no further in than it, and for a report whose page carries no tags (before about 2019) |
| 4 | **The check of ADR 0119 goes by the page where the page answers, and by the outline where it does not.** Its words name the report whose page it went by |
| 5 | **"Right as loaded" does not settle a doubt raised from the page.** The layout is what the author's rule goes by, so a row has to name the section's lines. It still settles a doubt raised from the outline, which is not always the page's |
| 6 | **The agent's page tool shows a space for each four points**, sixteen at the most, where it showed two for each eight: a page sets a section in by as little as six points. Only a row that begins with words is set in |
| 7 | **By the page, every line of the section is asked for, whatever its tag**, as the author's rule has it. Two kinds are not: lending, restricted cash and investments by the tag's words (ADR 0085, ADR 0118), and a line under the tag for deferred income taxes that the page itself names a deferred tax. By the outline the check goes on leaving out the kinds that are no change in working capital, because the outline places such lines among the changes that the page prints above them |
| 8 | **A row may name the tag for deferred income taxes** where a yearly report's page sets that line in its section under another name. Lumentum prints "Income taxes, net" so |

## Alternatives considered

- **Leave the six and the eight as they are**, as a difference between readers. Rejected: the cause was a fault of the page reader, and the same fault was in every figure the agent and a reader agreed on.
- **Let the load take the section's lines from the page.** It would need no agent. Not taken: the author chose a check with the agent behind it (ADR 0119), and a page read wrongly would then change a figure with nothing to show it. As a check, a page read wrongly leaves a gate open, which is seen.
- **Let "right as loaded" settle a doubt from the page too.** Rejected: the first run under ADR 0119 answered so against the page at several companies.

- **Take a line the page names as a deferred tax out of the section, like a pension line.** Tried, and it took out Teledyne's "Deferred and income taxes payable, net" and Xylem's "Changes in accrued and deferred taxes", which are mostly taxes payable. Decision 7 keeps the name's word only for the one tag the meaning already leaves out.

## Consequences

- **The check raised 245 company-years at 42 companies** against the rows kept until then, and with the rest of the decisions 47 more at nine. Three runs asked those companies (`issue-4-p`, `issue-4-q`, `issue-4-r`: 52 cases, 50 kept, USD 3.32; prompts 30 and 31).
- **Two answers of "cannot tell" were faults of this record's own code, and are what found them.** ExxonMobil's lines after the first stand in a second cell behind an empty one, and Block's line was lending. Both are in decisions 1 and 7.
- **No doubt raised from a page is left.** On the 406 companies 4,941 of 5,278 gates can be worked out, as before; 347 yearly amounts of working capital moved at 49 companies (`data/poc/all-us-adr-0121/` against `all-us-adr-0120/`).
- **One year at each of 53 companies was read by a blind reader with the layout shown**: the 43 the first two runs moved, the fourteen that did not agree outright before, seven of them among the 43, and three of the last run. 51 agree outright and two with the reader's second reading (`docs/readings/poc-working-capital-layout-53.csv`). The two are AT&T, where the reader did not see a step of six points and the figure is the page's section, and GE Vernova, whose page sets nothing in.
- **Every figure the agent and a reader agreed on before was read without the layout** where the page gave its padding for four sides. Where the page says, the check now holds each of those years against the layout, for every company and not for a sample.
- **What the page does not say stays with the outline and the agent**: 52 companies' newest reports, and the years whose newest report is from before the tags were in the page, about 2016.
- **The rule counts what the page prints in the section, also where the company's own discussion does not.** RTX's "Income taxes" of 1,579 million in 2017 stands in its section: working capital added is -1,527 with it and 52 without. This is finding 54 of `docs/poc-agent.md`, for the author.
- **A check takes about three seconds a company longer**, for the pages of ten yearly reports; a filing's section is kept once read.
