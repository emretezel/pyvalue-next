"""Regression tests for the rules of ADR 0035: every case read in the companies' own reports.

Step 1 of ADR 0033 read the provider's patterns in the companies' reports, in two rounds
(`docs/statements.md`, "The big patterns, sampled" and "The rule candidates, read again"). Each
case where a rule of ADR 0035 fires is pinned here: the values the payload gives, as the rule
reads them, and the figure the report prints. A change to a rule that breaks a case fails.

The tables were built once, on 2026-11-30, by a script that took the inputs from the saved
payloads and the load's findings, and the report's figure from the readers' answers. The verdicts
are the hand verdicts of `docs/statements.md`:

- ``right``: the rule gives the report's figure, within 1% (or 1,000 on small figures, as the
  readings were compared);
- ``right_by_hand``: the rule is right, but the report's figure is another line or in the
  notes, so only that the rule fires is pinned;
- ``definition``: the provider's figure is another line than the report's; the rule fires and
  stores the provider's figure;
- ``known_miss``: the rule fires and is wrong. Accepted by the author as exceptions to
  ADR 0033: Huaxin Cement 2022 (its third quarter is wrong too) and Massimo (the provider dates
  all its years on another month);
- ``left_alone``: a case of a candidate shape that the rule must not change.

Author: Emre Tezel
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from pyvalue.fundamentals.fiscal_years import FiscalYear
from pyvalue.fundamentals.interim_grid import Cadence
from pyvalue.fundamentals.rules import (
    apply_to_reported,
    first_year_twelve_months,
    korean_operating_income,
    read_by_rule,
    short_term_debt_beside_deferred_revenue,
)
from pyvalue.providers.statements import Figure, Other, ReportedRow, ReportedStatements, Statement

pytestmark = pytest.mark.regression

# One case of a rule on a figure's year: case, round, rule, country of the listing (``XX``
# outside Korea and China), figure, the provider's year, its four quarters, the report's figure
# the rule's value is compared with, whether the sign is compared, and the verdict.
type _SeriesCase = tuple[
    str, int, str, str, str, int, tuple[int | None, ...], int | None, bool, str
]

_SERIES: list[_SeriesCase] = [
    (
        "KO.001820.2019-12-31",
        2,
        "dividends_first_quarter_copy",
        "KR",
        "dividends_paid",
        3321662520,
        (3272052280, 3272052280, 34672360, 14937880),
        -3272052278,
        False,
        "right",
    ),
    (
        "KO.023530.2019-12-31",
        1,
        "dividends_first_quarter_copy",
        "KR",
        "dividends_paid",
        183888981820,
        (181619494600, 181619494600, 1962314480, 307172740),
        -181619494600,
        False,
        "right",
    ),
    (
        "KQ.036540.2024-12-31",
        1,
        "none_paid_in_empty_quarters",
        "KR",
        "dividends_paid",
        0,
        (None, None, 0, 0),
        0,
        False,
        "left_alone",
    ),
    (
        "KQ.087010.2020-12-31",
        2,
        "half_year_and_year",
        "KR",
        "income_tax",
        46805380,
        (None, 83027660, -83027660, 46805380),
        83027658,
        False,
        "right",
    ),
    (
        "KQ.099190.2023-12-31",
        2,
        "none_paid_in_empty_quarters",
        "KR",
        "dividends_paid",
        4806037250,
        (None, 4806037250, 0, 0),
        0,
        False,
        "right",
    ),
    (
        "SA.MOVI3.2019-12-31",
        2,
        "none_paid_in_empty_quarters",
        "XX",
        "net_share_sales",
        -11781000,
        (None, -3425000, -3345000, -5011000),
        0,
        True,
        "right",
    ),
    (
        "SHE.000403.2024-12-31",
        1,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        11223889,
        (2008831, 3470926, 2204254, 2990696),
        10674709,
        False,
        "right",
    ),
    (
        "SHE.000403.2024-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        131443541,
        (34232979, 34232979, None, None),
        68465960,
        False,
        "right",
    ),
    (
        "SHE.000566.2021-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        251549847,
        (52956645, 69896558, 54115000, 71695000),
        248663670,
        False,
        "right",
    ),
    (
        "SHE.000650.2021-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "interest_expense",
        1464092,
        (427500, 4369462, 5061317, 344737),
        206337,
        True,
        "left_alone",
    ),
    (
        "SHE.000700.2019-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        165710474,
        (37788386, 45317399, 42180360, 34565648),
        159851794,
        False,
        "right",
    ),
    (
        "SHE.000762.2022-12-31",
        1,
        "dividends_first_quarter_copy",
        "CN",
        "dividends_paid",
        12594327,
        (1160847, 1160847, 3388643, 8044836),
        1160847,
        False,
        "right",
    ),
    (
        "SHE.000797.2023-12-31",
        1,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        118140120,
        (29358000, 29358000, -54409000, 29712000),
        58715247,
        False,
        "right",
    ),
    (
        "SHE.000892.2020-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "capital_expenditure",
        247849,
        (118180, 120665, 71720, 62715),
        -62715,
        True,
        "right",
    ),
    (
        "SHE.002006.2018-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "capital_expenditure",
        41634818,
        (32731000, 4225000, 13352000, 8674000),
        -8673876,
        True,
        "right",
    ),
    (
        "SHE.002203.2023-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        570327475,
        (133159963, 142479346, 143614182, 121770819),
        541024312,
        False,
        "right",
    ),
    (
        "SHE.002215.2023-12-31",
        1,
        "half_year_and_year",
        "CN",
        "net_share_sales",
        -123630,
        (None, -95307, 95307, -123630),
        877070,
        True,
        "definition",
    ),
    (
        "SHE.002215.2023-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        120958627,
        (20235267, 27285768, 26750692, 41631997),
        115903726,
        False,
        "right",
    ),
    (
        "SHE.002229.2024-12-31",
        1,
        "chinese_capex_quarter_negative",
        "CN",
        "capital_expenditure",
        9182150,
        (4090127, 909561, 2579788, 3421794),
        -909562,
        True,
        "right",
    ),
    (
        "SHE.002240.2023-12-31",
        1,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        391786237,
        (65869635, 65869635, -106924485, 130023483),
        131739270,
        False,
        "right",
    ),
    (
        "SHE.002276.2018-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        90956390,
        (18585650, 24738493, 19161344, 22779259),
        82397614,
        False,
        "left_alone",
    ),
    (
        "SHE.002368.2022-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        108848470,
        (29885919, 23823499, 26427918, 22447163),
        102584501,
        False,
        "right",
    ),
    (
        "SHE.002500.2020-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        88896784,
        (24150568, 24150568, -24150568, 49028988),
        52238559,
        False,
        "definition",
    ),
    (
        "SHE.002516.2021-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "capital_expenditure",
        15886000,
        (9116000, 4557000, 2973000, 760667),
        -760668,
        True,
        "right",
    ),
    (
        "SHE.002572.2019-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        40018164,
        (10279723, 10902491, 9798323, 8046260),
        39026800,
        False,
        "right",
    ),
    (
        "SHE.002792.2021-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        64652569,
        (12545397, 12545397, 17420786, 65431505),
        25090796,
        False,
        "right",
    ),
    (
        "SHE.002859.2024-12-31",
        1,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        54401000,
        (11034985, 14428699, 10999889, 17347574),
        53811150,
        False,
        "right",
    ),
    (
        "SHE.002859.2024-12-31",
        1,
        "half_year_and_year",
        "CN",
        "net_share_sales",
        -134001401,
        (None, -133713000, 133713000, -134001401),
        None,
        True,
        "right_by_hand",
    ),
    (
        "SHE.002930.2022-12-31",
        2,
        "half_year_and_year",
        "CN",
        "net_share_sales",
        -474120,
        (None, -474120, 474120, -474120),
        0,
        True,
        "definition",
    ),
    (
        "SHE.300128.2024-12-31",
        1,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        147823612,
        (42233018, 42233018, None, None),
        84466037,
        False,
        "right",
    ),
    (
        "SHE.300128.2024-12-31",
        1,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        81995070,
        (15712254, 22887408, 10598414, 31117352),
        80315430,
        False,
        "right",
    ),
    (
        "SHE.300171.2020-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        44357614,
        (20101741, 20101740, -20101740, 44357613),
        20101741,
        False,
        "right",
    ),
    (
        "SHE.300327.2019-12-31",
        2,
        "dividends_first_quarter_copy",
        "CN",
        "dividends_paid",
        103933062,
        (64357486, 64357485, 39575575, 0),
        64357487,
        False,
        "right",
    ),
    (
        "SHE.300485.2021-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "capital_expenditure",
        45913465,
        (6039730, 16135403, 8936751, 32675084),
        -8936751,
        True,
        "right",
    ),
    (
        "SHE.300552.2024-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        62611421,
        (15896749, 15896749, None, None),
        31793498,
        False,
        "right",
    ),
    (
        "SHE.300552.2024-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        7801528,
        (1422093, 1777168, 1835035, 2412237),
        7446535,
        False,
        "right",
    ),
    (
        "SHE.300699.2018-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        4373685,
        (530100, 1653539, 873888, 858253),
        3057490,
        False,
        "left_alone",
    ),
    (
        "SHE.300953.2021-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        34419503,
        (7261078, 7947160, 7422800, 9552983),
        32184022,
        False,
        "right",
    ),
    (
        "SHE.300999.2024-12-31",
        1,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        3854319000,
        (975963500, 975963500, None, None),
        1951927000,
        False,
        "right",
    ),
    (
        "SHE.300999.2024-12-31",
        1,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        2365989000,
        (542022000, 565806000, 546714000, 532538000),
        2187080000,
        False,
        "right",
    ),
    (
        "SHG.600006.2019-12-31",
        1,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        216109091,
        (93351389, 93351389, -98313715, 225271690),
        98383127,
        False,
        "definition",
    ),
    (
        "SHG.600063.2020-12-31",
        1,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        451196314,
        (215191844, 214976680, -214976680, 118489862),
        215235829,
        False,
        "right",
    ),
    (
        "SHG.600073.2021-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        586494308,
        (141465028, 141465028, 171619392, 171619392),
        282930058,
        False,
        "right",
    ),
    (
        "SHG.600073.2021-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        126247944,
        (25315967, 32423822, 23660942, 39835838),
        121236570,
        False,
        "right",
    ),
    (
        "SHG.600109.2016-12-31",
        1,
        "none_paid_in_empty_quarters",
        "CN",
        "dividends_paid",
        537275174,
        (None, 291326814, 168961965, 76986395),
        0,
        False,
        "right",
    ),
    (
        "SHG.600132.2025-12-31",
        2,
        "none_paid_in_empty_quarters",
        "CN",
        "dividends_paid",
        1064736635,
        (None, 435574078, None, 629162557),
        0,
        False,
        "right",
    ),
    (
        "SHG.600166.2018-12-31",
        1,
        "chinese_capex_quarter_negative",
        "CN",
        "capital_expenditure",
        2573953659,
        (942956572, 568183327, 160527153, 2038653261),
        -568183327,
        True,
        "right",
    ),
    (
        "SHG.600211.2021-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "capital_expenditure",
        425579000,
        (173657000, 261347000, 56831000, 66255000),
        -66255087,
        True,
        "right",
    ),
    (
        "SHG.600276.2022-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "interest_expense",
        6491852,
        (1345149, 1068412, 357293, 4435582),
        -357293,
        True,
        "left_alone",
    ),
    (
        "SHG.600325.2016-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "capital_expenditure",
        7801784500,
        (218198485, 7403897012, 97260351, 276949354),
        -97260351,
        True,
        "right",
    ),
    (
        "SHG.600325.2023-12-31",
        1,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        1319170000,
        (313295056, 377638548, 307670910, 303205054),
        1301809571,
        False,
        "right",
    ),
    (
        "SHG.600325.2023-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        513884056,
        (100950998, 100950998, -158120212, 155991029),
        201901998,
        False,
        "right",
    ),
    (
        "SHG.600345.2023-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "dividends_paid",
        15840000,
        (28430872, 13409973, 2800822, 28809223),
        28809223,
        True,
        "left_alone",
    ),
    (
        "SHG.600346.2021-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        4966480533,
        (1193655037, 1518946482, 1045153867, 942350715),
        4700106102,
        False,
        "right",
    ),
    (
        "SHG.600660.2024-12-31",
        1,
        "half_year_and_year",
        "CN",
        "depreciation_amortization",
        2727499000,
        (None, 1334598000, -1334598094, 2727499000),
        1334598094,
        False,
        "right",
    ),
    (
        "SHG.600682.2024-12-31",
        2,
        "chinese_capex_quarter_negative",
        "CN",
        "dividends_paid",
        58684253,
        (11435988, 10617962, 38279592, 1649289),
        -848664,
        True,
        "left_alone",
    ),
    (
        "SHG.600690.2021-12-31",
        1,
        "half_year_and_year",
        "CN",
        "net_share_sales",
        -3221000000,
        (None, -2593546152, 2593546152, -3221079401),
        None,
        True,
        "right_by_hand",
    ),
    (
        "SHG.600690.2021-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        4803780560,
        (1342578993, 1342578993, 1188069853, 1188069853),
        2685157987,
        False,
        "right",
    ),
    (
        "SHG.600801.2022-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        416908168,
        (57936048, 91282175, 89726642, 145327220),
        406554646,
        False,
        "known_miss",
    ),
    (
        "SHG.601099.2021-12-31",
        1,
        "chinese_capex_quarter_negative",
        "CN",
        "interest_expense",
        200969329,
        (65005058, 45436506, 93418391, 183946155),
        -93418391,
        True,
        "left_alone",
    ),
    (
        "SHG.601390.2024-12-31",
        2,
        "chinese_depreciation_half_year",
        "CN",
        "depreciation_amortization",
        15139155000,
        (3340602000, 3340602000, None, None),
        6681204000,
        False,
        "right",
    ),
    (
        "SHG.601958.2017-12-31",
        1,
        "half_year_and_year",
        "CN",
        "depreciation_amortization",
        470085746,
        (None, 231682884, -231682884, 470085746),
        None,
        False,
        "right_by_hand",
    ),
    (
        "SHG.603063.2021-12-31",
        1,
        "none_paid_in_empty_quarters",
        "CN",
        "net_share_sales",
        -922285,
        (None, -346452, None, -575833),
        0,
        True,
        "definition",
    ),
    (
        "SHG.603225.2024-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        868934626,
        (217668881, 233838370, 206708434, 170081084),
        828296771,
        False,
        "right",
    ),
    (
        "SHG.603444.2020-12-31",
        2,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        2607714,
        (723040, 640640, 557905, 474830),
        2396417,
        False,
        "right",
    ),
    (
        "SHG.603515.2020-12-31",
        1,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        24027576,
        (5423499, 4944323, 5047498, 5769298),
        21184620,
        False,
        "right",
    ),
    (
        "SHG.603638.2018-12-31",
        1,
        "chinese_interest_year",
        "CN",
        "interest_expense",
        8839753,
        (107598, 1487822, 2684323, 3533102),
        8083777,
        False,
        "left_alone",
    ),
    (
        "SHG.603638.2018-12-31",
        1,
        "half_year_and_year",
        "CN",
        "depreciation_amortization",
        56136663,
        (None, 23807595, -23807595, 56136662),
        23827501,
        False,
        "right",
    ),
    (
        "SHG.603871.2021-12-31",
        2,
        "dividends_first_quarter_copy",
        "CN",
        "dividends_paid",
        220346466,
        (54885070, 54885070, 83141396, 82320000),
        54885070,
        False,
        "right",
    ),
    (
        "TW.2015.2025-12-31",
        1,
        "none_paid_in_empty_quarters",
        "XX",
        "dividends_paid",
        2035598000,
        (None, 2035598000, None, 0),
        0,
        False,
        "right",
    ),
    (
        "TW.2704.2024-12-31",
        2,
        "none_paid_in_empty_quarters",
        "XX",
        "dividends_paid",
        366923000,
        (None, None, 366923000, 0),
        0,
        False,
        "right",
    ),
    (
        "TW.3703.2019-12-31",
        1,
        "dividends_first_quarter_copy",
        "XX",
        "dividends_paid",
        804349000,
        (63455000, 63455000, 740894000, 0),
        -63455000,
        False,
        "right",
    ),
    (
        "TW.3703.2022-12-31",
        2,
        "dividends_first_quarter_copy",
        "XX",
        "dividends_paid",
        1453046000,
        (32622000, 32622000, 1420424000, 0),
        -32622000,
        False,
        "right",
    ),
    (
        "TW.5388.2025-12-31",
        2,
        "half_year_and_year",
        "XX",
        "net_share_sales",
        -302293000,
        (None, -302293000, 302293000, -302293000),
        -302293000,
        True,
        "right",
    ),
    (
        "TW.6239.2018-12-31",
        2,
        "none_paid_in_empty_quarters",
        "XX",
        "net_share_sales",
        -33131000,
        (None, None, -12552000, -20579000),
        0,
        True,
        "right",
    ),
    (
        "US.DLTH.2019-01-31",
        2,
        "none_paid_in_empty_quarters",
        "XX",
        "net_share_sales",
        -35000,
        (-35000, 0, 0, None),
        0,
        True,
        "right",
    ),
    (
        "US.FTLF.2019-12-31",
        2,
        "dividends_first_quarter_copy",
        "XX",
        "dividends_paid",
        63000,
        (18000, 18000, 19000, 26000),
        -18000,
        False,
        "right",
    ),
    (
        "US.LUMN.2021-12-31",
        1,
        "none_paid_in_empty_quarters",
        "XX",
        "net_share_sales",
        -1000000000,
        (None, None, -909000000, -91000000),
        0,
        True,
        "right",
    ),
    (
        "US.MCRI.2020-12-31",
        2,
        "half_year_and_year",
        "XX",
        "net_share_sales",
        -4428000,
        (None, -634000, 634000, -4428000),
        -634000,
        True,
        "right",
    ),
    (
        "US.OPLN.2022-12-31",
        2,
        "none_paid_in_empty_quarters",
        "XX",
        "dividends_paid",
        22200000,
        (None, None, 11100000, 11100000),
        0,
        False,
        "right",
    ),
    (
        "US.TILE.2023-12-31",
        2,
        "dividends_first_quarter_copy",
        "XX",
        "dividends_paid",
        2323000,
        (1161000, 1161000, 581000, 581000),
        -1161000,
        False,
        "right",
    ),
    (
        "US.VIAV.2023-06-30",
        2,
        "none_paid_in_empty_quarters",
        "XX",
        "dividends_paid",
        7900000,
        (3700000, None, 4200000, None),
        0,
        False,
        "right",
    ),
]

# Korean quarters: case, round, quarter end, the provider's operating income, gross profit,
# total operating expenses and EBIT, and the operating profit the report prints.
_KOREA: list[tuple[str, int, str, int, int, int, int, int]] = [
    (
        "KO.000660.2021-12-31",
        2,
        "2021-03-31",
        2728548000000,
        2728548000000,
        5765640000000,
        1324421000000,
        1324421000000,
    ),
    (
        "KO.000660.2021-12-31",
        2,
        "2021-09-30",
        5831054000000,
        5831054000000,
        5974270000000,
        4171821000000,
        4171821000000,
    ),
    (
        "KO.002960.2021-12-31",
        2,
        "2021-03-31",
        20733567000,
        20733567000,
        36057871000,
        10679176750,
        10679176754,
    ),
    (
        "KO.002960.2021-12-31",
        2,
        "2021-09-30",
        20533957000,
        20533957000,
        38987195000,
        9328298580,
        9328298577,
    ),
    (
        "KO.004000.2021-12-31",
        2,
        "2021-03-31",
        59667937000,
        59667937000,
        284267959000,
        35531315620,
        35519397622,
    ),
    (
        "KO.004000.2021-12-31",
        2,
        "2021-06-30",
        79384441000,
        79384441000,
        342282227000,
        53870706630,
        53870706625,
    ),
    (
        "KO.004000.2021-12-31",
        2,
        "2021-09-30",
        96249221000,
        96249221000,
        395883059000,
        70183965830,
        70183965833,
    ),
    (
        "KO.028050.2022-12-31",
        2,
        "2022-03-31",
        260227200000,
        260227200000,
        1903147866000,
        174105560930,
        174392652928,
    ),
    (
        "KO.028050.2022-12-31",
        2,
        "2022-06-30",
        248736851000,
        248736851000,
        2244662300000,
        153354157920,
        153466844917,
    ),
    (
        "KO.028050.2022-12-31",
        2,
        "2022-09-30",
        250675868000,
        250675868000,
        2207264283000,
        160342906660,
        160537673658,
    ),
    (
        "KO.042700.2022-12-31",
        1,
        "2022-03-31",
        34295862000,
        34295862000,
        28895976000,
        21258352010,
        21258352012,
    ),
    (
        "KO.042700.2022-12-31",
        1,
        "2022-09-30",
        48042062000,
        48042062000,
        32271387000,
        32195531280,
        32195531281,
    ),
    (
        "KO.112610.2021-12-31",
        2,
        "2021-03-31",
        41488224000,
        41488224000,
        200650086000,
        31555451240,
        31555451232,
    ),
    (
        "KO.112610.2021-12-31",
        2,
        "2021-06-30",
        41008907000,
        41008907000,
        237942388000,
        28231115090,
        28231115094,
    ),
    (
        "KO.112610.2021-12-31",
        2,
        "2021-09-30",
        27406803000,
        27406803000,
        187046177000,
        12836203730,
        12836203726,
    ),
    (
        "KO.192820.2022-12-31",
        1,
        "2022-03-31",
        58196438000,
        58196438000,
        339655903000,
        13717878470,
        13741232096,
    ),
    (
        "KO.204320.2020-12-31",
        2,
        "2020-09-30",
        201840508000,
        201840508000,
        1299620899000,
        65640556600,
        65640556597,
    ),
    (
        "KO.352820.2022-12-31",
        1,
        "2022-03-31",
        155115026000,
        155115026000,
        129858899000,
        37066854000,
        37066809000,
    ),
    (
        "KO.352820.2022-12-31",
        1,
        "2022-09-30",
        210665729000,
        210665729000,
        234833737000,
        60796446000,
        60635743000,
    ),
]

# Yearly balance sheets: case, round, the provider's short-term debt, current deferred revenue
# and short-term borrowings, and the report's borrowings due within a year.
_DEBT: list[tuple[str, int, int, int, int | None, int]] = [
    ("AU.LIC.2017-06-30", 2, -1253431, 1265795, 12364, 12364),
    ("KO.000240.2017-12-31", 2, -20205236780, 70158803920, 49953567140, 49953567137),
    ("LSE.FUTR.2019-09-30", 2, -1700000, 6000000, 4300000, 4300000),
    ("SHE.300485.2021-12-31", 2, -12570667, 12570667, None, 0),
    ("SHG.600516.2020-12-31", 2, -274009028, 494445952, 220436911, 220436911),
    ("TW.6533.2018-12-31", 2, -19587000, 19587000, None, 0),
    ("US.AVIR.2018-12-31", 2, -200000, 200000, None, 0),
    ("US.ESP.2024-06-30", 2, -9043422, 9043422, None, 0),
]

# First years: case, round, the payload's FiscalYearEnd, whether it has a yearly row before the
# year, whether it has an interim row in the year, and the verdict.
_FIRST: list[tuple[str, int, str, bool, bool, str]] = [
    ("KQ.365340.2019-12-31", 2, "December", False, False, "right"),
    ("SHE.301071.2019-12-31", 2, "December", False, False, "right"),
    ("SHG.688343.2021-12-31", 2, "December", False, False, "right"),
    ("TWO.3324.2016-12-31", 2, "December", False, False, "right"),
    ("US.HIPO.2019-12-31", 2, "December", False, False, "right"),
    ("US.MAMO.2021-09-30", 2, "September", False, False, "known_miss"),
    ("US.SKYD.2021-12-31", 2, "December", False, False, "right"),
    ("US.WLTH.2024-01-31", 2, "January", False, False, "right"),
]

_MONTHS: dict[str, int] = {
    name: number
    for number, name in enumerate(
        (
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ),
        start=1,
    )
}


def _agrees(value: int, report: int, signed: bool) -> bool:
    """Say whether a rule's value is the report's, as the readings were compared."""
    if not signed:
        value, report = abs(value), abs(report)
    larger = max(abs(value), abs(report))
    return abs(value - report) <= larger // 100 or (
        abs(value - report) <= 1000 and larger < 100_000
    )


def _end(case: str) -> date:
    """Return the year end a case names: ``CODE.SYMBOL.YYYY-MM-DD``."""
    return date.fromisoformat(case.rsplit(".", 1)[1])


def _interest(case: _SeriesCase) -> int | None:
    """Return the yearly interest after the rules on reported figures, or ``None`` if unchanged.

    The payload is rebuilt as the rule sees it: the year and the year before (so that the year
    is proven), and the year's four quarters, whose revenue adds up to the year's as it did in
    every case read, so that the rows are proven quarters.
    """
    name, _, _, country, _, year, quarters, _, _, _ = case
    end = _end(name)
    before = end.replace(year=end.year - 1)
    yearly = tuple(
        ReportedRow(
            statement=Statement.INCOME,
            period_end=day,
            currency="CNY",
            figures={Figure.REVENUE: Decimal(4), Figure.INTEREST_EXPENSE: Decimal(amount)},
        )
        for day, amount in ((before, year), (end, year))
    )
    ends = [before + timedelta(days=days) for days in (90, 181, 273)] + [end]
    interim = tuple(
        ReportedRow(
            statement=Statement.INCOME,
            period_end=day,
            currency="CNY",
            figures={
                Figure.REVENUE: Decimal(1),
                **({} if amount is None else {Figure.INTEREST_EXPENSE: Decimal(amount)}),
            },
        )
        for day, amount in zip(ends, quarters, strict=True)
    )
    reported = ReportedStatements(
        isin=None, statement_currency=dict.fromkeys(Statement), yearly=yearly, interim=interim
    )
    ruled, found = apply_to_reported("CNE000000001", reported, country)
    if not found:
        return None
    return int(ruled.yearly[-1].figures[Figure.INTEREST_EXPENSE])


def _series_value(case: _SeriesCase) -> int | None:
    """Return the value the case's rule stores to compare, or ``None`` when it does not fire."""
    _, _, rule, country, figure, year, quarters, _, _, _ = case
    if rule == "chinese_interest_year":
        return _interest(case)
    ruled = read_by_rule(country, Figure(figure), Cadence.QUARTERS, year, quarters)
    if ruled is None or ruled[0].value != rule:
        return None
    reading = ruled[1]
    if reading.set_by_rule:
        # The value the rule set: the sign it restored, or a zero for none paid.
        position = min(reading.set_by_rule)
        stored = reading.stored[position]
    else:
        # The half-year it stores on the second quarter's date.
        stored = reading.stored[1]
    assert stored is not None
    return stored[1]


@pytest.mark.parametrize("case", _SERIES, ids=[f"{each[2]}-{each[0]}" for each in _SERIES])
def test_a_rule_on_a_figures_year_gives_the_reports_figure(case: _SeriesCase) -> None:
    """Right where read; fires where the line is the provider's; alone where it must be."""
    _, _, _, _, _, _, _, report, signed, verdict = case

    value = _series_value(case)

    if verdict == "left_alone":
        assert value is None
        return
    assert value is not None
    if verdict == "right":
        assert report is not None and _agrees(value, report, signed)
    elif verdict == "known_miss":
        assert report is not None and not _agrees(value, report, signed)


@pytest.mark.parametrize("case", _KOREA, ids=[f"{each[0]}-{each[2]}" for each in _KOREA])
def test_korean_quarters_read_by_ebit_give_the_reports_operating_profit(
    case: tuple[str, int, str, int, int, int, int, int],
) -> None:
    """19 of 19 quarters read."""
    _, _, day, operating, gross, expenses, ebit, report = case
    row = ReportedRow(
        statement=Statement.INCOME,
        period_end=date.fromisoformat(day),
        currency="KRW",
        figures={
            Figure.OPERATING_INCOME: Decimal(operating),
            Figure.GROSS_PROFIT: Decimal(gross),
        },
        other={Other.OPERATING_EXPENSES: Decimal(expenses), Other.EBIT: Decimal(ebit)},
    )

    read = korean_operating_income(row)

    assert read is not None and _agrees(int(read), report, signed=True)


@pytest.mark.parametrize("case", _DEBT, ids=[each[0] for each in _DEBT])
def test_a_negative_short_term_debt_beside_deferred_revenue_gives_the_reports_borrowings(
    case: tuple[str, int, int, int, int | None, int],
) -> None:
    """8 of 8 read: the borrowings, or none."""
    name, _, debt, deferred, borrowings, report = case
    other = {Other.CURRENT_DEFERRED_REVENUE: Decimal(deferred)}
    if borrowings is not None:
        other[Other.SHORT_TERM_BORROWINGS] = Decimal(borrowings)
    row = ReportedRow(
        statement=Statement.BALANCE_SHEET,
        period_end=_end(name),
        currency=None,
        figures={Figure.SHORT_TERM_DEBT: Decimal(debt)},
        other=other,
    )

    read = short_term_debt_beside_deferred_revenue(row)

    assert read is not None and _agrees(int(read), report, signed=True)


@pytest.mark.parametrize("case", _FIRST, ids=[each[0] for each in _FIRST])
def test_a_first_year_on_the_fiscal_year_end_is_read_as_twelve_months(
    case: tuple[str, int, str, bool, bool, str],
) -> None:
    """7 of 8 read; Massimo is the known miss, a series the provider dates on another month."""
    name, _, year_end, earlier, interim_in_year, _ = case
    end = _end(name)
    assert not earlier and not interim_in_year
    reported = ReportedStatements(
        isin=None,
        statement_currency=dict.fromkeys(Statement),
        yearly=(
            ReportedRow(
                statement=Statement.INCOME,
                period_end=end,
                currency=None,
                figures={Figure.REVENUE: Decimal(1)},
            ),
        ),
        fiscal_year_end_month=_MONTHS[year_end],
    )

    assert first_year_twelve_months(FiscalYear(end, year_before=None), reported)
