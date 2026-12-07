# ADR 0047: One package downloads, and the top level holds only what two packages share

- Status: Accepted. Built on 2026-12-07 in four commits: `59e672a` (one package downloads, and the three tests), `8cb1877` (the decisions readers), `fd8044a` (the fund's filing) and `fe57dbe` (the load). Checked the same day: a database built from nothing has the same rows, output and report files before and after; the download fetches nothing new and writes the same two reports; the built package ships the same data files. ADR 0055 adds two arrows on 2026-12-07 (the statements package calls the database and the sources; the command line calls the statements package) and groups `pyvalue.db` by layer when the new tables arrive.
- Date: 2026-12-07
- Changes no decision of an earlier record. It moves modules. Earlier records name some of them by their old place and are left as they are; the table under **Where each module went** says where to find them.
- Differs from ADR 0038 in one point: that record listed `pyvalue.http` and `pyvalue.saved_file` among the shared modules that stay at the top level. They move into `pyvalue.sources`.
- Adds one arrow to the picture of the components: the universe load calls the sources package.

## Decision

On 2026-12-07 the author asked for a review of the package structure ("Is it logical, most elegant. I see many files directly under src/pyvalue"), read what it found, and decided:

| # | Decision | The author's words |
|---|---|---|
| 1 | The package is put in order as the review recommended | "Happy with your recommendation." |
| 2 | The structure is looked at again whenever a module is added and at every refactoring, and that rule is written into `CLAUDE.md` | "Remember the golden rule to always reevaluate the package structure as we add new modules and do re-factorings. This should in Claude.md." |

From the plan the author approved the same day:

| # | Decision |
|---|---|
| 3 | One package downloads. Everything that makes a request or saves a downloaded file is in `pyvalue.sources`. The universe load asks it for the fund's filing |
| 4 | A module sits directly under `src/pyvalue/` only while two or more packages need it. The settings module is the one exception |
| 5 | `pyvalue.universe` gets three sub-packages: the fund's filing, the decisions, the load |
| 6 | A decisions reader sits beside the file it reads, under the same name |
| 7 | Three tests hold the structure in place |
| 8 | No behaviour changes: the same commands, the same output, the same files under `data/` |

## What the review found

Measured on commit `8faf6e2`.

| Finding | Evidence |
|---|---|
| Three of the eight modules at the top level had users in one package only | `saved_file.py`: `sources` alone. `http.py`: `sec_site.py` and `sources/openfigi.py`. `sec_site.py`: one wrapper in `universe`, one in `sources` |
| The SEC was known in three places | `sec_site.py`, `universe/sec.py` and `sources/sec/source.py`. The last two wrapped the first, and each defined the same `Fetch` type |
| "Save whole or not at all" was written twice | `saved_file.py`, and a copy inside `universe/sec.py` |
| The folder of the downloads was spelled out twice | `sources/store.py`, which calls itself the one place that knows the layout, and `universe/pipeline.py` for `data/sources/sec/funds` |
| A filing's address at the SEC was built twice | `sources/sec/folder.py`, and by hand in `universe/funds.py` |
| `universe/` was a flat list that hid three groups | 17 modules: five about the fund's filing, five decision readers, the load and its helpers |
| The decision readers had three styles of name, and none matched its file | `additions.py` read `added.csv`, `lei_decisions.py` read `lei.csv`, `ordinary_shares.py` read `ordinary_share.csv` |
| One module held several jobs | `universe/load.py`: 1,053 lines, nearly three times the next largest. Its own description names three parts |

What was in order and stays as it is: `db/` (one module per table, one door, held by tests), `sources/sec/` (eight modules, one job each), `statements/` and `cli/`.

## The rules

| Rule | What it means |
|---|---|
| One package downloads | Only `pyvalue.sources` makes a request, and only its `http.py` imports the network libraries. A component that needs a downloaded file asks `pyvalue.sources` for it |
| One place knows where a download is kept | `sources/store.py`: the folder layout under `data/sources/`, and the save that leaves a file whole or absent |
| One module knows the SEC's site | `sources/sec/source.py`: the host, the fetch with the contact string, the pace. The contact string is sent from there and from nowhere else |
| The top level is for what is shared | A module sits directly under `src/pyvalue/` only while two or more packages need it, directly or through another module of the top level. `config.py` is the exception: settings are read where a command starts. When code is removed, each shared module is checked again |
| A reader sits beside its file | `decisions/lei.csv` and `decisions/lei.py`. The same in every package that has decisions |
| A group gets a package | When a folder's modules fall into groups, each group becomes a sub-package, and the folder keeps what joins them |
| Packages call each other along fixed arrows | The command line calls the universe load, the sources and the database. The universe load calls the sources and the database. The sources call the database. Nothing calls back, and `pyvalue.db` and `pyvalue.statements` call no other package. A new arrow is a decision, made by changing the test that lists them |
| No `utils`, no `common` | A crowded folder is answered by finding the owner of each module |

### The three tests

They are in `tests/unit/test_architecture_rules.py`, beside the ones that hold the database rules.

| Test | What it stops |
|---|---|
| Only `sources/http.py` imports `urllib.request` or `http.client` | A second place that makes requests |
| Every module at the top level is needed by two or more packages, `config.py` excepted | A shared module left at the top after its other users were deleted |
| Every import between packages follows an arrow of the list | A dependency that points the wrong way, and a circle |

## Where each module went

| Before | After |
|---|---|
| `pyvalue.http` | `pyvalue.sources.http` |
| `pyvalue.saved_file` | Part of `pyvalue.sources.store` |
| `pyvalue.sec_site` | Part of `pyvalue.sources.sec.source` |
| `pyvalue.sources.identifier_decisions` | `pyvalue.sources.decisions.identifier` |
| `pyvalue.universe.sec`, and the check `read_pinned_filing` of `pyvalue.universe.funds` | `pyvalue.universe.filing.pinned` |
| `pyvalue.universe.nport`, `.holdings`, `.ishares` | `pyvalue.universe.filing.nport`, `.holdings`, `.ishares` |
| `pyvalue.universe.additions` | `pyvalue.universe.decisions.added` |
| `pyvalue.universe.exclusions` | `pyvalue.universe.decisions.excluded` |
| `pyvalue.universe.lei_decisions` | `pyvalue.universe.decisions.lei` |
| `pyvalue.universe.name_decisions` | `pyvalue.universe.decisions.name` |
| `pyvalue.universe.ordinary_shares` | `pyvalue.universe.decisions.ordinary_share` |
| `pyvalue.universe.load` (one module) | `pyvalue.universe.load` (a package): `result`, `sorting`, `placing`, `recording`, `run` |
| `pyvalue.universe.receipts` | `pyvalue.universe.load.receipts` |

Unchanged: `pyvalue.errors`, `pyvalue.config`, `pyvalue.identifiers`, `pyvalue.csv_file`, `pyvalue.decision_file`, `pyvalue.universe.funds` (now definitions only), `pyvalue.universe.pipeline`, `pyvalue.universe.output`, and everything in `pyvalue.db`, `pyvalue.cli`, `pyvalue.statements` and `pyvalue.sources.sec` but `source.py`.

The parts of the load follow its own description: sorting decides for each line whether it is loaded and as what, and needs no database; placing finds or adds the company and the instrument; recording writes the fund and its lines as filed; `run` joins them in one unit of work; `result` is what a load reports.

## How it came about

Each step was reasonable when it was taken. No step looked at the whole tree.

| When | What happened |
|---|---|
| 2026-11-26 and 27 | `http.py`, `csv_file.py`, `decision_file.py` and `saved_file.py` were lifted to the top level (commits `26b61f9`, `680b15d`, `1614943`). Four packages used them then: the universe load, and the listings, providers and fundamentals code of the first design |
| 2026-12-06 | The EODHD code was removed, three of those four packages with it (ADR 0038). Nobody asked who still used the shared modules |
| 2026-12-06 | The download of the yearly reports was built (commit `0e84103`). It and the universe load both asked the SEC. The one call was lifted to the top level as `sec_site.py`, the smallest change, and the universe load kept its own download. Which package owns downloading was not asked |
| 2026-11-20 to 2026-12-06 | `universe/` grew from 10 modules to 17, and 14 commits each added a rule to `load.py`. No single step looked like the moment to split |

The rule that should have caught it was in `CLAUDE.md` as two general sentences, with no moment at which it applied. It now names its moments and its questions (commit `6ba3e13`), and three tests check what a test can check.

## Why

- **A fact in two places goes wrong in one of them.** The folder of the downloads, the SEC's address, the way a file is saved whole: each is now written once.
- **The contact string names a person.** One module that sends it is easier to keep right than a function at the top level that any package may call.
- **A structure that mirrors the data is easy to find one's way in.** `data/sources/` holds everything downloaded, and `pyvalue.sources` holds everything that downloads.
- **Every further source would have copied the pattern it found.** Three more are planned (ADR 0041).
- **A rule in words did not hold.** A test fails on the day the rule is broken, also when nobody is thinking of it.

## Consequences

- **The universe load depends on the sources package.** The sources package reads the universe from the database and never calls the load, so there is no circle.
- **The shared download and save no longer take the error to raise.** They raise the sources' error. A download of the fund's filing that fails is therefore reported as a `SourceError`, where it was a `FilingError`. The line a person reads is the same. "This is not the pinned filing" stays a `FilingError`.
- **"The host has no such document" is told apart for every host.** Before, a caller had to ask for it, and the one for OpenFIGI did not. Such an answer from OpenFIGI would now not be tried again. Its service has one address, so the case is not expected.
- **The fund's filing is checked before it is written**, from the bytes that arrived. The copy of the temporary-file logic in the universe load is gone. When what arrives is not the pinned filing, not even the folder is made.
- **`pyvalue.universe.funds` is definitions only**, and depends on nothing. It is the file a person edits each quarter.
- **Earlier records name old paths.** They are records and stay as written.
- **A new arrow between packages needs a change of the test that lists them.** That is the point: it is a decision, not a side effect.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Leave the top level as it is | Eight modules there is not many. But three had no reason to be there, and their place hid the duplicated knowledge beside them |
| A `common` or `utils` package for the shared modules | The same modules one level down, under a name that says nothing about any of them |
| Move `sec_site.py` and `saved_file.py`, keep `http.py` at the top | Every user of `http.py` is in `sources`, and the rule "one package downloads" needs the one module that makes requests inside it |
| Keep the universe load free of the sources package, with its own download | That freedom is what produced the two wrappers, the second save and the second folder name |
| Let the sources package download the fund's filing by itself, knowing what a fund is | The sources package would then depend on the universe load, which depends on it |
| Move the fund's filing into the store's layout for a filing, `filings/<filer>/<filing>` | A change of a folder under `data/`, which this record does not make (ADR 0045 named `funds/`) |
| Split `load.py` by size | Its own description names its three parts; the split follows them |
| Rules in words only, without the tests | That is what there was |

## Not decided here

- **The same name for the same role across packages.** The run a command calls is `pipeline.py` in the universe load and `download.py` in the SEC's package; the files a run writes come from `output.py` and `report.py`. Making them alike renames public names, so it is settled with the interface the second source brings (ADR 0038).
- **`pyvalue.db`.** Flat, one module per table. It is looked at again when the five tables of ADR 0041 arrive.
- **A single door into `pyvalue.sources`,** as `pyvalue.db` has one. With the second source.
