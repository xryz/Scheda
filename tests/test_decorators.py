from cleartext.compiler import compile_source
from cleartext.parser import parse_source

DECORATED_PROGRAM = """using core.

To decorate:
  expect func as unknown.
  To wrapper:
    return 7.
  return callback wrapper.

Decorate callback decorate.

To target:
  return 1.

To run:
  return target.
"""


def _run(source: str):
    compiled = compile_source(source)
    namespace: dict[str, object] = {}
    exec(compile(compiled, "<cleartext>", "exec"), namespace)
    return namespace


def test_function_decorator_parses_compiles_and_runs() -> None:
    program = parse_source(DECORATED_PROGRAM)
    target = next(
        statement
        for statement in program.statements
        if getattr(statement, "name", None) == "target"
    )
    assert len(target.decorators) == 1
    namespace = _run(DECORATED_PROGRAM)
    assert namespace["run"]() == 7
    assert "@decorate\ndef target(" in compile_source(DECORATED_PROGRAM)


def test_class_method_decorator_compiles() -> None:
    source = """using core.

To decorate:
  expect func as unknown.
  return func.

Class Box:
  Decorate callback decorate.
  To value:
    return 3.

To run:
  Set box to Box.
  return method value on box.
"""

    namespace = _run(source)
    assert namespace["run"]() == 3
