"""What kind of company it is, and whether it is left out (ADR 0139, 0142).

Invested capital is debt plus equity less cash. For some kinds of business
that sum does not say how much capital the business uses, and the gates
that read it would judge the company by a number that means nothing. By
the author's decisions of 2026-12-25 and 2026-12-28 a lender or an insurer
is left out whole, and a company with a genuine business of its own stays,
also with a large lending arm or large stakes: its kind then says that those
gates mean little.

The agent decides, on a principle and not on a threshold: it says the kind
from a closed list, whether the company is left out, why, and a line of a
report as evidence. Code checks what can be checked: that the answer is
consistent with itself, and that the evidence is where the agent says.
Whether a company with an arm is a genuine maker is the agent's call, and
code holds no size and no rule against it (ADR 0142).

Negative or near-zero equity is not a kind (decision 4): code sees it from
the figures, and the gate's rule decides it when the gate is built.

Author: Emre Tezel
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from pyvalue.poc.agent.views import find_report
from pyvalue.poc.filings import CompanyFilings
from pyvalue.poc.mapping import tag_key
from pyvalue.poc.pages import PageError, Pages
from pyvalue.sources import SourceError


class Kind(StrEnum):
    """What kind of business a company is, as far as invested capital goes."""

    # Debt plus equity less cash says what capital the business uses.
    ORDINARY = "ordinary"
    # Borrowed money is its raw material: a bank, an insurer, a broker.
    LENDER_OR_INSURER = "lender_or_insurer"
    # A maker or seller whose lending arm's debt is in the company's debt.
    LENDING_ARM = "lending_arm"
    # It holds its customers' money inside its cash.
    CLIENT_MONEY_IN_CASH = "client_money_in_cash"
    # Much of its capital is stakes in other companies, whose income is not
    # in its operating profit.
    LARGE_STAKES = "large_stakes"


@dataclass(frozen=True, slots=True)
class PageQuote:
    """Some words of one line of a report's page.

    Attributes:
        filing: The filing number of the report.
        page: The page's name.
        line: The line of the page, from 1.
        words: Words the line prints.
    """

    filing: str
    page: str
    line: int
    words: str


@dataclass(frozen=True, slots=True)
class KindAnswer:
    """The agent's answer on the kind of a company.

    Attributes:
        kind: The kind.
        left_out: Whether the company is left out whole.
        reason: Why, in the agent's words.
        tag: A tagged line as evidence, as a tool showed it; empty for none.
        quote: A printed line as evidence; None for none.
    """

    kind: Kind
    left_out: bool
    reason: str
    tag: str = ""
    quote: PageQuote | None = None


def _plain(text: str) -> str:
    """Bring a text to small letters and single spaces, to find words in a line."""
    return " ".join(text.lower().split())


def _quote_refusal(filings: CompanyFilings, pages: Pages, quote: PageQuote) -> str | None:
    """Say why a quoted line is not taken as evidence; None where it stands as quoted."""
    report = find_report(filings, quote.filing)
    if report is None:
        return f"{filings.company.name} has no report with the filing number {quote.filing}"
    try:
        lines = pages.lines(report, quote.page)
    except (PageError, SourceError) as failure:
        return str(failure)
    if not 1 <= quote.line <= len(lines):
        return f"the page {quote.page} has no line {quote.line}; it has {len(lines)}"
    if not quote.words.strip() or _plain(quote.words) not in _plain(lines[quote.line - 1].text):
        return (
            f"line {quote.line} of {quote.page} does not print '{quote.words}'; it prints: "
            f"{lines[quote.line - 1].text[:200]}"
        )
    return None


def kind_refusals(filings: CompanyFilings, pages: Pages, answer: KindAnswer) -> tuple[str, ...]:
    """Say why an answer on the kind of a company is not kept; nothing where it is.

    Args:
        filings: The company and its reports.
        pages: The company's saved pages.
        answer: The answer.

    Returns:
        Each reason in words. An answer is kept where it gives a reason, is
        consistent with itself, and, for a company that is not ordinary,
        names evidence that is where it says: a tag a report states, or
        words a line of a page prints.
    """
    reasons: list[str] = []
    if not answer.reason.strip():
        reasons.append("the answer gives no reason")
    if answer.kind is Kind.ORDINARY and answer.left_out:
        reasons.append("an ordinary company is not left out; say which kind it is")
    if answer.kind is Kind.LENDER_OR_INSURER and not answer.left_out:
        reasons.append("a lender or an insurer is left out")
    if answer.kind is Kind.ORDINARY:
        return tuple(reasons)
    if not answer.tag.strip() and answer.quote is None:
        reasons.append("a company that is not ordinary needs evidence: a tag, or a printed line")
    if answer.tag.strip() and not _states(filings, answer.tag.strip()):
        reasons.append(f"no report states the tag {answer.tag}; write it as a tool showed it")
    if answer.quote is not None:
        refusal = _quote_refusal(filings, pages, answer.quote)
        if refusal is not None:
            reasons.append(refusal)
    return tuple(reasons)


def _states(filings: CompanyFilings, tag: str) -> bool:
    """Say whether a report of the company states a tag, for the whole company or a part."""
    key = tag_key(tag)
    return any(
        tag_key(fact.tag) == key
        for report in filings.reports
        for fact in report.printed.report.instance.facts
    )


def kinds_listed() -> Sequence[str]:
    """Return the kinds as a tool's form lists them."""
    return [kind.value for kind in Kind]
