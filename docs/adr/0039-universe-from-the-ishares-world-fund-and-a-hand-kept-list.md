# ADR 0039: The universe is the iShares MSCI World fund without lenders and insurers, plus a hand-kept list

- Status: Accepted. Built on 2026-12-06: the load reads the fund (commit `fa7c73d`), and the rows that keep lenders and insurers out and the row that adds SK hynix followed it. The loaded universe is 1,078 companies and 1,089 securities, as counted below, with one company changed by ADR 0044: Corebridge Financial is out and Willis Towers Watson is in. ADR 0044 also records how a hand-added security is loaded, that the receipts the fund holds stay, and that the filing carries a SEDOL, which the table below on what iShares' documents give does not say. ADR 0041 and ADR 0042 settle the points left to the data model: a ticker is asked from OpenFIGI when a source needs one and is not stored, nothing replaces the trading country and the fund's scope, and downloaded files are kept under the source's own numbers, so a move of the fund fetches nothing twice. The file of the measurement named under Evidence moved with its folder to `data/reports/universe/urth_by_source.csv` (ADR 0045).
- Date: 2026-12-06
- Supersedes: ADR 0016, the two Vanguard funds; its sponsor adapter and its common holding line stand. ADR 0031, which kept lenders and insurers out of the QARP screen by a class stored on the company; its list of businesses and its reasons stand.
- Settles: the first open point of ADR 0038, which fund and which securities are added by hand.
- Builds on: ADR 0013 and ADR 0023, whose file and mechanism it uses. It changes one point of ADR 0006 (a security no fund holds is added through a file, not by hand in the database) and one of ADR 0011 (for such a security the file states the identifier).

## Decision

On 2026-12-06 the author decided the universe, after the companies of the fund had been counted by the source their statements can be read from (see Evidence).

| # | Decision |
|---|---|
| 1 | The universe is taken from one fund, the iShares MSCI World ETF (URTH), read from its public holdings filing at the SEC. The first pinned filing is `0001004726-26-010092`, holdings of 2026-08-31 |
| 2 | The author keeps a list of securities that are added by hand, as a committed file. It starts with one company, SK hynix |
| 3 | Funds and property trusts stay out, as before. Banks, insurers and other lenders are now kept out of the universe as well, each as a row of `excluded.csv` |
| 4 | The fund moves to its newest public filing once a quarter |

With the first filing that is 1,077 companies from the fund and one added by hand: 1,078 companies and 1,089 securities.

### The fund

| | |
|---|---|
| Fund | iShares MSCI World ETF, ticker URTH, run by BlackRock under the iShares name |
| What it follows | The MSCI World index: the large and mid-sized companies of 23 developed markets |
| At the SEC | Series `S000035395` of the registrant iShares, Inc. (number 930667) |
| Its public filings | Holdings at the end of February, May, August and November. The first one pinned was filed 53 days after its holdings date |
| Read with | The reader of the SEC's holdings form that the load already has (ADR 0009) |

What iShares' documents give, measured on the first filing:

| Item | Finding |
|---|---|
| ISIN | On every share line |
| Legal-entity identifier | On 1,138 of the 1,281 share lines. The 143 without one are mostly US (68) and Japanese (34). Of the 422 lines of an issuer registered in a European country, 5 lack one |
| Country | The country the issuer is registered in, not the country the share trades in: 67 of the 1,063 lines held in another currency than the euro give a country other than their currency's (Accenture: Ireland, US dollar). Vanguard's filings give the trading country (ADR 0016) |
| Ticker and exchange | Not in the filing |
| iShares' own holdings file | Public, without a key: ticker, name, sector, exchange, currency. It shows the latest day only and carries no ISIN and no SEDOL, so its rows cannot be paired with the filing's lines with certainty. Pairing by name and currency found 1,049 of 1,281, some of them wrongly |

So the fund's adapter reads the filing alone, and it does not hand the filed country over as the trading country. Where a security's ticker and exchange come from is decided with the `listing` table (step 3 of ADR 0038).

### The hand-kept list

| Topic | Decision |
|---|---|
| The file | `src/pyvalue/universe/decisions/added.csv`, one row per security, read like the other decision files |
| A row | The security's ISIN, the company's name, its legal-entity identifier where it has one, the day of the decision, and the evidence: why it is added, and a source that ties the ISIN to the company |
| Who decides | The author. A finding is never a reason to add a security |
| What the load does | It adds the company and the security as it does for a fund's line. No holding line is stored, because no fund holds it |
| The identifier | The row states it, with the register's entry as evidence. ADR 0011 allows only an identifier a fund filed; here there is no filing |
| What the file may not hold | A security the fund holds, or one that `excluded.csv` keeps out. The load stops on either |
| The first row | SK hynix Inc, ISIN `KR7000660001`. A company the author follows, and outside the index because MSCI counts Korea as an emerging market. Korea's regulator publishes its tagged yearly statements from 2015 on |

### What is kept out

| Kind | How it is recognised | In the first filing |
|---|---|---|
| Fund or property trust | By its legal form (ADR 0023, unchanged) | 39 share lines that `excluded.csv` already holds. The fund's two cash funds carry an ISIN and need rows. HKT Trust and HKT Limited, stapled units of a trust, is out by the author's decision |
| Bank, insurer or other lender | By its business, as listed below | 152 companies, 10.9% of the fund by weight |
| Not a share | By what the security is | One: a contingent value right of Hologic |

Who counts as a lender or an insurer is the list of ADR 0031, by business:

| Out | In |
|---|---|
| Banks, large and regional | Asset managers and custody banks |
| Insurers: property and casualty, life and health, multi-line, reinsurance | Investment banks and brokers |
| Consumer finance | Exchanges and financial data |
| Mortgage finance, thrifts | Payment processors |
| Specialised finance, such as leasing | Insurance brokers |
| | Holding companies and diversified financial services |

The class that ADR 0031 read came from EODHD. Each row now names its own evidence, in this order: the industry the company's regulator states for it (EDINET's industry; the SEC's industry code, not yet tested), otherwise how the company's own annual report describes its business. For the first list the industry class in the saved EODHD payloads is read once, from the files on disk.

The rows are added when the load is changed, after the list has been shown to the author, as the 420 rows of ADR 0023 were.

### When the fund moves

| Topic | Decision |
|---|---|
| How often | Once a quarter, when the fund's new public filing appears: about eight weeks after the end of February, May, August and November |
| The next one | Holdings of 2026-11-30, expected in late January 2027 |
| Before the move | The securities that are new are classified: fund, property trust, lender or insurer, not a share. The rows are shown to the author and added to `excluded.csv` |
| A company that leaves the fund | Leaves the universe. What was downloaded for it stays on disk. Its decision rows stay in the files |
| A company that enters | Its statements are collected like any other company's (ADR 0040) |

ADR 0032 tied a move to the month of a subscription; ADR 0038 ended that.

## Why

- **The author decided it** on 2026-12-06, when the counts below were shown: "1 yes. 2 only SK Hynix. 3 funds, property trusts, banks", "7 yes, exclude them" on the lenders and insurers, "4 quarterly", and "hkt removed".
- **One fund that follows the index the author named.** The brief was a large and mid-sized, investable universe "such MSCI World". URTH holds that index, and it is registered in the United States, so it files the form the load already reads.
- **Developed markets are where tagged official data is.** 913 of the 1,077 companies, 95% of the universe by weight, can be read from a regulator's tagged data. That is what keeps the agents' work small (ADR 0040).
- **Lenders and insurers out of the universe, not only out of the screen.** The reasons of ADR 0031 stand: the QARP metrics mean nothing for a business whose raw material is borrowed money. Under ADR 0038 a company in the universe costs requests, storage and, in some markets, an agent's reading. Collecting 152 companies that the only screen never considers buys nothing.
- **A list of rows is now small enough.** ADR 0031 turned down a committed list because it would have had 707 rows in a universe of 8,210 companies. It is 152 rows now, and a quarter's move adds a handful.
- **A quarter is the fund's own rhythm.** MSCI reviews the index four times a year, and the fund publishes its holdings four times a year.

## Evidence

Measured on 2026-12-06. The result, one row per security, is `data/universe/urth_by_source.csv`; it is not committed.

**The filing.**

| Lines | Count |
|---|---|
| All | 1,301 |
| Share lines with a valid ISIN | 1,281: 1,266 common shares, 11 units, 4 depositary receipts |
| Not shares | 20: 13 currencies, 5 derivatives, 2 cash funds of the sponsor |
| Already in `excluded.csv` | 39 |
| Lenders and insurers | 152 |
| The Hologic right, and HKT | 2 |
| **Securities of the universe** | **1,088**, of 1,077 companies; 11 companies have two lines |

Of the 1,281 share lines, 1,216 are securities the database of the Vanguard universe already held, and 26 are new. OpenFIGI types none of the 26 as a property trust: 3 are preference shares that are the company's line in the index, 3 are US receipts of companies with no other line (Sea, Futu, Teva), one is a Swedish receipt, one is HKT, and one is the Hologic right, which OpenFIGI does not know.

**The 1,077 companies, by where their statements can be read.**

| Source | Companies | Weight of the fund |
|---|---|---|
| The SEC, yearly report on form 10-K | 468 | 67.4% |
| The SEC, form 20-F or 40-F (a foreign company) | 99 | 6.3% |
| EDINET, Japan | 146 | 4.2% |
| The European store of tagged filings (`filings.xbrl.org`), by legal-entity identifier | 200 | 5.0% |
| Europe, but not in that store | 47 | 1.5% |
| No tagged source | 117 | 2.9% |
| **Total** | **1,077** | **87.4%** |

| Group | Detail |
|---|---|
| Europe, not in the store | 42 are German: the store carries no German filings at all. Germany's own company register has them; it was not looked at |
| No tagged source | Australia 30, Switzerland 28, Canada 26, Hong Kong 17, Singapore 8, New Zealand 6, Israel 2 |
| Canada | 42 of the 70 Canadian companies file with the SEC, and 2 are in the European store through a listing in Stockholm |
| Japan | All 151 Japanese companies are in EDINET's public list of filers; 5 of them also file with the SEC |

**How it was measured.**

| Source | Method |
|---|---|
| The SEC | EDGAR's index of every filing from October 2025 to December 2026: 7,854 companies filed a yearly report. A line held in US dollars was found by its ticker and checked by name. Every other line was matched by name, and every such match was read by eye: 7 were another company of a similar name and were taken out (E.ON against On Holding, Compass Group against Compass Inc), and 2 that the SEC spells differently were added. Three companies that registered in 2026 and have no yearly report of their own yet were counted as filers |
| EDINET | Its public list of 11,478 filers, by securities code. The code is the ticker Vanguard's file gave, which the old database holds |
| The European store | The list of all its 27,839 filings; the filer's identifier is the start of each filing's id |
| Lenders and insurers | 115 by the industry class in the saved EODHD payloads, 14 by EDINET's industry, and 23 by the company's name alone. Each of the 23 needs a source before its row is added |

Ten European and ten Japanese companies drawn at random agreed by name with their source.

**The author's watchlist.** 16 of its 22 names are in the fund. Citigroup is one of them and goes out with the banks. SK hynix, Paycom, Cirrus Logic, Paylocity, Realtek and Grupo México are not in the fund; the author added SK hynix only.

## Consequences

- **The universe shrinks from 11,473 companies to 1,078.**
- **Banks and insurers are not analysed at all.** No statements are collected for them, so a later screen for them would start from nothing. Citigroup, which the author follows, is among them.
- **The load changes after the EODHD code is removed.** The shared test fixtures and three integration tests of the EODHD parts are built on the two Vanguard sample funds; changing the funds earlier would mean rewriting tests for code that is about to go. The change is an adapter for iShares, the reader of the hand-kept list, and about 156 new rows in `excluded.csv`.
- **The `holding` table cannot be filled as it is.** It requires a trading country for every line, and iShares' filing does not give one: a line held in euros can trade in any euro country. The fund's scope, US or non-US, has no meaning for one world fund either. Both are settled with the data model.
- **The old database is still useful once.** It holds Vanguard's ticker and trading country for 1,216 of the securities, and an identifier for 101 of the 143 lines iShares files without one.
- **A missing identifier does not block a source.** The lines without one are US and Japanese, which are found by ticker and by securities code. The European lines, which are found by the identifier, have it in all but 5 cases.
- **The data model has to survive a quarterly move.** What was collected for a company must not be lost or fetched again when the pin changes.
- **The column of ADR 0031 is never built.** `company` gets no industry class.
- **`docs/universe.md` describes the Vanguard universe** until the load is changed.

## Not decided here

- Where a security's ticker and exchange come from, and what replaces the trading country and the fund's scope: the data model, step 3 of ADR 0038.
- How many years of statements are collected, and in what order: ADR 0040.
- How the German companies' tagged filings are reached.
- Where prices come from.

## Alternatives considered

| Alternative | Why not |
|---|---|
| A fund on the MSCI All Country World index | It adds the emerging markets, mostly ones whose filings are untagged documents in the local language. The count would roughly double and the reading work far more than that |
| Vanguard's funds on the FTSE Developed index | No single US-registered fund holds its large and mid-sized companies; it would take two or three funds and give a larger universe |
| iShares' own holdings file as the list | It shows the latest day only, so a load could not be repeated, and it names a security by ticker and name alone |
| Lenders and insurers in the universe, without statements | Proposed on 2026-12-06. The author chose to take them out: one rule for who is in |
| More securities added by hand | Paycom, Cirrus Logic and Paylocity would cost nothing at the SEC; Realtek and Grupo México have no source planned. The author added SK hynix only |
| Move the fund only when the author asks | Proposed on 2026-12-06. The author chose every quarter |
