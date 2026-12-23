# ADR 0101: A case may take 32 requests and a reply 64,000 tokens, and the model is told

- Status: Accepted. Decided by Claude on 2026-12-23, under the goal the author set that day and without a question to the author; the author has not read this record.
- Date: 2026-12-23
- Changes two limits of the agent: the requests a case may take, 16 since [ADR 0070](0070-the-agent-decides-a-figures-amount-from-a-tag-a-part-or-a-page.md), and the most tokens of a reply, 16,000 since [ADR 0075](0075-a-run-asks-claude-haiku-at-high-effort-by-default.md). The model and the effort of ADR 0075, the author's choice, stand. Takes up what [ADR 0086](0086-working-capital-added-is-read-from-the-reports-own-sum.md) kept in reserve.
- The prompt's version is 13.
- One of seven records, ADR 0095 to ADR 0101, for the 72 gates that were open at 25 US companies that are not young.

## Context

Of the 72 gates, 26 were open at seven companies whose case ended with no answer: five at the sixteenth request, two with a reply cut at 16,000 tokens. Read in the saved conversations:

| Company | Figure | Where the case stood when it ended |
|---|---|---|
| Eli Lilly | Interest income | Its sixteenth request tried the answer it then could not give |
| PulteGroup | Gross profit | The ten fiscal years were mended at the ninth request; the twelve months were not |
| Charter, Liberty Formula One, Lennar | Gross profit | Costs under other tags in each stretch of years: a request for each |
| AutoZone | Operating profit | No row could give it: the load had no row for a quarter (ADR 0095) |
| Take-Two, Insulet | Working capital added | The reply that weighed twenty lines over ten years was cut |

The model was never told how many requests it had. The author's goal says:

> "Check whether we improve the prompt. ... Check increasing token limit and back and forth conversation limits for the agent."

## Decision

| # | Decision |
|---|---|
| 1 | **A case may take 32 requests** |
| 2 | **A reply may be 64,000 tokens**, thinking included, where a run does not say. A run's files are named with the cap but for the first default of 16,000, so the answers saved before keep their names |
| 3 | **The model is told its requests.** The case ends with their number. From four left it is told so with the results of its last tools: stop looking, try the answer, give it. At the last one: submit now |
| 4 | **The prompt, version 13**, says what the seven records change, and two answers the agent had given up on |

What the prompt says that it did not:

| Topic | In short |
|---|---|
| The twelve months | They are also formed from the years to date (ADR 0095), so rows for the fiscal years and for the quarterly reports' periods are enough |
| A balance of the oldest year | Where the reports print it, and how it is given: a row for a tag, a page amount, a dash as zero (ADR 0097) |
| The sign | A minus for exactly the periods typed negative; only the newest report counts (ADR 0098) |
| A negative quarter | What the doubt is, and when "right as loaded" is the answer (ADR 0099) |
| Interest income where no operating line is printed | "Not printed" for the periods no report prints it: EBIT is then pretax income plus interest expense (ADR 0093). A note's interest on customer advances is not it |
| Costs listed by their nature | A railroad lists compensation, fuel and depreciation and no cost of sales: "not printed" for gross profit, and the screen reads the operating margin (ADR 0083). Never "cannot tell" |

## Why

- **The limits bit, and cost little.** A limit is paid for only where it is reached. Three cases of 25 went above sixteen requests, and one had a reply above 16,000 tokens.
- **Told, because a model cannot count against a bound it does not know.** Eli Lilly's case spent fifteen requests searching and tried its answer on the last.
- **Both, not one.** More requests without the warning would move the same ending to the thirty-second request.
- **Tools came first** (ADR 0087) and helped the cases they were built for. These cases needed room.

## Consequences

The run `issue-2-a`, on the open cases of the 25 companies, started from the rows of `issue-1-a`:

| | `issue-2-a` |
|---|---|
| Cases asked | 25, at 19 companies |
| Kept | 25 |
| Cannot tell, not settled, refused | 0 |
| Requests of a case | 3 to 25, the median 8; above sixteen: 25, 23 and 22 |
| Replies above 16,000 tokens | 2, in one case; the largest 22,015 |
| Cost | USD 1.18; the dearest case 22 cents. The ledger stands at USD 28.44 of 60 |
| Time | 9 minutes, eight companies side by side |

- **The costs of a run on every US company rise where cases reach the old limits**: 16 of 1,598 did. The run is not repeated here.
- **A run under the defaults is named `claude-haiku-5-5-high-64000`.**
- **Tests**: `tests/unit/poc/agent/test_agent_loop.py`, `test_agent_fixer.py`, `test_agent_model.py`, `test_agent_tools.py`.
