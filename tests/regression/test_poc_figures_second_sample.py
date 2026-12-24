"""Figures that the second round of samples found wrong with nothing asking (2026-12-24).

After the checks of ADR 0104 to 0109, a random sample of the run on every US
company and the two figures left over from the first list still held four
kinds of wrong figure. Each test here is one of them, with the company it
was found at and its amounts made small:

- **Sempra, debt at the end of 2025.** 35,021 million on the debt lines, and
  8,155 more inside the liabilities of a business held for sale (ADR 0110).
- **Edwards Lifesciences, non-operating income of 2020.** Printed in the
  segment note and tagged for the reconciling items alone, so no amount
  where newer years have one (ADR 0111).
- **Honeywell, the twelve months to September 2026.** The old company's year
  plus the change of the company left after a spin-off, beside a balance
  sheet without the business that left (ADR 0112).
- **EQT, debt at the end of 2018.** Long-term debt from a note's total, past
  three lines of the balance sheet, one of which the note leaves out
  (ADR 0113).

Author: Emre Tezel
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import date

import pytest

from pyvalue.poc.accept import try_rows
from pyvalue.poc.cases import Case, cases
from pyvalue.poc.checks import ProblemKind
from pyvalue.poc.filings import CompanyFilings, Report
from pyvalue.poc.mapping import PlainMapping, Reading, Term
from pyvalue.poc.overrides import AgentRow, RowKind
from pyvalue.poc.pipeline import checked
from pyvalue.statements.figures import Figure

type PocReport = Callable[..., Report]
type PocYear = Callable[..., list[Report]]
type PocFilings = Callable[[Sequence[Report]], CompanyFilings]

_M: int = 1_000_000
_DAY: date = date(2025, 12, 31)
_YEAR: tuple[date, date] = (date(2025, 1, 1), _DAY)

_REVENUE: str = "us-gaap:Revenues"
_NONOPERATING: str = "us-gaap:NonoperatingIncomeExpense"
_SHORT_DEBT: str = "us-gaap:DebtCurrent"
_LONG_DEBT: str = "us-gaap:LongTermDebtNoncurrent"

# Alpha's year and its balance sheet, as its yearly report prints them.
_FLOWS: Mapping[str, int] = {
    _REVENUE: 400,
    "us-gaap:CostOfRevenue": 240,
    "us-gaap:GrossProfit": 160,
    "us-gaap:OperatingIncomeLoss": 80,
    "us-gaap:InterestExpense": 8,
    "us-gaap:PretaxIncome": 72,
    "us-gaap:IncomeTaxExpenseBenefit": 16,
    "us-gaap:ProfitLoss": 56,
    "us-gaap:NetCashProvidedByUsedInOperatingActivities": 60,
    "us-gaap:Depreciation": 12,
    "us-gaap:AmortizationOfIntangibleAssets": 4,
    "us-gaap:PaymentsToAcquirePropertyPlantAndEquipment": 20,
    "us-gaap:IncreaseDecreaseInOperatingCapital": 8,
}
_BALANCE: Mapping[str, int] = {
    "us-gaap:Assets": 1000,
    "us-gaap:AssetsCurrent": 300,
    "us-gaap:CashAndCashEquivalentsAtCarryingValue": 100,
    "us-gaap:LiabilitiesAndStockholdersEquity": 1000,
    "us-gaap:LiabilitiesCurrent": 150,
    _SHORT_DEBT: 50,
    _LONG_DEBT: 200,
    "us-gaap:StockholdersEquity": 500,
}


def _to_date(amounts: Mapping[str, int]) -> dict[str, tuple[int, int, int, int]]:
    """A year's amounts as its four reports print them to date."""
    return {tag: (each // 4, each // 2, each * 3 // 4, each) for tag, each in amounts.items()}


def _case(filings: CompanyFilings, mapping: PlainMapping, figure: Figure) -> Case:
    """The case of one figure, as the check raises it."""
    found = cases(filings.company, checked(filings, mapping).problems)
    return next(case for case in found if case.figure is figure)


def _millions(filings: CompanyFilings, mapping: PlainMapping, rows: Sequence[AgentRow]) -> int:
    """Alpha's total debt on the last day of 2025 with some rows, in millions."""
    amount = checked(filings, mapping, rows).loaded.on_day(Figure.TOTAL_DEBT, _DAY)
    assert amount is not None
    return amount.value // _M


# --- Sempra: borrowings inside liabilities held for sale (ADR 0110) -----------------------------

_HELD: str = "us-gaap:LiabilitiesOfDisposalGroupIncludingDiscontinuedOperationCurrent"
_HELD_DEBT: str = "alph:DisposalGroupIncludingDiscontinuedOperationLongTermDebt"


@pytest.mark.regression
def test_debt_inside_liabilities_held_for_sale_is_raised_and_added_for_that_day(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Alpha owes 250 on its debt lines and 40 more inside liabilities held for sale of 60.

    Nothing asked: the debt was there and was what the debt lines print. The
    doubt is raised now, a row that names the note's line for the day mends
    it, and a row that goes on to other days is refused.
    """
    report = poc_report(
        "10-K",
        date(2026, 2, 1),
        {_YEAR: _FLOWS, (None, _DAY): {**_BALANCE, _HELD: 60}},
        notes={(None, _DAY): {_HELD_DEBT: 40}},
    )
    filings = poc_filings([report])
    lines = (Term(_SHORT_DEBT, 1), Term(_LONG_DEBT, 1), Term(_HELD_DEBT, 1))

    case = _case(filings, poc_mapping, Figure.TOTAL_DEBT)
    with_the_note = AgentRow(Figure.TOTAL_DEBT, RowKind.READ_ALL, lines, _DAY, _DAY)
    onwards = AgentRow(Figure.TOTAL_DEBT, RowKind.READ_ALL, lines, _DAY)

    assert [problem.kind for problem in case.problems] == [ProblemKind.DEBT_HELD_FOR_SALE]
    assert _millions(filings, poc_mapping, ()) == 250
    assert try_rows(filings, poc_mapping, (), case, [with_the_note]).kept
    assert _millions(filings, poc_mapping, [with_the_note]) == 290
    assert not try_rows(filings, poc_mapping, (), case, [onwards]).kept


# --- Edwards Lifesciences: a line tagged for a part alone in older reports (ADR 0111) -----------

_RECONCILING: str = "srt:ConsolidationItemsAxis=us-gaap:MaterialReconcilingItemsMember"


@pytest.mark.regression
def test_a_year_whose_non_operating_line_is_tagged_for_a_part_alone_is_raised_and_read(
    poc_year: PocYear, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Alpha's reports of 2022 tag the line for the reconciling items; the newer ones for Alpha.

    The plain load reads no part, so 2022 had no amount beside three years
    that have one, and a last resort is not judged for coming and going.
    """
    flows = _to_date(_FLOWS)
    whole = {**flows, _NONOPERATING: (-2, -4, -6, -8)}
    balance = {tag: (amount,) * 4 for tag, amount in _BALANCE.items()}
    by_part = {(_NONOPERATING, _RECONCILING): (-2, -4, -6, -8)}
    filings = poc_filings(
        [
            *poc_year(2022, flows, balance=balance, parts=by_part),
            *poc_year(2023, whole, balance=balance),
            *poc_year(2024, whole, balance=balance),
            *poc_year(2025, whole, balance=balance),
        ]
    )
    year = (date(2022, 1, 1), date(2022, 12, 31))
    the_part = AgentRow(
        Figure.NONOPERATING_INCOME,
        RowKind.READ_AS,
        (Term(_NONOPERATING, 1, _RECONCILING),),
        *year,
    )

    case = _case(filings, poc_mapping, Figure.NONOPERATING_INCOME)

    assert [(each.kind, each.last_day) for each in case.problems] == [
        (ProblemKind.COMES_AND_GOES, year[1])
    ]
    assert try_rows(filings, poc_mapping, (), case, [the_part]).kept
    amount = checked(filings, poc_mapping, [the_part]).loaded.between(
        Figure.NONOPERATING_INCOME, *year
    )
    assert amount is not None
    assert amount.value == -8 * _M


# --- Honeywell: twelve months on two bases after a spin-off (ADR 0112) --------------------------


@pytest.mark.regression
def test_twelve_months_after_a_spin_off_are_made_from_reports_on_one_basis(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Alpha made 400 in 2025 and spins off half of itself in July 2026.

    Its report of June gives six months of 220 against 200. That of
    September gives nine months of 180 against 150: the half that is left.
    The year of 400 plus 180 less 150 was 430, the old company's year and
    the new company's growth, beside September's balance sheet with debt of
    100. The figures are made to June instead, 420 and debt of 250, and no
    gate is worked out until the next yearly report (ADR 0114).
    """

    def quarterly(
        month: int, day: int, printed: Mapping[tuple[int, int, int], int], debt: int
    ) -> Report:
        columns: dict[tuple[date | None, date], dict[str, int]] = {
            (date(year, first, 1), date(year, month, day)): {_REVENUE: amount}
            for (year, first, _), amount in printed.items()
        }
        columns[(None, date(2026, month, day))] = {_SHORT_DEBT: 50, _LONG_DEBT: debt - 50}
        return poc_report("10-Q", date(2026, month + 1, 15), columns)

    year_before = (date(2024, 1, 1), date(2024, 12, 31))
    half_before = (date(2025, 1, 1), date(2025, 6, 30))
    filings = poc_filings(
        [
            poc_report("10-K", date(2025, 2, 1), {year_before: {_REVENUE: 400}}),
            poc_report("10-Q", date(2025, 7, 15), {half_before: {_REVENUE: 200}}),
            poc_report(
                "10-K",
                date(2026, 2, 1),
                {_YEAR: _FLOWS, year_before: {_REVENUE: 400}, (None, _DAY): _BALANCE},
            ),
            quarterly(6, 30, {(2026, 1, 0): 220, (2025, 1, 0): 200}, 250),
            quarterly(
                9,
                30,
                {(2026, 1, 0): 180, (2025, 1, 0): 150, (2026, 7, 1): 60, (2025, 7, 1): 50},
                100,
            ),
        ]
    )

    state = checked(filings, poc_mapping)

    assert [each.view.period_end for each in state.other_basis] == [date(2026, 9, 30)]
    revenue = state.loaded.trailing(Figure.REVENUE)
    debt = state.loaded.trailing(Figure.TOTAL_DEBT)
    assert revenue is not None and debt is not None
    assert (revenue.value // _M, revenue.rows[-1].last_day) == (420, date(2026, 6, 30))
    assert debt.value // _M == 250
    assert not any(gate.ready for gate in state.gates)


# --- EQT: long-term debt from a note, past the balance sheet's own lines (ADR 0113) ------------

_SENIOR_NOTES: str = "us-gaap:SeniorNotes"
_CREDIT_FACILITY: str = "us-gaap:LongTermLineOfCredit"


@pytest.mark.regression
def test_debt_read_from_a_note_past_the_balance_sheets_lines_is_raised_and_mended(
    poc_report: PocReport, poc_filings: PocFilings, poc_mapping: PlainMapping
) -> None:
    """Alpha's balance sheet of 2025 prints senior notes of 200 and a credit facility of 80.

    A note states the senior notes again under the tag of long-term debt,
    which the mapping tries first, as the balance sheet of 2024 shows it:
    250 of debt was loaded where the balance sheet prints 330.
    """
    mapping = {
        **poc_mapping,
        Figure.LONG_TERM_DEBT: (
            Reading((Term(_LONG_DEBT, 1),)),
            Reading((Term(_SENIOR_NOTES, 1), Term(_CREDIT_FACILITY, 1)), 1),
        ),
    }
    by_kind = {tag: amount for tag, amount in _BALANCE.items() if tag != _LONG_DEBT}
    year_before = (date(2024, 1, 1), date(2024, 12, 31))
    filings = poc_filings(
        [
            poc_report(
                "10-K", date(2025, 2, 1), {year_before: _FLOWS, (None, year_before[1]): _BALANCE}
            ),
            poc_report(
                "10-K",
                date(2026, 2, 1),
                {
                    _YEAR: _FLOWS,
                    (None, _DAY): {**by_kind, _SENIOR_NOTES: 200, _CREDIT_FACILITY: 80},
                },
                notes={(None, _DAY): {_LONG_DEBT: 200}},
            ),
        ]
    )
    the_lines = AgentRow(
        Figure.LONG_TERM_DEBT,
        RowKind.READ_AS,
        (Term(_SENIOR_NOTES, 1), Term(_CREDIT_FACILITY, 1)),
        _DAY,
        _DAY,
    )

    case = _case(filings, mapping, Figure.LONG_TERM_DEBT)

    assert [(each.kind, each.last_day) for each in case.problems] == [
        (ProblemKind.OFF_STATEMENT, _DAY)
    ]
    assert _millions(filings, mapping, ()) == 250
    assert try_rows(filings, mapping, (), case, [the_lines]).kept
    assert _millions(filings, mapping, [the_lines]) == 330
