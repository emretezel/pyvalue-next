"""Tests for ``pyvalue.poc2.kinds``: the kind of a company, and what code checks of the answer.

Author: Emre Tezel
"""

from dataclasses import replace
from pathlib import Path

from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.pages import Pages
from pyvalue.poc2.kinds import Kind, KindAnswer, PageQuote, kind_refusals, kinds_listed

COMMERCIAL_PAPER: str = "us-gaap:CommercialPaper"
PAGE: str = "alph-20251231.htm"


def _with_pages(filings: CompanyFilings, zip_path: Path) -> CompanyFilings:
    """Give the newest report the pages of the saved sample filing."""
    *older, newest = filings.reports
    return replace(filings, reports=(*older, replace(newest, path=zip_path)))


def _line_with(filings: CompanyFilings, pages: Pages, words: str) -> int:
    """Find the line of the sample page that prints some words."""
    lines = pages.lines(filings.reports[-1], PAGE)
    return next(line.number for line in lines if words in line.text)


def test_an_ordinary_company_needs_a_reason_and_no_evidence(poc2_alpha: CompanyFilings) -> None:
    """Nearly every company is one."""
    answer = KindAnswer(Kind.ORDINARY, False, "it makes and sells machines")

    assert kind_refusals(poc2_alpha, Pages(), answer) == ()
    assert kind_refusals(poc2_alpha, Pages(), replace(answer, reason=" ")) == (
        "the answer gives no reason",
    )


def test_an_answer_has_to_be_consistent_with_itself(poc2_alpha: CompanyFilings) -> None:
    """An ordinary company stays, and a lender is left out: the author's decision."""
    ordinary = KindAnswer(Kind.ORDINARY, True, "its equity is negative")
    lender = KindAnswer(Kind.LENDER_OR_INSURER, False, "a bank", COMMERCIAL_PAPER)

    assert kind_refusals(poc2_alpha, Pages(), ordinary) == (
        "an ordinary company is not left out; say which kind it is",
    )
    assert kind_refusals(poc2_alpha, Pages(), lender) == ("a lender or an insurer is left out",)


def test_a_company_that_is_not_ordinary_needs_evidence_that_is_where_it_says(
    poc2_alpha: CompanyFilings, saved_pages: Path
) -> None:
    """A tag a report states, or words a line of a page prints."""
    filings = _with_pages(poc2_alpha, saved_pages)
    pages = Pages()
    filing = filings.reports[-1].printed.report.filing
    line = _line_with(filings, pages, "Notes of the 2030 tranche")
    answer = KindAnswer(Kind.LENDING_ARM, True, "its arm lends to customers")

    by_tag = replace(answer, tag=COMMERCIAL_PAPER)
    by_quote = replace(answer, quote=PageQuote(filing, PAGE, line, "notes of the  2030 TRANCHE"))
    wrong_tag = replace(answer, tag="us-gaap:FinanceReceivables")
    wrong_words = replace(answer, quote=PageQuote(filing, PAGE, line, "Financing receivables"))
    wrong_line = replace(answer, quote=PageQuote(filing, PAGE, 9_999, "Notes"))
    wrong_filing = replace(answer, quote=PageQuote("0000000000-00-000000", PAGE, line, "Notes"))

    assert kind_refusals(filings, pages, answer) == (
        "a company that is not ordinary needs evidence: a tag, or a printed line",
    )
    assert kind_refusals(filings, pages, by_tag) == ()
    # Capitals and spaces are not held against a quote.
    assert kind_refusals(filings, pages, by_quote) == ()
    assert kind_refusals(filings, pages, wrong_tag) == (
        "no report states the tag us-gaap:FinanceReceivables; write it as a tool showed it",
    )
    (told,) = kind_refusals(filings, pages, wrong_words)
    assert told.startswith(f"line {line} of {PAGE} does not print 'Financing receivables'")
    (told,) = kind_refusals(filings, pages, wrong_line)
    assert told.startswith(f"the page {PAGE} has no line 9999; it has ")
    (told,) = kind_refusals(filings, pages, wrong_filing)
    assert told == "Alpha has no report with the filing number 0000000000-00-000000"


def test_the_kinds_are_a_closed_list() -> None:
    """Negative equity is not among them: the gate decides it (decision 4)."""
    assert kinds_listed() == [
        "ordinary",
        "lender_or_insurer",
        "lending_arm",
        "client_money_in_cash",
        "large_stakes",
    ]
