import pytest

from cleartext import ast_nodes as nodes
from cleartext.errors import ClearTextError
from cleartext.parser import parse_source


def test_parses_set_and_show() -> None:
    program = parse_source(
        'using core.\n'
        'using io.\n\n'
        'Set name to "Kris".\n'
        'Show name.\n'
    )

    assert [using.name for using in program.usings] == ["core", "io"]
    assert isinstance(program.statements[0], nodes.SetStatement)
    assert isinstance(program.statements[1], nodes.ShowStatement)


def test_parses_show_with_destination_and_call_statement() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Show \"hello\" in console.\n"
        "Print \"world\".\n"
        "Call run web app using 8080.\n"
    )

    show_statement = program.statements[0]
    print_statement = program.statements[1]
    call_statement = program.statements[2]
    assert isinstance(show_statement, nodes.ShowStatement)
    assert show_statement.destination_mode == "in"
    assert show_statement.destination is not None
    assert isinstance(print_statement, nodes.ShowStatement)
    assert print_statement.destination_mode == "in"
    assert print_statement.destination is not None
    assert isinstance(call_statement, nodes.CallStatement)


def test_parses_use_and_export_declarations() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n"
        "use helpers.math.\n\n"
        "To add one:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "Export add one.\n"
        "Set result to add one using 2.\n"
    )

    assert [using.name for using in program.usings] == ["core", "io"]
    assert [item.name for item in program.module_uses] == ["helpers.math"]
    assert [item.function_name for item in program.exports] == ["add one"]


def test_rejects_use_after_statement() -> None:
    with pytest.raises(ClearTextError) as error:
        parse_source(
            "using core.\n"
            "using io.\n\n"
            "Set value to 1.\n"
            "use helpers.math.\n"
        )

    assert error.value.code == "CT1001"
    assert "Module imports must appear before statements." in error.value.message


def test_parses_function_definition_and_call() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To calculate sales tax:\n"
        "  expect price as number.\n"
        "  expect rate as number.\n"
        "  return price times rate.\n\n"
        "Set tax to calculate sales tax using 24.99 and 0.06.\n"
    )

    function = program.statements[0]
    assert isinstance(function, nodes.FunctionDef)
    assert function.python_name == "calculate_sales_tax"
    set_statement = program.statements[1]
    assert isinstance(set_statement, nodes.SetStatement)
    assert isinstance(set_statement.expression, nodes.FunctionCall)


def test_parses_comma_separated_function_arguments() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Set tax to calculate sales tax using 24.99, 0.06.\n"
    )

    set_statement = program.statements[0]
    assert isinstance(set_statement, nodes.SetStatement)
    assert isinstance(set_statement.expression, nodes.FunctionCall)
    assert len(set_statement.expression.arguments) == 2


def test_parses_namespace_qualified_function_call() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Set score to vendor.quality::gaussian score using 0.\n"
    )

    set_statement = program.statements[0]
    assert isinstance(set_statement, nodes.SetStatement)
    assert isinstance(set_statement.expression, nodes.FunctionCall)
    assert set_statement.expression.name == "vendor.quality::gaussian score"


def test_parses_comma_function_arguments_with_word_identifier() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To merge values:\n"
        "  expect left as number.\n"
        "  expect right as number.\n"
        "  return left plus right.\n\n"
        "Set square to 4.\n"
        "Set total to merge values using 3, square.\n"
    )

    set_statement = program.statements[2]
    assert isinstance(set_statement, nodes.SetStatement)
    assert isinstance(set_statement.expression, nodes.FunctionCall)
    assert set_statement.expression.name == "merge values"
    assert len(set_statement.expression.arguments) == 2
    assert isinstance(set_statement.expression.arguments[1], nodes.Identifier)
    assert set_statement.expression.arguments[1].name == "square"


def test_parses_iterable_expect_type() -> None:
    program = parse_source(
        "using core.\n\n"
        "To consume items:\n"
        "  expect items as iterable[number].\n"
        "  return 1.\n"
    )

    function = program.statements[0]
    assert isinstance(function, nodes.FunctionDef)
    assert function.expects[0].type_name == "iterable[number]"


def test_parses_using_with_namespace_and_version() -> None:
    program = parse_source(
        "using cleartext.core@1.0.0.\n"
        "using io.\n\n"
        "Set value to 1.\n"
    )

    assert program.usings[0].name == "cleartext.core"
    assert program.usings[0].version == "1.0.0"
    assert program.usings[1].name == "io"
    assert program.usings[1].version is None


def test_parses_if_and_repeat_blocks() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "If true:\n"
        "  Show 1.\n"
        "Otherwise:\n"
        "  Show 0.\n\n"
        "Repeat for each item in items:\n"
        "  Show item.\n"
    )

    if_statement = program.statements[0]
    repeat_statement = program.statements[1]

    assert isinstance(if_statement, nodes.IfStatement)
    assert len(if_statement.then_body) == 1
    assert len(if_statement.otherwise_body) == 1
    assert isinstance(repeat_statement, nodes.RepeatStatement)
    assert repeat_statement.item_name == "item"


def test_rejects_ambiguous_text() -> None:
    with pytest.raises(ClearTextError) as error:
        parse_source("using core.\nPlease show the total somehow.\n")

    assert error.value.code == "CT1001"


def test_parses_then_composition_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 then increment then square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"
    nested = statement.expression.arguments[0]
    assert isinstance(nested, nodes.FunctionCall)
    assert nested.name == "increment"


def test_parses_comma_then_composition_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, then increment, then square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_mixed_then_and_comma_composition_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 then increment, square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_comma_shorthand_composition_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, increment, square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_comma_shorthand_composition_with_and_joiner() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, increment, and square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_comma_shorthand_single_step_with_and_joiner() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, and square.\n"
    )

    statement = program.statements[1]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_colon_composition_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3: increment, square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_colon_composition_with_and_joiner() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3: increment, and square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_semicolon_composition_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3; increment; square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_semicolon_composition_with_and_joiner() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3; increment; and square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_pipe_composition_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 |> increment |> square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_pipe_composition_with_and_joiner() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 |> increment |> and square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_arrow_composition_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 -> increment -> square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_arrow_composition_with_and_joiner() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3 -> increment -> and square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_indented_composition_block_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3:\n"
        "  increment.\n"
        "  square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_indented_composition_block_with_bullets() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3:\n"
        "  - increment.\n"
        "  * and square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_indented_composition_block_with_delimiters() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3:\n"
        "  -> increment.\n"
        "  |> and square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"


def test_parses_composition_with_final_and_joiner() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "To increment:\n"
        "  expect value as number.\n"
        "  return value plus 1.\n\n"
        "To square:\n"
        "  expect value as number.\n"
        "  return value times value.\n\n"
        "Set result to 3, then increment, and square.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    assert statement.expression.name == "square"
