# ADR 0117: A gate waits only for what it reads

- Status: Accepted. Decided by Claude on 2026-12-24, under the goal the author set on 2026-12-23 and without a question to the author; the author has not read this record.
- Date: 2026-12-24
- Changes how [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md) says whether a gate can be worked out, in three points. The gates, their limits and the figures are as `docs/qarp-screen.md` has them.

## Context

A gate was open whenever a figure it reads had a problem the agent is asked about, in any period. After the author's four answers of 2026-12-24, 32 gates were open for something other than a company's age or its two bases, all at young companies:

| Why the gate was open | Gates | Example |
|---|---|---|
| A doubt about a period the gate does not read | 23 | AppLovin's leverage, made from the newest balance sheet, waited for its debt at the end of 2019, which no report it filed prints |
| The price gate read debt and cash for each of its eight years | 1 | Vertiv's debt at the end of 2018 |
| No interest line, at a company with more cash than debt | 3 | Airbnb, DoorDash, GE Vernova |
| An amount no report the trial reads prints, in a year the gate reads | 5 | Samsara's cash at the end of its fiscal 2021 |

The first three are the trial's reading of a gate, not a figure that is missing where the gate needs it.

## Decision

| # | Decision |
|---|---|
| 1 | **A doubt holds a gate only where the gate reads the period it is about.** A balance is read on the last day of each fiscal year the gate reads, and on the newest balance sheet where the gate reads the newest period. A flow is read in those fiscal years, and from the first day of the newest twelve months on |
| 2 | **The price gate reads debt and cash on the newest day alone.** They make the enterprise value of today; its eight years are those of the owner earnings |
| 3 | **Debt service is worked out without an interest line where the company's leverage can be worked out and is at most 1.5**, with a profit above zero. Gate 9 passes such a company without reading its interest |

## Why

- **Each is what the gate's own row in `docs/qarp-screen.md` says.** Gate 8 reads the trailing twelve months; gate 12 divides by an enterprise value; gate 9 says "a company whose gate 8 is at most 1.5 passes without it".
- **The author's rule of 2026-12-21**: a difference that reaches no gate is not raised. A doubt about a day no gate reads reached every gate that reads the figure.
- **No figure changes.** The same amounts are loaded, and the same questions are asked of the agent.

## What it costs

- **A gate can be worked out while a question about the same figure in an older year is open.** The question stays in the list for a person.
- **Decision 3 works a ratio out in the scorecard**, which only looked for inputs before. It is the one gate whose inputs depend on another gate's result.

## Consequences

On the 406 US companies (`data/poc/all-us-adr-0117/`) 4,940 of 5,278 gates can be worked out, where it was 4,913. No amount moved. The 338 that are open:

| Why | Gates |
|---|---|
| The company has fewer closed fiscal years than the gate reads | 294 |
| The company is on two bases (ADR 0114, the author's choice) | 39 |
| An amount no report the trial reads prints, in a year the gate reads | 5 |

The five are for a person: Samsara's cash at the end of fiscal 2021 and its first yearly report, which carries no tagged statements and is not read; Atlassian's debt at the end of fiscal 2021, when it reported under international standards on another form; Constellation Energy's debt at the end of 2020, printed for its predecessor entity alone; and the first years of AST SpaceMobile and Rocket Lab, which are those of the shell companies they merged into.
