# The universe

What the universe holds on 2026-12-06, the day the load was changed to the iShares MSCI World ETF (ADR 0039, ADR 0044). The numbers are those of that day's load from the fund's filing of its holdings of 2026-08-31. This file is a record: no command writes it again.

The universe of the two Vanguard funds that came before it, 11,473 companies of every size, is described by this file as it stood in the repository's history at commit `fa7c73d`.

## In short

| What | Count |
|---|---|
| Companies | 1,078 |
| Securities | 1,089 |
| Companies with two share lines | 11 |
| Companies with a legal-entity identifier | 956 |
| Holding lines of the fund | 1,088 |
| Holding lines with a SEDOL | 618 |
| Holding lines with a CUSIP | 558 |
| Depositary receipts that stand for their company | 4 |
| Securities added by hand | 1 |

The universe holds companies only: large and mid-sized ones of the developed markets, without funds, property trusts, banks, insurers and other lenders.

## Where it comes from

| Topic | Fact |
|---|---|
| The fund | iShares MSCI World ETF (URTH), which follows the MSCI World index: 23 developed markets |
| The document | Its holdings filing at the SEC, form NPORT-P, number `0001004726-26-010092` |
| The day of the holdings | 2026-08-31 |
| What else is read | Nothing. iShares' own holdings file names a security by ticker and name alone and shows the latest day only (ADR 0039) |
| By hand | One company the fund does not hold, from `added.csv` |

What happened to the 1,301 lines of the filing:

| Lines | Count |
|---|---|
| Loaded: a share line that became a security | 1,088 |
| Kept out by a decision | 195 |
| Not loaded: a currency balance, which has no ISIN | 13 |
| Not loaded: a derivative | 5 |

No line was a second sighting of a security, no two lines disagreed about a legal-entity identifier, and no receipt stood beside its company's own share. So the load left no case for an agent.

## What is kept out

| Kind | Lines | How it is recognised |
|---|---|---|
| Property trusts | 39 | By legal form: OpenFIGI types the security `REIT` (ADR 0023). The rows were there before; the fund meets 39 of them |
| Banks | 81 | By business (ADR 0039) |
| Insurers | 63 | By business |
| Other lenders | 8 | By business: consumer finance, mortgage finance, leasing, and Poste Italiane |
| Not a company, or not a share | 4 | The fund's two cash funds, a contingent value right of Hologic, and the stapled units of HKT |

Where the evidence for the 152 banks, insurers and lenders comes from:

| Evidence | Companies |
|---|---|
| The industry class in the EODHD file saved in November 2026 | 114 |
| EDINET's own industry for the filer | 16 |
| A named public source: a supervisor's list, or the company's own report | 21 |
| The SEC's industry code | 1, Corebridge Financial |

The named sources are the ECB's list of supervised entities (seven Italian banks), the Bank of Israel's survey of the banking system (four banks), the Monetary Authority of Singapore's directory (three banks), the Hong Kong Monetary Authority's register (one bank), IVASS's list of supervised insurers (Generali, Unipol), and for AIA, Harel, Phoenix and Poste Italiane what the row itself says. Three of those four rest on a search result rather than on the page itself; each row says so.

Border cases, as decided on 2026-12-06 (ADR 0044):

| Company | Decision |
|---|---|
| Willis Towers Watson | In. An insurance broker that the saved class called an insurer |
| Bank of New York Mellon | Out, as its saved class says. State Street and Northern Trust, the other two custody banks, stay in by theirs |
| Corebridge Financial | Out. A life insurer that the saved class called diversified financial services |
| Phoenix Financial, Poste Italiane | Out. Each earns a large part outside lending and insurance; the rows say so |

Financial companies that stay, by the list of ADR 0031: asset managers and custody banks, investment banks and brokers, exchanges and financial data, payment processors, insurance brokers, and holding companies.

## Securities by the currency the fund holds them in

| Currency | Holding lines | With a SEDOL |
|---|---|---|
| US dollar | 474 | 4 |
| Euro | 173 | 173 |
| Japanese yen | 151 | 151 |
| Canadian dollar | 70 | 70 |
| Pound sterling | 53 | 53 |
| Swedish krona | 37 | 37 |
| Australian dollar | 35 | 35 |
| Swiss franc | 34 | 34 |
| Hong Kong dollar | 18 | 18 |
| Danish krone | 13 | 13 |
| Norwegian krone | 10 | 10 |
| Singapore dollar | 8 | 8 |
| Israeli shekel | 7 | 7 |
| New Zealand dollar | 5 | 5 |
| **All** | **1,088** | **618** |

Every line that is not held in US dollars carries a SEDOL, which names the share on one market. A line in US dollars carries its CUSIP instead. Four dollar lines carry a SEDOL: Jardine Matheson and Hongkong Land, which trade in Singapore in US dollars, and Compass Group and InterContinental Hotels Group, whose SEDOL is that of their London line although the filing gives the dollar as their currency.

No country is stored (ADR 0044). The first two letters of an ISIN say where the security was numbered:

| ISIN begins with | Securities |
|---|---|
| US | 428 |
| JP | 151 |
| CA | 71 |
| GB | 55 |
| DE | 45 |
| FR | 43 |
| CH | 39 |
| SE | 37 |
| AU | 35 |
| NL | 30 |
| IE | 19 |
| ES | 15 |
| DK | 13 |
| FI, HK, IT, KY | 11 each |
| NO | 10 |
| BE, SG | 9 each |
| IL | 8 |
| NZ | 6 |
| JE, LU | 5 each |
| BM | 4 |
| PT | 3 |
| AT | 2 |
| AN, KR, LR | 1 each |

## Lines that are not plain common shares

iShares files 1,082 of the loaded lines as common shares, preference shares among them: its filing does not tell the two apart. The other six are in its own category:

| Company | Label | What it is |
|---|---|---|
| Sea | `ADR` | A New York receipt; the company's only line |
| Futu Holdings | `ADR` | A New York receipt; the company's only line |
| Teva Pharmaceutical Industries | `ADR` | A New York receipt; the company's only line in the fund. Its ordinary share is listed in Tel Aviv |
| Octave Intelligence | `DEPOSITORY RECEIPT` | A Swedish receipt; the company's only line |
| Transurban Group | `UNITS` | Stapled units of an operating business |
| APA Group | `UNITS` | Stapled units of an operating business |

Each receipt stands for its company. None is paired with an ordinary share: which line of a company is priced is decided with prices (ADR 0044).

## Companies with two share lines

A.P. Møller-Mærsk, Alphabet, Atlas Copco, Lindt & Sprüngli, Epiroc, Fox, HEICO, Henkel, Industrivärden, Roche and Schindler. Each is one company with two securities.

## Added by hand

| Company | Security | Why |
|---|---|---|
| SK hynix Inc | `KR7000660001` | A company the author follows. MSCI counts Korea as an emerging market, so the fund does not hold it (ADR 0039) |

It has a company and a security and no holding line.

## Legal-entity identifiers

956 of the 1,078 companies carry one, as the fund filed it. The 122 without are mostly US (57) and Japanese (30) companies, which are found at their regulator by ticker and by securities code, not by the identifier (ADR 0041).

## Age of the data

The holdings are those of 2026-08-31. The fund files four times a year, about eight weeks after the end of February, May, August and November. Its filing of the holdings of 2026-11-30 is expected in late January 2027, and the universe moves to it then, by the steps in `docs/operations.md`.

## Reproducing the numbers

```bash
pyvalue db migrate
pyvalue universe load
```

On a new database the two commands give the counts above; the load prints them. Nothing is downloaded when the filing is already under `data/sources/sec/funds/`. The tables by currency and by ISIN come from `holding` and `instrument`.
