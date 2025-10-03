import pytest

from jsln import VARS, evaluate


@pytest.mark.parametrize(
    "expression,expected",
    [
        ([">", 10, 5], True),
        (["<=", 88, 3], False),
        (["==", 5, 6], False),
        (["==", 5, {}], False),
        (["==", 1, 1], True),
        (["==", {"0": 1, "2": 3, "4": 5}, {"0": 1, "2": 3, "4": 5}], True),
    ],
)
def test_equality(expression, expected):
    assert evaluate(expression, VARS) == expected
