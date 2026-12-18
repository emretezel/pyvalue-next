"""A company's saved pages, as the trial reads them: each read when first asked for (ADR 0070).

The pages a person reads are kept in a report's zip beside its tagged data
(ADR 0069). The load and the check never open them. Two things do: the
agent's tools that search and read a page (``agent.pages``), and the
acceptance of an answer that quotes a number from a page (``accept``), which
has to find the number where the answer says it is.

Both go through ``Pages``, which reads a page once and keeps its lines:
reading a web page takes a fraction of a second, a PDF up to a few.

Author: Emre Tezel
"""

from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import Report
from pyvalue.sources import PageNotReadableError
from pyvalue.sources.pages import PageLine
from pyvalue.sources.sec import SavedDocument, document_lines, report_documents, saved_documents


class PageError(PocError):
    """A page that was asked for is not there, or cannot be read.

    The words are for whoever named the page: they say which pages a report
    has. The agent's tools hand them to the model, and the acceptance of an
    answer gives them as the reason it is refused.
    """


class Pages:
    """A company's saved pages, each read when first asked for and kept.

    Nothing is read when it is made. A report made in memory, or saved
    without its pages, has none.
    """

    def __init__(self) -> None:
        """Start with nothing read."""
        self._documents: dict[str, tuple[SavedDocument, ...]] = {}
        self._lines: dict[tuple[str, str], tuple[PageLine, ...]] = {}

    def documents(self, report: Report) -> tuple[SavedDocument, ...]:
        """Return the pages saved for a report, the report itself first.

        Raises:
            SourceError: If the saved filing cannot be read.
        """
        filing = report.printed.report.filing
        if filing not in self._documents:
            self._documents[filing] = () if report.path is None else saved_documents(report.path)
        return self._documents[filing]

    def of_the_report(self, report: Report) -> tuple[SavedDocument, ...]:
        """Return the pages that are the report itself (``sources.sec.report_documents``)."""
        return report_documents(self.documents(report), report.printed.report.form)

    def lines(self, report: Report, page: str) -> tuple[PageLine, ...]:
        """Return one page of a report as lines.

        Raises:
            PageError: If the report has no page of that name, or the page
                is a PDF whose text cannot be read. The words say which
                pages there are.
            SourceError: If the saved filing cannot be read, or the page is
                not the one the download saved.
        """
        saved = report.printed.report
        known = {each.name for each in self.documents(report)}
        if report.path is None or page not in known:
            raise PageError(
                f"The report {saved.filing} has no saved page named '{page}'. "
                + self.listing(report)
            )
        key = (saved.filing, page)
        if key not in self._lines:
            try:
                self._lines[key] = document_lines(report.path, page)
            except PageNotReadableError:
                others = ", ".join(each.name for each in self.of_the_report(report))
                raise PageError(
                    f"The page {page} is a PDF whose text a program cannot read: its fonts "
                    f"carry no map of characters. The same report is saved as: {others}."
                ) from None
        return self._lines[key]

    def listing(self, report: Report) -> str:
        """Say which pages are saved for a report, each with what the SEC says it is."""
        documents = self.documents(report)
        if not documents:
            return f"No page is saved for the report {report.printed.report.filing}."
        the_report = {each.name for each in self.of_the_report(report)}
        return "Its saved pages: " + "; ".join(
            f"{each.name} ({_what(each, each.name in the_report)})" for each in documents
        )


def _what(document: SavedDocument, is_report: bool) -> str:
    """Say in a few words what a page is."""
    words = document.type or "not listed by the SEC"
    if document.description:
        words += f", {document.description}"
    if document.is_pdf:
        words += ", a PDF"
    return ("the report, " if is_report else "") + words
