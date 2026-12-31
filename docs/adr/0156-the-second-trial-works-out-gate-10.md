# ADR 0156: The second trial works out gate 10

- **Status**: Accepted. Its steps and their status are in the table below.
- **Date**: 2026-12-31
- **Decided by**: The author for decision 2, asked on a small example on 2026-12-31, and for the standing rule of decision 8. The rest is Claude's proposal, approved by the author with the plan the same day and not looked at one by one.
- Adds a gate to those of [ADR 0150](0150-the-second-trial-works-out-gates-1-2-and-13.md) and [ADR 0154](0154-the-second-trial-works-out-gate-5.md), and takes their rules for a young company and for a missing figure.
- Goes with: [ADR 0155](0155-the-second-trial-reads-net-income-the-groups-as-printed.md), which left open what gate 10 says of a company with fewer than ten fiscal years. This record answers it.

## Context

Gate 10 of the screen, `no_loss_year`, asks whether a company avoids losses (`docs/qarp-screen.md`): the net income of each of ten fiscal years, none below zero. The second trial reads net income since 2026-12-31 (ADR 0155), the group's, as printed, on 28 companies in two runs: `ni-picked-1` holds 23 of them and `ni-drawn-1` five. The gate was not built.

Measured on 2026-12-31, with no request and nothing written:

| What | Found |
|---|---|
| The 28 companies, from the two runs | 26 have ten fiscal years that follow one another. Airbnb has seven and Revolution Medicines eight. No year lacks an amount, and none is exactly zero |
| The gate on the 28, counted by hand | 17 pass, 9 fail, and 2 have too few years |
| The six companies that pass gates 1, 2, 5 and 13 (ADR 0154) | All six pass: McDonald's, Monster Beverage, ADP, Intuit, PayPal and HCA Healthcare |
| The first trial's 406 US companies (`data/poc/all-us-adr-0137/years.csv`, the group's net income) | 230 pass, 134 fail, 42 have fewer than ten years |
| The 42 with fewer than ten years | 29 have a loss among the years they have: Airbnb, Uber, Palantir, Vistra and Corteva among them. 13 have none: Carrier, Otis, Kenvue, GE HealthCare, Veralto, Tradeweb, Analog Devices, L3Harris, FedEx Freight, Ferguson, Medline, Qnity and Sunbelt Rentals |
| Verdicts of the whole screen that turn on decision 2 | None: gates 1 and 2 read ten fiscal years too, and give a company with fewer no verdict (ADR 0150, decision 6) |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The gate passes where none of the ten newest fiscal years has a net income below zero.** Net income is as the trial reads it: the group's, as printed, a business sold or closed in it (ADR 0155) | Claude, from `docs/qarp-screen.md`; the author for the figure |
| 2 | **A company with fewer than ten fiscal years has no verdict**: `not_worked_out`, with the reason `young`, also where one of the years it has is a loss. The years are those that follow one another, counted back from the newest | The author, 2026-12-31, on the example below; as ADR 0150, decision 6 |
| 3 | **A year of exactly zero is no loss** | Claude: the gate's words are "below zero" |
| 4 | **Where a year has no amount, the gate says only what is certain**: it fails on one year that is below zero; otherwise it is `not_worked_out`, and names the year | As ADR 0150, decision 7 |
| 5 | **The years are those of net income.** A company that has net income and no operating profit gets gate 10 alone | Claude |
| 6 | **No file of years is written.** The gate reads the fiscal years of the run's own file of net income, and the amounts stay there alone. The gate's value is the lowest net income of the years read, in whole units; its reason names that year and counts the years below zero | Claude |
| 7 | **One run holds the 28 companies**: `ni-1`, with the saved answers of `ni-picked-1` and `ni-drawn-1` copied in and replayed with no request, as the runs `stays-2`, `cash-3` and `equity-4` were made on 2026-12-30. A gate reads every company from one run a figure | Claude |
| 8 | **The steps are committed at the end, on the author's word.** Nothing is pushed without it | The author's standing rule |

### Decisions 1 to 3 on a small example

Each company has ten fiscal years, except D.

| Company | Its years | Gate 10 |
|---|---|---|
| A | 10, 12, 9 and seven more above zero | passes, the value is 9 |
| B | 10, 12, -3 and seven more above zero | fails, the value is -3, one year below zero |
| C | 10, 0, 12 and seven more above zero | passes, the value is 0 |
| D | Eight years, one of them a loss | `not_worked_out`: `young` |

The author was asked about D, and about a company with eight years and no loss among them: both have no verdict.

### The verdicts and what a file says

The verdicts are those of ADR 0150: `passes`, `fails`, `not_worked_out`. One row a company in `gates.csv`, between the rows of gates 5 and 13, in the screen's order. The value is the lowest net income of the years that have an amount, and the reason names that year, counts the years below zero, and names a year that has no amount.

## The steps and their status

| # | Step | Status |
|---|---|---|
| 1 | This record | Done on 2026-12-31 |
| 2 | The run `ni-1`: the 28 saved answers replayed with no request | Done on 2026-12-31: 28 answers kept, no row added to the ledger, the 1,471 rows those of the two runs |
| 3 | `pyvalue.poc2.gates`: gate 10, a verdict, a value and a reason, beside gates 1, 2, 5 and 13, and the reading of a run's fiscal years of net income | Done on 2026-12-31 |
| 4 | The command `pyvalue poc2 gates` takes the run net income is taken from | Done on 2026-12-31: `--net-income-run`, the same bytes when run twice |
| 5 | The measures below, recorded in `docs/poc2.md`, and the documents | Done on 2026-12-31: the verdicts of the 28 are those counted by hand, 17 pass, 9 fail and 2 are too young. The rows of gates 1, 2, 5 and 13 and the files of the returns and the margins are the same bytes as before. The first trial's net income gives the same verdict at all 28. With the 56 blind readings of a fiscal year in place of the run's amounts no verdict changes. The six companies that pass gates 1, 2, 5 and 13 pass gate 10 too |

### What changed while it was built

Added on 2026-12-31 by Claude, not looked at by the author:

| What | Why |
|---|---|
| The command prints the fiscal years of operating profit and those of net income on a line each, where it printed one line of fiscal years, and counts the companies of every gate | Net income is a run of its own and holds six companies the run of operating profit does not |
| What code works out of saved runs reads a figure by one function, `pyvalue.poc2.output.read_figure_with`, which refuses a run that has no row of the kind read. The tax rates, the returns and the margins call it in place of a copy each | A fourth copy for net income was the moment to have one; the wording of the refusal is the same |
| The replay of `ni-1` was given a limit of USD 41.65, five cents above the ledger, and one company at a time | A run starts no company once the ledger is at its limit, and a saved answer that was not found would have been asked: the limit kept that to one conversation. None was asked |
| `ni-1` was scored against the 140 blind readings: 135 agree and none differ | The same as the two runs it is made of |

## How it is measured

No request is made, so the ledger stays at USD 41.60 of 55. The sample is the 28 companies that have net income.

| Measure | Against |
|---|---|
| The verdicts of the 28 | The count made by hand before the code. Pass: Deere, PayPal, ADP, McDonald's, Monster Beverage, HP, Sempra, PACCAR, S&P Global, HCA Healthcare, Kimberly-Clark, Yum! Brands, Blackstone, CoStar Group, Kroger, PulteGroup, Intuit. Fail: Ford, Amazon, Caterpillar, Insulet, Coherent, Chevron, Berkshire Hathaway, Altria, Coeur Mining. Too few years: Airbnb, Revolution Medicines |
| The rows of `ni-1` | Those of the two runs it is made of: the same |
| The rows of gates 1, 2, 5 and 13, and the files of the returns and of the margins | Those of `data/poc2/worked/gates-22-margin/`, made from the same seven runs: the same bytes |
| The same code on the first trial's net income of the same 28 | The verdicts, each difference named |
| The blind readings of net income that fall on a fiscal year the gate reads | The run's amounts |
| The verdicts that rest on a small amount | Named: Caterpillar's 2016, Insulet's 2016 and CoStar Group's 2025 |
| The command run twice | The same bytes |

## Alternatives considered

| Alternative | Why not |
|---|---|
| A company with too few years fails where one of the years it has is a loss: the loss is certain whatever the missing years held | The author's choice went the other way: one rule for a young company in every gate. Airbnb and Revolution Medicines would fail, and 29 of the first trial's 42 |
| A company with too few years is read on the years it has | The author's choice went the other way. 13 of the first trial's 42 would pass, among them the spin-offs Carrier, Otis, Kenvue, GE HealthCare and Veralto, on a history the gate was not shown |
| A file of the net income of every fiscal year beside `returns.csv` and `margins.csv` | It would hold nothing the run's file does not: one figure, not worked out of others |
| The command takes several runs of net income | Every other figure is read from one run, and gates 6 and 7 will join net income to operating cash flow by company |
| A command of its own for gate 10 | One file holds every gate of a company |

## Not decided here

- Gates 6 and 7, which divide the operating cash flow by net income: the trial does not read operating cash flow yet.
- A business that is old and counts as young: a spin-off, or a company under a new SEC number (`docs/poc-agent.md`, open item 20). It has no verdict in any gate that reads ten years.
- A company left out by its kind (ADR 0139, decision 3): where the kinds are joined to the gates is still open, as in ADR 0150.
- A loss made by a business the company sold or closed fails the gate as it stands (ADR 0155): Altria's 2019 and Caterpillar's 2016 are losses of the group as printed.
