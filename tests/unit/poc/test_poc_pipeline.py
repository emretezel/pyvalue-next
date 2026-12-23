"""Tests for ``pyvalue.poc.pipeline``, ``filings`` and ``output``: the check from saved files.

The saved report is the sample of ``tests/fixtures/xbrl``, packed into a zip
under Alpha Corp's number as the download packs one.

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from pyvalue.poc.answer_key import KeyRow, Period
from pyvalue.poc.companies import Company
from pyvalue.poc.errors import PocError
from pyvalue.poc.filings import CompanyFilings, Report, read_filings, saved_reports
from pyvalue.poc.load import load
from pyvalue.poc.mapping import PlainMapping
from pyvalue.poc.output import check_lines, rests_on, write_check, write_check_lines
from pyvalue.poc.overrides import ROWS_FILE, AgentRow, RowKind, StoredRow, write_rows
from pyvalue.poc.page_amounts import (
    AMOUNTS_FILE,
    PageAmount,
    PrintedNumber,
    Scale,
    StoredAmount,
    write_amounts,
)
from pyvalue.poc.pipeline import check_companies, checked, score_companies
from pyvalue.statements.figures import Figure

type SaveSample = Callable[[Path, str, date, str, Mapping[bytes, bytes]], Path]
type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_ALPHA = Company("Alpha", "0000001001")
_REVENUE: str = "us-gaap:Revenues"

# One known answer about Alpha, for a score that has to read the company.
_ALPHA_KEY = KeyRow(
    _ALPHA.name,
    _ALPHA.number,
    Figure.REVENUE,
    Period.FISCAL_YEAR,
    None,
    date(2025, 12, 31),
    1_000_000_000,
    "",
    "",
    "",
)


def _saved(tmp_path: Path, save_sample: SaveSample) -> Path:
    """Save two reports of Alpha, and one of a form the trial does not read."""
    sources = tmp_path / "sources"
    folder = sources / "sec" / "filings" / _ALPHA.number
    save_sample(folder, "10-K", date(2026, 2, 20), "0001001001-26-000003", {})
    save_sample(folder, "10-K/A", date(2026, 3, 1), "0001001001-26-000001", {})
    save_sample(folder, "20-F", date(2026, 3, 5), "0001001001-26-000009", {})
    return sources


def test_a_companys_reports_are_read_from_its_folder_the_oldest_first(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """By the day each was filed, whatever the files are called; another form is left out."""
    progress: list[tuple[int, int]] = []

    filings = read_filings(
        _saved(tmp_path, save_sample), _ALPHA, lambda done, of: progress.append((done, of))
    )

    assert [each.printed.report.form for each in filings.reports] == ["10-K", "10-K/A"]
    assert filings.left_out == 1
    assert progress == [(1, 3), (2, 3), (3, 3)]
    # The trial's view of a report: its amounts by tag and period.
    facts = filings.reports[0].facts
    assert facts[(_REVENUE, date(2025, 1, 1), date(2025, 12, 31))].value == 1_000_000_000


def _moved(tmp_path: Path, save_sample: SaveSample) -> tuple[Path, Company]:
    """Save the reports of a company that moved from a former number to Alpha's.

    One report under the former number alone, one that both numbers filed
    together, and one under the new number alone.
    """
    sources = tmp_path / "sources"
    former = "0000000901"
    before = sources / "sec" / "filings" / former
    after = sources / "sec" / "filings" / _ALPHA.number
    save_sample(before, "10-K", date(2025, 2, 20), "0001001001-25-000001", {})
    save_sample(before, "10-K", date(2026, 2, 20), "0001001001-26-000003", {})
    save_sample(after, "10-K", date(2026, 2, 20), "0001001001-26-000003", {})
    save_sample(after, "10-K/A", date(2026, 3, 1), "0001001001-26-000004", {})
    return sources, Company(_ALPHA.name, _ALPHA.number, (former,))


def test_a_company_that_changed_its_number_is_read_under_its_former_number_too(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """ADR 0090: its older reports are its own, and a filing under both numbers is read once."""
    sources, moved = _moved(tmp_path, save_sample)
    progress: list[tuple[int, int]] = []

    filings = read_filings(sources, moved, lambda done, of: progress.append((done, of)))

    assert [each.printed.report.filing for each in filings.reports] == [
        "0001001001-25-000001",
        "0001001001-26-000003",
        "0001001001-26-000004",
    ]
    # Three filings, not four: the one under both numbers is counted once.
    assert progress == [(1, 3), (2, 3), (3, 3)]
    # The one both numbers filed is read from the folder of the number that
    # names the company.
    assert [path.parent.name for path in saved_reports(sources, moved)] == [
        "0000000901",
        _ALPHA.number,
        _ALPHA.number,
    ]
    # Without its former number the company is half of itself, as before.
    assert len(read_filings(sources, _ALPHA).reports) == 2


def test_the_check_counts_the_reports_under_every_number_of_a_company(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """ADR 0090: the check reads what the agent's run reads."""
    sources, moved = _moved(tmp_path, save_sample)

    assert check_companies(sources, tmp_path / "poc", companies=[moved]).reports == 3


def test_a_company_with_reports_only_under_its_former_number_is_read(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """Nothing is saved under the new number yet: that is no company without reports."""
    sources = tmp_path / "sources"
    save_sample(
        sources / "sec" / "filings" / "0000000901",
        "10-K",
        date(2026, 2, 20),
        "0001001001-26-000003",
        {},
    )
    moved = Company(_ALPHA.name, _ALPHA.number, ("0000000901",))

    assert check_companies(sources, tmp_path / "poc", companies=[moved]).reports == 1


def test_the_check_writes_its_four_files_and_the_same_bytes_again(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """Deterministic: nothing is asked of anybody, and two runs agree."""
    sources = _saved(tmp_path, save_sample)
    out = tmp_path / "poc"

    first = check_companies(sources, out, companies=[_ALPHA])
    written = {path.name: path.read_bytes() for path in sorted(out.iterdir())}
    second = check_companies(sources, out, companies=[_ALPHA])

    assert sorted(written) == ["figures.csv", "problems.csv", "scorecard.csv", "years.csv"]
    assert first.agent_rows == 0
    assert {path.name: path.read_bytes() for path in sorted(out.iterdir())} == written
    assert first.reports == second.reports == 2
    assert first.rows > 0
    assert first.gates_ready[1] == 13
    assert written["years.csv"].splitlines()[0] == (
        b"company,number,figure,period,last_day,amount,currency,rows,tags,filing"
    )
    # A gate says which inputs it reads from the newest fiscal year (ADR 0092).
    assert written["scorecard.csv"].splitlines()[0] == (
        b"company,number,gate,ready,why,from_fiscal_year"
    )
    # Revenue of the sample's year, from the newer of the two reports.
    assert (
        b"Alpha,0000001001,revenue,fiscal_year,2025-12-31,1000000000,USD,1,"
        b"us-gaap:Revenues,0001001001-26-000001"
    ) in written["years.csv"].splitlines()


def test_the_checks_counts_are_those_of_its_files(tmp_path: Path, save_sample: SaveSample) -> None:
    """What the command prints once at the end."""
    out = tmp_path / "poc"

    outcome = check_companies(_saved(tmp_path, save_sample), out, companies=[_ALPHA])

    problems = (out / "problems.csv").read_text(encoding="utf-8").splitlines()[1:]
    asked = [line for line in problems if ",yes," in line]
    assert sum(outcome.problems.values()) == len(asked)
    assert outcome.not_asked == len(problems) - len(asked)
    assert outcome.cases == len({line.split(",")[2] for line in asked})
    assert outcome.files.problems == out / "problems.csv"


def test_a_company_with_nothing_saved_stops_the_check(tmp_path: Path) -> None:
    """The message says what to run first."""
    with pytest.raises(PocError, match="no report of Alpha is saved"):
        check_companies(tmp_path, tmp_path / "poc", companies=[_ALPHA])


def test_the_agents_rows_reach_the_load_and_the_check(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """A row "not printed" for revenue leaves the company without it."""
    sources = _saved(tmp_path, save_sample)
    out = tmp_path / "poc"
    stored = StoredRow(
        _ALPHA.name,
        _ALPHA.number,
        AgentRow(Figure.REVENUE, RowKind.NOT_PRINTED),
        "0000001001-revenue",
        "author",
        date(2026, 12, 17),
        "",
        "",
        "a test",
    )

    given = check_companies(sources, out, companies=[_ALPHA], rows=[stored])
    # The file of the trial's folder is read where no rows are given.
    write_rows(out / ROWS_FILE, [stored, replace(stored, number="0000009999")])
    from_file = check_companies(sources, out, companies=[_ALPHA])

    assert Figure.REVENUE not in given.companies[0].loaded.rows
    assert Figure.REVENUE not in from_file.companies[0].loaded.rows
    # A row of a company the check was not run on is not counted.
    assert (given.agent_rows, from_file.agent_rows) == (1, 1)


def test_one_function_loads_and_checks_a_company_in_memory(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """The starting state, the agent's trying of a row and the acceptance are this call."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)}))

    done = checked(filings, poc_mapping)

    assert done.filings is filings
    assert done.loaded == load(filings, poc_mapping)
    assert {state.gate.key for state in done.gates} >= {"gross_margin", "leverage"}
    assert all(not state.ready for state in done.gates)


def test_an_amount_names_its_tags_and_the_newest_report_it_rests_on(
    tmp_path: Path, poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A year of four quarters rests on four reports; the newest is the yearly one."""
    filings = poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)}))
    done = checked(filings, poc_mapping)
    amount = done.loaded.in_year(Figure.REVENUE, done.loaded.closed[0])
    assert amount is not None

    tags, filing = rests_on(done, amount.rows)

    assert tags == _REVENUE
    assert filing == filings.reports[-1].printed.report.filing
    # The files are written for any company the check was run on.
    files = write_check(tmp_path, [done])
    assert files.figures.read_text(encoding="utf-8").count("\n") == 1 + 4


def test_the_files_of_several_companies_are_the_same_from_their_lines_in_any_order(
    tmp_path: Path, poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """A run keeps a company's lines and lets its reports go (ADR 0089).

    The lines of the figures, the years and the problems are sorted over all
    companies; the scorecard keeps the order the companies are given in.
    """
    alpha = checked(poc_filings(poc_year(2025, {_REVENUE: (100, 210, 300, 420)})), poc_mapping)
    beta = replace(alpha, filings=replace(alpha.filings, company=Company("Beta", "0000002002")))
    lines = [check_lines(alpha), check_lines(beta)]

    whole = write_check(tmp_path / "whole", [alpha, beta])
    forward = write_check_lines(tmp_path / "forward", lines)
    backward = write_check_lines(tmp_path / "backward", lines[::-1])

    for name in ("figures", "years", "problems", "scorecard"):
        assert getattr(forward, name).read_bytes() == getattr(whole, name).read_bytes()
    for name in ("figures", "years", "problems"):
        assert getattr(backward, name).read_bytes() == getattr(whole, name).read_bytes()
    first_gates = [line.split(",")[0] for line in backward.scorecard.read_text().splitlines()[1:]]
    assert first_gates[0] == "Beta" and first_gates[-1] == "Alpha"
    assert {line[1] for line in lines[1].figures} == {"0000002002"}


def test_the_agents_page_amounts_reach_the_load_and_the_files(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """ADR 0070: an amount read from a page is applied as a row is, from its own file."""
    sources = _saved(tmp_path, save_sample)
    out = tmp_path / "poc"
    # The sample report tags its interest expense and leaves it empty.
    stored = StoredAmount(
        _ALPHA.name,
        _ALPHA.number,
        PageAmount(
            Figure.INTEREST_EXPENSE,
            "0001001001-26-000003",
            date(2025, 1, 1),
            date(2025, 12, 31),
            (PrintedNumber("alph-20251231.htm", 8, "(25)", -1),),
            Scale.MILLIONS,
        ),
        "0000001001-interest_expense",
        "author",
        date(2026, 12, 18),
        "a test",
    )

    without = check_companies(sources, out, companies=[_ALPHA])
    given = check_companies(sources, out, companies=[_ALPHA], amounts=[stored])
    # The file of the trial's folder is read where no amounts are given.
    write_amounts(out / AMOUNTS_FILE, [stored, replace(stored, number="0000009999")])
    from_file = check_companies(sources, out, companies=[_ALPHA])
    scored = score_companies(sources, out, companies=[_ALPHA], key=[_ALPHA_KEY])

    assert Figure.INTEREST_EXPENSE not in without.companies[0].loaded.rows
    for outcome in (given, from_file):
        (row,) = outcome.companies[0].loaded.rows[Figure.INTEREST_EXPENSE]
        assert row.value == 25_000_000
    # An amount of a company the check was not run on is not counted.
    assert (without.page_amounts, given.page_amounts, from_file.page_amounts) == (0, 1, 1)
    assert scored.page_amounts == 1
    # The files name the page and the line where they name a tag.
    figures = from_file.files.figures.read_text(encoding="utf-8")
    assert (
        "interest_expense,2025-01-01,2025-12-31,25000000,USD,stated,page:alph-20251231.htm#8,"
        in (figures)
    )


def test_a_score_reads_only_the_companies_the_key_has_an_answer_for(
    tmp_path: Path, save_sample: SaveSample
) -> None:
    """ADR 0077: the key is about a few companies, and the others are not read for it."""
    sources = _saved(tmp_path, save_sample)
    out = tmp_path / "poc"
    # Nothing is saved for Beta: reading it would stop the run.
    beta = Company("Beta", "0000002002")
    row = StoredRow(
        beta.name,
        beta.number,
        AgentRow(Figure.REVENUE, RowKind.NOT_PRINTED),
        "0000002002-revenue",
        "author",
        date(2026, 12, 20),
        "",
        "",
        "a test",
    )
    write_rows(out / ROWS_FILE, [row])

    scored = score_companies(sources, out, companies=[_ALPHA, beta], key=[_ALPHA_KEY])
    nothing = score_companies(sources, out, companies=[_ALPHA, beta], key=[])

    assert [each.row.number for each in scored.scored] == [_ALPHA.number]
    # A row of a company that was not held against the key is not counted.
    assert scored.agent_rows == 0
    assert nothing.scored == ()
