# Sample tagged report

One small yearly report of a made-up company, Alpha Corp, in the shape of the files the SEC keeps for a tagged report: the data file the SEC extracts from the report (`alph-20251231_htm.xml`), the company's schema (`alph-20251231.xsd`), and three companion files, the presentation (`_pre.xml`), the calculation (`_cal.xml`) and the labels (`_lab.xml`). Every figure is made up. The tests of `pyvalue.sources.xbrl` read the files directly; the tests of `pyvalue.sources.sec.reading` pack them into a zip as the download would.

The data file holds one case of everything the reader has to tell apart:

| Case | In the sample |
|---|---|
| A vocabulary declared under an unusual prefix | The US vocabulary is declared as `gaap`; the reader writes `us-gaap` |
| The cover page | `dei:EntityCentralIndexKey` and `dei:DocumentType`; a registrant name for a subsidiary, under `dei:LegalEntityAxis`, which is not the company's |
| The company that reports | 0000001001, the identifier of every context; older reports name their filer only there |
| A line shown only split up | Cost of sales by product (400) and by service (200), with no total |
| A figure stated twice, equally | Revenue of 2025, twice at 1,000: kept once |
| A figure stated twice, differently | Liabilities at 3,000 and 3,100, both in millions: neither kept |
| A figure stated twice, more and less exactly | Cash in millions (100) and in thousands (100,123): the thousands kept |
| A figure tagged and left empty | Interest expense |
| An amount with a fraction | An option's exercise price of 54.64 dollars, rounded to 55 |
| Units that are not money or shares | Diluted earnings per share, in dollars per share; a tax rate, a pure number |
| An amount too large to store | Other assets of 10^20 |
| Two breakdowns of one figure | Class A shares of the cloud segment, in the scenario |
| A typed breakdown | Long-term debt of a tranche due in 2030 |
| A period that cannot be used | Goodwill "forever"; goodwill of a context that does not exist |
| The company's own tag | `alph:PurchaseOfEquipmentAndSoftware`, on the cash-flow statement |

The schema describes five sections: three statements, a parenthetical section and a note. The presentation file shows the cost of sales under its breakdown on the income statement, and the calculation file says that gross profit is revenue less cost of sales, and, in the calculation files' newer version, that cash is part of total assets.

The label file gives four lines the words the company prints: revenue is "Net sales", with a shorter label, a long explanation and a French label beside it; the cost-of-sales tag is labelled "Cost of equipment", the case of a label that says something else than its tag; gross profit has a label of its own for a total, which the presentation file asks for; and the company's own tag is shown with the reverse sign.
