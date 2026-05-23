import pytest

import cleartext.libraries as libraries
from cleartext.libraries import REGISTRY, get_library
from cleartext.libraries.contracts import FunctionContract, LibraryContract


def test_validate_contract_collisions_rejects_duplicate_source_name_in_library() -> None:
    libraries._FUNCTION_SOURCE_OWNERS.clear()
    libraries._FUNCTION_SYMBOL_OWNERS.clear()
    libraries._LIBRARY_IDENTITY_OWNERS.clear()
    contract = LibraryContract(
        name="dup-source",
        description="desc",
        functions=(
            FunctionContract(
                source_name="do thing",
                symbol_name="do_thing",
                parameter_types=("number",),
                return_type="number",
            ),
            FunctionContract(
                source_name="do thing",
                symbol_name="do_thing_two",
                parameter_types=("number",),
                return_type="number",
            ),
        ),
    )

    message = libraries._validate_contract_collisions(contract)
    assert message is not None
    assert "Duplicate function source name" in message


def test_registry_loads_schema_defined_libraries() -> None:
    names = set(REGISTRY.keys())
    assert {"core", "io", "email", "database"}.issubset(names)


def test_core_schema_exposes_iterable_function_contract() -> None:
    core = get_library("core")
    assert core is not None
    assert core.namespace == "cleartext.core"
    assert core.version == "1.0.0"
    assert any(
        function.source_name == "range numbers" and function.return_type == "iterable[number]"
        for function in core.functions
    )


def test_parse_library_contract_defaults_namespace_and_version() -> None:
    contract = libraries._parse_library_contract(
        {
            "name": "demo",
            "description": "Demo contract",
            "python_imports": [],
            "functions": [],
            "required_options": [],
        }
    )

    assert contract.namespace == "demo"
    assert contract.version == "1.0.0"


def test_parse_function_contract_accepts_python_expression_template() -> None:
    contract = libraries._parse_library_contract(
        {
            "name": "demo",
            "description": "Demo contract",
            "functions": [
                {
                    "source_name": "double value",
                    "symbol_name": "demo.double_value",
                    "parameter_types": ["number"],
                    "return_type": "number",
                    "python_expression": "({arg0} * 2)",
                    "aliases": ["double number", "twice value"],
                    "category": "math",
                    "concepts": ["scaling"],
                    "keywords": ["double", "times two"],
                    "examples": ["Set value to double value using 3."],
                }
            ],
        }
    )

    function = contract.functions[0]
    assert function.python_expression == "({arg0} * 2)"
    assert function.aliases == ("double number", "twice value")
    assert function.category == "math"
    assert function.concepts == ("scaling",)
    assert function.keywords == ("double", "times two")
    assert function.examples == ("Set value to double value using 3.",)


def test_validate_contract_collisions_rejects_duplicate_alias_in_library() -> None:
    libraries._FUNCTION_SOURCE_OWNERS.clear()
    libraries._FUNCTION_SYMBOL_OWNERS.clear()
    libraries._LIBRARY_IDENTITY_OWNERS.clear()
    contract = LibraryContract(
        name="dup-alias",
        description="desc",
        functions=(
            FunctionContract(
                source_name="do thing one",
                symbol_name="do_thing_one",
                parameter_types=("number",),
                return_type="number",
                aliases=("shared alias",),
            ),
            FunctionContract(
                source_name="do thing two",
                symbol_name="do_thing_two",
                parameter_types=("number",),
                return_type="number",
                aliases=("shared alias",),
            ),
        ),
    )

    message = libraries._validate_contract_collisions(contract)
    assert message is not None
    assert "Duplicate function alias" in message


def test_parse_library_contract_rejects_invalid_version() -> None:
    with pytest.raises(ValueError, match="`version` must match"):
        libraries._parse_library_contract(
            {
                "name": "demo",
                "namespace": "cleartext.demo",
                "version": "v1",
                "description": "Demo contract",
                "python_imports": [],
                "functions": [],
                "required_options": [],
            }
        )


def test_validate_contract_collisions_rejects_duplicate_namespace_version() -> None:
    libraries._FUNCTION_SOURCE_OWNERS.clear()
    libraries._FUNCTION_SYMBOL_OWNERS.clear()
    libraries._LIBRARY_IDENTITY_OWNERS.clear()
    first = LibraryContract(
        name="first",
        namespace="cleartext.shared",
        version="1.0.0",
        description="desc",
    )
    second = LibraryContract(
        name="second",
        namespace="cleartext.shared",
        version="1.0.0",
        description="desc",
    )

    assert libraries._validate_contract_collisions(first) is None
    message = libraries._validate_contract_collisions(second)
    assert message is not None
    assert "namespace/version" in message
