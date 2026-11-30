"""End to end: from the sample filings to the statement tables and their report.

The commands run one after the other in a temporary folder: ``db migrate``,
``universe load``, ``symbols load``, ``listings fill`` and then
``fundamentals load`` (ADR 0029, ADR 0030, ADR 0034). The payloads are the
samples of ``tests/fixtures/eodhd_fundamentals``, saved where the download
keeps them; each company has one or two planted defects and one shape of
interim rows, and
``expected/findings.csv`` is the report they give, byte for byte.

A last test passes a few rows of the corrections file to the load (ADR 0036)
and follows them into the counts and the report.

No request leaves the test: the load never reaches the network.

Author: Emre Tezel
"""

import csv
import shutil
from datetime import date
from pathlib import Path

import pytest

from pyvalue.cli import main
from pyvalue.db import Database
from pyvalue.fundamentals.checks import Check
from pyvalue.fundamentals.corrections import Action, Correction
from pyvalue.fundamentals.load import load_statements
from pyvalue.fundamentals.saved_payloads import pack, payload_file
from pyvalue.providers.statements import Figure, Statement
from pyvalue.universe import FUNDS

pytestmark = pytest.mark.integration

# What the command prints after the database line, for the sample data.
_PRINTED: list[str] = [
    "Payloads folder: data/eodhd/fundamentals",
    "Companies with a listing at EODHD: 5",
    "  With statements stored: 4",
    "Reporting periods: 27",
    "  Fiscal year ends: 14",
    "  Interim dates: 13",
    "Statements of fiscal years:",
    "  Income statements: 13",
    "  Cash-flow statements: 13",
    "  Balance sheets: 13",
    "Interim statements:",
    "  Income statements: 14",
    "  Cash-flow statements: 11",
    "  Balance sheets: 13",
    "Findings: 28",
    "  Left out: 7",
    "    off_chain: 1",
    "    length_not_proven: 2",
    "    currencies_differ: 2",
    "    scale_outlier: 1",
    "    interim_dates_irregular: 1",
    "  A figure left empty: 1",
    "    impossible_negative: 1",
    "  Stored with a warning: 12",
    "    zero_interest_with_debt: 2",
    "    gross_profit_mismatch: 1",
    "    sub_unit_label: 3",
    "    stale_payload: 1",
    "    other_isin: 1",
    "    payloads_disagree: 2",
    "    no_payload: 1",
    "    interim_does_not_add_up: 1",
    "  Changed by a rule: 8",
    "    short_term_debt_beside_deferred_revenue: 1",
    "    first_year_twelve_months: 6",
    "    half_year_and_year: 1",
    "  Corrected: 0",
    "The findings are listed in data/fundamentals/findings.csv",
]


@pytest.fixture
def workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    nport_samples: Path,
    vanguard_samples: Path,
    listings_samples: Path,
    fundamentals_samples: Path,
) -> Path:
    """Return a temporary working folder after the listing fill and the download.

    The filings, Vanguard's files and the symbol lists are where the commands
    look for them, the four commands before the load have run, and each
    sample payload is saved under the name the download gives it. The sample
    payloads are made up, so the shipped corrections file, which is about
    real companies, is not read: the load gets no corrections.
    """
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("pyvalue.fundamentals.load.packaged_corrections", tuple)
    data = tmp_path / "data"
    for folder in ("sec", "vanguard", "eodhd"):
        (data / folder).mkdir(parents=True)
    for fund in FUNDS:
        shutil.copyfile(nport_samples / f"{fund.code}.xml", data / "sec" / fund.filing_file_name)
        shutil.copyfile(
            vanguard_samples / f"{fund.code}.json", data / "vanguard" / f"{fund.code}.json"
        )
    for sample in sorted(listings_samples.glob("symbols_*.json")):
        shutil.copyfile(sample, data / "eodhd" / sample.name)
    for sample in sorted(fundamentals_samples.glob("*.json")):
        code, symbol = sample.stem.split("_", 1)
        saved = data / "eodhd" / "fundamentals" / payload_file(code, symbol)
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_bytes(pack(sample.read_bytes()))
    for command in (["db", "migrate"], ["universe", "load"], ["symbols", "load"]):
        assert main(command) == 0
    assert main(["listings", "fill"]) == 0
    return tmp_path


def test_the_sample_payloads_give_the_expected_tables_and_report(
    workspace: Path, fundamentals_samples: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Every planted defect is found once, and the counts say what was stored."""
    capsys.readouterr()

    assert main(["fundamentals", "load"]) == 0

    report = workspace / "data" / "fundamentals" / "findings.csv"
    expected = fundamentals_samples / "expected" / "findings.csv"
    assert report.read_text(encoding="utf-8") == expected.read_text(encoding="utf-8")
    printed = capsys.readouterr().out.splitlines()
    assert printed[1:] == _PRINTED


def test_a_second_load_gives_the_same_report_and_the_same_counts(
    workspace: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Reproducible: the tables are replaced, not added to."""
    report = workspace / "data" / "fundamentals" / "findings.csv"
    assert main(["fundamentals", "load"]) == 0
    first = report.read_bytes()
    printed = capsys.readouterr().out

    assert main(["fundamentals", "load"]) == 0

    assert report.read_bytes() == first
    assert capsys.readouterr().out == printed


def test_the_load_never_changes_a_saved_payload(workspace: Path) -> None:
    """The payloads are the only copy outside a subscription (ADR 0028)."""
    payloads = workspace / "data" / "eodhd" / "fundamentals"
    before = {path: path.read_bytes() for path in payloads.rglob("*.json.gz")}

    assert main(["fundamentals", "load"]) == 0

    assert {path: path.read_bytes() for path in payloads.rglob("*.json.gz")} == before


def _correction(
    isin: str,
    statement: Statement,
    day: str,
    months: int | None,
    action: Action,
    figure: Figure | None = None,
    value: int | None = None,
    replaces: int | None = None,
) -> Correction:
    """Return a row of the corrections file, as step 3 would write it."""
    return Correction(
        isin=isin,
        statement=statement,
        period_end=date.fromisoformat(day),
        months=months,
        action=action,
        figure=figure,
        value=value,
        replaces=replaces,
        company="Sample",
        decided_on=date(2026, 12, 28),
        decided_by="agent",
        evidence="the annual report",
    )


def test_the_corrections_reach_the_tables_and_each_ends_in_one_line_of_the_report(
    workspace: Path,
) -> None:
    """A figure set, two rows kept, and two rows that cannot be applied (ADR 0036)."""
    corrections = [
        # BETA's depreciation written negative: the report prints it positive.
        _correction(
            "US00000B0013",
            Statement.CASH_FLOW,
            "2024-12-31",
            12,
            Action.SET,
            Figure.DEPRECIATION_AMORTIZATION,
            40_000_000,
            -40_000_000,
        ),
        # DELTA's 2024 balance sheet, off in scale: the report confirms it.
        _correction("GB00000D0016", Statement.BALANCE_SHEET, "2024-12-31", None, Action.KEEP),
        # THETA's oldest year: the report shows twelve months.
        _correction("DE00000T0019", Statement.INCOME, "2020-12-31", 12, Action.KEEP),
        # ALPHA's preferred share: the company is read from its common share.
        _correction(
            "US00000A0022",
            Statement.INCOME,
            "2025-12-31",
            12,
            Action.SET,
            Figure.REVENUE,
            1_250_000_000,
            1_300_000_000,
        ),
        # A security with no listing, such as one no fund holds any more.
        _correction("US0378331005", Statement.INCOME, "2024-12-31", 12, Action.KEEP),
    ]

    outcome = load_statements(Database(Path("data/pyvalue.db")), corrections=corrections)

    # One more fiscal-year income statement and balance sheet are stored.
    assert dict(outcome.fiscal_year_rows) == {
        Statement.INCOME: 14,
        Statement.CASH_FLOW: 13,
        Statement.BALANCE_SHEET: 14,
    }
    assert outcome.findings[Check.CORRECTED] == 3
    assert outcome.findings[Check.CORRECTION_NOT_APPLIED] == 2
    assert outcome.findings[Check.LENGTH_NOT_PROVEN] == 1
    assert Check.SCALE_OUTLIER not in outcome.findings
    assert Check.IMPOSSIBLE_NEGATIVE not in outcome.findings
    with outcome.report.open(encoding="utf-8", newline="") as handle:
        lines = [
            (row["isin"], row["provider_symbol"], row["check"], row["detail"])
            for row in csv.DictReader(handle)
            if row["check"] in ("corrected", "correction_not_applied")
        ]
    assert lines == [
        (
            "DE00000T0019",
            "THT",
            "corrected",
            "the row is kept although no fiscal year ends 350 to 380 days before it "
            "(agent, 2026-12-28)",
        ),
        (
            "GB00000D0016",
            "DLT",
            "corrected",
            "the row is kept although total_assets 1280000 between 1250000000 the year before "
            "and 1310000000 the year after (agent, 2026-12-28)",
        ),
        (
            "US00000A0022",
            "ALPH-PA",
            "correction_not_applied",
            "the company's statements are read from the payload of US00000A0014; the set "
            "(agent, 2026-12-28) is not applied",
        ),
        (
            "US00000B0013",
            "BETA",
            "corrected",
            "-40000000 set to 40000000 (agent, 2026-12-28)",
        ),
        (
            "US0378331005",
            "",
            "correction_not_applied",
            "no payload of this security is read; the keep (agent, 2026-12-28) is not applied",
        ),
    ]
