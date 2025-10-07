import pytest

from jsln import VARS, evaluate


@pytest.mark.parametrize(
    "expression,expected",
    [
        ([">", 10, 5], True),
        (["<=", 88, 3], False),
        (["==", 5, 6], False),
        (["==", 5, tuple()], False),
        (["==", 1, 1], True),
        (["==", (1, 3, 5), (1, 3, 5)], True),
    ],
)
def test_equality(expression, expected):
    assert evaluate(expression, VARS) == expected
