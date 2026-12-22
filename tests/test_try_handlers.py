from cleartext.compiler import compile_source
from cleartext.parser import parse_source

PROGRAM = """using core.
using stdlib.
using reverse.

To probe:
  expect mode as string.
  Set result to "none".
  Try:
    If mode is equal to "zero":
      Set value to 10 divided by 0.
    Otherwise:
      If mode is equal to "key":
        Set value to { }["missing"].
      Otherwise:
        Set value to 1.
    Set result to "done".
  Otherwise on class value using "ZeroDivisionError" with problem:
    Set result to "zero".
  Otherwise on class value using "LookupError":
    Set result to "lookup".
  Otherwise with problem:
    Set result to "other".
  return result.
"""


def _run(source: str):
    compiled = compile_source(source)
    namespace: dict[str, object] = {}
    exec(compile(compiled, "<cleartext>", "exec"), namespace)
    return namespace


def test_multi_handler_try_parses_and_runs() -> None:
    program = parse_source(PROGRAM)
    probe = program.statements[0]
    try_statement = next(
        statement for statement in probe.body
        if type(statement).__name__ == "TryStatement"
    )
    assert len(try_statement.handlers) == 3
    namespace = _run(PROGRAM)
    assert namespace["probe"]("zero") == "zero"
    assert namespace["probe"]("key") == "lookup"
    assert namespace["probe"]("other") == "done"
