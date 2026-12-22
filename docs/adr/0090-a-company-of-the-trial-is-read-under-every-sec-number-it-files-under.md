# ADR 0090: A company of the trial is read under every SEC number it files under

- Status: Accepted. The author chose it on 2026-12-23, in the plan of the agent's run on every US company: "Read both numbers".
- Date: 2026-12-23
- Takes up a point [ADR 0077](0077-the-trial-widens-to-thirty-more-us-companies.md) left open: "A company with more than one SEC number."
- Changes [ADR 0068](0068-a-proof-of-concept-a-plain-load-a-check-and-an-agent.md) in one point: which saved reports are a company's. The load, the check and the agent stand.

## Context

The trial names a company by one SEC number and reads the folder of that number. Eight US companies of the universe file under a newer number since a reorganisation, and their older reports are saved under a former one. The author approved a decision row for each former number on 2026-12-07 (`src/pyvalue/sources/decisions/identifier.csv`), and the statements load already reads such a company under all its numbers (ADR 0055).

The check of every US company on 2026-12-22 (`data/poc/all-us-plain-adr-0086/`) read each of the eight under the newer number alone:

| Company | Reports read | Closed fiscal years | Cases |
|---|---|---|---|
| BlackRock | 9 | 4 | 10 |
| Broadcom | 34 | 10 | 10 |
| Cigna | 32 | 10 | 13 |
| Disney | 32 | 10 | 15 |
| Dow | 31 | 9 | 13 |
| Ferguson | 10 | 5 | 21 |
| Marvell | 23 | 7 | 12 |
| Texas Pacific Land | 24 | 8 | 9 |

They hold 103 of the 1,696 cases. A company read in half is asked about gaps that its own older reports fill, and BlackRock counts as a company four years old.

## Decision

| # | Decision |
|---|---|
| 1 | **A company of the trial has one number that names it, and may have former numbers** |
| 2 | **Its reports are those saved under any of its numbers.** A filing saved under two of them is read once |
| 3 | **The number that names it stays one**: in the rows, the saved answers, the ledger and every file of the trial. It is the number found by the company's ticker, and the one a decision row gives where code finds none |
| 4 | **Nothing else changes.** The reports are read the oldest first by the day each was filed, and the newer report wins, as before |

### An example

A company moved from number A to number B in 2019. Its yearly report of 2019 was filed under both.

| | Read before | Read now |
|---|---|---|
| Reports of 2016 to 2018, saved under A | No | Yes |
| The report of 2019, saved under A and under B | Once, from B | Once |
| Reports of 2020 on, saved under B | Yes | Yes |
| The company in the trial's files | B | B |

## Why

- **The author's rows already say that the two numbers are one company.** The download saves the reports of both because of them, and the statements load reads both.
- **A company read in half is asked the wrong questions.** A balance of 2017 that is "absent" under the newer number is printed in a report under the former one. An agent asked about it spends money on a case that is none.
- **One key, so that no file changes its shape.** A row, a saved answer and a line of the ledger name a company by one number. The former numbers say only where its reports are.

## Consequences

- **The eight are read with their older reports.** What each gains is measured before the agent's run and recorded in [`docs/poc-agent.md`](../poc-agent.md).
- **The trial's 36 companies are read as before**: none has a former number, and `pyvalue poc check` writes the same bytes.
- **A former number's reports are the company's as it then was.** Where the business changed with the number, as at Dow in 2019, the older years are of the older business. The newer report wins for a year both state; nothing here judges the years only the older reports state.
- **A company whose older reports are of another form stays young.** The trial reads the forms 10-K and 10-Q; a 20-F under a former number is left out as under any number.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Leave the eight out of the run | Disney, Broadcom and BlackRock are among the largest companies of the universe, and the reports are saved |
| Run them as they are | About one dollar for cases that change once the older reports are read, and answers kept for a state that is not the company's |
| One company of the trial per number | Two halves, neither with ten years, and two sets of rows for one company |

## Not decided here

- **Spin-offs and other old businesses under a first number of their own** (GE Vernova, Kenvue, Carrier and others, finding 20 of `docs/poc-agent.md`). They have no former number: their earlier years are inside another company's reports.
