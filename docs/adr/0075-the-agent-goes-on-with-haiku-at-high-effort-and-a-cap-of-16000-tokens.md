# ADR 0075: The trial's agent goes on with Claude Haiku 5.5 at high effort and a reply cap of 16,000 tokens

- Status: Accepted. Decided by the author on 2026-12-20, after the runs of that day on effort and the cap of a reply.
- Date: 2026-12-20
- Changes ADR 0068 in one point: the model `pyvalue poc fix` asks where a run does not say was Claude Opus 5.5 at medium effort, the reference the trial was built on. It settles the point ADR 0074 left open, the model, the effort and the cap.
- Everything else of ADR 0068, ADR 0070 and ADR 0074 stands: the three models and their prices, the tools, the limit of 16 requests a case, the ledger and its limit.
- For now. The author's words on the setting: "It may change in the future as we run all US positions."

## Context

ADR 0074 made the cap of a reply a setting of a run and put the ledger's prices right, so that settings could be compared. The seven companies were then run twelve times on Claude Haiku 5.5, at low, medium, high and xhigh effort ([`docs/poc-agent.md`](../poc-agent.md), "Effort and the cap of a reply").

| | Low | Medium | High | xhigh |
|---|---|---|---|---|
| Runs | 3 | 3 | 4 | 2 |
| Gates that can be worked out, of 91 | 90 | 90 | 90 | 90 |
| Against the key: right, of 36 | 36, 36, 36 | 33, 36, 36 | 36 in all four | 36, 36 |
| Amounts read in the pages that no check raises: right, of 18 | 5, 4, 4 | 8, 5, 5 | 17, 11, 17, 18 | 18, 18 |
| The largest reply, tokens | 2,391 | 3,315 | 8,487 | 12,771 |
| Cost of a run, USD | 0.08 | 0.11 | 0.20 | 0.47 |
| Time of a run, minutes | 5 | 6 | 11 | 22 |

The setting was put to the author as high effort with the cap of 16,000, and the author answered:

> "yes set it as default"

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **The trial's agent goes on with Claude Haiku 5.5, at high effort, with a reply of at most 16,000 tokens** | The author |
| 2 | **These are what `pyvalue poc fix` runs with where a run does not say.** Each can still be set for a run: `--model`, `--effort`, `--max-tokens` | The author |
| 3 | **A run's name, where none is given, is the model with the effort**, and with the cap where the cap is not the default: `claude-haiku-5-5-high`. Until now a run at medium effort was named by the model alone | Built so, see below |
| 4 | **The limit of 16 requests a case stays** | Not asked; unchanged |

### The run's name, on an example

| Command | Name until now | Name now |
|---|---|---|
| `pyvalue poc fix` | `claude-opus-5-5` | `claude-haiku-5-5-high` |
| `pyvalue poc fix --effort medium` | `claude-opus-5-5` | `claude-haiku-5-5-medium` |
| `pyvalue poc fix --effort xhigh --max-tokens 32000` | `claude-opus-5-5-xhigh` | `claude-haiku-5-5-xhigh-32000` |
| `pyvalue poc fix --run second-try` | `second-try` | `second-try` |

## Why

- **High effort, because it puts right the most for a price that is still small.** What the check raises is settled alike at every level. What separates the levels are amounts no check raises: a run at high effort has 11 to 18 of 18 right where one at medium has 5 to 8, for 9 cents more a run, about USD 21 for every company with a 10-K where medium is about 11.
- **Not medium**, the setting until now: it is the one level at which AT&T's cost of revenue of 2024 and 2025 came out wrong, in three runs of five.
- **Not xhigh.** It had all 18 amounts right in both runs, for more than twice the cost and the time of high. It reaches the limit of 16 requests a case, and one case got no answer. At that level Anthropic's guidance is to compare with Claude Sonnet 5.5, which was not done.
- **16,000 tokens, because nothing is gained below it and nothing was cut at it.** The model never sees the cap. At high effort the largest reply of 529 requests was 8,487 tokens, about half the cap. A reply cut at the cap costs at most 0.8 cents, four where the prompt is long.
- **The name with the effort, because a default must not land in another run's folder.** A run of the same name goes on where it stopped and applies the rows the folder holds. `data/poc/runs/claude-haiku-5-5` is the run of 2026-12-17 at medium effort; under the old rule a run at the new defaults would have had that name. Named with its effort, a run's folder says what it was run with whatever the default is.

## Consequences

- **`pyvalue poc fix` without an option asks Claude Haiku 5.5 at high effort.** A run of the seven companies costs about USD 0.20 and takes about eleven minutes.
- **The folders of the earlier runs are not touched by any default name.** They keep their names; a run can still be continued by naming it with `--run`.
- **Caterpillar's debt is still wrong in some runs at this setting**: its years 2016 to 2018 in one run of four, its newest debt total in two. No check raises either.
- **The setting is for the seven companies.** A run on every company gets its own plan, and the setting may change with it.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Low effort | The cheapest, and as good on what the check raises. 4 or 5 of the 18 amounts right |
| Medium effort, as until now | See above |
| xhigh effort with a cap of 32,000 | See above. Worth another look once the limit of requests is looked at, and beside Claude Sonnet 5.5 |
| A smaller cap, 8,000 | Saves nothing: a cap does not shorten a reply that stays below it. It would have cut one case of 86 at high effort |
| Keep naming a run at the default effort by the model alone | The name of the run of 2026-12-17, whose folder a new run would then continue |

## Not decided here

- **Whether the 18 amounts join the answer key**, which no longer tells two settings apart.
- **Whether a check looks at the parts a debt total is worked out from**, and at a break in a figure's own years.
- **The limit of requests a case**, which a higher effort reaches.
- **The setting for the run on every company.**
