# Sample holdings filing

One small file in the shape of an SEC N-PORT filing as iShares files it, for the tests of the universe load. Its series id and its holdings date are those of the pinned filing of the fund of ADR 0039, so the load accepts it. Every company, identifier and amount is made up. The ISINs, the legal-entity identifiers and the SEDOLs carry correct check digits.

The file is named by the fund's code, `URTH.xml`. A test copies it into a temporary folder under the name the load expects.

It holds the lines of the two sample filings it replaced: lines 1 to 7 came from one, lines 8 to 31 from the other. So one filing carries a security twice here and there, which no real filing of one fund does. Those lines are kept so that the rules for a security that is met again stay tested from the file to the database.

## What the lines carry besides the security

| Field | In the sample |
|---|---|
| The "other" identifier, labelled `Internal` | On every line, as in a real iShares filing. A made-up SEDOL on each share line that is not held in US dollars; nine characters on a dollar line, where iShares repeats the CUSIP; the filer's own code on a line that has no ISIN |
| Line 31 | A dollar line that carries a SEDOL, as four real lines do |
| Line 24 | Spells the label `INTERNAL`, as four real lines do. The reader does not read the label |
| Line 6, a future | Names the security it is written on further down, with a SEDOL of its own. That identifier is not the line's |
| Line 28, a currency balance | Gives `N/A` in place of an ISIN, as iShares does |
| The country and the issuer type | On every line, as real ones have them. The reader reads neither (ADR 0022, ADR 0044) |
| The CUSIP | Nine zeros on every line, a placeholder the reader takes for none |

## What each line is there for

| Line | Issuer | What it exercises | Outcome |
|---|---|---|---|
| 1 | ALPHA CORP | A company with a legal-entity identifier | Company 1, instrument 1 |
| 2 | ALPHA CORP | A second security with the same identifier | Joined to company 1 by identifier |
| 3 | BETA INC | A company without an identifier | Company 2 |
| 4 | Beta  Inc | The same name in other case and spacing | Joined to company 2 by name |
| 5 | GAMMA THERAPEUTICS INC | No ISIN | Not loaded: no valid ISIN |
| 6 | CHICAGO MERCANTILE EXCHANGE | A derivative | Not loaded: debt or derivative |
| 7 | SAMPLE CASH MANAGEMENT FUND | Cash, no ISIN | Not loaded: no valid ISIN |
| 8 | DELTA PLC | A company with an identifier | Company 3 |
| 9 | EPSILON SA | No identifier yet | Company 4 |
| 10 | ZETA LTD | A receipt by its title ("ADR"); the company's own share is line 11 | Not loaded: company already loaded |
| 11 | ZETA LTD | The company's own share | Company 5 |
| 12 | ETA HOLDINGS LTD | A receipt by its title; the company has no other line | Company 13, loaded after the ordinary lines |
| 13 | SAMPLE TREASURY | Debt with an ISIN | Not loaded: debt or derivative |
| 14 | SAMPLE BANK NA | A currency derivative | Not loaded: debt or derivative |
| 15 | THETA AG | A company whose identifier line 21 contradicts | Company 6 |
| 16 | IOTA KK | No identifier; line 22 supplies one that is taken | Company 7 |
| 17 | LAMBDA BHD | No identifier | Company 8 |
| 18 | Delta plc | A known ISIN with the same identifier and another spelling | Nothing |
| 19 | Epsilon S.A. | A known ISIN that brings the missing identifier | Identifier filled in on company 4 |
| 20 | Epsilon SA | A name that now belongs only to a company with an identifier | Company 9, a second "Epsilon" |
| 21 | Theta AG | A known ISIN with another identifier | Case for the agent: `different_lei` |
| 22 | Iota KK | A known ISIN with an identifier company 3 already has | Case for the agent: `lei_belongs_to_another_company` |
| 23 | Kappa Co Ltd | A receipt by label (`GDR`); same identifier as line 24 | Not loaded: company already loaded |
| 24 | Kappa Co Ltd | The company's own share | Company 10 |
| 25 | Lambda Bhd | A receipt by label; same name as company 8, no identifier | Not loaded: company already loaded |
| 26 | Mu Property Trust | Units in the conditional category | Company 11 |
| 27 | Nu Corp | Rights in the conditional category | Company 12 |
| 28 | U.S. Dollar | A currency balance, no ISIN | Not loaded: no valid ISIN |
| 29 | Zeta Ltd | The ISIN of line 10, here labelled `ADR` | Not loaded: company already loaded |
| 30 | Xi Corp | An ISIN with a wrong check digit | Not loaded: no valid ISIN |
| 31 | Omicron Ltd | A receipt by label only; the company has no other line | Company 14 |

In total: 31 lines, 14 companies, 16 instruments, 11 lines not loaded, 2 cases for the agent. 20 lines are recorded in `holding`: the 31 less the 7 that are debt, derivatives or without a valid ISIN, and less the 4 receipts that were not loaded (lines 10, 23, 25 and 29). 15 of the 20 carry a SEDOL; lines 1 to 4 and 12 are dollar lines without one. The expected output files are in `expected/`.

The adapter's guard looks at the 12 lines in a share category that are not held in US dollars (lines 8, 9, 11, 15 to 22 and 24). All 12 carry a SEDOL.

## Sample decisions

`decisions/lei.csv` holds two decisions on legal-entity identifiers (ADR 0010) that settle the two cases above. Tests pass it to the load explicitly; the load's own decisions file matches nothing here.

| Security | Decided identifier | Effect |
|---|---|---|
| `DE00000T0019` (Theta AG) | The one line 21 files | Company 6 carries it instead of the one line 15 files |
| `JP300000I006` (Iota KK) | An identifier neither line files | Company 7, which had none, carries it |

With these decisions the load reports no case.

`decisions/name.csv` holds one decision on a company name (ADR 0012). The sample filing carries no vendor placeholder, so the sample decision does the next closest thing: it takes the spelling the second line files.

| Security | Decided name | Effect |
|---|---|---|
| `JP300000I006` (Iota KK) | "Iota KK", as line 22 files it | Company 7 is called "Iota KK" instead of "IOTA KK", the spelling line 16 files |

The two spellings compare as equal, so the decision changes no join.

`decisions/excluded.csv` keeps one security out of the universe (ADR 0013).

| Security | Why | Effect |
|---|---|---|
| `US00000H0017` (Eta Holdings Ltd, line 12) | Made up: a receipt whose ordinary share is listed at home | The line is not loaded and is listed with the reason `excluded_by_decision`. Eta Holdings has no other line, so the company is not loaded: 13 companies and 15 instruments, and Omicron Ltd becomes company 13 |

A database that was loaded before the exclusion existed is refused; a rebuilt one is right.

`decisions/ordinary_share.csv` reads one receipt as its ordinary share (ADR 0015).

| Receipt | Ordinary share | Effect |
|---|---|---|
| `US00000O0018` (Omicron Ltd, line 31) | `SG00000O0017`, made up | The line is loaded as an ordinary line under the ordinary share's ISIN. Still 14 companies and 16 instruments, but Omicron is now company 13 with instrument 15, ahead of Eta Holdings, whose only line is still a receipt. One receipt fewer is recognised |

A database that already holds the receipt is refused, as for an exclusion.

`decisions/added.csv` adds one security that no line of the filing names (ADR 0039, ADR 0044).

| Security | Company | Effect |
|---|---|---|
| `KR70000P0005` | Pi Semiconductor Inc, with a legal-entity identifier of its own | Placed after every line of the fund: company 15 and instrument 17. It gets no row in `holding` and is not counted as left over |

Unlike the four files above, the load's own `added.csv` acts whatever the filing holds. So a test that runs the load on this sample passes its own list, this one or an empty one.
