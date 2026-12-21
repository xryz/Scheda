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


def test_parses_map_field_access_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {\"name\": \"ClearText\"}.\n"
        "Set name to payload[\"name\"].\n"
    )

    statement = program.statements[1]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.MapAccess)
    assert statement.expression.key == "name"
    assert isinstance(statement.expression.collection, nodes.Identifier)
    assert statement.expression.collection.name == "payload"


def test_rejects_non_string_map_access_key() -> None:
    with pytest.raises(ClearTextError) as error:
        parse_source(
            "using core.\n"
            "using io.\n\n"
            "Set payload to {\"name\": \"ClearText\"}.\n"
            "Set name to payload[0].\n"
        )

    assert error.value.code == "CT1001"
    assert "Map field access keys must be string literals." in error.value.message


def test_parses_record_literal_with_identifier_keys() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {line: \"A1\", status: {ok: true}}.\n"
    )

    statement = program.statements[0]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.MapLiteral)
    assert statement.expression.entries[0][0] == "line"
    assert statement.expression.entries[1][0] == "status"
    nested = statement.expression.entries[1][1]
    assert isinstance(nested, nodes.MapLiteral)
    assert nested.entries[0][0] == "ok"


def test_parses_record_literals_inside_list_literal() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Set rows to [{line: \"A1\", status: \"stable\"}, {line: \"B1\", status: \"watch\"}].\n"
    )

    statement = program.statements[0]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.ListLiteral)
    assert len(statement.expression.items) == 2
    first = statement.expression.items[0]
    assert isinstance(first, nodes.MapLiteral)
    assert first.entries[0][0] == "line"
    assert first.entries[1][0] == "status"


def test_parses_try_otherwise_statement() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Try:\n"
        "  Show \"attempt\".\n"
        "Otherwise:\n"
        "  Show \"fallback\".\n"
    )

    statement = program.statements[0]
    assert isinstance(statement, nodes.TryStatement)
    assert len(statement.try_body) == 1
    assert len(statement.otherwise_body) == 1


def test_rejects_try_without_otherwise_block() -> None:
    with pytest.raises(ClearTextError) as error:
        parse_source(
            "using core.\n"
            "using io.\n\n"
            "Try:\n"
            "  Show \"attempt\".\n"
        )

    assert error.value.code == "CT1001"
    assert "`Try` requires an `Otherwise:` block." in error.value.message


def test_parses_with_statement() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {line: \"A1\"}.\n"
        "With payload as active_payload:\n"
        "  Set line to method get on active_payload with \"line\".\n"
        "  Show line.\n"
    )

    statement = program.statements[1]
    assert isinstance(statement, nodes.WithStatement)
    assert statement.binding_name == "active_payload"
    assert isinstance(statement.manager, nodes.Identifier)
    assert statement.manager.name == "payload"
    assert len(statement.body) == 2


def test_rejects_with_statement_without_binding_name() -> None:
    with pytest.raises(ClearTextError) as error:
        parse_source(
            "using core.\n"
            "using io.\n\n"
            "Set payload to {line: \"A1\"}.\n"
            "With payload:\n"
            "  Show \"x\".\n"
        )

    assert error.value.code == "CT1001"
    assert "Expected `With expression as name:`." in error.value.message


def test_parses_callback_function_reference_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n"
        "using webapps.\n\n"
        "To render status:\n"
        "  return \"ok\".\n\n"
        "Set app to make flask app using \"Demo\".\n"
        "Set app to add flask callback page using app, \"/status\", callback render status.\n"
    )

    statement = program.statements[2]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.FunctionCall)
    callback_arg = statement.expression.arguments[2]
    assert isinstance(callback_arg, nodes.FunctionReference)
    assert callback_arg.source_name == "render status"
    assert callback_arg.python_name == "render_status"


def test_parses_property_access_expression() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {line: \"A1\"}.\n"
        "Set line to property keys on payload.\n"
    )

    statement = program.statements[1]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.PropertyAccess)
    assert statement.expression.property_name == "keys"
    assert isinstance(statement.expression.collection, nodes.Identifier)
    assert statement.expression.collection.name == "payload"


def test_parses_method_call_expression_with_arguments() -> None:
    program = parse_source(
        "using core.\n"
        "using io.\n\n"
        "Set payload to {line: \"A1\"}.\n"
        "Set line to method get on payload with \"line\".\n"
    )

    statement = program.statements[1]
    assert isinstance(statement, nodes.SetStatement)
    assert isinstance(statement.expression, nodes.MethodCall)
    assert statement.expression.method_name == "get"
    assert len(statement.expression.arguments) == 1
    assert isinstance(statement.expression.arguments[0], nodes.StringLiteral)

def test_parser_accepts_zero_argument_multiword_call() -> None:
    program = parse_source("using core.\nusing stdlib.\n\nSet here to current directory.\n")
    set_statement = program.statements[0]
    assert isinstance(set_statement.expression, nodes.FunctionCall)
    assert set_statement.expression.name == "current directory"
    assert set_statement.expression.arguments == []

