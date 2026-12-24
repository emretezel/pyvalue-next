# ADR 0116: Liberty Media's tracking share is left out of the trial

- Status: Accepted. The author chose it on 2026-12-24, asked how the Formula One tracking share should be read: "Leave it out for now".
- Date: 2026-12-24
- Changes [ADR 0091](0091-the-agents-run-takes-every-us-company.md) in one point: which US companies of the universe the trial reads.
- Answers finding 47 of `docs/poc-agent.md`.

## Context

The universe holds Liberty Media's Formula One share, which tracks one group of the company. The reports are Liberty Media Corporation's, and every figure the trial made was of the whole company:

| Debt at the end of 2023, in millions | Amount |
|---|---|
| The company, with Sirius XM, then being split off | 15,360 |
| The column of the Formula One group | 2,906 |

Until 2024 the company also held Sirius XM, and until 2023 the Braves, so its ten years are of another business than the share. The group's own columns are untagged pages.

## Decision

| # | Decision |
|---|---|
| 1 | **The trial does not read Liberty Media**, until tracking shares are designed. Its number stands in `LEFT_OUT` of `pyvalue.poc.companies`, and `us_companies` leaves it out |
| 2 | **The universe is not changed.** Whether a tracking share belongs in it is decided with that design |

## Why

- **Every figure was right for the company and wrong for the share**, and the ten-year gates were flattered by businesses the share never tracked.
- **Reading the group's columns** would be a new source, read from pages by the agent for ten years: the largest of the three ways put to the author, for one share.

## What it costs

One US company fewer: 406. Its rows stay in the runs' files and are read by nothing.

## Consequences

The trial's check of every US company counts 406 companies and 5,278 gates.
