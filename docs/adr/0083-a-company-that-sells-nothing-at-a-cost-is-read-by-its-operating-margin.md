# ADR 0083: A company that sells nothing at a cost is read by its operating margin

- Status: Accepted. Decided by the author on 2026-12-21.
- Date: 2026-12-21
- Changes, for gates 3 and 4 only, the rule of `docs/qarp-screen.md` that "an absent figure is not zero" and ADR 0079's second decision: a company the agent answered prints no gross profit no longer leaves the two gross-margin gates open. The load is unchanged: such a company's gross profit still has no amount.
- Keeps ADR 0082's third decision: exchanges and financial data, payment processors and insurance brokers stay in the universe.

## Context

The plain load and check on every US company of the universe (402 companies that file a 10-K under one SEC number, run on 2026-12-21 and recorded in `docs/poc-agent.md`) found 99 companies, of the 359 that are not young, whose first open gate is that they have no gross profit. Some print their costs one by one, and the meaning of cost of revenue (ADR 0078) lets the agent work out a cost of what they sell. Others sell nothing at a cost: a payment network, an exchange, a rating agency, an insurance broker. Their costs are people, technology and offices. For them gross margin has no meaning, and gates 3 and 4 can never be worked out.

These are not weak companies. Before the agent, Visa, Mastercard, Marsh & McLennan and Brown & Brown have 11 of their 13 gates that can be worked out; the two left are the gross-margin gates.

Shown three ways to read such a company, with an example of revenue 100, no cost of sales and an operating profit of 45 (a gross margin of 100%, gates that do not apply, or operating margin in place of gross margin), the author first asked to leave them out like the financials of ADR 0082. Before anything was changed, the author withdrew that:

> "I have changed my mind, we should not exclude them, they are geniuenly making profit, we should decide how to calculate for such companies."

and chose operating margin in place of gross margin ("option C"). Asked which limits, the author chose the gates' own, over limits set to be as hard to pass: "Same numbers, 35% and 7 pts".

## Decision

| # | Decision |
|---|---|
| 1 | **Where the agent has answered that a company prints no gross profit, gates 3 and 4 read its operating margin in place of its gross margin**: operating profit divided by revenue |
| 2 | **The limits stay the gates' own.** Gate 3: an operating margin of at least 35% for the trailing twelve months. Gate 4: a spread of the yearly operating margins of at most 7 points over ten fiscal years |
| 3 | **Operating profit is what it is everywhere** in the screen: the printed operating line, or EBIT where none is printed |
| 4 | **The answer has to hold for every period the gate reads**: the newest period for gate 3, each of the ten fiscal years for gate 4. A gate never mixes the two margins. Where the answer holds for some years only, as at a company that stopped printing a cost of sales, gate 4 stays open |
| 5 | **Only the agent's answer brings it in.** A gross profit that is absent with no answer is still a question for the agent: the cost may be printed one line at a time (ADR 0078). A gross profit worked out from revenue and cost of revenue counts as printed |
| 6 | **The rule is the screen's, not the load's**, as for debt (ADR 0079): a field of the gross-profit input in `poc/screen.py` names operating profit as what serves in its place, and the scorecard reads it. The load, the check and the agent's rows are unchanged |

## The limits, measured

The statements of the database (the load of ADR 0055) give 346 companies with ten fiscal years of both margins. For each, the newest of those years and the spread over the ten:

| | Gross margin | Operating margin |
|---|---|---|
| At least 35% in the newest year | 242 (70%) | 30 (9%) |
| A spread of at most 7 points | 299 (86%) | 232 (67%) |
| The limit passed by the same share as the gross-margin gate | 35% | 11% |
| The spread passed by the same share | 7 points | about 15 points |

Operating margin is never above gross margin, so the same limits are much harder to pass. The author chose them knowing that. The fee businesses, read from the same statements (newest fiscal year, spread over ten years):

| Company | Operating margin | Spread | Gate 3 | Gate 4 |
|---|---|---|---|---|
| CME Group | 64.9% | 3.9 points | Passes | Passes |
| Visa | 61.2% | 1.9 | Passes | Passes |
| Mastercard | 57.6% | 2.5 | Passes | Passes |
| Moody's | 43.4% | 7.7 | Passes | Fails |
| Intercontinental Exchange | 39.0% | 1.8 | Passes | Passes |
| Aon | 25.3% | 5.8 | Fails | Passes |
| Marsh & McLennan | 23.1% | 2.5 | Fails | Passes |
| Willis Towers Watson | 23.0% | 6.4 | Fails | Passes |
| PayPal | 18.3% | 1.3 | Fails | Passes |

Arthur J. Gallagher and Brown & Brown print no operating line, and the statements of the database give neither an operating profit nor EBIT for them. A company whose statements print a cost of its service (Fiserv, S&P Global, MSCI, Cboe) keeps its gross margin, and this record does not touch it.

These are the statements of the earlier load, which has known errors, and the newest fiscal year rather than the trailing twelve months. They show the order of magnitude, not a verdict. The verdicts come when the metrics are built.

## Why

- **The author decided it**, on 2026-12-21, in the words above.
- **Operating margin answers gate 3's question for such a company.** Gate 3 asks whether a company can charge well above what its goods cost. A business with no goods has no such cost: what it charges above its costs is its operating margin.
- **The same limits are never easier.** Since operating margin is never above gross margin, a company that passes on its operating margin would also have passed on any gross margin it could be said to have. The gate stays a test of pricing power and is not loosened for a class of company.
- **On the answer, not on any absence**, for the reason of ADR 0079: an absent gross profit with no answer is more often a cost the plain mapping does not read than a business without one.
- **In the screen, not the load**: a gross profit of the operating profit's amount would be a number the company never printed, and the checks would judge it as one.

## Consequences

- **Gates 3 and 4 can be worked out for a company that sells nothing at a cost**, where its operating profit is there for the periods they read. The check already asks for operating profit for ten years and the newest period, for the other gates, so no check is added.
- **The trial's numbers do not move.** None of its 33 companies has gross profit answered "not printed".
- **When the metrics are built**, gates 3 and 4 compute an operating margin for such a company, against the same 35% and 7 points.
- **`docs/qarp-screen.md` says so** in the rows of gates 3 and 4.

## Not decided here

- The ranking's gross profit to assets, for such a company. The ranking is not designed.
- Tradeweb, which prints no current assets, so its owner earnings cannot be worked out.
- Whether the agent answers gross profit "not printed" for the fee businesses. None of them is in the trial yet.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Leave them out of the universe, like the financials of ADR 0082 | Asked for by the author and withdrawn before anything was changed: they make a real profit, and only two of thirteen gates cannot read them |
| A gross margin of 100% | It makes up a number that a later ranking could read |
| Gates 3 and 4 do not apply to such a company | The same verdicts as 100%, but such a company would pass two gates without being tested |
| Operating margin with limits as hard to pass: 11% and about 15 points, the share of companies that pass the gross-margin gates | Offered and recommended on 2026-12-21. The author chose the gates' own limits |
