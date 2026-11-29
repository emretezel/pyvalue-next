# ADR 0032: Each fund moves to its newest filing once per subscription month

- Status: Accepted
- Date: 2026-11-29
- Settles: the open point of ADR 0016, which filings are pinned at the rebuild.

## Decision

Early in each month that EODHD is subscribed, each fund of ADR 0016 is pinned to its newest holdings filing that the SEC has made public, before that month's downloads. A fund whose next filing appears after the month ends keeps its pin until the next subscription month. The funds' holdings dates may differ. The decision was the author's, on 2026-11-29.

The first move under this rule takes VTI from its filing of 30 June 2026 to `0000036405-26-000663`, holdings of 30 September 2026, filed on 27 November 2026. VXUS keeps its filing of 31 July 2026. Its next filing, holdings of 31 October 2026, is due about 30 December 2026, after the subscription month that ends on 27 December 2026.

| Topic | Decision |
|---|---|
| When | Early in each subscription month: four times a year at the author's current rhythm |
| Which filing | The fund's newest `NPORT-P` filing on EDGAR. EDGAR's company search does not take a series id, so the filings are listed by the registrant's number and a filing is the fund's when its index page names the fund's series id |
| What is changed | The filing number and the holdings date of the fund in `src/pyvalue/universe/funds.py`, in a commit of their own |
| Decision rows on securities no fund holds any more | They stay in the decision files. The loads count them as unused and say so, and the decision applies again if a fund holds the security again |
| The listing report | A case of a security that left or changed its ISIN clears itself: the security leaves the universe, and the new ISIN comes in as a security of its own |

## The steps of a move

1. Find the newest filing of each fund, and the securities it holds that the pinned filing does not.
2. Classify the new securities before the rebuild (ADR 0023): ask OpenFIGI for each ISIN, check every fund, property trust, mixed or missing label and every line that is not a listed share against the company's own documents, and add their rows to `excluded.csv` after the author approves them.
3. Change the pin, with the tests that spell it out.
4. Rebuild the database (`CLAUDE.md`, "Rebuilding the database"). The universe load downloads the new filing.
5. Let the listing fill run, and give the cases it reports to the agent's pass (ADR 0027).
6. Download the payloads of the new listings (`pyvalue fundamentals download` asks only for the lines without a saved one), and load the statements again.
7. Record what changed in `docs/universe.md` and `docs/listings.md`.

## Why

- **The pins age.** A filing is two months old when the SEC makes it public, and three more months pass before the next one. Holding a filing longer keeps companies that left and misses new ISINs of companies that stay.
- **A move needs EODHD.** The new securities need a listing and a payload, and requests can be made only while a subscription is active.
- **A fixed rhythm needs no decision each time.** The steps are the same at every move, and the commit history of `funds.py` says which filings each database was built from.
- **Waiting for both funds would cost a quarter.** The two funds have different fiscal quarters, so their filings appear a month apart, and one of them often falls outside a subscription month.

## Evidence

VTI's filing of 30 September 2026 against its filing of 30 June 2026, measured on 2026-11-29:

| Fact | Count |
|---|---|
| Share lines with an ISIN | 3,502 then 3,490 |
| Gone | 105. 80 of them had no listing and were 80 of the 170 securities on the listing report (`docs/listings.md`) |
| New | 93, all common shares trading in the United States |
| The same company under a new ISIN | 33: reverse splits, Gates re-registered from the United Kingdom in Bermuda, Expro from the Netherlands in the Cayman Islands. Exxon Mobil (a new holding company) and ONEOK also come back under new ISINs |

## Consequences

- **The universe changes four times a year,** and a rebuild follows each move. A database set aside before a move is the only copy of the universe it held.
- **The two funds may describe different dates.** On 2026-11-29: VTI 30 September, VXUS 31 July.
- **A security can leave and come back.** Its decision rows still apply when it does.
- **Each move costs a session of work:** the classification of the new securities and the agent's pass over the new listing cases.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Move both funds together, in the month both new filings are out | Rejected by the author: VTI's newer filing clears 80 cases from the listing report now, and VXUS's would come only in the next subscription month |
| Move a fund whenever its filing appears | Outside a subscription month the new securities could get neither a listing nor a payload |
| Delete the decision rows of securities that left | The record of the decision would be lost, and a security that comes back would be decided again |
