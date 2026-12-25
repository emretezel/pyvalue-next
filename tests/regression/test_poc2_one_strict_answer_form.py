"""Regression: the debt conversation was refused whole, its answer form carried twice as strict.

The first live try of the second trial, on 2026-12-25, ended at the first
request of the conversation on short-term debt: the API answered 400, "the
compiled grammar is too large", and no company could be asked. Both
``try_lines`` and ``submit`` held the model to the whole form of an answer,
and two strict copies of it are more than the API compiles. With ``submit``
alone strict the same request is taken.

Author: Emre Tezel
"""

import pytest

from pyvalue.poc2.form import ANSWER_PROPERTIES
from pyvalue.poc2.tools import DEBT_SPECS, KIND_SPECS, SUBMIT, SUBMIT_KIND, TRY_LINES


@pytest.mark.regression
def test_only_the_answer_itself_is_held_to_its_form_by_the_api() -> None:
    """One strict tool a conversation: the one that gives the answer."""
    assert [spec.name for spec in DEBT_SPECS if spec.strict] == [SUBMIT]
    assert [spec.name for spec in KIND_SPECS if spec.strict] == [SUBMIT_KIND]


@pytest.mark.regression
def test_what_is_tried_has_the_form_of_what_is_given() -> None:
    """Trying is not strict, and still asks for the same four parts: code reads both alike."""
    by_name = {spec.name: spec for spec in DEBT_SPECS}
    tried = by_name[TRY_LINES].schema["properties"]
    given = by_name[SUBMIT].schema["properties"]

    assert isinstance(tried, dict) and isinstance(given, dict)
    assert tried == dict(ANSWER_PROPERTIES)
    assert {name: given[name] for name in ANSWER_PROPERTIES} == tried
