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
    assert {"core", "io", "email", "database", "result"}.issubset(names)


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


def test_parse_library_contract_accepts_requires_dependencies() -> None:
    contract = libraries._parse_library_contract(
        {
            "name": "scientific",
            "description": "Scientific helpers",
            "requires": ["numpy", "pandas"],
            "functions": [],
            "required_options": [],
        }
    )

    assert contract.requires == ("numpy", "pandas")


def test_parse_library_contract_accepts_reader_profile_metadata() -> None:
    contract = libraries._parse_library_contract(
        {
            "name": "quality",
            "description": "Quality helpers",
            "reading_level": "technical literacy with introductory statistics",
            "assumed_knowledge": ["CSV data", "mean"],
            "domain_knowledge": ["quality analysis"],
            "functions": [],
            "required_options": [],
        }
    )

    assert contract.reading_level == "technical literacy with introductory statistics"
    assert contract.assumed_knowledge == ("CSV data", "mean")
    assert contract.domain_knowledge == ("quality analysis",)


def test_parse_library_contract_rejects_blank_reader_profile_items() -> None:
    with pytest.raises(ValueError, match="`assumed_knowledge` must contain non-empty strings."):
        libraries._parse_library_contract(
            {
                "name": "quality",
                "description": "Quality helpers",
                "assumed_knowledge": [""],
                "functions": [],
                "required_options": [],
            }
        )


def test_parse_library_contract_rejects_invalid_requires_module_name() -> None:
    with pytest.raises(ValueError, match="`requires` must contain valid Python module paths."):
        libraries._parse_library_contract(
            {
                "name": "broken",
                "description": "Broken requires",
                "requires": ["numpy", "not a module"],
                "functions": [],
                "required_options": [],
            }
        )


def test_parse_function_contract_accepts_python_expression_template() -> None:
    contract = libraries._parse_library_contract(
        {
            "name": "demo",
            "description": "Demo contract",
            "functions": [
                {
                    "source_name": "double value",
                    "symbol_name": "demo.double_value",
                    "parameter_names": ["value"],
                    "parameter_types": ["number"],
                    "return_type": "number",
                    "required_parameter_count": 0,
                    "default_arguments": ["2"],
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
    assert function.parameter_names == ("value",)
    assert function.required_parameter_count == 0
    assert function.default_arguments == ("2",)
    assert function.aliases == ("double number", "twice value")
    assert function.category == "math"
    assert function.concepts == ("scaling",)
    assert function.keywords == ("double", "times two")
    assert function.examples == ("Set value to double value using 3.",)


def test_parse_function_contract_defaults_required_parameter_count() -> None:
    contract = libraries._parse_library_contract(
        {
            "name": "demo",
            "description": "Demo contract",
            "functions": [
                {
                    "source_name": "sum numbers",
                    "symbol_name": "demo.sum_numbers",
                    "parameter_types": ["number", "number"],
                    "return_type": "number",
                }
            ],
        }
    )

    function = contract.functions[0]
    assert function.parameter_names == ("arg0", "arg1")
    assert function.required_parameter_count == 2
    assert function.default_arguments == ()


def test_parse_function_contract_rejects_invalid_required_parameter_count() -> None:
    with pytest.raises(ValueError, match="`required_parameter_count` must be between 0 and 2"):
        libraries._parse_library_contract(
            {
                "name": "demo",
                "description": "Demo contract",
                "functions": [
                    {
                        "source_name": "sum numbers",
                        "symbol_name": "demo.sum_numbers",
                        "parameter_types": ["number", "number"],
                        "required_parameter_count": 3,
                        "return_type": "number",
                    }
                ],
            }
        )


def test_parse_function_contract_rejects_invalid_parameter_names() -> None:
    with pytest.raises(ValueError, match="`parameter_names` must contain valid identifier names."):
        libraries._parse_library_contract(
            {
                "name": "demo",
                "description": "Demo contract",
                "functions": [
                    {
                        "source_name": "sum numbers",
                        "symbol_name": "demo.sum_numbers",
                        "parameter_names": ["left", "not-valid-name"],
                        "parameter_types": ["number", "number"],
                        "return_type": "number",
                    }
                ],
            }
        )


def test_parse_function_contract_rejects_parameter_name_count_mismatch() -> None:
    with pytest.raises(ValueError, match="`parameter_names` must contain exactly 2 entries"):
        libraries._parse_library_contract(
            {
                "name": "demo",
                "description": "Demo contract",
                "functions": [
                    {
                        "source_name": "sum numbers",
                        "symbol_name": "demo.sum_numbers",
                        "parameter_names": ["left"],
                        "parameter_types": ["number", "number"],
                        "return_type": "number",
                    }
                ],
            }
        )


def test_parse_function_contract_rejects_default_argument_count_mismatch() -> None:
    with pytest.raises(ValueError, match="`default_arguments` must provide exactly 1 trailing"):
        libraries._parse_library_contract(
            {
                "name": "demo",
                "description": "Demo contract",
                "functions": [
                    {
                        "source_name": "sum numbers",
                        "symbol_name": "demo.sum_numbers",
                        "parameter_types": ["number", "number"],
                        "required_parameter_count": 1,
                        "default_arguments": [],
                        "return_type": "number",
                    }
                ],
            }
        )


def test_inspect_library_dependencies_reports_missing_modules(monkeypatch) -> None:
    def _fake_find_spec(module_name: str):
        return object() if module_name in {"numpy"} else None

    monkeypatch.setattr(libraries.importlib.util, "find_spec", _fake_find_spec)
    status = libraries.inspect_library_dependencies()

    scientific = next(item for item in status if item.library_name == "scientific")
    assert scientific.requires == ("numpy", "pandas", "scipy")
    assert "pandas" in scientific.missing
    assert "scipy" in scientific.missing
    assert "numpy" not in scientific.missing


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
