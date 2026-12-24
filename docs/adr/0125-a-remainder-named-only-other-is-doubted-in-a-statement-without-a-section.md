# ADR 0125: A remainder named only "other" is doubted in a statement without a section

- **Status**: Accepted
- **Date**: 2026-12-24
- **Decided by**: Claude, under the author's goal of 2026-12-23 to calculate the wrong figures correctly, without a question to the author. The author has not read this record.

## Context

The author's rule counts as working capital added the lines a cash-flow statement prints in its section of changes in assets and liabilities (ADR 0119). About one statement in twelve prints no heading over such lines, so there is no section to go by, and the figure is the lines whose tags name a change (ADR 0086).

One of those tags is for "other operating capital", and companies put their remainder under it. A reading of every year the author's rule on income taxes moved at such companies (ADR 0123, ADR 0124) differed from the figure at CBRE in five years of seven, each time by that one line:

| CBRE | "Other operating activities, net" | With it | Without it |
|---|---|---|---|
| 2021 | 118 | 104 | -14 |
| 2022 | 207 | 553 | 346 |

Nothing on such a page says whether the line is a change in working capital. Two things do say something:

- Where a statement has a section, its closing "other" stood outside it at most of the companies whose layout was read: taking it out was the main change of ADR 0121.
- CBRE gave its statement a heading "Changes in:" in 2023 and did not put the line under it.

## Decision

| # | Decision |
|---|---|
| 1 | **In a statement without a section, a line the figure takes that the statement names only "other" is doubted**: "Other operating activities, net", "Other, net", "All other operating activities". A name that goes on to an asset or a liability, "Other current assets", "Other assets and liabilities", is a change in one and is not doubted |
| 2 | **The agent leaves such a line out**, and answers "right as loaded" only where a note or the line's fuller name says it is a change in an operating asset or liability |
| 3 | **Raised where the lines together are a twentieth of the figure or more**, as the other doubts about a section are |

## Alternatives considered

- **Leave the line counted, by its tag.** Rejected: the tag is the company's nearest fit for a remainder, and the two things above say the remainder is seldom working capital.
- **Leave it out in the load, by the tagged statement's label.** Not taken: the author chose a check with the agent behind it (ADR 0119), and a line named "other" is now and then a change in other assets and liabilities, which a note says.

## Consequences

- **The check raised seven company-years at two companies**: CBRE's 2016 to 2022 but one, and Ferguson's 2020. The run `issue-4-v` took the line out at both (USD 0.05, prompt 34). CBRE's 2022 is 347 million, and 2021 is -14.
- **Of the 67 readings of ADR 0123, 66 agree outright** where 59 did.
- **It is asked of few statements**: one without any section, on the page and in the outline, whose remainder is a twentieth of the figure or more.
