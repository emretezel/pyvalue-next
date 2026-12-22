# ADR 0091: The agent's run takes every US company of the universe

- Status: Accepted. The author asked for it on 2026-12-23 and approved the plan the same day.
- Date: 2026-12-23
- Takes up the point [ADR 0089](0089-the-agent-works-several-companies-side-by-side.md) left open: "The run on every US company. […] Where the list of the 407 comes from".
- Changes [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md) in one point: a run of the agent may work companies outside the trial's 36. `pyvalue poc check` and `pyvalue poc score` stand.

## Context

The author asked:

> "plan running the poc agents in parallel to fix all issues raised by load for our US universe, c. 400 companies."

What there is on 2026-12-23:

| | |
|---|---|
| `pyvalue poc fix` | Works several companies side by side (ADR 0089), and knows the trial's 36 companies, written into the code |
| The pages of every US company | Saved (ADR 0088) |
| The plain load and check on every US company | Run on 2026-12-22 by a one-off script: 407 companies, 1,696 cases, 3,245 of 5,291 gates (`data/poc/all-us-plain-adr-0086/`). The script made its own list and is not kept |
| The universe's US companies | 411. The download finds 408 at the SEC; one of them, Sea Limited, files a 20-F |
| The ledger | USD 12.06 of 60 |

## Decision

| # | Decision | Decided by |
|---|---|---|
| 1 | **`pyvalue poc fix --all-us` works every US company of the universe** in place of the trial's 36. Without the flag the command works the trial's companies, as before | The author approved the plan |
| 2 | **The list is worked out when a run starts, with no request**: from the universe in the database and the SEC's saved lists, the way the download and the statements load find a company (ADR 0045, ADR 0055) | As planned |
| 3 | **A company is on the list when** every one of its ISINs begins with `US` (ADR 0077, ADR 0088), it is found at the SEC, and a yearly report the trial reads, a 10-K or a 10-KT, is saved under one of its numbers | As planned |
| 4 | **A company of the trial keeps the name the trial's files give it**; every other company has the universe's name. The list is in the order of the SEC's numbers | As planned |
| 5 | **`--all-us` and `--company` are not given together** | As planned |
| 6 | **The first such run works 16 companies side by side**, with `--agents 16`. Eight stays what a run does where it is not told (ADR 0089) | The author: "16 agents" |
| 7 | **It is one fresh run, `all-us`, at the settings of ADR 0075**: Claude Haiku 5.5, high effort, a reply of at most 16,000 tokens. The trial's 36 are asked again in it, so that every company is in one state. The limit of the ledger stays USD 60 | The author approved the plan |

### An example of the list

| Company | Its ISINs | At the SEC | Saved yearly reports | On the list |
|---|---|---|---|---|
| A | `US…` | Found | 10-K | Yes |
| B | `US…` and `IE…` | Found | 10-K | No: not every ISIN is a US one |
| C | `US…` | Found | 20-F only | No: the trial reads no 20-F |
| D | `US…` | Not found | | No |

## Why

- **The universe is the one place that says which companies there are.** A list written into the code or into a file would be a second one, and wrong after the next quarterly move of the fund or the next change of `excluded.csv`.
- **The same finding as the download's.** The pages were saved for the companies the download finds to be US ones (ADR 0088). A list found the same way names the companies whose pages are there.
- **The trial's names, so that a company is called one thing.** The earlier runs, the answer key and the records call it "Apple", not "APPLE INC.". A row and an answer are found by the number, so the name changes no result.
- **Sixteen agents halve the wait.** Eight used a quarter to a third of the lowest limits of the API and 38% of the one processor core Python's threads share (ADR 0089). Sixteen should use about half of the limits and most of that core. It was not measured.
- **A fresh run, because a run's answers belong to its state.** A saved answer is found by what the model was given. The 36 cost about USD 1.3.

## Consequences

- **The proof of concept reads the universe.** `pyvalue poc fix --all-us` takes `--db`, needs a database at the latest schema and the saved lists of the current quarter, and says so where one is missing. The package still opens no database itself: it asks the sources, as the statements load does.
- **About 1.2 to 1.5 hours and about USD 16.5 for the first run**, by the rates of the run `side-by-side-8`: 38 seconds and one cent a case. Estimated; the cases of the eight companies of ADR 0090 change with their older reports.
- **A run stops by itself** when five companies in a row fail, or at the limit of the ledger. Run again under the same name, it asks nothing twice, also with another number of agents.
- **The list moves with the universe and with what is saved.** A company that enters the fund is on it once its reports are downloaded.
- **`pyvalue poc check` still works the trial's 36.** It holds every company's reports at once, about 30 GB for 407 (ADR 0089). The run writes the check's four files for every company it worked, with its rows applied.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The 407 as a file in the repository | A second list beside the universe; it would go stale at every move of the fund |
| The list made by the command line from the download's output, `securities.csv` | An output for a person, rewritten by every download and not read by code |
| `--company` taking any company of the universe | Not needed for this run: run again, a run works what failed and asks nothing twice |
| Eight agents | Measured, and about 2.3 to 2.5 hours. The author chose sixteen |
| Processes in place of threads | ADR 0089's alternative. Worth it beyond about sixteen agents |

## Not decided here

- **A sample of the run's amounts read against the pages** (`docs/flywheel.md`, rule 1). The run shows how many gates can be worked out, not how many amounts are right.
- **`pyvalue poc check` on every US company**, which needs the check to let a company go when it is done.
- **Three US companies the download does not find at the SEC**: Honeywell Aerospace, Space Exploration Technologies and Sysco, each with "no yearly report is filed under the ticker's number". Sysco has filed yearly reports for decades, so its ticker may lead to a new number, as ExxonMobil's did.
- **What is changed for what the run shows.** Nothing is, in this turn.
