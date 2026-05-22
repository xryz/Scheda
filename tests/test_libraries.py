import cleartext.libraries as libraries
from cleartext.libraries import REGISTRY, get_library
from cleartext.libraries.contracts import FunctionContract, LibraryContract


def test_validate_contract_collisions_rejects_duplicate_source_name_in_library() -> None:
    libraries._FUNCTION_SOURCE_OWNERS.clear()
    libraries._FUNCTION_SYMBOL_OWNERS.clear()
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
    assert any(
        function.source_name == "range numbers" and function.return_type == "iterable[number]"
        for function in core.functions
    )
