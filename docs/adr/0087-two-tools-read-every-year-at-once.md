# ADR 0087: Two tools read every year at once

- Status: Accepted. The author agreed on 2026-12-22 ("yes"), and approved the plan the same day.
- Date: 2026-12-22
- Adds to the agent's tools of ADR 0068 and ADR 0070. The agent's limits of ADR 0075 stay as they are: 16 requests a case, a reply of at most 16,000 tokens.

## Context

Of about 245 cases asked at the agreed setting, five ended at a limit, and each the same way. The agent rebuilt a figure's ten years by hand, one report per call:

| Case | What its requests went on |
|---|---|
| Ares, working capital added | Seven cash-flow statements opened one or two at a time, then a reply cut off at 16,000 tokens |
| Duke Energy, cost of revenue | Eight income statements opened one or two at a time; 16 requests used up |
| AT&T, interest income | The pages of about ten reports searched one report at a time; 16 requests |
| Chevron, interest income (two runs) | The same, page by page; 16 requests each. Settled afterwards by a better tool, the history of a tag's parts over ten years (finding 19) |

The author asked whether doubling the limits was the answer if other companies fail too, and at every quarter's refresh, and then whether better or more tools would help. Offered two tools in place of doubled limits, the author agreed: "yes". Doubled limits stay in reserve, for a case the tools do not settle.

## Decision

| # | Decision |
|---|---|
| 1 | **`search_pages` without a filing searches the pages of every yearly report of the company**, newest first. It shows the hits grouped by report, at most three a report and about forty in all, rows of figures first. With a filing it searches that report as before |
| 2 | **A new tool, `show_sum`**: given a total's tag, the lines each yearly report's own sum adds to it, for the ten fiscal years the screen reads, in one table. Each line is shown with its tag, its label, the sign the sum adds it with, and its amount in each year |
| 3 | **The prompt's version becomes 11**: the tools' descriptions are part of what the model is told |

## Why

- **The author agreed**, on 2026-12-22.
- **The failures were in the tools, not the limits.** Each case spent its requests on one report at a time. Chevron's case was settled by a tool that showed ten years, not by more requests.
- **A refresh adds a report a year.** The tools show every year in one call, so a case of a company with more reports does not need more requests.

## Consequences

- **A case that looked at ten reports in ten requests looks at them in one.**
- **The three limit cases still open are asked again** with the new tools, to measure them: AT&T's interest income, Duke's cost of revenue and Chevron's interest income.
- **Doubled limits** are proposed for a case only if it still ends at a limit.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Ask a case that hits a limit again with both limits doubled | Proposed on 2026-12-22. It costs more for each such case and leaves the agent reading one report at a time; kept in reserve |
| A larger default cap and more requests for every case | The limits were reached by about 2% of cases. At high effort no other reply reached the cap (ADR 0074) |
