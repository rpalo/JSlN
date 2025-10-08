import argparse
import json
import readline  # noqa
from functools import wraps
from operator import add, eq, floordiv, ge, gt, le, lt, mod, mul, ne, sub
from pathlib import Path
from typing import Any, Callable, overload


def builtin(func):
    @wraps(func)
    def inner(*args, scope):
        if len(args) < 2:
            raise ValueError("Builtin needs 2+ args")
        result = evaluate(args[0], scope=scope)

        for arg in args[1:]:
            ready_arg = evaluate(arg, scope=scope)
            result = func(result, ready_arg)

        return result

    return inner


def head(a: tuple, *, scope: dict) -> tuple:
    if not isinstance(a, tuple):
        raise TypeError("Can only take head of a QExpr.")
    if not a:
        raise ValueError("Cannot take head of empty object.")
    return a[:1]


def tail(a: tuple, *, scope: dict) -> tuple:
    if type(a) is not tuple:
        raise TypeError("Can only take tail of QExpr")
    if len(a) <= 1:
        return tuple()

    return a[1:]


def join(*arrays: tuple, scope: dict) -> tuple:
    if any(type(a) is not tuple for a in arrays):
        raise TypeError("Cannot join non-QExprs")

    result = tuple()
    for arr in arrays:
        result += arr

    return result


def eval_(a: tuple, *, scope: dict):
    """Evaluate a QExpr as if it was a SExpr"""
    if not isinstance(a, tuple):
        raise TypeError("Can only eval objects")
    return evaluate(list(a), scope=scope)


def list_(*items: Any, scope: dict) -> tuple:
    """Combine varargs into a QExpr"""
    return tuple(items)


def def_(names: tuple, *values: Any, scope: dict) -> dict:
    if type(names) is not tuple:
        raise TypeError("Names list must be an QExpr")
    if len(names) != len(values):
        raise ValueError("Need same number of names and values")
    new_defs = {}
    for name, value in zip(names, values):
        value = evaluate(value, scope)
        new_defs[name] = value
        scope[name] = value

    return new_defs


def vars_(scope: dict) -> dict:
    return scope


def make_func(names: tuple, body: tuple, *, scope: dict) -> Callable:
    """Makes an anonymous function with params `names` and body `body`."""
    if type(names) is not tuple:
        raise TypeError("names must be a QExpr")
    if type(body) is not tuple:
        raise TypeError("body must be a QExpr")

    vararg = None

    if "&" in names:
        if names[-2] != "&":
            raise TypeError("Must only supply one name for varargs.", names)
        vararg = names[-1]
        names = names[:-2]

    def func(*args, scope: dict):
        new_scope = {**scope}
        if len(args) < len(names) + int(vararg is not None):
            raise TypeError("Not enough arguments provided")

        for name, val in zip(names, args):
            new_scope[name] = val

        if vararg:
            new_scope[vararg] = list_(*args[len(names) :], scope=scope)

        return eval_(body, scope=new_scope)

    return func


def def_func(spec: tuple, body: tuple, *, scope) -> Callable:
    """Creates a new function lambda from `body` and then stores it at
    `spec[0]` in scope.
    """
    if type(spec) is not tuple:
        raise TypeError("Spec must be a QExpr")
    if type(body) is not tuple:
        raise TypeError("Spec must be a QExpr")

    func_name, *arg_names = spec
    func = make_func(tuple(arg_names), body, scope=scope)
    func.__name__ = func_name
    scope[func_name] = func
    return func


def load(*paths: str | Path, scope):
    """Load and evaluate files"""

    for path in paths:
        with open(path) as f:
            contents = json.load(f)

        for declaration in contents:
            evaluate(declaration, scope)


def if_(expression: Any, then_clause: tuple, else_clause: tuple, *, scope):
    if type(then_clause) is not tuple:
        raise TypeError("Then clause must be a QExpr")
    if type(else_clause) is not tuple:
        raise TypeError("Else clause must be a QExpr")

    # going to YOLO truthiness for now

    if expression:
        return eval_(then_clause, scope=scope)
    else:
        return eval_(else_clause, scope=scope)


def print_(*args: Any, scope: dict):
    print(*args)


def select(*cases: tuple, scope: dict) -> Any:
    for case in cases:
        if evaluate(case[0], scope=scope):
            return evaluate(case[1], scope=scope)
    return None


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
    "print": print_,
    "select": select,
}


@overload
def evaluate(item: int, scope: dict) -> int: ...
@overload
def evaluate(item: Callable, scope: dict) -> Callable: ...
@overload
def evaluate(item: str, scope: dict) -> str | Callable | tuple: ...
@overload
def evaluate(item: list, scope: dict) -> int | str | Callable | tuple: ...
@overload
def evaluate(item: tuple, scope: dict) -> tuple: ...
@overload
def evaluate(item: None, scope: dict) -> None: ...


def evaluate(item, scope):
    """Evaluate a JSLN Expression/object.  For scalars, mostly returns them
    directly.  For Lists, attempts to evaluate their func name and args and
    returns those.
    """
    if isinstance(item, dict):
        raise TypeError("We don't use objects in this house.")

    if isinstance(item, (int, tuple, bool)):
        return item

    if callable(item) or item is None:
        return item

    if isinstance(item, str):
        if item in scope:
            return scope[item]
        else:
            return item

    assert isinstance(item, list)

    if len(item) == 0:
        return tuple()

    if item[0] == "'":
        # special case for qexprs, don't evaluate args
        return tuple(item[1:])

    item = [evaluate(i, scope=scope) for i in item]

    op, *args = item

    if not callable(op) and args:
        raise NameError("Unknown function", op)

    if callable(op):
        return op(*args, scope=scope)

    # special case: one item lists evaluate to their item if that item
    # isn't a function to be called
    return op


def main():
    parser = argparse.ArgumentParser(
        prog="jsln",
        description="JavaScript List Notation (LISP dialect)",
    )
    parser.add_argument("files", nargs="*", help="JSON files to evaluate")

    load(*Path("stdlib").glob("*.jsln"), scope=VARS)
    args = parser.parse_args()

    if args.files:
        for path in args.files:
            with open(path) as f:
                code = f.read()

            data = json.loads(code)
            for item in data:
                try:
                    evaluate(item, VARS)
                except Exception as e:
                    print(e.__class__.__name__, e)
                    exit(1)
            return

    print("JSlN")
    while True:
        text = input(">")
        if not text or text == "quit":
            return

        try:
            data = json.loads(text)
            print(evaluate(data, VARS))
        except Exception as e:
            print(e)


if __name__ == "__main__":
    main()
