# ADR 0074: The reply cap is a setting of a run, a reply is streamed, and a long prompt has its own prices

- Status: Accepted. Decided by the author on 2026-12-20, in the plan of that day.
- Date: 2026-12-20
- Goes with: ADR 0068, whose agent this is. It changes two things ADR 0068 built: the cap of a reply was one number in the code, and the prices were one list per model.
- It decides no setting. Which model, effort and cap the trial goes on with is the author's to agree after the runs this record makes possible, and gets its own record.

## Context

The agent of ADR 0068 asks a model with two settings that change what a case costs and how it ends: the effort, a flag of `pyvalue poc fix`, and the most tokens a reply may be, thinking included, which was fixed at 16,000 in the code. The author asked on 2026-12-20:

> "For poc, for now we are planning to use Haiku as agent model with medium effort and we also set a token cap. On the test companies for poc, can you play with different effor and max token combinations that may still be cost effective and fix more problems. I would like to for now agree on model/effor/token setting. It may change in the future as we run all US positions."

Three things stood in the way, each measured from the ledger of the runs so far, without a request:

1. **The cap could not be varied.** And where it was reached it decided the result: in the one run at maximum effort, 9 of 21 cases had a reply cut at 16,000 tokens and were not settled. At medium effort no reply of 742 came near it; the largest was 7,022 tokens.
2. **A larger cap needs another way of asking.** A reply came at 210 to 250 tokens a second, so one of more than about 38,000 tokens cannot arrive within the three minutes a request is given. Anthropic's documentation asks for a reply to be streamed once the cap is above about 16,000.
3. **The ledger priced every request of Claude Haiku 5.5 by one list.** That model has two: a request whose prompt is longer than 100,000 tokens costs five times as much, for every kind of token, and cache reads and writes count toward the length. When the prices were written a case stayed far below that. Since the agent reads pages (ADR 0070) it does not: seven requests in three runs were over it.

## Decision

| # | Decision |
|---|---|
| 1 | **The most tokens a reply may be is a setting of a run**, `--max-tokens` of `pyvalue poc fix`, beside the model and the effort. Its default stays 16,000. A cap below 1 or above 128,000, the largest reply the trial's models give, is refused before anything is asked |
| 2 | **A reply is streamed**, and code takes it whole when it has ended. Nothing is read while it arrives |
| 3 | **The three minutes of a request are the longest silence**, not the longest reply. A request that hangs is still given up after three minutes; a long reply that keeps arriving is not |
| 4 | **A model may have a second list of prices, for a prompt over a number of tokens.** A request is priced by one list as a whole. The prompt's length is its tokens read at the full price, read from the cache and written to the cache together. Today only Claude Haiku 5.5 has such a list, from 100,000 tokens |
| 5 | **The cap joins the settings in a saved answer's name only where it is not the default.** The saved answers of every earlier run keep their names |
| 6 | **The ledger's lines already written stay as they are.** The file is only ever added to. The seven lines that are too low are named below |

### The cap, on a made-up example

The model never sees the cap. A lower cap does not make it think less; it cuts the reply, and the case is not settled.

| Reply the model writes | Cap 8,000 | Cap 16,000 |
|---|---|---|
| 3,000 tokens | whole | whole |
| 12,000 tokens | cut at 8,000, paid for, the case not settled | whole |

So the cap guards against a reply that runs away, and effort is the setting that changes what the model does.

### The prices, on a made-up example

Claude Haiku 5.5, per million tokens: 0.10 read, 0.50 written, 0.125 written to the cache and 0.01 read from it, up to 100,000 tokens of prompt; 0.50, 2.50, 0.625 and 0.05 above.

| Request | Prompt | Written | Cost, USD |
|---|---|---|---|
| 90,000 read from the cache, 1,000 written | 90,000 | 1,000 | 0.0014 |
| 110,000 read from the cache, 1,000 written | 110,000 | 1,000 | 0.0080 |

## Why

- **A flag, because the cap is to be chosen.** A number in the code cannot be compared with another.
- **Streamed for every cap, not only a large one.** One way of asking, whatever the setting that is agreed. It also tells a hung request from a long one, which a single wait for the whole reply cannot.
- **The whole reply at its end.** The loop acts on a reply's tool calls, and a call is whole only when the reply is. So the API still checks each tool's arguments against its form (`strict`); sending the arguments on early would give that up for nothing.
- **Priced by the request.** That is how Anthropic prices it: the length of the prompt chooses the list for all of the request's tokens, those written included.
- **The old lines stay.** A ledger that is rewritten is no ledger. The difference is nine cents and far from the limit.

## Evidence

Read from `data/poc/ledger.csv` on 2026-12-20. No request was made.

| Run | Requests | Largest reply, tokens | Cases with a reply of 16,000 |
|---|---|---|---|
| `claude-haiku-5-5` | 98 | 7,022 | 0 of 20 |
| `claude-haiku-5-5-pages` | 108 | 5,051 | 0 of 20 |
| `claude-haiku-5-5-parts` | 120 | 4,856 | 0 of 20 |
| `claude-haiku-5-5-amounts` | 93 | 2,795 | 0 of 19 |
| `claude-haiku-5-5-v5` | 98 | 5,288 | 0 of 19 |
| `claude-haiku-5-5-mapping2` | 99 | 2,523 | 0 of 20 |
| `claude-haiku-5-5-left-out` | 109 | 4,176 | 0 of 21 |
| `claude-haiku-5-5-left-out-att`, AT&T's cases only | 17 | 3,530 | 0 of 2 |
| `claude-haiku-5-5-max`, maximum effort | 142 | 16,000 | 9 of 21 |

The seven requests with a prompt over 100,000 tokens, all of Claude Haiku 5.5:

| Run | Case | Request | Prompt, tokens | Written in the ledger, USD | Cost, USD |
|---|---|---|---|---|---|
| `claude-haiku-5-5-max` | Nvidia, debt total | 8 | 108,793 | 0.0072 | 0.0362 |
| `claude-haiku-5-5-max` | Adobe, short-term debt | 11 | 103,584 | 0.0067 | 0.0336 |
| `claude-haiku-5-5-parts` | AT&T, interest income | 12 | 100,170 | 0.0023 | 0.0113 |
| `claude-haiku-5-5-parts` | AT&T, interest income | 13 | 100,720 | 0.0013 | 0.0065 |
| `claude-haiku-5-5-left-out` | AT&T, interest income | 13 | 104,614 | 0.0024 | 0.0121 |
| `claude-haiku-5-5-left-out` | AT&T, interest income | 14 | 109,949 | 0.0020 | 0.0102 |
| `claude-haiku-5-5-left-out` | AT&T, interest income | 15 | 110,648 | 0.0014 | 0.0071 |

Together the ledger is USD 0.09 too low: 0.06 for the run at maximum effort, 0.01 for `claude-haiku-5-5-parts` and 0.02 for `claude-haiku-5-5-left-out`, which cost 0.14 and not 0.11.

The prices and the rule for the prompt's length are Anthropic's, read on 2026-12-20 in its pages on Claude Haiku 5.5, on pricing and on prompt caching.

## Consequences

- **A run's cost is right from this record on**, also where a case reads many pages or a higher effort makes a conversation long.
- **The cost of three earlier runs in `docs/poc-agent.md` is too low** by the amounts above. The record of the runs this decision makes possible says so where it compares with them.
- **A run under the default cap asks as before**, apart from the stream, and finds its saved answers.
- **A reply cut off still ends its case as not settled.** A larger cap makes that rarer and a single reply dearer.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep one wait for the whole reply and give a request more time where the cap is larger | A hung request would hold a run for as long as the longest reply may take, which is what the three minutes were set against on 2026-12-17 |
| Stream only above 16,000 | Two ways of asking, and the one in use would depend on a setting |
| Correct the seven lines in the ledger | The file is only ever added to; nine cents do not move the limit |
| A budget of tokens the model is told and paces itself by | Another control, in beta at Anthropic. It may be worth a look for the run on every company; it is not needed to choose the effort and the cap |

## Not decided here

- **The model, the effort and the cap the trial goes on with.**
- **The most requests a case may take**, sixteen since ADR 0070. A higher effort may reach it; the runs count that.
- **Whether a case code refused is tried again at a higher effort.**
