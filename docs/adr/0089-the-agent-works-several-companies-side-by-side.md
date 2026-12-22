# ADR 0089: The agent works several companies side by side

- Status: Accepted. The author asked for it on 2026-12-22 and approved the plan the same day: "ok go ahead with the plan".
- Date: 2026-12-22
- Changes [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md) in four points of how a run of the agent goes: the order of work, when the rows are written, what a failure does, and what the progress bar counts. What a case is, what an answer is, and how code accepts it stand.
- Takes up the first point [ADR 0088](0088-us-companies-get-their-pages-and-downloads-run-side-by-side.md) left open, "running the agent's cases side by side". The run on every US company stays open.

## Context

`pyvalue poc fix` works one case after another. The plain load and check on the 407 US companies raise 1,696 cases (2026-12-22, `data/poc/all-us-plain-adr-0086/`), and a case takes 33 to 48 seconds, so one run would take 15 to 22 hours. The author asked:

> "we want first the ability to run parallel agents so that the fixing process finishes quicker."

What was measured on 2026-12-22, from the ledger and from saved cases replayed with no request:

| | Measured |
|---|---|
| Time of a case spent on this machine: the tools, the pages, the trying of answers | 1.0 second, of about 40. The rest is waiting for the model |
| Reading one company's reports | 1.4 to 12 seconds, about 3 |
| One agent's use of the API | About 12,000 tokens written and 80,000 read without the cache a minute, in 10 requests |
| The lowest standard limits of the API for Claude Haiku 5.5 | 400,000 and 2,000,000 tokens a minute, 4,000 requests |
| Memory with every company held at once, as a run did | 2.8 GB for 37 companies, so about 30 GB for 407, on a machine with 16 GB |
| Cases a company, over the 407 | 3 at the median, 21 at most; 10 companies have none |

## Decision

| # | Decision |
|---|---|
| 1 | **Several companies are worked at the same time, each by one agent.** The cases of one company still go one after another: a row kept for one case changes what the next case is shown |
| 2 | **`pyvalue poc fix --agents N` says how many, 8 where it is not given.** With 1 a run goes as it did |
| 3 | **Threads in one process**, as the download runs side by side (ADR 0088). One client of the Claude API is shared by all of them |
| 4 | **A company is read when its turn comes and let go when it is done.** A run keeps for each company only what its files need: the counts, the cases without their conversations, the rows, and the lines of the check's files |
| 5 | **The ledger is one for all agents.** A line is written and the total is read under one lock. The limit can be passed by the requests under way when it is reached, at most N-1 of them. A case the limit cuts short in the middle of its conversation is left, not saved as an answer: the next run asks it again from its start |
| 6 | **The rows and the page amounts are written when a company is done**, in the order of the companies and not in the order they end. So the files of a run are the same bytes however many agents worked |
| 7 | **A company that fails does not stop the others.** It is listed with the reason, the command ends with status 1, and running it again works that company: what was answered is not asked again. Five companies failing in a row stop the run: no further company is started, and those under way end. A company whose every answer was read from its file made no request, and does not start the count again |
| 8 | **A request the API turns away for pace is tried five times in place of three.** The library waits before each try as long as the API says |
| 9 | **One progress bar, which counts companies.** How many cases there are is known only as the companies are read |

### An example

Three companies with three, two and one case, at 40 seconds a case:

| | One at a time | Three side by side |
|---|---|---|
| Company A | A1, A2, A3 | A1, A2, A3 |
| Company B | then B1, B2 | B1, B2, while A is worked |
| Company C | then C1 | C1, while A is worked |
| Time | 240 seconds | 120 seconds, the longest company |
| The files | | the same bytes |

## Why

- **The company is the unit because nothing else is shared.** A row holds for one company, and code accepts an answer by checking that company again. Two agents on two companies never read or write the same thing but the ledger.
- **Threads, because the work is waiting.** A case is on this machine for one second in forty, and the reading of a company's reports takes three seconds once. Measured on the run of the trial's companies: eight agents used 38% of the one core that Python's threads share, the library's handling of the replies included. The download already works this way, and its loop becomes a module both use.
- **One client, because the library is built for it.** Its store of the sign-in's token lets one caller renew the token while the others wait (`anthropic/lib/credentials/_cache.py`). Eight clients would each renew it on their own.
- **Eight is far below the limits.** Eight agents write about 96,000 tokens a minute and read about 640,000 without the cache, a quarter and a third of the lowest standard limits. An organization with lower limits gives `--agents` a lower number.
- **Rows by company, because the saved answers already make a run safe to stop.** A company stopped half-way has its answers on disk; the next run reads them, in the same order, and asks nothing for them. Writing the files in the order of the companies is what makes two runs comparable byte for byte.
- **A failure is a company's, not the run's.** With one case after another, stopping at the first failure cost nothing. With 407 companies and hours of work, one request that fails after its tries should cost one company.

## Consequences

- **About 2 to 3 hours for the 1,696 cases with eight agents**, at the same cost as one after another, about USD 15 to 20. Estimated. The run on the trial's companies took 15 minutes for 131 cases, 5.5 times faster than one after another, for USD 1.27 (`docs/poc-agent.md`); it is as long as its longest company, which among 36 companies weighs more than among 407.
- **A run that asks nothing still reads every company on one core**: about 22 minutes for 407 companies, 2 for the trial's 36.
- **The memory of a run no longer grows with the companies' reports.** It keeps the lines of the check's files, about 0.3 GB for 407 companies by estimate, and at most N companies' reports.
- **A run that stops keeps the rows of the companies that were done**, no longer those of the company under way. Its answers are kept, as before.
- **`outcomes.csv` and the other files come out in the order of the companies**, as before.
- **The first failure no longer ends a run.** A missing sign-in shows as five companies failing in a row, after their reports were read.
- **A run that is interrupted ends with the cases under way, not with their companies.** The agents are told that the run is being left; each ends the case it is on, which is saved, and takes no further one. Without that, a person who stops a run would wait for up to 21 cases of the longest company.
- **Before this record a case the limit cut short was saved as "not settled"**, and read from its file by every later run. One case a run did that; eight agents would do it eight times.
- **A request that hangs holds one agent for up to fifteen minutes**, five tries of three minutes, where it held the run for nine.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Processes in place of threads | They would read the reports on every core: about 5 minutes in place of 22 for a run that asks nothing. They need a ledger shared between processes and a model made in each. Worth it if the 22 minutes come to matter, or if more than about sixteen agents are wanted: that many fill the one core threads share |
| One conversation for all the cases of a company, which the author asked about | A conversation starts at about 12,000 tokens and a case adds 23,000 to 28,000. Five cases end near 150,000, and above 100,000 Claude Haiku 5.5 costs five times as much per token; 87 of the 407 companies have six cases or more. The time is the model's thinking about each figure, which stays. And every number of the trial was measured with one figure in a conversation. It can be tried on the trial's companies on the author's word |
| The cases of one company side by side | A kept row changes the next case, and an answer is refused when it brings a new problem anywhere in the company. Two answers tried at once could each pass alone and not together |
| The API's batches | Half the price, and an answer comes when the batch has run. A case is about six requests, each made from the answer before |
| Writing the rows after every case, under a lock | Not needed for a run to go on where it stopped, and the order of the file would follow which agent ended first |
| A bar that counts cases | The total would grow as companies are read, and the time left would be a guess |

## Not decided here

- **The run on every US company.** `pyvalue poc check` and `pyvalue poc fix` still work the trial's 36 companies. Where the list of the 407 comes from, and the check side by side, get their own plan.
- **One conversation for a company**, as above.
