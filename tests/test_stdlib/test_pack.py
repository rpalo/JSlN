from jsln import def_func, eval_, join, list_, load


def test_unpack():
    def add(*args, scope):
        return sum(args)

    scope = {
        "+": add,
        "list": list_,
        "join": join,
        "eval": eval_,
        "fun": def_func,
    }

    load("stdlib/pack.jsln", scope=scope)
    result = scope["unpack"]("+", (1, 2, 3), scope=scope)
    assert result == 6
