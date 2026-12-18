# Sample pages

The pages of one made-up filing of Alpha Corp, in the shape of the pages the SEC keeps beside a report's tagged data (ADR 0046, ADR 0069). Every figure is made up. The tests of `pyvalue.sources.pages` read the pages directly; the tests of `pyvalue.sources.sec.documents` and of the agent's page tools pack them into a zip as the download would (ADR 0070).

| File | What it is | The cases it holds |
|---|---|---|
| `alph-20251231.htm` | The report, tagged inside the page as reports filed since about 2020 are | A hidden head with three contexts: the whole company, the product part, and two members at once, one of them a value (the 2030 tranche). The US vocabulary declared as `gaap`, which a reader writes `us-gaap`. A statement as a table: a currency sign, a bracket and a percent sign in cells of their own; a column of 2024 without tags; a label in two elements. An amount tagged in running text. A title, a style and the script tag the SEC's site adds, none of which a reader sees |
| `annual-report-2015.htm` | An annual report of the kind filed as exhibit 13 before pages were tagged | Markup of the old kind: capitals, end tags left out, a non-breaking space for an indent, a dash written as a number. A table inside a table. No tag anywhere |
| `0001001001-26-000001-index-headers.html` | The SEC's page of the filing's documents | Five documents: the report, exhibit 13, a certification without a description, a PDF filed as a second copy of the report, and the data file, which is no page. A name with `&` |

The PDF of the filing is not a file here: a test builds one of a few lines, so that what it says can be read in the test.
