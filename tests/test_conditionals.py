from jsln import VARS, evaluate


def test_if():
    result = evaluate(["if", True, ("+", 1, 2), ("-", 1, 2)], scope=VARS)
    assert result == 3
    result = evaluate(["if", False, ("+", 1, 2), ("-", 1, 2)], scope=VARS)
    assert result == -1
