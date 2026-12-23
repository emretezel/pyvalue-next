"""Tests for ``pyvalue.poc.filings``: the words a report prints for its lines.

Author: Emre Tezel
"""

from collections.abc import Callable
from datetime import date

from pyvalue.poc.filings import Report, label_of, statement_labels
from pyvalue.sources.sec import StatementKind

type PocReport = Callable[..., Report]

_YEAR: tuple[date, date] = (date(2025, 1, 1), date(2025, 12, 31))
_COST: str = "us-gaap:CostOfGoodsAndServicesSold"
_UPKEEP: str = "alph:OperationAndMaintenance"
_CAPEX: str = "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment"


def test_a_tag_is_called_what_the_report_prints_for_it(poc_report: PocReport) -> None:
    """The company's own words, and the tag's name where the report gives none."""
    report = poc_report(
        "10-K", date(2026, 2, 1), {_YEAR: {_COST: 240, _UPKEEP: 60}}, labels={_COST: "Fuel"}
    )

    assert label_of(report, _COST) == "Fuel"
    assert label_of(report, _UPKEEP) == "OperationAndMaintenance"


def test_a_statements_labels_are_those_of_its_own_lines(poc_report: PocReport) -> None:
    """The check reads what a company calls a line on its income statement (ADR 0105)."""
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: {_COST: 240, _UPKEEP: 60, _CAPEX: 20}},
        labels={_COST: "Fuel and purchased power", _UPKEEP: "Other operation and maintenance"},
    )

    assert statement_labels(report, StatementKind.INCOME) == {
        _COST: "Fuel and purchased power",
        _UPKEEP: "Other operation and maintenance",
    }
    # A line of another statement is not among them.
    assert statement_labels(report, StatementKind.CASH_FLOW) == {
        _CAPEX: "PaymentsToAcquirePropertyPlantAndEquipment"
    }
    assert statement_labels(report, StatementKind.BALANCE_SHEET) == {}
