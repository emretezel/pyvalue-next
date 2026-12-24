# ADR 0124: A moved figure no check holds is read again before a run counts

- **Status**: Accepted
- **Date**: 2026-12-24
- **Decided by**: The author, on 2026-12-24, from three choices put to them ("What no check holds").
- Settles finding 53 of `docs/poc-agent.md`.

## Context

The run `issue-4-l` moved working capital at 86 companies. It mended 32 figures and spoiled nine, and only a reading of every moved figure showed it (ADR 0119). A sample of about thirty figures a run, as the trial had read until then, would have missed most of the nine.

Since then code holds most years of working capital against the page's own layout (ADR 0121, ADR 0122): 3,627 of 3,918 company-years.

## Decision

After a run of the agent that moves a figure at many companies, **each moved figure that no check holds against the page is read by a blind reader before the run counts.** A figure code holds against the page needs no reader: the check is the reading.

| Figure moved by a run | Read again by a blind reader |
|---|---|
| Working capital added in a year held against a page's layout | No |
| Working capital added in a year held against the tagged outline only | Yes |
| Any other figure, as long as no check holds it against the page | Yes |

A reader is given the report the amount rests on, with its layout shown, and the same words of the figure's meaning as the agent has.

## Alternatives considered

- **Every moved figure**, whatever checks exist. Put to the author and not chosen: safest and slowest.
- **A sample of about thirty.** Put to the author and not chosen: it is what missed the nine.

## Consequences

- A run is not counted in `docs/poc-agent.md` before its reading is.
- A new check that holds a figure against the page takes that figure's years out of the reading, which is the cheaper way to cover them.
