import json
import readline  # noqa
import sys
from functools import wraps
from operator import add, eq, floordiv, ge, gt, le, lt, mod, mul, ne, sub
from pathlib import Path


def builtin(func):
    @wraps(func)
    def inner(args, scope):
        if len(args) < 2:
            raise ValueError("Builtin needs 2+ args")
        result = evaluate(args[0], scope)

        for arg in args[1:]:
            ready_arg = evaluate(arg, scope)
            result = func(result, ready_arg)

        return result

    return inner


def head(args, scope):
    arg = args[0]
    if not isinstance(arg, dict):
        raise TypeError("Can only take head of object.")
    if not arg:
        raise ValueError("Cannot take head of empty object.")
    for v in arg.values():
        if isinstance(v, list):
            return list_(v, scope)
        elif isinstance(v, dict):
            return v
        elif isinstance(v, int):
            return {"0": v}


def tail(args, scope):
    arg = args[0]
    return {pair[0]: pair[1] for i, pair in enumerate(arg.items()) if i > 0}


def join(args, scope):
    result = {}
    for arg in args:
        if not isinstance(arg, dict):
            raise TypeError("Cannot join non-objects")
        for key, value in arg.items():
            result[key] = value

    return result


def eval_(args, scope):
    arg = args[0]
    if not isinstance(arg, dict):
        raise TypeError("Can only eval objects")
    # print("evalling", arg)
    return evaluate(list(arg.values()), scope)


def list_(args, scope):
    return {str(i): arg for i, arg in enumerate(args)}


# todo plist


def def_(args, scope):
    names, *values = args
    if not isinstance(names, dict):
        raise TypeError("Names list must be an object")
    if len(names) != len(values):
        raise ValueError("Need same number of names and values")
    new_defs = {}
    for name, value in zip(names.values(), values):
        value = evaluate(value, scope)
        new_defs[name] = value
        scope[name] = value

    return new_defs


def vars_(scope):
    return list_([{"0": name, "1": val} for name, val in scope.items()], scope)


def make_func(args, _):
    if len(args) != 2:
        raise TypeError("\\ Requires two arguments")
    if not isinstance(args[0], dict) or not isinstance(args[1], dict):
        raise TypeError("\\ takes two objects")

    names, body = args
    names = list(names.values())
    vararg = None

    if "&" in names:
        if names[-2] != "&":
            raise TypeError("Must only supply one name for varargs.", names)
        vararg = names[-1]
        names = names[:-2]

    def func(a, scope):
        new_scope = {**scope}
        if len(a) < len(names) + int(vararg is not None):
            raise TypeError("Not enough arguments provided")
        for name, val in zip(names, a):
            new_scope[name] = val

        if vararg:
            new_scope[vararg] = list_(a[len(names) :], scope)

        return eval_([body], new_scope)

    return func


def def_func(args, scope):
    if len(args) != 2:
        raise TypeError("fun requires 2 args")
    if not isinstance(args[0], dict) or not isinstance(args[1], dict):
        raise TypeError("fun args must be objects")

    func_name, *arg_names = args[0].values()
    body = args[1]
    func = make_func([list_(arg_names, scope), body], scope)
    func.__name__ = func_name
    scope[func_name] = func
    return func


def load(args, scope):
    """Load and evaluate a file"""

    for arg in args:
        with open(arg) as f:
            contents = json.load(f)

        for declaration in contents:
            evaluate(declaration, scope)


def if_(args, scope):
    if len(args) != 3:
        raise ValueError("If takes 3 args")

    # going to YOLO truthiness for now
    expression, then_clause, else_clause = args

    if expression:
        return eval_([then_clause], scope)
    else:
        return eval_([else_clause], scope)


VARS = {
    "+": builtin(add),
    "-": builtin(sub),
    "*": builtin(mul),
    "/": builtin(floordiv),
    "%": builtin(mod),
    "<": builtin(lt),
    "<=": builtin(le),
    ">": builtin(gt),
    ">=": builtin(ge),
    "==": builtin(eq),
    "!=": builtin(ne),
    "def": def_,
    "list": list_,
    "eval": eval_,
    "join": join,
    "head": head,
    "tail": tail,
    "vars": vars_,
    "\\": make_func,
    "fun": def_func,
    "load": load,
    "if": if_,
}


def evaluate(item: list | int | dict, scope: dict) -> list | int | dict:
    if isinstance(item, (int, dict)):
        return item

    if callable(item):
        return item

    if isinstance(item, str):
        if item in scope:
            return scope[item]
        else:
            return item

    assert isinstance(item, list)

    if len(item) == 0:
        return []

    if len(item) == 1 and item[0] in scope:
        return scope[item[0]](scope)

    if len(item) == 1:
        return item[0]

    op = item[0]

    args = [evaluate(arg, scope) for arg in item[1:]]

    if callable(op):
        return op(args, scope)

    if op not in scope:
        raise NameError("Unknown name", op)

    return scope[op](args, scope)


def stringify(val):
    if isinstance(val, dict):
        return "{" + " ".join(stringify(v) for v in val.values()) + "}"
    else:
        return str(val)


def main():
    load(Path("stdlib").glob("*.jsln"), VARS)

    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            code = f.read()

        data = json.loads(code)
        for item in data:
            print(stringify(evaluate(item, VARS)))
        return

    print("JSlN")
    while True:
        text = input(">")
        if not text or text == "quit":
            return

        try:
            data = json.loads(text)
            print(stringify(evaluate(data, VARS)))
        except Exception as e:
            raise
            print(e)


if __name__ == "__main__":
    main()
