import pytest

from jsln import VARS, evaluate, join


@pytest.mark.parametrize(
    "value,expected",
    [
        (3, 3),  # ints
        ((1, 2, 3), (1, 2, 3)),  # tuple (qexpr)
        (list, list),  # callable
        ("hamjam", "hamjam"),  # non-defined string
        ("join", join),  # defined name
        ([], tuple()),  # Empty list
        (["'", "+", 1, 2, 3], ("+", 1, 2, 3)),  # qexpr "literal"
        (["+", 1, 2, 3], 6),  # Actual function call
        ([1], 1),  # Single item unwrap
    ],
)
def test_evaluate(value, expected):
    assert evaluate(value, scope=VARS) == expected
