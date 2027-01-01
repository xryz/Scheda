import json
from pathlib import Path

import pytest

from scheda.cli import main
from scheda.compiler import compile_source
from scheda.transpile_python import transpile_python_source


def test_transpile_python_source_supported_subset() -> None:
    result = transpile_python_source(
        "name = 'Kris'\n"
        "count = 2 + 3\n"
        "print(name)\n"
    )

    assert result.unsupported == ()
    assert "using core." in result.scheda
    assert "using io." in result.scheda
    assert 'Set name to "Kris".' in result.scheda
    assert "Set count to 2 plus 3." in result.scheda
    assert "Print name." in result.scheda


def test_transpile_python_source_reports_unsupported() -> None:
    result = transpile_python_source(
        "match value:\n"
        "    case 1:\n"
        "        pass\n"
    )

    assert result.unsupported
    assert result.unsupported[0].line == 1


def test_transpile_python_source_maps_while_break_continue() -> None:
    result = transpile_python_source(
        "i = 0\n"
        "while i < 5:\n"
        "    i += 1\n"
        "    if i == 2:\n"
        "        continue\n"
        "    if i == 4:\n"
        "        break\n"
        "    print(i)\n"
    )

    assert result.unsupported == ()
    assert "Repeat while i is less than 5:" in result.scheda
    assert "continue." in result.scheda
    assert "break." in result.scheda


def test_transpile_python_source_maps_supported_imports_to_usings() -> None:
    result = transpile_python_source(
        "import numpy as np\n"
        "from pathlib import Path\n"
        "count = 3\n"
    )

    assert result.unsupported == ()
    assert "using stdlib." in result.scheda
    assert "Set count to 3." in result.scheda


def test_transpile_python_source_reports_unknown_import_module() -> None:
    result = transpile_python_source(
        "import not_real_package\n"
        "count = 3\n"
        "used = not_real_package.value\n"
    )

    assert result.unsupported
    assert result.unsupported[0].line == 1
    assert "Unsupported import module" in result.unsupported[0].message
    assert "Set count to 3." in result.scheda


def test_cli_transpile_python_json_reports_unsupported_when_partial_disallowed(
    tmp_path: Path, capsys
) -> None:
    source_path = tmp_path / "input.py"
    source_path.write_text(
        "match value:\n"
        "    case 1:\n"
        "        pass\n",
        encoding="utf-8",
    )

    exit_code = main(["transpile-python", str(source_path), "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert exit_code == 1
    assert payload["ok"] is False
    assert payload["error"]["code"] == "CTP2003"
    assert payload["unsupported"]


def test_transpile_python_source_supports_function_if_return_and_for() -> None:
    result = transpile_python_source(
        "def score(label, value):\n"
        "    if value > 10:\n"
        "        return label\n"
        "    else:\n"
        "        return 'low'\n"
        "\n"
        "for item in [1, 2, 3]:\n"
        "    print(item)\n"
    )

    assert result.unsupported == ()
    assert "To score:" in result.scheda
    assert "expect label as unknown." in result.scheda
    assert "expect value as unknown." in result.scheda
    assert "If value is greater than 10:" in result.scheda
    assert "return label." in result.scheda
    assert 'return "low".' in result.scheda
    assert "Repeat for each item in [1, 2, 3]:" in result.scheda


def test_transpile_python_source_supports_local_function_default_arguments() -> None:
    result = transpile_python_source(
        "def format_metric(value, unit='ms', precision=2):\n"
        "    return value\n"
        "\n"
        "row = format_metric(5)\n"
        "explicit = format_metric(5, 's')\n"
    )

    assert result.unsupported == ()
    assert "To format metric:" in result.scheda
    assert "Set row to format metric using 5, \"ms\", and 2." in result.scheda
    assert "Set explicit to format metric using 5, \"s\", and 2." in result.scheda


def test_transpile_python_source_uses_comma_call_arguments() -> None:
    result = transpile_python_source(
        "total = add_numbers(1, 2, right=3)\n"
    )

    assert result.unsupported == ()
    assert "Set total to add numbers using 1, 2, and right as 3." in result.scheda


def test_transpile_python_source_lowers_bare_call_statement_to_assignment() -> None:
    result = transpile_python_source(
        "run_web_app(8080)\n"
    )

    assert result.unsupported == ()
    assert "Call run web app using 8080." in result.scheda


def test_transpile_python_source_supports_print_file_destination() -> None:
    result = transpile_python_source(
        "print(name, file=out_stream)\n"
    )

    assert result.unsupported == ()
    assert "Show name in out_stream." in result.scheda


def test_transpile_python_source_print_file_console_maps_to_print_alias() -> None:
    result = transpile_python_source(
        "print(name, file='console')\n"
    )

    assert result.unsupported == ()
    assert "Print name." in result.scheda


def test_transpile_python_source_renders_nested_unary_calls_as_composition() -> None:
    result = transpile_python_source(
        "value = square(increment(3))\n"
    )

    assert result.unsupported == ()
    assert "Set value to 3, increment, square." in result.scheda


def test_transpile_python_source_normalizes_range_calls_to_core_vocab() -> None:
    result = transpile_python_source(
        "numbers = range(1, 3)\n"
        "fallback = range(3)\n"
    )

    assert result.unsupported == ()
    assert "Set numbers to range numbers step using 1, 3, and 1." in result.scheda
    assert "Set fallback to range numbers step using 0, 3, and 1." in result.scheda


def test_transpile_python_source_supports_range_step_form() -> None:
    result = transpile_python_source(
        "numbers = range(1, 10, 2)\n"
    )

    assert result.unsupported == ()
    assert "range numbers step using 1, 10, and 2" in result.scheda


def test_transpile_python_source_supports_tuple_and_dict_literals() -> None:
    result = transpile_python_source(
        "items = ('a', 'b', 3)\n"
        "record = {'name': 'Kris', 'count': 3, 'items': items}\n"
    )

    assert result.unsupported == ()
    assert 'Set items to tuple from using ["a", "b", 3].' in result.scheda
    assert 'Set record to {"name": "Kris", "count": 3, "items": items}.' in result.scheda


def test_transpile_python_source_supports_augmented_assignment() -> None:
    result = transpile_python_source(
        "count = 2\n"
        "count += 3\n"
        "count *= 2\n"
    )

    assert result.unsupported == ()
    assert "Set count to 2." in result.scheda
    assert "Set count to count plus 3." in result.scheda
    assert "Set count to count times 2." in result.scheda


def test_transpile_python_source_supports_unary_plus_and_minus_when_safe() -> None:
    result = transpile_python_source(
        "value = -count\n"
        "same = +count\n"
    )

    assert result.unsupported == ()
    assert "Set value to 0 minus count." in result.scheda
    assert "Set same to count." in result.scheda


def test_transpile_python_source_supports_non_string_dict_keys() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "record = {1: 'value'}\n"
    )
    assert result.unsupported == ()
    assert "map put key using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["record"] == {1: "value"}


def test_transpile_python_source_hoists_unary_minus_operand() -> None:
    result = transpile_python_source(
        "a = 1\n"
        "b = 2\n"
        "value = -(a + b)\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_op_3_8_x to a plus b." in result.scheda
    assert "Set __ct_val_3_8 to 0 minus __ct_op_3_8_x." in result.scheda


def test_transpile_python_source_lowers_augmented_assignment_slice_target() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "items = [1, 2]\n"
        "items[0:1] += [9]\n",
        verify=True,
    )

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["items"] == [1, 9, 2]


def test_cli_transpile_python_writes_output_with_allow_partial(tmp_path: Path) -> None:
    source_path = tmp_path / "input.py"
    source_path.write_text(
        "name = 'Kris'\n"
        "for item in [1, 2, 3]:\n"
        "    print(item)\n",
        encoding="utf-8",
    )

    exit_code = main(["transpile-python", str(source_path), "--allow-partial"])
    output_path = source_path.with_suffix(".ct")

    assert exit_code == 0
    assert output_path.exists()
    output = output_path.read_text(encoding="utf-8")
    assert 'Set name to "Kris".' in output


def test_transpile_python_source_supports_try_and_with() -> None:
    result = transpile_python_source(
        "def load(handle):\n"
        "    try:\n"
        "        with handle as item:\n"
        "            return item\n"
        "    except Exception as error:\n"
        "        return 0\n"
    )

    assert result.unsupported == ()
    assert "To load:" in result.scheda
    assert "  Try:" in result.scheda
    assert "    With handle as item:" in result.scheda
    assert "  Otherwise with error:" in result.scheda


def test_transpile_python_source_lowers_nested_finally_exit() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def run():\n"
        "    value = 1\n"
        "    try:\n"
        "        try:\n"
        "            return value\n"
        "        finally:\n"
        "            value = 2\n"
        "    finally:\n"
        "        value = 3\n",
        verify=True,
    )

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == 1


def test_transpile_python_source_supports_procedure_without_return() -> None:
    result = transpile_python_source(
        "def greet(name):\n"
        "    print(name)\n"
    )

    assert result.unsupported == ()
    assert "To greet:" in result.scheda
    assert "Print name." in result.scheda


def test_transpile_python_source_supports_method_property_and_map_access() -> None:
    result = transpile_python_source(
        "def run(obj, payload):\n"
        "    status = obj.get('status')\n"
        "    label = payload['name']\n"
        "    size = len(obj.items)\n"
        "    obj.close()\n"
        "    return status\n"
    )

    assert result.unsupported == ()
    assert 'Set status to method get on obj with "status".' in result.scheda
    assert 'Set label to payload["name"].' in result.scheda
    assert "Set __ct_arg_4_11_0 to property items on obj." in result.scheda
    assert "Set size to length of using __ct_arg_4_11_0." in result.scheda
    assert "Call method close on obj." in result.scheda


def test_transpile_python_source_skips_docstrings_pass_and_supports_annotations() -> None:
    result = transpile_python_source(
        "\"\"\"Module docstring.\"\"\"\n"
        "def run(value: int) -> int:\n"
        "    \"\"\"Doc.\"\"\"\n"
        "    pass\n"
        "    total: int = value\n"
        "    return total\n"
    )

    assert result.unsupported == ()
    assert "Doc." not in result.scheda
    assert "Set total to value." in result.scheda


def test_transpile_python_source_supports_keyword_only_arguments() -> None:
    result = transpile_python_source(
        "def run(value, *, flag):\n"
        "    return flag\n"
    )

    assert result.unsupported == ()
    assert "expect value as unknown." in result.scheda
    assert "expect flag as unknown." in result.scheda


def test_transpile_python_source_supports_boolean_conditions_and_comparators() -> None:
    result = transpile_python_source(
        "def run(a, b, c):\n"
        "    if a and b and c != 0:\n"
        "        return 1\n"
        "    if not a or b >= 2:\n"
        "        return 2\n"
        "    assert a <= 3, \"a too large\"\n"
        "    return 0\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "__ct_cond_2" in result.scheda
    assert "differs using" in result.scheda
    assert "at least using" in result.scheda
    assert "Set __ct_assert_ok_6 to halt using \"a too large\"." in result.scheda


def test_transpile_python_source_supports_none_checks() -> None:
    result = transpile_python_source(
        "def run(value):\n"
        "    if value is None:\n"
        "        return 0\n"
        "    if value is not None:\n"
        "        assert value is not None\n"
        "        return 1\n"
        "    return 2\n"
    )

    assert result.unsupported == ()
    assert "If same cell using value and nil:" in result.scheda
    assert "same cell using value and nil" in result.scheda


def test_transpile_python_source_supports_none_subscript_and_simple_boolop() -> None:
    result = transpile_python_source(
        "def run(items, index, ready, visible):\n"
        "    source = None\n"
        "    target = items[index]\n"
        "    enabled = ready and visible\n"
        "    return target\n"
    )

    assert result.unsupported == ()
    assert "Set source to nil." in result.scheda
    assert "item at using items and index" in result.scheda
    assert "using reverse." in result.scheda
    assert "both value using ready and visible" in result.scheda


def test_transpile_python_source_supports_conditional_expressions() -> None:
    result = transpile_python_source(
        "def choose(value, flag):\n"
        "    label = \"high\" if value > 10 else \"low\"\n"
        "    return label if flag else \"none\"\n"
    )

    assert result.unsupported == ()
    assert 'If value is greater than 10:' in result.scheda
    assert 'Set __ct_val_2_4 to "high".' in result.scheda
    assert 'Set __ct_val_2_4 to "low".' in result.scheda
    assert "Set label to __ct_val_2_4." in result.scheda
    assert 'return "none".' in result.scheda


def test_transpile_python_source_supports_membership_and_boolean_identity() -> None:
    result = transpile_python_source(
        "def run(items, item, flag):\n"
        "    if item in items and flag is True:\n"
        "        return 1\n"
        "    if item not in items:\n"
        "        assert flag is not False\n"
        "        return 2\n"
        "    return 0\n"
    )

    assert result.unsupported == ()
    assert "includes item using" in result.scheda
    assert "flag is equal to true" in result.scheda
    assert "using reverse." in result.scheda


def test_transpile_python_source_supports_fstrings_and_text_helpers() -> None:
    result = transpile_python_source(
        "def describe(value, items):\n"
        "    label = str(value)\n"
        "    count = len(items)\n"
        "    message = f\"value: {value}!\"\n"
        "    return message\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "Set label to text of using value." in result.scheda
    assert "Set count to length of using items." in result.scheda
    assert 'join text using ["value: ", text of using value, "!"] and "".' in result.scheda


def test_transpile_python_source_supports_tuple_unpacking_and_chained_assignment() -> None:
    result = transpile_python_source(
        "def split(pair):\n"
        "    left, right = pair\n"
        "    first = second = 0\n"
        "    return left\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "Set __ct_unpack_2 to pair." in result.scheda
    assert "Set left to item at using __ct_unpack_2 and 0." in result.scheda
    assert "Set right to item at using __ct_unpack_2 and 1." in result.scheda
    assert "Set __ct_unpack_3 to 0." in result.scheda
    assert "Set first to __ct_unpack_3." in result.scheda
    assert "Set second to __ct_unpack_3." in result.scheda


def test_transpile_python_source_handles_empty_blocks_with_noop() -> None:
    result = transpile_python_source(
        "def run(flag):\n"
        "    if flag:\n"
        "        pass\n"
        "    while False:\n"
        "        pass\n"
        "    return 0\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_noop_2 to 0." in result.scheda
    assert "Set __ct_noop_4 to 0." in result.scheda


def test_transpile_python_source_supports_for_unpacking_and_multi_with() -> None:
    result = transpile_python_source(
        "def run(pairs, first, second):\n"
        "    total = 0\n"
        "    for key, value in pairs:\n"
        "        total += value\n"
        "    with first as a, second:\n"
        "        return a\n"
        "    return total\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "Repeat for each __ct_item_3 in pairs:" in result.scheda
    assert "Set key to item at using __ct_item_3 and 0." in result.scheda
    assert "Set value to item at using __ct_item_3 and 1." in result.scheda
    assert "With first as a:" in result.scheda
    assert "With second as __ct_with_5_1:" in result.scheda


def test_transpile_python_source_supports_simple_comprehensions_and_builtins() -> None:
    result = transpile_python_source(
        "def run(items):\n"
        "    doubled = [x * 2 for x in items]\n"
        "    positive = {x: x for x in items if x > 0}\n"
        "    copy = list(items)\n"
        "    return [x + 1 for x in items]\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "Repeat for each x in items:" in result.scheda
    assert "Set __ct_atom_2_15 to x times 2." in result.scheda
    assert "Set __ct_comp_2 to list with using __ct_comp_2 and __ct_atom_2_15." in result.scheda
    assert "Set __ct_comp_3 to map with using __ct_comp_3 and x and x." in result.scheda
    assert "If x is greater than 0:" in result.scheda
    assert "Set copy to list from using items." in result.scheda
    assert "return __ct_comp_5." in result.scheda


def test_transpile_python_source_supports_subscript_assignment() -> None:
    result = transpile_python_source(
        "def run(mapping, items):\n"
        "    mapping[\"k\"] = 3\n"
        "    items[0] = 7\n"
        "    return mapping\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert 'Set mapping to map put using mapping and "k" and 3.' in result.scheda
    assert "Set items to put item using items and 0 and 7." in result.scheda


def test_transpile_python_source_supports_attribute_assignment() -> None:
    result = transpile_python_source(
        "def run(payload):\n"
        "    payload.status = \"ready\"\n"
        "    return payload\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert 'Set property status on payload to "ready".' in result.scheda


def test_transpile_python_source_supports_set_literals_and_set_comprehensions() -> None:
    result = transpile_python_source(
        "def run(items):\n"
        "    unique = {1, 2, 2}\n"
        "    chosen = {x for x in items if x > 0}\n"
        "    return chosen\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "Set unique to set from using [1, 2, 2]." in result.scheda
    assert "Set __ct_comp_3 to set from using []." in result.scheda
    assert "Set __ct_comp_3 to set with using __ct_comp_3 and x." in result.scheda


def test_transpile_python_source_supports_fstring_format_specs_and_repr() -> None:
    result = transpile_python_source(
        "def run(value):\n"
        "    rounded = f\"{value:.2f}\"\n"
        "    shown = f\"{value!r}\"\n"
        "    return rounded\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert 'format value using value and ".2f"' in result.scheda
    assert "representation of using value" in result.scheda


def test_transpile_python_source_supports_method_keyword_arguments() -> None:
    result = transpile_python_source(
        "def run(logger, message):\n"
        "    logger.debug(message, exc_info=True)\n"
        "    return 0\n"
    )

    assert result.unsupported == ()
    assert "Call method debug on logger with message, exc_info as true." in result.scheda


def test_transpile_python_source_lowers_call_argument_preludes() -> None:
    result = transpile_python_source(
        "def run(conn, targets, flag):\n"
        "    conn.executemany(\"DELETE\", [(sid,) for sid in targets])\n"
        "    logging.basicConfig(level=logging.DEBUG if flag else logging.INFO)\n"
        "    return call(3 if flag else 4)\n"
    )

    assert result.unsupported == ()
    assert "Repeat for each sid in targets:" in result.scheda
    assert "Call method executemany on __ct_recv_2_4" in result.scheda
    assert "with level as __ct_arg_3_4_0" in result.scheda
    assert "return call using __ct_arg_4_11_0." in result.scheda


def test_transpile_python_source_lowers_container_element_preludes() -> None:
    result = transpile_python_source(
        "def run(flag, items):\n"
        "    messages.append({\"role\": \"user\" if flag else \"assistant\", "
        "\"vals\": [x * 2 for x in items]})\n"
        "    return {\"ok\": flag is True}\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_el_2_20_0" in result.scheda
    assert "Repeat for each x in items:" in result.scheda
    assert "return {\"ok\": flag is equal to true}." in result.scheda


def test_transpile_python_source_lowers_boolean_conditions_in_values() -> None:
    result = transpile_python_source(
        "def run(value, mapping, ready, active, flag):\n"
        "    all_ok = ready and active and flag\n"
        "    present = value is not None\n"
        "    missing = value not in mapping\n"
        "    return all_ok\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "Set __ct_val_2_13 to ready." in result.scheda
    assert "both value using __ct_val_2_13 and __ct_val_2_13_1" in result.scheda
    assert "different cell using value and nil" in result.scheda
    assert "excludes item using mapping and value" in result.scheda


def test_transpile_python_source_supports_closed_lambdas_as_callbacks() -> None:
    result = transpile_python_source(
        "def run(items):\n"
        "    ordered = sorted(items, key=lambda x: x)\n"
        "    logger.info(\"ok\", filter=lambda item: item)\n"
        "    return ordered\n"
    )

    assert result.unsupported == ()
    assert "callback __ctlambda1" in result.scheda
    assert "To __ctlambda1:" in result.scheda
    assert "expect x as unknown." in result.scheda
    assert "To __ctlambda2:" in result.scheda


def test_transpile_python_source_supports_extra_binary_operators() -> None:
    result = transpile_python_source(
        "def run(a, b):\n"
        "    q = a // b\n"
        "    r = a % b\n"
        "    p = a ** b\n"
        "    bits = a & b | (a ^ b)\n"
        "    inv = ~a\n"
        "    return q\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "floor divide using" in result.scheda
    assert "modulo using" in result.scheda
    assert "power of using" in result.scheda
    assert "bitwise and using" in result.scheda
    assert "bitwise not using" in result.scheda


def test_transpile_python_source_supports_nested_not_in_and_is_not_none() -> None:
    result = transpile_python_source(
        "def run(value, mapping, ok):\n"
        "    if ok and value not in mapping:\n"
        "        return 1\n"
        "    if value is not None or ok:\n"
        "        return 2\n"
        "    return 0\n"
    )

    assert result.unsupported == ()
    assert "excludes item using" in result.scheda
    assert "different cell using" in result.scheda


def test_transpile_python_source_lowers_complex_fstring_expressions() -> None:
    result = transpile_python_source(
        "def run(targets, value):\n"
        "    scope = f\"session_id IN ({','.join('?' * len(targets))}) AND value={value:.2f}\"\n"
        "    return scope\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_recv_2_30" in result.scheda
    assert "length of using targets" in result.scheda
    assert "text of using __ct_fstr_2_12_0" in result.scheda
    assert 'format value using __ct_fstr_2_12_1 and ".2f"' in result.scheda


def test_transpile_python_source_supports_multi_generator_comprehensions() -> None:
    result = transpile_python_source(
        "def run(items):\n"
        "    return [x + y for x in items if x > 0 if x < 10 for y in range(x)]\n"
    )

    assert result.unsupported == ()
    assert "Repeat for each x in items:" in result.scheda
    assert "Repeat for each y in range numbers step using 0, x, and 1:" in result.scheda
    assert "If x is greater than 0:" in result.scheda
    assert "If x is less than 10:" in result.scheda


def test_transpile_python_source_uses_atomic_temps_in_comprehensions() -> None:
    result = transpile_python_source(
        "def run(items):\n"
        "    return [len(x.strip()) for x in items if x]\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_arg_2_12_0 to trim text using x." in result.scheda
    assert "Set __ct_atom_2_12 to length of using __ct_arg_2_12_0." in result.scheda
    assert "list with using __ct_comp_2 and __ct_atom_2_12" in result.scheda


def test_transpile_python_source_supports_generators_and_aggregates() -> None:
    result = transpile_python_source(
        "def run(items, flags):\n"
        "    total = sum(x * x for x in items)\n"
        "    joined = \",\".join(x for x in items if x)\n"
        "    if any(flag for flag in flags):\n"
        "        return total\n"
        "    return len(joined)\n"
    )

    assert result.unsupported == ()
    assert "sum numbers using" in result.scheda
    assert "check any using" in result.scheda


def test_transpile_python_source_supports_chained_comparisons() -> None:
    result = transpile_python_source(
        "def run(x, items):\n"
        "    if 0 <= x < len(items):\n"
        "        return True\n"
        "    return False\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_chain_2_7 to conjunction using" in result.scheda
    assert "at most using __ct_cmp_2_7_0 and __ct_cmp_2_7_1" in result.scheda


def test_transpile_python_source_supports_expression_assert_messages_and_future_imports() -> None:
    result = transpile_python_source(
        "from __future__ import annotations\n"
        "def run(x):\n"
        "    assert x > 0, f\"bad value: {x}\"\n"
        "    return x\n"
    )

    assert result.unsupported == ()
    assert "using core." in result.scheda
    assert "Set __ct_assert_msg_3 to" in result.scheda
    assert "Set __ct_assert_ok_3 to halt using __ct_assert_msg_3." in result.scheda


def test_transpile_python_source_supports_multi_argument_print() -> None:
    result = transpile_python_source(
        "def run(x):\n"
        "    print()\n"
        "    print(x, x + 1, sep=\"|\")\n"
    )

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert 'Print "".' in result.scheda
    assert "Set __ct_print_3_0 to x." in result.scheda
    assert "Set __ct_print_3_1 to x plus 1." in result.scheda
    assert 'Print join text using [text of using __ct_print_3_0, "|", text of using __ct_print_3_1] and "".' in result.scheda


def test_transpile_python_source_lowers_complex_print_arguments_in_prelude() -> None:
    result = transpile_python_source(
        "def run(items):\n"
        "    print(len(items), \"!\")\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_print_2_0 to length of using items." in result.scheda
    assert 'Print join text using [text of using __ct_print_2_0, " ", text of using __ct_print_2_1] and "".' in result.scheda


def test_transpile_python_source_supports_nested_assignment_targets() -> None:
    result = transpile_python_source(
        "def run(server, runner, session):\n"
        "    server._sessions[\"sid\"] = session\n"
        "    runner.session_store.load_transcript.return_value = []\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_target_2_0 to property _sessions on server." in result.scheda
    assert "Call put entry using __ct_target_2_0, \"sid\", and session." in result.scheda
    assert "property load_transcript on __ct_target_3_0" in result.scheda


def test_transpile_python_source_supports_identity_comparisons_and_not_list_conditions() -> None:
    result = transpile_python_source(
        "def run(a, b, messages):\n"
        "    assert a is b\n"
        "    assert a is not b\n"
        "    assert not [call for call in messages if call == a]\n"
    )

    assert result.unsupported == ()
    assert "same cell using __ct_cmp_2_11_l and __ct_cmp_2_11_r" in result.scheda
    assert "different cell using __ct_cmp_3_11_l and __ct_cmp_3_11_r" in result.scheda
    assert "If __ct_cond_4:" in result.scheda


def test_transpile_python_source_supports_walrus_expressions() -> None:
    result = transpile_python_source(
        "def run(ledger):\n"
        "    if remote := ledger():\n"
        "        return remote\n"
        "    return None\n"
    )

    assert result.unsupported == ()
    assert "Set remote to invoke callback using ledger and []." in result.scheda
    assert "If check any using [remote]:" in result.scheda


def test_transpile_python_source_supports_bytes_literals() -> None:
    result = transpile_python_source(
        "def run(data):\n"
        "    if data == b\"\\x00\":\n"
        "        return True\n"
        "    return len(b\"abc\")\n"
    )

    assert result.unsupported == ()
    assert "using stdlib." in result.scheda
    assert 'bytes from hex using "00"' in result.scheda
    assert 'bytes from hex using "616263"' in result.scheda


def test_transpile_python_source_lowers_complex_for_and_with_expressions() -> None:
    result = transpile_python_source(
        "def run(items, factory):\n"
        "    for x in factory(len(items), 2):\n"
        "        print(x)\n"
        "    with factory(len(items), 2) as ctx:\n"
        "        print(ctx)\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_arg_2_13_0 to length of using items." in result.scheda
    assert (
        "Repeat for each x in invoke callback using factory and "
        "[__ct_arg_2_13_0, __ct_arg_2_13_1]:"
    ) in result.scheda
    assert (
        "With invoke callback using factory and [__ct_arg_4_9_0, __ct_arg_4_9_1] as ctx:"
    ) in result.scheda


def test_transpile_python_source_supports_simple_raise() -> None:
    result = transpile_python_source(
        "def run(x, name):\n"
        "    if x < 0:\n"
        "        raise ValueError(f\"bad {name}: {x}\")\n"
        "    return x\n"
    )

    assert result.unsupported == ()
    assert "Set __ct_raise_msg_3 to join text using" in result.scheda
    assert "Set __ct_raise_3 to halt using __ct_raise_msg_3." in result.scheda


def test_transpile_python_source_supports_empty_set_constructor() -> None:
    result = transpile_python_source("seen = set()\n")
    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert "Set seen to set from using []." in result.scheda


def test_transpile_python_source_skips_unused_unsupported_imports() -> None:
    result = transpile_python_source(
        "import os\n"
        "from typing import List\n"
        "value = 1\n"
    )
    assert result.unsupported == ()
    assert "Set value to 1." in result.scheda


def test_transpile_python_source_supports_custom_exception_raise() -> None:
    result = transpile_python_source(
        "def run():\n"
        "    raise RuntimeStoreError(\"invalid_params\")\n"
    )
    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    assert 'Set __ct_raise_2 to halt using "invalid_params".' in result.scheda


def test_transpile_python_source_skips_annotation_only_imports() -> None:
    result = transpile_python_source(
        "from typing import List\n"
        "def run(x: List[int]) -> List[int]:\n"
        "    return x\n"
    )
    assert result.unsupported == ()
    assert "To run:" in result.scheda
    assert "expect x as unknown." in result.scheda


def test_transpile_python_source_supports_collection_spreads() -> None:
    result = transpile_python_source(
        "def run(base, extra, left, right):\n"
        "    merged = {**base, \"k\": 1, **extra}\n"
        "    combined = [*left, 0, *right]\n"
        "    unioned = {*left, *right}\n"
        "    return merged, combined, unioned\n"
    )
    assert result.unsupported == ()
    assert "Set __ct_map_2_13 to map merge using __ct_map_2_13 and __ct_el_2_13_0." in result.scheda
    assert "Set __ct_list_3_15 to list join using __ct_list_3_15 and __ct_el_3_15_0." in result.scheda
    assert "Set __ct_set_4_14 to set union using __ct_set_4_14 and __ct_el_4_14_0." in result.scheda


def test_transpile_python_source_expands_literal_call_spreads() -> None:
    result = transpile_python_source(
        "def run(obj):\n"
        "    obj.fn(*[1, 2], **{\"k\": 3, \"z\": 4})\n"
    )
    assert result.unsupported == ()
    assert "method fn on __ct_recv_2_4 with" in result.scheda
    assert "k as __ct_arg_2_4_2" in result.scheda
    assert "z as __ct_arg_2_4_3" in result.scheda


def test_transpile_python_source_lowers_single_typed_except_with_comment() -> None:
    result = transpile_python_source(
        "def run(value):\n"
        "    try:\n"
        "        return int(value)\n"
        "    except ValueError as exc:\n"
        "        return 0\n"
    )
    assert result.unsupported == ()
    assert "handler type ValueError is not enforced" in result.scheda
    assert "Otherwise with exc:" in result.scheda


def test_transpile_python_source_lowers_slice_subscripts() -> None:
    result = transpile_python_source(
        "def head(text):\n"
        "    return text[:3]\n"
        "def tail(text):\n"
        "    return text[2:]\n"
        "def neg(text):\n"
        "    return text[:-1]\n"
        "def step(text):\n"
        "    return text[::2]\n"
    )
    assert "slice of using text and nil and 3." in result.scheda
    assert "slice of using text and 2 and nil." in result.scheda
    assert "Set __ct_sub_6_11_hi to 0 minus 1." in result.scheda
    assert "slice of using __ct_sub_6_11_c and nil and __ct_sub_6_11_hi." in result.scheda
    assert "slice step of using text and nil and nil and 2." in result.scheda
    assert not result.unsupported


def test_transpile_python_source_keeps_leading_underscore_function_names() -> None:
    result = transpile_python_source(
        "def _get_row(value):\n"
        "    return value\n"
        "def _helper_():\n"
        "    return 1\n"
        "def public(value):\n"
        "    return _get_row(value)\n"
    )
    assert result.unsupported == ()
    assert "To _get_row:" in result.scheda
    assert "To _helper_:" in result.scheda
    assert "To public:" in result.scheda
    assert "return _get_row using value." in result.scheda


def test_transpile_python_source_hoists_operator_arguments_and_preserves_precedence() -> None:
    result = transpile_python_source(
        "def add(a, b):\n"
        "    return a + b\n"
        "def calc(a, b, c):\n"
        "    return (a + b) * c\n"
        "def run():\n"
        "    return add(1, 2 * 3)\n"
    )
    assert result.unsupported == ()
    namespace: dict = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == 7
    assert namespace["calc"](1, 2, 3) == 9


def test_transpile_python_source_roundtrips_values_truthiness_and_globals() -> None:
    result = transpile_python_source(
        "LIMIT = 3\n"
        "def name_or(user):\n"
        "    return user or \"anonymous\"\n"
        "def run(items, value):\n"
        "    if value:\n"
        "        return len(items) + LIMIT\n"
        "    return isinstance(value, str) or max(1, LIMIT)\n"
    )
    assert result.unsupported == ()
    namespace: dict = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["name_or"]("") == "anonymous"
    assert namespace["name_or"]("kris") == "kris"
    assert namespace["run"]([1, 2], True) == 5
    assert namespace["run"]([], "") is True


def test_transpile_python_source_roundtrips_method_keyword_arguments() -> None:
    result = transpile_python_source(
        "def f(obj, value):\n"
        "    return obj.get('k', default=value)\n"
    )
    assert result.unsupported == ()
    class Box:
        def get(self, key, default=None):
            return default

    namespace: dict = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["f"](Box(), 9) == 9


def test_transpile_python_source_roundtrips_text_methods_and_builtin_callbacks() -> None:
    result = transpile_python_source(
        "def shape(text, words, numbers):\n"
        "    cleaned = text.strip().lower().replace(\"a\", \"b\")\n"
        "    joined = \",\".join([item.strip() for item in words])\n"
        "    total = sum(sorted(numbers))\n"
        "    return cleaned, joined, total\n"
        "def uses_callback(parser):\n"
        "    parser.add_argument(\"--n\", type=int)\n"
    )
    assert result.unsupported == ()
    assert "callback __ctcall_int" in result.scheda
    namespace: dict = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["shape"]("  A a  ", [" x ", "y"], [3, 1, 2]) == ("b b", "x,y", 6)


def test_transpile_python_source_verify_reports_generated_compile_errors() -> None:
    result = transpile_python_source(
        "def run(value):\n"
        "    return helper(value)\n",
        verify=True,
    )
    assert result.unsupported
    assert "does not compile" in result.unsupported[0].message
    ok = transpile_python_source(
        "def helper(value):\n"
        "    return value\n",
        verify=True,
    )
    assert ok.unsupported == ()


def test_transpile_python_source_hoists_ifexp_target_and_compiles() -> None:
    result = transpile_python_source(
        "def pick(flag):\n"
        "    nudge = 'yes' if flag else ''\n"
        "    return 'x' + nudge\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set __ct_val_2_4 to nil." in result.scheda
    assert "Set nudge to __ct_val_2_4." in result.scheda


def test_transpile_python_source_keeps_branch_assignments_visible() -> None:
    result = transpile_python_source(
        "def width_of(n):\n"
        "    try:\n"
        "        width = float(n)\n"
        "    except ValueError:\n"
        "        return 0\n"
        "    if width < 1024:\n"
        "        return width\n"
        "    return width\n",
        verify=True,
    )

    assert result.unsupported == ()


def test_transpile_python_source_lowers_list_append_to_rebinding() -> None:
    result = transpile_python_source(
        "def collect(items, value):\n"
        "    items.append(value)\n"
        "    return items\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set items to list with using items and value." in result.scheda


def test_transpile_python_source_lowers_getattr_to_attribute_helpers() -> None:
    result = transpile_python_source(
        "def read(obj):\n"
        "    return getattr(obj, 'name', None)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'attribute of or using obj, "name", and nil' in result.scheda


def test_transpile_python_source_lowers_fromkeys_object_and_reverse_sorted() -> None:
    result = transpile_python_source(
        "def build(keys):\n"
        "    marker = object()\n"
        "    table = dict.fromkeys(keys, 0)\n"
        "    ordered = sorted(keys, reverse=True)\n"
        "    return marker\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set marker to blank." in result.scheda
    assert "map from keys using keys, 0" in result.scheda
    assert "sorted items descending using keys" in result.scheda


def test_transpile_python_source_emits_callback_reference_for_local_function_value() -> None:
    result = transpile_python_source(
        "def _parse(value):\n"
        "    return value\n"
        "TABLE = {'parse': _parse}\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert '{"parse": callback _parse}' in result.scheda


def test_transpile_python_source_lowers_type_compare_conditions() -> None:
    result = transpile_python_source(
        "def check(value):\n"
        "    if type(value) is not int:\n"
        "        return False\n"
        "    return True\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "is integer using value is equal to false" in result.scheda


def test_transpile_python_source_lowers_str_format_with_keyword_arguments() -> None:
    result = transpile_python_source(
        "def greet(name):\n"
        "    return 'hello {name}!'.format(name=name)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "hello" in result.scheda


def test_transpile_python_source_fills_keyword_only_defaults_at_call_sites() -> None:
    result = transpile_python_source(
        "def make(label, *, unit='chars'):\n"
        "    return label + unit\n"
        "def run(label):\n"
        "    return make(label)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'unit as "chars"' in result.scheda


def test_transpile_python_source_reports_used_mapped_and_nested_imports() -> None:
    mapped = transpile_python_source(
        "import numpy\n"
        "def run(value):\n"
        "    return numpy.array(value)\n"
    )
    assert mapped.unsupported == ()
    assert 'module function using "numpy" and "array"' in mapped.scheda
    nested = transpile_python_source(
        "def run(data):\n"
        "    from numpy import array\n"
        "    return array(data)\n"
    )
    assert nested.unsupported == ()
    assert 'module function using "numpy" and "array"' in nested.scheda
    unmapped_nested = transpile_python_source(
        "def run():\n"
        "    from ftplib import FTP\n"
        "    return FTP()\n"
    )
    assert any("Unsupported import module" in pattern.message
               for pattern in unmapped_nested.unsupported)


def test_transpile_python_source_lowers_calling_function_parameters() -> None:
    result = transpile_python_source(
        "def run(factory, value):\n"
        "    return factory(value, 2)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "return invoke callback using factory and [value, 2]." in result.scheda


def test_transpile_python_source_maps_isinstance_tuples_and_float() -> None:
    result = transpile_python_source(
        "def check(value):\n"
        "    if isinstance(value, (int, float)):\n"
        "        return True\n"
        "    return isinstance(value, float)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "check any using [is integer using value, is float using value]" in result.scheda
    assert "is float using value" in result.scheda


def test_transpile_python_source_wraps_while_conditions_with_a_prelude() -> None:
    result = transpile_python_source(
        "def count(items):\n"
        "    index = 0\n"
        "    while index < len(items):\n"
        "        index += 1\n"
        "    return index\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Repeat while true:" in result.scheda
    assert "If __ct_cmp_3_10_l is less than __ct_cmp_3_10_r:" in result.scheda
    assert "break." in result.scheda


def test_transpile_python_source_lowers_sorted_by_key() -> None:
    result = transpile_python_source(
        "def by_a(row):\n"
        "    return row.get('a')\n"
        "def run(rows):\n"
        "    first = sorted(rows, key=lambda row: row.get('a'))\n"
        "    return sorted(rows, key=by_a, reverse=True)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "sorted items by using rows, and callback __ctlambda1" in result.scheda
    assert "sorted items descending by using rows, and callback by a" in result.scheda


def test_transpile_python_source_lowers_min_max_by_key() -> None:
    result = transpile_python_source(
        "def best(rows):\n"
        "    return max(rows, key=lambda row: row.get('score'))\n"
        "def worst(rows):\n"
        "    return min(rows, key=lambda row: row.get('score'))\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "largest item by using rows, and callback __ctlambda1" in result.scheda
    assert "smallest item by using rows, and callback __ctlambda2" in result.scheda


def test_transpile_python_source_maps_tuple_calls_to_tuple_from() -> None:
    result = transpile_python_source(
        "def freeze(values):\n"
        "    return tuple(values)\n"
        "def ordered(values):\n"
        "    return tuple(sorted(values))\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "return tuple from using values." in result.scheda
    assert "return values, sorted items, tuple from." in result.scheda


def test_transpile_python_source_lowers_calling_a_lambda_variable() -> None:
    result = transpile_python_source(
        "def run():\n"
        "    double = lambda value: value * 2\n"
        "    return double(4)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set double to callback __ctlambda1." in result.scheda
    assert "return invoke callback using double and [4]." in result.scheda


def test_transpile_python_source_translates_stdlib_module_calls() -> None:
    result = transpile_python_source(
        "import json\n"
        "import os\n"
        "import re\n"
        "import sys\n"
        "import time\n"
        "\n"
        "def run(text, folder, name):\n"
        "    started = time.time()\n"
        "    time.sleep(1)\n"
        "    path = os.path.join(folder, name)\n"
        "    found = re.search('[0-9]+', text)\n"
        "    value = json.loads(text)\n"
        "    print(sys.argv)\n"
        "    print(os.environ.get('X', 'd'))\n"
        "    if not os.path.exists(path):\n"
        "        sys.exit(1)\n"
        "    return json.dumps(value), found\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set started to unixtime." in result.scheda
    assert "Call sleep seconds using 1." in result.scheda
    assert "Set path to path join using folder, name." in result.scheda
    assert 'Set found to search regular expression using text, "[0-9]+".' in result.scheda
    assert "Set value to json value from text using text." in result.scheda
    assert "return tuple from using [json text using value, found]." in result.scheda
    assert "environment variable or" in result.scheda
    assert "finish with status using 1." in result.scheda


def test_transpile_python_source_translates_from_imports_and_argv() -> None:
    result = transpile_python_source(
        "from os.path import join\n"
        "from sys import argv\n"
        "\n"
        "def run(folder, name):\n"
        "    print(argv)\n"
        "    return join(folder, name)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "return path join using folder, name." in result.scheda
    assert "using stdlib." in result.scheda


def test_transpile_python_source_lowers_type_attributes() -> None:
    result = transpile_python_source(
        "def check(value):\n"
        "    return type(value).__name__\n"
        "def module_of(value):\n"
        "    return type(value).__module__\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "return type name using value." in result.scheda
    assert "return type module using value." in result.scheda


def test_transpile_python_source_lowers_compiled_regex_patterns() -> None:
    result = transpile_python_source(
        "import re\n"
        "\n"
        "_WORD = re.compile(r'[a-z]+', re.IGNORECASE | re.MULTILINE)\n"
        "\n"
        "def run(text):\n"
        "    if _WORD.search(text):\n"
        "        return _WORD.sub('X', text)\n"
        "    return _WORD.findall(text)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        'Set _WORD to compile regular expression with flags using "[a-z]+" and 10.'
        in result.scheda
    )
    assert "Set __ct_cond_6_7 to pattern search using _WORD, text." in result.scheda
    assert 'return pattern replace using _WORD, "X", and text.' in result.scheda
    assert "return pattern find all using _WORD, text." in result.scheda


def test_transpile_python_source_lowers_extended_string_methods() -> None:
    result = transpile_python_source(
        "def run(text):\n"
        "    parts = text.rsplit(' ', 1)\n"
        "    head = text.split(' ', 2)[0]\n"
        "    return text.count('a', 1, 4), parts, text.index('x')\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        'Set parts to split text from right limited using text and " " and 1.'
        in result.scheda
    )
    assert 'split text limited using text and " " and 2' in result.scheda
    assert 'count text between using text and "a" and 1 and 4' in result.scheda
    assert 'index of item using text and "x"' in result.scheda


def test_transpile_python_source_lowers_extend_and_list_augassign() -> None:
    result = transpile_python_source(
        "def run(items, more):\n"
        "    items.extend(more)\n"
        "    items += ['a']\n"
        "    return items\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set items to list joined using items and more." in result.scheda
    assert "Set items to list joined using items and [\"a\"]." in result.scheda


def test_transpile_python_source_lowers_text_repetition() -> None:
    result = transpile_python_source(
        "def rule(width):\n"
        "    return '-' * width\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'return repeat text using "-" and width.' in result.scheda


def test_transpile_python_source_lowers_bound_method_sort_keys() -> None:
    result = transpile_python_source(
        "EFFORT = ('none', 'low')\n"
        "\n"
        "def best(levels):\n"
        "    return max(levels, key=EFFORT.index)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "return largest item by using levels, and callback __ctlambda1." in result.scheda
    assert "return index of item using EFFORT and __ct_bound." in result.scheda


def test_transpile_python_source_lowers_lambdas_that_capture_enclosing_locals() -> None:
    result = transpile_python_source(
        "def build(prefix):\n"
        "    return sorted(['b', 'a'], key=lambda value: prefix + value)\n"
        "def run():\n"
        "    return build('x')\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "return prefix plus value." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["a", "b"]
    module_level = transpile_python_source(
        "_ROWS = ['b', 'a']\n"
        "\n"
        "def run():\n"
        "    return sorted(_ROWS, key=lambda row: row.lower())\n",
        verify=True,
    )
    assert module_level.unsupported == ()


def test_transpile_python_source_list_literal_with_bracket_escapes_compiles() -> None:
    result = transpile_python_source(
        "def run(text):\n"
        "    for wrapper in ('\\x1b[200~', '^[[201~'):\n"
        "        text = text.replace(wrapper, '')\n"
        "    return text\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'Repeat for each wrapper in tuple from using [' in result.scheda


def test_transpile_python_source_lowers_json_dumps_options() -> None:
    result = transpile_python_source(
        "import json\n"
        "\n"
        "def run(value):\n"
        "    simple = json.dumps(value, ensure_ascii=False)\n"
        "    styled = json.dumps(value, indent=2, sort_keys=True, default=str)\n"
        "    return simple, styled\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        "Set simple to json text options using value, false, false, nil, and nil."
        in result.scheda
    )
    assert (
        "Set styled to json text options using value, true, true, 2, "
        "and callback __ctcall_str." in result.scheda
    )


def test_transpile_python_source_lowers_regex_flags_split_and_finditer() -> None:
    result = transpile_python_source(
        "import re\n"
        "\n"
        "def run(text):\n"
        "    found = re.search('[a-z]+', text, re.IGNORECASE | re.MULTILINE)\n"
        "    parts = re.split('[,;]', text, 1)\n"
        "    return parts, found\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        'Set found to search regular expression with flags using text, "[a-z]+", and 10.'
        in result.scheda
    )
    assert 'split regular expression limited using text, "[,;]", and 1' in result.scheda


def test_transpile_python_source_lowers_startswith_tuple_arguments() -> None:
    result = transpile_python_source(
        "def run(text):\n"
        "    return text.startswith(('a', 'b'))\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'Set __ct_arg_2_11_0 to tuple from using ["a", "b"].' in result.scheda
    assert 'return text starts with any using __ct_recv_2_11 and __ct_arg_2_11_0.' in result.scheda
    from scheda.compiler import compile_source

    compiled = compile_source(result.scheda)
    namespace: dict[str, object] = {}
    exec(compile(compiled, "<scheda>", "exec"), namespace)
    run = namespace["run"]
    assert run("apple") is True
    assert run("berry") is True
    assert run("cat") is False


def test_transpile_python_source_reassigned_ifexp_target_compiles() -> None:
    result = transpile_python_source(
        "def trim(output, last):\n"
        "    line_end = output.find('\\n', last)\n"
        "    line_end = line_end + 1 if line_end != -1 else len(output)\n"
        "    return output[line_end:]\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set __ct_val_3_4 to nil." in result.scheda
    assert "Set __ct_val_3_4 to line_end plus 1." in result.scheda
    assert "Set line_end to __ct_val_3_4." in result.scheda


def test_transpile_python_source_hoists_hazardous_subscript_assignment_value() -> None:
    result = transpile_python_source(
        "def put(registry, raw):\n"
        "    registry['count'] = int(raw)\n"
        "    return registry\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        "Set __ct_sub_value_2_4 to to integer using raw." in result.scheda
    )
    assert (
        'Set registry to map put using registry and "count" and __ct_sub_value_2_4.'
        in result.scheda
    )


def test_transpile_python_source_composition_operand_in_compare_compiles() -> None:
    result = transpile_python_source(
        "def _lower_suffix(value):\n"
        "    return value\n"
        "def _strip_sidecar_marker(value):\n"
        "    return value\n"
        "def has_marker(suffix):\n"
        "    return _strip_sidecar_marker(_lower_suffix(suffix)) is not None\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        "Set __ct_cmp_6_11_l to suffix, _lower_suffix, _strip_sidecar_marker."
        in result.scheda
    )
    assert "different cell using __ct_cmp_6_11_l and __ct_cmp_6_11_r" in result.scheda


def test_transpile_python_source_lowers_removeprefix_and_removesuffix() -> None:
    result = transpile_python_source(
        "def clean(name):\n"
        "    return name.removeprefix('pre-').removesuffix('-old')\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "strip text suffix using" in result.scheda
    assert 'strip text prefix using name and "pre-"' in result.scheda


def test_transpile_python_source_lowers_name_main_guard() -> None:
    result = transpile_python_source(
        "def main():\n"
        "    return 1\n"
        "if __name__ == '__main__':\n"
        "    main()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'If modulename is equal to "__main__":' in result.scheda
    assert "using stdlib." in result.scheda


def test_transpile_python_source_fixes_bitwise_or_and_dict_union() -> None:
    from scheda.compiler import compile_source

    bitwise = transpile_python_source("def f(a, b):\n    return a | b\n", verify=True)
    assert bitwise.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile(compile_source(bitwise.scheda), "<scheda>", "exec"), namespace)
    assert namespace["f"](1, 2) == 3

    union = transpile_python_source(
        "def f(event):\n"
        "    return {k: v for k, v in event.items() if k != 'x'} | {'candidates': [1]}\n",
        verify=True,
    )
    assert union.unsupported == ()
    assert "map merge using" in union.scheda
    union_namespace: dict[str, object] = {}
    exec(
        compile(compile_source(union.scheda), "<scheda>", "exec"),
        union_namespace,
    )
    assert union_namespace["f"]({"a": 1, "x": 2}) == {"a": 1, "candidates": [1]}


def test_transpile_python_source_lowers_sys_stdin_iteration() -> None:
    result = transpile_python_source(
        "import sys\n"
        "def f():\n"
        "    for line in sys.stdin:\n"
        "        print(line)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "input text stream" in result.scheda


def test_transpile_python_source_lowers_environment_subscripts() -> None:
    result = transpile_python_source(
        "import os\n"
        "def f():\n"
        "    home = os.environ['HOME']\n"
        "    os.environ['HERMES_FLAG'] = '1'\n"
        "    return home\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'Set home to environment variable required using "HOME".' in result.scheda
    assert (
        'Call set environment variable using "HERMES_FLAG" and "1".' in result.scheda
    )


def test_transpile_python_source_keeps_unknown_list_items_usable() -> None:
    result = transpile_python_source(
        "def pick(steps):\n"
        "    candidates = [steps.get('a', {}), steps.get('b', {})]\n"
        "    for step in candidates:\n"
        "        if step.get('outcome') == 'ok':\n"
        "            return step\n"
        "    return {}\n",
        verify=True,
    )

    assert result.unsupported == ()


def test_transpile_python_source_lowers_stderr_printing_and_stream_writes() -> None:
    result = transpile_python_source(
        "import sys\n"
        "def f(value):\n"
        "    print('hi', value, file=sys.stderr)\n"
        "    sys.stderr.write('err')\n"
        "    sys.stdout.write('out')\n"
        "    print('msg', file=sys.stdout)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        'Set __ct_print_msg_3 to join text using [text of using __ct_print_3_0, " ", '
        'text of using __ct_print_3_1] and "".' in result.scheda
    )
    assert (
        'Set __ct_print_err_3 to join text using [__ct_print_msg_3, "\\n"] and "".'
        in result.scheda
    )
    assert "Call write error text using __ct_print_err_3." in result.scheda
    assert 'Call write error text using "err".' in result.scheda
    assert 'Call write output text using "out".' in result.scheda
    assert 'Print "msg".' in result.scheda


def test_transpile_python_source_lowers_dynamic_dict_keys() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def label(is_error, text):\n"
        "    return {'error' if is_error else 'output': text, 'truncated': True}\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set __ct_key_2_11_1 to __ct_val_2_12." in result.scheda
    assert "map put key using __ct_map_2_11 and __ct_key_2_11_1 and __ct_el_2_11_0" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    label = namespace["label"]
    assert label(True, "x") == {"error": "x", "truncated": True}
    assert label(False, "x") == {"output": "x", "truncated": True}


def test_transpile_python_source_lowers_encode_and_sha256_chain() -> None:
    import hashlib

    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import hashlib\n"
        "def digest(text):\n"
        "    return hashlib.sha256(text.encode('utf-8', errors='surrogatepass')).hexdigest()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        'encode text as using text and "utf-8" and "surrogatepass"' in result.scheda
    )
    assert "sha256 of bytes using __ct_arg_3_11_0" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["digest"]("hello") == hashlib.sha256(b"hello").hexdigest()


def test_transpile_python_source_lowers_iso_datetime_timestamp() -> None:
    import datetime as datetime_module

    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from datetime import datetime\n"
        "def seconds(raw):\n"
        "    return datetime.fromisoformat(raw).timestamp()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "return iso datetime seconds using raw." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    raw = "2026-12-21T00:00:00+00:00"
    assert namespace["seconds"](raw) == datetime_module.datetime.fromisoformat(raw).timestamp()


def test_transpile_python_source_joins_lists_with_literals_and_comprehensions() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def grow(items, extra):\n"
        "    items += [value for value in extra]\n"
        "    return items + [1]\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "list joined using items and __ct_val_2_13" in result.scheda
    assert "return list join using items and [1]." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["grow"]([0], [2, 3]) == [0, 2, 3, 1]


def test_transpile_python_source_lowers_classes_and_runs() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "class Point:\n"
        "    ORIGIN = 0\n"
        "\n"
        "    def __init__(self, x, y=0):\n"
        "        self.x = x\n"
        "        self.y = y\n"
        "\n"
        "    def shift(self, dx):\n"
        "        self.x += dx\n"
        "        return self\n"
        "\n"
        "    def total(self):\n"
        "        return self.x + self.y\n"
        "\n"
        "def run():\n"
        "    p = Point(1)\n"
        "    p.shift(2)\n"
        "    return p.total()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Class Point:" in result.scheda
    assert "  Field ORIGIN as unknown, default 0." in result.scheda
    assert "  Field x as unknown." in result.scheda
    assert "  Field y as unknown." in result.scheda
    assert "  When created:" in result.scheda
    assert "    expect x as unknown." in result.scheda
    assert "    expect y as unknown." in result.scheda
    assert "    Set property x on self to x." in result.scheda
    assert "  To shift:" in result.scheda
    assert "    Set property x on self to __ct_aug_9_8." in result.scheda
    assert "    return self." in result.scheda
    assert "  To total:" in result.scheda
    assert "  Set p to Point using 1, 0." in result.scheda
    assert "  Call method shift on p with 2." in result.scheda
    assert "  return method total on p." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 3


def test_transpile_python_source_lowers_decorated_classes_and_multiple_bases() -> None:
    decorated = transpile_python_source(
        "def tag(cls):\n"
        "    return cls\n"
        "@tag\n"
        "class Point:\n"
        "    x: int\n",
        verify=True,
    )
    assert decorated.unsupported == ()
    assert "Decorate callback tag." in decorated.scheda
    assert "Class Point:" in decorated.scheda

    multiple = transpile_python_source(
        "class Base:\n"
        "    def run(self):\n"
        "        return 1\n"
        "\n"
        "class Other:\n"
        "    def walk(self):\n"
        "        return 1\n"
        "\n"
        "class Child(Base, Other):\n"
        "    def run(self):\n"
        "        return 2\n"
    )
    assert multiple.unsupported == ()
    assert "Class Child from Base, Other:" in multiple.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(multiple.scheda), namespace)
    assert namespace["Child"]().run() == 2
    assert namespace["Child"]().walk() == 1


def test_transpile_python_source_lowers_inheritance_and_super_calls() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "class Animal:\n"
        "    def __init__(self, name):\n"
        "        self.name = name\n"
        "\n"
        "    def speak(self):\n"
        "        return self.name\n"
        "\n"
        "\n"
        "class Dog(Animal):\n"
        "    def __init__(self, name, tricks=0):\n"
        "        super().__init__(name)\n"
        "        self.tricks = tricks\n"
        "\n"
        "    def speak(self):\n"
        "        return self.name\n"
        "\n"
        "\n"
        "def run():\n"
        "    d = Dog(\"Rex\")\n"
        "    return d.speak()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Class Dog from Animal:" in result.scheda
    assert "    Call base constructor on self with name." in result.scheda
    assert "    Set property tricks on self to tricks." in result.scheda
    assert "  Set d to Dog using \"Rex\", 0." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "Rex"


def test_transpile_python_source_lowers_dataclasses() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from dataclasses import dataclass, field\n"
        "\n"
        "\n"
        "@dataclass\n"
        "class Item:\n"
        "    name: str\n"
        "    count: int = 0\n"
        "    tags: list = field(default_factory=list)\n"
        "\n"
        "    def label(self):\n"
        "        return self.name\n"
        "\n"
        "\n"
        "def run():\n"
        "    item = Item(\"a\", 2)\n"
        "    return item.label()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Class Item:" in result.scheda
    assert "  Field name as unknown." in result.scheda
    assert "  Field count as unknown." in result.scheda
    assert "  Field tags as unknown." in result.scheda
    assert "  When created:" in result.scheda
    assert "    expect name as unknown." in result.scheda
    assert "    expect count as unknown." in result.scheda
    assert "    expect tags as unknown." in result.scheda
    assert "    Set property count on self to count." in result.scheda
    assert "  Set item to Item using \"a\", 2, and []." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "a"



def test_transpile_python_source_lowers_dataclass_with_boolean_flags() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from dataclasses import dataclass\n"
        "\n"
        "\n"
        "@dataclass(frozen=True, slots=True)\n"
        "class Point:\n"
        "    x: int\n"
        "    y: int = 0\n"
        "\n"
        "\n"
        "def run():\n"
        "    p = Point(1, 2)\n"
        "    return p.x + p.y\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Class Point:" in result.scheda
    assert "  Set p to Point using 1, 2." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 3

    kw_only = transpile_python_source(
        "from dataclasses import dataclass\n"
        "\n"
        "\n"
        "@dataclass(kw_only=True)\n"
        "class Point:\n"
        "    x: int\n",
        verify=True,
    )
    assert kw_only.unsupported == ()
    assert "Class Point:" in kw_only.scheda


def test_transpile_python_source_lowers_keyword_only_method_parameters() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "class Config:\n"
        "    def __init__(self, name, *, debug):\n"
        "        self.name = name\n"
        "        self.debug = debug\n"
        "\n"
        "\n"
        "def run():\n"
        "    c = Config(\"a\", debug=True)\n"
        "    return c.name\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "    expect debug as unknown." in result.scheda
    assert "  Set c to Config using \"a\", debug as true." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "a"


def test_transpile_python_source_lowers_empty_class() -> None:
    result = transpile_python_source(
        "class Marker:\n"
        "    pass\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert result.scheda.endswith("Class Marker:\n")


def test_transpile_python_source_refuses_unknown_class_base() -> None:
    result = transpile_python_source(
        "class Widget(BaseModel):\n"
        "    pass\n"
    )
    assert any(
        "Class base `BaseModel` is not defined in this module." in pattern.message
        for pattern in result.unsupported
    )



def test_transpile_python_source_resolves_project_modules(tmp_path: Path) -> None:
    from scheda.compiler import compile_file

    package = tmp_path / "pkg"
    subpackage = package / "sub"
    subpackage.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (subpackage / "__init__.py").write_text("", encoding="utf-8")
    (package / "util.py").write_text(
        "SCALE = 2\n"
        "LABEL = \"value\"\n"
        "\n"
        "\n"
        "class Box:\n"
        "    def __init__(self, size):\n"
        "        self.size = size\n"
        "\n"
        "    def doubled(self):\n"
        "        return self.size * SCALE\n"
        "\n"
        "\n"
        "def helper(x):\n"
        "    return x + 1\n",
        encoding="utf-8",
    )
    (subpackage / "b.py").write_text(
        "def twice(x):\n"
        "    return x * 2\n",
        encoding="utf-8",
    )
    (subpackage / "a.py").write_text(
        "from .b import twice\n"
        "\n"
        "\n"
        "def quad(x):\n"
        "    return twice(twice(x))\n",
        encoding="utf-8",
    )
    main_path = package / "main.py"
    main_path.write_text(
        "from pkg.util import Box, helper\n"
        "from pkg.util import helper as h2\n"
        "import pkg.util as util\n"
        "from pkg.util import SCALE\n"
        "from pkg.sub.a import quad\n"
        "\n"
        "\n"
        "def run():\n"
        "    box = Box(4)\n"
        "    total = box.doubled() + helper(1)\n"
        "    return total + util.helper(2) + h2(3) + SCALE + quad(1)\n",
        encoding="utf-8",
    )

    result = transpile_python_source(
        main_path.read_text(encoding="utf-8"),
        source_path=main_path,
        project_root=tmp_path,
        verify=True,
    )

    assert result.unsupported == ()
    assert "use pkg.util." in result.scheda
    assert "use pkg.sub.a." in result.scheda
    assert "Set box to Box using 4." in result.scheda
    assert sorted(module.name for module in result.modules) == [
        "pkg.sub.a", "pkg.sub.b", "pkg.util",
    ]
    util_module = next(module for module in result.modules if module.name == "pkg.util")
    assert "Export class Box." in util_module.scheda
    assert "Export helper." in util_module.scheda
    assert "Export value SCALE." in util_module.scheda
    assert "To helper:" in util_module.scheda
    for module in result.modules:
        assert module.unsupported == ()

    project = tmp_path / "built"
    for module in result.modules:
        target = project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    entry_path = project / "pkg" / "main.ct"
    entry_path.parent.mkdir(parents=True, exist_ok=True)
    entry_path.write_text(result.scheda, encoding="utf-8")
    python = compile_file(entry_path, module_root=project)
    namespace: dict[str, object] = {}
    exec(compile(python, "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 23


def test_transpile_python_source_resolves_project_reexports_and_defaults(
    tmp_path: Path,
) -> None:
    from scheda.compiler import compile_file

    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text(
        '_EXPORTS = {"pkg.impl": ("greet",)}\n'
        "from pkg.helper import increment\n",
        encoding="utf-8",
    )
    (package / "impl.py").write_text(
        'def greet(name, punctuation: str = "!"):\n'
        "    return name + punctuation\n",
        encoding="utf-8",
    )
    (package / "helper.py").write_text(
        "def increment(value):\n"
        "    return value + 1\n",
        encoding="utf-8",
    )
    main_path = package / "main.py"
    main_path.write_text(
        "import pkg\n"
        "from pathlib import Path\n"
        "from pkg import increment\n"
        "\n"
        "\n"
        "def normalise(value):\n"
        "    return value.casefold()\n"
        "\n"
        "\n"
        "def run():\n"
        "    base = Path(__file__).resolve().parents[1]\n"
        "    joined = base / \"x.txt\"\n"
        "    return [pkg.greet(\"hi\"), str(increment(2)), str(joined.name), normalise(\"ABC\")]\n",
        encoding="utf-8",
    )

    result = transpile_python_source(
        main_path.read_text(encoding="utf-8"),
        source_path=main_path,
        project_root=tmp_path,
        verify=True,
    )

    assert result.unsupported == ()
    assert sorted(module.name for module in result.modules) == [
        "pkg.helper", "pkg.impl",
    ]
    assert any("greet using \"hi\", \"!\"." in line for line in result.scheda.splitlines())
    assert "lowercase text using value" in result.scheda
    assert "path parents" in result.scheda
    assert "path join using base and \"x.txt\"" in result.scheda

    project = tmp_path / "built"
    for module in result.modules:
        target = project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    entry_path = project / "pkg" / "main.ct"
    entry_path.parent.mkdir(parents=True, exist_ok=True)
    entry_path.write_text(result.scheda, encoding="utf-8")
    python = compile_file(entry_path, module_root=project)
    namespace: dict[str, object] = {"__file__": str(entry_path)}
    exec(compile(python, "<scheda>", "exec"), namespace)
    assert namespace["run"]() == ["hi!", "3", "x.txt", "abc"]


def test_transpile_python_source_lowers_tempfile_options_and_module_batch() -> None:
    source = (
        "import copy\n"
        "import os\n"
        "import secrets\n"
        "import shutil\n"
        "import stat\n"
        "import tempfile\n"
        "\n"
        "\n"
        "def run():\n"
        "    with tempfile.TemporaryDirectory(prefix=\"ct-test-\") as inside:\n"
        "        made = tempfile.mkdtemp(prefix=\"ct-test-\")\n"
        "        shutil.rmtree(made)\n"
        "        fd, path = tempfile.mkstemp(prefix=\"ct-test-\")\n"
        "        os.close(fd)\n"
        "        os.unlink(path)\n"
        "        clone = copy.deepcopy({\"a\": 1})\n"
        "        shallow = copy.copy({\"b\": 2})\n"
        "        token = secrets.token_hex(4)\n"
        "        url_token = secrets.token_urlsafe(4)\n"
        "        return [inside != \"\", len(token) == 8, len(url_token) > 4,\n"
        "                stat.S_ISDIR(0o40755), stat.S_IMODE(0o100644) == 0o644,\n"
        "                clone[\"a\"] == 1, shallow[\"b\"] == 2]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "temporary directory manager options using" in result.scheda
    assert "temporary file descriptor options using" in result.scheda
    assert "shallow copy using" in result.scheda
    assert "deep copy using" in result.scheda
    assert "secret token hex using 4" in result.scheda
    assert "directory mode using 16877" in result.scheda
    from scheda.compiler import compile_source
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [True, True, True, True, True, True, True]


def test_transpile_python_source_lowers_types_io_queue_itertools_signal_fcntl() -> None:
    from scheda.compiler import compile_source

    source = (
        "import fcntl\n"
        "import io\n"
        "import itertools\n"
        "import queue\n"
        "import signal\n"
        "import tempfile\n"
        "import types\n"
        "\n"
        "\n"
        "def run():\n"
        "    namespace = types.SimpleNamespace(a=1, b=\"x\")\n"
        "    view = types.MappingProxyType({\"k\": 1})\n"
        "    buf = io.StringIO()\n"
        "    buf.write(\"hello\")\n"
        "    bbuf = io.BytesIO(b\"ab\")\n"
        "    jobs = queue.Queue()\n"
        "    jobs.put(1)\n"
        "    jobs.put(2)\n"
        "    first = jobs.get()\n"
        "    pairs = list(itertools.pairwise([1, 2, 3]))\n"
        "    chained = list(itertools.chain([1], [2, 3]))\n"
        "    limited = list(itertools.islice(itertools.count(5), 3))\n"
        "    combos = list(itertools.combinations([1, 2, 3], 2))\n"
        "    totals = list(itertools.accumulate([1, 2, 3]))\n"
        "    with tempfile.TemporaryFile() as handle:\n"
        "        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)\n"
        "        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)\n"
        "    flags = fcntl.LOCK_EX | fcntl.LOCK_NB\n"
        "    number = signal.SIGTERM\n"
        "    return [namespace.a, namespace.b, view[\"k\"], buf.getvalue(),\n"
        "            len(bbuf.read()), first, pairs, chained, limited, combos,\n"
        "            totals, flags > 0, number > 0]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    for expected in (
        "new simple namespace options using",
        "read only mapping using",
        "new text buffer.",
        "new bytes buffer from using",
        "new queue.",
        "adjacent pairs using",
        "chained sequences using",
        "limited items using",
        "combinations of using",
        "running totals using",
        "flock file descriptor using",
        "term signal.",
        "exclusive lock flag.",
    ):
        assert expected in result.scheda, expected
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [
        1, "x", 1, "hello", 2, 1,
        [[1, 2], [2, 3]], [1, 2, 3], [5, 6, 7],
        [[1, 2], [1, 3], [2, 3]], [1, 3, 6], True, True,
    ]


def test_transpile_python_source_checks_local_classes_and_closes_over_locals() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Point:\n"
        "    def __init__(self, x):\n"
        "        self.x = x\n"
        "\n"
        "\n"
        "class Dot(Point):\n"
        "    pass\n"
        "\n"
        "\n"
        "def check(value):\n"
        "    if isinstance(value, Point):\n"
        "        return True\n"
        "    if isinstance(value, (Point, dict)):\n"
        "        return True\n"
        "    return False\n"
        "\n"
        "\n"
        "def run():\n"
        "    target = \"B\"\n"
        "    items = [{\"name\": \"a\"}, {\"name\": \"B\"}]\n"
        "    pick = lambda item: item[\"name\"] == target\n"
        "    fn = lambda raw: raw if pick(raw) else None\n"
        "    chosen = fn(items[1])\n"
        "    return [check(Point(1)), check(Dot(2)), check({}), chosen[\"name\"], fn(items[0])]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'is instance of using value and "Point"' in result.scheda
    assert "To __ctlambda" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [True, True, True, "B", None]


def test_transpile_python_source_lowers_path_parts_bytes_dict_spread_and_sys_values() -> None:
    from scheda.compiler import compile_source

    source = (
        "import os\n"
        "import shutil\n"
        "import sys\n"
        "import tempfile\n"
        "import types\n"
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def build(base, extra):\n"
        "    combined = dict(base, **extra, extra_key=3)\n"
        "    ns = types.SimpleNamespace(**combined)\n"
        "    ns2 = types.SimpleNamespace(**extra, other=7)\n"
        "    return [combined[\"a\"], combined[\"b\"], combined[\"extra_key\"],\n"
        "            ns.a, ns.b, ns2.other]\n"
        "\n"
        "\n"
        "def run():\n"
        "    before = os.getcwd()\n"
        "    parts = Path(\"/a/b/c.txt\").parts\n"
        "    absolute = Path(\"/a/b\").is_absolute()\n"
        "    with tempfile.TemporaryDirectory() as d:\n"
        "        target = Path(d) / \"x.bin\"\n"
        "        target.write_bytes(b\"hi\")\n"
        "        back = target.read_bytes()\n"
        "        os.chdir(d)\n"
        "        os.chdir(before)\n"
        "    return [build({\"a\": 1}, {\"b\": 2}), len(parts), parts[-1], absolute,\n"
        "            len(sys.version) > 0, len(sys.prefix) > 0, len(sys.base_prefix) > 0,\n"
        "            len(back)]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "path parts using" in result.scheda
    assert "path is absolute using" in result.scheda
    assert "write bytes to file using" in result.scheda
    assert "read file as bytes using" in result.scheda
    assert "map merge all using" in result.scheda
    assert "new simple namespace options using" in result.scheda
    assert "change directory using" in result.scheda
    assert "python version line." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [[1, 2, 3, 1, 2, 7], 4, "c.txt", True, True, True, True, 2]


def test_transpile_python_source_lowers_variadic_functions_and_list_calls() -> None:
    from scheda.compiler import compile_source

    source = (
        "def total(*values):\n"
        "    return sum(values)\n"
        "\n"
        "\n"
        "def label(text, **options):\n"
        "    return [text, len(options), options.get(\"x\", 0)]\n"
        "\n"
        "\n"
        "def forward(text, **options):\n"
        "    return label(text, **options)\n"
        "\n"
        "\n"
        "def mixed(a, b=2, *rest, **options):\n"
        "    return [a, b, rest, options]\n"
        "\n"
        "\n"
        "def cfg(a, b=5, *, flag=False, extra=9):\n"
        "    return [a, b, flag, extra]\n"
        "\n"
        "\n"
        "def run():\n"
        "    return [total(1, 2, 3), total(), label(\"one\", x=5, y=6),\n"
        "            forward(\"two\", x=7), label(\"three\"),\n"
        "            mixed(1, 4, 9, 10, k=11), cfg(1), cfg(2, 3, flag=True)]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "expect values as iterable[unknown]." in result.scheda
    assert "expect options as unknown." in result.scheda
    assert "Set __ct_el_" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [
        6, 0, ["one", 2, 5], ["two", 1, 7],
        ["three", 0, 0], [1, 4, [9, 10], {"k": 11}],
        [1, 5, False, 9], [2, 3, True, 9],
    ]


def test_transpile_python_source_lowers_class_variadic_constructor_and_methods() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Bag:\n"
        "    def __init__(self, base, **options):\n"
        "        self.base = base\n"
        "        self.options = options\n"
        "\n"
        "    def add(self, *values, **opts):\n"
        "        return [self.base, values, opts, len(self.options)]\n"
        "\n"
        "\n"
        "def run():\n"
        "    bag = Bag(10, label=\"x\")\n"
        "    return [bag.add(1, 2, k=3), bag.add()]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Set bag to Bag using 10, {\"label\": \"x\"}." in result.scheda
    assert "method add on bag with [1, 2], {\"k\": 3}." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [
        [10, [1, 2], {"k": 3}, 1],
        [10, [], {}, 1],
    ]


def test_transpile_python_source_lowers_super_method_expression_and_streams() -> None:
    from scheda.compiler import compile_source

    source = (
        "import logging\n"
        "import os\n"
        "import sys\n"
        "\n"
        "\n"
        "class Base:\n"
        "    def __init__(self, x):\n"
        "        self.x = x\n"
        "\n"
        "    def show(self):\n"
        "        return self.x\n"
        "\n"
        "\n"
        "class Child(Base):\n"
        "    def __init__(self, x, y):\n"
        "        super().__init__(x)\n"
        "        self.y = y\n"
        "\n"
        "    def show(self):\n"
        "        return super().show() + self.y\n"
        "\n"
        "\n"
        "def run():\n"
        "    child = Child(1, 2)\n"
        "    handler = logging.StreamHandler(sys.stderr)\n"
        "    base = os.path.commonpath([\"/a/b/c\", \"/a/b/d\"])\n"
        "    return [child.show(), handler is not None, base, sys.stdout is not None]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'call base method value using self, "Child", "show", [], and {}.' in result.scheda
    assert "new stream handler for using error text stream." in result.scheda
    assert "common path using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [3, True, "/a/b", True]


def test_transpile_python_source_lowers_importlib_and_inspect_surface() -> None:
    from scheda.compiler import compile_source

    source = (
        "import importlib\n"
        "import importlib.metadata as md\n"
        "import importlib.util\n"
        "import inspect\n"
        "from importlib import util\n"
        "from inspect import Parameter, signature\n"
        "\n"
        "\n"
        "def check(value):\n"
        "    return [inspect.isawaitable(value), inspect.isfunction(check),\n"
        "            inspect.isclass(Parameter), inspect.ismodule(Parameter)]\n"
        "\n"
        "\n"
        "def run():\n"
        "    sig = inspect.signature(check)\n"
        "    param = inspect.Parameter(\"x\", Parameter.KEYWORD_ONLY, default=1)\n"
        "    param2 = Parameter(\"y\", Parameter.VAR_KEYWORD)\n"
        "    distributions = md.packages_distributions()\n"
        "    try:\n"
        "        spec = util.find_spec(\"json\")\n"
        "        invalid = importlib.invalidate_caches()\n"
        "    except Exception:\n"
        "        spec = None\n"
        "        invalid = False\n"
        "    return [len(sig.parameters), param.name, param.kind == Parameter.KEYWORD_ONLY,\n"
        "            param2.name, isinstance(distributions, dict), spec is not None,\n"
        "            invalid, check(1)]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "callable signature using" in result.scheda
    assert "new parameter options using" in result.scheda
    assert "find module spec using" in result.scheda
    assert "invalidate import caches." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [1, "x", True, "y", True, True, True, [False, True, True, False]]


def test_transpile_python_source_lowers_parameter_empty_link_waitpid_and_logging_handlers() -> None:
    from scheda.compiler import compile_source

    source = (
        "import inspect\n"
        "import logging.handlers\n"
        "import os\n"
        "import tempfile\n"
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run():\n"
        "    marker = inspect.Parameter.empty\n"
        "    with tempfile.TemporaryDirectory() as d:\n"
        "        source = Path(d) / \"a\"\n"
        "        target = Path(d) / \"b\"\n"
        "        source.write_text(\"x\")\n"
        "        linked = os.link(source, target)\n"
        "        handler = logging.handlers.RotatingFileHandler(target)\n"
        "        try:\n"
        "            pid, status = os.waitpid(-1, os.WNOHANG)\n"
        "        except Exception:\n"
        "            pid, status = 0, 0\n"
        "    return [marker is not None, linked, isinstance(pid, int), status in (0, -1), handler is not None]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "parameter empty." in result.scheda
    assert "link path using" in result.scheda
    assert "wait process using" in result.scheda
    assert "no hang flag." in result.scheda
    assert "new rotating file handler using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [True, True, True, True, True]


def test_transpile_python_source_lowers_dynamic_method_kwargs() -> None:
    from scheda.compiler import compile_source

    source = (
        "import argparse\n"
        "\n"
        "\n"
        "def run():\n"
        "    values = {\"a\": 1}\n"
        "    target = {\"base\": 0}\n"
        "    target.update(**values)\n"
        "    target.update(**values, d=4)\n"
        "    parser = argparse.ArgumentParser()\n"
        "    kwargs = {\"help\": \"value\"}\n"
        "    parser.add_argument(\"--x\", **kwargs)\n"
        "    options = parser.parse_args([\"--x\", \"5\"])\n"
        "    return [target, options.x]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "call method with options using" in result.scheda
    assert "map merge all using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [{"base": 0, "a": 1, "d": 4}, "5"]


def test_transpile_python_source_lowers_options_map_spreads() -> None:
    from scheda.compiler import compile_source

    source = (
        "import os\n"
        "import subprocess\n"
        "import sys\n"
        "import tempfile\n"
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run():\n"
        "    extra = {\"capture_output\": True, \"text\": True}\n"
        "    done = subprocess.run([sys.executable, \"-c\", \"print('hi')\"], **extra)\n"
        "    with tempfile.TemporaryDirectory() as d:\n"
        "        path = Path(d) / \"a\"\n"
        "        os.mkdir(path)\n"
        "        options = {\"exist_ok\": True}\n"
        "        os.makedirs(path, **options)\n"
        "        present = os.path.isdir(path)\n"
        "    return [done.stdout.strip(), present]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "run process using" in result.scheda
    assert "make directories using" in result.scheda
    assert "make directory at path using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["hi", True]


def test_transpile_python_source_lowers_remaining_options_map_spreads() -> None:
    from scheda.compiler import compile_source

    source = (
        "import argparse\n"
        "import collections\n"
        "import sqlite3\n"
        "import urllib.parse\n"
        "import urllib.request\n"
        "\n"
        "\n"
        "def run():\n"
        "    parser = argparse.ArgumentParser(**{\"prog\": \"demo\"})\n"
        "    items = collections.deque([1], **{\"maxlen\": 2})\n"
        "    encoded = urllib.parse.urlencode({\"a\": 1}, **{\"doseq\": True})\n"
        "    request = urllib.request.Request(\"https://example.com\", **{\"method\": \"HEAD\"})\n"
        "    connection = sqlite3.connect(\":memory:\", **{\"timeout\": 5})\n"
        "    connection.close()\n"
        "    return [parser.prog, list(items), encoded, request.get_method()]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "new argument parser using" in result.scheda
    assert "new deque options using" in result.scheda
    assert "encode url query options using" in result.scheda
    assert "new http request using" in result.scheda
    assert "open database using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["demo", [1], "a=1", "HEAD"]


def test_transpile_python_source_lowers_concurrent_futures_and_psutil() -> None:
    from scheda.compiler import compile_source

    source = (
        "import concurrent.futures\n"
        "import psutil\n"
        "\n"
        "\n"
        "def cube(x):\n"
        "    return x * x * x\n"
        "\n"
        "\n"
        "def inspect_process():\n"
        "    return [psutil.pid_exists(1), psutil.STATUS_ZOMBIE == \"zombie\", psutil.Process(1).name()]\n"
        "\n"
        "\n"
        "def run():\n"
        "    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:\n"
        "        future = pool.submit(cube, 2)\n"
        "        result = future.result()\n"
        "        values = list(concurrent.futures.as_completed([future]))\n"
        "        groups = concurrent.futures.wait([future], timeout=1)\n"
        "    return [result, len(values), len(groups)]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "new thread pool executor options using" in result.scheda
    assert "completed futures using" in result.scheda
    assert "wait futures options using" in result.scheda
    assert "process id exists using" in result.scheda
    assert "process status zombie" in result.scheda
    assert "new process handle by pid using 1." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [8, 1, 2]


def test_transpile_python_source_lowers_httpx_surface() -> None:
    source = (
        "import concurrent.futures\n"
        "import httpx\n"
        "\n"
        "\n"
        "def fetch(url, timeout):\n"
        "    with httpx.Client(timeout=timeout) as client:\n"
        "        response = client.get(url)\n"
        "        return response\n"
        "\n"
        "\n"
        "def call_api(url):\n"
        "    options = {\"timeout\": 5}\n"
        "    return httpx.get(url, **options)\n"
        "\n"
        "\n"
        "def error_types():\n"
        "    return concurrent.futures.TimeoutError\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "new http client options using" in result.scheda
    assert "http get options using" in result.scheda
    assert "future timeout error type." in result.scheda


def test_transpile_python_source_lowers_try_finally_with_early_exits() -> None:
    from scheda.compiler import compile_source

    source = (
        "def early(log):\n"
        "    try:\n"
        "        log.append(\"early\")\n"
        "        return 7\n"
        "    finally:\n"
        "        log.append(\"early-finally\")\n"
        "\n"
        "\n"
        "def run():\n"
        "    log = []\n"
        "    try:\n"
        "        try:\n"
        "            log.append(\"body\")\n"
        "            raise ValueError(\"boom\")\n"
        "        finally:\n"
        "            log.append(\"finally\")\n"
        "    except Exception:\n"
        "        log.append(\"caught\")\n"
        "    value = early(log)\n"
        "    for item in [1, 2, 3]:\n"
        "        try:\n"
        "            if item == 2:\n"
        "                continue\n"
        "            log.append(item)\n"
        "        finally:\n"
        "            if item == 3:\n"
        "                log.append(\"loop-finally\")\n"
        "    return [value, log]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Otherwise with __ct_finally_" in result.scheda
    assert "__ct_fin_ret_" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [7, ["body", "finally", "caught", 1, 3, "loop-finally"]]


def test_transpile_python_source_lowers_try_except_finally() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run():\n"
        "    log = []\n"
        "    try:\n"
        "        try:\n"
        "            log.append(\"body\")\n"
        "            raise ValueError(\"boom\")\n"
        "        except ValueError:\n"
        "            log.append(\"handled\")\n"
        "        finally:\n"
        "            log.append(\"finally\")\n"
        "    except Exception:\n"
        "        log.append(\"outer-should-not\")\n"
        "    try:\n"
        "        try:\n"
        "            raise ValueError(\"again\")\n"
        "        except ValueError:\n"
        "            log.append(\"handler\")\n"
        "            raise RuntimeError(\"relayed\")\n"
        "        finally:\n"
        "            log.append(\"fin2\")\n"
        "    except Exception:\n"
        "        log.append(\"outer\")\n"
        "    return log\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["body", "handled", "finally", "handler", "fin2", "outer"]


def test_transpile_python_source_checks_exception_types_with_isinstance() -> None:
    import json
    import re

    from scheda.compiler import compile_source

    source = (
        "import json\n"
        "import re\n"
        "\n"
        "\n"
        "def check(error):\n"
        "    if isinstance(error, json.JSONDecodeError):\n"
        "        return \"json\"\n"
        "    if isinstance(error, (re.error, ValueError)):\n"
        "        return \"other\"\n"
        "    return \"none\"\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'is instance of using error and "json.JSONDecodeError"' in result.scheda
    assert 'is instance of using error and "re.error"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    check = namespace["check"]
    assert check(json.JSONDecodeError("x", "", 0)) == "json"
    assert check(re.error("y")) == "other"
    assert check(ValueError("z")) == "other"
    assert check(1) == "none"


def test_transpile_python_source_lowers_vars_and_os_cpu_count() -> None:
    from scheda.compiler import compile_source

    class Obj:
        def __init__(self) -> None:
            self.x = 1

    source = (
        "import os\n"
        "\n"
        "\n"
        "def run(obj):\n"
        "    fields = vars(obj)\n"
        "    fields.setdefault(\"y\", 2)\n"
        "    return [fields.get(\"x\"), fields.get(\"y\"), os.cpu_count() > 0]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Set fields to attributes of using obj." in result.scheda
    assert "cpu count is greater than 0" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"](Obj()) == [1, 2, True]


def test_transpile_python_source_lowers_errno_constants() -> None:
    from scheda.compiler import compile_source

    source = (
        "import errno\n"
        "from errno import EACCES\n"
        "\n"
        "\n"
        "def run():\n"
        "    return [errno.ENOENT > 0, EACCES > 0]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'error code using "ENOENT"' in result.scheda
    assert 'error code using "EACCES"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [True, True]


def test_transpile_python_source_lowers_dynamic_pure_stdlib_modules() -> None:
    from scheda.compiler import compile_source

    source = (
        "import random\n"
        "from random import choice\n"
        "import tomllib\n"
        "import struct\n"
        "import mimetypes\n"
        "\n"
        "\n"
        "def run(xs):\n"
        "    a = random.randint(0, 0)\n"
        "    b = choice(xs)\n"
        "    c = tomllib.loads(\"[x]\\ny = 1\")[\"x\"][\"y\"]\n"
        "    d = struct.pack(\">I\", 7)\n"
        "    e = mimetypes.guess_type(\"a.txt\")[0]\n"
        "    return [a, b, c, len(d), e]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'module function using "random" and "randint" and [0, 0]' in result.scheda
    assert 'module function using "random" and "choice" and [xs]' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]([5]) == [0, 5, 1, 4, "text/plain"]


def test_transpile_python_source_lowers_extended_dynamic_stdlib_modules() -> None:
    from scheda.compiler import compile_source

    source = (
        "import operator\n"
        "import ipaddress\n"
        "import html\n"
        "import unicodedata\n"
        "import functools\n"
        "\n"
        "\n"
        "def add(a, b):\n"
        "    return a + b\n"
        "\n"
        "\n"
        "def run():\n"
        "    return [\n"
        "        operator.add(2, 3),\n"
        "        html.escape(\"<a>\"),\n"
        "        unicodedata.normalize(\"NFC\", \"e\"),\n"
        "        str(ipaddress.ip_address(\"10.0.0.1\")),\n"
        "        functools.reduce(add, [1, 2, 3], 0),\n"
        "    ]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'module function using "functools" and "reduce"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [5, "&lt;a&gt;", "e", "10.0.0.1", 6]


def test_transpile_python_source_lowers_third_party_and_more_stdlib_modules() -> None:
    source = (
        "import requests\n"
        "from rich.console import Console\n"
        "import asyncio\n"
        "import gc\n"
        "\n"
        "\n"
        "def run(url):\n"
        "    gc.collect()\n"
        "    console = Console()\n"
        "    return requests.get(url)\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'module function using "requests" and "get" and [url]' in result.scheda
    assert 'module function using "rich.console" and "Console" and []' in result.scheda
    assert 'module function using "gc" and "collect" and []' in result.scheda


def test_transpile_python_source_lowers_dynamic_module_calls_with_keywords() -> None:
    from scheda.compiler import compile_source

    source = (
        "import html\n"
        "\n"
        "\n"
        "def run():\n"
        "    opts = {\"quote\": False}\n"
        "    return [html.escape(\"<a>\", quote=False), html.escape(\"<b>\", **opts)]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'module function options using "html" and "escape"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["&lt;a&gt;", "&lt;b&gt;"]


def test_transpile_python_source_lowers_callback_options_and_starred_methods() -> None:
    from scheda.compiler import compile_source

    class Logger:
        def __init__(self) -> None:
            self.rows: list[tuple[object, ...]] = []

        def debug(self, *values: object) -> None:
            self.rows.append(values)

    source = (
        "def run(logger, msg, args, fn, base):\n"
        "    logger.debug(msg, *args)\n"
        "    result = fn(\"k\", base_url=base)\n"
        "    return result\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "invoke callback options using" in result.scheda
    assert "call method with options using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    logger = Logger()
    output = namespace["run"](
        logger, "m", [1, 2], lambda key, base_url=None: (key, base_url), "b"
    )
    assert output == ("k", "b")
    assert logger.rows == [("m", 1, 2)]


def test_transpile_python_source_lowers_multi_argument_raise_calls() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run():\n"
        "    try:\n"
        "        raise OSError(2, \"No such file\")\n"
        "    except Exception as error:\n"
        "        return str(error)\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'exception arguments text using [2, "No such file"]' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert "(2, 'No such file')" in namespace["run"]()


def test_transpile_python_source_lowers_keyword_and_starred_raises() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(values):\n"
        "    try:\n"
        "        try:\n"
        "            raise ValueError(\"too big\", 3, scope=\"tip\")\n"
        "        except Exception:\n"
        "            raise ValueError(*values)\n"
        "    except Exception as error:\n"
        "        return str(error)\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert '{"scope": __ct_raisekw_' in result.scheda
    assert "Set __ct_raise_args_" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    output = namespace["run"](["a", 5])
    assert "('a', 5)" in output


def test_transpile_python_source_lowers_property_getters() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Point:\n"
        "    def __init__(self, x, y):\n"
        "        self.x = x\n"
        "        self.y = y\n"
        "\n"
        "    @property\n"
        "    def total(self):\n"
        "        return self.x + self.y\n"
        "\n"
        "    @property\n"
        "    def label(self):\n"
        "        return f\"({self.x}, {self.y})\"\n"
        "\n"
        "\n"
        "def run():\n"
        "    p = Point(3, 4)\n"
        "    return [p.total, p.label]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Property total:" in result.scheda
    assert "property total on p" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [7, "(3, 4)"]


def test_transpile_python_source_lowers_callable_expression_calls() -> None:
    from scheda.compiler import compile_source

    class Logger:
        def warning(self, text, prefix="W"):
            return prefix + text

        def error(self, text, prefix="E"):
            return prefix + text

    source = (
        "class O:\n"
        "    def __init__(self):\n"
        "        self.base = 10\n"
        "    def method(self, a, b=0):\n"
        "        return self.base + a + b\n"
        "\n"
        "\n"
        "def run(logger, first):\n"
        "    a = (logger.warning if first else logger.error)(\"x\", prefix=\"P\")\n"
        "    b = getattr(logger, \"warning\")(\"y\")\n"
        "    c = getattr(O(), \"method\")(1, b=2)\n"
        "    return [a, b, c]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "invoke callback options using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"](Logger(), True) == ["Px", "Wy", 13]


def test_transpile_python_source_lowers_unmapped_translated_module_attributes() -> None:
    from scheda.compiler import compile_source

    source = (
        "import os\n"
        "import sys\n"
        "import time\n"
        "from datetime import timedelta\n"
        "\n"
        "\n"
        "def run():\n"
        "    os.environ.setdefault(\"Y\", \"2\")\n"
        "    return [\n"
        "        os.path.relpath(\"/a/b/c\", \"/a\"),\n"
        "        os.pathsep.join([\"a\", \"b\"]),\n"
        "        time.perf_counter() >= 0,\n"
        "        sys.modules.get(\"os\") is not None,\n"
        "        str(timedelta(seconds=65)),\n"
        "    ]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'module function using "os.path" and "relpath"' in result.scheda
    assert 'module function options using "datetime" and "timedelta"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["b/c", "a:b", True, True, "0:01:05"]


def test_transpile_python_source_lowers_try_except_else() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(flag):\n"
        "    log = []\n"
        "    try:\n"
        "        log.append(\"try\")\n"
        "        if flag:\n"
        "            raise ValueError(\"x\")\n"
        "    except ValueError:\n"
        "        log.append(\"except\")\n"
        "    else:\n"
        "        log.append(\"else\")\n"
        "    return log\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Set __ct_try_else_3 to false." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"](True) == ["try", "except"]
    assert namespace["run"](False) == ["try", "else"]


def test_transpile_python_source_lowers_class_values_and_class_attributes() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Point:\n"
        "    LIMIT = 7\n"
        "    def __init__(self, x):\n"
        "        self.x = x\n"
        "    def doubled(self):\n"
        "        return self.x * 2\n"
        "\n"
        "\n"
        "def run():\n"
        "    cls = Point\n"
        "    return [Point(3).x, cls(4).doubled(), Point, cls is Point, Point.LIMIT]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'class value using "Point"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    output = namespace["run"]()
    assert output[:2] == [3, 8]
    assert output[2] is namespace["Point"]
    assert output[3:] == [True, 7]


def test_transpile_python_source_lowers_try_except_else_finally() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(flag):\n"
        "    log = []\n"
        "    try:\n"
        "        log.append(\"try\")\n"
        "        if flag:\n"
        "            raise ValueError(\"x\")\n"
        "    except ValueError:\n"
        "        log.append(\"except\")\n"
        "    else:\n"
        "        log.append(\"else\")\n"
        "    finally:\n"
        "        log.append(\"finally\")\n"
        "    return log\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Otherwise with __ct_finally_3:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"](True) == ["try", "except", "finally"]
    assert namespace["run"](False) == ["try", "else", "finally"]


def test_transpile_python_source_ignores_constant_expression_statements() -> None:
    from scheda.compiler import compile_source

    source = (
        "def stub():\n"
        "    ...\n"
        "\n"
        "\n"
        "def run():\n"
        "    stub()\n"
        "    return 1\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Set __ct_noop_1 to 0." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == 1


def test_transpile_python_source_lowers_classmethods() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Point:\n"
        "    BASE = 1\n"
        "    def __init__(self, x):\n"
        "        self.x = x\n"
        "\n"
        "    @classmethod\n"
        "    def make(cls, x):\n"
        "        return cls(x + 1)\n"
        "\n"
        "    @classmethod\n"
        "    def label(cls):\n"
        "        return \"point\"\n"
        "\n"
        "\n"
        "def run():\n"
        "    p = Point.make(3)\n"
        "    q = p.make(4)\n"
        "    return [p.x, q.x, Point.label(), p.label(), Point.BASE]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Class method make:" in result.scheda
    assert "invoke callback using cls" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [4, 5, "point", "point", 1]


def test_transpile_python_source_lowers_extended_augmented_assignments() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run():\n"
        "    x = 17\n"
        "    x %= 5\n"
        "    y = 17\n"
        "    y //= 5\n"
        "    z = 2\n"
        "    z **= 3\n"
        "    a = 6\n"
        "    a |= 1\n"
        "    a &= 7\n"
        "    a ^= 2\n"
        "    b = 1\n"
        "    b <<= 3\n"
        "    b >>= 1\n"
        "    return [x, y, z, a, b]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "to modulo using x and 5" in result.scheda
    assert "to bitwise xor using a and 2" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [2, 3, 8, 5, 4]


def test_transpile_python_source_lowers_async_functions_and_await() -> None:
    from scheda.compiler import compile_source

    source = (
        "import asyncio\n"
        "\n"
        "\n"
        "async def child(x):\n"
        "    await asyncio.sleep(0)\n"
        "    return x + 1\n"
        "\n"
        "\n"
        "async def main():\n"
        "    a = await child(1)\n"
        "    b = await child(a)\n"
        "    return b\n"
        "\n"
        "\n"
        "def run():\n"
        "    return asyncio.run(main())\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Async to child:" in result.scheda
    assert "await value " in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == 3


def test_transpile_python_source_lowers_async_with_async_for_and_methods() -> None:
    from scheda.compiler import compile_source

    source = (
        "import asyncio\n"
        "\n"
        "\n"
        "class Counter:\n"
        "    def __init__(self):\n"
        "        self.n = 0\n"
        "    def __aiter__(self):\n"
        "        return self\n"
        "    async def __anext__(self):\n"
        "        self.n += 1\n"
        "        if self.n > 2:\n"
        "            raise StopAsyncIteration\n"
        "        return self.n\n"
        "\n"
        "\n"
        "async def main():\n"
        "    total = 0\n"
        "    async with asyncio.Lock():\n"
        "        async for value in Counter():\n"
        "            total += value\n"
        "    return total\n"
        "\n"
        "\n"
        "def run():\n"
        "    return asyncio.run(main())\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Async with " in result.scheda
    assert "Async repeat for each value" in result.scheda
    assert "Async to __anext__:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == 3


def test_transpile_python_source_lowers_generators_typing_aliases_and_tuple_keys() -> None:
    from scheda.compiler import compile_source

    source = (
        "from typing import Callable, Optional, TypeVar\n"
        "\n"
        "Alias = Callable[[int], bool]\n"
        "Maybe = Optional[str]\n"
        "T = TypeVar(\"T\")\n"
        "_BUILDERS = {(\"write\", None): \"w\", (\"patch\", \"replace\"): \"r\"}\n"
        "\n"
        "\n"
        "def gen(items):\n"
        "    for item in items:\n"
        "        yield item\n"
        "\n"
        "\n"
        "def run():\n"
        "    out = 0\n"
        "    for value in gen([1, 2, 3]):\n"
        "        out += value\n"
        "    return [out, _BUILDERS[(\"write\", None)], _BUILDERS.get((\"patch\", \"replace\"))]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Call yield value item." in result.scheda
    assert "map put key using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [6, "w", "r"]


def test_transpile_python_source_refuses_unsupported_project_imports(tmp_path: Path) -> None:
    (tmp_path / "util.py").write_text(
        "def helper(x):\n    return x\n", encoding="utf-8"
    )

    def unsupported_for(source: str) -> list[str]:
        entry = tmp_path / "main.py"
        entry.write_text(source, encoding="utf-8")
        result = transpile_python_source(
            source,
            source_path=entry,
            project_root=tmp_path,
        )
        return [pattern.message for pattern in result.unsupported]

    wildcard = unsupported_for(
        "from util import *\n\n\ndef run():\n    return helper(1)\n"
    )
    assert any("Wildcard import from module `util`" in message for message in wildcard)

    missing = unsupported_for(
        "from util import missing\n\n\ndef run():\n    return missing(1)\n"
    )
    assert any(
        "Imported name `missing` from module `util`" in message for message in missing
    )

    (tmp_path / "a.py").write_text(
        "from b import bf\n\n\ndef af():\n    return bf()\n", encoding="utf-8"
    )
    (tmp_path / "b.py").write_text(
        "from a import af\n\n\ndef bf():\n    return af()\n", encoding="utf-8"
    )
    cyclic = unsupported_for(
        "from a import af\n\n\ndef run():\n    return af()\n"
    )
    assert any("Cyclic project module import" in message for message in cyclic)

    nested = unsupported_for(
        "import util\n\n\ndef run():\n    return util.helper.inner(1)\n"
    )
    assert not any("Nested project module attribute" in message for message in nested)


def test_transpile_python_source_resolves_package_submodule_imports(tmp_path: Path) -> None:
    from scheda.compiler import compile_file

    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "inner.py").write_text(
        "def twice(x):\n"
        "    return x * 2\n",
        encoding="utf-8",
    )
    (package / "helper.py").write_text(
        "import pkg.inner as inner\n"
        "\n"
        "\n"
        "def doubled(x):\n"
        "    return inner.twice(x)\n",
        encoding="utf-8",
    )
    main_path = package / "main.py"
    main_path.write_text(
        "from pkg import helper\n"
        "\n"
        "\n"
        "def run():\n"
        "    return helper.doubled(2)\n",
        encoding="utf-8",
    )

    result = transpile_python_source(
        main_path.read_text(encoding="utf-8"),
        source_path=main_path,
        project_root=tmp_path,
        verify=True,
    )

    assert result.unsupported == ()
    assert "use pkg.helper." in result.scheda
    assert "return doubled using 2." in result.scheda
    module_names = sorted(module.name for module in result.modules)
    assert module_names == ["pkg.helper", "pkg.inner"]
    helper_module = next(module for module in result.modules if module.name == "pkg.helper")
    assert "use pkg.inner." in helper_module.scheda
    assert "Export doubled." in helper_module.scheda

    project = tmp_path / "built"
    for module in result.modules:
        target = project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    entry_path = project / "pkg" / "main.ct"
    entry_path.parent.mkdir(parents=True, exist_ok=True)
    entry_path.write_text(result.scheda, encoding="utf-8")
    python = compile_file(entry_path, module_root=project)
    namespace: dict[str, object] = {}
    exec(compile(python, "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 4


def test_transpile_python_source_lowers_module_used_as_value(tmp_path: Path) -> None:
    from scheda.compiler import compile_file

    (tmp_path / "util.py").write_text(
        "def helper(x):\n    return x\n", encoding="utf-8"
    )
    entry = tmp_path / "main.py"
    source = (
        "import util as util_alias\n"
        "\n"
        "\n"
        "def run():\n"
        "    mod = util_alias\n"
        "    return [mod.helper(4), mod.__name__]\n"
    )
    entry.write_text(source, encoding="utf-8")
    result = transpile_python_source(
        source, source_path=entry, project_root=tmp_path, verify=True
    )
    assert result.unsupported == ()
    assert "__ct_module_util_namespace__" in result.scheda
    project = tmp_path / "built"
    for module in result.modules:
        target = project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    built_entry = project / "main.ct"
    built_entry.write_text(result.scheda, encoding="utf-8")
    python = compile_file(built_entry, module_root=project)
    namespace: dict[str, object] = {}
    exec(compile(python, "<scheda>", "exec"), namespace)
    assert namespace["run"]() == [4, "util"]


def test_transpile_python_source_lowers_exception_subclasses() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "class EmptyStreamError(RuntimeError):\n"
        "    \"\"\"Raised when the stream ends.\"\"\"\n"
        "\n"
        "\n"
        "class QuotaError(ValueError):\n"
        "    pass\n"
        "\n"
        "\n"
        "def run():\n"
        "    err = QuotaError(\"limit reached\")\n"
        "    return str(err)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Class EmptyStreamError:" in result.scheda
    assert '  Field message as unknown, default "".' in result.scheda
    assert "  When created:" in result.scheda
    assert "  To __str__:" in result.scheda
    assert '  Set err to QuotaError using "limit reached".' in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "limit reached"


def test_transpile_python_source_lowers_exception_subclass_constructor() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "class QuotaError(ValueError):\n"
        "    def __init__(self, message, code):\n"
        "        super().__init__(message)\n"
        "        self.code = code\n"
        "\n"
        "\n"
        "def run():\n"
        "    e = QuotaError(\"limit\", 7)\n"
        "    return str(e) + \"|\" + str(e.code)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set property message on self to message." in result.scheda
    assert "  To __str__:" in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "limit|7"


def test_transpile_python_source_ignores_class_slots_and_supports_set_factory() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from dataclasses import dataclass, field\n"
        "\n"
        "\n"
        "@dataclass\n"
        "class Config:\n"
        "    name: str\n"
        "    tags: set = field(default_factory=set)\n"
        "\n"
        "\n"
        "class Box:\n"
        "    __slots__ = (\"size\",)\n"
        "\n"
        "    def __init__(self, size):\n"
        "        self.size = size\n"
        "\n"
        "\n"
        "def run():\n"
        "    config = Config(\"a\")\n"
        "    box = Box(3)\n"
        "    return config.name + str(box.size)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "__slots__" not in result.scheda
    assert "  Set __ct_arg_" in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "a3"


def test_transpile_python_source_fills_method_keyword_defaults() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "class Client:\n"
        "    def __init__(self, name, *, retries=3):\n"
        "        self.name = name\n"
        "        self.retries = retries\n"
        "\n"
        "    def call(self, target, *, timeout=10):\n"
        "        return target\n"
        "\n"
        "\n"
        "def run():\n"
        "    client = Client(\"a\")\n"
        "    client.call(5)\n"
        "    return client.retries\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert '  Set client to Client using "a", retries as 3.' in result.scheda
    assert "  Call method call on client with 5, timeout as 10." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 3


def test_transpile_python_source_supports_dataclass_inheritance() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from dataclasses import dataclass\n"
        "\n"
        "\n"
        "@dataclass\n"
        "class Item:\n"
        "    name: str\n"
        "    count: int = 0\n"
        "\n"
        "\n"
        "@dataclass\n"
        "class Special(Item):\n"
        "    bonus: int = 5\n"
        "\n"
        "\n"
        "def run():\n"
        "    s = Special(\"x\", 2, 9)\n"
        "    return s.name + str(s.count + s.bonus)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Class Special from Item:" in result.scheda
    assert "    expect count as unknown." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "x11"


def test_transpile_python_source_inherits_imported_project_class(tmp_path: Path) -> None:
    from scheda.compiler import compile_file

    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "base.py").write_text(
        "class Base:\n"
        "    def value(self):\n"
        "        return 1\n",
        encoding="utf-8",
    )
    main_path = package / "main.py"
    main_path.write_text(
        "from pkg.base import Base\n"
        "\n"
        "\n"
        "class Child(Base):\n"
        "    def doubled(self):\n"
        "        return self.value() * 2\n"
        "\n"
        "\n"
        "def run():\n"
        "    return Child().doubled()\n",
        encoding="utf-8",
    )

    result = transpile_python_source(
        main_path.read_text(encoding="utf-8"),
        source_path=main_path,
        project_root=tmp_path,
        verify=True,
    )

    assert result.unsupported == ()
    assert "Class Child from Base:" in result.scheda
    base_module = next(module for module in result.modules if module.name == "pkg.base")
    assert "Export class Base." in base_module.scheda

    project = tmp_path / "built"
    for module in result.modules:
        target = project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    entry_path = project / "pkg" / "main.ct"
    entry_path.parent.mkdir(parents=True, exist_ok=True)
    entry_path.write_text(result.scheda, encoding="utf-8")
    python = compile_file(entry_path, module_root=project)
    namespace: dict[str, object] = {}
    exec(compile(python, "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 2


def test_transpile_python_source_lowers_os_and_sys_surface() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import os\n"
        "import sys\n"
        "\n"
        "\n"
        "def run():\n"
        "    sys.path.insert(0, \"/tmp/x\")\n"
        "    sys.path.append(\"/tmp/y\")\n"
        "    if sys.platform.startswith(\"linux\"):\n"
        "        os.environ.pop(\"HERMES_CT_MISSING\", None)\n"
        "        os.environ.clear()\n"
        "        sys.stdout.flush()\n"
        "    interactive = sys.stdout.isatty()\n"
        "    return os.getcwd() + sys.platform + str(interactive)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'Set __ct_cond_' in result.scheda
    assert 'text starts with using platform name, "linux".' in result.scheda
    assert 'Call remove environment variable using "HERMES_CT_MISSING".' in result.scheda
    assert "Call clear environment variables." in result.scheda
    assert "Call flush output text." in result.scheda
    assert "Set interactive to standard output is terminal." in result.scheda
    assert "Set here to current directory." not in result.scheda
    assert "current directory" in result.scheda
    assert "platform name" in result.scheda
    assert "sys.path" not in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    import os
    import sys

    produced = namespace["run"]()
    assert produced.startswith(os.getcwd() + sys.platform)


def test_transpile_python_source_lowers_os_file_helpers() -> None:
    result = transpile_python_source(
        "import os\n"
        "\n"
        "\n"
        "def run(source, target, stale):\n"
        "    os.replace(source, target)\n"
        "    os.unlink(stale)\n"
        "    return 0\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Call rename path using source, target." in result.scheda
    assert "Call delete file using stale." in result.scheda


def test_transpile_python_source_lowers_sys_stdin_value_use() -> None:
    result = transpile_python_source(
        "import sys\n"
        "\n"
        "\n"
        "def run():\n"
        "    return sys.stdin\n",
        verify=True,
    )
    assert result.unsupported == ()
    assert "return input text stream." in result.scheda


def test_transpile_python_source_lowers_attribute_and_chained_assignment_targets() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "class Box:\n"
        "    def __init__(self):\n"
        "        self.x = 0\n"
        "        self.y = 0\n"
        "\n"
        "\n"
        "def take():\n"
        "    return (1, 2)\n"
        "\n"
        "\n"
        "def run():\n"
        "    box = Box()\n"
        "    box.x: int = 5\n"
        "    box.y: int\n"
        "    box.x, box.y = take()\n"
        "    box.x = box.y = 7\n"
        "    counts = {}\n"
        "    counts[\"a\"] = box.x = 3\n"
        "    return box.x + box.y\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set property x on box to 5." in result.scheda
    assert "  Set __ct_unpack_15_0 to item at using __ct_unpack_15 and 0." in result.scheda
    assert "  Set property x on box to __ct_unpack_16." in result.scheda
    assert "  Set property y on box to __ct_unpack_16." in result.scheda
    assert (
        '  Set counts to map put using counts and "a" and __ct_unpack_18.'
        in result.scheda
    )

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 10


def test_transpile_python_source_lowers_text_percent_formatting() -> None:
    result = transpile_python_source(
        "def render(rows, cols):\n"
        "    return b\"\\x1b[8;%d;%dt\" % (rows, cols)\n",
        verify=True,
    )
    assert result.unsupported == ()
    assert "remainder" not in result.scheda
    assert "percent formatting using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["render"](24, 80) == b"\x1b[8;24;80t"


def test_transpile_python_source_lowers_bare_raise_and_raise_from() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "class MyError(Exception):\n"
        "    pass\n"
        "\n"
        "\n"
        "def rethrow(flag):\n"
        "    try:\n"
        "        if flag:\n"
        "            raise ValueError(\"bad\")\n"
        "        return \"ok\"\n"
        "    except (ValueError, KeyError) as exc:\n"
        "        raise\n"
        "\n"
        "\n"
        "def wrap():\n"
        "    try:\n"
        "        raise ValueError(\"bad\")\n"
        "    except Exception as exc:\n"
        "        raise MyError(\"wrapped\") from exc\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        "  # Scheda Try catches any error; handler type ValueError, KeyError "
        "is not enforced." in result.scheda
    )
    assert "    Set __ct_raise_msg_11 to text of using exc." in result.scheda
    assert "    Set __ct_raise_11 to halt using __ct_raise_msg_11." in result.scheda
    assert (
        "    # Raise cause is not carried by Scheda; the message is kept."
        in result.scheda
    )
    assert '    Set __ct_raise_18 to halt using "wrapped".' in result.scheda
    compile_source(result.scheda)


def test_transpile_python_source_accepts_dotted_exception_handler_types() -> None:
    result = transpile_python_source(
        "import os\n"
        "\n"
        "\n"
        "def check():\n"
        "    try:\n"
        "        return os.getcwd()\n"
        "    except os.error as exc:\n"
        "        return str(exc)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        "  # Scheda Try catches any error; handler type os.error is not enforced."
        in result.scheda
    )


def test_transpile_python_source_lowers_os_sys_time_values_and_path_helpers() -> None:
    import os
    import sys
    import time

    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import os\n"
        "import sys\n"
        "import time\n"
        "\n"
        "\n"
        "def run():\n"
        "    return (os.name + os.sep + os.pathsep + os.path.expanduser(\"~\")\n"
        "            + os.path.normcase(\"AbC\") + os.path.realpath(\".\")\n"
        "            + time.strftime(\"%Y\") + sys.executable)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set __ct_op_7_12_l to os name plus path separator." in result.scheda
    assert '  Set __ct_op_7_12_r to expand user path using "~".' in result.scheda
    assert '  Set __ct_op_7_12_r to normalise path case using "AbC".' in result.scheda
    assert '  Set __ct_op_7_12_r to real path using ".".' in result.scheda
    assert '  Set __ct_op_7_12_r to format local time using "%Y".' in result.scheda
    assert "  Set __ct_op_7_12_r to python executable path." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    expected = (
        os.name + os.sep + os.pathsep + os.path.expanduser("~")
        + os.path.normcase("AbC") + os.path.realpath(".") + time.strftime("%Y")
        + sys.executable
    )
    assert namespace["run"]() == expected


def test_transpile_python_source_lowers_logging_module() -> None:
    import io
    import logging

    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import logging\n"
        "\n"
        "logger = logging.getLogger(\"ct.test\")\n"
        "\n"
        "\n"
        "def run():\n"
        "    logger.setLevel(logging.DEBUG)\n"
        "    logger.info(\"hello from ct\")\n"
        "    logging.warning(\"root warning\")\n"
        "    return logger.getEffectiveLevel()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert 'Set logger to log channel using "ct.test".' in result.scheda
    assert "  Call method setLevel on logger with log level debug." in result.scheda
    assert '  Call method info on logger with "hello from ct".' in result.scheda
    assert '  Call log warning using "root warning".' in result.scheda

    logger = logging.getLogger("ct.test")
    saved_handlers = list(logger.handlers)
    saved_level = logger.level
    saved_root = list(logging.getLogger().handlers)
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s:%(name)s:%(message)s"))
    root_stream = io.StringIO()
    root_handler = logging.StreamHandler(root_stream)
    try:
        logger.handlers[:] = [handler]
        logging.getLogger().handlers[:] = [root_handler]
        namespace: dict[str, object] = {}
        exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
        assert namespace["run"]() == logging.DEBUG
        assert "INFO:ct.test:hello from ct" in stream.getvalue()
        assert "root warning" in root_stream.getvalue()
    finally:
        logger.handlers[:] = saved_handlers
        logger.setLevel(saved_level)
        logging.getLogger().handlers[:] = saved_root


def test_transpile_python_source_renders_nested_function_references_as_callbacks() -> None:
    result = transpile_python_source(
        "def install(agent):\n"
        "    def handler(response):\n"
        "        try:\n"
        "            if 200 <= int(response.status_code) < 300:\n"
        "                agent.last = response.headers\n"
        "        except Exception:\n"
        "            return None\n"
        "    setattr(handler, \"_mark\", True)\n"
        "    agent.hooks = {\"response\": [handler]}\n"
        "    return handler\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  To handler:" in result.scheda
    assert (
        "  Call set property using callback handler, \"_mark\", and true."
        in result.scheda
    )
    assert '  Set property hooks on agent to {"response": [callback handler]}.' in result.scheda
    assert "  return callback handler." in result.scheda


def test_transpile_python_source_lowers_datetime_now_and_fromtimestamp() -> None:
    import datetime as dt

    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from datetime import datetime, UTC\n"
        "\n"
        "\n"
        "def now_text():\n"
        "    return datetime.now(UTC).isoformat()\n"
        "\n"
        "\n"
        "def zoned():\n"
        "    return datetime.now(tz=UTC).isoformat()\n"
        "\n"
        "\n"
        "def epoch():\n"
        "    return datetime.fromtimestamp(0, tz=UTC).isoformat()\n"
        "\n"
        "\n"
        "def local_epoch():\n"
        "    return datetime.fromtimestamp(0).isoformat()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  return method isoformat on current utc datetime." in result.scheda
    assert " to utc datetime from unix seconds using 0." in result.scheda
    assert " to local datetime from unix seconds using 0." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["epoch"]() == "1970-01-01T00:00:00+00:00"
    assert namespace["local_epoch"]() == dt.datetime.fromtimestamp(0).isoformat()
    assert namespace["now_text"]().endswith("+00:00")
    assert namespace["zoned"]().endswith("+00:00")


def test_transpile_python_source_lowers_module_datetime_and_alias_forms() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import datetime as dt\n"
        "\n"
        "\n"
        "def run():\n"
        "    return dt.datetime.fromtimestamp(0, tz=dt.timezone.utc).isoformat()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert " to utc datetime from unix seconds using 0." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "1970-01-01T00:00:00+00:00"


def test_transpile_python_source_lowers_pathlib_path_workflow(tmp_path) -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run(base):\n"
        "    root = Path(base)\n"
        "    target = root / \"sub\" / \"note.txt\"\n"
        "    target.parent.mkdir(parents=True, exist_ok=True)\n"
        "    target.write_text(\"hello\")\n"
        "    ok = (target.exists() and target.is_file() and target.name == \"note.txt\"\n"
        "          and target.suffix == \".txt\")\n"
        "    data = target.read_text()\n"
        "    return ok and data == \"hello\" and target.stem == \"note\" and target.parent.name == \"sub\"\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert '  Set root to path from text using base.' in result.scheda
    assert '  Call make directory using __ct_recv_7_4.' in result.scheda
    assert '  Call write text to file using target and "hello".' in result.scheda
    assert '  Set data to read file as text using target.' in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"](str(tmp_path)) is True
    assert (tmp_path / "sub" / "note.txt").read_text(encoding="utf-8") == "hello"


def test_transpile_python_source_lowers_pathlib_module_form_and_file_path() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import pathlib\n"
        "\n"
        "\n"
        "def here():\n"
        "    return pathlib.Path(__file__).parent.name\n"
        "\n"
        "\n"
        "def home_exists():\n"
        "    return pathlib.Path.home().exists()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set __ct_attr_5_11 to path from text using module file path." in result.scheda
    assert "  Set __ct_attr_5_11 to path parent using __ct_attr_5_11." in result.scheda
    assert "  return path exists using home path." in result.scheda

    namespace: dict[str, object] = {"__file__": "/tmp/demo/here.txt"}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["here"]() == "demo"
    assert isinstance(namespace["home_exists"](), bool)


def test_transpile_python_source_refuses_unmapped_path_methods() -> None:
    result = transpile_python_source(
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run(d):\n"
        "    p = Path(d)\n"
        "    return p.is_mount()\n",
        verify=True,
    )
    assert result.unsupported != ()


def test_transpile_python_source_lowers_pathlib_glob_and_iterdir(tmp_path) -> None:
    from scheda.compiler import compile_source

    (tmp_path / "b.txt").write_text("b", encoding="utf-8")
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "c.txt").write_text("c", encoding="utf-8")

    result = transpile_python_source(
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run(d):\n"
        "    p = Path(d)\n"
        "    globbed = sorted(p.glob(\"*.txt\"))\n"
        "    deep = sorted(p.rglob(\"*.txt\"))\n"
        "    entries = sorted(p.iterdir())\n"
        "    return len(globbed) == 2 and len(deep) == 3 and len(entries) == 3\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert " to path glob using p and \"*.txt\"." in result.scheda
    assert " to path rglob using p and \"*.txt\"." in result.scheda
    assert " to list directory paths using p." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"](str(tmp_path)) is True


def test_transpile_python_source_lowers_contextlib_managers() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import contextlib\n"
        "\n"
        "\n"
        "def run():\n"
        "    with contextlib.suppress(ValueError, KeyError):\n"
        "        int(\"not a number\")\n"
        "    with contextlib.nullcontext(5) as value:\n"
        "        got = value\n"
        "    with contextlib.ExitStack() as stack:\n"
        "        label = \"ok\"\n"
        "    return str(got) + \":\" + label\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        "  # Scheda Try catches any error; suppressed types ValueError, KeyError "
        "are not enforced." in result.scheda
    )
    assert "  Try:" in result.scheda
    assert "  With null context with result using 5 as value:" in result.scheda
    assert "  With exit stack as stack:" in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "5:ok"


def test_transpile_python_source_lowers_uuid_and_shutil(tmp_path) -> None:
    from scheda.compiler import compile_source

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.txt").write_text("hi", encoding="utf-8")

    result = transpile_python_source(
        "import uuid\n"
        "import shutil\n"
        "\n"
        "\n"
        "def run(base):\n"
        "    token = uuid.uuid4()\n"
        "    name = uuid.uuid5(uuid.NAMESPACE_URL, \"example.com\")\n"
        "    text = str(token)\n"
        "    parsed = uuid.UUID(text)\n"
        "    where = shutil.which(\"sh\")\n"
        "    shutil.copytree(base + \"/src\", base + \"/dst\")\n"
        "    shutil.copy2(base + \"/src/a.txt\", base + \"/moved.txt\")\n"
        "    shutil.copyfile(base + \"/src/a.txt\", base + \"/only.txt\")\n"
        "    return (len(text) == 36 and str(parsed) == text\n"
        "            and len(str(name)) == 36 and where is not None)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set token to new uuid." in result.scheda
    assert '  Set name to uuid5 namespaced using uuid namespace url, "example.com".' in result.scheda
    assert '  Set where to find executable path using "sh".' in result.scheda
    assert "Call copy directory tree using " in result.scheda
    assert "Call copy file using " in result.scheda
    assert "Call copy file contents using " in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"](str(tmp_path)) is True
    assert (tmp_path / "dst" / "a.txt").read_text(encoding="utf-8") == "hi"
    assert (tmp_path / "moved.txt").exists()
    assert (tmp_path / "only.txt").exists()


def test_transpile_python_source_handles_typing_annotations_and_guarded_imports() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from __future__ import annotations\n"
        "\n"
        "from typing import TYPE_CHECKING, Any, Optional, List, Dict, cast\n"
        "\n"
        "if TYPE_CHECKING:\n"
        "    import sqlite3\n"
        "    from collections import OrderedDict\n"
        "\n"
        "VALUES: List[int] = [1, 2, 3]\n"
        "\n"
        "\n"
        "def label(value: Optional[Any]) -> str:\n"
        "    if TYPE_CHECKING:\n"
        "        return \"never\"\n"
        "    items: Dict[str, int] = {\"a\": 1}\n"
        "    total = cast(int, items[\"a\"]) + len(VALUES)\n"
        "    return str(value) + \":\" + str(total)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "sqlite3" not in result.scheda
    assert "never" not in result.scheda
    assert '  Set items to {"a": 1}.' in result.scheda
    assert "  Set __ct_op_16_12_l to items[\"a\"]." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["label"](4) == "4:4"


def test_transpile_python_source_ignores_typing_only_aliases() -> None:
    result = transpile_python_source(
        "from typing import TypeVar, Callable\n"
        "\n"
        "T = TypeVar(\"T\")\n"
        "Alias = Callable[[int], bool]\n",
        verify=True,
    )
    assert result.unsupported == ()
    assert "T" not in result.scheda.split("\n")[3]


def test_transpile_python_source_lowers_tempfile_managers() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import tempfile\n"
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run():\n"
        "    with tempfile.TemporaryDirectory() as root:\n"
        "        target = Path(root) / \"a.txt\"\n"
        "        target.write_text(\"hi\")\n"
        "        ok = target.exists()\n"
        "    mk = tempfile.mkdtemp()\n"
        "    base = tempfile.gettempdir()\n"
        "    with tempfile.NamedTemporaryFile() as handle:\n"
        "        label = \"file\"\n"
        "    return ok and len(mk) > 0 and len(base) > 0 and label == \"file\"\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  With temporary directory manager as root:" in result.scheda
    assert "  Set mk to temporary directory path." in result.scheda
    assert "  Set base to temporary directory base." in result.scheda
    assert "  With temporary file manager as handle:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() is True


def test_transpile_python_source_lowers_threading_primitives() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import threading\n"
        "\n"
        "\n"
        "def worker():\n"
        "    return 1\n"
        "\n"
        "\n"
        "def run():\n"
        "    t = threading.Thread(target=worker, daemon=True)\n"
        "    t.start()\n"
        "    t.join()\n"
        "    lock = threading.Lock()\n"
        "    with lock:\n"
        "        flag = True\n"
        "    event = threading.Event()\n"
        "    event.set()\n"
        "    return event.is_set() and flag and not t.is_alive()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set t to new thread using callback worker, [], {}, true, and nil." in result.scheda
    assert "  Set lock to new lock." in result.scheda
    assert "  Set event to new event." in result.scheda
    assert "  With lock as __ct_with_13_0:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() is True


def test_transpile_python_source_lowers_subprocess_calls() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import subprocess\n"
        "import sys\n"
        "\n"
        "\n"
        "def run():\n"
        "    done = subprocess.run([sys.executable, \"-c\", \"print('hello')\"], capture_output=True, text=True, check=False)\n"
        "    code = subprocess.call([sys.executable, \"-c\", \"pass\"])\n"
        "    out = subprocess.check_output([sys.executable, \"-c\", \"print('hi')\"], text=True)\n"
        "    proc = subprocess.Popen([sys.executable, \"-c\", \"pass\"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)\n"
        "    proc.wait()\n"
        "    return (done.stdout.strip() == \"hello\" and done.returncode == 0 and code == 0\n"
        "            and out.strip() == \"hi\" and proc.returncode == 0)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert '  Set done to run process using [' in result.scheda
    assert '{"capture_output": true, "text": true, "check": false}.' in result.scheda
    assert '  Set code to call command using [' in result.scheda
    assert '  Set out to command output using [' in result.scheda
    assert '  Set proc to start process using [' in result.scheda
    assert '{"stdout": pipe option, "stderr": devnull option}.' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() is True


def test_transpile_python_source_lowers_base64_platform_and_math_modules() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import base64\n"
        "import math\n"
        "import platform\n"
        "\n"
        "\n"
        "def run():\n"
        "    coded = base64.b64encode(b\"hello\")\n"
        "    raw = base64.b64decode(coded).decode(\"utf-8\")\n"
        "    url = base64.urlsafe_b64encode(b\"a?b\").decode(\"ascii\")\n"
        "    back = base64.urlsafe_b64decode(url).decode(\"ascii\")\n"
        "    return (raw == \"hello\" and \"x\" in platform.system().lower()\n"
        "            and platform.machine() != \"\" and platform.python_version() != \"\"\n"
        "            and math.isfinite(1.5) and not math.isnan(1.5) and math.ceil(1.2) == 2\n"
        "            and math.floor(1.8) == 1 and abs(math.sqrt(4) - 2.0) < 1e-9\n"
        "            and abs(math.pi - 3.14159) < 0.001 and back == \"a?b\")\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert " to encode base64 using " in result.scheda
    assert " to decode base64 using " in result.scheda
    assert " to encode base64 url using " in result.scheda
    assert " to finite number using 1.5." in result.scheda
    assert " to ceiling number using 1.2." in result.scheda
    assert " to square root number using 4." in result.scheda
    assert "1e-09" not in result.scheda
    assert "0.000000001" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() is True


def test_transpile_python_source_renders_scientific_float_literals_as_decimals() -> None:
    result = transpile_python_source(
        "def threshold():\n"
        "    return 1e-9\n",
        verify=True,
    )
    assert result.unsupported == ()
    assert "  return 0.000000001." in result.scheda


def test_transpile_python_source_lowers_contextvars_module() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import contextvars\n"
        "\n"
        "current = contextvars.ContextVar(\"current\", default=\"none\")\n"
        "\n"
        "\n"
        "def run():\n"
        "    current.set(\"a\")\n"
        "    first = current.get()\n"
        "    token = current.set(\"b\")\n"
        "    second = current.get()\n"
        "    current.reset(token)\n"
        "    third = current.get()\n"
        "    snapshot = contextvars.copy_context()\n"
        "    return first + second + third\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        'Set current to new context variable with default using "current", "none".'
        in result.scheda
    )
    assert "  Set snapshot to context snapshot." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == "aba"


def test_transpile_python_source_lowers_argparse_parser() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import argparse\n"
        "\n"
        "\n"
        "def build():\n"
        "    parser = argparse.ArgumentParser(prog=\"demo\", description=\"demo parser\")\n"
        "    parser.add_argument(\"--name\", default=\"world\")\n"
        "    parser.add_argument(\"--count\", type=int, default=1)\n"
        "    args = parser.parse_args([\"--name\", \"kris\", \"--count\", \"3\"])\n"
        "    return args.name + \":\" + str(args.count) + \":\" + str(parser.prog)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        '  Set parser to new argument parser using [], '
        '{"prog": "demo", "description": "demo parser"}.' in result.scheda
    )
    assert (
        '  Call method add_argument on parser with "--name", default as "world".'
        in result.scheda
    )
    assert (
        '  Call method add_argument on parser with "--count", type as callback __ctcall_int, '
        'and default as 1.' in result.scheda
    )
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["build"]() == "kris:3:demo"


def test_transpile_python_source_lowers_dict_key_set_operations() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def common(a, b):\n"
        "    return sorted(a.keys() & b.keys())\n"
        "\n"
        "\n"
        "def every(a, b):\n"
        "    return sorted(a.keys() | b.keys())\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert " to key set intersection using " in result.scheda
    assert " to key set union using " in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["common"]({"x": 1, "y": 2}, {"y": 3, "z": 4}) == ["y"]
    assert namespace["every"]({"x": 1, "y": 2}, {"y": 3, "z": 4}) == ["x", "y", "z"]


def test_transpile_python_source_lowers_open_builtin(tmp_path) -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def write_and_read(path):\n"
        "    with open(path, \"w\", encoding=\"utf-8\") as handle:\n"
        "        handle.write(\"data\")\n"
        "    with open(path) as handle:\n"
        "        return handle.read()\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        '  With open file using path, "w", and {"encoding": "utf-8"} as handle:'
        in result.scheda
    )
    assert '  With open file using path, "r", and {} as handle:' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    target = tmp_path / "out.txt"
    assert namespace["write_and_read"](str(target)) == "data"


def test_transpile_python_source_lowers_raise_variants() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def multi():\n"
        "    try:\n"
        "        raise ValueError(\"a\", 5)\n"
        "    except Exception as exc:\n"
        "        return str(exc)\n"
        "\n"
        "\n"
        "def rethrow():\n"
        "    try:\n"
        "        try:\n"
        "            raise ValueError(\"bad\")\n"
        "        except Exception:\n"
        "            raise\n"
        "    except Exception as exc:\n"
        "        return \"bad\" in str(exc)\n"
        "\n"
        "\n"
        "def leave():\n"
        "    raise SystemExit(3)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        'to exception arguments text using ["a", 5].' in result.scheda
    )
    assert "  Otherwise with __ct_handler_12:" in result.scheda
    assert "  Set __ct_raise_19 to exit with value using 3." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["multi"]().endswith("('a', 5)")
    assert namespace["rethrow"]() is True
    with pytest.raises(SystemExit) as exit_info:
        namespace["leave"]()
    assert exit_info.value.code == 3


def test_transpile_python_source_lowers_path_open_and_text_options(tmp_path) -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run(path):\n"
        "    p = Path(path)\n"
        "    with p.open(\"w\", encoding=\"utf-8\") as handle:\n"
        "        handle.write(\"x\")\n"
        "    return p.read_text(encoding=\"utf-8-sig\")\n"
        "\n"
        "\n"
        "def write_fd(fd):\n"
        "    import os\n"
        "    with os.fdopen(fd, \"w\", encoding=\"utf-8\") as handle:\n"
        "        handle.write(\"hello\")\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        '  With open file using p, "w", and {"encoding": "utf-8"} as handle:'
        in result.scheda
    )
    assert (
        '  return read text file options using p, {"encoding": "utf-8-sig"}.'
        in result.scheda
    )
    assert (
        '  With open file descriptor using fd, "w", and {"encoding": "utf-8"} as handle:'
        in result.scheda
    )
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    target = tmp_path / "data.txt"
    assert namespace["run"](str(target)) == "x"
    import os
    fd = os.open(str(tmp_path / "fd.txt"), os.O_WRONLY | os.O_CREAT, 0o644)
    namespace["write_fd"](fd)
    assert (tmp_path / "fd.txt").read_text(encoding="utf-8") == "hello"


def test_transpile_python_source_lowers_sqlite3_and_hmac(tmp_path) -> None:
    import hashlib as py_hashlib
    import hmac as py_hmac

    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import hmac\n"
        "import hashlib\n"
        "import sqlite3\n"
        "\n"
        "\n"
        "def store(path):\n"
        "    conn = sqlite3.connect(path)\n"
        "    conn.row_factory = sqlite3.Row\n"
        "    conn.execute(\"CREATE TABLE t (a INTEGER)\")\n"
        "    conn.execute(\"INSERT INTO t VALUES (?)\", (5,))\n"
        "    rows = conn.execute(\"SELECT a FROM t\").fetchall()\n"
        "    conn.commit()\n"
        "    conn.close()\n"
        "    return rows[0][\"a\"]\n"
        "\n"
        "\n"
        "def sign(key, msg):\n"
        "    sig = hmac.new(key, msg, hashlib.sha256).hexdigest()\n"
        "    return hmac.compare_digest(sig, sig)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert '  Set conn to open database using path, {}.' in result.scheda
    assert "  Set property row_factory on conn to database row type." in result.scheda
    assert " to new message signature using " in result.scheda
    assert "  return signature matches using sig, sig." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["store"](str(tmp_path / "data.db")) == 5
    key = bytes.fromhex("6b6579")
    message = bytes.fromhex("626f6479")
    assert namespace["sign"](key, message) is True
    expected = py_hmac.new(key, message, py_hashlib.sha256).hexdigest()
    assert namespace["sign"](key, message) == py_hmac.compare_digest(expected, expected)


def test_transpile_python_source_lowers_socket_calls() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import socket\n"
        "\n"
        "\n"
        "def run():\n"
        "    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
        "    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
        "    server.bind((\"127.0.0.1\", 0))\n"
        "    server.listen(1)\n"
        "    port = server.getsockname()[1]\n"
        "    client = socket.create_connection((\"127.0.0.1\", port), timeout=2)\n"
        "    ok = client.getsockname()[0] == \"127.0.0.1\" and port > 0\n"
        "    client.close()\n"
        "    server.close()\n"
        "    return ok\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert (
        "  Set server to new socket family and kind using inet family, stream socket."
        in result.scheda
    )
    assert 'tuple from using ["127.0.0.1", 0].' in result.scheda
    assert "Call bind socket using " in result.scheda
    assert 'tuple from using ["127.0.0.1", port].' in result.scheda
    assert "Set client to open socket connection using " in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() is True


def test_transpile_python_source_lowers_subscript_augassign_and_delete() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def run():\n"
        "    xs = [1, 2, 3]\n"
        "    xs[1] += 10\n"
        "    d = {\"a\": 1, \"b\": 2}\n"
        "    d[\"a\"] += 5\n"
        "    del d[\"b\"]\n"
        "    del xs[0]\n"
        "    return xs[0] + xs[1] + d[\"a\"]\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Call put entry using xs, __ct_aug_index_3_4, and __ct_aug_3_4." in result.scheda
    assert '  Call remove entry using d, "b".' in result.scheda
    assert "  Call remove entry using xs, 0." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 21


def test_transpile_python_source_lowers_os_surface_two_json_and_modules(tmp_path) -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import os\n"
        "import sys\n"
        "\n"
        "\n"
        "def run(path):\n"
        "    fd = os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)\n"
        "    os.write(fd, b\"hi\")\n"
        "    os.fsync(fd)\n"
        "    os.close(fd)\n"
        "    size = os.path.getsize(path)\n"
        "    stem, ext = os.path.splitext(\"a.txt\")\n"
        "    table = sys.modules\n"
        "    return size == 2 and stem == \"a\" and ext == \".txt\" and isinstance(table, dict)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "open path descriptor with mode using " in result.scheda
    assert "  Call write file descriptor data using " in result.scheda
    assert "  Set size to path size using path." in result.scheda
    assert "  Set stem to item at using __ct_unpack_10 to " in result.scheda or (
        "path split extension using \"a.txt\"." in result.scheda
    )
    assert "  Set table to module table." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"](str(tmp_path / "data.bin")) is True


def test_transpile_python_source_lowers_os_scandir_with_and_makedirs(tmp_path) -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import os\n"
        "\n"
        "\n"
        "def run(base):\n"
        "    target = os.path.join(base, \"sub\", \"deep\")\n"
        "    os.makedirs(target, exist_ok=True)\n"
        "    count = 0\n"
        "    with os.scandir(target) as entries:\n"
        "        for entry in entries:\n"
        "            count += 1\n"
        "    return count\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert '  Call make directories using target, {"exist_ok": true}.' in result.scheda
    assert "  Set entries to scan directory using target." in result.scheda
    assert "  Repeat for each entry in entries:" in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"](str(tmp_path)) == 0
    assert (tmp_path / "sub" / "deep").is_dir()


def test_transpile_python_source_lowers_raise_variants_and_exception_values() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "import sqlite3\n"
        "\n"
        "\n"
        "class SessionError(Exception):\n"
        "    pass\n"
        "\n"
        "\n"
        "def run(kind):\n"
        "    errors = [SessionError(\"boom\")]\n"
        "    if kind == 1:\n"
        "        raise sqlite3.OperationalError(\"disk full\")\n"
        "    if kind == 2:\n"
        "        raise OSError(5, \"input/output error\")\n"
        "    if kind == 3:\n"
        "        raise SessionError(\"a\", \"b\")\n"
        "    if kind == 4:\n"
        "        raise errors[0]\n"
        "    return \"ok\"\n"
        "\n"
        "\n"
        "def values():\n"
        "    first = ValueError(\"boom\")\n"
        "    second = OSError(5, \"io\")\n"
        "    return str(first) + \"|\" + str(second)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert '    Set __ct_raise_11 to halt using "disk full".' in result.scheda
    assert 'exception arguments text using [5, "input/output error"]' in result.scheda
    assert 'exception arguments text using ["a", "b"]' in result.scheda
    assert "    Set __ct_raise_value_17 to item at using errors and 0." in result.scheda
    assert '  Set first to new named error using "ValueError", ["boom"].' in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    expected_messages = {
        1: "disk full",
        2: "(5, 'input/output error')",
        3: "('a', 'b')",
        4: "boom",
    }
    for kind, expected in expected_messages.items():
        try:
            namespace["run"](kind)
        except Exception as exc:  # noqa: BLE001
            assert expected in str(exc)
        else:
            raise AssertionError(f"run({kind}) did not raise")
    assert namespace["values"]() == "boom|[Errno 5] io"


def test_transpile_python_source_lowers_range_step_os_walk_json_options_and_targets(tmp_path) -> None:
    import json

    from scheda.compiler import compile_source

    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "b.txt").write_text("y", encoding="utf-8")
    result = transpile_python_source(
        "import json\n"
        "import os\n"
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run(root, values):\n"
        "    total = 0\n"
        "    for i in range(0, 6, 2):\n"
        "        total += i\n"
        "    seen = 0\n"
        "    for dirpath, dirnames, filenames in os.walk(root):\n"
        "        seen += len(filenames)\n"
        "    payload = json.dumps({\"b\": 1, \"a\": \"x\"}, ensure_ascii=False, sort_keys=True, separators=(\",\", \":\"), allow_nan=False)\n"
        "    config = dict(base=root, extra=len(values))\n"
        "    config.setdefault(\"items\", {})[\"x\"] = 7\n"
        "    values[:] = [v for v in values if v > 1]\n"
        "    resolved = Path(root).resolve(strict=False)\n"
        "    return total + config[\"items\"][\"x\"] + len(values) + seen + len(str(resolved)) + len(payload)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "range numbers step using 0, 6, and 2" in result.scheda
    assert "walk directory using root, {}" in result.scheda
    assert "json text with options using " in result.scheda
    assert 'Call put entry using __ct_target_15_0, "x", and 7.' in result.scheda
    assert "Call replace all entries using values, " in result.scheda
    assert "resolved path strict using " in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    expected_payload = json.dumps({"b": 1, "a": "x"}, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    expected = 6 + 7 + 2 + 2 + len(str(tmp_path.resolve())) + len(expected_payload)
    assert namespace["run"](str(tmp_path), [1, 2, 3]) == expected


def test_transpile_python_source_lowers_module_globals_and_dict_keywords() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def run(item):\n"
        "    ns = dict(globals())\n"
        "    merged = dict(item, id=5)\n"
        "    globals()[\"zz\"] = 42\n"
        "    return globals().get(\"zz\") + merged[\"id\"] + len(ns) * 0\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set ns to map from using module globals." in result.scheda
    assert "map from base and named entries using item, {\"id\": 5}" in result.scheda
    assert "Call replace all entries" not in result.scheda
    assert "  Call put entry using __ct_target_4_0, \"zz\", and 42." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]({"a": 1}) == 47


def test_transpile_python_source_lowers_path_stat_mkdir_rmtree_and_re_sub_flags(tmp_path) -> None:
    import re as py_re

    from scheda.compiler import compile_source

    (tmp_path / "gone").mkdir()
    (tmp_path / "gone" / "file.txt").write_text("x", encoding="utf-8")
    result = transpile_python_source(
        "import re\n"
        "import shutil\n"
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def run(base):\n"
        "    target = Path(base) / \"sub\" / \"deep\"\n"
        "    target.mkdir(parents=True, exist_ok=True)\n"
        "    single = Path(base) / \"one\"\n"
        "    single.mkdir()\n"
        "    size = single.stat().st_size\n"
        "    single.chmod(0o755)\n"
        "    text = re.sub(r\"a+\", \"b\", \"caaat\", flags=re.IGNORECASE)\n"
        "    shutil.rmtree(str(Path(base) / \"gone\"), ignore_errors=True)\n"
        "    return size + len(text) + (1 if target.is_dir() else 0)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Call make directory using target." in result.scheda
    assert "  Call make single directory using single." in result.scheda
    assert "  Set __ct_attr_11_11 to path stat result using single." in result.scheda
    assert "  Call change path mode using single, 493." in result.scheda
    assert (
        "replace regular expression with flags using \"caaat\", \"a+\", \"b\", and 2"
        in result.scheda
    )
    assert "remove directory options using " in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    actual = namespace["run"](str(tmp_path))
    expected_size = (tmp_path / "one").stat().st_size
    assert actual == expected_size + len("cbt") + 1
    assert not (tmp_path / "gone").exists()
    assert py_re.sub("a+", "b", "caaat", flags=py_re.IGNORECASE) == "cbt"


def test_transpile_python_source_lowers_input_and_list_ifexp_join() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "def run(parents, flag):\n"
        "    return parents + ([1] if flag else [])\n",
        verify=True,
    )
    assert result.unsupported == ()
    assert "list join using " in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]([0], True) == [0, 1]
    assert namespace["run"]([0], False) == [0]

    input_result = transpile_python_source(
        "def ask():\n"
        "    return input(\"Name? \")\n",
        verify=True,
    )
    assert input_result.unsupported == ()
    assert "  return read input line with prompt using \"Name? \"." in input_result.scheda


def test_transpile_python_source_lowers_staticmethod_abstractmethod_and_mixin_dispatch() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from abc import ABC, abstractmethod\n"
        "from typing import overload\n"
        "\n"
        "\n"
        "class Tools(ABC):\n"
        "    @staticmethod\n"
        "    def add(a, b):\n"
        "        return a + b\n"
        "\n"
        "    @abstractmethod\n"
        "    def marker(self):\n"
        "        return 1\n"
        "\n"
        "    def run(self):\n"
        "        return self.add(2, 3)\n"
        "\n"
        "\n"
        "class Mixin:\n"
        "    def create(self, sid):\n"
        "        return self._session(sid) + self.scope\n"
        "\n"
        "\n"
        "class Impl(Mixin):\n"
        "    def __init__(self, scope):\n"
        "        self.scope = scope\n"
        "\n"
        "    def _session(self, sid):\n"
        "        return sid\n"
        "\n"
        "\n"
        "@overload\n"
        "def pick(x: int) -> int: ...\n"
        "\n"
        "@overload\n"
        "def pick(x: str) -> str: ...\n"
        "\n"
        "\n"
        "def pick(x):\n"
        "    return x\n"
        "\n"
        "\n"
        "def run():\n"
        "    t = Tools()\n"
        "    return t.add(4, 5) + t.run() + Impl(2).create(4) + pick(1)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  To add:" in result.scheda
    assert "    expect a as unknown." in result.scheda
    assert "    expect b as unknown." in result.scheda
    assert 'call method using self, "_session", [sid]' in result.scheda
    assert 'read attribute using self and "scope"' in result.scheda
    assert result.scheda.count("To pick:") == 1

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 14 + 6 + 1


def test_transpile_python_source_lowers_collections_helpers() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from collections import Counter, deque, defaultdict, OrderedDict\n"
        "\n"
        "\n"
        "def run(items):\n"
        "    c = Counter(items)\n"
        "    dq = deque(items, maxlen=3)\n"
        "    dd = defaultdict(list)\n"
        "    dd[\"a\"].append(1)\n"
        "    od = OrderedDict([(\"x\", 1)])\n"
        "    return c[\"a\"] + len(dq) + dd[\"a\"][0] + od[\"x\"]\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set c to new counter from using items." in result.scheda
    assert '  Set dq to new deque options using [items], {"maxlen": 3}.' in result.scheda
    assert '  Set dd to new default map from builtin using "list".' in result.scheda
    assert "  Set od to new ordered map from using " in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"](["a", "b"]) == 5


def test_transpile_python_source_lowers_urllib_parse_and_request(tmp_path) -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from urllib.parse import urlparse, urlsplit, quote, unquote, urlencode, parse_qs, urljoin\n"
        "import urllib.request\n"
        "\n"
        "\n"
        "def run(url):\n"
        "    p = urlparse(url)\n"
        "    s = urlsplit(url)\n"
        "    q = urlencode({\"a\": \"x y\", \"b\": 2})\n"
        "    parsed = parse_qs(q)\n"
        "    enc = quote(\"a b/c\", \"/\")\n"
        "    return p.netloc + \"|\" + s.scheme + \"|\" + parsed[\"a\"][0] + \"|\" + unquote(enc) + \"|\" + urljoin(url, \"/x\")\n"
        "\n"
        "\n"
        "def fetch(url):\n"
        "    req = urllib.request.Request(url, headers={\"X-Test\": \"1\"})\n"
        "    with urllib.request.urlopen(req, timeout=5) as response:\n"
        "        return response.read().decode(\"utf-8\")\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "  Set p to parse url using url." in result.scheda
    assert "  Set q to encode url query using " in result.scheda
    assert "  Set req to new http request using [url], {\"headers\": {\"X-Test\": \"1\"}}." in result.scheda
    assert "  With open url request using [req], {\"timeout\": 5} as response:" in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert (
        namespace["run"]("https://example.com/p?x=1")
        == "example.com|https|x y|a b/c|https://example.com/x"
    )
    sample = tmp_path / "sample.txt"
    sample.write_text("hello", encoding="utf-8")
    assert namespace["fetch"](sample.as_uri()) == "hello"


def test_transpile_python_source_lowers_dataclass_helpers() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "from dataclasses import dataclass, replace, asdict, is_dataclass, fields\n"
        "\n"
        "\n"
        "@dataclass\n"
        "class Point:\n"
        "    x: int\n"
        "    y: int\n"
        "\n"
        "\n"
        "def run():\n"
        "    p = Point(1, 2)\n"
        "    q = replace(p, x=5)\n"
        "    d = asdict(q)\n"
        "    return d[\"x\"] + len(fields(q)) + (10 if is_dataclass(q) else 0)\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Field ct_dataclass_marker as boolean, default true." in result.scheda
    assert '  Set q to replace dataclass fields using p, {"x": 5}.' in result.scheda
    assert "  Set d to dataclass as dict using q." in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 17


def test_transpile_python_source_lowers_global_module_cells_and_splitlines() -> None:
    from scheda.compiler import compile_source

    result = transpile_python_source(
        "COUNT = 0\n"
        "NAMES = []\n"
        "FLAG = True\n"
        "\n"
        "\n"
        "def bump():\n"
        "    global COUNT\n"
        "    COUNT += 1\n"
        "\n"
        "\n"
        "def add(name):\n"
        "    global NAMES\n"
        "    NAMES.append(name)\n"
        "\n"
        "\n"
        "def reset():\n"
        "    global COUNT, FLAG\n"
        "    COUNT = 0\n"
        "    FLAG = False\n"
        "\n"
        "\n"
        "def read():\n"
        "    return COUNT\n"
        "\n"
        "\n"
        "def shadow():\n"
        "    COUNT = 99\n"
        "    return COUNT\n"
        "\n"
        "\n"
        "def run(text):\n"
        "    bump()\n"
        "    bump()\n"
        "    add(\"a\")\n"
        "    a = read()\n"
        "    b = FLAG\n"
        "    c = len(NAMES)\n"
        "    d = shadow()\n"
        "    e = read()\n"
        "    reset()\n"
        "    f = read()\n"
        "    return a + b + c + d + e + f + len(text.splitlines())\n",
        verify=True,
    )

    assert result.unsupported == ()
    assert "Set COUNT to [0]." in result.scheda
    assert "Set NAMES to [[]]." in result.scheda
    assert "Call put entry using COUNT, 0, and __ct_aug_" in result.scheda
    assert "Call put entry using FLAG, 0, and false." in result.scheda
    assert "  Set COUNT to 99." in result.scheda
    assert "split lines using text" in result.scheda

    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["run"]("a\nb\nc") == 105 + 3


def test_transpile_python_source_lowers_remaining_assignment_value_shapes() -> None:
    source = (
        "from typing import Optional\n"
        "from pathlib import Path\n"
        "from concurrent.futures import ThreadPoolExecutor\n"
        "\n"
        "class Box:\n"
        "    @staticmethod\n"
        "    def make(db, *, source, session_key, flag=False, **extra):\n"
        "        return [db, source, session_key, flag, extra]\n"
        "    def run(self, db, source, session_key):\n"
        "        return self.make(db, source=source, session_key=session_key)\n"
        "\n"
        "def values(xs, text):\n"
        "    g = lambda a, b=2, *args, c=3, **kwargs: [a, b, list(args), c, kwargs]\n"
        "    rev = text[::-1]\n"
        "    part = text[::2]\n"
        "    top = max(0, *xs)\n"
        "    picked = [ref for *_rest, ref in zip(xs, xs)]\n"
        "    local = dict(locals())\n"
        "    kind, fallback = (Optional[int], None)\n"
        "    pool = ThreadPoolExecutor(2, thread_name_prefix=\"p\")\n"
        "    pool.shutdown(wait=False)\n"
        "    return [g(1, c=9, extra=True), rev, part, top, picked,\n"
        "            local[\"top\"], str(kind), Box().run(1, \"s\", \"k\")]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["values"]([1, 4, 3], "abcd") == [
        [1, 2, [], 9, {"extra": True}], "dcba", "ac", 4, [1, 4, 3],
        4, "typing.Optional[int]", [1, "s", "k", False, {}],
    ]


def test_transpile_python_source_lowers_function_decorators() -> None:
    from scheda.compiler import compile_source

    source = (
        "import functools\n"
        "from contextlib import contextmanager\n"
        "\n"
        "def make_route(path):\n"
        "    def decorator(fn):\n"
        "        fn.route = path\n"
        "        return fn\n"
        "    return decorator\n"
        "\n"
        "@make_route(\"/x\")\n"
        "def target():\n"
        "    return 1\n"
        "\n"
        "@functools.lru_cache(maxsize=8)\n"
        "def square(x):\n"
        "    return x * x\n"
        "\n"
        "def tag(fn):\n"
        "    return fn\n"
        "\n"
        "class Box:\n"
        "    @tag\n"
        "    def value(self):\n"
        "        return 3\n"
        "\n"
        "def run():\n"
        "    box = Box()\n"
        "    return [target.route, square(4), square(4), box.value()]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Decorate callback tag.\n" in result.scheda
    assert 'invoke module attribute using "functools", "lru_cache"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["/x", 16, 16, 3]


def test_transpile_python_source_accepts_contextmanager_decorator() -> None:
    source = (
        "from contextlib import contextmanager\n"
        "\n"
        "@contextmanager\n"
        "def managed(value):\n"
        "    yield value\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert (
        'Decorate module attribute using "contextlib" and "contextmanager".'
        in result.scheda
    )


def test_transpile_python_source_lowers_multi_handler_try() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(mode):\n"
        "    value = \"start\"\n"
        "    try:\n"
        "        if mode == \"zero\":\n"
        "            value = 1 / 0\n"
        "        elif mode == \"key\":\n"
        "            value = {}[\"missing\"]\n"
        "        else:\n"
        "            value = \"ok\"\n"
        "    except ZeroDivisionError:\n"
        "        value = \"zero\"\n"
        "    except (KeyError, IndexError):\n"
        "        value = \"group\"\n"
        "    else:\n"
        "        value += \":else\"\n"
        "    return value\n"
        "\n"
        "def run_finally(mode):\n"
        "    value = \"start\"\n"
        "    try:\n"
        "        if mode == \"zero\":\n"
        "            value = 1 / 0\n"
        "        else:\n"
        "            value = \"ok\"\n"
        "    except ZeroDivisionError:\n"
        "        value = \"zero\"\n"
        "    except KeyError:\n"
        "        value = \"group\"\n"
        "    finally:\n"
        "        value += \":fin\"\n"
        "    return value\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "Otherwise on class value using \"ZeroDivisionError\":" in result.scheda
    assert "Otherwise on tuple from using [" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]("zero") == "zero"
    assert namespace["run"]("key") == "group"
    assert namespace["run"]("ok") == "ok:else"
    assert namespace["run_finally"]("zero") == "zero:fin"
    assert namespace["run_finally"]("ok") == "ok:fin"


def test_transpile_python_source_lowers_external_class_bases() -> None:
    from scheda.compiler import compile_source

    source = (
        "from typing import NamedTuple\n"
        "\n"
        "class Label(str):\n"
        "    def shouted(self):\n"
        "        return self.upper()\n"
        "\n"
        "class Pair(NamedTuple):\n"
        "    left: int\n"
        "    right: int\n"
        "\n"
        "def run():\n"
        "    return Label(\"hi\").shouted()\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert 'Class Label from class value using "str":' in result.scheda
    assert (
        'Class Pair from module attribute using "typing" and "NamedTuple":'
        in result.scheda
    )
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == "HI"

    pydantic_result = transpile_python_source(
        "from pydantic import BaseModel\n"
        "\n"
        "class Row(BaseModel):\n"
        "    value: int = 1\n",
        verify=True,
    )
    assert pydantic_result.unsupported == ()
    assert (
        'Class Row from module attribute using "pydantic" and "BaseModel":'
        in pydantic_result.scheda
    )


def test_transpile_python_source_lowers_nested_project_module_attributes(
    tmp_path: Path,
) -> None:
    from scheda.compiler import compile_file

    (tmp_path / "util.py").write_text(
        "import math\n"
        "from types import SimpleNamespace\n"
        "holder = SimpleNamespace(value=7)\n"
        "\n"
        "def make_ns(v):\n"
        "    return SimpleNamespace(value=v)\n",
        encoding="utf-8",
    )
    entry = tmp_path / "main.py"
    source = (
        "import util\n"
        "\n"
        "def run():\n"
        "    return [util.holder.value, util.math.floor(9.9),\n"
        "            util.SimpleNamespace(value=5).value, util.make_ns(3).value]\n"
    )
    entry.write_text(source, encoding="utf-8")
    result = transpile_python_source(
        source, source_path=entry, project_root=tmp_path, verify=True
    )
    assert result.unsupported == ()
    assert "Set math to import module using \"math\"." in next(
        module.scheda for module in result.modules if module.name == "util"
    )
    project = tmp_path / "built"
    for module in result.modules:
        target = project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    built_entry = project / "main.ct"
    built_entry.write_text(result.scheda, encoding="utf-8")
    python = compile_file(built_entry, module_root=project)
    namespace: dict[str, object] = {}
    exec(compile(python, "<scheda>", "exec"), namespace)
    assert namespace["run"]() == [7, 9, 5, 3]


def test_transpile_python_source_lowers_complex_field_defaults() -> None:
    from scheda.compiler import compile_source

    source = (
        "from dataclasses import dataclass, field\n"
        "from enum import Enum\n"
        "import threading\n"
        "\n"
        "class E(Enum):\n"
        "    A = 1\n"
        "\n"
        "class Locked:\n"
        "    pass\n"
        "\n"
        "class Config:\n"
        "    tags: tuple = (\"a\", \"b\")\n"
        "    value: int = -1\n"
        "    state: E = E.A\n"
        "\n"
        "@dataclass\n"
        "class Record:\n"
        "    name: str\n"
        "    note: str = field(repr=False)\n"
        "    tags: tuple = ()\n"
        "    lock: threading.Lock = field(default_factory=threading.Lock)\n"
        "    child: Locked = field(default_factory=Locked)\n"
        "\n"
        "def run():\n"
        "    record = Record(\"x\", \"n\")\n"
        "    return [Config.tags, Config.value, Config.state,\n"
        "            record.name, record.tags, type(record.lock).__name__,\n"
        "            type(record.child).__name__, record.note]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "_ct_field_default_" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [
        ("a", "b"), -1, namespace["E"].A,
        "x", (), "lock", "Locked", "n",
    ]


def test_transpile_python_source_lowers_nested_starred_and_attr_for_targets() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Box:\n"
        "    def __init__(self):\n"
        "        self.a = 0\n"
        "        self.b = 0\n"
        "    def load(self, rows):\n"
        "        for self.a, self.b in rows:\n"
        "            pass\n"
        "        return [self.a, self.b]\n"
        "\n"
        "def run():\n"
        "    out = []\n"
        "    for a, (b, c) in [(1, (2, 3)), (4, (5, 6))]:\n"
        "        out.append(a + b + c)\n"
        "    for head, *tail in [[1, 2, 3], [4]]:\n"
        "        out.append((head, tail))\n"
        "    for first, *mid, last in [[1, 2, 3, 4], [5, 6]]:\n"
        "        out.append((first, mid, last))\n"
        "    holder = {}\n"
        "    for holder[\"k\"], (x, y) in [(\"v\", (7, 8))]:\n"
        "        out.append((holder[\"k\"], x, y))\n"
        "    box = Box()\n"
        "    out.append(box.load([[1, 2], [3, 4]]))\n"
        "    return out\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "__ct_unpack_" in result.scheda
    assert "slice of using " in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [
        6, 15,
        (1, [2, 3]), (4, []),
        (1, [2, 3], 4), (5, [], 6),
        ("v", 7, 8),
        [3, 4],
    ]


def test_transpile_python_source_lowers_nonlocal_cells() -> None:
    from scheda.compiler import compile_source

    source = (
        "def outer(start):\n"
        "    x = start\n"
        "    seen = []\n"
        "    def bump(delta):\n"
        "        nonlocal x\n"
        "        x = x + delta\n"
        "        seen.append(x)\n"
        "        return x\n"
        "    def total(dummy):\n"
        "        return x + len(seen)\n"
        "    return [bump(2), bump(3), total(0), x, seen]\n"
        "\n"
        "def outer_param(start):\n"
        "    def bump(delta):\n"
        "        nonlocal start\n"
        "        start += delta\n"
        "        return start\n"
        "    return [bump(2), bump(3), start]\n"
        "\n"
        "def run():\n"
        "    return [outer(10), outer_param(10)]\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "using reverse." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [
        [12, 15, 17, 15, [12, 15]],
        [12, 15, 15],
    ]


def test_transpile_python_source_lowers_nonlocal_after_finally_copy() -> None:
    from scheda.compiler import compile_source

    source = (
        "def outer():\n"
        "    try:\n"
        "        x = 1\n"
        "        def inner(delta):\n"
        "            nonlocal x\n"
        "            x += delta\n"
        "            return x\n"
        "        return inner(2)\n"
        "    finally:\n"
        "        pass\n"
        "def run():\n"
        "    return outer()\n"
    )

    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == 3


def test_transpile_python_source_lowers_typing_isinstance_conditions() -> None:
    from scheda.compiler import compile_source

    source = (
        "from typing import Mapping, Iterable\n"
        "def run(x):\n"
        "    if isinstance(x, Mapping):\n"
        "        return 1\n"
        "    if isinstance(x, Iterable) and not isinstance(x, (str, bytes)):\n"
        "        return 2\n"
        "    return 0\n"
    )
    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]({}) == 1
    assert namespace["run"]([1]) == 2
    assert namespace["run"]("text") == 0


def test_transpile_python_source_lowers_path_attributes_and_reflags() -> None:
    from scheda.compiler import compile_source

    source = (
        "from pathlib import Path\n"
        "import re as _re\n"
        "def run(raw, pattern, flags):\n"
        "    p = Path(\"/tmp\")\n"
        "    p = raw.get(\"params\", {})\n"
        "    if p.get(\"type\") in (\"a\", \"b\"):\n"
        "        return 1\n"
        "    if m := _re.match(pattern, raw.get(\"s\", \"\"), flags):\n"
        "        return m.group(1)\n"
        "    if Path(\"/tmp\").anchor == \"/\" and Path(\"/tmp\").drive == \"\":\n"
        "        return 2\n"
        "    return 0\n"
    )
    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "path anchor" in result.scheda
    assert "path drive" in result.scheda
    assert "match regular expression with flags" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]({"params": {"type": "a"}}, "x", 0) == 1
    assert namespace["run"]({"params": {"type": "z"}}, "(a)", 2) == 2
    assert namespace["run"]({"s": "A"}, "(a)", 2) == "A"
    assert namespace["run"]({"s": "b"}, "(a)", 0) == 2


def test_transpile_python_source_lowers_path_statement_methods_and_astuple() -> None:
    import tempfile

    from scheda.compiler import compile_source

    source = (
        "from pathlib import Path\n"
        "from dataclasses import dataclass, astuple\n"
        "@dataclass\n"
        "class Point:\n"
        "    x: int\n"
        "    y: int\n"
        "def run(tmp):\n"
        "    root = Path(tmp)\n"
        "    p = root / \"a.txt\"\n"
        "    p.touch(exist_ok=True)\n"
        "    q = p.with_suffix(\".bak\")\n"
        "    p.rename(q)\n"
        "    target = root / \"b.txt\"\n"
        "    q.replace(target)\n"
        "    link = root / \"link\"\n"
        "    link.symlink_to(target)\n"
        "    d = root / \"d\"\n"
        "    d.mkdir()\n"
        "    d.rmdir()\n"
        "    point = Point(1, 2)\n"
        "    return [astuple(point), target.exists(), link.is_symlink()]\n"
    )
    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    with tempfile.TemporaryDirectory() as tmp:
        assert namespace["run"](tmp) == [(1, 2), True, True]


def test_transpile_python_source_selects_flexible_duplicate_local_signature() -> None:
    from scheda.compiler import compile_source

    source = (
        "def outer1():\n"
        "    def _finish(status, **fields):\n"
        "        return [status, fields]\n"
        "    return _finish(\"a\", x=1)\n"
        "\n"
        "def outer2():\n"
        "    def _finish(status, extra=None, **fields):\n"
        "        return [status, extra, fields]\n"
        "    return _finish(\"cancelled\", {\"x\": 1})\n"
        "\n"
        "def run():\n"
        "    return [outer1(), outer2()]\n"
    )
    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [["a", {"x": 1}], ["cancelled", {"x": 1}, {}]]


def test_transpile_python_source_lowers_dynamic_subscript_assignment_indexes() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(style, x):\n"
        "    d = {}\n"
        "    d[\"auth\" if style in (\"bearer\", \"oauth\") else \"key\"] = 1\n"
        "    d[x.strip().lower()] = 2\n"
        "    d[f\"K_{len(x)}\"] = 3\n"
        "    visited = [0] * 6\n"
        "    visited[1 * 2 + 3] = 7\n"
        "    return [d, visited]\n"
    )
    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]("bearer", " X ") == [
        {"auth": 1, "x": 2, "K_3": 3},
        [0, 0, 0, 0, 0, 7],
    ]


def test_transpile_python_source_lowers_relative_package_imports(tmp_path: Path) -> None:
    from scheda.compiler import compile_file

    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("VALUE = 7\n", encoding="utf-8")
    (package / "helper.py").write_text(
        "def doubled(x):\n    return x * 2\n", encoding="utf-8"
    )
    main_path = package / "main.py"
    source = (
        "from . import helper\n"
        "from . import VALUE\n"
        "def run():\n"
        "    return [helper.doubled(2), VALUE]\n"
    )
    main_path.write_text(source, encoding="utf-8")
    result = transpile_python_source(
        source, source_path=main_path, project_root=tmp_path, verify=True
    )
    assert result.unsupported == ()
    assert "use pkg.helper." in result.scheda
    project = tmp_path / "built"
    for module in result.modules:
        target = project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    entry_path = project / "pkg" / "main.ct"
    entry_path.parent.mkdir(parents=True, exist_ok=True)
    entry_path.write_text(result.scheda, encoding="utf-8")
    python = compile_file(entry_path, module_root=project)
    namespace: dict[str, object] = {}
    exec(compile(python, "<scheda>", "exec"), namespace)
    assert namespace["run"]() == [4, 7]

    namespace_dir = tmp_path / "nsdir"
    namespace_dir.mkdir()
    (namespace_dir / "mod.py").write_text(
        "def answer():\n    return 9\n", encoding="utf-8"
    )
    ns_main = namespace_dir / "main.py"
    ns_source = "from . import mod\ndef run():\n    return mod.answer()\n"
    ns_main.write_text(ns_source, encoding="utf-8")
    ns_result = transpile_python_source(
        ns_source, source_path=ns_main, project_root=tmp_path, verify=True
    )
    assert ns_result.unsupported == ()
    ns_project = tmp_path / "nsbuilt"
    for module in ns_result.modules:
        target = ns_project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    ns_entry = ns_project / "nsdir" / "main.ct"
    ns_entry.parent.mkdir(parents=True, exist_ok=True)
    ns_entry.write_text(ns_result.scheda, encoding="utf-8")
    ns_python = compile_file(ns_entry, module_root=ns_project)
    ns_namespace: dict[str, object] = {}
    exec(compile(ns_python, "<scheda>", "exec"), ns_namespace)
    assert ns_namespace["run"]() == 9


def test_transpile_python_source_lowers_delete_statements() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Box:\n"
        "    def __init__(self):\n"
        "        self.items = [1, 2, 3, 4]\n"
        "        self.extra = 0\n"
        "    def trim(self):\n"
        "        del self.items[:-2]\n"
        "        return self.items\n"
        "def run():\n"
        "    xs = [1, 2, 3, 4]\n"
        "    del xs[:2]\n"
        "    d = {\"a\": 1, \"b\": 2}\n"
        "    del d[\"b\"]\n"
        "    unused = 5\n"
        "    del unused\n"
        "    obj = Box()\n"
        "    del obj.extra\n"
        "    return [xs, d, obj.trim(), hasattr(obj, \"extra\")]\n"
    )
    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "remove slice using" in result.scheda
    assert "delete attribute using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [[3, 4], {"a": 1}, [3, 4], False]


def test_transpile_python_source_lowers_with_tuple_bindings() -> None:
    from scheda.compiler import compile_source

    source = (
        "import contextlib\n"
        "def run():\n"
        "    with contextlib.nullcontext((1, 2, 3)) as (a, b, c):\n"
        "        first = [a, b, c]\n"
        "    with contextlib.nullcontext((4, 5, 6)) as (x, *rest):\n"
        "        second = [x, rest]\n"
        "    return [first, second]\n"
    )
    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    assert "__ct_unpack_" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [[1, 2, 3], [4, [5, 6]]]


def test_transpile_python_source_lowers_nested_and_multiple_assignment_targets() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Store:\n"
        "    def __init__(self):\n"
        "        self.xs = {}\n"
        "        self.ys = {}\n"
        "    def set_both(self, key, value):\n"
        "        self.xs[key] = self.ys[key] = value\n"
        "        return [self.xs, self.ys]\n"
        "def run():\n"
        "    (a, b), (c, d) = (1, 2), (3, 4)\n"
        "    head, *rest = [5, 6, 7]\n"
        "    owners = {}\n"
        "    entry = owners[a + b] = (a, b)\n"
        "    store = Store()\n"
        "    return [a, b, c, d, head, rest, entry, owners, store.set_both(\"k\", 9)]\n"
    )
    result = transpile_python_source(source, verify=True)

    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    result_value = namespace["run"]()
    assert result_value[:7] == [1, 2, 3, 4, 5, [6, 7], (1, 2)]
    assert result_value[7] == {3: (1, 2)}
    assert result_value[8] == [{"k": 9}, {"k": 9}]


def test_transpile_python_source_supports_sys_stdin_surface() -> None:
    import io
    import sys

    from scheda.compiler import compile_source

    source = (
        "import sys\n"
        "def run():\n"
        "    first = sys.stdin.readline().strip()\n"
        "    rest = sys.stdin.read()\n"
        "    return [first, rest, sys.stdin.isatty()]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "stdin." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    previous_stdin = sys.stdin
    sys.stdin = io.StringIO("alpha\nbeta\n")
    try:
        assert namespace["run"]() == ["alpha", "beta\n", False]
    finally:
        sys.stdin = previous_stdin

    buffer_result = transpile_python_source(
        "import sys\n"
        "import os\n"
        "def run():\n"
        "    data = sys.stdin.buffer.read(4)\n"
        "    sys.stdin = open(os.devnull, encoding=\"utf-8-sig\")\n"
        "    return len(data)\n",
        verify=True,
    )
    assert buffer_result.unsupported == ()
    assert "read input bytes stream count" in buffer_result.scheda
    assert "set standard stream" in buffer_result.scheda


def test_transpile_python_source_lowers_extended_print_arguments() -> None:
    import contextlib
    import io

    from scheda.compiler import compile_source

    source = (
        "import sys\n"
        "def run():\n"
        "    print(\"a\", end=\"\")\n"
        "    print(\"b\", end=\"!\", flush=True)\n"
        "    print(\"x\", \"y\", sep=\"\\n\")\n"
        "    print(*[\"p\", \"q\"], sep=\"-\")\n"
        "    print(*[\"r\"], end=\"\")\n"
        "    print(\"err\", file=sys.stderr, end=\"?\")\n"
        "def forwarded(*args, **kwargs):\n"
        "    print(*args, **kwargs)\n"
        "def emit(handle):\n"
        "    print(\"s\", file=handle, end=\"\")\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Call write output text using" in result.scheda
    assert "Call write text to stream using" in result.scheda
    assert "Call print forwarded values using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        namespace["run"]()
        namespace["forwarded"](["j", "k"], {"sep": "|", "end": "!"})
    assert out.getvalue() == "ab!x\ny\np-q\nrj|k!"
    assert err.getvalue() == "err?"
    sink = io.StringIO()
    namespace["emit"](sink)
    assert sink.getvalue() == "s"


def test_transpile_python_source_lowers_with_item_expressions_and_suppress() -> None:
    import contextlib  # noqa: F401
    import io
    import types

    from scheda.compiler import compile_source

    source = (
        "import contextlib\n"
        "def outer(a):\n"
        "    with contextlib.suppress(Exception), a.b.c as handle:\n"
        "        handle.write(\"x\")\n"
        "        raise ValueError(\"boom\")\n"
        "    return 2\n"
        "def star_suppress(errs):\n"
        "    with contextlib.suppress(*errs):\n"
        "        raise OSError(\"nope\")\n"
        "    return 3\n"
        "def chain(a, b):\n"
        "    with a.b, b.c.d:\n"
        "        return 7\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "With suppress errors using [" in result.scheda
    assert "Set __ct_attr_3_41 to property b on a." in result.scheda
    assert "# Scheda Try catches any error; suppressed types *errs are not enforced." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    buffer = io.StringIO()
    a = types.SimpleNamespace(b=types.SimpleNamespace(c=contextlib.nullcontext(buffer)))
    assert namespace["outer"](a) == 2
    assert buffer.getvalue() == "x"
    assert namespace["star_suppress"]([OSError]) == 3
    left = types.SimpleNamespace(b=io.StringIO())
    right = types.SimpleNamespace(c=types.SimpleNamespace(d=io.StringIO()))
    assert namespace["chain"](left, right) == 7


def test_transpile_python_source_lowers_for_else_blocks() -> None:
    from scheda.compiler import compile_source

    source = (
        "def find(xs):\n"
        "    for x in xs:\n"
        "        if x == 2:\n"
        "            break\n"
        "    else:\n"
        "        return \"none\"\n"
        "    return \"found\"\n"
        "def outer_stop(items):\n"
        "    for item in items:\n"
        "        for ch in item:\n"
        "            if ch == \"x\":\n"
        "                break\n"
        "        if item == \"stop\":\n"
        "            break\n"
        "    else:\n"
        "        return \"clean\"\n"
        "    return \"broken\"\n"
        "def empty_else(xs):\n"
        "    for x in xs:\n"
        "        pass\n"
        "    else:\n"
        "        pass\n"
        "    return 4\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Set __ct_for_else_2_4 to true." in result.scheda
    assert "If __ct_for_else_2_4 is equal to true:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["find"]([1, 2, 3]) == "found"
    assert namespace["find"]([1, 3]) == "none"
    assert namespace["outer_stop"](["ab", "cd"]) == "clean"
    assert namespace["outer_stop"](["ab", "stop"]) == "broken"
    assert namespace["empty_else"]([1]) == 4


def test_transpile_python_source_lowers_super_calls_with_keywords_and_stars() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Animal:\n"
        "    def __init__(self, name, **kwargs):\n"
        "        self.name = name\n"
        "        self.extra = kwargs\n"
        "    def speak(self, prefix=\"\", **kwargs):\n"
        "        return prefix + self.name\n"
        "class Dog(Animal):\n"
        "    def __init__(self, name, *args, **kwargs):\n"
        "        super().__init__(name, friendly=True, **kwargs)\n"
        "        self.args = args\n"
        "    def speak(self, prefix=\"\", **kwargs):\n"
        "        return super().speak(prefix=\"dog:\")\n"
        "def run():\n"
        "    d = Dog(\"Rex\", \"a\", \"b\", mood=\"good\")\n"
        "    return [d.speak(), d.name, d.extra, list(d.args)]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "call base method value using self, \"Dog\", \"__init__\"" in result.scheda
    assert "map merge all using [" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [
        "dog:Rex", "Rex", {"friendly": True, "mood": "good"}, ["a", "b"]
    ]


def test_transpile_python_source_lowers_super_starred_exception_arguments() -> None:
    from scheda.compiler import compile_source

    source = (
        "class CatalogError(Exception):\n"
        "    def __init__(self, *args, failure_class=None):\n"
        "        super().__init__(*args)\n"
        "        self.failure_class = failure_class\n"
        "def run():\n"
        "    e = CatalogError(\"boom\", failure_class=\"x\")\n"
        "    return [str(e), e.failure_class]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "first error argument using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["boom", "x"]


def test_transpile_python_source_lowers_class_decorators_at_runtime() -> None:
    from scheda.compiler import compile_source

    source = (
        "def register(name):\n"
        "    def wrap(cls):\n"
        "        cls.label = name\n"
        "        return cls\n"
        "    return wrap\n"
        "@register(\"demo\")\n"
        "class Thing:\n"
        "    def value(self):\n"
        "        return 3\n"
        "@runtime_checkable\n"
        "class Runner(Protocol):\n"
        "    def go(self):\n"
        "        ...\n"
        "def run():\n"
        "    t = Thing()\n"
        "    return [t.value(), Thing.label]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Decorate register using \"demo\"." in result.scheda
    assert "Class Runner:" in result.scheda
    assert "Protocol" not in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [3, "demo"]


def test_transpile_python_source_lowers_non_call_expression_statements() -> None:
    from scheda.compiler import compile_source

    source = (
        "def side(out, key, result):\n"
        "    out[str(key)] = result\n"
        "    return result\n"
        "def run(flag):\n"
        "    out = {}\n"
        "    side(out, 1, flag) if flag else side(out, 2, True)\n"
        "    side(out, 3, False) or side(out, 4, True)\n"
        "    side(out, 5, True) and side(out, 6, False) or side(out, 7, True)\n"
        "    side(out, 8, False) and side(out, 9, True) or side(out, 10, True)\n"
        "    [side(out, v, True) for v in (11, 12)]\n"
        "    (side(out, 13, True), side(out, 14, False))\n"
        "    return out\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Repeat for each v in tuple from using [11, 12]:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"](True) == {
        "1": True, "3": False, "4": True, "5": True, "6": False, "7": True,
        "8": False, "10": True, "11": True, "12": True, "13": True, "14": False,
    }
    assert namespace["run"](False) == {
        "2": True, "3": False, "4": True, "5": True, "6": False, "7": True,
        "8": False, "10": True, "11": True, "12": True, "13": True, "14": False,
    }


def test_transpile_python_source_lowers_dynamic_kwargs_method_statements() -> None:
    from scheda.compiler import compile_source

    source = (
        "class M:\n"
        "    def __init__(self):\n"
        "        self.got = {}\n"
        "    def b(self, session_id, **kwargs):\n"
        "        self.got = kwargs\n"
        "        return 1\n"
        "    def a(self, **kwargs):\n"
        "        self.b(**kwargs)\n"
        "        return 2\n"
        "    def emit(self, session, *rows):\n"
        "        self.got = [session, list(rows)]\n"
        "        return 3\n"
        "    def close(self):\n"
        "        return [\"x\", \"y\"]\n"
        "    def run_emit(self):\n"
        "        self.emit(None, *self.close())\n"
        "        return 4\n"
        "def run():\n"
        "    m = M()\n"
        "    m.a(session_id=\"s\", extra=2)\n"
        "    return [m.got, m.run_emit(), m.got]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "call method with options using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [{"extra": 2}, 4, [None, ["x", "y"]]]


def test_transpile_python_source_hoists_class_body_imports_and_nested_classes() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Outer:\n"
        "    from math import pi as _pi\n"
        "    PI = _pi\n"
        "    class Inner:\n"
        "        def value(self):\n"
        "            return 2\n"
        "    class Empty: ...\n"
        "    def run(self):\n"
        "        del PI\n"
        "        return [self.PI > 3, self.Inner().value(), Outer.Inner().value()]\n"
        "def run():\n"
        "    return Outer().run()\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Class Inner:" in result.scheda
    assert "Field PI as unknown, default pi constant." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [True, 2, 2]


def test_transpile_python_source_lowers_dataclass_inheritance_from_non_dataclass_base() -> None:
    from scheda.compiler import compile_source

    source = (
        "from dataclasses import dataclass\n"
        "class Mixin:\n"
        "    matcher: str\n"
        "    compiled: str\n"
        "    def __post_init__(self):\n"
        "        self.compiled = \"re:\" + self.matcher\n"
        "    def matches(self, value):\n"
        "        return self.compiled == value\n"
        "@dataclass\n"
        "class Spec(Mixin):\n"
        "    name: str\n"
        "    matcher: str = \"x\"\n"
        "    compiled: str = \"\"\n"
        "    def label(self):\n"
        "        return self.name + (\":ok\" if self.matches(\"re:x\") else \":no\")\n"
        "def run():\n"
        "    item = Spec(\"one\", \"x\", \"\")\n"
        "    return [item.label(), item.compiled, item.matches(\"re:x\")]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Class Spec from Mixin:" in result.scheda
    assert "Call method __post_init__ on self." in result.scheda
    assert "Field matcher as unknown." in result.scheda
    assert result.scheda.count("Field matcher as unknown.") == 1
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["one:ok", "re:x", True]


def test_transpile_python_source_lowers_decorator_prelude_expressions() -> None:
    from scheda.compiler import compile_source

    source = (
        "def Condition(fn):\n"
        "    return fn\n"
        "def deco(tag, filter=None):\n"
        "    def wrap(fn):\n"
        "        return fn\n"
        "    return wrap\n"
        "def run(state):\n"
        "    @deco(\"tab\", filter=Condition(lambda: state[\"x\"]))\n"
        "    def handler(event):\n"
        "        return event + 1\n"
        "    return [handler(4), \"ok\"]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Decorate __ct_decorator_9_0." in result.scheda
    assert "Set __ct_decorator_9_0 to deco using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]({"x": True}) == [5, "ok"]


def test_transpile_python_source_lowers_dynamic_exception_type_expressions() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(mode, errs):\n"
        "    try:\n"
        "        if mode == \"zero\":\n"
        "            value = 1 / 0\n"
        "        else:\n"
        "            value = \"ok\"\n"
        "    except (KeyError, *errs) as exc:\n"
        "        return \"first\"\n"
        "    except ValueError:\n"
        "        return \"second\"\n"
        "    except Exception:\n"
        "        return \"third\"\n"
        "    return value\n"
        "def single(errs):\n"
        "    try:\n"
        "        return 1\n"
        "    except (*errs, RuntimeError) as exc:\n"
        "        return 2\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "tuple from using __ct_exc_type" in result.scheda
    assert "handler type (*errs, RuntimeError) is not enforced." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]("zero", (ZeroDivisionError,)) == "first"
    assert namespace["run"]("zero", ()) == "third"
    assert namespace["run"]("ok", ()) == "ok"
    assert namespace["single"]((ValueError,)) == 1


def test_transpile_python_source_resolves_namespace_packages_and_sibling_modules(
    tmp_path: Path,
) -> None:
    from scheda.compiler import compile_file

    releases = tmp_path / "scripts" / "releases"
    releases.mkdir(parents=True)
    (releases / "a.py").write_text("def value():\n    return 3\n", encoding="utf-8")
    main_path = releases / "main.py"
    source = "from scripts.releases import a\ndef run():\n    return a.value()\n"
    main_path.write_text(source, encoding="utf-8")
    result = transpile_python_source(
        source, source_path=main_path, project_root=tmp_path, verify=True
    )
    assert result.unsupported == ()
    project = tmp_path / "nsbuilt"
    for module in result.modules:
        target = project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    entry_path = project / "scripts" / "releases" / "main.ct"
    entry_path.parent.mkdir(parents=True, exist_ok=True)
    entry_path.write_text(result.scheda, encoding="utf-8")
    namespace: dict[str, object] = {}
    exec(compile(compile_file(entry_path, module_root=project), "<scheda>", "exec"), namespace)
    assert namespace["run"]() == 3

    tool_dir = tmp_path / "tool"
    tool_dir.mkdir()
    (tool_dir / "_common.py").write_text("def add(x):\n    return x + 1\n", encoding="utf-8")
    sibling_main = tool_dir / "main.py"
    sibling_source = "from _common import add\ndef run():\n    return add(4)\n"
    sibling_main.write_text(sibling_source, encoding="utf-8")
    sibling_result = transpile_python_source(
        sibling_source, source_path=sibling_main, project_root=tmp_path, verify=True
    )
    assert sibling_result.unsupported == ()
    sibling_project = tmp_path / "sibbuilt"
    for module in sibling_result.modules:
        target = sibling_project.joinpath(*module.name.split(".")).with_suffix(".ct")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(module.scheda, encoding="utf-8")
    sibling_entry = sibling_project / "tool" / "main.ct"
    sibling_entry.parent.mkdir(parents=True, exist_ok=True)
    sibling_entry.write_text(sibling_result.scheda, encoding="utf-8")
    sibling_namespace: dict[str, object] = {}
    exec(
        compile(compile_file(sibling_entry, module_root=sibling_project), "<scheda>", "exec"),
        sibling_namespace,
    )
    assert sibling_namespace["run"]() == 5


def test_transpile_python_source_lowers_dataclass_post_init_and_kw_only() -> None:
    from scheda.compiler import compile_source

    source = (
        "from dataclasses import dataclass\n"
        "@dataclass\n"
        "class Item:\n"
        "    name: str\n"
        "    count: int = 0\n"
        "    def __post_init__(self):\n"
        "        self.count += 1\n"
        "def run():\n"
        "    item = Item(\"a\", 2)\n"
        "    return [item.name, item.count]\n"
        "@dataclass(frozen=True, kw_only=True)\n"
        "class Bounded:\n"
        "    timeout: float\n"
        "    limit: int = 3\n"
        "def run2():\n"
        "    b = Bounded(timeout=2.5, limit=4)\n"
        "    return [b.timeout, b.limit]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Call method __post_init__ on self." in result.scheda
    assert "To __post_init__:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["a", 3]
    assert namespace["run2"]() == [2.5, 4]


def test_transpile_python_source_lowers_multiple_class_attribute_assignments() -> None:
    from scheda.compiler import compile_source

    source = (
        "def make_pair():\n"
        "    return (\"e\", \"f\")\n"
        "class C:\n"
        "    a = b = 3\n"
        "    c, d = \"x\", \"y\"\n"
        "    e, f = make_pair()\n"
        "    start = stop = lambda self: None\n"
        "    def value(self):\n"
        "        return self.start()\n"
        "def run():\n"
        "    c = C()\n"
        "    return [c.a, c.b, c.c, c.d, c.e, c.f, c.value(), c.stop()]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Field a as unknown, default 3." in result.scheda
    assert "Field b as unknown, default 3." in result.scheda
    assert "To start:" in result.scheda
    assert "To stop:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [3, 3, "x", "y", "e", "f", None, None]


def test_transpile_python_source_lowers_extended_return_expressions() -> None:
    from scheda.compiler import compile_source

    source = (
        "import os\n"
        "from pathlib import Path\n"
        "from typing import Any\n"
        "def is_under(resolved: str | Path, base: str | Path):\n"
        "    return resolved == base or resolved.startswith(str(base) + os.sep)\n"
        "def startup(userprofile):\n"
        "    return Path(userprofile).joinpath(\"AppData\", \"Roaming\", \"Startup\")\n"
        "def TypeAdapter(t):\n"
        "    return t\n"
        "async def send(session, request):\n"
        "    return await session.send_request(request, TypeAdapter(dict[str, Any]))\n"
        "def _checkout_move(token, *targets, paths=(), revert=False):\n"
        "    return [token, list(targets), paths, revert]\n"
        "def moves_for(token):\n"
        "    return lambda *targets, **bound: _checkout_move(token, *targets, **bound)\n"
        "def run_moves():\n"
        "    fn = moves_for(\"T\")\n"
        "    return fn(\"a\", \"b\", paths=(\"p\",))\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "path join many using" in result.scheda
    assert "typing generic using \"dict\"" in result.scheda
    assert "call variadic keyword map using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["is_under"]("/a/b", "/a") is True
    assert namespace["is_under"]("/a/b", "/c") is False
    assert namespace["startup"]("/home/u") == "/home/u/AppData/Roaming/Startup"
    assert namespace["run_moves"]() == ["T", ["a", "b"], ("p",), False]


def test_transpile_python_source_lowers_while_else_blocks() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(mode):\n"
        "    i = 0\n"
        "    while i < 3:\n"
        "        if mode == \"first\" and i == 1:\n"
        "            break\n"
        "        i += 1\n"
        "    else:\n"
        "        return \"else:\" + str(i)\n"
        "    return \"broke:\" + str(i)\n"
        "def nested(mode):\n"
        "    total = 0\n"
        "    while total < 2:\n"
        "        for x in [1, 2]:\n"
        "            total += x\n"
        "            if mode == \"inner\" and x == 1:\n"
        "                break\n"
        "        if mode == \"outer\":\n"
        "            break\n"
        "    else:\n"
        "        return \"else:\" + str(total)\n"
        "    return \"broke:\" + str(total)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Set __ct_while_else_3_4 to true." in result.scheda
    assert "If __ct_while_else_3_4 is equal to true:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]("none") == "else:3"
    assert namespace["run"]("first") == "broke:1"
    assert namespace["nested"]("inner") == "else:2"
    assert namespace["nested"]("outer") == "broke:3"


def test_transpile_python_source_lowers_slice_assignment_targets() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run():\n"
        "    data = list(\"abcdef\")\n"
        "    i = 4\n"
        "    data[i - 3:i] = [\"0\", \"0\", \"0\"]\n"
        "    items = [\"a\", \"b\", \"c\"]\n"
        "    items[1:1] = [\"x\", \"y\"]\n"
        "    items[0:2] = [\"z\"]\n"
        "    buf = list(\"hello\")\n"
        "    buf[1:4] = \" \" * 3\n"
        "    return [\"\".join(data), items, \"\".join(buf)]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Call set slice entries using data," in result.scheda
    assert "Call set slice entries using items, 1, 1, nil," in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["a000ef", ["z", "y", "b", "c"], "h   o"]


def test_transpile_python_source_lowers_class_new_and_init_subclass_hooks() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Row(str):\n"
        "    emoji: str\n"
        "    def __new__(cls, text: str, emoji: str, verb: str, detail: str):\n"
        "        row = super().__new__(cls, text)\n"
        "        row.emoji, row.verb, row.detail = emoji.strip(), verb, detail\n"
        "        return row\n"
        "class Defaulted(str):\n"
        "    def __new__(cls, text: str = \"\", flag: bool = False):\n"
        "        obj = super().__new__(cls, text)\n"
        "        obj.flag = flag\n"
        "        return obj\n"
        "class Mixin:\n"
        "    PREFIX = \"\"\n"
        "    def __init_subclass__(cls, **kwargs):\n"
        "        super().__init_subclass__(**kwargs)\n"
        "        if not str(cls.PREFIX or \"\").strip():\n"
        "            raise TypeError(\"missing prefix\")\n"
        "class Good(Mixin):\n"
        "    PREFIX = \"X\"\n"
        "class Factory:\n"
        "    def double(n):\n"
        "        return n * 2\n"
        "    doubled = double(3)\n"
        "def run():\n"
        "    row = Row(\"hello\", \" e \", \"v\", \"d\")\n"
        "    defaulted = Defaulted()\n"
        "    return [row, row.emoji, row.verb, row.detail, Good.PREFIX,\n"
        "            defaulted, defaulted.flag, Factory().doubled]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Decorate install class new using callback" in result.scheda
    assert "Decorate install class init subclass using callback" in result.scheda
    assert "Field PREFIX as unknown, override true, default \"X\"." in result.scheda
    assert "To __ct_class_helper_" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [
        "hello", "e", "v", "d", "X", "", False, 6,
    ]


def test_transpile_python_source_lowers_general_raise_expressions() -> None:
    from scheda.compiler import compile_source

    source = (
        "def pick(mode, last_error):\n"
        "    if mode == \"or\":\n"
        "        raise last_error or ValueError(\"bad\")\n"
        "    if mode == \"ternary\":\n"
        "        raise last_error if last_error else RuntimeError(\"bad\")\n"
        "    if mode == \"ki\":\n"
        "        raise KeyboardInterrupt()\n"
        "    return \"ok\"\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "raise error value using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["pick"]("none", None) == "ok"
    for mode in ("or", "ternary"):
        try:
            namespace["pick"](mode, None)
        except RuntimeError as error:
            assert "bad" in str(error)
        else:
            raise AssertionError("expected RuntimeError")
    try:
        namespace["pick"]("ki", None)
    except KeyboardInterrupt:
        pass
    else:
        raise AssertionError("expected KeyboardInterrupt")
    try:
        namespace["pick"]("or", ValueError("seed"))
    except RuntimeError as error:
        assert "seed" in str(error)
    else:
        raise AssertionError("expected RuntimeError")


def test_transpile_python_source_lowers_bare_raise_outside_handler() -> None:
    from scheda.compiler import compile_source

    source = (
        "def reraiser():\n"
        "    raise\n"
        "def outer():\n"
        "    try:\n"
        "        1 / 0\n"
        "    except ZeroDivisionError:\n"
        "        reraiser()\n"
        "    return \"no\"\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Set __ct_raise_2 to reraise current error." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    try:
        namespace["outer"]()
    except RuntimeError as error:
        assert "division by zero" in str(error)
    else:
        raise AssertionError("expected RuntimeError")


def test_transpile_python_source_lowers_typing_literal_get_args_and_runtime_checkable() -> None:
    from scheda.compiler import compile_source

    source = (
        "from typing import Literal, get_args, Protocol, runtime_checkable\n"
        "TaskStatus = Literal[\"queued\", \"running\"]\n"
        "TASK_STATUSES = frozenset(get_args(TaskStatus))\n"
        "@runtime_checkable\n"
        "class Service(Protocol):\n"
        "    def start(self):\n"
        "        return True\n"
        "def run():\n"
        "    return sorted(TASK_STATUSES)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "typing generic using \"Literal\"" in result.scheda
    assert "typing get args using TaskStatus" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["queued", "running"]


def test_transpile_python_source_lowers_module_qualified_dataclass_field() -> None:
    from scheda.compiler import compile_source

    source = (
        "import dataclasses\n"
        "@dataclasses.dataclass\n"
        "class Holder:\n"
        "    items: list = dataclasses.field(default_factory=list)\n"
        "def run():\n"
        "    holder = Holder()\n"
        "    return holder.items\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == []


def test_transpile_python_source_supports_numpy_dynamic_module_attributes() -> None:
    import sys
    import types

    from scheda.compiler import compile_source

    fake_numpy = types.ModuleType("numpy")
    fake_numpy.zeros = lambda count: [0.0] * count
    previous = sys.modules.get("numpy")
    sys.modules["numpy"] = fake_numpy
    try:
        source = (
            "import numpy as np\n"
            "def f(x):\n"
            "    return np.zeros(x)\n"
        )
        result = transpile_python_source(source, verify=True)
        assert result.unsupported == ()
        assert 'module function using "numpy" and "zeros"' in result.scheda
        namespace: dict[str, object] = {}
        exec(compile_source(result.scheda), namespace)
        assert namespace["f"](3) == [0.0, 0.0, 0.0]
    finally:
        if previous is None:
            sys.modules.pop("numpy", None)
        else:
            sys.modules["numpy"] = previous


def test_transpile_python_source_lowers_globals_without_module_assignment() -> None:
    from scheda.compiler import compile_source

    source = (
        "def setit():\n"
        "    global X\n"
        "    X = 5\n"
        "def read():\n"
        "    return X\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Set X to [nil]." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    namespace["setit"]()
    assert namespace["read"]() == 5


def test_transpile_python_source_lowers_dataclass_lambda_default_factories() -> None:
    from scheda.compiler import compile_source

    source = (
        "from dataclasses import dataclass, field\n"
        "@dataclass(frozen=True)\n"
        "class Cfg:\n"
        "    y: bool = True\n"
        "    z: frozenset = field(default_factory=lambda: frozenset([\"a\"]))\n"
        "class C:\n"
        "    def __init__(self, config=None):\n"
        "        self.config = config or Cfg()\n"
        "def run():\n"
        "    c = C()\n"
        "    return sorted(c.config.z)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "invoke callback options using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["a"]


def test_transpile_python_source_lowers_dynamic_env_and_attribute_slice_targets() -> None:
    import os

    from scheda.compiler import compile_source

    source = (
        "import os\n"
        "class State:\n"
        "    def __init__(self):\n"
        "        self.items = [\"a\", \"b\", \"c\"]\n"
        "def run(state, upper):\n"
        "    os.environ[f\"KEY_{upper}\"] = \"v\"\n"
        "    state.items[1:] = [\"x\", \"y\"]\n"
        "    state.items[:0] = [\"head\"]\n"
        "    return [state.items, os.environ.get(f\"KEY_{upper}\")]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Call set environment variable using" in result.scheda
    assert "Call set slice entries using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    state = namespace["State"]()
    try:
        assert namespace["run"](state, "TEST") == [
            ["head", "a", "x", "y"], "v"
        ]
    finally:
        os.environ.pop("KEY_TEST", None)


def test_transpile_python_source_supports_expanded_dynamic_modules_and_bases() -> None:
    import sys
    import types

    from scheda.compiler import compile_source

    fake_package = types.ModuleType("darwinian_evolver")
    fake_package.__path__ = []
    fake_problem = types.ModuleType("darwinian_evolver.problem")
    class Organism:
        pass
    fake_problem.Organism = Organism
    fake_package.problem = fake_problem
    previous_package = sys.modules.get("darwinian_evolver")
    previous_problem = sys.modules.get("darwinian_evolver.problem")
    sys.modules["darwinian_evolver"] = fake_package
    sys.modules["darwinian_evolver.problem"] = fake_problem
    try:
        source = (
            "from darwinian_evolver.problem import Organism\n"
            "class Child(Organism):\n"
            "    pass\n"
            "def run():\n"
            "    return isinstance(Child(), Organism)\n"
        )
        result = transpile_python_source(source, verify=True)
        assert result.unsupported == ()
        assert 'module attribute using "darwinian_evolver.problem" and "Organism"' in result.scheda
        namespace: dict[str, object] = {}
        exec(compile_source(result.scheda), namespace)
        assert namespace["run"]() is True
    finally:
        if previous_package is None:
            sys.modules.pop("darwinian_evolver", None)
        else:
            sys.modules["darwinian_evolver"] = previous_package
        if previous_problem is None:
            sys.modules.pop("darwinian_evolver.problem", None)
        else:
            sys.modules["darwinian_evolver.problem"] = previous_problem


def test_transpile_python_source_lowers_nested_try_finally_exits_in_order() -> None:
    from scheda.compiler import compile_source

    source = (
        "events = []\n"
        "def note(x):\n"
        "    global events\n"
        "    events = events + [x]\n"
        "def ordered():\n"
        "    try:\n"
        "        try:\n"
        "            note(\"body\")\n"
        "            return \"ret\"\n"
        "        finally:\n"
        "            note(\"inner\")\n"
        "    finally:\n"
        "        note(\"outer\")\n"
        "def boom():\n"
        "    try:\n"
        "        try:\n"
        "            raise ValueError(\"x\")\n"
        "        finally:\n"
        "            note(\"inner\")\n"
        "    finally:\n"
        "        note(\"outer\")\n"
        "def collect():\n"
        "    return events\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["ordered"]() == "ret"
    assert namespace["collect"]() == ["body", "inner", "outer"]
    try:
        namespace["boom"]()
    except RuntimeError as error:
        assert "x" in str(error)
    else:
        raise AssertionError("expected RuntimeError")
    assert namespace["collect"]() == ["body", "inner", "outer", "inner", "outer"]


def test_transpile_python_source_lowers_augmented_assignment_slice_targets() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run():\n"
        "    tone = [1, 2, 3, 4]\n"
        "    fade_len = 2\n"
        "    tone[:fade_len] *= 2\n"
        "    tone[-fade_len:] += [10, 10]\n"
        "    return tone\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "augment value using" in result.scheda
    assert "slice step of using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [1, 2, 1, 2, 3, 4, 10, 10]


def test_transpile_python_source_lowers_typed_iterables_and_generic_method_keywords() -> None:
    from scheda.compiler import compile_source

    source = (
        "from collections.abc import Mapping\n"
        "class Organism:\n"
        "    def run(self, phrase):\n"
        "        return phrase\n"
        "def check(kind, actor, message):\n"
        "    for value, expected, message in ((kind, str, \"m\"), (actor, Mapping, \"n\")):\n"
        "        if not isinstance(value, expected):\n"
        "            raise TypeError(message)\n"
        "    return \"ok\"\n"
        "def use(loop, args):\n"
        "    seen = []\n"
        "    for snap in loop.run(num_iterations=args.num_iterations):\n"
        "        seen.append(snap)\n"
        "    return seen\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert 'class value using "str"' in result.scheda
    assert 'module attribute using "collections.abc" and "Mapping"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["check"]("x", {}, None) == "ok"
    class FakeLoop:
        def run(self, num_iterations=0):
            return list(range(num_iterations))
    class Args:
        num_iterations = 3
    assert namespace["use"](FakeLoop(), Args()) == [0, 1, 2]


def test_transpile_python_source_lowers_positional_only_method_parameters() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Sink:\n"
        "    def write(self, text, /):\n"
        "        return text.upper()\n"
        "    def join(self, a, b, /):\n"
        "        return a + b\n"
        "def run():\n"
        "    s = Sink()\n"
        "    return [s.write(\"x\"), s.join(\"a\", \"b\")]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "To write:" in result.scheda
    assert "  expect text as unknown." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["X", "ab"]


def test_transpile_python_source_supports_dotted_dynamic_project_imports() -> None:
    import sys
    import types

    from scheda.compiler import compile_source

    fake_pm = types.ModuleType("pm")
    fake_pm.__path__ = []
    fake_shell = types.ModuleType("pm.shell")
    fake_shell.bash = lambda: "/bin/bash"
    fake_pm.shell = fake_shell
    fake_compression = types.ModuleType("compression")
    fake_zstd = types.ModuleType("compression.zstd")
    fake_zstd.compress = lambda data: b"z" + data
    fake_compression.zstd = fake_zstd
    previous = {name: sys.modules.get(name) for name in (
        "pm", "pm.shell", "compression", "compression.zstd",
    )}
    sys.modules["pm"] = fake_pm
    sys.modules["pm.shell"] = fake_shell
    sys.modules["compression"] = fake_compression
    sys.modules["compression.zstd"] = fake_zstd
    try:
        source = (
            "import pm.shell\n"
            "from compression import zstd\n"
            "def run(x):\n"
            "    return [pm.shell.bash(), zstd.compress(x)]\n"
        )
        result = transpile_python_source(source, verify=True)
        assert result.unsupported == ()
        assert 'module function using "pm.shell" and "bash"' in result.scheda
        assert 'module attribute using "compression" and "zstd"' in result.scheda
        namespace: dict[str, object] = {}
        exec(compile_source(result.scheda), namespace)
        assert namespace["run"](b"a") == ["/bin/bash", b"za"]
    finally:
        for name, module in previous.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def test_transpile_python_source_lowers_dynamic_class_bases_and_typing_field_defaults() -> None:
    from scheda.compiler import compile_source

    cases = [
        (
            "from typing import Any\n"
            "class Mock:\n"
            "    DEFAULT_TYPE = Any\n"
            "def run():\n"
            "    return 1\n",
            ["Field DEFAULT_TYPE as unknown, default module attribute using \"typing\" and \"Any\"."],
            1,
        ),
        (
            "class R: pass\n"
            "def f(request):\n"
            "    class C(type(request)):\n"
            "        pass\n"
            "def run():\n"
            "    f(R)\n"
            "    return 1\n",
            ["Class C from class of using request:"],
            1,
        ),
        (
            "def f():\n"
            "    Base = type(\"Base\", (), {\"x\": 1})\n"
            "    class Child(Base):\n"
            "        pass\n"
            "def run():\n"
            "    f()\n"
            "    return 1\n",
            ["Set Base to class from parts using", "Class Child from class value from using Base:"],
            1,
        ),
        (
            "class Mixin:\n"
            "    def m(self):\n"
            "        return 1\n"
            "extra = (object,)\n"
            "class Combined(Mixin, *extra):\n"
            "    def n(self):\n"
            "        return 2\n"
            "def run():\n"
            "    c = Combined()\n"
            "    return [c.m(), c.n()]\n",
            ["Class Combined from Mixin, class bases using [extra]:"],
            [1, 2],
        ),
    ]
    for source, expected_fragments, expected_result in cases:
        result = transpile_python_source(source, verify=True)
        assert result.unsupported == ()
        for fragment in expected_fragments:
            assert fragment in result.scheda
        namespace: dict[str, object] = {}
        exec(compile_source(result.scheda), namespace)
        assert namespace["run"]() == expected_result


def test_transpile_python_source_lowers_attribute_class_bases() -> None:

    from scheda.compiler import compile_source

    source = (
        "import logging\n"
        "class ProbeFilter(logging.Filter):\n"
        "    pass\n"
        "def run():\n"
        "    return isinstance(ProbeFilter(), logging.Filter)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert 'Class ProbeFilter from module attribute using "logging" and "Filter":' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() is True


def test_transpile_python_source_supports_dingtalk_dynamic_imports_and_conditional_base() -> None:
    import sys
    import types

    from scheda.compiler import compile_source

    fake_stream = types.ModuleType("dingtalk_stream")
    fake_handler = type("ChatbotHandler", (object,), {})
    fake_stream.ChatbotHandler = fake_handler
    fake_frames = types.ModuleType("dingtalk_stream.frames")
    fake_frames.Frame = type("Frame", (object,), {})
    previous = {name: sys.modules.get(name) for name in (
        "dingtalk_stream", "dingtalk_stream.frames", "_thread",
    )}
    sys.modules["dingtalk_stream"] = fake_stream
    sys.modules["dingtalk_stream.frames"] = fake_frames
    try:
        source = (
            "import _thread\n"
            "import dingtalk_stream\n"
            "from dingtalk_stream.frames import Frame\n"
            "flag = True\n"
            "class Handler(dingtalk_stream.ChatbotHandler if flag else object):\n"
            "    pass\n"
            "def run():\n"
            "    return [isinstance(Handler(), dingtalk_stream.ChatbotHandler), "
            "isinstance(Frame(), Frame), isinstance(_thread.get_ident(), int)]\n"
        )
        result = transpile_python_source(source, verify=True)
        assert result.unsupported == ()
        assert "class choose using [flag," in result.scheda
        assert 'module function using "_thread" and "get_ident"' in result.scheda
        namespace: dict[str, object] = {}
        exec(compile_source(result.scheda), namespace)
        assert namespace["run"]() == [True, True, True]
    finally:
        for name, module in previous.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def test_transpile_python_source_lowers_async_for_comprehensions() -> None:
    from scheda.compiler import compile_source

    source = (
        "import asyncio\n"
        "class Counter:\n"
        "    def __init__(self):\n"
        "        self.n = 0\n"
        "    def __aiter__(self):\n"
        "        return self\n"
        "    async def __anext__(self):\n"
        "        self.n += 1\n"
        "        if self.n > 2:\n"
        "            raise StopAsyncIteration\n"
        "        return self.n\n"
        "async def main():\n"
        "    values = [n * 2 async for n in Counter()]\n"
        "    return values\n"
        "def run():\n"
        "    return asyncio.run(main())\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Async repeat for each n in Counter:" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [2, 4]


def test_transpile_python_source_forwards_print_options_to_destination_stream() -> None:
    from scheda.compiler import compile_source

    source = (
        "import io\n"
        "def say(text, stream, **kw):\n"
        "    print(text, file=stream, **kw)\n"
        "def run():\n"
        "    stream = io.StringIO()\n"
        "    say(\"a\", stream, end=\"\")\n"
        "    say(\"b\", stream)\n"
        "    return stream.getvalue()\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Call print forwarded to destination using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == "ab\n"


def test_transpile_python_source_lowers_callable_divmod_and_single_arg_max_min() -> None:
    from scheda.compiler import compile_source

    source = (
        "def f(x, items):\n"
        "    if callable(x):\n"
        "        return divmod(10, 3)\n"
        "    return max(items) + min(items)\n"
        "def run():\n"
        "    return [f(lambda: 1, [4, 9]), f(1, [4, 9])]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "is callable using x" in result.scheda
    assert "quotient and remainder using 10, 3" in result.scheda
    assert "largest of list using items" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [(3, 1), 13]


def test_transpile_python_source_lowers_compile_helpers_class_properties_and_defaults() -> None:
    from scheda.compiler import compile_source

    source = (
        "import sys\n"
        "from dataclasses import dataclass, field\n"
        "from typing import Optional\n"
        "@dataclass\n"
        "class Status:\n"
        "    available: bool\n"
        "    percent: Optional[int] = None\n"
        "    type = property(lambda self: \"function\")\n"
        "def f(callback, value):\n"
        "    return callback(str(value))\n"
        "def run():\n"
        "    s = Status(available=True)\n"
        "    data = bytearray(b'ab')\n"
        "    data[0] = 65\n"
        "    return [round(1.234, 2), s.percent, s.type,\n"
        "            bytes(data), len(data), f(lambda s: s + \"!\", 3),\n"
        "            getattr(sys, \"_base_executable\", \"\") is not None]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "round number places using" in result.scheda
    assert "Field type as unknown." not in result.scheda
    assert "Property type:" in result.scheda
    assert "Property default" not in result.scheda
    assert 'module attribute or using "sys", "_base_executable", and ""' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [1.23, None, "function", b"Ab", 2, "3!", True]


def test_transpile_python_source_lowers_bound_method_references_and_object_id() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Worker:\n"
        "    def _run(self):\n"
        "        return 7\n"
        "    def get(self):\n"
        "        cb = self._run\n"
        "        return cb()\n"
        "def run():\n"
        "    w = Worker()\n"
        "    return [w.get(), id(w) > 0]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert 'bound method using self and "_run"' in result.scheda
    assert "object id using w" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [7, True]


def test_transpile_python_source_lowers_partition_modulo_printable_and_text_loop() -> None:
    source = (
        "def run(text):\n"
        "    head, sep, tail = text.rpartition(':')\n"
        "    kept = ''.join(ch for ch in text if ch.isprintable())\n"
        "    return [head, sep, tail, kept, 7 % 4, 7.5 % 2]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "partition text from right using" in result.scheda
    assert "text is printable using" in result.scheda
    assert "modulo using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]("a:b\tc") == ["a", ":", "b\tc", "a:bc", 3, 1.5]


def test_transpile_python_source_lowers_dynamic_loop_sources_and_hoists_constants() -> None:
    from scheda.compiler import compile_source

    source = (
        "def f():\n"
        "    return LATER\n"
        "LATER = \"later\"\n"
        "def run():\n"
        "    raw = \"\".join([\"a\", \"b\"])\n"
        "    out = []\n"
        "    for ch in raw:\n"
        "        out.append(ch)\n"
        "    a = (\"x\",)\n"
        "    b = (\"y\",)\n"
        "    for t in a + b:\n"
        "        out.append(t)\n"
        "    return [f(), out]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Repeat for each ch in iterate using raw:" in result.scheda
    assert "iterate using __ct_iter_" in result.scheda
    assert "Set LATER to \"later\"." in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["later", ["a", "b", "x", "y"]]


def test_transpile_python_source_keeps_runtime_typing_name_assignments_and_max_default() -> None:
    from scheda.compiler import compile_source

    source = (
        "from collections.abc import Mapping\n"
        "def run():\n"
        "    x = {\"a\": 1}\n"
        "    a = isinstance(x, Mapping)\n"
        "    b = x.get(\"a\") if isinstance(x, Mapping) else None\n"
        "    return [a, b, max([], default=0), min([], default=5)]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Set a to is instance of using x" in result.scheda
    assert "largest of list default" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [True, 1, 0, 5]


def test_transpile_python_source_lowers_bytes_join() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run():\n"
        "    data = b\"\".join([b\"a\", b\"b\"])\n"
        "    return data.decode(\"utf-8\")\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "join bytes using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == "ab"


def test_transpile_python_source_lowers_walrus_comparisons_and_collection_helpers() -> None:
    from scheda.compiler import compile_source
    from scheda.transpile_python import transpile_python_source as transpile

    source = (
        "def run():\n"
        "    items = [1, 2, 3]\n"
        "    if 0 <= (n := len(items)) < 5:\n"
        "        pass\n"
        "    rows = [[1, 2], [3]]\n"
        "    out = []\n"
        "    for row in rows:\n"
        "        for x in row:\n"
        "            out.append(x)\n"
        "    return [n, max(1, 2, 3), min(4, 5, 6), list(zip(items, items, strict=False))[0], "
        "list(enumerate(items, 1))[0], min(items, key=lambda x: -x), out]\n"
    )
    result = transpile(source, verify=True)
    assert result.unsupported == ()
    assert "iterate using row:" in result.scheda
    assert "largest of three using" in result.scheda
    assert "zipped items strict using" in result.scheda
    assert "indexed items from using" in result.scheda
    assert "smallest item by using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [3, 3, 4, (1, 1), (1, 1), 3, [1, 2, 3]]


def test_transpile_python_source_skips_kw_only_and_lowers_fromkeys_loop_and_star_call() -> None:
    from scheda.compiler import compile_source

    source = (
        "from dataclasses import dataclass, KW_ONLY\n"
        "@dataclass\n"
        "class Holder:\n"
        "    a: int\n"
        "    _: KW_ONLY\n"
        "    b: int = 2\n"
        "def take(*items):\n"
        "    return list(items)\n"
        "def run():\n"
        "    h = Holder(1)\n"
        "    owners = [\"x\", \"y\", \"x\"]\n"
        "    out = []\n"
        "    for owner in dict.fromkeys(owners):\n"
        "        out.append(owner)\n"
        "    return [h.a, h.b, out, take(*owners)]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "Field _ as unknown." not in result.scheda
    assert "Repeat for each owner in iterate using" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [1, 2, ["x", "y"], ["x", "y", "x"]]


def test_transpile_python_source_renders_builtin_union_type_values() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(values):\n"
        "    return isinstance(values, list | tuple)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert 'class value using "list"' in result.scheda
    assert 'class value using "tuple"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert [namespace["run"]([1]), namespace["run"]((1,)), namespace["run"]("x")] == [True, True, False]


def test_transpile_python_source_namespaces_project_module_lambda_helpers() -> None:
    result = transpile_python_source(
        "def build():\n    return lambda value: value + 1\n",
        _lambda_slug="agent_demo_mod",
    )
    assert result.unsupported == ()
    assert "To __ctlambda_agent_demo_mod_1:" in result.scheda


def test_transpile_python_source_hoists_branch_local_functions_and_unwraps_staticmethod() -> None:
    from scheda.compiler import compile_source

    source = (
        "def make(flag):\n"
        "    if flag:\n"
        "        def inner():\n"
        "            return \"yes\"\n"
        "    else:\n"
        "        def inner():\n"
        "            return \"no\"\n"
        "    inner.__doc__ = \"doc\"\n"
        "    return staticmethod(inner)\n"
        "\n"
        "\n"
        "def run():\n"
        "    return [make(True)(), make(False)()]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "To __ct_branch_inner_" in result.scheda
    assert "staticmethod" not in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["yes", "no"]


def test_transpile_python_source_allows_string_and_iterable_return_mix() -> None:
    from scheda.compiler import compile_source

    source = (
        "def choose(flag):\n"
        "    if flag:\n"
        "        return \"x\"\n"
        "    return [1]\n"
        "\n"
        "\n"
        "def run():\n"
        "    return [choose(True), choose(False)]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["x", [1]]


def test_transpile_python_source_binds_exception_message_wrapper_with_attributes() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run():\n"
        "    try:\n"
        "        raise ValueError(\"bad\")\n"
        "    except Exception as error:\n"
        "        return [\"bad\" in error.args[0], \"bad\" in str(error)]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [True, True]


def test_transpile_python_source_lowers_collection_mutations_and_string_padding() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(items):\n"
        "    items.sort()\n"
        "    items.extend([9])\n"
        "    last = items.pop()\n"
        "    label = \"x\".ljust(3)\n"
        "    extra = []\n"
        "    extra.append(2)\n"
        "    items.clear()\n"
        "    return [last, label, extra, items]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]([3, 1, 2]) == [9, "x  ", [2], []]


def test_transpile_python_source_lowers_nested_recursive_functions() -> None:
    from scheda.compiler import compile_source

    source = (
        "def outer(limit):\n"
        "    def walk(value, depth=0):\n"
        "        if value <= 0 or depth > limit:\n"
        "            return depth\n"
        "        return walk(value - 1, depth + 1)\n"
        "    return walk(3)\n"
        "\n"
        "\n"
        "def run():\n"
        "    return outer(5)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == 3


def test_transpile_python_source_lowers_method_keyword_defaults() -> None:
    from scheda.compiler import compile_source

    source = (
        "class A:\n"
        "    def f(self, model, extra=None, probe=\"std\"):\n"
        "        return [model, extra, probe]\n"
        "\n"
        "\n"
        "def run():\n"
        "    a = A()\n"
        "    return a.f(\"m\", probe=\"alt\")\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == ["m", None, "alt"]


def test_transpile_python_source_calls_callback_parameter_shadowing_function_name() -> None:
    from scheda.compiler import compile_source

    source = (
        "def other():\n"
        "    def build(value):\n"
        "        return value + 1\n"
        "    return build(5)\n"
        "\n"
        "\n"
        "def apply(build, values):\n"
        "    return build(values)\n"
        "\n"
        "\n"
        "def run():\n"
        "    return [other(), apply(len, [1, 2, 3])]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [6, 3]


def test_transpile_python_source_checks_builtin_type_and_datetime_values() -> None:
    from datetime import datetime

    from scheda.compiler import compile_source

    source = (
        "from datetime import datetime\n"
        "\n"
        "\n"
        "class Marker:\n"
        "    pass\n"
        "\n"
        "\n"
        "def check(value):\n"
        "    return isinstance(value, datetime)\n"
        "\n"
        "\n"
        "def run():\n"
        "    return [isinstance(Marker, type), isinstance(\"x\", object), check(None)]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]() == [True, True, False]
    assert namespace["check"](datetime(2020, 1, 1)) is True


def test_transpile_python_source_lowers_integer_from_base() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(text):\n"
        "    return int(text, 16)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "integer from base using text, 16" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]("ff") == 255


def test_transpile_python_source_lowers_sentinel_iterator_and_forward_globals() -> None:
    from scheda.compiler import compile_source

    source = (
        "def current_limit():\n"
        "    return LIMIT\n"
        "\n"
        "LIMIT = 4\n"
        "\n"
        "def stopped():\n"
        "    return 0\n"
        "\n"
        "def run():\n"
        "    values = iter(stopped, 0)\n"
        "    return next(values, 9)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["current_limit"]() == 4
    assert namespace["run"]() == 9


def test_transpile_python_source_allows_declared_class_return_union() -> None:
    source = (
        "class First:\n"
        "    pass\n"
        "\n"
        "class Second:\n"
        "    pass\n"
        "\n"
        "def choose(flag):\n"
        "    if flag:\n"
        "        return First()\n"
        "    return Second()\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()


def test_transpile_python_source_allows_dynamic_map_method_calls() -> None:
    from scheda.compiler import compile_source

    source = (
        "def run(values):\n"
        "    values.setdefault('a', 1)\n"
        "    return values.setdefault('b', 2)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["run"]({}) == 2


def test_transpile_python_source_passes_nested_function_despite_parameter_name_collision() -> None:
    from scheda.compiler import compile_source

    source = (
        "def helper(fn):\n"
        "    return fn()\n"
        "\n"
        "def collect(read_char):\n"
        "    return read_char()\n"
        "\n"
        "def outer(mask):\n"
        "    def read_char():\n"
        "        return mask\n"
        "    return helper(read_char)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "callback read char" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["outer"]("ok") == "ok"


def test_transpile_python_source_allows_forward_nested_function_calls() -> None:
    from scheda.compiler import compile_source

    source = (
        "def outer():\n"
        "    def first(value):\n"
        "        return second(value)\n"
        "    def second(value):\n"
        "        return value\n"
        "    return first(7)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["outer"]() == 7


def test_transpile_python_source_lowers_typing_get_type_hints() -> None:
    from scheda.compiler import compile_source

    source = (
        "from typing import get_type_hints\n"
        "def plain(value):\n"
        "    return get_type_hints(value)\n"
        "def extras(value):\n"
        "    return get_type_hints(value, include_extras=True)\n"
    )
    result = transpile_python_source(source, verify=False)
    assert result.unsupported == ()
    assert "typing get type hints using value." in result.scheda
    assert "typing get type hints with extras using value, true." in result.scheda
    exec(compile_source(result.scheda), {})


def test_transpile_python_unknown_receiver_ignores_unrelated_method_signature() -> None:
    from scheda.compiler import compile_source

    source = (
        "class Owner:\n"
        "    def cancel(self, session_id):\n"
        "        return session_id\n"
        "def stop(task):\n"
        "    task.cancel()\n"
        "    return task\n"
    )
    result = transpile_python_source(source, verify=False)
    assert result.unsupported == ()
    assert "Call method cancel on task." in result.scheda
    exec(compile_source(result.scheda), {})


def test_transpile_python_imported_signatures_do_not_pollute_local_scopes(
    tmp_path: "Path",
) -> None:
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "a.py").write_text(
        "def helper(args, cwd, timeout=10, **kwargs):\n"
        "    return args\n"
    )
    (package / "b.py").write_text(
        "def helper(cwd, *args, timeout=30):\n"
        "    return cwd\n"
    )
    main_path = tmp_path / "main.py"
    source = (
        "from pkg import a as a_mod\n"
        "from pkg import b as b_mod\n"
        "def run(path, flag):\n"
        "    return b_mod.helper(path, \"x\", \"y\", flag)\n"
    )
    result = transpile_python_source(
        source,
        verify=False,
        source_path=main_path,
        project_root=tmp_path,
        build_modules=False,
    )
    assert result.unsupported == ()
    assert "timeout as 30" in result.scheda


def test_transpile_python_source_renders_typing_any_as_runtime_value() -> None:
    import typing

    from scheda.compiler import compile_source

    source = (
        "from typing import Any\n"
        "def pick(mapping, key):\n"
        "    return mapping.get(key, Any)\n"
    )
    result = transpile_python_source(source, verify=False)
    assert result.unsupported == ()
    assert 'module attribute using "typing" and "Any"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile_source(result.scheda), namespace)
    assert namespace["pick"]({}, "x") is typing.Any


def test_transpile_python_renames_conflicting_project_module_exports(
    tmp_path: "Path",
) -> None:
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "a.py").write_text("def load():\n    return 1\n")
    (package / "b.py").write_text("def load():\n    return 2\n")
    source = (
        "from pkg import a as a_mod\n"
        "from pkg import b as b_mod\n"
        "def run():\n"
        "    return a_mod.load() + b_mod.load()\n"
    )
    result = transpile_python_source(
        source,
        verify=False,
        source_path=tmp_path / "main.py",
        project_root=tmp_path,
        build_modules=True,
    )
    assert result.unsupported == ()
    module_text = "\n".join(module.scheda for module in result.modules)
    assert "To __ct_export_pkg_a_load:" in module_text
    assert "To __ct_export_pkg_b_load:" in module_text
    assert "__ct_export_pkg_a_load" in result.scheda
    assert "__ct_export_pkg_b_load" in result.scheda


def test_transpile_python_dataclass_exception_emits_single_constructor() -> None:
    from scheda.compiler import compile_source

    source = (
        "from dataclasses import dataclass\n"
        "\n"
        "@dataclass\n"
        "class MyError(Exception):\n"
        "    code: str\n"
        "    message: str\n"
        "    detail: str = ''\n"
        "\n"
        "def make():\n"
        "    return MyError('E1', 'boom')\n"
        "\n"
        "def describe():\n"
        "    err = make()\n"
        "    return err.code + ':' + err.message + ':' + err.detail\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert result.scheda.count("When created:") == 1
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["describe"]() == "E1:boom:"


def test_transpile_python_tracks_path_names_through_sorted_generator() -> None:
    source = (
        "from pathlib import Path\n"
        "\n"
        "def scan(root: Path):\n"
        "    files = sorted(\n"
        "        path\n"
        "        for path in root.rglob('*')\n"
        "        if path.is_file()\n"
        "        and '__pycache__' not in path.parts\n"
        "        and path.suffix in {'.py', '.toml'}\n"
        "    )\n"
        "    out = []\n"
        "    for path in files:\n"
        "        out.append(path.relative_to(root).as_posix())\n"
        "    return out\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "path parts using path" in result.scheda
    assert "path suffix using path" in result.scheda
    assert "property parts on path" not in result.scheda
    assert "property suffix on path" not in result.scheda


def test_transpile_python_lowers_index_with_start_and_stop() -> None:
    from scheda.compiler import compile_source

    source = (
        "def find_positions(text: str, needle: str):\n"
        "    first = text.index(needle)\n"
        "    second = text.index(needle, first + 1)\n"
        "    bounded = text.index(needle, first + 1, len(text))\n"
        "    return first + second + bounded\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "index of item from using " in result.scheda
    assert "index of item from to using " in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["find_positions"]("ababa", "a") == 4


def test_transpile_python_has_no_duplicate_top_level_definitions() -> None:
    import ast
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "src" / "scheda" / "transpile_python.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    seen: dict[str, int] = {}
    duplicates: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name in seen:
                duplicates.append(node.name)
            seen[node.name] = node.lineno
    assert duplicates == []


def test_transpile_python_nested_function_preserves_enclosing_parameter() -> None:
    from scheda.compiler import compile_source

    source = (
        "def other():\n"
        "    def hoist(v):\n"
        "        return v + 1\n"
        "    return hoist(2)\n"
        "\n"
        "def use_param(hoist):\n"
        "    def read(index):\n"
        "        if hoist is None:\n"
        "            return 0\n"
        "        return hoist[index]\n"
        "    return read(0)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "callback hoist" not in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["use_param"](None) == 0
    assert namespace["use_param"]((7,)) == 7


def test_transpile_python_lowers_dir_builtin() -> None:
    from scheda.compiler import compile_source

    source = (
        "def has_upper(value: str):\n"
        "    return 'upper' in set(dir(value))\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "attribute names using value" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["has_upper"]("abc") is True


def test_transpile_python_nested_function_call_ignores_other_function_local() -> None:
    from scheda.compiler import compile_source

    source = (
        "def make_bindings():\n"
        "    def new_temp(kind: str) -> str:\n"
        "        return kind\n"
        "    return new_temp('v')\n"
        "\n"
        "def other():\n"
        "    new_temp = 'x'\n"
        "    return new_temp\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "invoke callback using new_temp" not in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["make_bindings"]() == "v"
    assert namespace["other"]() == "x"


def test_transpile_python_lowers_format_builtin_and_ellipsis() -> None:
    from scheda.compiler import compile_source

    source = (
        "def fmt(value: float) -> str:\n"
        "    return format(value, '.2f')\n"
        "\n"
        "def is_ellipsis(value) -> bool:\n"
        "    return value is Ellipsis\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert 'format value using value, ".2f"' in result.scheda
    assert "ellipsis value" in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["fmt"](3.14159) == "3.14"
    assert namespace["is_ellipsis"](Ellipsis) is True
    assert namespace["is_ellipsis"](None) is False


def test_transpile_python_lowers_typing_get_origin_and_builtin_set_literals() -> None:
    from scheda.compiler import compile_source

    source = (
        "import types\n"
        "from typing import IO, BinaryIO, TextIO, Union, get_origin\n"
        "\n"
        "def is_union_origin(annotation) -> bool:\n"
        "    origin = get_origin(annotation)\n"
        "    return origin in {Union, types.UnionType}\n"
        "\n"
        "def is_seq_origin(annotation) -> bool:\n"
        "    origin = get_origin(annotation)\n"
        "    return origin in {list, tuple, set}\n"
        "\n"
        "def is_io_like(candidate) -> bool:\n"
        "    return candidate in {IO, TextIO, BinaryIO}\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert 'class value using "set"' in result.scheda
    assert "callback __ctcall_list" not in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["is_union_origin"](int | str) is True
    assert namespace["is_seq_origin"](list[int]) is True
    assert namespace["is_seq_origin"](set[str]) is True
    assert namespace["is_seq_origin"](dict[str, int]) is False


def test_transpile_python_lowers_matmul_super_slice_and_starred_print() -> None:
    from scheda.compiler import compile_source

    source = (
        "def matmul(left, right):\n"
        "    return left @ right\n"
        "\n"
        "def call_super(target_class, instance, method_name):\n"
        "    return getattr(super(target_class, instance), method_name)\n"
        "\n"
        "def make_slice(lower, upper, step):\n"
        "    return slice(lower, upper, step)\n"
        "\n"
        "def print_list(values, destination):\n"
        "    print(*list(values), file=destination)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "matrix multiply using " in result.scheda
    assert "super object using " in result.scheda
    assert "slice object using " in result.scheda
    assert "list from using list from" not in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["make_slice"](1, 5, 2) == slice(1, 5, 2)


def test_transpile_python_global_dict_mutation_and_half_open_range() -> None:
    from scheda.compiler import compile_source

    source = (
        "OWNERS = {}\n"
        "\n"
        "def register(key, value):\n"
        "    if key in OWNERS:\n"
        "        return OWNERS[key]\n"
        "    OWNERS[key] = value\n"
        "    return value\n"
        "\n"
        "def indices(n):\n"
        "    return [i for i in range(n)]\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["register"](("a", "1"), "first") == "first"
    assert namespace["register"](("a", "1"), "second") == "first"
    assert namespace["indices"](3) == [0, 1, 2]


def test_transpile_python_lowers_path_boolop_or_join() -> None:
    from scheda.compiler import compile_source

    source = (
        "from pathlib import Path\n"
        "\n"
        "def pkg_path(cwd: Path | None = None) -> Path:\n"
        "    return (cwd or Path.cwd()) / 'scheda.packages.toml'\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert "path join using " in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["pkg_path"]("/tmp").endswith("/tmp/scheda.packages.toml")


def test_transpile_python_preserves_concrete_union_alias() -> None:
    from scheda.compiler import compile_source

    source = (
        "from typing import Union\n"
        "\n"
        "class Alpha:\n"
        "    pass\n"
        "\n"
        "class Beta:\n"
        "    pass\n"
        "\n"
        "Item = Union[Alpha, Beta]\n"
        "\n"
        "def is_item(value) -> bool:\n"
        "    return isinstance(value, Item)\n"
    )
    result = transpile_python_source(source, verify=True)
    assert result.unsupported == ()
    assert 'typing generic using "Union"' in result.scheda
    namespace: dict[str, object] = {}
    exec(compile(compile_source(result.scheda), "<scheda>", "exec"), namespace)
    assert namespace["is_item"](namespace["Alpha"]()) is True
    assert namespace["is_item"]("nope") is False









