import pytest

from cleartext.compiler import compile_source
from cleartext.errors import ClearTextError
from cleartext.parser import parse_source

POINT_CLASS = """using core.

Class Point:
  Field x as number.
  Field y as number, default 0.

  When created:
    expect x as number.
    Set property x on self to x.

  To shifted:
    expect dx as number.
    Set property x on self to property x on self plus dx.
    return self.

  To total:
    return property x on self plus property y on self.

To run:
  Set p to Point using 1.
  Call method shifted on p with 2.
  return method total on p.
"""


def _run(source: str):
    compiled = compile_source(source)
    namespace: dict[str, object] = {}
    exec(compile(compiled, "<cleartext>", "exec"), namespace)
    return namespace


def test_class_constructor_methods_and_fields_run() -> None:
    namespace = _run(POINT_CLASS)

    assert namespace["run"]() == 3


def test_class_parses_members() -> None:
    program = parse_source(POINT_CLASS)
    class_def = program.statements[0]

    assert class_def.name == "Point"
    assert [field.name for field in class_def.fields] == ["x", "y"]
    assert class_def.fields[1].default is not None
    assert class_def.constructor is not None
    assert class_def.constructor.python_name == "__init__"
    assert [method.name for method in class_def.methods] == ["shifted", "total"]


def test_class_compiles_to_python_class() -> None:
    compiled = compile_source(POINT_CLASS)

    assert "class Point:" in compiled
    assert "    y = 0" in compiled
    assert "    def __init__(self, x):" in compiled
    assert "        self.x = x" in compiled
    assert "    def shifted(self, dx):" in compiled
    assert "        self.x = (self.x + dx)" in compiled
    assert "        return self" in compiled
    assert "        return (self.x + self.y)" in compiled
    assert "    p = Point(1)" in compiled
    assert "    p.shifted(2)" in compiled
    assert "    return p.total()" in compiled


def test_class_field_default_and_zero_argument_creation() -> None:
    source = """using core.

Class Box:
  Field size as number, default 10.

  To grow:
    expect n as number.
    Set property size on self to property size on self plus n.

To run:
  Set box to Box.
  Call method grow on box with 5.
  return property size on box.
"""

    assert _run(source)["run"]() == 15


def test_class_instance_passes_as_typed_parameter() -> None:
    source = """using core.

Class Point:
  Field x as number.

  When created:
    expect x as number.
    Set property x on self to x.

To read:
  expect point as Point.
  return property x on point.

To run:
  Set point to Point using 4.
  return read using point.
"""

    assert _run(source)["run"]() == 4


def test_class_unknown_field_is_type_error() -> None:
    source = """using core.

Class Point:
  Field x as number.

To run:
  Set p to Point.
  return property y on p.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "has no field `y`" in str(error.value)


def test_class_unknown_method_is_type_error() -> None:
    source = """using core.

Class Point:
  Field x as number.

To run:
  Set p to Point.
  return method nope on p.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "has no method `nope`" in str(error.value)


def test_class_method_argument_type_is_checked() -> None:
    source = """using core.

Class Point:
  Field x as number.

  To set_x:
    expect value as number.
    Set property x on self to value.

To run:
  Set p to Point.
  Call method set_x on p with "one".
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "Expected `number` but got `string`." in str(error.value)


def test_class_constructor_must_not_return_value() -> None:
    source = """using core.

Class Point:
  Field x as number.

  When created:
    return 1.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "must not return a value" in str(error.value)


def test_class_duplicate_members_are_rejected() -> None:
    with pytest.raises(ClearTextError) as field_error:
        compile_source(
            "using core.\n\nClass Box:\n  Field size as number.\n  Field size as number.\n"
        )
    assert "Duplicate field `size`" in str(field_error.value)

    with pytest.raises(ClearTextError) as method_error:
        compile_source(
            "using core.\n\nClass Box:\n  Field size as number.\n\n"
            "  To grow:\n    return 1.\n\n  To grow:\n    return 2.\n"
        )
    assert "Duplicate method `grow`" in str(method_error.value)


def test_class_name_may_not_collide_with_builtin_type() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source("using core.\n\nClass string:\n  Field x as number.\n")

    assert "collides with a built-in type" in str(error.value)


def test_set_property_requires_object_target() -> None:
    with pytest.raises(ClearTextError) as error:
        compile_source(
            "using core.\n\nTo run:\n  Set property x on 5 to 1.\n  return 0.\n"
        )

    assert "Property assignment requires an object value." in str(error.value)


def test_class_method_arity_is_checked() -> None:
    source = """using core.

Class Point:
  Field x as number.

  To set_x:
    expect value as number.
    Set property x on self to value.

To run:
  Set p to Point.
  Call method set_x on p.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "missing required argument `value`" in str(error.value)


INHERITANCE_SOURCE = """using core.

Class Animal:
  Field name as unknown.

  When created:
    expect name as unknown.
    Set property name on self to name.

  To speak:
    return "quiet".

Class Dog from Animal:
  Field tricks as unknown, default 0.

  When created:
    expect name as unknown.
    Call base constructor on self with name.

  To speak:
    return method describe on self.

  To describe:
    return property name on self.

To run:
  Set d to Dog using "Rex".
  return method speak on d.
"""


def _run_class_source(source: str) -> dict[str, object]:
    namespace: dict[str, object] = {}
    exec(compile(compile_source(source), "<cleartext>", "exec"), namespace)
    return namespace


def test_class_inheritance_inherits_fields_and_methods() -> None:
    namespace = _run_class_source(INHERITANCE_SOURCE)

    assert namespace["run"]() == "Rex"
    assert namespace["Dog"].__bases__[0].__name__ == "Animal"
    dog = namespace["Dog"]("Rex")
    assert dog.speak() == "Rex"
    assert dog.tricks == 0


def test_class_inheritance_compiles_to_python_subclass() -> None:
    compiled = compile_source(INHERITANCE_SOURCE)

    assert "class Animal:" in compiled
    assert "class Dog(Animal):" in compiled
    assert "super().__init__(name)" in compiled


def test_class_inheritance_checks_base_call_arguments() -> None:
    source = """using core.

Class Animal:
  Field name as unknown.

  When created:
    expect name as unknown.
    Set property name on self to name.

  To read_name:
    return property name on self.

Class Dog from Animal:
  When created:
    Call base constructor on self with 1, 2.
"""

    with pytest.raises(ClearTextError) as error:
        compile_source(source)

    assert "expects 1 argument(s), but got 2." in str(error.value)


def test_class_inheritance_base_method_call() -> None:
    source = """using core.

Class Animal:
  Field sound as unknown, default "quiet".

  To speak:
    return property sound on self.

Class Dog from Animal:
  To loud:
    return method speak on self.
"""

    namespace = _run_class_source(source)
    assert namespace["Dog"]().loud() == "quiet"

    base_method_source = """using core.

Class Animal:
  Field sound as unknown, default "quiet".

  To describe:
    return property sound on self.

Class Dog from Animal:
  To speak:
    Call base method describe on self.
    return property sound on self.

To run:
  Set d to Dog.
  return method speak on d.
"""

    namespace = _run_class_source(base_method_source)
    assert namespace["run"]() == "quiet"


def test_class_inheritance_rejects_unknown_base_and_order() -> None:
    with pytest.raises(ClearTextError) as unknown_error:
        compile_source(
            "using core.\n\nClass Dog from Animal:\n  Field x as number.\n"
        )
    assert "Unknown base class `Animal`" in str(unknown_error.value)

    with pytest.raises(ClearTextError) as order_error:
        compile_source(
            "using core.\n\n"
            "Class Dog from Animal:\n  Field x as number.\n\n"
            "Class Animal:\n  Field name as unknown.\n"
        )
    assert "must be declared before" in str(order_error.value)

    with pytest.raises(ClearTextError) as self_error:
        compile_source("using core.\n\nClass Dog from Dog:\n  Field x as number.\n")
    assert "cannot inherit from itself" in str(self_error.value)


def test_class_inheritance_rejects_field_shadowing_and_bad_override() -> None:
    with pytest.raises(ClearTextError) as shadow_error:
        compile_source(
            "using core.\n\n"
            "Class Animal:\n  Field name as unknown.\n\n"
            "Class Dog from Animal:\n  Field name as unknown.\n"
        )
    assert "already declared in base class `Animal`" in str(shadow_error.value)

    with pytest.raises(ClearTextError) as override_error:
        compile_source(
            "using core.\n\n"
            "Class Animal:\n  To speak:\n    expect times as number.\n    return times.\n\n"
            "Class Dog from Animal:\n  To speak:\n    return 1.\n"
        )
    assert "must match the signature of `Animal.speak`" in str(override_error.value)


def test_class_subclass_is_assignable_to_base_parameter() -> None:
    source = """using core.

Class Animal:
  Field name as unknown.

Class Dog from Animal:
  Field tricks as number, default 1.

To read_name:
  expect animal as Animal.
  return property name on animal.

To run:
  Set d to Dog.
  Set property name on d to "Rex".
  return read_name using d.
"""

    namespace = _run_class_source(source)
    assert namespace["run"]() == "Rex"


def test_empty_class_is_allowed_and_inheritable() -> None:
    source = """using core.

Class Marker:

Class Child from Marker:
  Field y as number, default 1.

To run:
  Set child to Child.
  return property y on child.
"""

    compiled = compile_source(source)
    assert "class Marker:\n    pass" in compiled
    namespace = _run_class_source(source)
    assert namespace["run"]() == 1


PROPERTY_CLASS = """using core.

Class Point:
  Field x as number.
  Field y as number, default 0.

  When created:
    expect x as number.
    Set property x on self to x.

  Property total:
    return property x on self plus property y on self.

To run:
  Set p to Point using 3.
  return property total on p.
"""


def test_class_property_getter_runs_and_compiles_to_property() -> None:
    program = parse_source(PROPERTY_CLASS)
    class_def = program.statements[0]

    assert [prop.name for prop in class_def.properties] == ["total"]
    compiled = compile_source(PROPERTY_CLASS)
    assert "@property" in compiled
    namespace = _run(PROPERTY_CLASS)
    assert namespace["run"]() == 3


CLASS_METHOD_CLASS = """using core.

Class Maker:
  Field base as number, default 1.

  Class method label:
    return "maker".

To run:
  Set m to Maker.
  return method label on m.
"""


def test_class_method_parser_and_compiler() -> None:
    program = parse_source(CLASS_METHOD_CLASS)
    class_def = program.statements[0]

    assert [method.name for method in class_def.class_methods] == ["label"]
    compiled = compile_source(CLASS_METHOD_CLASS)
    assert "@classmethod" in compiled
    namespace = _run(CLASS_METHOD_CLASS)
    assert namespace["run"]() == "maker"


def test_class_external_base_expression_parses_and_runs() -> None:
    source = """using core.
using stdlib.

Class Box from class value using "dict":
  To size:
    return 3.

To run:
  Set box to Box.
  return method size on box.
"""

    namespace = _run(source)
    assert namespace["run"]() == 3
    program = parse_source(source)
    box = next(statement for statement in program.statements
               if getattr(statement, "name", None) == "Box")
    assert box.base_expression is not None


def test_multiple_inheritance_parses_compiles_and_runs() -> None:
    from cleartext.compiler import compile_source
    from cleartext.parser import parse_source

    source = (
        "using core.\n"
        "Class Base:\n"
        "  To run:\n"
        "    return 1.\n"
        "  To name:\n"
        "    return \"base\".\n"
        "Class Other:\n"
        "  To walk:\n"
        "    return 3.\n"
        "Class Child from Base, Other:\n"
        "  To run:\n"
        "    return 2.\n"
        "To main:\n"
        "  Set child to Child.\n"
        "  return [method run on child, method walk on child, method name on child].\n"
    )
    program = parse_source(source)
    child = next(
        statement for statement in program.statements
        if getattr(statement, "name", None) == "Child" and hasattr(statement, "bases")
    )
    assert child.bases == ["Base", "Other"]
    namespace: dict[str, object] = {}
    exec(compile_source(source), namespace)
    assert namespace["main"]() == [2, 3, "base"]


def test_class_field_override_requires_override_marker() -> None:
    from cleartext.compiler import compile_source

    source = """using core.

Class Base:
  Field Prefix as unknown, default "".

Class Child from Base:
  Field Prefix as unknown, override true, default "X".
"""
    namespace: dict[str, object] = {}
    exec(compile_source(source), namespace)
    assert namespace["Child"].Prefix == "X"
