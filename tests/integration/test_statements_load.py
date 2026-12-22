"""The statements load end to end: saved reports into documents, facts and figures (ADR 0055).

Alpha Corp's yearly report of 2025 (``tests/fixtures/xbrl``) and an amended
one filed a month later that restates its revenue, or types its income tax
with the reverse sign (ADR 0059). The reports are read and written as the
load does; the lists the download keeps are not needed for this, so the
companies and their filings are given as ``saved_at_sec`` would give them.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from pyvalue.db import ConstraintError, Database
from pyvalue.db.connection import connect
from pyvalue.sources.sec import (
    Filing,
    FoundBy,
    SavedAtSec,
    SavedCompany,
    SavedFiling,
    read_saved_report,
)
from pyvalue.statements.decisions.mapping import CompanyMapping, Direction, Kind, MappingRow
from pyvalue.statements.figures import Figure
from pyvalue.statements.load import run as run_module
from pyvalue.statements.load.company import CompanyReports, CompanyRows, load_company
from pyvalue.statements.load.result import Finding, FindingKind, LoadCounts
from pyvalue.statements.load.run import Job, ReadOutcome, write_statements
from pyvalue.statements.output import write_findings
from pyvalue.statements.pipeline import _jobs

pytestmark = pytest.mark.integration

type SaveSample = Callable[[Path, str, date, str, Mapping[bytes, bytes]], Path]

_ALPHA: str = "0000001001"
_M: int = 1_000_000

# Made-up ISINs of the two companies. The load reads neither: a saved company
# carries them for whoever asks whether it is a US company (ADR 0091).
_ISIN: str = "US00000A0000"
_BETA_ISIN: str = "US00000B0000"


def _row(tag: str, figure: Figure) -> MappingRow:
    """A standard row of the mapping file."""
    return MappingRow(
        tag,
        figure,
        Kind.STATES,
        1,
        1,
        Direction.SAME,
        None,
        None,
        None,
        "",
        date(2026, 12, 7),
        "test",
    )


_MAPPING: tuple[MappingRow, ...] = (
    _row("us-gaap:Revenues", Figure.REVENUE),
    _row("us-gaap:CostOfGoodsAndServicesSold", Figure.COST_OF_REVENUE),
    _row("us-gaap:GrossProfit", Figure.GROSS_PROFIT),
    _row("us-gaap:Assets", Figure.TOTAL_ASSETS),
    _row("us-gaap:CashAndCashEquivalentsAtCarryingValue", Figure.CASH),
    _row("dei:EntityCommonStockSharesOutstanding", Figure.SHARES_OUTSTANDING_COVER),
)


@pytest.fixture
def alpha(database: Database) -> int:
    """Return the id of Alpha Corp, the one company of a made-up universe."""
    with database.unit_of_work() as work:
        return work.companies.add("Alpha Corp", None).company_id


def _saved(
    tmp_path: Path,
    save_sample: SaveSample,
    alpha: int,
    original: Mapping[bytes, bytes],
    amendment: Mapping[bytes, bytes],
) -> SavedAtSec:
    """Alpha's yearly report and its amendment of a month later, each the sample with changes."""
    folder = tmp_path / "sources" / "sec" / "filings" / _ALPHA
    reports = [
        ("10-K", date(2026, 2, 20), "0001001001-26-000001", original),
        ("10-K/A", date(2026, 3, 20), "0001001001-26-000002", amendment),
    ]
    filings = tuple(
        SavedFiling(
            Filing(_ALPHA, "ALPHA CORP", form, filed_on, accession),
            save_sample(folder, form, filed_on, accession, change),
            (_ALPHA,),
        )
        for form, filed_on, accession, change in reports
    )
    return SavedAtSec(
        companies=(
            SavedCompany(alpha, ((_ALPHA, FoundBy.TICKER),), "Alpha Corp", frozenset({_ISIN})),
        ),
        filings=filings,
    )


@pytest.fixture
def saved(tmp_path: Path, save_sample: SaveSample, alpha: int) -> SavedAtSec:
    """Alpha's yearly report, and the amendment that restates its revenue of 2025 by 10%."""
    restated = {b">1000000000</gaap:Revenues>": b">1100000000</gaap:Revenues>"}
    return _saved(tmp_path, save_sample, alpha, {}, restated)


def _load(
    database: Database,
    saved: SavedAtSec,
    alpha: int,
    mapping: tuple[MappingRow, ...] = _MAPPING,
) -> tuple[LoadCounts, list[Finding]]:
    """Run the writing of the load, as the pipeline does with one process."""
    jobs = [Job(alpha, filing) for filing in saved.filings]
    outcomes: list[ReadOutcome] = [read_saved_report(job.filing.path) for job in jobs]
    return write_statements(database, saved, {alpha: "Alpha Corp"}, jobs, iter(outcomes), mapping)


type Value = str | int | None


def _dump(database: Database) -> list[tuple[Value, ...]]:
    """Every row of the tables the load fills, in a fixed order."""
    connection = connect(database.path)
    try:
        rows: list[tuple[Value, ...]] = []
        for table in (
            "source",
            "company_source",
            "document",
            "reported_fact",
            "fiscal_year",
            "statement_figure",
            "share_count",
            "figure_source",
        ):
            rows.extend((table, *row) for row in connection.execute(f"SELECT * FROM {table}"))
        return sorted(rows, key=repr)
    finally:
        connection.close()


def _query(database: Database, sql: str) -> list[tuple[Value, ...]]:
    """Read rows back."""
    connection = connect(database.path)
    try:
        return [tuple(row) for row in connection.execute(sql)]
    finally:
        connection.close()


def test_the_newer_report_wins_and_every_figure_is_traced(
    database: Database, saved: SavedAtSec, alpha: int
) -> None:
    """Revenue of 2025 is the amendment's; cost of sales the sum of its two parts."""
    counts, findings = _load(database, saved, alpha)

    assert _query(
        database,
        "SELECT figure, first_day, last_day, amount, found_as FROM statement_figure "
        "ORDER BY figure, last_day",
    ) == [
        ("cash", None, "2025-12-31", 100_123_000, "stated"),
        ("cost_of_revenue", "2025-01-01", "2025-12-31", 600 * _M, "sum_of_parts"),
        ("gross_profit", "2025-01-01", "2025-12-31", 400 * _M, "stated"),
        ("revenue", "2024-01-01", "2024-12-31", 900 * _M, "stated"),
        ("revenue", "2025-01-01", "2025-12-31", 1100 * _M, "stated"),
        ("total_assets", None, "2025-12-31", 5000 * _M, "stated"),
    ]
    # Every figure rests on facts of the newest report: the amendment.
    assert _query(
        database,
        "SELECT DISTINCT d.source_document_id FROM figure_source s "
        "JOIN reported_fact f USING (fact_id) JOIN document d USING (document_id)",
    ) == [("0001001001-26-000002",)]
    assert _query(
        database, "SELECT count(*) FROM figure_source WHERE figure = 'cost_of_revenue'"
    ) == [(2,)]
    assert _query(database, "SELECT first_day, last_day FROM fiscal_year ORDER BY 1") == [
        ("2024-01-01", "2024-12-31"),
        ("2025-01-01", "2025-12-31"),
    ]
    assert _query(database, "SELECT figure, last_day, shares FROM share_count") == [
        ("shares_outstanding_cover", "2026-02-01", 2_500_000_000)
    ]
    assert _query(
        database, "SELECT amount FROM fiscal_year_figure WHERE figure = 'revenue' ORDER BY 1"
    ) == [(900 * _M,), (1100 * _M,)]

    # 1,100 against 1,000 first: restated by 10%. Gross profit stays 400,
    # stated by the amendment too, so revenue less cost no longer gives it.
    restated = [each for each in findings if each.kind is FindingKind.RESTATED]
    assert [(each.figure, each.amount, each.other) for each in restated] == [
        ("revenue", 1100 * _M, 1000 * _M)
    ]
    kinds = {finding.kind for finding in findings}
    assert FindingKind.GROSS_PROFIT_MISMATCH in kinds
    assert FindingKind.SHORT_HISTORY in kinds
    assert (counts.reports, counts.documents, counts.facts) == (2, 2, 20)


def test_a_second_run_writes_the_same_tables_and_the_same_findings_file(
    database: Database, saved: SavedAtSec, alpha: int, tmp_path: Path
) -> None:
    """ADR 0055: the load reads the files every time, and gives the same result."""
    _, first = _load(database, saved, alpha)
    tables = _dump(database)
    file = write_findings(tmp_path / "one", first).read_bytes()

    _, second = _load(database, saved, alpha)

    assert _dump(database) == tables
    assert write_findings(tmp_path / "two", second).read_bytes() == file


def test_a_report_two_companies_file_together_is_read_for_the_one_it_names(
    database: Database, tmp_path: Path, save_sample: SaveSample, alpha: int
) -> None:
    """Rio Tinto's case: saved under both numbers, read once, for the filer the cover names."""
    with database.unit_of_work() as work:
        beta = work.companies.add("Beta Plc", None).company_id
    path = save_sample(tmp_path, "20-F", date(2026, 2, 20), "0001001001-26-000001", {})
    filing = SavedFiling(
        Filing(_ALPHA, "ALPHA CORP", "20-F", date(2026, 2, 20), "0001001001-26-000001"),
        path,
        (_ALPHA, "0000001002"),
    )
    saved = SavedAtSec(
        companies=(
            SavedCompany(alpha, ((_ALPHA, FoundBy.TICKER),), "Alpha Corp", frozenset({_ISIN})),
            SavedCompany(
                beta, (("0000001002", FoundBy.TICKER),), "Beta Plc", frozenset({_BETA_ISIN})
            ),
        ),
        filings=(filing,),
    )

    jobs, findings = _jobs(saved, {alpha: "Alpha Corp", beta: "Beta Plc"})

    assert [(job.company_id, job.filing.filing.accession) for job in jobs] == [
        (alpha, "0001001001-26-000001")
    ]
    assert findings == []
    # Beta has no year: the load reports it.
    _, written = write_statements(
        database,
        saved,
        {alpha: "Alpha Corp", beta: "Beta Plc"},
        jobs,
        iter([read_saved_report(path)]),
        _MAPPING,
    )
    short = [each for each in written if each.kind is FindingKind.SHORT_HISTORY]
    assert sorted((each.company, each.amount) for each in short) == [
        ("Alpha Corp", 2),
        ("Beta Plc", 0),
    ]


def test_nothing_is_written_when_the_schema_refuses_a_row(
    database: Database, saved: SavedAtSec, alpha: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One run, all or nothing (ADR 0055, rule 24): a refused row leaves the tables as they were."""
    _load(database, saved, alpha)
    before = _dump(database)
    real = load_company

    def twice(
        company: CompanyReports, mapping: CompanyMapping, first_document: int, first_fact: int
    ) -> CompanyRows:
        # Every document twice: the second is refused, as a fault would be.
        rows = real(company, mapping, first_document, first_fact)
        return replace(rows, documents=rows.documents + rows.documents)

    monkeypatch.setattr(run_module, "load_company", twice)

    with pytest.raises(ConstraintError, match="document"):
        _load(database, saved, alpha)
    assert _dump(database) == before


# The sample's revenue of 2024, after which a test adds lines to the data file.
_REVENUE_2024: bytes = (
    b'<gaap:Revenues contextRef="FY2024" unitRef="U_USD" decimals="-6">900000000</gaap:Revenues>'
)

_PROFIT_MAPPING: tuple[MappingRow, ...] = (
    *_MAPPING,
    _row(
        "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        Figure.PRETAX_INCOME,
    ),
    _row("us-gaap:IncomeTaxExpenseBenefit", Figure.INCOME_TAX),
    _row("us-gaap:ProfitLoss", Figure.NET_INCOME),
)


def _with_profit(tax_sign: int, *, net_income: bool = True) -> Mapping[bytes, bytes]:
    """The sample with pretax income, income tax and net income of 2025 and 2024, in millions.

    Pretax income of 300 and 200, tax of 60 and 40, net income of 240 and
    160; the tax typed with the given sign, and net income left out on
    request.
    """
    lines = [
        (
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
            300,
            200,
        ),
        ("IncomeTaxExpenseBenefit", tax_sign * 60, tax_sign * 40),
    ]
    if net_income:
        lines.append(("ProfitLoss", 240, 160))
    added = "".join(
        f'<gaap:{tag} contextRef="{context}" unitRef="U_USD" decimals="-6">'
        f"{amount * _M}</gaap:{tag}>"
        for tag, this_year, last_year in lines
        for context, amount in (("FY2025", this_year), ("FY2024", last_year))
    )
    return {_REVENUE_2024: _REVENUE_2024 + added.encode()}


def _income_tax(database: Database) -> list[tuple[Value, ...]]:
    """The stored rows of income tax."""
    return _query(
        database,
        "SELECT last_day, amount, found_as FROM statement_figure "
        "WHERE figure = 'income_tax' ORDER BY last_day",
    )


def test_a_newer_report_that_types_a_sign_reversed_does_not_win_with_it(
    database: Database, tmp_path: Path, save_sample: SaveSample, alpha: int
) -> None:
    """ADR 0059: 300 less -60 is not 240 in either column of the amendment, so its tax is turned."""
    saved = _saved(tmp_path, save_sample, alpha, _with_profit(1), _with_profit(-1))

    _, findings = _load(database, saved, alpha, _PROFIT_MAPPING)

    assert _income_tax(database) == [
        ("2024-12-31", 40 * _M, "sign_corrected"),
        ("2025-12-31", 60 * _M, "sign_corrected"),
    ]
    # The fact is kept as the amendment typed it, and the figure rests on it.
    assert _query(
        database,
        "SELECT f.value FROM figure_source s JOIN reported_fact f USING (fact_id) "
        "WHERE s.figure = 'income_tax' ORDER BY s.last_day",
    ) == [(-40 * _M,), (-60 * _M,)]
    kinds = {finding.kind for finding in findings if finding.figure == "income_tax"}
    assert kinds == set()


def test_a_reversed_sign_that_nothing_settles_is_reported_and_the_newer_report_wins(
    database: Database, tmp_path: Path, save_sample: SaveSample, alpha: int
) -> None:
    """Without net income the amendment's columns say nothing: the load reports the two signs."""
    amendment = _with_profit(-1, net_income=False)
    saved = _saved(tmp_path, save_sample, alpha, _with_profit(1), amendment)

    _, findings = _load(database, saved, alpha, _PROFIT_MAPPING)

    assert _income_tax(database) == [
        ("2024-12-31", -40 * _M, "stated"),
        ("2025-12-31", -60 * _M, "stated"),
    ]
    about_tax = [
        (finding.kind, finding.last_day, finding.amount, finding.other)
        for finding in findings
        if finding.figure == "income_tax"
    ]
    assert about_tax == [
        (FindingKind.SIGN_DIFFERS, date(2024, 12, 31), -40 * _M, 40 * _M),
        (FindingKind.SIGN_DIFFERS, date(2025, 12, 31), -60 * _M, 60 * _M),
    ]
